#!/usr/bin/env python3
"""Segment map of a G_*.S9 / GR_TRI file: LZ chunks (validated by decoding) and raw gaps.
map_file(path) -> list of (kind, offset, length, info) ; kind 'lz' info=(type,outsize) / 'raw' / 'zero'."""
import sys, os, pickle, hashlib
sys.path.insert(0, os.path.dirname(__file__))
import gfx_s9lz as lz
CACHE = 'notes/survey/gfx/cache'
def try_chunk(d, o):
    if not lz.is_chunk(d, o): return None
    t, n, m, l = lz.header(d, o)
    if l - m > 2 * n + 64 or m - 16 > n // 8 + 64 + 16: return None
    try: out, used = lz.decode(d, o)
    except Exception: return None
    if len(out) != n: return None
    return out, used
def map_file(path):
    os.makedirs(CACHE, exist_ok=True)
    d = open(path, 'rb').read()
    key = CACHE + '/' + hashlib.sha1(d).hexdigest()[:16] + '.pkl'
    if os.path.exists(key): return d, pickle.load(open(key, 'rb'))
    segs = []; o = 0; raw0 = None
    def flush(end):
        nonlocal raw0
        if raw0 is not None and end > raw0:
            blk = d[raw0:end]
            e = len(blk.rstrip(b'\0'))
            if e: segs.append(('raw', raw0, e, None))
            if e < len(blk): segs.append(('zero', raw0 + e, len(blk) - e, None))
        raw0 = None
    while o < len(d):
        r = try_chunk(d, o)
        if r:
            flush(o)
            out, used = r
            segs.append(('lz', o, used, (lz.header(d, o)[0], len(out), out)))
            o += (used + 7) & ~7
        else:
            if raw0 is None: raw0 = o
            o += 8
    flush(len(d))
    pickle.dump(segs, open(key, 'wb'))
    return d, segs
if __name__ == '__main__':
    for p in sys.argv[1:]:
        d, segs = map_file(p)
        print('==', p, len(d))
        # compress runs of lz
        i = 0
        while i < len(segs):
            k, o, n, inf = segs[i]
            if k == 'lz':
                j = i
                while j + 1 < len(segs) and segs[j + 1][0] == 'lz' and segs[j + 1][3][1] == inf[1]: j += 1
                print('  %08x lz x%d out 0x%x (types %s) .. %08x' % (o, j - i + 1, inf[1], ''.join(str(s[3][0]) for s in segs[i:j + 1])[:40], segs[j][1] + segs[j][2]))
                i = j + 1
            else:
                print('  %08x %s 0x%x' % (o, k, n)); i += 1
