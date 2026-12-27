"""Small code patches for English display (phase 3 session 10, notes/emu_pass.md "Phase 3 session 10").

Year / month suffixes: 年 (gp slot 0x492E3C) and 月 (0x492E40) are "/" in English (top-bar date
"184 / 2 / Early", where they are separate labels). sprintf sites that glue them to a number get an
empty string instead: `lw rX, slot(gp)` -> `addiu rX, gp, EMPTY - gp`. EMPTY = 0x492D84, a zero word
in the small-data string table that nothing references (so never written; elfstr only repoints
words equal to string addresses).
  year-only formats ("%3d%s" birth / current year, "%d%s %s"): no suffix -> "150"
  dates ("%d%s%d%s %s"): month suffix empty -> "184/2 Early"

Short pill labels in the officer editors (Create Officer 0x37ABA0, Edit Officer 0x3A8380, label getter
0x3C7F10): pills are 60 px controls (0x260000, text area ~57 px) packed 98 / 114 px apart, no room to
widen. Sites that fetch a long name get a short one from the segment instead (the shared names stay
full elsewhere, e.g. the Info-panel mastery grid):
  'jal'  : `jal getter; addiu a0, zero, i` -> `lui v0, hi; addiu v0, v0, lo`
  'lw_at': `lui at, hi(tab); jal ..; lw a1, lo(tab)(at)` (va = the lui) -> `lui a1, hi; ..; addiu a1, a1, lo`
(Ambition / Lifespan / 性格 are editor-only strings: AMB / Life / Trait in tl/elfstr instead.)

Gallery > Item Collection (layout 0x394080, phase 3 session 12): 14 category pills of 7 cells, label at the pill's
left margin, "%2d/%2d" counter at column x + 87 -> counter + 12 px (label room ~77 px), and the loop reads a
segment copy of the item-type table 0x415BB0 with short forms for this screen only (LOADS). View Items header
(0x395EE0 type, 0x395F40 item name: two text controls over one pill, both "%-4s  %-12s"): the name's lead-in
" " (padded to 4 by VWF-narrow blanks) becomes 8 FIGs, the pill grows 222 -> 310 px.
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(__file__))
import elfseg

GP = 0x49A570
EMPTY = 0x492D84
YEAR, MONTH = 0x492E3C, 0x492E40
SITES = {
    # year only
    0x37B9FC: YEAR, 0x37F8EC: YEAR, 0x38D090: YEAR, 0x38ECC4: YEAR,   # 38ECC4 = Create Officer birth year
    0x38F284: YEAR, 0x38F324: YEAR,
    # dates: keep the year "/", drop the month's
    0x261A70: MONTH, 0x261FFC: MONTH, 0x38119C: MONTH, 0x38B840: MONTH, 0x3937B8: MONTH,
}

SHORT = {
    0x37AF24: ('jal', 'H.Bow'), 0x37AFEC: ('jal', 'Scheme'),     # Create Officer tactic pills 2 / 7
    0x3A8694: ('jal', 'H.Bow'), 0x3A875C: ('jal', 'Scheme'),     # Edit Officer tactic pills 2 / 7
    0x3C804C: ('lw_at', 'H.Bow'), 0x3C80C4: ('lw_at', 'Scheme'),  # label getter 0x3C7F10
}

# Create Officer Nature row: second pill (性格) + its value 12 px right -> the Creed value gets 64 px
WORDS = {0x437D38: (232, 244)}                       # pill position table 0x437D30, entry 1 x
IMM = {0x37B190: (0x128, 0x134)}                     # addiu a2, zero, x of the 性格 value control

# lui/addiu pairs (va of the lui, va of the addiu) loading a pointer -> a new segment object:
#   ('table', old, n, {i: text}) = copy of a string-pointer table (current words, after elfstr) with overrides
#   ('str', old, bytes)          = a new string
SHORT_TYPES = {11: 'Treasure', 12: 'Decor.'}         # item types 宝物 Treasures (74 px, 2-digit counts) / 装飾 Decorations (87 px)
LOADS = {
    (0x394120, 0x394128): ('table', 0x415BB0, 14, SHORT_TYPES),   # Item Collection category pills
    (0x395EE4, 0x395EF4): ('table', 0x415BB0, 14, SHORT_TYPES),   # View Items header: type ("%-4s  %-12s")
    (0x395FB8, 0x395FC8): ('str', 0x461AE0, b'\x7f' * 8),           # View Items header: blank before the item name
}
IMM[0x394264] = (0x57, 0x65)      # Item Collection counter x: column + 87 -> + 101 (label room ~79 px)
IMM[0x3951C8] = (0xDE, 0x136)     # View Items header pill width 222 -> 310 (name at 88 px, longest 198 px)
# Gallery Item Info (0x39B9C0): description frame 236 x 107 at x 280, splitter 0x241BE0 at 20 cells (220 px) re-broke
# our 286-px lines -> frame 302 px, splitter 26 cells (= sink desc-item width)
IMM[0x39BA00] = (0xEC, 0x12E)
IMM[0x39BA40] = (0x14, 0x1A)
# Command menu on the map (class vtable 0x48C050, GitHub issue #2): the button width is strlen * 11 + 16 of the longest
# label (JP: 2 kanji = 60 px), the submenu buttons are 60 px and the preview picture sits at a fixed x = 105, right of a
# 60-px menu. "Diplomacy" made the menu 115 px, under the picture. One fixed width for both menus, picture moved with it.
MENU_W = 88
CODE = {0x36F30C: (0x24420010, 0x24020000 | MENU_W)}   # addiu v0,v0,16 -> addiu v0,zero,MENU_W
IMM[0x370078] = (0x3C, MENU_W)                          # submenu button width
IMM[0x36FC64] = IMM[0x370864] = (0x69, 0x69 + MENU_W - 0x3C)   # preview picture x: main menu, submenu

def _loads(elf, seg):
    made = {}
    for (lui, add), spec in sorted(LOADS.items()):
        w0, w1 = elfseg.word(elf, lui), elfseg.word(elf, add)
        r = (w0 >> 16) & 31
        old = spec[1]
        assert w0 >> 21 == 0x1E0 and w1 >> 26 == 9 and (w1 >> 21) & 31 == r and (w1 >> 16) & 31 == r \
            and (w0 & 0xFFFF) == (old + 0x8000) >> 16 and (w1 & 0xFFFF) == old & 0xFFFF, \
            'codefix load %x/%x changed' % (lui, add)
        key = repr(spec)
        if key not in made:
            if spec[0] == 'table':
                words = [elfseg.word(elf, old + 4 * i) for i in range(spec[2])]
                for i, text in spec[3].items():
                    words[i] = seg.add(text.encode('ascii') + b'\0')
                made[key] = seg.add(struct.pack('<%dI' % len(words), *words))
            else:
                made[key] = seg.add(spec[2] + b'\0')
        a = made[key]
        elfseg.patch(elf, lui, struct.pack('<I', w0 & 0xFFFF0000 | (a + 0x8000) >> 16))
        elfseg.patch(elf, add, struct.pack('<I', w1 & 0xFFFF0000 | a & 0xFFFF))
    return len(LOADS)

def _layout(elf):
    for va, (old, new) in WORDS.items():
        assert elfseg.word(elf, va) == old, 'codefix word %x changed' % va
        elfseg.patch(elf, va, struct.pack('<I', new))
    for va, (old, new) in IMM.items():
        w = elfseg.word(elf, va)
        assert w & 0xFFFF == old, 'codefix immediate %x changed: %08x' % (va, w)
        elfseg.patch(elf, va, struct.pack('<I', w & 0xFFFF0000 | new))
    for va, (old, new) in CODE.items():
        assert elfseg.word(elf, va) == old, 'codefix code %x changed' % va
        elfseg.patch(elf, va, struct.pack('<I', new))
    return len(WORDS) + len(IMM) + len(CODE)

def _short(elf, seg):
    strs = {}
    for va, (kind, text) in sorted(SHORT.items()):
        a = strs.get(text) or strs.setdefault(text, seg.add(text.encode('ascii') + b'\0'))
        hi, lo = (a + 0x8000) >> 16, a & 0xFFFF
        w0, w1 = elfseg.word(elf, va), elfseg.word(elf, va + 4)
        if kind == 'jal':
            assert w0 >> 26 == 3 and w1 >> 16 == 0x2404, 'codefix label site %x changed' % va
            new = [0x3C020000 | hi, 0x24420000 | lo]
            elfseg.patch(elf, va, struct.pack('<2I', *new))
        else:
            w2 = elfseg.word(elf, va + 8)
            assert w0 == 0x3C010041 and w1 >> 26 == 3 and w2 >> 16 == 0x8C25, 'codefix label site %x changed' % va
            elfseg.patch(elf, va, struct.pack('<I', 0x3C050000 | hi))
            elfseg.patch(elf, va + 8, struct.pack('<I', 0x24A50000 | lo))
    return len(SHORT)

def apply(elf, seg):
    assert elfseg.word(elf, EMPTY) == 0
    for va, slot in sorted(SITES.items()):
        w = elfseg.word(elf, va)
        assert w >> 26 == 0x23 and (w >> 21) & 31 == 28 and w & 0xFFFF == (slot - GP) & 0xFFFF, \
            'codefix site %x changed: %08x' % (va, w)
        rt = (w >> 16) & 31
        elfseg.patch(elf, va, struct.pack('<I', 0x24000000 | 28 << 21 | rt << 16 | (EMPTY - GP) & 0xFFFF))
    return len(SITES) + _short(elf, seg) + _layout(elf) + _loads(elf, seg)
