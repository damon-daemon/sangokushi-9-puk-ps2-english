"""Bigger stack buffers for sprintf: English is longer than the Japanese it replaces.

The game formats many labels with sprintf (0x1359C0) into small stack buffers (8-32 bytes,
sized for a few kanji), e.g. the scenario-list tabs: sprintf(sp+0xA0, "%s%s", "Historical",
"Scenarios") into 16 bytes at the top of a 0xB0 frame -> overwrites the caller's frame and
crashes (found by bisecting tl/elfstr, 2026-12-12).

Fix, for every sprintf whose destination is `addiu a0, sp, X` with less than ROOM bytes up to
the next stack offset the function uses (or its frame end):
  - the function's frame grows by NEW bytes per such buffer (every `addiu sp, sp, -N` /
    `addiu sp, sp, N` of the function),
  - every sp-relative instruction of the function (addiu rt, sp, imm / load / store) with imm
    in [X, X + room) gets imm - X + (old frame + k * NEW): the buffer moves into the new space
    above the old frame, nothing else moves.
Function bounds: back from the call to its `addiu sp, sp, -N` (CodeWarrior puts it first),
forward to the last `jr ra` before the next one. Refused (reported) if the function moves fp
from sp, reads incoming stack arguments (offset >= frame), or has an odd prologue / epilogue
count.

  stackbuf.py            audit: the calls, their rooms and formats
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(__file__))
import elfseg
from elfstr import _writes

SPRINTF = 0x1359C0
CODE = (0x100000, 0x3EFBE0)        # all code (PUK screens live at 0x37xxxx-0x3Axxxx)
ROOM = 0x80                        # buffers smaller than this grow
NEW = 0x100                        # new size of each

def _s16(x):
    return x - 0x10000 if x & 0x8000 else x

class Code:
    def __init__(self, elf):
        self.elf = elf

    def w(self, va):
        return elfseg.word(self.elf, va)

    def is_pro(self, va):
        x = self.w(va)
        return x >> 16 == 0x27BD and _s16(x & 0xFFFF) < 0

    def bounds(self, at):
        """(start, end) of the function holding `at`."""
        st = at
        while not self.is_pro(st):
            st -= 4
        nxt = at + 4
        while not self.is_pro(nxt):
            nxt += 4
        end = nxt
        while self.w(end - 8) != 0x03E00008:      # jr ra (+ delay slot)
            end -= 4
        return st, end

    def frame(self, st, end):
        """(size, {offset}, problems) of the function."""
        size, offs, bad = -_s16(self.w(st) & 0xFFFF), set(), []
        pro = epi = 0
        for a in range(st, end, 4):
            x = self.w(a)
            op, rs, rt, imm = x >> 26, (x >> 21) & 31, (x >> 16) & 31, x & 0xFFFF
            if op == 0x09 and rs == 29 and rt == 29:
                if _s16(imm) == -size:
                    pro += 1
                elif _s16(imm) == size:
                    epi += 1
                else:
                    bad.append('sp += %d at %x' % (_s16(imm), a))
            elif rs == 29 and (op == 0x09 or 0x20 <= op <= 0x3F):
                offs.add(_s16(imm))
            elif op == 0 and (x & 0x3F) in (0x21, 0x25, 0x2D) and 29 in (rs, rt):
                bad.append('copies sp at %x' % a)
        if pro != 1 or not epi:
            bad.append('prologue %d, epilogues %d' % (pro, epi))
        if any(o >= size for o in offs):
            bad.append('reads incoming stack arguments')
        return size, offs, bad

def calls(elf):
    """[(call va, buffer offset)] of sprintf calls with a stack destination."""
    c, out = Code(elf), []
    jal = 0x0C000000 | SPRINTF >> 2
    for a in range(CODE[0], CODE[1], 4):
        if c.w(a) != jal:
            continue
        dst = None
        for p in list(range(a - 40, a, 4)) + [a + 4]:
            y = c.w(p)
            if _writes(y) == 4:
                dst = _s16(y & 0xFFFF) if y >> 26 == 0x09 and (y >> 21) & 31 == 29 else None
        if dst is not None:
            out.append((a, dst))
    return out

def plan(elf):
    """{function start: (end, size, [(offset, room)])} of the buffers to grow; [problems]."""
    c, funcs, errors = Code(elf), {}, []
    for a, dst in calls(elf):
        st, end = c.bounds(a)
        size, offs, bad = c.frame(st, end)
        room = min([o for o in offs if o > dst] + [size]) - dst
        if room >= ROOM:
            continue
        if bad:
            errors.append('sprintf %x (fn %x, buffer sp+0x%x, %d bytes): %s' % (a, st, dst, room, '; '.join(bad)))
            continue
        f = funcs.setdefault(st, (end, size, []))
        if (dst, room) not in f[2]:
            f[2].append((dst, room))
    return funcs, errors

def apply(elf, clean):
    """Grow the buffers in elf (bytearray) from the clean ELF's code. Returns (functions, buffers)."""
    funcs, errors = plan(clean)
    c = Code(clean)
    for st, (end, size, bufs) in sorted(funcs.items()):
        grow = NEW * len(bufs)
        assert size + grow < 0x8000
        new = {dst: size + k * NEW for k, (dst, room) in enumerate(sorted(bufs))}
        for a in range(st, end, 4):
            x = c.w(a)
            op, rs, rt, imm = x >> 26, (x >> 21) & 31, (x >> 16) & 31, _s16(x & 0xFFFF)
            if op == 0x09 and rs == 29 and rt == 29:
                imm = -(size + grow) if imm < 0 else size + grow
            elif rs == 29 and (op == 0x09 or 0x20 <= op <= 0x3F):
                for dst, room in bufs:
                    if dst <= imm < dst + room:
                        imm = imm - dst + new[dst]
                        break
                else:
                    continue
            else:
                continue
            assert elfseg.word(elf, a) == x, 'stackbuf: %x already patched by another tool' % a
            elfseg.patch(elf, a, struct.pack('<I', (x & 0xFFFF0000) | (imm & 0xFFFF)))
    for e in errors:
        print('stackbuf: not grown: %s' % e)
    return len(funcs), sum(len(f[2]) for f in funcs.values())

def audit():
    elf = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'extract', 'jp', 'SLPM_656.73'), 'rb').read()
    funcs, errors = plan(elf)
    for st, (end, size, bufs) in sorted(funcs.items()):
        print('fn %x-%x frame 0x%x: %s' % (st, end, size, ', '.join('sp+0x%x (%d)' % b for b in sorted(bufs))))
    for e in errors:
        print('problem:', e)
    print('%d functions, %d buffers, %d problems' % (len(funcs), sum(len(f[2]) for f in funcs.values()), len(errors)))

if __name__ == '__main__':
    audit()
