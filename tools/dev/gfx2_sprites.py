#!/usr/bin/env python3
"""Sprite records (0x30 bytes: +0 id, +4..+C ?, +10 u0 v0 u1 v1, +20 CLUT slot, +24 texture index (dynamic lists), +28 next).
Static groups 0x428DE0 {texture, count, ptr}; dynamic lists = arguments of 0x29AEB0(count, ptr).
usage: gfx2_sprites.py [jp|us] -> prints all groups; import: groups(which)"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, s16
def recs(im, ptr, n):
    out = []
    for i in range(n):
        w = struct.unpack_from('<12I', im.d, ptr - im.base + 0x30 * i)
        out.append(w)
    return out
def dyn_lists(im, fn):
    """(site, count, ptr) for every jal fn with a0 = imm, a1 = lui/addiu"""
    out = []
    for site in im.calls(fn):
        a0 = a1 = None; hi = {}
        for va in list(range(site - 40, site, 4)) + [site + 4]:
            w = im.word(va); op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
            if op == 0x0F: hi[rt] = imm << 16
            elif op == 9 and rs == 0 and rt == 4: a0 = imm
            elif op == 9 and rt == 5 and rs in hi: a1 = hi[rs] + s16(imm)
        out.append((site, a0, a1))
    return out
if __name__ == '__main__':
    w = sys.argv[1] if len(sys.argv) > 1 else 'jp'
    im = Img(w)
    if w == 'jp':
        for g in range(6):
            t, n, p = struct.unpack_from('<3I', im.d, 0x428de0 - im.base + 12 * g)
            print('== static group tex %d count %d at %x' % (t, n, p))
            for r in recs(im, p, n) if p else []:
                print('  id %5x  rect %4d %4d %4d %4d  clut %3x  +4 %x %x %x  +24 %x %x' % (r[0], r[4], r[5], r[6], r[7], r[8], r[1], r[2], r[3], r[9], r[10]))
        for site, n, p in dyn_lists(im, 0x29aeb0):
            print('== dynamic list site %x count %s at %x' % (site, n, p or 0))
            for r in recs(im, p, n) if p and n else []:
                print('  id %5x  rect %4d %4d %4d %4d  clut %3x  +4 %x %x %x  tex %x %x' % (r[0], r[4], r[5], r[6], r[7], r[8], r[1], r[2], r[3], r[9], r[10]))
