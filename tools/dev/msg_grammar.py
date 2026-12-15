"""Reference tokenizer for the message bytecode of Sangokushi IX PUK (M_MSG.S9 / M_RTDN.S9), survey part 2.

Ported from the San11 tool of the same name and re-checked against the expander of SLPM_656.73 (vaddr):
main loop 0x210120, control dispatch 0x210260, structure-token reader 0x210540, 01-commands 0x2107F0,
condition 0x210B40 / compare 0x210D80, expression 0x20FF50, number 0x20FE50, term 0x211870, variable
classifier 0x211A70, object handlers 0x211F30.. , ESC 0x211310, globals 0x212B90 (table 0x4536C0).

  load(ver, name) -> list of raw strings     pack(strings, size) -> file bytes
  parse(bytes) -> tokens, build(tokens) -> bytes (rebuilt from the parsed FIELDS, so build(parse(b)) == b
  proves that the fields capture every byte), show(tokens) -> readable text with {..} tags (one-way).

usage: .venv/bin/python tools/dev/msg_grammar.py                  statistics -> notes/survey/msg/grammar_stats.txt
       .venv/bin/python tools/dev/msg_grammar.py show jp|us M_MSG|M_RTDN FIRST [COUNT]
       .venv/bin/python tools/dev/msg_grammar.py dump             TSV dumps -> notes/survey/msg/
"""
import collections, os, struct, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'notes', 'survey', 'msg')
FILES = [('jp', 'M_MSG'), ('us', 'M_MSG'), ('jp', 'M_RTDN'), ('us', 'M_RTDN')]
CAT_NAMES = ['officer', 'cat1', 'item', 'force', 'cat4', 'unit', 'place', 'tactic', 'cat8', 'cat9']   # names: data guesses
STRUCT = {4: 'if', 5: 'end', 6: 'open', 7: 'close', 8: 'else', 9: 'elif'}
# globals 02 C9..DF (table 0x4536C0): operand layout read in the handlers
G_EXPR = (0xC9, 0xCA, 0xDD)                  # one expression
G_OFF2 = (0xCC, 0xCD, 0xCE, 0xCF, 0xD0, 0xD1, 0xD9)   # two officer references (2 raw bytes each)
G_OFF_EXPR = (0xD2, 0xD3)                    # officer reference + expression
G_FORCE2 = (0xDA,)                           # two force references
G_OFF1 = (0xDE, 0xDF)                        # one officer reference
G_NONE = (0xD4, 0xD5, 0xD6, 0xD7, 0xD8, 0xDC)


class Anomaly(Exception):
    pass


def load(ver, name):
    b = open(os.path.join(ROOT, 'extract', ver, 'pk', name + '.S9'), 'rb').read()
    n = struct.unpack_from('<H', b)[0]
    offs = list(struct.unpack_from('<%dI' % n, b, 2))
    end = len(b)
    while end > offs[-1] and b[end - 1] == 0:
        end -= 1
    assert offs[0] == 2 + 4 * n and not any(b[end:])
    return [b[a:z] for a, z in zip(offs, offs[1:] + [end])]


def pack(strs, size=None):
    n = len(strs)
    out, offs = bytearray(), []
    for s in strs:
        offs.append(2 + 4 * n + len(out))
        out += s
    b = struct.pack('<H%dI' % n, n, *offs) + bytes(out)
    return b + bytes(-len(b) % 2048) if size is None else b + bytes(size - len(b))


def var_class(x):
    """0x211A70: variable byte -> (category, slot)."""
    if 0x01 <= x < 0x65:
        return (x - 1) // 10, (x - 1) % 10
    if 0x65 <= x < 0x6E:
        return 10, x - 0x65
    if 0x79 <= x < 0x82:
        return 11, x - 0x79
    if x == 0x8C:
        return 12, 0
    if x >= 0xC9:
        return 13, x - 0xC9
    return 0xFF, x


class Parser:
    def __init__(self, b, notes):
        self.b, self.i, self.notes = b, 0, notes

    def rd(self):
        if self.i >= len(self.b):
            raise Anomaly('operand runs past the end of the string')
        c = self.b[self.i]
        self.i += 1
        return c

    def peek(self):
        return self.b[self.i] if self.i < len(self.b) else -1

    def note(self, what):
        self.notes.append(what)

    def ref(self, lo, what):
        r = bytes([self.rd(), self.rd()])
        if r[0] != 2 or not lo <= r[1] < lo + 6:
            self.note('%s reference %s unexpected' % (what, r.hex()))
        return r

    # ---- expressions ------------------------------------------------------------------------------
    def term(self):
        c = self.rd()
        if c == 0x02:
            x = self.rd()
            cat, slot = var_class(x)
            if cat == 0xFF:
                self.note('02 %02X: variable byte outside every class (value 0)' % x)
                return ('var', x, None, None)
            if cat <= 9:
                if slot >= 6:
                    self.note('02 %02X: slot %d >= 6 (handler returns 0, reads no property)' % (x, slot))
                    return ('var', x, None, None)
                if self.peek() >= 0x20:          # 0x211FA4: property byte < 0x20 is un-read -> the object itself
                    return ('var', x, self.rd(), None)
                return ('var', x, None, None)
            if cat in (10, 11):
                if slot >= 6:
                    self.note('02 %02X: argument slot %d >= 6' % (x, slot))
                return ('var', x, None, None)
            if cat == 12:                        # 0x211310: ESC [ + value of the next TERM when it is < 0x1F
                return ('var', x, None, [self.term()])
            extra = None
            if x in G_EXPR:
                extra = self.expr()
            elif x in G_OFF2:
                extra = self.ref(1, 'officer') + self.ref(1, 'officer')
            elif x in G_OFF_EXPR:
                extra = (self.ref(1, 'officer'), self.expr())
            elif x in G_FORCE2:
                extra = self.ref(0x1F, 'force') + self.ref(0x1F, 'force')
            elif x in G_OFF1:
                extra = self.ref(1, 'officer')
            elif x not in G_NONE:
                self.note('02 %02X: global without handler (value 0)' % x)
            return ('var', x, None, extra)
        if c == 0x25 or 0x30 <= c <= 0x39:       # 0x20FE50: optional %, then up to 10 more digits
            digits = bytearray() if c == 0x25 else bytearray([c])
            n = 0
            while n < 10 and 0x30 <= self.peek() <= 0x39:
                digits.append(self.rd())
                n += 1
            if c == 0x25 and not digits:
                self.note("'%' term without digits")
            return ('num', c == 0x25, bytes(digits))
        self.note('term: byte %02X consumed as value 0' % c)
        return ('junk', c)

    def expr(self):
        e = [self.term()]
        while self.peek() == 0x03:
            self.rd()
            op = self.rd()
            if op not in b'+-*/%':
                self.note('03 %02X: unknown arithmetic operator' % op)
            e.append((op, self.term()))
        return e

    def cmp(self):
        a = self.expr()
        if self.peek() == 0x04:
            self.rd()
            op = self.rd()
            if op not in b'!=<>{}':
                self.note('04 %02X: unknown comparison (always false)' % op)
            return (a, op, self.expr())
        return (a, None, None)

    def cond(self):
        c = [self.cmp()]
        while self.peek() == 0x06:
            self.rd()
            op = self.rd()
            if op not in b'&|':
                self.note('06 %02X: unknown logical operator' % op)
            c.append((op, self.cmp()))
        return c

    # ---- text level -------------------------------------------------------------------------------
    def parse(self):
        b, out = self.b, []
        run = bytearray()

        def flush():
            if run:
                out.append(('text', bytes(run)))
                run.clear()

        while self.i < len(b):
            c = self.rd()
            if c >= 0x20:
                run.append(c)
                if 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC:      # 0x2101D0: lead byte copies the next byte blindly
                    if self.i < len(b):
                        run.append(self.rd())
                    else:
                        self.note('SJIS lead byte at end of string')
                continue
            flush()
            if c == 0x0A:
                out.append(('nl',))
            elif c in (0x08, 0x09):
                out.append(('raw', c))
            elif c == 0x05:
                if self.i + 1 < len(b) and b[self.i] == 5 and 4 <= b[self.i + 1] <= 9:
                    t = b[self.i + 1]
                    self.i += 2
                    if t in (4, 9):
                        out.append((STRUCT[t], self.cond()))
                    else:
                        out.append((STRUCT[t],))
                else:
                    self.note('05 not followed by 05 04..09 (expander error flag)')
                    out.append(('ignored', c))
            elif c == 0x01:
                op = self.rd()
                if op in (0x43, 0x4A) and self.i >= len(b):
                    # JP 15718-15720, 15801: `01 J` without id as the last two bytes, after the final END
                    # (never reached: the END before it ends the expansion). Kept as a 'cut' token.
                    if not out or out[-1][0] != 'end':
                        self.note('truncated 01 %c that is reachable' % op)
                    out.append(('cut', op))
                elif op in (0x43, 0x4A):
                    lo, hi = self.rd(), self.rd()
                    out.append(('call' if op == 0x43 else 'jump', lo | hi << 8))
                elif op in (0x52, 0x53):
                    out.append(('ret' if op == 0x52 else 'skip', self.expr()))
                elif op in (0x46, 0x4D):
                    out.append(('cmd', op))
                else:
                    self.note('01 %02X: unknown command (ignored)' % op)
                    out.append(('cmd', op))
            elif c == 0x02:
                self.i -= 1
                out.append(('val', self.expr()))
            elif c in (0x1A, 0x1B):
                op = self.rd()
                if op in b'BFC':                 # 0x210480: code, letter and ONE more raw byte go to the output
                    out.append(('esc', c, op, self.rd()))
                else:
                    if op not in b'kHK':
                        self.note('%02X %02X: unknown escape (dropped)' % (c, op))
                    out.append(('esc', c, op, None))
            else:
                self.note('control byte %02X in text (dropped by the expander)' % c)
                out.append(('ignored', c))
        flush()
        return out


def parse(b, notes=None):
    return Parser(b, [] if notes is None else notes).parse()


# ---- rebuild from fields ---------------------------------------------------------------------------
def b_term(t):
    if t[0] == 'var':
        o = bytes([2, t[1]])
        if t[2] is not None:
            o += bytes([t[2]])
        x = t[3]
        if x is not None:
            if isinstance(x, bytes):
                o += x
            elif isinstance(x, tuple):
                o += x[0] + b_expr(x[1])
            elif t[1] == 0x8C:
                o += b_term(x[0])
            else:
                o += b_expr(x)
        return o
    if t[0] == 'num':
        return (b'%' if t[1] else b'') + t[2]
    return bytes([t[1]])


def b_expr(e):
    return b_term(e[0]) + b''.join(bytes([3, op]) + b_term(t) for op, t in e[1:])


def b_cmp(c):
    return b_expr(c[0]) + (bytes([4, c[1]]) + b_expr(c[2]) if c[1] is not None else b'')


def b_cond(c):
    return b_cmp(c[0]) + b''.join(bytes([6, op]) + b_cmp(x) for op, x in c[1:])


def build(tokens):
    o = bytearray()
    for t in tokens:
        k = t[0]
        if k == 'text':
            o += t[1]
        elif k == 'nl':
            o.append(0x0A)
        elif k in ('raw', 'ignored'):
            o.append(t[1])
        elif k in ('if', 'elif'):
            o += bytes([5, 5, 4 if k == 'if' else 9]) + b_cond(t[1])
        elif k in ('end', 'open', 'close', 'else'):
            o += bytes([5, 5, {'end': 5, 'open': 6, 'close': 7, 'else': 8}[k]])
        elif k in ('call', 'jump'):
            o += bytes([1, 0x43 if k == 'call' else 0x4A, t[1] & 255, t[1] >> 8])
        elif k in ('ret', 'skip'):
            o += bytes([1, 0x52 if k == 'ret' else 0x53]) + b_expr(t[1])
        elif k in ('cmd', 'cut'):
            o += bytes([1, t[1]])
        elif k == 'val':
            o += b_expr(t[1])
        elif k == 'esc':
            o += bytes([t[1], t[2]]) + (bytes([t[3]]) if t[3] is not None else b'')
    return bytes(o)


# ---- readable notation -----------------------------------------------------------------------------
def kana(b, kata):
    """Text bytes -> str the way the expander shows them (half-width kana -> hiragana, katakana after 1B K)."""
    o, i = [], 0
    while i < len(b):
        c = b[i]
        if 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC:
            try:
                o.append(b[i:i + 2].decode('cp932'))
            except UnicodeDecodeError:
                o.append('{x%s}' % b[i:i + 2].hex())
            i += 2
        elif 0xA6 <= c <= 0xDF:
            j = i + 2 if i + 1 < len(b) and b[i + 1] in (0xDE, 0xDF) else i + 1
            s = unicodedata.normalize('NFKC', b[i:j].decode('cp932'))
            if not kata:
                s = ''.join(chr(ord(ch) - 0x60) if 0x30A1 <= ord(ch) <= 0x30F6 else ch for ch in s)
            o.append(s)
            i = j
        elif 0x20 <= c < 0x7F or 0xA1 <= c <= 0xA5:
            o.append(bytes([c]).decode('cp932'))
            i += 1
        else:
            o.append('{x%02X}' % c)
            i += 1
    return ''.join(o)


def ch(c):
    return bytes([c]).decode('cp932') if 0x21 <= c < 0x7F or 0xA1 <= c <= 0xDF else 'x%02X' % c


def ref(two):
    cat, slot = var_class(two[1])
    return '%s%d' % (CAT_NAMES[cat] if cat <= 9 else '?', slot)


def s_term(t):
    if t[0] == 'num':
        return ('%' if t[1] else '') + t[2].decode()
    if t[0] == 'junk':
        return '?%02X' % t[1]
    x, p, extra = t[1:]
    cat, slot = var_class(x)
    if cat <= 9:
        return '%s%d' % (CAT_NAMES[cat], slot) + ('.%s' % ch(p) if p is not None else '')
    if cat == 10:
        return 'num%d' % slot
    if cat == 11:
        return 'str%d' % slot
    if cat == 12:
        return 'esc ' + s_term(extra[0])
    if cat == 13:
        s = 'g%02X' % x
        if isinstance(extra, bytes):
            s += '(%s)' % ','.join(ref(extra[i:i + 2]) for i in range(0, len(extra), 2))
        elif isinstance(extra, tuple):
            s += '(%s,%s)' % (ref(extra[0]), s_expr(extra[1]))
        elif extra is not None:
            s += '(%s)' % s_expr(extra)
        return s
    return 'bad%02X' % x


def s_expr(e):
    return s_term(e[0]) + ''.join(chr(op) + s_term(t) for op, t in e[1:])


def s_cmp(c):
    return s_expr(c[0]) + ({0x7B: '<=', 0x7D: '>='}.get(c[1], chr(c[1])) + s_expr(c[2]) if c[1] is not None else '')


def s_cond(c):
    return s_cmp(c[0]) + ''.join(' %s ' % chr(op) + s_cmp(x) for op, x in c[1:])


def show(tokens, sep='\\n'):
    o, kata = [], False
    for t in tokens:
        k = t[0]
        if k == 'text':
            o.append(kana(t[1], kata))
            continue
        if k == 'esc' and t[3] is None and t[2] in (0x4B, 0x48):
            kata = t[2] == 0x4B              # pure mode switches: visible as katakana / hiragana in the text
            continue
        kata = False                         # 0x210298: every control byte resets the katakana flag
        if k == 'nl':
            o.append(sep)
        elif k in ('raw', 'ignored'):
            o.append('{%02X}' % t[1])
        elif k in ('if', 'elif'):
            o.append('{%s %s}' % (k, s_cond(t[1])))
        elif k in ('end', 'open', 'close', 'else'):
            o.append('{%s}' % k)
        elif k in ('call', 'jump'):
            o.append('{%s %d}' % (k, t[1]))
        elif k in ('ret', 'skip'):
            o.append('{%s %s}' % (k, s_expr(t[1])))
        elif k == 'cmd':
            o.append('{01 %s}' % ch(t[1]))
        elif k == 'cut':
            o.append('{dead 01 %s}' % ch(t[1]))
        elif k == 'val':
            o.append('{%s}' % s_expr(t[1]))
        elif k == 'esc':
            if t[2] == 0x6B:
                kata = True
            o.append('{%s%s%s}' % ('' if t[1] == 0x1B else '1A ', ch(t[2]), '' if t[3] is None else ' %02X' % t[3]))
    return ''.join(o)


# ---- statistics -------------------------------------------------------------------------------------
def walk_terms(e, fn):
    for i, x in enumerate(e):
        t = x if i == 0 else x[1]
        fn(t)
        if t[0] == 'var' and t[3] is not None:
            if isinstance(t[3], list):
                walk_terms(t[3], fn)
            elif isinstance(t[3], tuple):
                walk_terms(t[3][1], fn)


def stats(ver, name, w):
    C = collections.Counter
    strs = load(ver, name)
    kinds, var_x, props, arith, cmps, logic, esc, nums, textbytes, ctx_var = C(), C(), C(), C(), C(), C(), C(), C(), C(), C()
    escarg, targets, anomalies = C(), C(), []
    bad_rt, ends_inside, empties, cut = 0, 0, 0, []
    for sid, raw in enumerate(strs):
        notes = []
        try:
            toks = parse(raw, notes)
        except Anomaly as e:
            anomalies.append((sid, 'PARSE FAILURE: %s' % e))
            continue
        if build(toks) != raw:
            bad_rt += 1
            anomalies.append((sid, 'ROUND TRIP MISMATCH'))
        for n in notes:
            anomalies.append((sid, n))
        if toks and toks[-1][0] == 'cut':
            cut.append(sid)
        elif not toks or toks[-1][0] != 'end':
            anomalies.append((sid, 'string does not end with {end}'))
        ends_inside += sum(1 for t in toks[:-1] if t[0] == 'end')
        empties += len(toks) == 1
        for ti, t in enumerate(toks):
            k = t[0]
            kinds[k] += 1

            def on_term(tm, where=k):
                if tm[0] == 'var':
                    cat, slot = var_class(tm[1])
                    var_x[tm[1]] += 1
                    ctx_var[(where, tm[1])] += 1
                    if cat <= 9:
                        props[(cat, tm[2])] += 1
                    if cat == 12:
                        escarg[s_term(tm[3][0])] += 1
                elif tm[0] == 'num':
                    nums[('%' if tm[1] else '') + 'literal in {%s}' % where] += 1
            if k == 'text':
                b, i = t[1], 0
                while i < len(b):
                    c = b[i]
                    if 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC:
                        textbytes['SJIS double-byte char'] += 1
                        if c >= 0xF0:
                            textbytes['  of which lead F0..FC (gaiji)'] += 1
                        elif c >= 0xED:
                            textbytes['  of which lead ED..EF'] += 1
                        if i + 1 < len(b) and b[i + 1] < 0x40:
                            textbytes['  of which with a trail byte < 0x40 (not SJIS)'] += 1
                        i += 2
                        continue
                    if 0xA6 <= c <= 0xDF:
                        textbytes['half-width kana A6..DF (converted to full-width)'] += 1
                    elif 0xA1 <= c <= 0xA5:
                        textbytes['half-width punctuation A1..A5 (copied)'] += 1
                    elif c < 0x7F:
                        textbytes['ASCII 20..7E (copied)'] += 1
                    else:
                        textbytes['other single byte %02X' % c] += 1
                    i += 1
            elif k in ('if', 'elif'):
                for j, x in enumerate(t[1]):
                    cm = x if j == 0 else x[1]
                    if j:
                        logic[chr(x[0])] += 1
                    walk_terms(cm[0], on_term)
                    for op, _ in cm[0][1:]:
                        arith[chr(op)] += 1
                    if cm[1] is not None:
                        cmps[chr(cm[1])] += 1
                        walk_terms(cm[2], on_term)
                        for op, _ in cm[2][1:]:
                            arith[chr(op)] += 1
                    else:
                        cmps['(none: value != 0)'] += 1
            elif k in ('val', 'ret', 'skip'):
                walk_terms(t[1], on_term)
                for op, _ in t[1][1:]:
                    arith[chr(op)] += 1
            elif k in ('call', 'jump'):
                targets[(k, t[1])] += 1
                if t[1] >= len(strs):
                    anomalies.append((sid, '%s target %d >= count' % (k, t[1])))
            elif k == 'esc':
                esc['%02X %s%s' % (t[1], ch(t[2]), '' if t[3] is None else ' + raw byte')] += 1
    rt_file = pack(strs) == open(os.path.join(ROOT, 'extract', ver, 'pk', name + '.S9'), 'rb').read()
    w('==== %s %s: %d strings, %d bytes of strings ====' % (ver, name, len(strs), sum(map(len, strs))))
    w('file rebuild from the string list (table + strings + zero padding to 2048): %s' % ('EXACT' if rt_file else 'MISMATCH'))
    w('token round-trip mismatches: %d' % bad_rt)
    w('anomalies (bytes the grammar flags as unexplained / suspicious): %d' % len(anomalies))
    for sid, n in anomalies[:60]:
        w('  string %d: %s' % (sid, n))
    w('explained oddities: strings ending with a dead, truncated `01 J` after the final END: %d %s' % (len(cut), cut))
    w('empty strings (only {end}): %d; {end} tokens before the final one: %d' % (empties, ends_inside))
    w('tokens: ' + '  '.join('%s=%d' % kv for kv in kinds.most_common()))
    w('02 variable bytes:')
    for x, n in sorted(var_x.items()):
        cat, slot = var_class(x)
        w('%8d  02 %02X  %s slot %d   [text %d, if %d, skip %d]' % (
            n, x, {10: 'int-arg', 11: 'str-arg', 12: 'ESC[', 13: 'global', 0xFF: 'NONE'}.get(cat, CAT_NAMES[cat] if cat < 10 else '?'),
            slot, ctx_var[('val', x)], ctx_var[('if', x)] + ctx_var[('elif', x)], ctx_var[('skip', x)]))
    w('property bytes per object category:')
    for cat in range(10):
        items = sorted(((p if p is not None else -1, n) for (c, p), n in props.items() if c == cat))
        if items:
            w('  %s (02 %02X..): ' % (CAT_NAMES[cat], 1 + 10 * cat) + '  '.join('%s=%d' % ('(none)' if p < 0 else '%02X/%s' % (p, ch(p)), n) for p, n in items))
    w('arithmetic (03 op): ' + '  '.join('%s=%d' % kv for kv in sorted(arith.items())))
    w("comparison (04 op): " + '  '.join('%s=%d' % kv for kv in sorted(cmps.items())) + "   ('{' = <=, '}' = >=)")
    w('logical (06 op): ' + '  '.join('%s=%d' % kv for kv in sorted(logic.items())))
    w('number literals: ' + '  '.join('%s=%d' % kv for kv in sorted(nums.items())))
    w('calls: %d (%d distinct targets), jumps: %d (%d distinct targets)' % (
        sum(n for (k, _), n in targets.items() if k == 'call'), sum(1 for (k, _) in targets if k == 'call'),
        sum(n for (k, _), n in targets.items() if k == 'jump'), sum(1 for (k, _) in targets if k == 'jump')))
    w('1A/1B escapes: ' + '  '.join('%s=%d' % kv for kv in sorted(esc.items())))
    w('term after 02 8C (ESC[ + value): ' + '  '.join('%s=%d' % kv for kv in sorted(escarg.items())))
    w('text bytes:')
    for kv in sorted(textbytes.items(), key=lambda kv: (kv[0].startswith('  '), -kv[1])):
        w('%8d  %s' % kv[::-1])
    w('')
    return bad_rt, len(anomalies), rt_file


def main():
    L = []
    res = [(v, n) + stats(v, n, L.append) for v, n in FILES]
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, 'grammar_stats.txt'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    for r in res:
        print('%s %-6s round-trip mismatches %d, anomalies %d, file rebuild exact %s' % r)


def dump():
    for v, n in FILES:
        with open(os.path.join(OUT, '%s_%s.tsv' % (n.lower(), v)), 'w', encoding='utf-8') as f:
            for i, raw in enumerate(load(v, n)):
                f.write('%d\t%s\n' % (i, show(parse(raw))))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'show':
        strs = load(sys.argv[2], sys.argv[3])
        first = int(sys.argv[4])
        for sid in range(first, min(len(strs), first + (int(sys.argv[5]) if len(sys.argv) > 5 else 20))):
            notes = []
            try:
                print('%d\t%s' % (sid, show(parse(strs[sid], notes))), notes or '')
            except Anomaly as e:
                print('%d\tFAIL %s' % (sid, e))
    elif len(sys.argv) > 1 and sys.argv[1] == 'dump':
        dump()
    else:
        main()
