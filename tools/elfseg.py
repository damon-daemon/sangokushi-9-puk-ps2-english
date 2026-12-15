"""English data segment: code and data the patches need, loaded at the end of the BSS.

The ELF has two PT_LOAD program headers; the second (at _end = 0x17FD800) is empty.
Filling it makes the loader place our bytes right after the BSS. The libc heap starts at
_end, so it is moved past the segment:

  0x1001D0/0x1001D8  lui/addiu a0 = _end   SetupHeap syscall (0x3D): heap start
  0x3EE5F4           word = _end           libc sbrk's heap pointer

The BSS clear (0x10011C-0x100128) still ends at 0x17FD800; its loop tests before it stores.
The segment bytes are appended to the ELF file (after the section headers, which no loader
reads), so the file grows by the segment size.

Budget: heap = 0x17FD800..0x1F00000 (stack base) = 7.0 MB, used by every `new` and by the
message files (M_MSG + 0x1000, M_RTDN + 0x1000). LIMIT keeps the segment small.
"""
import struct, sys, os

sys.path.insert(0, os.path.dirname(__file__))
import asm

BASE = 0x17FD800
FOFF, VBASE = 0x80, 0x100000
HEAP_SITES = [(0x1001D0, 0x1001D8, 'a0')]
HEAP_WORDS = [0x3EE5F4]
LIMIT = BASE + 0x80000                    # 512 KB
LOAD = 1                                  # index of the empty PT_LOAD

class Segment:
    def __init__(self, base=BASE):
        self.base, self.data = base, bytearray()

    @property
    def end(self):
        return self.base + len(self.data)

    def add(self, b, align=4):
        self.data.extend(bytes(-len(self.data) % align))
        addr = self.end
        self.data.extend(b)
        return addr

    def code(self, lines):
        """Assemble lines (asm.assemble listing) at the end of the segment; returns the address."""
        self.data.extend(bytes(-len(self.data) % 4))
        return self.add(asm.assemble(self.end, lines))

    def reserve(self, n, align=4):
        """Address of n zero bytes (filled later with put)."""
        return self.add(bytes(n), align)

    def put(self, addr, b):
        o = addr - self.base
        assert 0 <= o and o + len(b) <= len(self.data)
        self.data[o:o + len(b)] = b

def patch(elf, vaddr, b):
    o = vaddr - VBASE + FOFF
    elf[o:o + len(b)] = b

def word(elf, vaddr):
    return struct.unpack_from('<I', elf, vaddr - VBASE + FOFF)[0]

def apply(elf, seg):
    """Append the segment to the ELF file, point the empty PT_LOAD at it, move the heap.
    Returns the new heap start."""
    if not seg.data:
        return BASE
    phoff = struct.unpack_from('<I', elf, 0x1C)[0]
    phnum = struct.unpack_from('<H', elf, 0x2C)[0]
    assert phnum == LOAD + 1
    at = phoff + 32 * LOAD
    p = struct.unpack_from('<8I', elf, at)
    assert p[0] == 1 and p[2] == BASE and p[4] == 0 and p[5] == 0, 'PT_LOAD %d is not the empty one at _end' % LOAD
    elf.extend(bytes(-len(elf) % 0x80))
    off = len(elf)
    elf.extend(seg.data)
    size = len(seg.data)
    struct.pack_into('<8I', elf, at, 1, off, BASE, BASE, size, size, 7, 0x10)
    end = (BASE + size + 0xFF) & ~0xFF
    assert end <= LIMIT, 'English segment too big: ends 0x%X, limit 0x%X' % (end, LIMIT)
    for lui, addiu, reg in HEAP_SITES:
        assert elf[lui - VBASE + FOFF:][:4] == asm.assemble(lui, [('lui', reg, asm.hi(BASE))]), 'heap lui changed'
        assert elf[addiu - VBASE + FOFF:][:4] == asm.assemble(addiu, [('addiu', reg, reg, asm.lo(BASE))]), 'heap addiu changed'
        patch(elf, lui, asm.assemble(lui, [('lui', reg, asm.hi(end))]))
        patch(elf, addiu, asm.assemble(addiu, [('addiu', reg, reg, asm.lo(end))]))
    for va in HEAP_WORDS:
        assert word(elf, va) == BASE
        patch(elf, va, struct.pack('<I', end))
    return end
