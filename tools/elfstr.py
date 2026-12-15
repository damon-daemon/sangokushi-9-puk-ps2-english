"""UI strings of the ELF (menu labels, list headers, dialog texts, printf formats ...).

Port of the San11 tool. Here there are no overlays: every Shift-JIS UI string of
SLPM_656.73 sits in REGION (notes/survey/elf.md section 5: 1,410 referenced strings), in
4/8-byte-aligned slots, referenced by pointer words in the data (87 %, most in the small
data 0x492828-0x493CD4 read with lw ..(gp)) or by lui/addiu pairs in the code.

tl/elfstr/*.txt: "key<TAB>English" lines, key = e<vaddr> in hex; \\n = newline; ASCII
text, \\e = ESC, \\xHH = any byte (\\x7f = FIG, a digit-wide blank); English "-" = keep the Japanese ("\\-" = a literal hyphen); '#' starts a comment line.
A string without English takes the English of another string with the same Japanese
(translation memory). English that fits the string's slot (its bytes plus the compiler's
zero padding) is written in place. Longer English goes into the English data segment
(elfseg.py) and every reference is repointed:
  - 32-bit data words equal to the address (pointer tables, small data),
  - lui/addiu (or load/store) pairs in the code that build the address, when that lui
    has no other user (else the pair cannot be changed alone: shorten the English).
A reference into the middle of a string (shared tail) blocks the move. A string with no
reference found must fit its slot. printf conversions must match.

  elfstr.py export            -> script/elfstr.json (every candidate, with flags)
  elfstr.py show [KEY KEY] [--todo]   strings to translate between two keys
  elfstr.py stats | check
"""
import collections, json, os, re, struct, sys

sys.path.insert(0, os.path.dirname(__file__))
import elfseg

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TL = os.path.join(os.environ.get('S9_TL') or os.path.join(ROOT, 'tl'), 'elfstr')
SCRIPT = os.path.join(ROOT, 'script', 'elfstr.json')
FMT = re.compile(rb'%[-+ #0]*\d*(?:\.\d+)?[hl]?[diouxXcsfeEgGp%]')
REGIONS = [(0x450000, 0x465000)]
ELF = 'SLPM_656.73'
CODE = [(0x100000, 0x3EFBE0), (0x465000, 0x4766E0)]     # game + library code, static initialisers
WORDS = [(0x3EFC00, 0x465000), (0x4766E0, 0x493D00)]    # data, vtables, small data
# lui sites that build a biased table base which happens to equal a string address (not a
# reference): 0x246788 = button-id table 0x456DC0 + 4 * id (id >= 1000) + 16 * n of the generic
# dialog (repointing it with e456dc0 made every OK / Cancel dialog return Cancel: the strategy
# phase could not be ended, phase 3 session 9).
NOT_REFS = {0x246788}

class Image:
    """The loaded ELF: data[foff + (va - base)] for va in [base, end)."""

    def __init__(self, data, tag='e'):
        self.tag, self.data = tag, data
        self.base, self.foff, self.end = elfseg.VBASE, elfseg.FOFF, 0x493D00
        self.code, self.words = CODE, WORDS

    def f(self, va):
        assert self.base <= va < self.end, '%s %x' % (self.tag, va)
        return va - self.base + self.foff

    def w(self, va):
        return struct.unpack_from('<I', self.data, self.f(va))[0]

    def put(self, va, b):
        o = self.f(va)
        self.data[o:o + len(b)] = b

def _s16(x):
    return x - 0x10000 if x & 0x8000 else x

def _writes(w):
    """Register written by instruction w (None if none / unknown)."""
    op = w >> 26
    if op in (0, 0x1C):
        return (w >> 11) & 31
    if op in (0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x1A, 0x1B, 0x1E, 0x37) or 0x20 <= op <= 0x27:
        return (w >> 16) & 31
    if op == 0x03:
        return 31
    return None

def _is_jump(w):
    op = w >> 26
    return op in (2, 3) or (op == 0 and (w & 0x3F) in (8, 9))

def _branch_target(w, va):
    """Target of a conditional branch (beq/bne/blez/bgtz + likely forms, REGIMM), else None."""
    op = w >> 26
    if op in (0x04, 0x05, 0x06, 0x07, 0x14, 0x15, 0x16, 0x17) or (op == 0x01 and ((w >> 16) & 31) in (0, 1, 2, 3)):
        return va + 4 + (_s16(w & 0xFFFF) << 2)
    return None

def _delay_luis(img):
    """{target va: (reg, value, lui va)} for a lui in the delay slot of a conditional branch
    when that branch is the only way into its target (no other branch there and the word
    before the target ends an unconditional jump), e.g. bnel v0,zero,X / lui a2,0x45."""
    code = [a for lo, hi in img.code for a in range(lo, hi, 4)]
    into, luis = collections.Counter(), {}
    for va in code:
        w = img.w(va)
        t = _branch_target(w, va)
        if t is None and (w >> 26) in (2, 3):
            t = (va & 0xF0000000) | (w & 0x3FFFFFF) << 2
        if t is None:
            continue
        into[t] += 1
        d = img.w(va + 4)
        if _branch_target(w, va) is not None and d >> 26 == 0x0F:
            luis[t] = ((d >> 16) & 31, (d & 0xFFFF) << 16, va + 4)
    out = {}
    for t, v in luis.items():
        prev = img.w(t - 8) if img.base <= t - 8 < img.end else 0
        uncond = _is_jump(prev) or (prev >> 16) == 0x1000      # j / jal / jr / b
        if into[t] == 1 and uncond and (prev >> 26) != 3 and not (prev >> 26 == 0 and prev & 0x3F == 9):
            out[t] = v
    return out

def code_pairs(img):
    """({target: [(lui va, user va)]}, {lui va: number of users}) for the image's code.
    A lui register is followed until it is overwritten or a jump's delay slot ends;
    any other read of it counts as a user too (so such a lui is never changed)."""
    pairs, users = collections.defaultdict(list), collections.Counter()
    carry = _delay_luis(img)
    lui, end_after = {}, None
    for va in (a for lo, hi in img.code for a in range(lo, hi, 4)):
        w = img.w(va)
        op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        if va in carry:                         # a lui in the delay slot of the only branch here
            r, v, at = carry[va]
            lui[r] = (v, at)
        if op == 0x0F:
            lui[rt] = (imm << 16, va)
        else:
            if rs in lui and (op in (0x09, 0x0D) or 0x20 <= op <= 0x3F):
                t = (lui[rs][0] + (imm if op == 0x0D else _s16(imm))) & 0xFFFFFFFF
                pairs[t].append((lui[rs][1], va))
                users[lui[rs][1]] += 1
                if 0x28 <= op <= 0x3F and rt in lui and rt != rs:     # stores the lui value
                    users[lui[rt][1]] += 2
            else:
                for r in {rs, rt} - ({rt} if _writes(w) == rt and rt != rs else set()):
                    if r in lui:
                        users[lui[r][1]] += 2
            wr = _writes(w)
            if wr in lui:
                del lui[wr]
        if end_after is not None and va >= end_after:
            lui.clear()
            end_after = None
        if _is_jump(w):
            end_after = va + 4
    return pairs, users

def data_words(img, lo, hi):
    """{value: [vaddr]} of the aligned words of the image's data pointing into [lo, hi)."""
    out = collections.defaultdict(list)
    for va in (a for lo_, hi_ in img.words for a in range(lo_, hi_ - 3, 4)):
        v = img.w(va)
        if lo <= v < hi:
            out[v].append(va)
    return out

class Refs:
    """Every reference to a string of the regions."""

    def __init__(self, img):
        self.img = img
        self.pairs, self.users = code_pairs(img)
        self.words = data_words(img, REGIONS[0][0], REGIONS[-1][1])

    def of(self, va, n=1):
        """References to [va, va + n): (code pairs [(tag, lui, user, delta)],
        data words [(tag, at, delta)], blockers [text])."""
        code, data, block = [], [], []
        for d in range(n):
            for l, u in self.pairs.get(va + d, []):
                if l in NOT_REFS:
                    continue
                code.append(('e', l, u, d))
                if self.users[l] != 1:
                    block.append('lui %x has other users' % l)
            for at in self.words.get(va + d, []):
                data.append(('e', at, d))
        return code, data, block

def slot(img, va):
    """(Japanese bytes, room) of the string at va: room = bytes up to the next 8-byte
    boundary after its NUL (the compiler's padding; zeros beyond it may be constants),
    and never past the next non-zero byte, minus one for the NUL."""
    b = img.data
    o = img.f(va)
    e = b.index(b'\0', o)
    k = e
    while k < len(b) and b[k] == 0:
        k += 1
    end = min(k, (va + (e - o) + 1 + 7) // 8 * 8 - va + o)
    return bytes(b[o:e]), end - o - 1

def parse_key(k):
    return int(k[1:], 16)

def load_tl(d=TL):
    """{key: English} of every tl/elfstr file ('-' entries included)."""
    out = {}
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not fn.endswith('.txt'):
            continue
        path = os.path.join(d, fn)
        for n, line in enumerate(open(path, encoding='utf-8').read().splitlines(), 1):
            if line.strip() and not line.startswith('#'):
                k, tab, v = line.partition('\t')
                if not (tab and re.fullmatch('e[0-9a-f]+', k)):
                    raise ValueError('%s line %d: expected key<TAB>English: %r' % (fn, n, line))
                if k in out:
                    raise ValueError('%s line %d: %s given twice' % (fn, n, k))
                v = v.replace('\\n', '\n').replace('\\e', '\x1b')
                out[k] = re.sub(r'\\x([0-9a-fA-F]{2})', lambda m: chr(int(m.group(1), 16)), v)
    return out

def resolved(tl, rows):
    """{key: English} to write: explicit English, else translation memory by Japanese;
    '-' entries dropped. rows = survey rows (key, jp, ui)."""
    jp = {r['key']: r['jp'] for r in rows}
    mem = {}
    for k, v in tl.items():
        if v != '-' and k in jp:
            mem.setdefault(jp[k], v)
    out = {k: v for k, v in tl.items() if v != '-'}
    for r in rows:
        if r['ui'] and r['key'] not in tl and r['jp'] in mem:
            out[r['key']] = mem[r['jp']]
    return out

def encode(en):
    # ASCII + 0xA0 (no-break space, a 4-px VWF blank; written \\xa0) only: other high bytes are kana slots
    return en.replace('\xa0', '\x00').encode('ascii').replace(b'\x00', b'\xa0')

def apply(elf, clean, seg, tl=None):
    """Write tl/elfstr into elf (bytearray); clean = the clean ELF bytes.
    Returns (strings, moved)."""
    cimg = Image(bytearray(clean))
    tl = resolved(load_tl() if tl is None else tl, survey(cimg))
    if not tl:
        return 0, 0
    img = Image(elf)
    refs = Refs(cimg)
    errors, moved = [], 0
    for key, en in sorted(tl.items()):
        va = parse_key(key)
        jp, room = slot(cimg, va)
        if en.startswith('\\-'):                # '\\-' = a literal hyphen ('-' alone means keep)
            en = en[1:]
        try:
            b = encode(en)
        except UnicodeEncodeError:
            errors.append('elfstr %s: not ASCII: %r' % (key, en))
            continue
        fe, fj = FMT.findall(b), FMT.findall(jp)
        if fj and b'%%' not in fj:               # a format: English may add a literal %%
            fe = [f for f in fe if f != b'%%']
        if fe != fj:
            errors.append('elfstr %s: conversions %s, Japanese has %s' % (key, FMT.findall(b), FMT.findall(jp)))
            continue
        code, data, block = refs.of(va, len(jp))
        tails = any(d for *_, d in code + data)
        if len(b) <= room and not tails:
            img.put(va, b + bytes(room + 1 - len(b)))
            continue
        if not code and not data:
            errors.append('elfstr %s: %d bytes, room %d and no reference to repoint' % (key, len(b), room))
            continue
        if block:
            errors.append('elfstr %s: %d bytes, room %d; %s' % (key, len(b), room, '; '.join(block)))
            continue
        if tails:
            errors.append('elfstr %s: referenced at an offset (%s): translate by hand in code'
                          % (key, sorted({d for *_, d in code + data if d})))
            continue
        new = seg.add(b + b'\0', 1)
        for _, at, d in data:
            img.put(at, struct.pack('<I', new))
        for _, l, u, d in code:
            lw, uw = cimg.w(l), cimg.w(u)
            assert (img.w(l), img.w(u)) == (lw, uw), 'elfstr %s: code at %x/%x already patched' % (key, l, u)
            hi = (new + 0x8000) >> 16
            lo = (new - (hi << 16)) & 0xFFFF
            if uw >> 26 == 0x0D:                                  # ori: unsigned low half
                hi, lo = new >> 16, new & 0xFFFF
            img.put(l, struct.pack('<I', (lw & 0xFFFF0000) | hi))
            img.put(u, struct.pack('<I', (uw & 0xFFFF0000) | lo))
        moved += 1
    if errors:
        raise ValueError('\n'.join(errors))
    return len(tl), moved

# ---------------------------------------------------------------- survey

REAL = re.compile('[\u3040-\u30ff\u4e00-\u9fff]')

def _is_text(b):
    """Shift-JIS text with at least one double-byte character (half-width-only rows are
    binary data that decodes by chance)."""
    i, jp, wide = 0, 0, 0
    while i < len(b):
        c = b[i]
        if 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC:
            if i + 1 >= len(b) or not (0x40 <= b[i + 1] <= 0xFC and b[i + 1] != 0x7F):
                return False
            wide += 1
            i += 2
            continue
        if 0xA1 <= c <= 0xDF:
            jp += 1
        elif not (0x20 <= c < 0x7F or c in (0x0A, 0x1B, 0x09)):
            return False
        i += 1
    return wide > 0

def candidates(img):
    """[(vaddr, bytes)] of the strings of the regions: every 4-aligned non-zero start."""
    out, b = [], img.data
    for lo, hi in REGIONS:
        va = lo
        while va < hi:
            o = img.f(va)
            if b[o] == 0:
                va += 4
                continue
            e = b.index(b'\0', o)
            out.append((va, bytes(b[o:e])))
            va = (va + (e - o) + 4) & ~3
    return out

TOKENS = (0x4556B0, 0x4556B8, 0x455730)  # = tools/tokens.py JIANYE + SURNAME_LITERALS (no import)
FORCE_UI = {0x454750, 0x452E70, 0x452DE8, 0x4556D8}  # ｽｸﾛｰﾙ ｿｰﾄ ｱｲﾃﾑ ﾙﾋﾞ: kana UI words (button bars, editor)
DEBUG = re.compile(r'\*\*\*|===|<<|>>|\$\$|->|Error|[:：]%d|^\s|\.cpp')

def survey(img):
    """[row] of every candidate: key, va, room, code, data, block, jp (text), ui (to translate:
    has Japanese text and is not junk), debug (flag), kind: ui, noref (no reference found:
    must fit its slot), tail (referenced at an offset), junk (no Japanese / binary)."""
    refs = Refs(img)
    rows = []
    for va, s in candidates(img):
        jp, room = slot(img, va)
        code, data, block = refs.of(va, max(len(jp), 1))
        try:
            t = jp.decode('cp932')
            ok = _is_text(jp) and len(jp) >= 2
        except UnicodeDecodeError:
            t, ok = jp.decode('cp932', 'replace'), False
        tails = sorted({d for *_, d in code + data if d})
        if ok and len(jp) <= 3 and b'%' not in jp and any(ord(ch) < 0x80 or 0xFF61 <= ord(ch) <= 0xFF9F for ch in t[:1] + t[-1:]):
            ok = False                          # 'X' + one kanji or kanji + 'E': pointers / floats
        if ok and not code and not data and len(REAL.findall(t)) < 2:
            ok = False                          # unreferenced: floats / tables that decode as kanji
        if va in FORCE_UI:
            ok = True                           # half-width kana UI words (filtered as readings)
        if va in TOKENS:
            ok = False                          # name tokens (tools/tokens.py JIANYE)
        kind = 'junk' if not ok else 'noref' if not code and not data else 'tail' if tails else 'ui'
        rows.append({'key': 'e%x' % va, 'va': va, 'room': room, 'code': len(code), 'data': len(data),
                     'block': block, 'tails': tails, 'jp': t, 'ui': kind in ('ui', 'noref'),
                     'debug': bool(DEBUG.search(t) or t.endswith('\n')), 'kind': kind})
    return rows

def clean_elf():
    return open(os.path.join(ROOT, 'extract', 'jp', ELF), 'rb').read()

def export():
    rows = survey(Image(bytearray(clean_elf())))
    os.makedirs(os.path.dirname(SCRIPT), exist_ok=True)
    json.dump(rows, open(SCRIPT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    return rows

def rows():
    if not os.path.exists(SCRIPT):
        export()
    return json.load(open(SCRIPT, encoding='utf-8'))

def show(lo=None, hi=None, todo=False):
    """Print the strings to translate in [lo, hi] (keys), address order:
    key  room  M (movable if the English is longer) / F (fixed: must fit room)  D (debug?)  Japanese  => English"""
    tl = load_tl()
    rs = [r for r in rows() if r['ui']]
    res = resolved(tl, rs)
    for r in rs:
        if lo and r['va'] < parse_key(lo) or hi and r['va'] > parse_key(hi):
            continue
        en = tl.get(r['key'])
        if todo and en is not None:
            continue
        mark = '' if en is not None else '[tm] ' + res[r['key']] if r['key'] in res else ''
        print('%s\t%d\t%s%s\t%s%s' % (r['key'], r['room'], 'F' if r['block'] or r['kind'] != 'ui' else 'M',
                                    ' D' if r['debug'] else '', r['jp'].replace('\n', '\\n'),
                                    '\t=> ' + (en.replace('\n', '\\n') if en is not None else mark) if en is not None or mark else ''))

def stats():
    tl = load_tl()
    rs = [r for r in rows() if r['ui']]
    res = resolved(tl, rs)
    done = sum(r['key'] in tl or r['key'] in res for r in rs)
    kinds = collections.Counter(r['kind'] for r in rows())
    print('candidates %s' % dict(kinds))
    print('ui strings %d (%d bytes): done %d (%d explicit, %d kept Japanese "-"), todo %d; debug-flagged %d; fixed %d'
          % (len(rs), sum(len(r['jp'].encode('cp932')) for r in rs), done,
             sum(r['key'] in tl and tl[r['key']] != '-' for r in rs), sum(tl.get(r['key']) == '-' for r in rs),
             len(rs) - done, sum(r['debug'] for r in rs), sum(bool(r['block']) or r['kind'] != 'ui' for r in rs)))
    keys = {r['key'] for r in rs}
    stray = [k for k in tl if k not in keys]
    if stray:
        print('keys not in the ui list:', ' '.join(stray[:20]))

def check():
    """Dry-run apply on the clean ELF; prints errors. True if clean."""
    clean = clean_elf()
    try:
        n, moved = apply(bytearray(clean), clean, elfseg.Segment())
    except ValueError as e:
        print(e)
        return False
    print('elfstr: %d strings OK (%d moved to the segment)' % (n, moved))
    return True

if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['export']:
        print(len(export()), 'strings ->', SCRIPT)
    elif a and a[0] == 'show':
        todo = '--todo' in a
        a = [x for x in a[1:] if x != '--todo']
        show(a[0] if a else None, a[1] if len(a) > 1 else None, todo)
    elif a == ['stats']:
        stats()
    elif a == ['check']:
        sys.exit(0 if check() else 1)
    else:
        print(__doc__)
