#!/usr/bin/env python3
"""G_FACE.S9: 0x2000-byte slots, each 84x92 8bpp (7,728 B, row-major) + 464 zero bytes; no CLUT in the file
(rendered grey). JP 870 slots, US 680. -> notes/survey/gfx/{jp,us}/G_FACE_n.png"""
import sys
from PIL import Image
for which in ('jp', 'us'):
    d = open('extract/%s/pk/G_FACE.S9' % which, 'rb').read(); n = len(d) // 0x2000
    bad = [i for i in range(n) if d[i * 0x2000 + 7728:(i + 1) * 0x2000].strip(b'\0')]
    print(which, 'len % 0x2000 =', len(d) % 0x2000, 'slots with non-zero padding:', len(bad), bad[:5])
    per = 24 * 10
    for s in range(0, n, per):
        im = Image.new('L', (24 * 84, ((min(per, n - s) + 23) // 24) * 92))
        for i in range(s, min(n, s + per)):
            im.paste(Image.frombytes('L', (84, 92), d[i * 0x2000:i * 0x2000 + 7728]), (((i - s) % 24) * 84, ((i - s) // 24) * 92))
        im.save('notes/survey/gfx/%s/G_FACE_%d.png' % (which, s))
    print(which, n, 'faces')
j = open('extract/jp/pk/G_FACE.S9', 'rb').read(); u = open('extract/us/pk/G_FACE.S9', 'rb').read()
same = sum(1 for i in range(680) if j[i * 0x2000:(i + 1) * 0x2000] == u[i * 0x2000:(i + 1) * 0x2000])
us = set(u[i * 0x2000:(i + 1) * 0x2000] for i in range(680))
print('same slot content', same, '/680; JP faces present anywhere in US:', sum(1 for i in range(870) if j[i * 0x2000:(i + 1) * 0x2000] in us))
