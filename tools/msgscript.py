"""Message bytecode of Sangokushi IX PUK (M_MSG.S9 / M_RTDN.S9): tokens, a readable two-way notation,
text units.

Grammar and addresses: notes/survey/msg.md (reference tokenizer tools/dev/msg_grammar.py).

  tokens(b)     bytes of one string -> [Token]; b''.join(t.raw) == b always
  show(tokens)  -> notation (str)          compile(str) -> bytes       compile(show(x)) == x
  units(tokens) -> [(first, last+1)] token spans = translatable runs between structural codes

Notation (codes in <...>, everything else is text in the notation of tools/text.py):
  text            Shift-JIS as Unicode; other bytes {XX}; a literal '<' is {3C}, '\\' is {5C}
  \\n              line break (0A)
  <officer0.ﾚ>    value of an object property: category name + slot 0-5, '.', property character
                  (#XX = property byte in hex); categories: officer cat1 item force cat4 unit place
                  tactic cat8 cat9.  <officer0> without property = the object itself (conditions)
  <num0> <str0>   integer / string argument of the message
  <gD5>           global (D5 year, D7 month, CA(n) random 0..n-1, CC(officer0,officer1) relation...)
  <num0*%100>     arithmetic + - * / % between terms; %100 / 100 = number literals
  <c25> ... </c>  colour (renderer escape ESC [ 25 b ... ESC [ b); 25 names, 10 / 16 help words, 9 headings
  <g F04E>        Koei gaiji (rare name kanji)
  <K> <H> <k>     kana mode (katakana / hiragana / raw half-width); useless in English
  <call 136>      insert message 136
 structural (the skeleton of a string; never inside a unit):
  <if cond>       cond = cmp ( ' & ' | ' | ' cmp )*, cmp = expr [ ' = ' ' != ' ' < ' ' > ' ' <= ' ' >= ' expr ]
                  false -> continue after the matching <end>
  <end>           end of an if-body / of a sentence / of the string (returns to the caller)
  <skip expr>     skip that many sentences (variant pick)       <jump 170>  continue there
  <x 0102..>      any other bytes, in hex

A number literal ends at the first non-digit and an object without property takes the next byte
>= 0x20 as its property: compile() puts the no-op <H> (1B 48) between such a code and text that
would be swallowed.
"""
import re

import text

CATS = ['officer', 'cat1', 'item', 'force', 'cat4', 'unit', 'place', 'tactic', 'cat8', 'cat9']
STRUCTURAL = ('if', 'end', 'skip', 'jump', 'hex')
CMP = {0x3D: '=', 0x21: '!=', 0x3C: '<', 0x3E: '>', 0x7B: '<=', 0x7D: '>='}
ARITH = b'+-*/%'
G_EXPR = (0xC9, 0xCA, 0xDD)                              # one expression
G_OFF2 = (0xCC, 0xCD, 0xCE, 0xCF, 0xD0, 0xD1, 0xD9)      # two officer references
G_OFF_EXPR = (0xD2, 0xD3)                                # officer reference + expression
G_FORCE2 = (0xDA,)                                       # two force references
G_OFF1 = (0xDE, 0xDF)                                    # one officer reference
G_NONE = (0xD4, 0xD5, 0xD6, 0xD7, 0xD8, 0xDC)
DEFAULT_COLOUR = 32                                      # ESC [ b (no number)
SEAL = b'\x1bH'


class ParseError(ValueError):
    pass


class Token:
    __slots__ = ('kind', 'raw', 'arg', 'open')

    def __init__(self, kind, raw, arg=None, open=None):
        self.kind, self.raw, self.arg, self.open = kind, bytes(raw), arg, open

    def __repr__(self):
        return 'Token(%s, %s)' % (self.kind, show([self]))

    def __eq__(self, o):
        return isinstance(o, Token) and (self.kind, self.raw) == (o.kind, o.raw)

    def __hash__(self):
        return hash((self.kind, self.raw))


def is_lead(c):
    return 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC


def swallowed(open, c):
    """True when byte c right after a code that ends 'lit' / 'obj' would be read as part of it."""
    return (open == 'lit' and 0x30 <= c <= 0x39) or (open == 'obj' and c >= 0x20)


# ---------------------------------------------------------------- bytes -> tokens

class _Reader:
    def __init__(self, b):
        self.b, self.i, self.open = b, 0, None

    def rd(self):
        if self.i >= len(self.b):
            raise ParseError('operand runs past the end')
        self.i += 1
        return self.b[self.i - 1]

    def peek(self):
        return self.b[self.i] if self.i < len(self.b) else -1

    # expressions: only the forms that exist in the code; anything else -> ParseError -> <x ..>
    def ref(self, cat):
        if self.rd() != 2:
            raise ParseError('reference without 02')
        slot = self.rd() - 1 - 10 * cat
        if not 0 <= slot < 6:
            raise ParseError('reference outside its category')
        return '%s%d' % (CATS[cat], slot)

    def term(self):
        c = self.rd()
        if c == 0x25 or 0x30 <= c <= 0x39:
            s = chr(c)
            n = 0
            while n < 10 and 0x30 <= self.peek() <= 0x39:
                s += chr(self.rd())
                n += 1
            if s == '%':
                raise ParseError("'%' without digits")
            self.open = 'lit'
            return s
        if c != 2:
            raise ParseError('term byte %02X' % c)
        x = self.rd()
        self.open = None
        if 1 <= x < 0x65:
            cat, slot = divmod(x - 1, 10)
            if slot >= 6:
                raise ParseError('slot of 02 %02X' % x)
            if self.peek() >= 0x20:
                return '%s%d.%s' % (CATS[cat], slot, _prop(self.rd()))
            self.open = 'obj'
            return '%s%d' % (CATS[cat], slot)
        if 0x65 <= x < 0x6B:
            return 'num%d' % (x - 0x65)
        if 0x79 <= x < 0x7F:
            return 'str%d' % (x - 0x79)
        if x == 0x8C:
            return 'esc(%s)' % self.term()
        if x in G_EXPR:
            return 'g%02X(%s)' % (x, self.expr())
        if x in G_OFF2:
            return 'g%02X(%s,%s)' % (x, self.ref(0), self.ref(0))
        if x in G_OFF_EXPR:
            return 'g%02X(%s,%s)' % (x, self.ref(0), self.expr())
        if x in G_FORCE2:
            return 'g%02X(%s,%s)' % (x, self.ref(3), self.ref(3))
        if x in G_OFF1:
            return 'g%02X(%s)' % (x, self.ref(0))
        if x in G_NONE:
            return 'g%02X' % x
        raise ParseError('variable %02X' % x)

    def expr(self):
        s = self.term()
        while self.peek() == 3:
            self.rd()
            op = self.rd()
            if op not in ARITH:
                raise ParseError('arithmetic operator %02X' % op)
            s += chr(op) + self.term()
        return s

    def cmp(self):
        s = self.expr()
        if self.peek() == 4:
            self.rd()
            op = self.rd()
            if op not in CMP:
                raise ParseError('comparison %02X' % op)
            s += ' %s %s' % (CMP[op], self.expr())
        return s

    def cond(self):
        s = self.cmp()
        while self.peek() == 6:
            self.rd()
            op = self.rd()
            if op not in b'&|':
                raise ParseError('logical operator %02X' % op)
            s += ' %s %s' % (chr(op), self.cmp())
        return s


def _prop(p):
    return bytes([p]).decode('cp932') if (0x21 <= p <= 0x7E and p != 0x23) or 0xA1 <= p <= 0xDF else '#%02X' % p


def tokens(b):
    """One string (or any piece that starts at a token boundary) -> [Token]."""
    r, out = _Reader(b), []
    run = bytearray()

    def flush():
        if run:
            out.append(Token('text', run))
            run.clear()

    while r.i < len(b):
        start = r.i
        c = r.rd()
        if c >= 0x20:
            run.append(c)
            if is_lead(c) and r.i < len(b):
                run.append(r.rd())
            continue
        flush()
        r.open = None
        try:
            if c == 0x0A:
                kind, arg = 'nl', None
            elif c == 5 and b[r.i:r.i + 2] == b'\5\4':
                r.i += 2
                kind, arg = 'if', r.cond()
            elif c == 5 and b[r.i:r.i + 2] == b'\5\5':
                r.i += 2
                kind, arg = 'end', None
            elif c == 1 and r.peek() in (0x43, 0x4A):
                kind = 'call' if r.rd() == 0x43 else 'jump'
                arg = r.rd() | r.rd() << 8
            elif c == 1 and r.peek() == 0x53:
                r.rd()
                kind, arg = 'skip', r.expr()
            elif c == 2 and r.peek() == 0x8C:
                r.rd()
                n = 0
                while r.i - start < 12 and 0x30 <= r.peek() <= 0x39:
                    n = n * 10 + r.rd() - 0x30
                if r.i == start + 2 or r.peek() != 0x62 or b[start + 2:r.i] != b'%d' % n:
                    raise ParseError('colour escape without digits + b')
                r.rd()
                kind, arg = 'colour', n
            elif c == 2:
                r.i -= 1
                kind, arg = 'val', r.expr()
            elif c == 0x1B and r.peek() in b'KHk':
                kind, arg = 'kana', chr(r.rd())
            else:
                raise ParseError('byte %02X' % c)
        except ParseError:
            # not a form of the data: keep the byte as hex (the expander would drop or misread it)
            r.i = start + 1
            if out and out[-1].kind == 'hex':
                out[-1] = Token('hex', out[-1].raw + b[start:r.i])
                continue
            kind, arg, r.open = 'hex', None, None
        out.append(Token(kind, b[start:r.i], arg, r.open))
    flush()
    return out


# ---------------------------------------------------------------- tokens -> notation

def _gaiji(ch):
    """Koei gaiji (cp932 maps F040-F9FC to U+E000-) -> <g XXXX>."""
    return '<g %04X>' % int.from_bytes(ch.group().encode('cp932'), 'big')


def _text(b):
    return re.sub('[-]', _gaiji, text.decode(b).replace('<', '{3C}').replace('\\', '{5C}'))


def show1(t):
    k = t.kind
    if k == 'text':
        return _text(t.raw)
    if k == 'nl':
        return '\\n'
    if k in ('if', 'skip'):
        return '<%s %s>' % (k, t.arg)
    if k in ('call', 'jump'):
        return '<%s %d>' % (k, t.arg)
    if k == 'val':
        return '<%s>' % t.arg
    if k == 'colour':
        return '</c>' if t.arg == DEFAULT_COLOUR else '<c%d>' % t.arg
    if k == 'kana':
        return '<%s>' % t.arg
    if k == 'end':
        return '<end>'
    return '<x %s>' % t.raw.hex()


def show(toks):
    return ''.join(show1(t) for t in toks)


# ---------------------------------------------------------------- notation -> bytes

class _Compiler:
    """Recursive descent over the inside of a <...> code."""

    def __init__(self, s, i):
        self.s, self.i, self.open = s, i, None

    def fail(self, what):
        raise ParseError('%s at %r' % (what, self.s[self.i:self.i + 20]))

    def take(self, lit):
        if self.s.startswith(lit, self.i):
            self.i += len(lit)
            return True
        return False

    def need(self, lit):
        if not self.take(lit):
            self.fail('expected %r' % lit)

    def digits(self, most=99):
        j = self.i
        while j < len(self.s) and j - self.i < most and self.s[j] in '0123456789':
            j += 1
        if j == self.i:
            self.fail('expected a number')
        d, self.i = self.s[self.i:j], j
        return d

    def ref(self, only=None):
        for cat, name in enumerate(CATS):
            if self.take(name):
                break
        else:
            self.fail('expected an object')
        slot = int(self.digits(1))
        if slot > 5 or (only is not None and cat != only):
            self.fail('wrong object')
        return bytes([2, 1 + 10 * cat + slot])

    def term(self):
        s = self.s
        if s[self.i:self.i + 1] == '%' or s[self.i:self.i + 1].isdigit():
            pct = self.take('%')
            self.open = 'lit'
            return (b'%' if pct else b'') + self.digits(10 if pct else 11).encode()
        self.open = None
        if self.take('num') or self.take('str'):
            base = 0x65 if s[self.i - 3] == 'n' else 0x79
            slot = int(self.digits(1))
            if slot > 5:
                self.fail('argument slot')
            return bytes([2, base + slot])
        if self.take('esc('):
            o = b'\2\x8c' + self.term()
            self.need(')')
            return o
        if s[self.i:self.i + 1] == 'g' and re.match('[0-9A-F]{2}', s[self.i + 1:self.i + 3]):
            x = int(s[self.i + 1:self.i + 3], 16)
            self.i += 3
            o = bytes([2, x])
            if x in G_NONE:
                return o
            self.need('(')
            if x in G_EXPR:
                o += self.expr()
            elif x in G_OFF2:
                o += self.ref(0)
                self.need(',')
                o += self.ref(0)
            elif x in G_OFF_EXPR:
                o += self.ref(0)
                self.need(',')
                o += self.expr()
            elif x in G_FORCE2:
                o += self.ref(3)
                self.need(',')
                o += self.ref(3)
            elif x in G_OFF1:
                o += self.ref(0)
            else:
                self.fail('unknown global')
            if x not in G_EXPR + G_OFF_EXPR:
                self.open = None
            self.need(')')
            return o
        o = self.ref()
        if not self.take('.'):
            self.open = 'obj'
            return o
        if self.take('#'):
            p = int(s[self.i:self.i + 2], 16)
            self.i += 2
        else:
            try:
                p = s[self.i].encode('cp932')
            except (IndexError, UnicodeEncodeError):
                self.fail('bad property')
            if len(p) != 1:
                self.fail('bad property')
            p = p[0]
            self.i += 1
        if p < 0x20:
            self.fail('bad property')
        return o + bytes([p])

    def expr(self):
        o = self.term()
        while self.s[self.i:self.i + 1] in tuple('+-*/%'):
            op = self.s[self.i]
            self.i += 1
            o += bytes([3, ord(op)]) + self.term()
        return o

    def cmp(self):
        o = self.expr()
        for code, op in sorted(CMP.items(), key=lambda kv: -len(kv[1])):
            if self.take(' %s ' % op):
                return o + bytes([4, code]) + self.expr()
        return o

    def cond(self):
        o = self.cmp()
        while True:
            if self.take(' & '):
                o += b'\6&' + self.cmp()
            elif self.take(' | '):
                o += b'\6|' + self.cmp()
            else:
                return o


def _msgid(c):
    n = int(c.digits(5))
    if n > 0xFFFF:
        c.fail('bad message id')
    return bytes([n & 255, n >> 8])


def compile(s):
    """Notation -> bytes."""
    out = bytearray()
    i, open = 0, None

    def put(b):
        nonlocal open
        if b:
            if swallowed(open, b[0]):
                out.extend(SEAL)
            out.extend(b)
            open = None

    while i < len(s):
        j = s.find('<', i)
        if j < 0:
            j = len(s)
        if j > i:
            put(text.encode(s[i:j].replace('\\n', '\n')))
        if j == len(s):
            break
        c = _Compiler(s, j + 1)
        if c.take('end>'):
            out += b'\5\5\5'
        elif c.take('/c>'):
            out += b'\2\x8c%db' % DEFAULT_COLOUR
        elif c.take('if '):
            out += b'\5\5\4' + c.cond()
            c.need('>')
        elif c.take('skip '):
            out += b'\1S' + c.expr()
            c.need('>')
        elif c.take('call '):
            out += b'\1C' + _msgid(c)
            c.need('>')
        elif c.take('jump '):
            out += b'\1J' + _msgid(c)
            c.need('>')
        elif c.take('g '):
            m = re.compile('([0-9A-Fa-f]{4})>').match(s, c.i)
            if not m:
                c.fail('bad gaiji')
            put(bytes.fromhex(m.group(1)))
            c.i = m.end()
            i = c.i
            continue
        elif c.take('x '):
            m = re.compile('((?:[0-9a-fA-F]{2})+)>').match(s, c.i)
            if not m:
                c.fail('bad hex')
            out += bytes.fromhex(m.group(1))
            c.i = m.end()
        elif s[j + 1:j + 3] in ('K>', 'H>', 'k>'):
            out += b'\x1b' + s[j + 1].encode()
            c.i = j + 3
        elif re.compile(r'c\d+>').match(s, j + 1):
            c.i += 1
            n = int(c.digits(9))
            if n == DEFAULT_COLOUR:
                c.fail('write </c>')
            out += b'\2\x8c%db' % n
            c.need('>')
        else:
            out += c.expr()
            c.need('>')
        i, open = c.i, c.open
    return bytes(out)


# ---------------------------------------------------------------- units

def units(toks):
    """Token spans [(a, z)] of the runs between structural codes that hold text or inline codes."""
    out, a = [], None
    for i, t in enumerate(toks):
        if t.kind in STRUCTURAL:
            if a is not None:
                out.append((a, i))
                a = None
        elif a is None:
            a = i
    if a is not None:
        out.append((a, len(toks)))
    return out


def has_japanese(toks):
    """True when the run holds text a translator must replace (any byte >= 0x80)."""
    return any(t.kind == 'text' and any(c >= 0x80 for c in t.raw) for t in toks)


def context(toks, a):
    """Notation of the structural codes that lead to the unit starting at token a (for show)."""
    out, i = [], a
    while i > 0 and toks[i - 1].kind in STRUCTURAL:
        i -= 1
        out.insert(0, show1(toks[i]))
    return ''.join(out)
