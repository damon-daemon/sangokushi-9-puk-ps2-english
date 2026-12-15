"""Strict SJIS/ASCII string scan of an image -> notes/survey/elf/strings_<img>.tsv (vaddr, bytes, kind, text).
Strict: preceded by NUL (or at a 4-aligned address), valid cp932, JP = >=2 double-byte chars;
ASCII (for us / debug) = >=4 printable chars. usage: elf_strings.py IMG [lo hi]"""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, ROOT
PAT = re.compile(rb'(?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc]|[\x20-\x7e\xa1-\xdf\n\x1b\t])+\x00')
def scan(im, lo=None, hi=None, minascii=4):
    d = im.d; lo = lo or im.base; hi = hi or im.end
    out = []
    for m in PAT.finditer(d, lo - im.base, hi - im.base):
        o = m.start()
        if o and d[o-1] != 0: continue
        s = m.group()[:-1]
        try: t = s.decode('cp932')
        except Exception: continue
        nd = len(re.findall(rb'[\x81-\x9f\xe0-\xfc][\x40-\xfc]', s))
        if nd >= 2 or (nd == 1 and len(s) == 2 and o % 4 == 0): kind = 'J'
        elif nd == 0 and len(s) >= minascii and re.fullmatch(rb'[\x20-\x7e\n\t]+', s): kind = 'A'
        else: continue
        out.append((im.base + o, len(s), kind, t))
    return out
if __name__ == '__main__':
    im = Img(sys.argv[1]); a = [int(x, 0) for x in sys.argv[2:]]
    out = scan(im, *a)
    p = os.path.join(ROOT, 'notes/survey/elf/strings_%s.tsv' % sys.argv[1])
    with open(p, 'w') as f:
        for va, n, k, t in out: f.write('%08x\t%d\t%s\t%s\n' % (va, n, k, t.replace('\n', '\\n').replace('\x1b', '\\e').replace('\t', '\\t')))
    import collections
    for kind in 'JA':
        h = collections.Counter(); b = collections.Counter()
        for va, n, k, t in out:
            if k == kind: h[va >> 16] += 1; b[va >> 16] += n + 1
        print(kind, sum(h.values()), sum(b.values()))
        print('  ' + ' '.join('%x:%d' % (k << 16, v) for k, v in sorted(h.items()) if v >= 20))
