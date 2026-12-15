"""Box map, step 1: where does the expanded string of each Msg call go?

For every call site of the three Msg APIs (notes/survey/elf/msgcalls_jp.tsv) follow v0 forward
(register moves, straight-line, fall-through at branches) to the first jal that takes it as an
argument. -> notes/boxmap/sites.tsv (site, api, id, fn, sink callee, arg reg, how).
usage: box_sites.py            write the TSV, print a histogram of sinks
"""
import collections, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, ROOT
from elf_funcs import funcs, fn_of

ARGS = {4: 'a0', 5: 'a1', 6: 'a2', 7: 'a3', 8: 't0', 9: 't1', 10: 't2', 11: 't3'}
SAVED = set(range(16, 24)) | {28, 29, 30}

def dest(w):
    op, rt, rd, f = w >> 26, (w >> 16) & 31, (w >> 11) & 31, w & 0x3F
    if op == 0:
        return None if f in (8, 9, 0x18, 0x19, 0x1A, 0x1B, 0x0C, 0x0D) else rd
    if op == 0x1C:
        return rd
    if op in (8, 9, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x18, 0x19, 0x1A, 0x1B, 0x1E) or 0x20 <= op <= 0x27 or op == 0x37:
        return rt
    return None

def track(im, starts, site, limit=80):
    """-> (callee, arg reg, how) for the string returned by the jal at site."""
    f = fn_of(starts, site)
    i = starts.index(f)
    end = starts[i + 1] if i + 1 < len(starts) else site + 4 * limit
    live, stored = {2}, None
    va = site + 8
    steps = 0
    while f <= va < end and steps < 2 * limit:
        steps += 1
        w = im.word(va)
        op, rs, rt, rd, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, w & 0x3F
        if op == 4 and rs == 0 and rt == 0:           # unconditional b: delay slot, then follow
            live = step(im.word(va + 4), live)
            if not live:
                return None, None, stored or 'lost'
            va = va + 4 + 4 * ((w & 0xFFFF) - 0x10000 if w & 0x8000 else (w & 0xFFFF))
            continue
        if op == 3:                                   # jal: delay slot first
            ds = im.word(va + 4)
            live = step(ds, live)
            callee = (w & 0x3FFFFFF) << 2
            hit = sorted(r for r in live if r in ARGS)
            if hit:
                return callee, ARGS[hit[0]], 'call' if not stored else 'call+stored'
            live &= SAVED
            if not live:
                return None, None, stored or 'lost'
            va += 8
            continue
        if op == 0 and fn == 9:                       # jalr (virtual call): like jal
            live = step(im.word(va + 4), live)
            if any(r in ARGS and r != 4 for r in live):
                return 'jalr', None, 'call'
            live &= SAVED
            if not live:
                return None, None, stored or 'lost'
            va += 8
            continue
        if op == 2 or (op == 0 and fn == 8):          # j / jr
            return None, None, stored or 'end'
        if op in (0x2B, 0x3F, 0x1F) and rt in live:   # sw / sd / sq
            stored = 'stored'
        live = step(w, live)
        if not live:
            return None, None, stored or 'lost'
        va += 4
    return None, None, stored or 'far'

def step(w, live):
    op, rs, rt, rd, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, w & 0x3F
    d = dest(w)
    if d is None or d == 0:
        return live
    move = op == 0 and fn in (0x21, 0x25, 0x2D) and (rs == 0 or rt == 0)
    src = rs if rt == 0 else rt
    out = set(live)
    if move and src in live:
        out.add(d)
    else:
        out.discard(d)
    return out

def main():
    im = Img('jp')
    starts, calls = funcs(im)
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'notes/survey/elf/msgcalls_jp.tsv'))][1:]
    out, hist = [], collections.Counter()
    for site, api, mid, fn in rows:
        callee, reg, how = track(im, starts, int(site, 16))
        c = '%x' % callee if isinstance(callee, int) else (callee or '-')
        out.append('\t'.join([site, api, mid, fn, c, reg or '-', how]))
        hist[c] += 1
    d = os.path.join(ROOT, 'notes/boxmap')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'sites.tsv'), 'w').write('site\tapi\tid\tfn\tsink\treg\thow\n' + '\n'.join(out) + '\n')
    for c, n in hist.most_common(60):
        print('%6d  %s (%d callers)' % (n, c, len(calls.get(int(c, 16), [])) if c not in ('-', 'jalr') else 0))

if __name__ == '__main__':
    main()
