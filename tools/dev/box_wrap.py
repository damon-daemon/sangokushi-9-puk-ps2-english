"""Box map, step 2b: id wrappers. A Msg call whose id is the wrapper's own a0 (e.g. 0x3D1DA0(id, officer, flags)
-> Msg -> 0x152210 in the trial stories) gets its ids from the wrapper's callers (immediate a0 before the jal).
Nested wrappers (0x3D1F80 passes base+k) are followed one level (base immediate + k).
usage: box_wrap.py   -> notes/boxmap/wrapsites.tsv (caller site, wrapper, id, inner site), summary
"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, ROOT, s16
from elf_funcs import funcs, fn_of
from box_sites import dest

def a0_from_entry(im, f, site):
    """is a0 at the Msg jal `site` the function's incoming a0 (directly, via a saved reg, or +k)? -> k or None"""
    regs = {4: 0}            # reg -> offset from incoming a0
    va = f
    while va <= site + 4:
        w = im.word(va)
        if va == site:       # the jal itself: check delay slot first
            ds = im.word(site + 4)
            regs = step(ds, regs)
            return regs.get(4)
        op = w >> 26
        if op == 3:
            regs = {r: k for r, k in regs.items() if 16 <= r <= 23 or r == 30}
        elif op in (4, 5, 1, 2) or (op == 0 and (w & 0x3F) in (8, 9)):
            pass             # branches: keep straight-line view
        else:
            regs = step(w, regs)
        if not regs:
            return None
        va += 4
    return None

def step(w, regs):
    d = dest(w)
    if d is None or d == 0:
        return regs
    op, rs, rt, f = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0x3F
    out = dict(regs)
    out.pop(d, None)
    if op == 0 and f in (0x21, 0x25, 0x2D) and (rs == 0 or rt == 0):
        src = rs or rt
        if src in regs:
            out[d] = regs[src]
    elif op in (9, 0x19) and rs in regs:
        out[d] = regs[rs] + s16(w & 0xFFFF)
    return out

def imm_a0(im, call, reg=4):
    """immediate (or None) loaded into reg just before the jal at call (delay slot or <= 10 back)"""
    for va in [call + 4] + [call - 4 * k for k in range(1, 11)]:
        w = im.word(va)
        if dest(w) == reg:
            op, rs = w >> 26, (w >> 21) & 31
            if op in (9, 0xD, 0x19) and rs == 0:
                return w & 0xFFFF, None
            if op == 0 and (w & 0x3F) in (0x21, 0x25, 0x2D):
                return None, ((w >> 21) & 31) or ((w >> 16) & 31)
            if op in (9, 0x19):
                return None, ('add', rs, s16(w & 0xFFFF))
            return None, None
        if w >> 26 == 3 and va != call:
            return None, None
    return None, None

def main():
    im = Img('jp')
    starts, calls = funcs(im)
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'notes/boxmap/trace.tsv'))][1:]
    wrappers = {}                                   # wrapper fn -> [(inner site, k, sink)]
    for s, api, mid, fn, sink, chain in rows:
        if mid != '?':
            continue
        site = int(s, 16)
        f = fn_of(starts, site)
        k = a0_from_entry(im, f, site)
        if k is not None:
            wrappers.setdefault(f, []).append((site, k, sink))
    out = []
    # level 2: wrappers of wrappers (callers that pass their own a0 + k)
    level = dict((f, [(s, k, sk, None) for s, k, sk in v]) for f, v in wrappers.items())
    for rnd in range(2):
        new = {}
        for f, inner in level.items():
            for c in calls.get(f, []):
                v, how = imm_a0(im, c)
                cf = fn_of(starts, c)
                if v is not None:
                    for s, k, sk, via in inner:
                        out.append((c, f, v + k, s, sk, via))
                else:
                    kk = a0_from_entry(im, cf, c)
                    if kk is not None and cf not in wrappers:
                        new.setdefault(cf, []).extend((s, k + kk, sk, '%x' % f) for s, k, sk, via in inner)
        level = new
    with open(os.path.join(ROOT, 'notes/boxmap/wrapsites.tsv'), 'w') as fo:
        fo.write('site\twrapper\tid\tinner_site\tsink\tvia\n')
        for c, f, v, s, sk, via in out:
            fo.write('%08x\t%x\t%d\t%x\t%s\t%s\n' % (c, f, v, s, sk, via or ''))
    h = collections.Counter((('%x' % f), sk) for c, f, v, s, sk, via in out)
    for (f, sk), n in h.most_common():
        print('%6d  wrapper %s -> %s (%d callers)' % (n, f, sk, len(calls.get(int(f, 16), []))))
    print(len(set(x[2] for x in out)), 'distinct ids')

if __name__ == '__main__':
    main()
