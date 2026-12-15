"""Rough layout of each image: last `jr ra`, jal targets histogram, SJIS string density per 64 KB."""
import sys, os, struct, re
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img
SJ = re.compile(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\xa1-\xdf\n]){2,}\x00')
for n in sys.argv[1:]:
    im = Img(n)
    d = im.d
    last = max(o for o in range(0, len(d) - 3, 4) if d[o:o+4] == b'\x08\x00\xe0\x03')
    print(n, 'base %x end %x last jr ra %x' % (im.base, im.end, im.base + last))
    hist = {}
    for m in SJ.finditer(d):
        s = m.group()
        if not re.search(rb'[\x81-\x9f\xe0-\xea]', s): continue
        try: s[:-1].decode('cp932')
        except Exception: continue
        hist.setdefault(m.start() >> 16, [0, 0]); h = hist[m.start() >> 16]; h[0] += 1; h[1] += len(s)
    for k in sorted(hist): print('  %08x: %5d strings %7d bytes' % (im.base + (k << 16), *hist[k]))
