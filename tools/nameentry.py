"""English name entry: a Latin letter page in CNameInputDlg (phase 3 session 14, notes/emu_pass.md).

Officer name entry (CNameInputDlg, vtable 0x48E1E0; Create Officer / Edit Officer / Register New Officers):
the three name parts are 5-byte fields (surname dlg+0x33C8, given +0x33CD, courtesy +0x33D2), reading
11 bytes at +0x33D7. The game addresses them in 2-byte characters: 2 cursor positions per name part
(table 0x43BA40 = {2, 2, 2, 10}). Here the name parts become byte-addressed (4 positions = 4 letters):

  - page 3 (full-width alphanumerics, pointer gp-0x69C4) is replaced for this dialog only by a Latin page
    (cells = (letter, 0): label "%c%c" draws the letter); the dialog opens on it. The item-name dialog
    (0x3A6E90, same grid builder) keeps the Japanese page.
  - input 0x399820: a name position writes one byte; cells that are not Latin (kana / kanji) are ignored in
    name fields. A field holding a token or Japanese (first byte >= 0x80, e.g. Edit Officer on a scenario
    officer) is cleared first: typing replaces the whole name.
  - delete 0x399AB0: one byte, then the field is compacted (0x399C30); token / Japanese fields are cleared.
  - cursor move 0x399530: position p of a name part is valid if p <= its length (token field: length 0).
  - cursor draw 0x398E40: x = field x + VWF width of the letters before the cursor, one-cell cursor.
  - reading cursor x 0x398F1C: positions start at 12 instead of 6.
  - full name 0x175730 (strcat surname + given), 0x1756E0 / 0x175780 (string object versions): a no-break space
    between a plain-ASCII part and the other part (token + token already gets one from the expander).
Reading entry is unchanged (katakana page) but optional: readings are never drawn, used for sorting only.
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(__file__))
import elfseg
from asm import assemble, hi, lo

VTABLE = 0x48E1E0
POSITIONS = 0x43BA40
INPUT, INPUT_END = 0x399820, 0x399AA0
DELETE_END = 0x399C18
COMPACT = 0x399C30
CURSOR_END = 0x398F60
GRID_DONE = 0x398798
STRLEN, STRCAT, STR_APPEND = 0x129438, 0x1290A8, 0x290070
FIELDS = 0x33C8
NBSP = 0xA0

ROWS = ['ABCDEFGHIJKLMNOPQ', 'RSTUVWXYZ', 'abcdefghijklmnopq', 'rstuvwxyz', "'-."]

def page():
    """Latin page string: 7 x 17 cells of 2 bytes, 0x8140 = empty, ends with a 0 byte."""
    out = b''
    for row in ROWS:
        out += b''.join(c.encode('ascii') + b'\0' for c in row) + b'\x81\x40' * (17 - len(row))
    return out + b'\0\0'

def _expect(elf, va, *words):
    got = tuple(elfseg.word(elf, va + 4 * i) for i in range(len(words)))
    assert got == words, 'nameentry site %x changed: %s' % (va, ' '.join('%08x' % w for w in got))

def _put(elf, va, lines):
    elfseg.patch(elf, va, assemble(va, lines))

def _field(pos, base):
    """t3 = field index, t4 = dlg + 5 * index (field = t4 + FIELDS), t5 = byte in the field."""
    return [('srl', 't3', pos, 2), ('sll', 't4', 't3', 2), ('addu', 't4', 't4', 't3'),
            ('addu', 't4', 't4', base), ('andi', 't5', pos, 3)]

def _clear(base='t4'):
    return [('sb', 'zero', FIELDS + i, base) for i in range(5)]

def apply(elf, seg, table):
    """table = VWF width table address (vwf.apply). Returns the number of patched sites."""
    n = 0
    # positions per name part 2 -> 4
    for i in range(3):
        _expect(elf, POSITIONS + 4 * i, 2)
        elfseg.patch(elf, POSITIONS + 4 * i, struct.pack('<I', 4))
    n += 1

    latin = seg.add(page())
    nlen = seg.code([                       # a0 = field -> v0 = strlen, 0 for a token / Japanese field
        ('lbu', 'v0', 0, 'a0'), ('sltiu', 'at', 'v0', 0x80), ('beqz', 'at', 'z'), ('nop',),
        ('j', STRLEN), ('nop',),
        'z:', ('jr', 'ra'), ('addu', 'v0', 'zero', 'zero')])

    # grid builder: page 3 of this dialog = Latin page
    _expect(elf, 0x3985B4, 0x10000078, 0x8F93963C)
    stub = seg.code([('lw', 't0', 0, 's4'), ('lui', 'at', hi(VTABLE)), ('addiu', 'at', 'at', lo(VTABLE)),
                     ('bne', 't0', 'at', 'out'), ('nop',),
                     ('lui', 's3', hi(latin)), ('addiu', 's3', 's3', lo(latin)),
                     'out:', ('j', GRID_DONE), ('nop',)])
    _put(elf, 0x3985B4, [('j', stub), ('word', 0x8F93963C)])
    # dialog opens on page 3: sw zero, 0x33E8(a0) / lw a3, 0x33E8(a0) -> a3 = 3, store; kanji-index mode
    # +0x33E4 = 0 (1 = the first pick chooses a kanji row: page 0 only)
    _expect(elf, 0x397D00, 0xAC8233E4)
    _put(elf, 0x397D00, [('sw', 'zero', 0x33E4, 'a0')])
    _expect(elf, 0x397D08, 0xAC8033E8, 0x2402FFFF, 0x8C8733E8)
    _put(elf, 0x397D08, [('addiu', 'a3', 'zero', 3)])
    _put(elf, 0x397D10, [('sw', 'a3', 0x33E8, 'a0')])
    n += 2

    # Done needs surname + given name only (the reading check reads the surname again): readings are never
    # drawn in English and players cannot be asked for katakana. An empty reading sorts first.
    _expect(elf, 0x397FA8, 0x266433D7)
    _put(elf, 0x397FA8, [('addiu', 'a0', 's3', FIELDS)])
    # Create Officer's Done (0x37C120: strlen of the edited person's surname / given / reading at 0x17FCDC0)
    _expect(elf, 0x37C170, 0x2484CDDB)
    _put(elf, 0x37C170, [('addiu', 'a0', 'a0', 0xCDCC - 0x10000)])
    n += 2

    # input: a0 = dlg, v1 = position
    _expect(elf, 0x399834, 0x0065082A, 0x1020000D, 0x00000000, 0x8C8533FC)
    stub = seg.code([
        ('lw', 't0', 0x33FC, 'a0'), ('lw', 't0', 0, 't0'), ('sll', 't0', 't0', 1), ('addu', 't0', 't0', 'a0'),
        ('lhu', 't0', 0x3418, 't0'), ('srl', 't1', 't0', 8), ('andi', 't2', 't0', 0xFF),
        ('bnez', 't2', 'ret'), ('sltiu', 'at', 't1', 0x21),
        ('bnez', 'at', 'ret'), ('sltiu', 'at', 't1', 0x7F),
        ('beqz', 'at', 'ret'), ('nop',)] + _field('v1', 'a0') + [
        ('lbu', 't6', FIELDS, 't4'), ('sltiu', 'at', 't6', 0x80), ('bnez', 'at', 'put'), ('nop',)] + _clear() + [
        ('addu', 't5', 'zero', 'zero'),
        'put:', ('addu', 't7', 't4', 't5'), ('sb', 't1', FIELDS, 't7'),
        'ret:', ('j', INPUT_END), ('nop',)])
    _put(elf, 0x399834, [('slti', 'at', 'v1', 12)])
    _put(elf, 0x399840, [('j', stub), ('nop',)])
    n += 1

    # delete: a0 = dlg, v1 = position; v0 = 1 if something was deleted
    _expect(elf, 0x399AC4, 0x0062082A, 0x10200011, 0x00000000, 0x00031040)
    stub = seg.code(_field('v1', 'a0') + [
        ('lbu', 't6', FIELDS, 't4'), ('sltiu', 'at', 't6', 0x80), ('bnez', 'at', 'plain'), ('nop',)] + _clear() + [
        ('b', 'done'), ('nop',),
        'plain:', ('addu', 't7', 't4', 't5'), ('lbu', 't8', FIELDS, 't7'), ('beqz', 't8', 'none'), ('nop',),
        ('sb', 'zero', FIELDS, 't7'),
        ('jal', COMPACT), ('addu', 'a1', 't3', 'zero'),
        'done:', ('j', DELETE_END), ('addiu', 'v0', 'zero', 1),
        'none:', ('j', DELETE_END), ('addu', 'v0', 'zero', 'zero')])
    _put(elf, 0x399AC4, [('slti', 'at', 'v1', 12)])
    _put(elf, 0x399AD0, [('j', stub), ('nop',)])
    n += 1

    # cursor move: valid name position p <= length (strlen -> nlen, slti v1, v0, 2 -> slt v1, v0, pos)
    for jal, cmp, pos in ((0x399608, 0x399610, 's2'), (0x399658, 0x399660, 's0'), (0x3996A8, 0x3996B0, 's0')):
        _expect(elf, jal, 0x0C04A50E)
        _expect(elf, cmp, 0x28430002)
        _put(elf, jal, [('jal', nlen)])
        _put(elf, cmp, [('slt', 'v1', 'v0', pos)])
    n += 3

    # cursor draw: s1 = dlg, a1 = position (< 12 here)
    _expect(elf, 0x398E84, 0x04A10003, 0x00000000)
    stub = seg.code(_field('a1', 's1') + [
        ('addu', 's0', 'zero', 'zero'),
        ('lbu', 't6', FIELDS, 't4'), ('sltiu', 'at', 't6', 0x80), ('beqz', 'at', 'done'), ('nop',),
        'loop:', ('beqz', 't5', 'done'), ('lbu', 't6', FIELDS, 't4'),
        ('lui', 'at', hi(table)), ('addu', 'at', 'at', 't6'), ('lbu', 't6', lo(table), 'at'),
        ('addu', 's0', 's0', 't6'), ('addiu', 't4', 't4', 1), ('b', 'loop'), ('addiu', 't5', 't5', -1),
        'done:', ('sll', 't3', 't3', 7), ('addu', 's0', 's0', 't3'), ('addiu', 's0', 's0', 0x68),
        ('lw', 'a0', 0x3000, 's1'), ('lw', 't9', 0, 'a0'), ('lw', 't9', 0x14, 't9'),
        ('addu', 'a1', 's0', 'zero'), ('jalr', 't9'), ('addiu', 'a2', 'zero', 0x40),
        ('lw', 'a0', 0x3004, 's1'), ('lw', 't9', 0, 'a0'), ('lw', 't9', 0x18, 't9'),
        ('jalr', 't9'), ('addiu', 'a1', 'zero', -1),
        ('j', CURSOR_END), ('nop',)])
    _put(elf, 0x398E84, [('j', stub), ('nop',)])
    _expect(elf, 0x398F1C, 0x24A3FFFA)
    _put(elf, 0x398F1C, [('addiu', 'v1', 'a1', -12)])
    n += 2

    # full names: no-break space between surname and given name unless both are tokens
    # a1 = given name (person + 0x11), surname = a1 - 5
    need = [('lbu', 't0', -5, 'a1'), ('beqz', 't0', 'cat'), ('lbu', 't1', 0, 'a1'), ('beqz', 't1', 'cat'),
            ('addiu', 'at', 'zero', 0x85), ('bne', 't0', 'at', 'add'), ('nop',), ('beq', 't1', 'at', 'cat'),
            ('nop',), 'add:']
    _expect(elf, 0x17575C, 0x0C04A42A)
    stub = seg.code(need + [
        ('addu', 't2', 'a0', 'zero'),
        'end:', ('lbu', 't3', 0, 't2'), ('bnez', 't3', 'end'), ('addiu', 't2', 't2', 1),
        ('addiu', 't3', 'zero', NBSP), ('sb', 't3', -1, 't2'), ('sb', 'zero', 0, 't2'),
        'cat:', ('j', STRCAT), ('nop',)])
    _put(elf, 0x17575C, [('jal', stub)])
    nbsp = seg.add(bytes([NBSP, 0]))
    stub = seg.code(need + [
        ('addiu', 'sp', 'sp', -0x20), ('sd', 'ra', 0, 'sp'), ('sw', 'a0', 8, 'sp'), ('sw', 'a1', 12, 'sp'),
        ('lui', 'a1', hi(nbsp)), ('jal', STR_APPEND), ('addiu', 'a1', 'a1', lo(nbsp)),
        ('lw', 'a0', 8, 'sp'), ('lw', 'a1', 12, 'sp'), ('ld', 'ra', 0, 'sp'), ('addiu', 'sp', 'sp', 0x20),
        'cat:', ('j', STR_APPEND), ('nop',)])
    for va in (0x175708, 0x1757A8):              # string-object builders 0x1756E0, 0x175780
        _expect(elf, va, 0x0C0A401C)
        _put(elf, va, [('jal', stub)])
    n += 3
    return n
