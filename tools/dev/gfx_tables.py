#!/usr/bin/env python3
"""Find the u32 offset tables of the G_*.S9 files in the ELF (ascending runs starting with 0)."""
import struct, sys, os, glob
sys.path.insert(0, os.path.dirname(__file__))
import gfx_map
def runs(elf, lo=0x2A0000):
    d = open(elf, 'rb').read(); out = []
    o = lo
    while o + 8 <= len(d):
        a, b = struct.unpack_from('<II', d, o)
        if a == 0 and 16 <= b < 0x800000:
            vals = [0, b]; p = o + 8
            while p + 4 <= len(d):
                v = struct.unpack_from('<I', d, p)[0]
                if vals[-1] < v < 0x800000: vals.append(v); p += 4
                else: break
            if len(vals) >= 3 or b >= 0x800:
                out.append((o, vals)); o = p; continue
        o += 4
    return out
def match(which='jp'):
    elf = {'jp': 'extract/jp/SLPM_656.73', 'us': 'extract/us/SLUS_208.79'}[which]
    rs = runs(elf, 0x2A0000 if which == 'jp' else 0x250000)
    files = {}
    for p in sorted(glob.glob('extract/%s/pk/G_*.S9' % which)):
        d, segs = gfx_map.map_file(p)
        starts = set(s[1] for s in segs if s[0] != 'zero')
        files[os.path.basename(p)[:-3]] = (len(d), starts, segs)
    res = []
    for o, vals in rs:
        best = None
        for name, (size, starts, segs) in files.items():
            if vals[-1] >= size: continue
            hit = sum(1 for v in vals if v in starts)
            lzn = sum(1 for s in segs if s[0] == 'lz')
            if lzn and hit >= max(2, len(vals) * 0.6):
                if not best or hit > best[1]: best = (name, hit)
        res.append((o, vals, best))
    return res, files
if __name__ == '__main__':
    w = sys.argv[1] if len(sys.argv) > 1 else 'jp'
    res, files = match(w)
    for o, vals, best in res:
        if best:
            print('%06x n=%3d last=%07x -> %s (%d chunk starts hit)' % (o, len(vals), vals[-1], best[0], best[1]))
    print('-- unmatched candidates (n>=4, 16-aligned)')
    for o, vals, best in res:
        if not best and len(vals) >= 4 and all(v % 16 == 0 for v in vals):
            print('%06x n=%3d %s' % (o, len(vals), ' '.join('%x' % v for v in vals[:8])), '... %x' % vals[-1])
