#!/usr/bin/env python3
"""Dump every picture of the G_*.S9 files (JP/US) as PNG sheets under notes/survey/gfx/{jp,us}/.
Blobs = LZ chunks (gfx_s9lz) + raw regions split with the ELF offset tables (RAWSPLIT, found with gfx_tables.py).
Pixel blobs are 8bpp, row-major, not swizzled; dimensions are NOT stored (code/tables in the ELF) -> guessed from the
blob size (DIMS). CLUT blobs = n x 0x400 (RGBA, alpha 0..0x80, CSM1 order: swap entries 8-15 <-> 16-23 of each 32).
Which CLUT belongs to which picture is in the code -> this tool picks the CLUT of the same file that gives the
smoothest picture (heuristic, good enough to read text)."""
import sys, os, struct, glob
sys.path.insert(0, os.path.dirname(__file__))
import gfx_map
from PIL import Image
OUT = 'notes/survey/gfx'
ONLY = set()
FIXCLUT = {'G_SYSTEM': 4}   # multi-palette atlases: one representative CLUT instead of the heuristic
DIMS = {0x80000: (1024, 512), 0x90000: ('pages', 3, 3), 0x60000: ('pages', 3, 2), 0x40000: (512, 512), 0x20000: (512, 256), 0x10000: (256, 256),
        0x8000: (256, 128), 0x5000: (160, 128), 0x2400: (96, 96), 0xF0000: (1024, 960), 0xec00: (256, 236), 0xa800: (256, 168)}
DIMS_F = {'G_Z_DYNA': {0x20000: ('pages', 2, 1)}, 'G_STILL2': {0x20000: ('pages', 2, 1)}, 'G_START2': {0x40000: ('pages', 2, 2), 0x20000: ('pages', 2, 1)}, 'G_TITLE': {0x40000: ('pages', 2, 2)}}
# raw regions: file -> list of offsets (from the ELF tables), None = whole
RAWSPLIT = {'jp': {
 'G_START1': [0, 0x80000, 0x100000, 0x110000, 0x11ec00, 0x11f400],
 'G_SYSTEM': [0, 0x12000, 0x22000] + [0x42000 + i * 0x10000 for i in range(22)],
 'G_STILL3': [i * 0x10000 for i in range(43)],
 'G_LOGO': [0, 0x80000], 'G_START3': [0, 0x40000], 'G_START4': [0, 0x40000]},
 'us': {
 'G_START1': [0, 0x80000, 0x100000, 0x110000, 0x11e400, 0x11ec00],
 'G_SYSTEM': [0, 0x10000, 0x20000] + [0x40000 + i * 0x10000 for i in range(22)],
 'G_STILL3': [i * 0x10000 for i in range(29)],
 'G_LOGO': [0, 0x80000], 'G_START3': [0, 0x40000], 'G_START4': [0, 0x40000]}}
_T = {}
def tables(which):
    if which not in _T:
        import gfx_tables
        res, files = gfx_tables.match(which)
        t = {}
        for o, vals, best in res:
            if best and len(vals) >= 4: t.setdefault(best[0], set()).update(vals)
        _T[which] = t
    return _T[which]
def unswap(pal):
    out = bytearray(pal)
    for b in range(0, 256, 32):
        out[(b + 8) * 4:(b + 16) * 4], out[(b + 16) * 4:(b + 24) * 4] = pal[(b + 16) * 4:(b + 24) * 4], pal[(b + 8) * 4:(b + 16) * 4]
    return bytes(out)
def is_clut(b):
    if len(b) % 0x400 or len(b) > 0x20000 or not b: return False
    a = b[3::4]
    if any(x > 0x80 for x in a) or b[3] != 0: return False
    return sum(1 for x in a if x == 0x80) > len(a) * 0.5 or b[:3] in (b'\xff\xff\xff', b'\0\xf8\0', b'\0\xff\0', b'\0\xd0\0')
def blobs(path):
    name = os.path.basename(path)[:-3]; which = path.split('/')[1]
    d, segs = gfx_map.map_file(path)
    cutset = set(tables(which).get(name, ())) | set(RAWSPLIT[which].get(name, ()))
    out = []
    for k, o, n, inf in segs:
        if k == 'lz': out.append((o, 'lz%d' % inf[0], inf[2]))
        elif k == 'raw':
            cuts = sorted(set([o] + [c for c in cutset if o < c < o + n])) + [o + n]
            for a, b in zip(cuts, cuts[1:]):
                blob = d[a:b]
                if not any(blob): continue
                if len(blob) % 0x400 and len(blob) > 0x100:      # zero tail was stripped by the mapper
                    pad = blob + bytes(-len(blob) % 0x400)
                    if is_clut(pad) or len(pad) in DIMS: blob = pad
                out.append((a, 'raw', blob))
    return out
def smooth(pix, w, pal, step):
    """neighbour colour difference / difference between far-apart pixels (lower = more picture-like)"""
    s = 0; t = 1; far = (len(pix) // 2 + 977) | 1; n = len(pix)
    for i in range(0, n - w - 1, step):
        a = pix[i] * 4; b = pix[i + 1] * 4; c = pix[i + w] * 4; e = pix[(i + far) % n] * 4
        s += abs(pal[a] - pal[b]) + abs(pal[a + 1] - pal[b + 1]) + abs(pal[a + 2] - pal[b + 2])
        s += abs(pal[a] - pal[c]) + abs(pal[a + 1] - pal[c + 1]) + abs(pal[a + 2] - pal[c + 2])
        t += abs(pal[a] - pal[e]) + abs(pal[a + 1] - pal[e + 1]) + abs(pal[a + 2] - pal[e + 2])
    return (s + 50) / (t + 1) if t > step_min(n, step) else 1e9
def step_min(n, step):
    return (n // step) * 6      # average far difference must be at least 6 (rejects flat/black CLUTs)
def render(pix, w, h, pal, alpha=False):
    im = Image.frombytes('P', (w, h), pix[:w * h].ljust(w * h, b'\0'))
    p = []
    for i in range(256): p += [pal[i * 4], pal[i * 4 + 1], pal[i * 4 + 2]]
    im.putpalette(p)
    return im.convert('RGB')
def render_pages(pix, cols, rows, pal):
    """picture stored as consecutive 256x256 pages (row-major inside a page), laid out cols x rows"""
    out = Image.new('RGB', (cols * 256, rows * 256))
    for i in range(cols * rows):
        out.paste(render(pix[i * 0x10000:(i + 1) * 0x10000], 256, 256, pal), ((i % cols) * 256, (i // cols) * 256))
    return out
def cluts_of(bl):
    cl = []
    for o, k, b in bl:
        if is_clut(b):
            for i in range(0, len(b), 0x400): cl.append(('%x+%d' % (o, i // 0x400), unswap(b[i:i + 0x400])))
    return cl
def pick(pix, w, cl):
    if not cl: return None, bytes(sum(([i, i, i, 0x80] for i in range(256)), []))
    step = max(1, len(pix) // 3000) | 1
    best = min(cl, key=lambda c: smooth(pix, w, c[1], step))
    return best
def dump(which):
    os.makedirs('%s/%s' % (OUT, which), exist_ok=True)
    rep = open('%s/members_%s%s.txt' % (OUT, which, '_part' if ONLY else ''), 'w')
    for path in sorted(glob.glob('extract/%s/pk/G_*.S9' % which)):
        name = os.path.basename(path)[:-3]
        if name in ('G_FACE',) or (ONLY and name not in ONLY): continue
        bl = blobs(path); cl = cluts_of(bl)
        ims = []
        for idx, (o, k, b) in enumerate(bl):
            if is_clut(b):
                rep.write('%s %3d @%07x %s size %x CLUT x%d\n' % (name, idx, o, k, len(b), len(b) // 0x400)); continue
            dim = DIMS_F.get(name, {}).get(len(b)) or DIMS.get(len(b))
            if not dim:
                rep.write('%s %3d @%07x %s size %x ?\n' % (name, idx, o, k, len(b))); continue
            paged = dim[0] == 'pages'
            w, h = (256, len(b) // 256) if paged else dim
            cn, pal = cl[FIXCLUT[name]] if name in FIXCLUT else pick(b, w, cl)
            im = render_pages(b, dim[1], dim[2], pal) if paged else render(b, w, h, pal)
            rep.write('%s %3d @%07x %s size %x %dx%d%s clut %s\n' % (name, idx, o, k, len(b), im.width, im.height, ' (256x256 pages)' if paged else '', cn))
            ims.append((idx, im))
        # sheets: group by size, max sheet 2048 wide
        groups = {}
        for idx, im in ims: groups.setdefault(im.size, []).append((idx, im))
        for (w, h), lst in groups.items():
            cols = max(1, 2048 // w); per = cols * max(1, 2048 // (h + 12))
            for s in range(0, len(lst), per):
                part = lst[s:s + per]
                sheet = Image.new('RGB', (min(cols, len(part)) * w, ((len(part) + cols - 1) // cols) * (h + 12)), (40, 0, 60))
                from PIL import ImageDraw
                dr = ImageDraw.Draw(sheet)
                for i, (idx, im) in enumerate(part):
                    x, y = (i % cols) * w, (i // cols) * (h + 12)
                    sheet.paste(im, (x, y + 12)); dr.text((x + 2, y), '#%d' % idx, fill=(255, 255, 0))
                sheet.save('%s/%s/%s_%dx%d_%d.png' % (OUT, which, name, w, h, part[0][0]))
        print(name, len(bl), 'blobs', len(cl), 'cluts', len(ims), 'pictures'); sys.stdout.flush()
    rep.close()
if __name__ == '__main__':
    args = sys.argv[1:] or ['jp']
    ONLY.update(a for a in args if a.startswith('G_'))
    for w in args:
        if not w.startswith('G_'): dump(w)
