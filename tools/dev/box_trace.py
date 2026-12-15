"""Box map, step 2: resolve each Msg call site to a final sink (second hops).

Starts from box_sites.track (first jal taking the returned string). Then:
- copy sinks (CString assign / Format, sprintf, strcpy, strcat): find the destination expression
  (a0 at the copy call), scan forward for the next jal receiving that expression (or the char* loaded
  from it, or GetBuffer 0x290150 of it) and continue from there;
- thin wrappers (1C0FA0 -> 152210 ...) are renamed;
- Msg used as an argument of another Msg call (the outer call is a site too) inherits the outer sink.
usage: box_trace.py            -> notes/boxmap/trace.tsv + histogram
"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, ROOT
from elf_funcs import funcs, fn_of
from box_sites import track, step, dest, ARGS

COPY = {0x28FE70: 'CString=', 0x28FC90: 'CString=', 0x290740: 'CString.Format', 0x1359C0: 'sprintf',
        0x129320: 'strcpy', 0x28FD30: 'CString=', 0x2904A0: 'CString+=', 0x28FDA0: 'CString=CString'}
GETBUF = {0x290150, 0x28D0B0}
MSG = {0x2130B0, 0x213160, 0x213240}
# callees that read the string but do not keep it: keep scanning
PASS = {0x1290A8, 0x129438, 0x28D040, 0x28FC00, 0x28FA90}
ALIAS = {0x1C0FA0: 0x152210, 0x1C0F40: 0x1520E0, 0x1C0F00: 0x151EC0, 0x1C0FC0: 0x152750, 0x152D40: 0x152750,
         0x150430: 0x152000, 0x150400: 0x152000}

def a0_expr(im, call):
    """instruction that sets a0 for the jal at call (delay slot or up to 12 before)."""
    for va in [call + 4] + [call - 4 * k for k in range(1, 13)]:
        w = im.word(va)
        if dest(w) == 4:
            return w
    return None

def same_dest_expr(w, ex):
    """w computes the same value as ex (into any reg)?"""
    if ex is None:
        return False
    op, opx = w >> 26, ex >> 26
    if op != opx:
        return False
    if op in (9, 0x19):   # addiu / daddiu: same rs, imm
        return (w >> 21) & 31 == (ex >> 21) & 31 and w & 0xFFFF == ex & 0xFFFF
    if op == 0:           # move
        f = w & 0x3F
        if f in (0x21, 0x25, 0x2D) and (ex & 0x3F) in (0x21, 0x25, 0x2D):
            a = {(w >> 21) & 31, (w >> 16) & 31} - {0}
            b = {(ex >> 21) & 31, (ex >> 16) & 31} - {0}
            return a == b and len(a) == 1
    if op == 0x23:        # lw (pointer to CString kept in memory)
        return (w >> 21) & 31 == (ex >> 21) & 31 and w & 0xFFFF == ex & 0xFFFF
    return False

def loads_from(w, ex):
    """w = lw rX, imm(base) where ex = addiu a0, base, imm (char* inside a CString)."""
    if ex is None or ex >> 26 != 9 or w >> 26 != 0x23:
        return False
    return (w >> 21) & 31 == (ex >> 21) & 31 and w & 0xFFFF == ex & 0xFFFF

def follow_dest(im, starts, call, limit=160):
    """after a copy call at `call`, find the next jal consuming the destination."""
    ex = a0_expr(im, call)
    if ex is None:
        return None, None, 'noexpr', None
    exreg = None
    if ex >> 26 == 0 and (ex & 0x3F) in (0x21, 0x25, 0x2D):
        s = ((ex >> 21) & 31) or ((ex >> 16) & 31)
        if 16 <= s <= 23 or s == 30:
            exreg = s
    f = fn_of(starts, call)
    i = starts.index(f)
    end = starts[i + 1] if i + 1 < len(starts) else call + 4 * limit
    obj, strs = set(), set()      # regs holding the object / its char*
    va = call + 8
    while va < min(end, call + 4 * limit):
        w = im.word(va)
        op = w >> 26
        if op == 3:
            ds = im.word(va + 4)
            obj, strs = upd(ds, obj, strs, ex, exreg)
            callee = (w & 0x3FFFFFF) << 2
            ho = sorted(r for r in obj if r in ARGS)
            hs = sorted(r for r in strs if r in ARGS)
            if callee in GETBUF and 4 in obj:
                c, r, how = track(im, starts, va)
                if isinstance(c, int):
                    return c, r, 'getbuf', va
                return None, None, 'getbuf-' + how, va
            if callee in COPY and (ho == [4] and not hs):
                ho = []          # our object is the destination: overwritten (other branch), skip
            if (ho or hs) and callee not in PASS:
                reg = ARGS[(hs or ho)[0]]
                return callee, reg, 'obj' if ho else 'str', va
            obj &= {16, 17, 18, 19, 20, 21, 22, 23, 28, 29, 30}
            strs &= {16, 17, 18, 19, 20, 21, 22, 23, 28, 29, 30}
            va += 8
            continue
        if op == 0 and (w & 0x3F) == 9:   # jalr: virtual call
            ho = sorted(r for r in obj | strs if r in ARGS and r != 4)
            if ho:
                return 'jalr', ARGS[ho[0]], 'jalr', va
        obj, strs = upd(w, obj, strs, ex, exreg)
        va += 4
    return None, None, 'far', None

def upd(w, obj, strs, ex, exreg):
    d = dest(w)
    if d is None or d == 0:
        return obj, strs
    obj, strs = set(obj), set(strs)
    if same_dest_expr(w, ex) or (exreg is not None and w >> 26 == 0 and (w & 0x3F) in (0x21, 0x25, 0x2D)
                                 and exreg in ((w >> 21) & 31, (w >> 16) & 31) and 0 in ((w >> 21) & 31, (w >> 16) & 31)):
        obj.add(d); strs.discard(d)
        return obj, strs
    if loads_from(w, ex):
        strs.add(d); obj.discard(d)
        return obj, strs
    obj = step(w, obj)
    strs = step(w, strs)
    return obj, strs

def resolve(im, starts, site, outer, depth=0):
    """-> (final sink, chain list)"""
    c, r, how = track(im, starts, site)
    chain = []
    callat = None
    while True:
        if not isinstance(c, int):
            chain.append(str(c or how))
            return (c if c == 'jalr' else '-'), chain, how
        if c in ALIAS:
            r = {(0x1C0FA0, 'a1'): 'a0', (0x150430, 'a2'): 'a2', (0x150400, 'a2'): 'a2'}.get((c, r), r)
            c = ALIAS[c]
        chain.append('%x' % c)
        last_reg = r
        if c in MSG:
            # find the outer call: the next Msg jal after site in sites table
            nxt = outer.get(c, {})
            return 'msgarg', chain, how
        if c in COPY and depth < 4:
            # locate the copy call address: scan forward from site for jal c
            va = callat or site + 8
            while im.word(va) >> 26 != 3 or ALIAS.get((im.word(va) & 0x3FFFFFF) << 2, (im.word(va) & 0x3FFFFFF) << 2) != c:
                va += 4
                if va > site + 4 * 200:
                    return '-', chain, 'lostcopy'
            c2, r2, h2, at = follow_dest(im, starts, va)
            chain.append(h2)
            if not isinstance(c2, int):
                chain.append(str(c2))
                return (c2 if c2 == 'jalr' else '-'), chain, h2
            c, r, callat, depth = c2, r2, at, depth + 1
            continue
        return '%x:%s' % (c, r), chain, how

def main():
    im = Img('jp')
    starts, calls = funcs(im)
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'notes/survey/elf/msgcalls_jp.tsv'))][1:]
    out, hist = [], collections.Counter()
    for site, api, mid, fn in rows:
        s = int(site, 16)
        sink, chain, how = resolve(im, starts, s, {})
        out.append([site, api, mid, fn, sink, '>'.join(chain)])
    # Msg-in-Msg: inherit the sink of the next Msg call that consumes it
    bysite = {int(o[0], 16): o for o in out}
    for o in out:
        if o[4] == 'msgarg':
            s = int(o[0], 16)
            # the consuming Msg jal: first Msg jal after s
            va = s + 8
            while va < s + 400:
                w = im.word(va)
                if w >> 26 == 3 and ((w & 0x3FFFFFF) << 2) in MSG:
                    break
                va += 4
            t = bysite.get(va)
            o[5] += '>outer %x' % va
            o[4] = 'msgarg:' + (t[4] if t else '?')
    for o in out:
        hist[o[4]] += 1
    d = os.path.join(ROOT, 'notes/boxmap')
    open(os.path.join(d, 'trace.tsv'), 'w').write('site\tapi\tid\tfn\tsink\tchain\n' + '\n'.join('\t'.join(o) for o in out) + '\n')
    for c, n in hist.most_common(80):
        print('%6d  %s' % (n, c))

if __name__ == '__main__':
    main()
