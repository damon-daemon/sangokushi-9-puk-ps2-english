"""Run the ending-centring hook (tools/vwf.py ending()) with the game's own code around it
(0x28611C .. 0x286168 in CMessageCtrl 0x2860D0) in unicorn and compare the number of
prepended spaces with vwf.centre_pad. usage: ending_test.py"""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import unicorn as U
from unicorn import mips_const as M
import elfseg, vwf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
elf = bytearray(open(os.path.join(ROOT, 'extract/jp/SLPM_656.73'), 'rb').read())
seg = elfseg.Segment()
vwf.apply(elf, seg)

def run(text, cells):
    mu = U.Uc(U.UC_ARCH_MIPS, U.UC_MODE_MIPS64 | U.UC_MODE_LITTLE_ENDIAN)
    mu.ctl_set_cpu_model(M.UC_CPU_MIPS64_VR5432)      # MIPS IV: movn / movz
    mu.mem_map(0x100000, 0x400000)
    mu.mem_write(0x100000, bytes(elf[0x80:0x80 + 0x3F0000]))
    mu.mem_map(0x1700000, 0x200000)
    mu.mem_write(elfseg.BASE, bytes(seg.data))
    sp, obj = 0x18F0000, 0x1880000
    mu.mem_write(sp + 0x50, text + b'\0')
    mu.mem_write(obj + 0xDA4, (cells & 0xFFFFFFFF).to_bytes(4, 'little'))
    mu.reg_write(M.UC_MIPS_REG_SP, sp)
    mu.reg_write(M.UC_MIPS_REG_S3, obj)
    mu.reg_write(M.UC_MIPS_REG_S2, 0x1890000)
    stop = {0x286168: 'pad', 0x2861B0: 'none'}
    pc = 0x28611C
    mu.hook_add(U.UC_HOOK_CODE, lambda uc, a, s, d: uc.emu_stop() if a in stop else None)
    mu.emu_start(pc, 0, count=100000)
    at = mu.reg_read(M.UC_MIPS_REG_PC)
    assert mu.reg_read(M.UC_MIPS_REG_SP) == sp
    return -1 if stop[at] == 'none' else mu.reg_read(M.UC_MIPS_REG_S3)

words = [b'Lord', b'Cao', b'Cao,', b'the', b'empire', b'is', b'one', b'again.', b'WWWW', b'illi', b'184',
         b'\x82\xa0\x82\xa2', b'\x1b[25m', b'\x1b[b']
random.seed(5)
bad = 0
for n in range(500):
    t = b' '.join(random.choice(words) for _ in range(random.randint(0, 16)))
    want = vwf.centre_pad(t.replace(b'\x1b[25m', b'').replace(b'\x1b[b', b'').decode('cp932'))
    got = run(t, 58)
    if got != want and not (want <= 0 and got <= 0):
        bad += 1
        if bad < 4:
            print('MISMATCH', t, got, want)
print('500 cases, %d mismatches' % bad)
t = b'The land is at peace.'
print('example: %r -> %d FIG (%d px text, %d px slack)' % (t, run(t, 58), vwf.width(t.decode()), 638 - vwf.width(t.decode())))
