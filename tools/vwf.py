"""Proportional Latin text (VWF): new half-width glyphs and the advances that use them.

The game lays text out with a fixed pitch: 22 px per double-byte character, 11 px per single
byte (notes/survey/elf.md section 3). Half-width glyphs are 256 cells of 12x24 4bpp (0x90
bytes, low nibble = left pixel, value = coverage 0..15) at 0x1D60 of F_FONT.S9, index = byte.

Changes:
- F_FONT.S9: the ASCII cells 0x21-0x7E are redrawn with tools/latinfont.py (ink from column
  0); FIG (0x7F) is an empty cell. Same file size, so the file stays where it is.
- W = 256-byte advance table in the English segment: Latin = glyph advance, digits all the
  same, FIG = a blank as wide as a digit (for right-aligned numbers), everything else 11 as
  before. **No advance is above 11**, so the ~230 places of the game that take a width as
  bytes x 11 (elf2.md section 6) still hold the text.
- Layout of both text classes: the single-byte advance (plain 0x2A3438, CTextCtrl 0x25EB88)
  adds W[byte]; the space advance (0x2A338C, 0x25EA2C) is SPACE.
- MeasureCells 0x260540 (23 callers, all multiply by 11): replaced by a pixel count that
  returns ceil(px / 11) (double bytes 22, `ESC .. m|b|s|u` nothing).
- Ending text centring (CMessageCtrl 0x2860D0 pads with spaces): ending() below.
- Number columns: the game right-aligns numbers with printf padding (`%4d/%4d`, `%7d%s%7d`,
  `%*d`), which only lines up with a fixed pitch. pad(): the 16 blanks newlib's vfprintf pads
  from (0x441960, used for right and left justification; sprintf and CString::Format both go
  through it) become FIG, and so do the literal spaces of the pure column formats that stand
  for a missing number (`     /%7d`, `%7d%s       `, `%4d%s    /%4d`: 22) and the 7-space
  placeholder of an empty CBasePlateTextWithHeihouMarker (0x45FFB8 / 0x45FFC0, keeps the
  marker where a 7-cell text would put it).
- NBSP (0xA0, a free half-width slot): blank cell, SPACE wide; tools/tokens.py puts it between
  surname and given name, so the word wrap never splits a full name.
"""
import os, re, struct, sys

sys.path.insert(0, os.path.dirname(__file__))
import elfseg, latinfont
from asm import assemble, hi, lo

HALF, GLYPH, CELL_W, CELL_H = 0x1D60, 0x90, 12, 24
DEFAULT, FULL, SPACE, FIG, NBSP, TAB = 11, 22, 4, 0x7F, 0xA0, 44

def glyphs():
    """{code: rows} (CELL_H x CELL_W levels 0..15) and {code: advance}."""
    font = latinfont.render('msg')
    digit = max(font[c][1] for c in '0123456789')
    cells, adv = {}, {}
    for c, (rows, a) in font.items():
        if c == ' ':
            continue
        shift = 0
        if c in '0123456789':
            shift, a = (digit - a) // 2, digit
        assert a <= DEFAULT, 'glyph %r advance %d' % (c, a)
        cells[ord(c)] = [[0] * shift + r[:CELL_W - shift] for r in rows]
        adv[ord(c)] = a
    cells[FIG] = [[0] * CELL_W for _ in range(CELL_H)]
    adv[FIG] = digit
    cells[NBSP] = [[0] * CELL_W for _ in range(CELL_H)]
    adv[NBSP] = SPACE
    return cells, adv

def widths():
    t = bytearray([DEFAULT]) * 256
    for c, a in glyphs()[1].items():
        t[c] = a
    t[0x20], t[0x09], t[0x0A], t[0x0D] = SPACE, TAB, 0, 0
    return bytes(t)

TABLE = widths()
PAD = TABLE[FIG]                        # ending-text centring unit (FIG)

def width(text):
    """Pixel width of one line (str or bytes; double-byte characters 22, ESC codes nothing)."""
    b = text.encode('cp932') if isinstance(text, str) else text
    n, i = 0, 0
    while i < len(b):
        c = b[i]
        if c == 0x1B:
            while i < len(b) and b[i] not in b'mbsu':
                i += 1
            i += 1
        elif 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC:
            n, i = n + FULL, i + 2
        else:
            n, i = n + TABLE[c], i + 1
    return n

def font(data):
    """F_FONT.S9 with the Latin cells."""
    out = bytearray(data)
    for code, rows in glyphs()[0].items():
        o = HALF + code * GLYPH
        for y, row in enumerate(rows):
            for x in range(0, CELL_W, 2):
                out[o + y * 6 + x // 2] = row[x] | row[x + 1] << 4
    return bytes(out)

PLAIN_CHAR, PLAIN_SPACE, PLAIN_NEXT = 0x2A3438, 0x2A338C, 0x2A3440
CTRL_CHAR, CTRL_SPACE, CTRL_NEXT = 0x25EB88, 0x25EA2C, 0x25EB90
MEASURE = 0x260540
BLANKS = 0x441960                        # vfprintf 0x129B30 pads from here (0x12A42C, 0x12B03C)
COLUMN = re.compile(rb'(%\d+d%s)? *(/%\d+d)?')
DATA = (0x3EFC00, 0x465000)
SPRITE_NUM = 0x283608                   # in the digit-sprite parser 0x283570

def pad(elf):
    """printf padding and column-format spaces -> FIG. Returns the number of formats."""
    o = BLANKS - elfseg.VBASE + elfseg.FOFF
    assert elf[o - 1] == 0x0A and elf[o:o + 16] == b' ' * 16 and elf[o + 16:o + 32] == b'0' * 16, 'blanks moved'
    elf[o:o + 16] = bytes([FIG]) * 16
    lo_, hi_ = (a - elfseg.VBASE + elfseg.FOFF for a in DATA)
    n = 0
    for m in re.finditer(rb'(?<=\0)[ %/0-9ds]*  [ %/0-9ds]*(?=\0)', elf[lo_:hi_]):
        if COLUMN.fullmatch(m.group()):
            a = lo_ + m.start()
            elf[a:a + len(m.group())] = m.group().replace(b' ', bytes([FIG]))
            n += 1
    assert n == 24, 'column formats: %d' % n
    # digit sprites 0x283570: the default case (0x283658 `addiu t0,t0,-0x30`) first sends FIG
    # to the ' ' case 0x283640 (t0 is reloaded there, so the -0x30 in the delay slot is harmless)
    _expect(elf, SPRITE_NUM, 0x10000013, 0)                  # b 0x283658 ; nop
    _expect(elf, SPRITE_NUM + 0x50, 0x2508FFD0, 0)           # addiu t0,t0,-0x30 ; nop
    _put(elf, SPRITE_NUM + 4, [('addiu', 'at', 'zero', FIG)])
    _put(elf, SPRITE_NUM + 0x50, [('beq', 't0', 'at', 0x283640), ('addiu', 't0', 't0', -0x30)])
    return n

def _expect(elf, va, *words):
    got = tuple(elfseg.word(elf, va + 4 * i) for i in range(len(words)))
    assert got == words, 'site %x changed: %s' % (va, ' '.join('%08x' % w for w in got))

def _put(elf, va, lines):
    elfseg.patch(elf, va, assemble(va, lines))

def apply(elf, seg, pre=()):
    """Width table and stubs. pre = code run first in the Measure stub (tools/tokens.py
    expands a0 there). Returns the width table address."""
    table = seg.add(TABLE, 4)
    look = lambda reg: [('lui', 'at', hi(table)), ('addu', 'at', 'at', reg), ('lbu', reg, lo(table), 'at')]

    # plain Layout: s3 = text pointer, s2 = x, s4 = record
    _expect(elf, PLAIN_CHAR, 0x2652000B, 0x26940008)
    _expect(elf, PLAIN_SPACE, 0x2652000B)
    stub = seg.code([('lbu', 't9', 0, 's3')] + look('t9') + [('j', PLAIN_NEXT), ('addu', 's2', 's2', 't9')])
    _put(elf, PLAIN_CHAR, [('j', stub), ('addiu', 's4', 's4', 8)])
    _put(elf, PLAIN_SPACE, [('addiu', 's2', 's2', SPACE)])

    # CTextCtrl Layout: sp+0xAC = text pointer, s2 = x, s3 = record
    _expect(elf, CTRL_CHAR, 0x2652000B, 0x26730008)
    _expect(elf, CTRL_SPACE, 0x2652000B)
    stub = seg.code([('lw', 't9', 0xAC, 'sp'), ('lbu', 't9', 0, 't9')] + look('t9') +
                    [('j', CTRL_NEXT), ('addu', 's2', 's2', 't9')])
    _put(elf, CTRL_CHAR, [('j', stub), ('addiu', 's3', 's3', 8)])
    _put(elf, CTRL_SPACE, [('addiu', 's2', 's2', SPACE)])

    # MeasurePx(a0 = text) -> v0 = longest line in px (segment routine); MeasureCells(a0 = text)
    # -> v0 = ceil(px / 11)
    _expect(elf, MEASURE, 0x0000102D, 0x10800032)
    px = seg.code(list(pre) + [
        ('addu', 'v0', 'zero', 'zero'),
        ('beqz', 'a0', 'ret'),
        ('addu', 't3', 'zero', 'zero'),
        'loop:',
        ('lbu', 't0', 0, 'a0'),
        ('beqz', 't0', 'end'),
        ('addiu', 'at', 'zero', 0x0A),
        ('bne', 't0', 'at', 'notnl'),
        ('addiu', 'at', 'zero', 0x1B),
        ('slt', 't1', 'v0', 't3'),
        ('movn', 'v0', 't3', 't1'),
        ('addu', 't3', 'zero', 'zero'),
        ('b', 'loop'),
        ('addiu', 'a0', 'a0', 1),
        'notnl:',
        ('bne', 't0', 'at', 'char'),
        ('nop',),
        'esc:',                                  # up to and including m / b / s / u
        ('addiu', 'a0', 'a0', 1),
        ('lbu', 't0', 0, 'a0'),
        ('beqz', 't0', 'end'),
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
        ('b', 'loop'),
        ('addiu', 'a0', 'a0', 1),
        'char:',
        ('addiu', 't1', 't0', -0x81),            # lead byte 81-9F / E0-FC
        ('sltiu', 't1', 't1', 0x1F),
        ('bnez', 't1', 'full'),
        ('addiu', 't1', 't0', -0xE0),
        ('sltiu', 't1', 't1', 0x1D),
        ('bnez', 't1', 'full'),
        ('nop',),
    ] + look('t0') + [
        ('addu', 't3', 't3', 't0'),
        ('b', 'loop'),
        ('addiu', 'a0', 'a0', 1),
        'full:',
        ('lbu', 't1', 1, 'a0'),
        ('addiu', 't3', 't3', FULL),
        ('beqz', 't1', 'end'),
        ('nop',),
        ('b', 'loop'),
        ('addiu', 'a0', 'a0', 2),
        'end:',
        ('slt', 't1', 'v0', 't3'),
        ('movn', 'v0', 't3', 't1'),
        'ret:',
        ('jr', 'ra'),
        ('nop',),
    ])
    stub = seg.code([
        ('addiu', 'sp', 'sp', -16),
        ('sd', 'ra', 0, 'sp'),
        ('jal', px),
        ('nop',),
        ('ld', 'ra', 0, 'sp'),
        ('addiu', 'sp', 'sp', 16),
        ('addiu', 'v0', 'v0', DEFAULT - 1),
        ('addiu', 'at', 'zero', DEFAULT),
        ('div', 'v0', 'at'),
        ('mflo', 'v0'),
        ('jr', 'ra'),
        ('nop',),
    ])
    _put(elf, MEASURE, [('j', stub), ('nop',)])
    pad(elf)
    ending(elf, seg, px)
    return table

ENDING_MEASURE = 0x28611C               # in CMessageCtrl add-line 0x2860D0 (ending texts only)
ENDING_FILL = 0x286174                  # its memset of the padding
PAGE_BYTES = 0x220                      # CMessageCtrl page buffer (lines + 0x0A, header line first)

def ending(elf, seg, px):
    """Ending text centring. CMessageCtrl 0x2860D0 centres a line by prepending
    (cells - MeasureCells) / 2 spaces, cells = this+0xDA4 (> 0 centre, < 0 right-align, which
    its own test makes dead). With the VWF a space is SPACE px, not 11: the padding byte becomes
    FIG (blank, PAD px: fewer bytes than 4-px spaces, so a page still fits the unbounded 0x220-byte
    page buffer this+0xB5C) and the hook returns a fake cell count that makes the game's arithmetic
    prepend round((cells * 11 - px) / 2 / PAD) of them, and cells + 1 (= no padding) for a line
    wider than the box."""
    _expect(elf, ENDING_MEASURE, 0x0C098150, 0x27A40050, 0x8E640DA4)   # jal Measure ; a0 = sp+0x50 ; lw a0,0xDA4(s3)
    _expect(elf, ENDING_FILL, 0x24050020)                              # addiu a1,zero,' ' (memset)
    _put(elf, ENDING_FILL, [('addiu', 'a1', 'zero', FIG)])
    stub = seg.code([
        ('addiu', 'sp', 'sp', -16),
        ('sd', 'ra', 0, 'sp'),
        ('jal', px),
        ('nop',),
        ('ld', 'ra', 0, 'sp'),
        ('addiu', 'sp', 'sp', 16),
        ('lw', 't0', 0xDA4, 's3'),
        ('blez', 't0', 'cells'),
        ('sll', 't1', 't0', 3),                  # t1 = cells * 11
        ('sll', 't2', 't0', 1),
        ('addu', 't1', 't1', 't2'),
        ('addu', 't1', 't1', 't0'),
        ('subu', 't2', 't1', 'v0'),              # slack px
        ('bltz', 't2', 'wide'),
        ('addiu', 't2', 't2', PAD),              # pads = (slack + PAD) / (2 * PAD)
        ('addiu', 'at', 'zero', 2 * PAD),
        ('div', 't2', 'at'),
        ('mflo', 't3'),
        ('sll', 't3', 't3', 1),
        ('jr', 'ra'),
        ('subu', 'v0', 't0', 't3'),              # the game pads (cells - v0) / 2
        'wide:',
        ('jr', 'ra'),
        ('addiu', 'v0', 't0', 1),
        'cells:',
        ('addiu', 'v0', 'v0', DEFAULT - 1),
        ('addiu', 'at', 'zero', DEFAULT),
        ('div', 'v0', 'at'),
        ('mflo', 'v0'),
        ('jr', 'ra'),
        ('nop',),
    ])
    _put(elf, ENDING_MEASURE, [('jal', stub)])

def centre_pad(text, cells=58):
    """Python twin of the ending hook: number of FIG bytes the game prepends (-1: none, too wide)."""
    slack = cells * DEFAULT - width(text)
    return -1 if slack < 0 else (slack + PAD) // (2 * PAD)

if __name__ == '__main__':
    cells, adv = glyphs()
    print('advances:', ' '.join('%s%d' % (chr(c), a) for c, a in sorted(adv.items()) if c != FIG))
    s = 'The quick brown fox jumps over the lazy dog'
    print('%r: %d px (%d bytes x 11 = %d)' % (s, width(s), len(s), len(s) * 11))
