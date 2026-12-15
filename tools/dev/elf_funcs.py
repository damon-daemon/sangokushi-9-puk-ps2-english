"""Function map: jal targets + starts after `jr ra`/padding, size, caller count.
usage: elf_funcs.py IMG  -> notes/survey/elf/funcs_IMG.tsv (vaddr, size, ncallers, first callers)
       import: funcs(im) -> sorted starts, calls dict;  fn_of(starts, va)"""
import sys, os, bisect
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, ROOT
SINIT = {'jp': (0x465000, 0x477000), 'us': (0x403000, 0x412000)}
def funcs(im):
    calls = {}
    rng = [(im.base, im.code_end), SINIT[im.name]]
    for lo, hi in rng:
        for va in range(lo, hi, 4):
            w = im.word(va)
            if w >> 26 == 3: calls.setdefault((w & 0x3FFFFFF) << 2, []).append(va)
    starts = set(t for t in calls if im.base <= t < im.code_end)
    for lo, hi in rng:
        va = lo
        while va < hi:
            if im.word(va) == 0x03E00008:
                n = va + 8
                while n < hi and im.word(n) == 0: n += 4
                # only accept if next looks like a prologue or is 8/16-aligned start
                if n < hi: starts.add(n)
            va += 4
    return sorted(starts), calls
def fn_of(starts, va):
    i = bisect.bisect_right(starts, va) - 1
    return starts[i] if i >= 0 else None
if __name__ == '__main__':
    im = Img(sys.argv[1]); starts, calls = funcs(im)
    with open(os.path.join(ROOT, 'notes/survey/elf/funcs_%s.tsv' % im.name), 'w') as f:
        f.write('vaddr\tsize\tncallers\tfirst_callers\n')
        for i, s in enumerate(starts):
            e = starts[i + 1] if i + 1 < len(starts) else s
            c = calls.get(s, [])
            f.write('%08x\t%x\t%d\t%s\n' % (s, e - s, len(c), ' '.join('%x' % x for x in c[:6])))
    print(len(starts), 'functions;', sum(len(c) for c in calls.values()), 'jal sites;', len(calls), 'jal targets')
    top = sorted(calls.items(), key=lambda kv: -len(kv[1]))[:40]
    print(' '.join('%x:%d' % (k, len(v)) for k, v in top))
