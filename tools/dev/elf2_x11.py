"""elf2_x11.py: sites that multiply by 11 (sll r,x,2; addu r,r,x; sll r,r,1; addu d,r,x) and what feeds them
(a preceding jal within 6 instructions: strlen 0x129438, CString len 0x28D040, MeasureCells 0x260540, other),
plus the /11 magic 0x2E8BA2E9. Output: notes/survey/elf2/x11_sites.tsv"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img
from elf_funcs import funcs, fn_of
im = Img('jp'); starts, calls = funcs(im)
NAMES = {0x129438: 'strlen', 0x28D040: 'CString.len', 0x260540: 'Measure', 0x29FB70: 'LineCount'}
rows = []
for va in range(im.base, im.code_end - 16, 4):
    w0, w1, w2, w3 = (im.word(va + i) for i in (0, 4, 8, 12))
    def f(w): return w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, (w >> 6) & 31, w & 63
    a, b, c, d = f(w0), f(w1), f(w2), f(w3)
    if a[0] == 0 and a[5] == 0 and a[4] == 2 and w0 != 0:
        x, r = a[2], a[3]; stage = 0; hit = False
        for i in range(4, 40, 4):
            q = f(im.word(va + i))
            if stage == 0 and q[0] == 0 and q[5] == 0x21 and q[3] in (r,) + tuple(range(2, 26)) and {q[1], q[2]} == {r, x}: r2 = q[3]; stage = 1
            elif stage == 1 and q[0] == 0 and q[5] == 0 and q[4] == 1 and q[2] == r2 and im.word(va + i) != 0: r3 = q[3]; stage = 2
            elif stage == 2 and q[0] == 0 and q[5] == 0x21 and {q[1], q[2]} == {r3, x}: hit = True; break
            elif q[0] in (2, 3) : break
        if hit:
            src = 'other'
            for back in range(4, 36, 4):
                wj = im.word(va - back)
                if wj >> 26 == 3:
                    t = (wj & 0x3FFFFFF) << 2; src = NAMES.get(t, 'call %x' % t); break
            rows.append((va, fn_of(starts, va) or 0, 'x11', src))
    if w0 == 0x3C022E8B or (w0 >> 16 == 0x3C02 | 0 and False): pass
    if (w0 >> 26) == 0x0F and (w0 & 0xFFFF) == 0x2E8B and (w1 >> 26) == 0x0D and (w1 & 0xFFFF) == 0xA2E9:
        rows.append((va, fn_of(starts, va) or 0, '/11', ''))
out = os.path.join(os.path.dirname(__file__), '../../notes/survey/elf2/x11_sites.tsv')
with open(out, 'w') as fo:
    fo.write('site\tfn\tkind\tfed_by\n')
    for r in rows: fo.write('%x\t%x\t%s\t%s\n' % r)
import collections
c = collections.Counter((r[2], r[3] if not r[3].startswith('call') else 'call other') for r in rows)
for k, v in c.most_common(): print(v, k)
for r in rows:
    if r[3] in ('strlen', 'CString.len') or r[2] == '/11': print('%x fn %x %s %s' % r)
