"""Dictionary tokens: English names for the 5-byte name fields of the person object.

At scenario set-up the game strcpy's the officer names from M_MSG into fields of 4 bytes + NUL
(surname +0xC, given name +0x11, courtesy name +0x16; notes/survey/elf2.md section 3). An
English name does not fit, so the M_MSG string of a name holds a 4-byte token instead:

    85 t1 86 t2        t = 0x40..0xFC without 0x7F (188 values), id = idx(t1) * 188 + idx(t2)

Both halves are well-formed Shift-JIS pairs with lead bytes no text or glyph uses (checked:
F_FONT.S9, M_MSG.S9, M_RTDN.S9), and the message expander copies SJIS pairs blindly, so all
game code that copies, joins or counts names handles a token like two kanji.

Tokens are expanded where text reaches the screen:
    SetText 0x2A34C0 (a1 = string; every text object of both text classes is filled there,
    strlen / pool pick / Layout then see the expanded copy) and the MeasureCells stub of
    tools/vwf.py (a0 = string).

Dictionary (English segment): u16 table[count] (offset / 2 into the blob, 0 = unknown id: the
token is left alone) and the blob of entries `flag, text, NUL`. Flags: 1 plain (courtesy
name), 2 surname, 3 given name: a given name directly after a surname token gets a space
(the full-name builder 0x175730 joins surname + given name with no separator).

Token id = message id of the first name string with the same flag, Japanese and English (so
equal Japanese names stay byte-equal in the game's objects and saves). Ids are fixed message
indexes: saves made with one version of the patch show names with any other.

Name strings (message ids): officer table 1811-4750 (4 per officer: surname, given name,
courtesy name, reading), PUK generated officers: surnames 14544-14647, given names
14752-15226. Data names (phase 1 session 8): every data object strcpy's its name and reading from M_MSG
into fixed fields too (getters 0x213D10-0x214070 -> strcpy 0x129320; field room 5-13 bytes:
province / kingdom / tactic name 5, area / city / court title 7, rank 9, item 13), so the
name strings of the data tables (DATA below, terrain names included) are PLAIN tokens.

Readings (kana sort keys; displayed as ruby above the city panel name and, for cities /
areas, as map labels in the G_MAPGRP katakana texture, class 0x1D6160-0x1D6570): every
reading whose name is translated becomes a READING token built at build time (not in tl/):
the dictionary text is the English name, but SetText / Measure expand it to nothing, so it
is never drawn; the ids are given in alphabetical order of the English (READ_BASE + rank),
so byte compares sort lists alphabetically. The katakana label setter 0x1D6210 blanks a
string that starts with a token (would draw dots) until the texture is redrawn in Latin.

ELF literals: city 0x17 (秣陵) is renamed 建業 from the ELF (0x15BE18: name 0x4556B0,
reading 0x4556B8): both get tokens in place (EXTRA_BASE ids); tools/elfstr.py leaves them.
"""
import os, sys

sys.path.insert(0, os.path.dirname(__file__))
import elfseg, msgscript
from asm import assemble, hi, lo

LEAD1, LEAD2 = 0x85, 0x86
TRAIL = [c for c in range(0x40, 0xFD) if c != 0x7F]
SIZE = 4
PLAIN, SURNAME, GIVEN, READING = 1, 2, 3, 4
END = b'\x05\x05\x05'
BUF = 0x1000                             # expanded text; longer text is cut
MAX_TEXT = 0x100
NBSP = 0xA0                              # = vwf.NBSP (no import: vwf does not need tokens)

SETTEXT = 0x2A34C0                       # entry hook: two instructions
SETTEXT_ENTRY = (0x27BDFFD0, 0xFFBF0020) # addiu sp,sp,-0x30 ; sd ra,0x20(sp)

OFFICERS = range(1811, 5151)        # 735 officers + 100 created-officer placeholders 4751-5150
GEN_SURNAMES = range(14544, 14648)
GEN_GIVEN = range(14752, 15227)

# data tables: (first name id, end, step); with step 2 / 3 the reading is name id + 1
DATA = [(136, 566, 2),      # provinces + areas (440-565 = unused filler slots なし)
        (706, 723, 1),      # terrain names (inside a label block; terrain objects +0xC)
        (723, 823, 2),      # cities
        (963, 980, 1),      # structures
        (1224, 1347, 3),    # tactics (name, reading, description)
        (1398, 1750, 2),    # items
        (1785, 1803, 2),    # court titles
        (5355, 5509, 2),    # ranks
        (5606, 5646, 2),    # kingdoms
        (5654, 5744, 3),    # formations / ships (name, reading, description)
        (5759, 6027, 1)]    # area sectors
DATA_NAMES = set(i for a, b, st in DATA for i in range(a, b, st))
# Long texts copied into fixed fields (phase 2 session 1): scenario / trial-stage descriptions (odd ids
# 1-135) are strcpy'd by the scenario-head reader 0x16CA30 (0x16CCD0) into 0x74EED0+0x6E, which has 466
# bytes before the game object 0x74F110 (date etc.): English descriptions (up to 620 bytes) overflowed it
# (start year 7483 -> immediate time-up ending). They stay normal text in tl/ (wrapped at build time) and
# become PLAIN tokens here: the field holds 4 bytes, SetText expands the whole text.
LONG = set(range(1, 136, 2))
EXTRA_BASE = 16012                       # ids past M_MSG: ELF literals
READ_BASE = 16032                        # reading tokens, alphabetical
JIANYE = (0x4556B0, 0x4556B8, '建業', b'Jian Ye')  # name, reading, JP, English
# ELF surname literals compared with the person's surname field (strcmp): they must hold the
# surname's token. 0x455730 '劉': IsSurnameLiu 0x175830 (one caller 0x16ACA0: a ruler rule).
SURNAME_LITERALS = {0x455730: '劉'}
_surname_tokens = {}                     # va -> token id, set by names()
SETLABEL = 0x1D6210                      # katakana map label: set string (a0 obj, a1 str)
SETLABEL_ENTRY = (0x27BDFFD0, 0x24060040) # addiu sp,sp,-0x30 ; addiu a2,zero,0x40

def flag_of(i):
    """Token flag of message i, or None when it is not a name string."""
    if i in OFFICERS:
        return (SURNAME, GIVEN, PLAIN, None)[(i - OFFICERS.start) % 4]
    if i in GEN_SURNAMES:
        return SURNAME
    if i in GEN_GIVEN:
        return GIVEN
    if i in DATA_NAMES:
        return PLAIN
    return None

def reading_of():
    """{reading message id: [name ids]} (officers: surname + given name)."""
    out = {}
    for a, b, st in DATA:
        if st > 1:
            for i in range(a, b, st):
                out[i + 1] = [i]
    for i in range(OFFICERS.start, OFFICERS.stop, 4):
        out[i + 3] = [i, i + 1]
    for k in range(len(GEN_SURNAMES)):
        out[14648 + k] = [GEN_SURNAMES.start + k]
    for k in range(len(GEN_GIVEN)):
        out[15227 + k] = [GEN_GIVEN.start + k]
    return out

def token(i):
    assert 0 <= i < len(TRAIL) ** 2
    return bytes([LEAD1, TRAIL[i // len(TRAIL)], LEAD2, TRAIL[i % len(TRAIL)]])

def token_id(b):
    """Id of the token at the start of b, or None."""
    if len(b) >= SIZE and b[0] == LEAD1 and b[2] == LEAD2 and b[1] in TRAIL and b[3] in TRAIL:
        return TRAIL.index(b[1]) * len(TRAIL) + TRAIL.index(b[3])

def names(jp, rows):
    """Turn translated name strings into tokens. jp, rows = M_MSG strings (with END) before /
    after translation. -> (new rows, {id: (flag, text)}, [(id, error)])."""
    rows, entries, errors, first, english = list(rows), {}, [], {}, {}
    for i, (j, e) in enumerate(zip(jp, rows)):
        flag = flag_of(i)
        if flag is None or j == e:
            continue
        if e.strip(b' ') == END and flag != SURNAME:   # no given name ('Thief', 'Emperor Ling'):
            rows[i] = END                              # no token, no space
            continue
        toks = msgscript.tokens(e)
        if [t.kind for t in toks] != ['text', 'end']:
            errors.append((i, 'a name must be plain text'))
            continue
        s = toks[0].raw.strip(b' ')
        if not s or len(s) > MAX_TEXT or any(c < 0x20 or c > 0x7E for c in s):
            errors.append((i, 'a name must be printable ASCII (1-%d bytes): %r' % (MAX_TEXT, s)))
            continue
        k = first.setdefault((flag, j, s), i)
        entries[k] = (flag, s)
        english[i] = s
        rows[i] = token(k) + END
    _surname_tokens.clear()
    for va, name in SURNAME_LITERALS.items():
        jb = name.encode('cp932') + END
        ks = [(sum(1 for i, j in enumerate(jp) if j == jb and english.get(i) == key[2]), k)
              for key, k in first.items() if key[0] == SURNAME and key[1] == jb]
        if ks:
            _surname_tokens[va] = max(ks)[1]
    for i in sorted(LONG):
        if i >= len(rows) or rows[i] == jp[i]:
            continue
        s = rows[i][:-len(END)] if rows[i].endswith(END) else None
        if not s or b'\0' in s or END in s or b'\x05' in s or LEAD1 in s:
            errors.append((i, 'long text to tokenise must be one plain string'))
            continue
        k = first.setdefault((PLAIN, jp[i], s), i)
        entries[k] = (PLAIN, s)
        rows[i] = token(k) + END
    # readings: English of their name(s), ids in alphabetical order
    read = {}
    for r, src in reading_of().items():
        if r < len(rows) and src[0] in english and jp[r] == rows[r] and jp[r] != END:
            read[r] = b' '.join(english[i] for i in src if i in english)
    jy = JIANYE[3]
    order = sorted(set(read.values()) | {jy}, key=lambda t: (t.lower(), t))
    rid = {t: READ_BASE + n for n, t in enumerate(order)}
    for r, t in read.items():
        entries[rid[t]] = (READING, t)
        rows[r] = token(rid[t]) + END
    entries[EXTRA_BASE] = (PLAIN, jy)
    entries[rid[jy]] = (READING, jy)
    return rows, entries, errors

def elf_names(elf, entries):
    """Tokens for the ELF literals (JIANYE), in place."""
    name, reading, _, en = JIANYE
    rid = [k for k, v in entries.items() if v == (READING, en)][0]
    for va, k in ((name, EXTRA_BASE), (reading, rid)):
        elfseg.patch(elf, va, token(k) + b'\0')
    for va, k in _surname_tokens.items():
        elfseg.patch(elf, va, token(k) + b'\0')

def expand(b, entries):
    """What the game shows for the bytes b (the Python twin of the routine below)."""
    out, i, after = bytearray(), 0, None
    while i < len(b):
        k = token_id(b[i:i + SIZE])
        if k is not None and k in entries:
            flag, s = entries[k]
            if flag == READING:
                i += SIZE
                continue
            if flag == GIVEN and after == len(out):
                out.append(NBSP)
            out += s
            after = len(out) if flag == SURNAME else None
            i += SIZE
        elif 0x81 <= b[i] <= 0x9F or 0xE0 <= b[i] <= 0xFC:
            out += b[i:i + 2]
            i += 2
        else:
            out.append(b[i])
            i += 1
    return bytes(out)

def pack(entries, count):
    """(u16 table, blob) for {id: (flag, text)}."""
    table, blob, seen = [0] * count, bytearray(2), {}
    for i in sorted(entries):
        flag, s = entries[i]
        assert 0 <= i < count and s and b'\0' not in s, i
        if (flag, s) not in seen:
            blob.extend(bytes(len(blob) & 1))
            seen[flag, s] = len(blob) // 2
            blob.extend(bytes([flag]) + s + b'\0')
        table[i] = seen[flag, s]
    assert len(blob) < 0x20000, 'token dictionary too big (%d bytes)' % len(blob)
    return b''.join(t.to_bytes(2, 'little') for t in table), bytes(blob)

class Expander:
    """The expansion routine in the English segment, hooked at SetText; call(reg) = code that
    expands the string in a register (into a buffer of its own) at a function entry."""

    def __init__(self, elf, seg, entries, count):
        table, blob = pack(entries, count)
        self.seg = seg
        self.size = len(table) + len(blob)
        table = seg.add(table, 4)
        blob = seg.add(blob, 2)
        ok = lambda reg: [('addiu', 'at', reg, -0x40), ('sltiu', 'at', 'at', 0xBD)]
        index = lambda reg: [('sltiu', 'at', reg, 0x80), ('addiu', reg, reg, -0x41), ('addu', reg, reg, 'at')]
        # v0 = string, v1 = buffer -> v0 = string to use. Clobbers at, v1, t4-t9.
        self.routine = seg.code([
            ('beqz', 'v0', 'out'),
            ('addu', 't4', 'v0', 'zero'),
            'scan:',                                # any token lead byte at all?
            ('lbu', 't5', 0, 't4'),
            ('beqz', 't5', 'out'),
            ('addiu', 'at', 'zero', LEAD1),
            ('beq', 't5', 'at', 'start'),
            ('addiu', 'at', 't5', -0x81),
            ('sltiu', 'at', 'at', 0x1F),
            ('bnez', 'at', 'skip2'),
            ('addiu', 'at', 't5', -0xE0),
            ('sltiu', 'at', 'at', 0x1D),
            ('beqz', 'at', 'scan'),
            ('addiu', 't4', 't4', 1),
            ('addiu', 't4', 't4', -1),
            'skip2:',
            ('lbu', 't5', 1, 't4'),
            ('beqz', 't5', 'out'),
            ('nop',),
            ('b', 'scan'),
            ('addiu', 't4', 't4', 2),
            'start:',
            ('addu', 't4', 'v0', 'zero'),           # t4 = input, t5 = output, t6 = limit
            ('addu', 't5', 'v1', 'zero'),
            ('addiu', 't6', 'v1', BUF - 8),
            ('addu', 't7', 'zero', 'zero'),         # t7 = output position after a surname
            'loop:',
            ('lbu', 't9', 0, 't4'),
            ('beqz', 't9', 'done'),
            ('sltu', 'at', 't5', 't6'),
            ('beqz', 'at', 'done'),
            ('addiu', 'at', 't9', -0x81),
            ('sltiu', 'at', 'at', 0x1F),
            ('bnez', 'at', 'lead'),
            ('addiu', 'at', 't9', -0xE0),
            ('sltiu', 'at', 'at', 0x1D),
            ('bnez', 'at', 'double'),
            ('nop',),
            ('sb', 't9', 0, 't5'),
            ('addiu', 't4', 't4', 1),
            ('b', 'loop'),
            ('addiu', 't5', 't5', 1),
            'lead:',
            ('addiu', 'at', 'zero', LEAD1),
            ('bne', 't9', 'at', 'double'),
            ('lbu', 't8', 1, 't4'),
        ] + ok('t8') + [
            ('beqz', 'at', 'double'),
            ('lbu', 'v0', 2, 't4'),                 # t8 is not NUL here
            ('addiu', 'at', 'zero', LEAD2),
            ('bne', 'v0', 'at', 'double'),
            ('lbu', 'v0', 3, 't4'),
        ] + ok('v0') + [
            ('beqz', 'at', 'double'),
            ('nop',),
        ] + index('t8') + index('v0') + [
            ('addiu', 'at', 'zero', len(TRAIL)),
            ('mult', 't8', 't8', 'at'),
            ('mflo', 't8'),                         # (R5900 mult writes rd too; unicorn does not)
            ('addu', 't8', 't8', 'v0'),             # id
            ('sltiu', 'at', 't8', count),
            ('beqz', 'at', 'double'),
            ('sll', 't8', 't8', 1),
            ('lui', 'at', hi(table)),
            ('addu', 'at', 'at', 't8'),
            ('lhu', 't8', lo(table), 'at'),
            ('beqz', 't8', 'double'),
            ('sll', 't8', 't8', 1),
            ('lui', 'at', hi(blob)),
            ('addiu', 'at', 'at', lo(blob)),
            ('addu', 't8', 't8', 'at'),             # the entry
            ('addiu', 't4', 't4', SIZE),
            ('lbu', 'v0', 0, 't8'),                 # flag
            ('addiu', 't8', 't8', 1),
            ('addiu', 'at', 'zero', READING),       # readings are not drawn
            ('beq', 'v0', 'at', 'loop'),
            ('addiu', 'at', 'zero', GIVEN),
            ('bne', 'v0', 'at', 'word'),
            ('nop',),
            ('bne', 't7', 't5', 'word'),
            ('addiu', 'at', 'zero', NBSP),
            ('sb', 'at', 0, 't5'),
            ('addiu', 't5', 't5', 1),
            'word:',
            ('lbu', 't9', 0, 't8'),
            ('beqz', 't9', 'wend'),
            ('sltu', 'at', 't5', 't6'),
            ('beqz', 'at', 'wend'),
            ('addiu', 't8', 't8', 1),
            ('sb', 't9', 0, 't5'),
            ('b', 'word'),
            ('addiu', 't5', 't5', 1),
            'wend:',
            ('addiu', 'at', 'zero', SURNAME),
            ('bne', 'v0', 'at', 'loop'),
            ('addiu', 't7', 'zero', -1),            # not after a surname
            ('b', 'loop'),
            ('addu', 't7', 't5', 'zero'),
            'double:',
            ('lbu', 't9', 0, 't4'),
            ('sb', 't9', 0, 't5'),
            ('lbu', 't9', 1, 't4'),
            ('addiu', 't5', 't5', 1),
            ('beqz', 't9', 'done'),
            ('addiu', 't4', 't4', 1),
            ('sb', 't9', 0, 't5'),
            ('addiu', 't4', 't4', 1),
            ('b', 'loop'),
            ('addiu', 't5', 't5', 1),
            'done:',
            ('sb', 'zero', 0, 't5'),
            ('addu', 'v0', 'v1', 'zero'),
            'out:',
            ('jr', 'ra'),
            ('nop',)])
        a, b = SETTEXT_ENTRY
        got = (elfseg.word(elf, SETTEXT), elfseg.word(elf, SETTEXT + 4))
        assert got == (a, b), 'entry %x changed: %08x %08x' % ((SETTEXT,) + got)
        stub = seg.code(self.call('a1') + [('word', a), ('j', SETTEXT + 8), ('word', b)])
        elfseg.patch(elf, SETTEXT, assemble(SETTEXT, [('j', stub), ('nop',)]))
        # katakana map labels: a string starting with a token -> empty
        a, b = SETLABEL_ENTRY
        got = (elfseg.word(elf, SETLABEL), elfseg.word(elf, SETLABEL + 4))
        assert got == (a, b), 'entry %x changed: %08x %08x' % ((SETLABEL,) + got)
        empty = seg.add(bytes(4), 4)
        stub = seg.code([
            ('lbu', 't0', 0, 'a1'),
            ('addiu', 't1', 'zero', LEAD1),
            ('bne', 't0', 't1', 'go'),
            ('nop',),
            ('lui', 'a1', hi(empty)),
            ('addiu', 'a1', 'a1', lo(empty)),
            'go:',
            ('word', a), ('j', SETLABEL + 8), ('word', b)])
        elfseg.patch(elf, SETLABEL, assemble(SETLABEL, [('j', stub), ('nop',)]))

    def call(self, reg):
        """Expand the string in reg (at a function entry: ra live, temporaries free)."""
        buf = self.seg.reserve(BUF, 4)
        return [
            ('addiu', 'sp', 'sp', -16),
            ('sd', 'ra', 0, 'sp'),
            ('addu', 'v0', reg, 'zero'),
            ('lui', 'v1', hi(buf)),
            ('jal', self.routine),
            ('addiu', 'v1', 'v1', lo(buf)),
            ('addu', reg, 'v0', 'zero'),
            ('ld', 'ra', 0, 'sp'),
            ('addiu', 'sp', 'sp', 16)]
