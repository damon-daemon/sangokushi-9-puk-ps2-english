#!/usr/bin/env python3
"""Side-by-side JP/US crops of the differing region of changed blobs -> notes/survey/gfx/pairs/NAME_jpN_usM.png
usage: gfx_pair.py NAME jpidx usidx [width] [clutindex]"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import gfx_dump as g
from PIL import Image
def main(name, ji, ui, w=None, ci=None):
    os.makedirs('notes/survey/gfx/pairs', exist_ok=True)
    res = []
    for which, idx in (('jp', ji), ('us', ui)):
        bl = g.blobs('extract/%s/pk/%s.S9' % (which, name)); cl = g.cluts_of(bl)
        b = bl[idx][2]
        dim = g.DIMS_F.get(name, {}).get(len(b)) or g.DIMS[len(b)]
        ww, hh = (256, len(b) // 256) if dim[0] == 'pages' else dim
        if w: ww, hh = w, len(b) // w
        if ci is not None and cl: pal = cl[min(ci, len(cl) - 1)][1]
        else: pal = g.pick(b, ww, cl)[1]
        res.append((b, ww, hh, g.render(b, ww, hh, pal)))
    (a, w1, h1, ia), (b, w2, h2, ib) = res
    box = None
    if len(a) == len(b):
        xs = [i % w1 for i in range(len(a)) if a[i] != b[i]]; ys = [i // w1 for i in range(len(a)) if a[i] != b[i]]
        if xs: box = (max(0, min(xs) - 4), max(0, min(ys) - 4), min(w1, max(xs) + 5), min(h1, max(ys) + 5))
    if box: ia, ib = ia.crop(box), ib.crop(box)
    horiz = ia.width < ia.height
    out = Image.new('RGB', (ia.width + ib.width + 4, max(ia.height, ib.height)) if horiz else (max(ia.width, ib.width), ia.height + ib.height + 4), (255, 0, 255))
    out.paste(ia, (0, 0)); out.paste(ib, (ia.width + 4, 0) if horiz else (0, ia.height + 4))
    p = 'notes/survey/gfx/pairs/%s_jp%d_us%d.png' % (name, ji, ui); out.save(p); print(p, 'diff box', box, out.size)
if __name__ == '__main__':
    a = sys.argv
    main(a[1], int(a[2]), int(a[3]), int(a[4]) if len(a) > 4 and a[4] != '-' else None, int(a[5]) if len(a) > 5 else None)
