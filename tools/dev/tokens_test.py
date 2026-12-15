"""Run the name-token expander of tools/tokens.py in unicorn (MIPS64 LE) and compare with
tokens.expand (incl. the no-break space between surname and given name).
usage: tokens_test.py"""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import unicorn as U
from unicorn import mips_const as M
import elfseg, tokens

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
elf = bytearray(open(os.path.join(ROOT, 'extract/jp/SLPM_656.73'), 'rb').read())
seg = elfseg.Segment()
entries = {10: (tokens.SURNAME, b'Zhuge'), 11: (tokens.GIVEN, b'Liang'), 12: (tokens.PLAIN, b'Kongming'),
           400: (tokens.SURNAME, b"Cao"), 401: (tokens.GIVEN, b"Cao"), 7000: (tokens.GIVEN, b"Xuande"),
           16040: (tokens.READING, b"Zhuge Liang")}
ex = tokens.Expander(elf, seg, entries, 16100)
buf = seg.reserve(tokens.BUF, 4)
RET = 0x200000

def run(text):
    mu = U.Uc(U.UC_ARCH_MIPS, U.UC_MODE_MIPS64 | U.UC_MODE_LITTLE_ENDIAN)
    mu.mem_map(0x1700000, 0x200000)
    mu.mem_map(RET, 0x1000)
    mu.mem_write(elfseg.BASE, bytes(seg.data))
    src = 0x1880000
    mu.mem_write(src, text + b'\0')
    mu.reg_write(M.UC_MIPS_REG_V0, src)
    mu.reg_write(M.UC_MIPS_REG_V1, buf)
    mu.reg_write(M.UC_MIPS_REG_RA, RET)
    mu.emu_start(ex.routine, RET, count=200000)
    v0 = mu.reg_read(M.UC_MIPS_REG_V0)
    return bytes(mu.mem_read(v0, tokens.BUF)).split(b'\0')[0]

parts = [tokens.token(i) for i in (10, 11, 12, 400, 401, 7000, 13, 16040)] + [
    b'the ', b'army ', b' ', b'\x82\xa0', b'\x8a\xbf', b'\x1b[25m', b'\n', b'!', b'\x85\x40']
random.seed(9)
bad = 0
for n in range(400):
    t = b''.join(random.choice(parts) for _ in range(random.randint(0, 30)))
    got, want = run(t), tokens.expand(t, entries)
    if got != want:
        bad += 1
        if bad < 4:
            print('MISMATCH', t, '\n got', got, '\nwant', want)
assert tokens.expand(tokens.token(10) + tokens.token(11), entries) == b'Zhuge\xa0Liang'
print('400 cases, %d mismatches' % bad)
