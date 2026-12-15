"""elf2_imm.py IMG hexvalue [hexvalue..] : code sites with `addiu/ori r,zero,imm` / xori / slti(u) imm, grouped by function."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, REG
from elf_funcs import funcs, fn_of
im = Img(sys.argv[1]); starts, calls = funcs(im)
vals = [int(x, 16) for x in sys.argv[2:]]
h = {}
for va in range(im.base, im.code_end, 4):
    w = im.word(va); op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
    if imm in vals and ((op in (9, 0xD) and rs == 0) or op in (0xA, 0xB, 0xE)):
        h.setdefault(fn_of(starts, va), []).append('%x:%s=%x' % (va, {9: 'li', 0xD: 'li', 0xA: 'slti', 0xB: 'sltiu', 0xE: 'xori'}[op], imm))
for f, v in sorted((k or 0, v) for k, v in h.items()): print('fn %x (callers %d): %s' % (f, len(calls.get(f, [])), ' '.join(v[:12])))
