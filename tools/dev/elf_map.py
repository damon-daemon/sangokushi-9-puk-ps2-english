"""jr ra / jal density per 64 KB of an image -> code vs data layout. usage: elf_map.py IMG"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img
im = Img(sys.argv[1])
h = {}
tg = []
for va in range(im.base, im.end - 3, 4):
    w = im.word(va); k = va >> 16
    h.setdefault(k, [0, 0, 0])
    if w == 0x03E00008: h[k][0] += 1
    if w >> 26 == 3 and im.base <= (w & 0x3FFFFFF) << 2 < im.end: h[k][1] += 1; tg.append((w & 0x3FFFFFF) << 2)
    if w == 0: h[k][2] += 1
for k in sorted(h): print('%08x jr_ra %4d jal %5d zero_words %5d' % (k << 16, *h[k]))
print('jal targets %x..%x' % (min(tg), max(tg)))
