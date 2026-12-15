"""Run the wrap stub of tools/wrap.py in unicorn (MIPS64 LE) and compare with wrap.lay_out.
usage: wrap_test.py"""
import os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import unicorn as U
from unicorn import mips_const as M
import elfseg, vwf, wrap

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
elf = bytearray(open(os.path.join(ROOT, 'extract/jp/SLPM_656.73'), 'rb').read())
seg = elfseg.Segment()
table = seg.add(vwf.TABLE, 4)
width = wrap.apply(elf, seg, table)
call = int.from_bytes(elf[wrap.SPLIT_CALL - 0x100000 + 0x80:][:4], 'little')
stub = (call & 0x3FFFFFF) << 2
bushou = (int.from_bytes(elf[wrap.BUSHOU_CALLS[0] - 0x100000 + 0x80:][:4], 'little') & 0x3FFFFFF) << 2

def run(text, speech=False):
    mu = U.Uc(U.UC_ARCH_MIPS, U.UC_MODE_MIPS64 | U.UC_MODE_LITTLE_ENDIAN)
    mu.mem_map(0x1700000, 0x200000)
    mu.mem_map(0x200000, 0x100000)
    data = bytes(seg.data)
    mu.mem_write(elfseg.BASE, data)
    src = 0x1880000
    mu.mem_write(src, text + b'\0')
    mu.reg_write(M.UC_MIPS_REG_SP, 0x18F0000)
    for r, v in ((M.UC_MIPS_REG_A1, 3), (M.UC_MIPS_REG_A2, 16), (M.UC_MIPS_REG_A3, 0x801),
                 (M.UC_MIPS_REG_T0, 0x1890000), (M.UC_MIPS_REG_RA, 0x246FB8)):
        mu.reg_write(r, v)
    if speech:       # the ctor stub sets WIDTH, then jumps to the base ctor
        mu.emu_start(bushou, wrap.BASE_CTOR, count=100)
    mu.reg_write(M.UC_MIPS_REG_A0, src)
    mu.emu_start(stub, wrap.SPLITTER, count=200000)
    assert mu.reg_read(M.UC_MIPS_REG_PC) == wrap.SPLITTER
    regs = [mu.reg_read(r) for r in (M.UC_MIPS_REG_A1, M.UC_MIPS_REG_A2, M.UC_MIPS_REG_A3,
                                      M.UC_MIPS_REG_T0, M.UC_MIPS_REG_RA, M.UC_MIPS_REG_SP)]
    assert regs == [3, 16, 0x801, 0x1890000, 0x246FB8, 0x18F0000], regs
    a0 = mu.reg_read(M.UC_MIPS_REG_A0)
    out = bytes(mu.mem_read(a0, 0x1000)).split(b'\0')[0]
    w = int.from_bytes(mu.mem_read(width, 4), 'little')
    assert w == wrap.NARRATION, w
    return out

words = [b'Lord', b'Cao', b'Cao,', b'the', b'armies', b'of', b'Yuan', b'Shao', b'gather', b'at', b'Guandu.',
         b'\x1b[25m', b'\x1b[b', b'\x82\xa0\x82\xa2', b'WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW', b'\n', b'\x08',
         b'illi', b'1234', b'Xiahou', b'Dun!']
random.seed(9)
bad = 0
for n in range(400):
    t = b' '.join(random.choice(words) for _ in range(random.randint(0, 60)))
    sp = n % 2 == 1
    got, want = run(t, sp), wrap.lay_out(t, wrap.SPEECH if sp else wrap.NARRATION)
    if got != want:
        bad += 1
        if bad < 4:
            print('MISMATCH', sp, t, '\n got', got, '\nwant', want)
print('400 cases, %d mismatches' % bad)

# second hook: the byte-count splitter 0x241BE0 (apply_cells), with stand-ins for the CString calls
from asm import assemble
cells = wrap.apply_cells(elf, seg, table)
def run_cells(text, n):
    mu = U.Uc(U.UC_ARCH_MIPS, U.UC_MODE_MIPS64 | U.UC_MODE_LITTLE_ENDIAN)
    mu.mem_map(0x1700000, 0x200000)
    mu.mem_map(0x200000, 0x100000)
    mu.mem_write(elfseg.BASE, bytes(seg.data))
    mu.mem_write(wrap.CSTR_GET, assemble(wrap.CSTR_GET, [('jr', 'ra'), ('lw', 'v0', 0, 'a0')]))
    mu.mem_write(wrap.CSTR_SET, assemble(wrap.CSTR_SET, [('jr', 'ra'), ('sw', 'a1', 0, 'a0')]))
    src, obj = 0x1880000, 0x1890000
    mu.mem_write(src, text + b'\0')
    mu.mem_write(obj, src.to_bytes(4, 'little'))
    mu.reg_write(M.UC_MIPS_REG_SP, 0x18F0000)
    for r, v in ((M.UC_MIPS_REG_A0, obj), (M.UC_MIPS_REG_A1, n), (M.UC_MIPS_REG_A2, 1),
                 (M.UC_MIPS_REG_A3, 0), (M.UC_MIPS_REG_S0, 77), (M.UC_MIPS_REG_S1, 88),
                 (M.UC_MIPS_REG_RA, 0x26C864)):
        mu.reg_write(r, v)
    mu.emu_start(cells, 0x26C864, count=200000)       # (the j at CELL_SPLIT is in the ELF only)
    assert [mu.reg_read(r) for r in (M.UC_MIPS_REG_S0, M.UC_MIPS_REG_S1, M.UC_MIPS_REG_SP)] == [77, 88, 0x18F0000]
    out = bytes(mu.mem_read(int.from_bytes(mu.mem_read(obj, 4), 'little'), 0x1000)).split(b'\0')[0]
    assert mu.reg_read(M.UC_MIPS_REG_V0) == out.count(b"\n") + 1, (mu.reg_read(M.UC_MIPS_REG_V0), out)
    return out

bad = 0
for n in range(400):
    t = b' '.join(random.choice(words[:-5] + words[-4:]) for _ in range(random.randint(0, 60)))
    c = (wrap.BIO, 32, 20)[n % 3]
    got, want = run_cells(t, c), wrap.lay_out(t, c if c >= 0x100 else c * wrap.CELL)
    if got != want:
        bad += 1
        if bad < 4:
            print('MISMATCH', c, t, '\n got', got, '\nwant', want)
print('cells: 400 cases, %d mismatches' % bad)

# third stub: bounded copy of a biography into the person's 0x98-byte field (apply_biocopy)
copy = wrap.apply_biocopy(elf, seg)
def run_copy(text):
    mu = U.Uc(U.UC_ARCH_MIPS, U.UC_MODE_MIPS64 | U.UC_MODE_LITTLE_ENDIAN)
    mu.mem_map(0x1700000, 0x200000)
    mu.mem_write(elfseg.BASE, bytes(seg.data))
    src, dst = 0x1880000, 0x1890000
    mu.mem_write(src, text + b'\0')
    mu.mem_write(dst, b'\xEE' * 0x200)
    mu.reg_write(M.UC_MIPS_REG_A0, dst)
    mu.reg_write(M.UC_MIPS_REG_A1, src)
    mu.reg_write(M.UC_MIPS_REG_RA, 0x1000)
    mu.mem_map(0, 0x2000)
    mu.emu_start(copy, 0x1000, count=10000)
    m = bytes(mu.mem_read(dst, 0x200))
    assert m[0x98:] == b'\xEE' * (0x200 - 0x98), 'overflow'
    return m.split(b'\0')[0]
bad = 0
for n in range(300):
    t = b' '.join(random.choice(words[:-5] + words[-4:]) for _ in range(random.randint(0, 40)))
    t = t.replace(b'\x1b[25m', b'x').replace(b'\x1b[b', b'yy')
    if n % 7 == 0:
        t = t.replace(b' ', b'')
    got, want = run_copy(t), wrap.cut_bio(t)
    if got != want:
        bad += 1
        if bad < 4:
            print('MISMATCH', t, '\n got', got, '\nwant', want)
print('biocopy: 300 cases, %d mismatches' % bad)
