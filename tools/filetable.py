"""The virtual file table in the ELF: 184 records of 32 bytes {u64 name pointer, u64 start
LBA, u64 end LBA, u64 sector count} at vaddr 0x42D0B0. The game opens everything through a
record (by address or index, never by name) and reads by absolute LBA, so a file can live
anywhere on the disc once its record says so. Read sizes are another matter: most callers
pass their own byte count (SIZES), which must be patched when the file grows.
"""
import struct

import asm

VBASE, FOFF = 0x100000, 0x80
TABLE, COUNT = 0x42D0B0, 184

def off(vaddr):
    return vaddr - VBASE + FOFF

def records(elf):
    """{name ('M_MSG.S9', 'GR_TRI1/G_PHCLER.S9'): (record vaddr, lba, sectors)}"""
    out = {}
    for i in range(COUNT):
        va = TABLE + 32 * i
        p, a, b, n = struct.unpack_from('<4Q', elf, off(va))
        assert b - a + 1 == n, 'file table record %d' % i
        name = bytes(elf[off(p):off(p) + 64]).split(b'\0')[0].decode('ascii')
        out[name.lstrip('\\').split(';')[0].replace('\\', '/')] = (va, a, n)
    return out

def set_record(elf, vaddr, lba, n):
    struct.pack_into('<3Q', elf, off(vaddr) + 8, lba, lba + n - 1, n)

def set_const(elf, lui, ori, value):
    """Rewrite a `lui r,hi` / `ori r2,r,lo` pair (the instructions may be apart)."""
    a, b = struct.unpack_from('<I', elf, off(lui))[0], struct.unpack_from('<I', elf, off(ori))[0]
    assert a >> 26 == 0x0F and b >> 26 == 0x0D, 'not lui/ori at 0x%X/0x%X' % (lui, ori)
    struct.pack_into('<I', elf, off(lui), a & 0xFFFF0000 | value >> 16)
    struct.pack_into('<I', elf, off(ori), b & 0xFFFF0000 | value & 0xFFFF)

def get_const(elf, lui, ori):
    a, b = struct.unpack_from('<I', elf, off(lui))[0], struct.unpack_from('<I', elf, off(ori))[0]
    assert a >> 26 == 0x0F and b >> 26 == 0x0D, 'not lui/ori at 0x%X/0x%X' % (lui, ori)
    return (a & 0xFFFF) << 16 | b & 0xFFFF

# member -> (clean byte count, [(lui, ori)] sites that all hold it): buffer size + read size.
# M_MSG / M_RTDN: malloc(size + 0x1000) in 0x1535C0, whole-file read in 0x211040.
# M_RTDN's lui at 0x153604 also feeds the unused-looking a2 (0x138CC) of the same call.
SIZES = {
    'M_MSG.S9': (0xD6800, [(0x1535CC, 0x1535E8), (0x21104C, 0x211054)]),
    'M_RTDN.S9': (0x14000, [(0x153604, 0x153618), (0x211048, 0x211050)]),
}

def set_size(elf, name, size):
    """Make the loader read `size` bytes (rounded up to 0x800) of a member."""
    size = (size + 0x7FF) & ~0x7FF
    if name in SIZES:
        clean, sites = SIZES[name]
        for lui, ori in sites:
            assert get_const(elf, lui, ori) == clean, '%s size constant at 0x%X' % (name, lui)
            set_const(elf, lui, ori, size)
    else:
        raise KeyError('no size constants known for ' + name)
    return size
