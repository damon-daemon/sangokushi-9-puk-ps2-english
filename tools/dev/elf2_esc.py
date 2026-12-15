"""elf2_esc.py: functions that test a byte against ESC 0x1B/0x1A and also against letters ([, C, F, B, m, b, s, u)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img
from elf_funcs import funcs, fn_of
im = Img('jp'); starts, calls = funcs(im)
h = {}
for va in range(im.base, im.code_end, 4):
    w = im.word(va); op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
    if ((op in (9, 0xD) and rs == 0) or op in (0xA, 0xB, 0xE)): h.setdefault(fn_of(starts, va), set()).add(imm)
for f, s in sorted((k or 0, v) for k, v in h.items()):
    if 0x1B in s or 0x1A in s:
        l = [c for c in '[CFBHKkmbsu' if ord(c) in s]
        if ('[' in l or len(set(l) & set('CFB')) >= 2): print('fn %x callers %d: %s%s' % (f, len(calls.get(f, [])), '1A ' if 0x1a in s else '', ''.join(l)))
