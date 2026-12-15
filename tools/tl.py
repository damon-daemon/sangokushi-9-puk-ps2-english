"""Translation helper for the two message files: show, validate, apply, build.

A string is split by tools/msgscript.py into its skeleton (<if ..>, <end>, <skip ..>, <jump ..>)
and the text units between those codes. Only units are translated; the skeleton is kept byte for
byte. Message id in the game = index of the string, so strings never move.

FILE is `msg` (M_MSG.S9, everything) or `rtdn` (M_RTDN.S9, officer biographies).
tl/FILE/NNNNN.txt holds the English (no Japanese) of strings NNNNN..NNNNN+499:

    # comment (a line starting with #; English text never does)
    @<id>             unit 0 of the string (same as @<id>.0)
    @<id>.<unit>
    @<id>.*           every unit of the string     @<a>-<b>.*  every unit of a range
    @<id>!            the whole string, skeleton included, in full notation (rewrites the structure)
    English text, possibly over several physical lines (joined with spaces).

  \\n       line break (spaces around it are dropped)      \\_  a space that stripping would eat
  \\p       page break (message windows the game wraps: narration, officer speech)
  =        (whole text) keep the Japanese of this unit
  <empty>  (whole text) the unit prints nothing (Japanese verb endings, particles, readings...)
  Codes are written as `show` prints them: <officer0.ﾚ> <num0> <c25>...</c> <call 14>. Codes may
  move, repeat or be dropped; an argument (<officer1..>, <num0>, <str0>...) must be one that the
  Japanese string, or a string that jumps to it, uses. Kana toggles <K> <H> <k> are dropped.
  A literal '<' is written {3C}. printf formats (%d %4d %s) of a unit stay, in the same order.

Translation memory: a unit without English takes the English of a unit with the same Japanese
bytes (either file; explicit English always wins). Name strings (officer names, tools/tokens.py:
they become dictionary tokens at build time and must be plain ASCII) share only with each other.

usage:
    tl.py show  FILE [from] [to] [--todo] [--raw]    # Japanese units (half-width kana shown as
                                                     # hiragana/katakana; --raw = as stored)
    tl.py entry FILE ID                    # one string in full notation (skeleton + text)
    tl.py apply FILE batch.txt             # validate a batch, merge it into tl/FILE/
                                           # (nothing is written if there are errors)
    tl.py check [-v]                       # validate everything in tl/
    tl.py stats                            # progress
"""
import collections, contextlib, fcntl, json, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(__file__))
import msgfile, msgscript, setup, tokens, wrap

TL = os.environ.get('S9_TL') or os.path.join(setup.ROOT, 'tl')
FILES = {'msg': 'M_MSG.S9', 'rtdn': 'M_RTDN.S9'}
FILE_ENTRIES = 500                 # strings per tl file
OUT_LIMIT = 0x4AE                  # expander output buffer (notes/survey/msg.md 3.1); per expansion
KEEP, EMPTY = '=', '<empty>'
PAGE = '\\p'                       # page break in windows the game wraps (tools/wrap.py)
SLOT = re.compile(r'(?:%s|num|str)\d' % '|'.join(msgscript.CATS))
PRINTF = re.compile(rb'%-?\d*[ds]')

# ---------------------------------------------------------------- Japanese rows

_ROWS, _TOKS, _KNOWN = {}, {}, {}

def rows_of(n):
    """[jp bytes] of file n (from script/msg, made by setup.py)."""
    if n not in _ROWS:
        p = setup.msg_json(FILES[n])
        if not os.path.exists(p):
            sys.exit('%s missing: run tools/setup.py first' % p)
        _ROWS[n] = [msgscript.compile(r['jp']) for r in json.load(open(p, encoding='utf-8'))]
    return _ROWS[n]

def units_of(n, e):
    """(tokens, unit spans) of string e of file n."""
    k = (n, e)
    if k not in _TOKS:
        toks = msgscript.tokens(rows_of(n)[e])
        _TOKS[k] = toks, msgscript.units(toks)
    return _TOKS[k]

def raw(toks):
    return b''.join(t.raw for t in toks)

def slots(toks):
    return {m for t in toks if t.kind in ('val', 'if', 'skip') for m in SLOT.findall(t.arg)}

def known(n, e):
    """Arguments that are set when string e is shown: its own and those of every string that
    jumps to or calls it (transitively)."""
    if n not in _KNOWN:
        rows = rows_of(n)
        own = [slots(units_of(n, i)[0]) for i in range(len(rows))]
        todo = collections.deque(range(len(rows)))
        while todo:
            i = todo.popleft()
            for t in units_of(n, i)[0]:
                if t.kind in ('jump', 'call') and t.arg < len(rows) and not own[i] <= own[t.arg]:
                    own[t.arg] |= own[i]
                    todo.append(t.arg)
        _KNOWN[n] = own
    return _KNOWN[n][e]

# ---------------------------------------------------------------- tl files

KEY = re.compile(r'@(\d+)(?:-(\d+))?(?:\.(\d+|\*)|(!))?\s*')

def _key(a, b, u, bang):
    return '%s%s%s' % (a, '-' + b if b else '', '!' if bang else '.' + u if u and u != '0' else '')

def parse_tl(path):
    """-> {key: text}, key as written without '@': '12', '12.3', '12.*', '63-99.*' or '12!'."""
    out, key, buf = {}, None, []
    def flush():
        if key is not None:
            out[key] = ' '.join(buf)
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        m = KEY.fullmatch(line)
        if m:
            flush()
            a, b, u, bang = m.groups()
            if b and u != '*':
                sys.exit('%s: %s: a range needs .*' % (path, line))
            key, buf = _key(a, b, u, bang), []
        elif line.lstrip().startswith('#'):
            continue
        elif key is not None and line.strip():
            buf.append(line.strip())
    flush()
    return out

def key_order(k):
    """(first id, last id, unit): unit -1 = every unit, -2 = whole-string rewrite."""
    a, b, u, bang = re.fullmatch(r'(\d+)(?:-(\d+))?(?:\.(\d+|\*)|(!))?', k).groups()
    return int(a), int(b or a), -2 if bang else -1 if u == '*' else int(u or 0)

def tl_dir(n):
    return os.path.join(TL, n)

def tl_path(n, entry):
    return os.path.join(tl_dir(n), '%05d.txt' % (entry // FILE_ENTRIES * FILE_ENTRIES))

def load_tl(n):
    """{key: text} of all tl files of file n."""
    out = {}
    d = tl_dir(n)
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith('.txt'):
                out.update(parse_tl(os.path.join(d, f)))
    return out

def expand(n, keys):
    """{key: text} -> {(id, unit): text}; explicit units beat N.*, which beats ranges.
    Unit -2 = whole-string rewrite."""
    out = {}
    rows = rows_of(n)
    for k in sorted(keys, key=lambda k: (('-' not in k) + ('*' not in k), key_order(k))):
        a, b, u = key_order(k)
        for e in range(a, b + 1):
            if u != -1 or e >= len(rows):
                out[(e, max(u, 0) if u != -2 else -2)] = keys[k]
            else:
                for i in range(len(units_of(n, e)[1])):
                    out[(e, i)] = keys[k]
    return out

def write_tl(path, new):
    """Merge {key: text} into a tl file: existing blocks are replaced in place (comments
    and order kept), new ones appended in key order."""
    lines = open(path, encoding='utf-8').read().split('\n') if os.path.exists(path) else []
    out, i, done = [], 0, set()
    while i < len(lines):
        m = KEY.fullmatch(lines[i])
        key = _key(*m.groups()) if m else None
        if key in new:
            out += [lines[i], new[key]]
            done.add(key)
            i += 1
            while i < len(lines) and lines[i].strip() and not KEY.fullmatch(lines[i]) \
                    and not lines[i].lstrip().startswith('#'):
                i += 1
            continue
        out.append(lines[i])
        i += 1
    while out and out[-1] == '':
        out.pop()
    for k in sorted(set(new) - done, key=key_order):
        out += ['@' + k, new[k]]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')

# ---------------------------------------------------------------- English -> bytes

def english_tokens(src):
    """tl text of one unit -> tokens (kana toggles dropped)."""
    if src == EMPTY:
        return []
    s = re.sub(r'\\n +', r'\\n', src).replace('\\_', ' ')
    s = re.sub(r' *(\\[np]) *', r'\1', s)
    out = []
    for i, part in enumerate(s.split(PAGE)):
        if i:
            out.append(msgscript.Token('text', bytes([wrap.PAGE])))
        out += [t for t in msgscript.tokens(msgscript.compile(part)) if t.kind != 'kana']
    return out

# ---------------------------------------------------------------- boxes and line breaks

# How a string is shown (notes/boxmap/sinks.md; ranges in tools/boxes.tsv):
#   wrap  'game'  the game wraps it (tools/wrap.py): write flowing text, \p = new page; checks only
#         'build' tl.py breaks the lines at px when it builds (a \n written in tl/ stays a break)
#         'none'  drawn as written (cells, labels, lines of their own): warning when a line passes px
#   px    usable width in pixels (0 = not known), lines = lines per page (paged) or in the box,
#   cap   bytes of a buffer the text is copied into (0 = none known)
Sink = collections.namedtuple('Sink', 'wrap px lines paged cap note')
MAX_PAGES = 16                     # page buffers of the narration windows (elf2.md section 7)
SINKS = {
    'narration': Sink('game', wrap.NARRATION, 3, True, 0, 'narration window, auto-sized, 3 lines a page'),
    'speech':    Sink('game', wrap.SPEECH, 3, True, 0, 'officer speech box beside the portrait, 3 lines a page'),
    'still':     Sink('game', wrap.NARRATION, 3, True, 199, 'narration beside a picture (real-time copy: 199 bytes)'),
    'mapspeech': Sink('build', 340, 2, False, 199, 'speech balloon on the battle map, real-time (width guessed)'),
    'log':       Sink('none', 500, 1, False, 118, 'one-line map message (cut at 118 bytes)'),
    'duel':      Sink('build', 400, 3, False, 0, 'duel line: every line is a page, 3 at most (width guessed)'),
    'sysdlg':    Sink('build', 480, 12, False, 0, 'system dialog, auto-sized, all lines at once (max 584 px)'),
    'choice':    Sink('build', 480, 8, False, 1039, 'question of a choice dialog, auto-sized'),
    'ending':    Sink('build', 560, 3, True, 0, 'ending text, lines centred by the game (vwf.ending), 3 lines a page'),
    'helpline':  Sink('none', 576, 1, False, 0, 'bottom help line'),
    'help':      Sink('build', 374, 13, False, 0, 'help glossary page: one string = one page (width guessed)'),
    'tutorial-page': Sink('build', 374, 13, False, 0, 'tutorial hint page (help panel shape, guessed)'),
    'tutorial-hint': Sink('none', 576, 1, False, 0, 'one-line tutorial instruction'),
    'desc-item': Sink('build', 286, 4, False, 0, 'item description box (JP 26 cells x 4 lines; width guessed)'),
    'desc-1line': Sink('none', 0, 1, False, 0, 'one line in an info panel (width not known)'),
    'desc-kingdom': Sink('none', 330, 1, False, 0, 'kingdom list Info column (list window ~435 px minus the name column; measured)'),
    'desc-title': Sink('none', 280, 1, False, 0, 'court-title list Info column (435 px window - 13-cell title column; measured)'),
    'desc-tactic': Sink('none', 300, 1, False, 0, 'tactic list Info column (Train > Tactics picker: ~305 px; measured)'),
    'desc-rank':  Sink('none', 264, 1, False, 0, 'rank list Info column (435 px window - 14-cell rank column; inferred)'),
    'scenario-desc': Sink('build', 407, 12, False, 0, 'scenario description box (37 cells x 12 lines)'),
    'story-desc': Sink('build', 330, 14, False, 0, 'trial story description (select screen, 15 cells x 14 lines, measured)'),
    'challenge-desc': Sink('build', 330, 13, False, 0, 'challenge scenario description (15 cells x 13 lines above the Difficulty pill, measured)'),
    'bio':       Sink('build', wrap.BIO, 4, False, 0, 'officer biography page (4 lines; the game also wraps it, tools/wrap.py)'),
    'desc-formation': Sink('game', 308, 2, False, 0, 'formation Info box (Select Formation panel: 0x241BE0 wrap 28 cells, tools/infopanel.py)'),
    'bioauto':   Sink('game', wrap.BIO, 4, False, 0, 'biography page text of an officer without a biography: flowing text, 4 lines'),
    'cell':      Sink('none', 0, 0, False, 0, 'list cell / label: no wrap, column width not known'),
    'name':      Sink('none', 0, 1, False, 0, 'name string (tools/tokens.py)'),
    'unused':    Sink('none', 0, 0, False, 0, 'empty / unused'),
    'unknown':   Sink('none', 0, 0, False, 0, 'box not known yet: keep the line structure of the Japanese'),
}
_BOXES = None

def sink_name(n, e):
    global _BOXES
    if _BOXES is None:
        _BOXES = collections.defaultdict(list)
        p = os.path.join(os.path.dirname(__file__), 'boxes.tsv')
        if os.path.exists(p):
            for line in open(p, encoding='utf-8'):
                if line.strip() and not line.startswith('#'):
                    f, a, b, sink = line.rstrip("\n").split('\t')[:4]
                    assert sink in SINKS, sink
                    _BOXES[f].append((int(a), int(b), sink))
    if n == 'msg' and tokens.flag_of(e) is not None:
        return 'name'
    for a, b, sink in reversed(_BOXES[n]):
        if a <= e <= b:
            return sink
    return 'unknown'

def sink_of(n, e):
    return SINKS[sink_name(n, e)]

def sink_label(n, e):
    name = sink_name(n, e)
    k = SINKS[name]
    how = {'game': 'the game wraps: flowing text, \\p = new page', 'build': 'wrapped at build time',
           'none': 'no wrapping: one line unless you write \\n'}[k.wrap]
    size = '%d px' % k.px if k.px else 'width not known'
    lines = ', %d lines%s' % (k.lines, ' a page' if k.paged else '') if k.lines else ''
    return '%s: %s%s, %s%s' % (name, size, lines, how, ', <= %d bytes' % k.cap if k.cap else '')

# Worst-case pixel widths of the values the game inserts (English names from tl/ are not known
# per call): prefix of the argument -> px.
EST = (('officer', 130), ('force', 130), ('place', 90), ('item', 120), ('tactic', 110), ('num', 40),
       ('str', 110), ('g', 60), ('call', 90), ('', 110))

def _est(t):
    name = 'call' if t.kind == 'call' else t.arg
    return next(w for k, w in EST if name.startswith(k))

def atoms(toks):
    """Tokens -> [(kind, px, estimated, token or bytes)]: kind 'c' character / value, ' ' space,
    'n' newline, 'p' page break, '0' no width (colours)."""
    out = []
    for t in toks:
        if t.kind == 'text':
            b, i = t.raw, 0
            while i < len(b):
                k = 2 if msgscript.is_lead(b[i]) and i + 1 < len(b) else 1
                c = b[i:i + k]
                kind = ' ' if c == b' ' else 'p' if c[0] == wrap.PAGE else 'n' if c == b'\n' else 'c'
                out.append((kind, wrap.vwf.width(c) if kind in 'c ' else 0, False, c))
                i += k
        elif t.kind == 'nl':
            out.append(('n', 0, False, t))
        elif t.kind in ('val', 'call'):
            out.append(('c', _est(t), True, t))
        else:
            out.append(('0', 0, False, t))
    return out

def lay_out(toks, px, lines=3):
    """Lines as the wrap of tools/wrap.py makes them (px = 0: no wrapping) ->
    [(atoms of the line, px, estimated)]; a page break pads to a multiple of `lines`."""
    rows, cur, x, space = [], [], 0, None

    def close():
        nonlocal cur, x, space
        rows.append((cur, sum(a[1] for a in cur), any(a[2] for a in cur)))
        cur, x, space = [], 0, None

    for a in atoms(toks):
        k, w = a[0], a[1]
        if k == 'n':
            close()
            continue
        if k == 'p':
            if cur:
                close()
            while len(rows) % lines:
                close()
            continue
        if px and k == 'c' and x + w > px:
            if space is not None:
                i = space
                rest = cur[i + 1:]
                cur = cur[:i]
                close()
                cur, x = rest, sum(r[1] for r in rest)
            if x + w > px and x:
                close()
        cur.append(a)
        x += w
        if k == ' ':
            space = len(cur) - 1
    close()
    return rows

def broken(toks, px):
    """Tokens with the line breaks of lay_out made explicit (for 'build' sinks)."""
    out = []
    for i, (row, _, _) in enumerate(lay_out(toks, px, 1)):
        if i:
            out.append(msgscript.Token('nl', b'\n'))
        while row and row[-1][0] == ' ':
            row = row[:-1]
        for a in row:
            if isinstance(a[3], msgscript.Token):
                out.append(a[3])
            elif out and out[-1].kind == 'text':
                out[-1] = msgscript.Token('text', out[-1].raw + a[3])
            else:
                out.append(msgscript.Token('text', a[3]))
    return out

def check_layout(n, e, et, jt=None):
    """Warnings and errors of the layout of an English unit in its box (jt = the Japanese unit:
    paged boxes warn when the English needs more pages than the Japanese)."""
    errs, warns = [], []
    k = sink_of(n, e)
    name = sink_name(n, e)
    size = len(raw(et))
    if k.cap and size > k.cap:
        errs.append('%d bytes: a %s holds %d (the rest is cut)' % (size, name, k.cap))
    if k.wrap == 'none' and any(t.raw == bytes([wrap.PAGE]) for t in et):
        errs.append('\\p in a box the game does not wrap (%s)' % name)
    rows = lay_out(et, k.px if k.wrap != 'none' else 0, k.lines or 3)
    if k.px:
        for i, (_, w, est) in enumerate(rows):
            if w > k.px:
                (warns if k.wrap == 'none' or est else errs).append(
                    'line %d is %s%d px: the %s box has %d px%s' % (i + 1, '~' if est else '', w, name, k.px,
                                                                  ' (a word wider than the box)' if k.wrap != 'none' else ''))
    if k.lines:
        limit = k.lines * MAX_PAGES if k.paged else k.lines
        if len(rows) > limit:
            est = any(r[2] for r in rows)
            (warns if est else errs).append('%d lines%s: the %s box has %d%s' % (
                len(rows), ' (estimated widths)' if est else '', name, k.lines, ' a page x %d pages' % MAX_PAGES
                if k.paged else ''))
        if k.paged and jt is not None and len(rows) > k.lines:
            jl = 1
            for t in jt:
                if t.kind == 'nl' or (t.kind == 'text' and b'\n' in t.raw):
                    jl += 1 if t.kind == 'nl' else t.raw.count(b'\n')
                if t.kind == 'text' and bytes([wrap.PAGE]) in t.raw:
                    jl = -(-jl // k.lines) * k.lines + 1
            jp, ep = -(-jl // k.lines), -(-len(rows) // k.lines)
            if ep > jp:
                warns.append('%d pages (the Japanese has %d): shorten unless the meaning needs it' % (ep, jp))
    return errs, warns

def check_unit(n, e, jt, et):
    """Errors and warnings of an English unit (tokens et) against its Japanese unit (tokens jt)."""
    errs, warns = [], []
    bad = [t for t in et if t.kind in msgscript.STRUCTURAL]
    if bad:
        errs.append('structural code in a unit: %s' % msgscript.show(bad))
    have = known(n, e)
    calls = {t for t in units_of(n, e)[0] if t.kind == 'call'}
    colour = None
    for t in et:
        if t.kind == 'val':
            for s in SLOT.findall(t.arg):
                if s not in have:
                    errs.append('%s is not an argument of this string: %s' % (s, msgscript.show1(t)))
        elif t.kind == 'call':
            if t.arg >= len(rows_of(n)):
                errs.append('no such message: %s' % msgscript.show1(t))
            elif t not in calls:
                warns.append('call not in the Japanese string: %s' % msgscript.show1(t))
        elif t.kind == 'colour':
            if t.arg != msgscript.DEFAULT_COLOUR and colour is not None:
                warns.append('colour %d set while colour %d is active' % (t.arg, colour))
            colour = None if t.arg == msgscript.DEFAULT_COLOUR else t.arg
        elif t.kind == 'text':
            s = t.raw.decode('cp932', 'replace')
            if re.search('[｡-ﾟ]', s):
                errs.append('half-width kana in English (the game turns them into hiragana)')
            elif re.search('[^ -~-\x08]', s):
                warns.append('non-ASCII text: %s' % ''.join(sorted(set(re.findall('[^ -~\x08]', s)))))
    jc = None
    for t in jt:
        if t.kind == 'colour':
            jc = None if t.arg == msgscript.DEFAULT_COLOUR else t.arg
    if colour is not None and jc is None:
        errs.append('colour %d not closed with </c>' % colour)
    fmt = lambda toks: PRINTF.findall(b''.join(t.raw for t in toks if t.kind == 'text'))
    if fmt(jt) != fmt(et):
        errs.append('printf formats differ from the Japanese unit: %s' % b' '.join(fmt(jt)).decode())
    if len(raw(et)) > OUT_LIMIT:
        errs.append('unit of %d bytes: the expander output is %d bytes' % (len(raw(et)), OUT_LIMIT))
    return errs, warns

def build_entry(n, e, english, log):
    """English bytes of string e, or None when nothing changes. english = {(id, unit): text}
    (after the translation memory). log(kind, key, message), kind 'error' | 'warning'."""
    toks, spans = units_of(n, e)
    if (e, -2) in english:                              # whole-string rewrite
        key = '%s:%d!' % (n, e)
        try:
            new = msgscript.compile(english[(e, -2)])
        except (msgscript.ParseError, ValueError) as x:
            log('error', key, str(x))
            return None
        nt = msgscript.tokens(new)
        if any(t.kind == 'hex' for t in nt) or not nt or nt[-1].kind not in ('end', 'jump'):
            log('error', key, 'a rewritten string must be clean codes and finish with <end> or <jump>')
            return None
        if sum(t.kind == 'if' for t in nt) > sum(t.kind == 'end' for t in nt) - (nt[-1].kind == 'end'):
            log('error', key, 'every <if> needs its own <end>')
            return None
        return new
    out, pos, changed = [], 0, False
    for u, (a, z) in enumerate(spans):
        out += toks[pos:a]
        pos = z
        src = english.get((e, u))
        if src is None or src == KEEP:
            out += toks[a:z]
            continue
        key = '%s:%d%s' % (n, e, '.%d' % u if u else '')
        try:
            et = english_tokens(src)
        except (msgscript.ParseError, ValueError) as x:
            log('error', key, str(x))
            out += toks[a:z]
            continue
        errs, warns = check_unit(n, e, toks[a:z], et)
        k = sink_of(n, e)
        if k.wrap == 'build' and k.px:
            et = broken(et, k.px)
        e2, w2 = check_layout(n, e, et, toks[a:z])
        errs, warns = errs + e2, warns + w2
        for m in errs:
            log('error', key, m)
        for m in warns:
            log('warning', key, m)
        out += et
        changed = True
    out += toks[pos:]
    for k in english:
        if k[0] == e and k[1] >= len(spans):
            log('error', '%s:%d.%d' % (n, e, k[1]), 'no such unit (the string has %d)' % len(spans))
    # through the notation: compile() seals a literal / bare object before text that it would swallow
    return msgscript.compile(msgscript.show(out)) if changed else None

# ---------------------------------------------------------------- translation memory, build

def domain(n, e):
    """Translation-memory domain: name strings (tools/tokens.py) only share with each other."""
    return 'name' if n == 'msg' and tokens.flag_of(e) is not None else 'text'

def memory(tls):
    """{(domain, jp unit bytes): English} from every explicit unit of every file (first one wins)."""
    tm = {}
    for n in FILES:
        for (e, u), src in sorted(tls.get(n, {}).items()):
            if u < 0 or src == KEEP or e >= len(rows_of(n)):
                continue
            toks, spans = units_of(n, e)
            if u < len(spans):
                tm.setdefault((domain(n, e), raw(toks[spans[u][0]:spans[u][1]])), src)
    return tm

def with_memory(n, explicit, tm):
    out = dict(explicit)
    for e in range(len(rows_of(n))):
        toks, spans = units_of(n, e)
        for u, (a, z) in enumerate(spans):
            if (e, u) not in out:
                src = tm.get((domain(n, e), raw(toks[a:z])))
                if src is not None:
                    out[(e, u)] = src
    return out

def load_all():
    return {n: expand(n, t) if t else {} for n, t in ((n, load_tl(n)) for n in FILES)}

def build_all(tls=None, quiet=True, warn_for=None):
    """-> ({member name: bytes} of the changed files, [errors]). Prints errors (and warnings unless quiet)."""
    if tls is None:
        tls = load_all()
    files, errors, nwarn = {}, [], 0
    if not any(tls.values()):
        return files, errors
    tm = memory(tls)

    def log(kind, key, msg):
        nonlocal nwarn
        if kind == 'error':
            errors.append((key, msg))
        else:
            nwarn += 1
        if kind == 'error' or (not quiet and (warn_for is None or int(key.split(':')[1].split('.')[0])
                                                in warn_for.get(key.split(':')[0], ()))):
            print('%s: %s: %s' % (kind, key, msg))

    for n in FILES:
        rows = rows_of(n)
        english = with_memory(n, tls.get(n, {}), tm)
        for (e, u) in tls.get(n, {}):
            if e >= len(rows):
                log('error', '%s:%d' % (n, e), 'no such string (the file has %d)' % len(rows))
        out, changed = [], False
        for e in range(len(rows)):
            new = build_entry(n, e, english, log)
            changed |= new is not None
            out.append(rows[e] if new is None else new)
        if changed:
            files[FILES[n]] = msgfile.pack(out)
    if nwarn and quiet:
        print('%d warnings (tl.py check -v)' % nwarn)
    return files, errors

@contextlib.contextmanager
def locked():
    os.makedirs(TL, exist_ok=True)
    with open(os.path.join(TL, '.lock'), 'w') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield

def apply(n, batch):
    """Validate a batch file with everything else in tl/ and merge it in."""
    with locked():
        new = parse_tl(batch)
        tls = {b: load_tl(b) for b in FILES}
        tls[n].update(new)
        print('%s: %d texts from %s' % (n, len(new), batch))
        mine = {n: {e for e, _ in expand(n, new)}}
        _, bad = build_all({b: expand(b, t) for b, t in tls.items()}, quiet=False, warn_for=mine)
        if bad:
            print('%d errors: nothing written' % len(bad))
            return False
        files = collections.defaultdict(dict)
        for k, v in new.items():
            files[tl_path(n, key_order(k)[0])][k] = v
        for path, keys in files.items():
            write_tl(path, keys)
    stats(n)
    return True

# ---------------------------------------------------------------- show / stats

HW = 'ｦｧｨｩｪｫｬｭｮｯｰｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ'
HI = 'をぁぃぅぇぉゃゅょっーあいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわん'
KATA = 'ヲァィゥェォャュョッーアイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワン'

def readable(s, kata=False):
    """Half-width kana -> hiragana (katakana in <K> mode), voicing marks combined: what the game shows."""
    s = s.translate(str.maketrans(HW, KATA if kata else HI))
    s = s.replace('ﾞ', '゙').replace('ﾟ', '゚')
    return unicodedata.normalize('NFC', s)

def unit_str(toks, plain=False):
    """A Japanese unit for display. Katakana mode ends at any code, as in the expander."""
    if plain:
        return msgscript.show(toks)
    out, kata = [], False
    for t in toks:
        if t.kind == 'text':
            out.append(readable(msgscript.show1(t), kata))
            continue
        if t.kind == 'kana':
            kata = t.arg in 'Kk'
            if t.arg == 'k':
                out.append('<k>')
            continue
        kata = False
        out.append(msgscript.show1(t))
    return ''.join(out)

def show(n, a=0, b=None, todo=False, plain=False):
    tls = load_all()
    tm = memory(tls)
    seen = {}
    rows = rows_of(n)
    for e in range(a, min(b if b is not None else len(rows), len(rows))):
        toks, spans = units_of(n, e)
        whole = (e, -2) in tls[n]
        if any(msgscript.has_japanese(toks[x:z]) for x, z in spans):
            print('# [%s]' % sink_label(n, e))
        for u, (x, z) in enumerate(spans):
            if not msgscript.has_japanese(toks[x:z]):
                continue
            jb = raw(toks[x:z])
            if whole or (e, u) in tls[n]:
                mark = ' [done]'
            elif (domain(n, e), jb) in tm:
                mark = ' [tm]'
            elif jb in seen:
                mark = ' [same as @%d%s]' % (seen[jb][0], '.%d' % seen[jb][1] if seen[jb][1] else '')
            else:
                mark = ''
                seen[jb] = (e, u)
            if todo and mark:
                continue
            ctx = msgscript.context(toks, x)
            print('@%d%s%s%s\n%s' % (e, '.%d' % u if u else '', mark, '  # ' + ctx if ctx else '',
                                     unit_str(toks[x:z], plain)))

def show_entry(n, e):
    print(msgscript.show(units_of(n, e)[0]))

def stats(only=None):
    tls = load_all()
    tm = memory(tls)
    T = D = M = 0
    for n in FILES:
        total = done = mem = 0
        for e in range(len(rows_of(n))):
            toks, spans = units_of(n, e)
            whole = (e, -2) in tls[n]
            for u, (a, z) in enumerate(spans):
                if not msgscript.has_japanese(toks[a:z]):
                    continue
                total += 1
                if whole or (e, u) in tls[n]:
                    done += 1
                elif (domain(n, e), raw(toks[a:z])) in tm:
                    mem += 1
        T, D, M = T + total, D + done, M + mem
        if only is None or n == only:
            print('%-5s: %5d/%5d units translated (+%d from memory) = %.1f%%' %
                  (n, done, total, mem, 100 * (done + mem) / max(total, 1)))
    if only is None:
        print('total: %5d/%5d units translated (+%d from memory) = %.1f%%' % (D, T, M, 100 * (D + M) / T))

def _file(s):
    if s not in FILES:
        sys.exit('FILE must be msg or rtdn')
    return s

if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('-')]
    cmd = args[0] if args else ''
    if cmd == 'show' and len(args) >= 2:
        show(_file(args[1]), *(int(x) for x in args[2:4]), todo='--todo' in sys.argv, plain='--raw' in sys.argv)
    elif cmd == 'entry' and len(args) == 3:
        show_entry(_file(args[1]), int(args[2]))
    elif cmd == 'apply' and len(args) == 3:
        sys.exit(0 if apply(_file(args[1]), args[2]) else 1)
    elif cmd == 'check':
        with locked():
            sys.exit(1 if build_all(quiet='-v' not in sys.argv)[1] else 0)
    elif cmd == 'stats':
        stats()
    else:
        sys.exit(__doc__)
