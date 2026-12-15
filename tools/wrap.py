"""Word wrap in the game for the message windows of the CNarrationDlg family.

The game never wraps: CNarrationDlg (0x246F60) hands the expanded message to the page splitter
0x2477E0(text, lines 3, pages 16, stride 0x801, buffer), which only cuts pages after every 3rd
0x0A (notes/survey/elf2.md section 7). The window is then sized to the longest line (narration)
or is fixed (officer speech, CBushouMessageDlg).

Hook: the jal to the splitter at 0x246FB0 goes to a stub that
  1. expands name tokens (tools/tokens.py) so the widths are the real ones,
  2. copies the text into a buffer of its own, turning the last space before a word that passes
     the width into 0x0A (a word wider than the box is cut before the character that passes),
     and BS (0x08, `\\p` in tl/) into as many 0x0A as it takes to start a new page,
  3. calls the splitter with the copy.
The width comes from WIDTH (a word in the segment), set by stubs at the two CBushouMessageDlg
ctor calls of the base ctor (0x239CC8, 0x239E08) and reset to NARRATION by the hook. The duel
window CIkkiMessageDlg (1 line x 3 pages, own splitter call 0x2090E8) is not wrapped.

lay_out() is the same algorithm in Python (tools/tl.py uses it for checks).

Second hook (apply_cells): the byte-count line splitter 0x241BE0(CString *s, cells, crlf, mark) ->
0x241880, used by the officer biography page (36 cells, 0x26C85C), two 32-cell description panels
(0x238838, 0x2388D0, 0x3579F0) and an editor panel (20 cells, 0x39BA48), breaks every N bytes in the
middle of a word. Its entry jumps to a stub that runs the same loop with width = cells x 11 px (the
CString is read with 0x28D0B0, the result assigned back with 0x28FE70; returns the line count like
the original). The biography call passes BIO (px; any a1 >= 0x100 is taken as px) instead of 36.
"""
import os, sys

sys.path.insert(0, os.path.dirname(__file__))
import elfseg, vwf
from asm import assemble, hi, lo

SPLIT_CALL, SPLITTER = 0x246FB0, 0x2477E0
BUSHOU_CALLS = (0x239CC8, 0x239E08)          # jal 0x246DF0 in the two CBushouMessageDlg ctors
BASE_CTOR = 0x246DF0
NARRATION = 440                              # px; the box is auto-sized (max 562 px of text)
SPEECH = 280                                 # px; fixed box: text x 213..493 on screen (emulator, 2026-12-12)
LINES = 3
PAGE = 0x08                                   # copied by the expander (msg.md 3.2), unused in the data
BUF = 0x1000
CELL_SPLIT = 0x241BE0                        # byte-count splitter (CString *, cells, crlf, mark)
CSTR_GET, CSTR_SET = 0x28D0B0, 0x28FE70      # CString -> const char *; CString = char *
BIO_SITE = 0x26C854                          # addiu a1, zero, 0x24 before the bio page's call
BIO = 368                                    # px passed by the bio call (a1 >= 0x100 = px, not cells):
                                             # box x 155..527, JP 18 kanji end at 523 (emulator 2026-12-12)
CELL = 11
BIO_COPY, STRCPY = 0x18E0D0, 0x129320        # person.SetBio: j strcpy(this + 0x150, s)
BIO_FIELD = 147                              # field 0x98 bytes (saved as such); JP max 147 + NUL

def _is_lead(c):
    return 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC

def lay_out(b, px, lines=LINES):
    """Expanded message bytes -> bytes as the hook leaves them."""
    out, x, space, n, i = bytearray(), 0, None, 0, 0
    while i < len(b):
        c = b[i]
        if c == 0x0A:
            out.append(c)
            x, space, n, i = 0, None, n + 1, i + 1
            continue
        if c == PAGE:
            if x:
                out.append(0x0A)
                n += 1
            while n % lines:
                out.append(0x0A)
                n += 1
            x, space, i = 0, None, i + 1
            continue
        if c == 0x1B:
            j = i + 1
            while j < len(b) and b[j] not in b'mbsu':
                j += 1
            out += b[i:j + 1]
            i = j + 1
            continue
        k = 2 if _is_lead(c) and i + 1 < len(b) else 1
        w = vwf.FULL if k == 2 else vwf.TABLE[c]
        if c != 0x20 and x + w > px:
            if space is not None:
                out[space[0]] = 0x0A
                x -= space[1]
                n += 1
                space = None
            if x + w > px and x:
                out.append(0x0A)
                x, n = 0, n + 1
        out += b[i:i + k]
        x += w
        if c == 0x20:
            space = (len(out) - 1, x)
        i += k
    return bytes(out)

def lines_of(b, px):
    return lay_out(b, px).split(b'\n')

def _expect(elf, va, *words):
    got = tuple(elfseg.word(elf, va + 4 * i) for i in range(len(words)))
    assert got == words, 'site %x changed: %s' % (va, ' '.join('%08x' % w for w in got))

def _core(look):
    """Copy-and-break loop: a0 = source, a1 = out, t9 = out limit, t3 = width (px); uses t0-t2, t4, v0, v1,
    a2; a3 counts the lines closed. Ends at the label 'done' (which the caller places)."""
    return [
        'loop:',
        ('lbu', 't0', 0, 'a0'),
        ('beqz', 't0', 'done'),
        ('sltu', 'at', 'a1', 't9'),
        ('beqz', 'at', 'done'),
        ('addiu', 'at', 'zero', 0x0A),
        ('bne', 't0', 'at', 'notnl'),
        ('addiu', 'at', 'zero', PAGE),
        ('sb', 't0', 0, 'a1'),
        ('addiu', 'a1', 'a1', 1),
        ('addiu', 'a0', 'a0', 1),
        'newline:',                              # line closed: x = 0, no space, lines + 1
        ('addu', 't1', 'zero', 'zero'),
        ('addu', 't2', 'zero', 'zero'),
        ('b', 'loop'),
        ('addiu', 'a3', 'a3', 1),
        'notnl:',
        ('bne', 't0', 'at', 'notpage'),
        ('addiu', 'a0', 'a0', 1),
        ('beqz', 't1', 'pad'),
        ('addiu', 'at', 'zero', 0x0A),
        ('sb', 'at', 0, 'a1'),
        ('addiu', 'a1', 'a1', 1),
        ('addiu', 'a3', 'a3', 1),
        'pad:',                                  # while lines % 3: newline
        ('addiu', 'at', 'zero', LINES),
        ('div', 'a3', 'at'),
        ('mfhi', 'at'),
        ('beqz', 'at', 'padded'),
        ('addiu', 'at', 'zero', 0x0A),
        ('sb', 'at', 0, 'a1'),
        ('addiu', 'a1', 'a1', 1),
        ('b', 'pad'),
        ('addiu', 'a3', 'a3', 1),
        'padded:',
        ('addu', 't1', 'zero', 'zero'),
        ('b', 'loop'),
        ('addu', 't2', 'zero', 'zero'),
        'notpage:',
        ('addiu', 'a0', 'a0', -1),               # undo the step taken in the delay slot
        ('addiu', 'at', 'zero', 0x1B),
        ('bne', 't0', 'at', 'char'),
        ('nop',),
        'esc:',                                  # copy up to and including m / b / s / u
        ('sb', 't0', 0, 'a1'),
        ('addiu', 'a1', 'a1', 1),
        ('addiu', 'a0', 'a0', 1),
        ('lbu', 't0', 0, 'a0'),
        ('beqz', 't0', 'done'),
        ('addiu', 'at', 'zero', 0x6D),
        ('beq', 't0', 'at', 'escend'),
        ('addiu', 'at', 'zero', 0x62),
        ('beq', 't0', 'at', 'escend'),
        ('addiu', 'at', 'zero', 0x73),
        ('beq', 't0', 'at', 'escend'),
        ('addiu', 'at', 'zero', 0x75),
        ('bne', 't0', 'at', 'esc'),
        ('nop',),
        'escend:',
        ('sb', 't0', 0, 'a1'),
        ('addiu', 'a1', 'a1', 1),
        ('b', 'loop'),
        ('addiu', 'a0', 'a0', 1),
        'char:',                                 # v0 = width, v1 = bytes
        ('addiu', 'v1', 'zero', 1),
        ('addiu', 'at', 't0', -0x81),
        ('sltiu', 'at', 'at', 0x1F),
        ('bnez', 'at', 'full'),
        ('addiu', 'at', 't0', -0xE0),
        ('sltiu', 'at', 'at', 0x1D),
        ('beqz', 'at', 'single'),
        ('nop',),
        'full:',
        ('lbu', 'at', 1, 'a0'),
        ('beqz', 'at', 'single'),                # lone lead byte at the end: as a single byte
        ('addiu', 'v0', 'zero', vwf.FULL),
        ('b', 'fit'),
        ('addiu', 'v1', 'zero', 2),
        'single:',
    ] + look + [
        ('addiu', 'at', 'zero', 0x20),
        ('beq', 't0', 'at', 'copy'),
        'fit:',
        ('addu', 't4', 't1', 'v0'),              # x + w > width ?
        ('slt', 'at', 't3', 't4'),
        ('beqz', 'at', 'copy'),
        ('nop',),
        ('beqz', 't2', 'cut'),
        ('addiu', 'at', 'zero', 0x0A),
        ('sb', 'at', 0, 't2'),                   # the last space becomes the break
        ('subu', 't1', 't1', 'a2'),
        ('addu', 't2', 'zero', 'zero'),
        ('addiu', 'a3', 'a3', 1),
        'cut:',
        ('addu', 't4', 't1', 'v0'),
        ('slt', 'at', 't3', 't4'),
        ('beqz', 'at', 'copy'),
        ('nop',),
        ('beqz', 't1', 'copy'),
        ('addiu', 'at', 'zero', 0x0A),
        ('sb', 'at', 0, 'a1'),
        ('addiu', 'a1', 'a1', 1),
        ('addu', 't1', 'zero', 'zero'),
        ('addiu', 'a3', 'a3', 1),
        'copy:',
        ('lbu', 't4', 0, 'a0'),
        ('sb', 't4', 0, 'a1'),
        ('addiu', 'a0', 'a0', 1),
        ('addiu', 'a1', 'a1', 1),
        ('addiu', 'v1', 'v1', -1),
        ('bnez', 'v1', 'copy'),
        ('addiu', 'at', 'zero', 0x20),
        ('bne', 't0', 'at', 'loop'),
        ('addu', 't1', 't1', 'v0'),
        ('addiu', 't2', 'a1', -1),               # a space: remember it
        ('b', 'loop'),
        ('addu', 'a2', 't1', 'zero'),
    ]

def apply(elf, seg, table, pre=()):
    """table = vwf width table address; pre = code expanding a0 (tools/tokens.py) or ()."""
    width = seg.add(NARRATION.to_bytes(4, 'little'), 4)
    buf = seg.reserve(BUF, 4)
    look = [('lui', 'at', hi(table)), ('addu', 'at', 'at', 't0'), ('lbu', 'v0', lo(table), 'at')]
    stub = seg.code([
        ('addiu', 'sp', 'sp', -48),
        ('sd', 'ra', 0, 'sp'),
        ('sd', 'a1', 8, 'sp'),
        ('sd', 'a2', 16, 'sp'),
        ('sd', 'a3', 24, 'sp'),
        ('sd', 't0', 32, 'sp'),
    ] + list(pre) + [
        ('lui', 'at', hi(width)),
        ('lw', 't3', lo(width), 'at'),           # t3 = width
        ('addiu', 't2', 'zero', NARRATION),
        ('sw', 't2', lo(width), 'at'),
        ('beqz', 'a0', 'go'),
        ('lui', 'a1', hi(buf)),
        ('addiu', 'a1', 'a1', lo(buf)),          # a1 = out
        ('addiu', 't9', 'a1', BUF - 8),          # t9 = out limit
        ('addu', 't8', 'a1', 'zero'),            # t8 = buffer start
        ('addu', 't1', 'zero', 'zero'),          # t1 = x
        ('addu', 't2', 'zero', 'zero'),          # t2 = out address of the last space, 0 = none
        ('addu', 'a2', 'zero', 'zero'),          # a2 = x after that space
        ('addu', 'a3', 'zero', 'zero'),          # a3 = lines done
    ] + _core(look) + [
        'done:',
        ('sb', 'zero', 0, 'a1'),
        ('addu', 'a0', 't8', 'zero'),
        'go:',
        ('ld', 'ra', 0, 'sp'),
        ('ld', 'a1', 8, 'sp'),
        ('ld', 'a2', 16, 'sp'),
        ('ld', 'a3', 24, 'sp'),
        ('ld', 't0', 32, 'sp'),
        ('j', SPLITTER),
        ('addiu', 'sp', 'sp', 48),
    ])
    _expect(elf, SPLIT_CALL, int.from_bytes(assemble(SPLIT_CALL, [('jal', SPLITTER)]), 'little'), 0x24070801)
    elfseg.patch(elf, SPLIT_CALL, assemble(SPLIT_CALL, [('jal', stub)]))
    for va in BUSHOU_CALLS:
        _expect(elf, va, int.from_bytes(assemble(va, [('jal', BASE_CTOR)]), 'little'))
        s = seg.code([
            ('lui', 'at', hi(width)),
            ('addiu', 't9', 'zero', SPEECH),
            ('j', BASE_CTOR),
            ('sw', 't9', lo(width), 'at')])
        elfseg.patch(elf, va, assemble(va, [('jal', s)]))
    return width

def apply_cells(elf, seg, table, pre=()):
    """Replace the byte-count splitter 0x241BE0 by the pixel word wrap (see the module doc)."""
    buf = seg.reserve(BUF, 4)
    look = [('lui', 'at', hi(table)), ('addu', 'at', 'at', 't0'), ('lbu', 'v0', lo(table), 'at')]
    stub = seg.code([
        ('addiu', 'sp', 'sp', -48),
        ('sd', 'ra', 0, 'sp'),
        ('sd', 's0', 8, 'sp'),
        ('sd', 's1', 16, 'sp'),
        ('addu', 's0', 'a0', 'zero'),            # s0 = CString *
        ('sltiu', 'at', 'a1', 0x100),
        ('beqz', 'at', 'px'),
        ('addu', 's1', 'a1', 'zero'),            # s1 = width in px
        ('sll', 's1', 'a1', 3),
        ('sll', 'at', 'a1', 1),
        ('addu', 's1', 's1', 'at'),
        ('addu', 's1', 's1', 'a1'),              # cells x 11
        'px:',
        ('jal', CSTR_GET),
        ('nop',),
        ('addu', 'a0', 'v0', 'zero'),
    ] + list(pre) + [
        ('addu', 't3', 's1', 'zero'),
        ('lui', 'a1', hi(buf)),
        ('addiu', 'a1', 'a1', lo(buf)),          # a1 = out
        ('addiu', 't9', 'a1', BUF - 8),          # t9 = out limit
        ('addu', 't8', 'a1', 'zero'),            # t8 = buffer start
        ('addu', 't1', 'zero', 'zero'),          # t1 = x
        ('addu', 't2', 'zero', 'zero'),          # t2 = out address of the last space, 0 = none
        ('addu', 'a2', 'zero', 'zero'),          # a2 = x after that space
        ('addu', 'a3', 'zero', 'zero'),          # a3 = lines done
    ] + _core(look) + [
        'done:',
        ('sb', 'zero', 0, 'a1'),
        ('addiu', 's1', 'a3', 1),                # return: lines
        ('addu', 'a0', 's0', 'zero'),
        ('jal', CSTR_SET),
        ('addu', 'a1', 't8', 'zero'),
        ('addu', 'v0', 's1', 'zero'),
        ('ld', 'ra', 0, 'sp'),
        ('ld', 's0', 8, 'sp'),
        ('ld', 's1', 16, 'sp'),
        ('jr', 'ra'),
        ('addiu', 'sp', 'sp', 48),
    ])
    _expect(elf, CELL_SPLIT, 0x00C0102D, 0x00E0402D)          # move v0, a2; move t0, a3
    elfseg.patch(elf, CELL_SPLIT, assemble(CELL_SPLIT, [('j', stub), ('nop',)]))
    _expect(elf, BIO_SITE, 0x24050024)                         # addiu a1, zero, 0x24
    elfseg.patch(elf, BIO_SITE, assemble(BIO_SITE, [('addiu', 'a1', 'zero', BIO)]))
    return stub

def apply_biocopy(elf, seg):
    """person.SetBio 0x18E0D0 strcpy's a biography into a 0x98-byte field (officer editor, created
    officers; the bio page itself reads M_RTDN). English bios are longer: copy at most BIO_FIELD bytes,
    cut back to the last space or newline when the text is longer."""
    stub = seg.code([                            # a0 = field, a1 = text
        ('addu', 'v0', 'a0', 'zero'),
        ('addiu', 't1', 'a0', BIO_FIELD),        # t1 = end of the room
        ('addu', 't2', 'zero', 'zero'),          # t2 = last space / newline written
        'loop:',
        ('lbu', 't0', 0, 'a1'),
        ('beqz', 't0', 'end'),
        ('sltu', 'at', 'a0', 't1'),
        ('beqz', 'at', 'full'),
        ('addiu', 'at', 'zero', 0x20),
        ('beq', 't0', 'at', 'blank'),
        ('addiu', 'at', 'zero', 0x0A),
        ('bne', 't0', 'at', 'put'),
        ('nop',),
        'blank:',
        ('addu', 't2', 'a0', 'zero'),
        'put:',
        ('sb', 't0', 0, 'a0'),
        ('addiu', 'a0', 'a0', 1),
        ('b', 'loop'),
        ('addiu', 'a1', 'a1', 1),
        'full:',
        ('beqz', 't2', 'end'),
        ('nop',),
        ('addu', 'a0', 't2', 'zero'),            # cut at the last blank
        'end:',
        ('jr', 'ra'),
        ('sb', 'zero', 0, 'a0'),
    ])
    _expect(elf, BIO_COPY, int.from_bytes(assemble(BIO_COPY, [('j', STRCPY)]), 'little'), 0x24840150)
    elfseg.patch(elf, BIO_COPY, assemble(BIO_COPY, [('j', stub)]))
    return stub

def cut_bio(b):
    """Python twin of apply_biocopy: the bytes the field keeps."""
    if len(b) <= BIO_FIELD:
        return b
    k = max(b.rfind(b' ', 0, BIO_FIELD), b.rfind(b'\n', 0, BIO_FIELD))
    return b[:k] if k >= 0 else b[:BIO_FIELD]

if __name__ == '__main__':
    s = (b'Lord Cao Cao, the armies of Yuan Shao are gathering at Guandu. We must strike before they '
         b'are ready, or all of Hebei will fall upon us.\x08A new page starts here.')
    for px in (NARRATION, SPEECH):
        print(px, lay_out(s, px).decode())
