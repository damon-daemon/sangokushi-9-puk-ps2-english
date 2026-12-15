#!/usr/bin/env python3
"""Scene texture tables: virtual GetTextureTable(this, &ptr, &count) (vtable +0x70; called by 0x251DF0) = tiny functions
'*a1 = table; *a2 = count'. Entry 20 bytes: {VRAM word address (0 = allocate), log2 w, log2 h, bpp, flag (4bpp: 1 = PSMT4HH,
2 = PSMT4HL; 8bpp: >0 = PSMT8H)}. Prints every table found."""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, s16
from elf_funcs import funcs
im = Img('jp'); starts, calls = funcs(im)
seen = {}
for s in starts:
    hi = {}; val = {}; ptr = cnt = None
    for va in range(s, s + 4 * 10, 4):
        w = im.word(va); op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        if op == 0x0F: hi[rt] = imm << 16
        elif op == 9 and rs in hi: val[rt] = hi[rs] + s16(imm)
        elif op == 9 and rs == 0: val[rt] = imm
        elif op == 0x2B and rs == 5 and imm == 0 and rt in val: ptr = val[rt]
        elif op == 0x2B and rs == 6 and imm == 0 and rt in val: cnt = val[rt]
        elif w == 0x03E00008:
            w = im.word(va + 4); op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
            if op == 0x2B and rs == 6 and imm == 0 and rt in val: cnt = val[rt]
            break
        elif op in (2, 3) or (op == 0 and (w & 0x3F) == 9): break
    if ptr and cnt and 0x3F0000 < ptr < 0x493D00 and cnt < 64:
        seen.setdefault((ptr, cnt), []).append(s)
for (ptr, cnt), fns in sorted(seen.items()):
    print('table %x count %d (fn %s)' % (ptr, cnt, ' '.join('%x' % f for f in fns)))
    for i in range(cnt):
        a, w, h, b, f = struct.unpack_from('<5I', im.d, ptr - im.base + 20 * i)
        print('  tex %2d addr %6x  %4dx%-4d %2dbpp flag %d' % (i, a, 1 << w, 1 << h, b, f))
