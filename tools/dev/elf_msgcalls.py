"""Message API call sites and how the id is passed -> notes/survey/elf/msgcalls_IMG.tsv (site, api, id or '?', fn).
usage: elf_msgcalls.py IMG api_addr:idreg [...]   (idreg: a0/a1/a2)"""
import sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, s16, ROOT
from elf_funcs import funcs, fn_of
im = Img(sys.argv[1]); starts, calls = funcs(im)
R = {'a0': 4, 'a1': 5, 'a2': 6}
rows = []; st = collections.Counter()
for spec in sys.argv[2:]:
    api, reg = spec.split(':'); api = int(api, 16); reg = R[reg]
    for site in calls.get(api, []):
        val = None; f = fn_of(starts, site)
        # delay slot first, then walk back
        for va in [site + 4] + list(range(site - 4, max(f, site - 4 * 24) - 4, -4)):
            w = im.word(va); op, rs, rt, rd, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, w & 0xFFFF
            if op in (9, 0xD) and rt == reg:
                if rs == 0: val = imm if op == 0xD else s16(imm)
                elif rs == reg:  # lui+ori
                    for vb in range(va - 4, va - 40, -4):
                        w2 = im.word(vb)
                        if w2 >> 26 == 0xF and (w2 >> 16) & 31 == reg: val = ((w2 & 0xFFFF) << 16) + (imm if op == 0xD else s16(imm)); break
                else: val = None
                break
            if op == 0xF and rt == reg: val = imm << 16; break
            if op == 0 and rd == reg and (w & 0x3F) in (0x21, 0x25, 0x2D): break   # move from another reg
            if op in (0x23, 0x25, 0x21, 0x37) and rt == reg: break                 # loaded from memory
            if va != site + 4 and (op in (2, 3) or (op == 0 and (w & 0x3F) in (8, 9))): break
        st[(api, 'imm' if val is not None else 'var')] += 1
        rows.append('%08x\t%x\t%s\t%x' % (site, api, ('%d' % (val & 0x7FFFFFFF) + ('R' if val & 0x80000000 else '')) if val is not None else '?', f))
open(os.path.join(ROOT, 'notes/survey/elf/msgcalls_%s.tsv' % im.name), 'w').write('site\tapi\tid\tfn\n' + '\n'.join(sorted(rows)) + '\n')
for k, v in sorted(st.items()): print('%x %s %d' % (k[0], k[1], v))
ids = [int(r.split('\t')[2].rstrip('R')) for r in rows if r.split('\t')[2] != '?']
print('distinct ids', len(set(ids)), 'min', min(ids), 'max', max(ids))
