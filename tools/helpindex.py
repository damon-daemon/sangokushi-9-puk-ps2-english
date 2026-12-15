"""Help-glossary index (用語事典) in English alphabetical order.

The JP glossary is indexed by kana. Everything is built in BSS by one static initializer (leaf
function 0x4674C0..0x4709F0, no stack frame, ends `jr ra` at 0x4709F0):
  - 264 entry records at RECORDS = 0xAB0020, 12 bytes {title msg id, pointer to body ids, count};
  - 10 row nodes at ROWS = 0xAAFF50, 20 bytes {label msg id, list, 1, 0, 0} (rows 0 4 6 7 8 9: one
    list) or {label id, 0, 0, first tab, 0} (rows 1 2 3 5: five tabs each);
  - 20 tab nodes, 20 bytes {label msg id, list, 0, 0, 0}, five per row at TAB_GROUPS (fixed
    addresses in the tab handler 0x240280; 10 rows are fixed in 0x240148: slti 0xa);
  - 26 lists, 16 bytes {-1, pointer to u32 record indexes, count, 0}, the index arrays in .data
    (0x427050.., 0x493448, 0x493450); JP: consecutive runs in kana order.
The labels are messages: rows ア行 9972 .. ワ行 10304, tabs 10548-10552 カ..コ, 10553-10557, 10558-10562,
10566-10570 (10545-10547, 10563-10565, 10571-10580 unused).

English: the 264 titles (translated M_MSG) are sorted alphabetically and cut into 26 groups (one per
list slot, in slot order): one group per initial letter, the largest letters split in two at a
two-letter prefix until there are 26. A hook at the initializer's `jr ra` (-> `j stub`) runs a
stub that stores (address, word) pairs: each list's index-array pointer (new arrays in the
segment) and count. Records, nodes and body pointers stay where they are (other code may refer to
records by index). Labels: tab = the group's letter (split: two-letter range "Re-Ru"), row = "A" or "B-D"
(first and last initial of its groups); written into M_MSG at build time (not in tl/).
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(__file__))
import elfseg, msgscript
from asm import hi, lo

INIT_LO, INIT_RET = 0x4674C0, 0x4709F0
RECORDS, NREC = 0xAB0020, 264
ROWS = 0xAAFF50
TAB_ROWS = (1, 2, 3, 5)
TAB_GROUPS = (0xAAFD90, 0xAAFE00, 0xAAFE70, 0xAAFEE0)
NODE = 0x14
GP = 0x49A570
END = b'\x05\x05\x05'

def _s16(x):
    return x - 0x10000 if x & 0x8000 else x

def init_stores(elf):
    """Emulate the initializer (straight-line lui / addiu / sw, `bnez a0` skips) -> {addr: word}."""
    reg, mem, a = {0: 0}, {}, INIT_LO
    def st(w):
        rs, rt, imm = (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        if reg.get(rs) is not None:
            mem[(reg[rs] + _s16(imm)) & 0xFFFFFFFF] = reg.get(rt)
    while a < INIT_RET:
        w = elfseg.word(elf, a)
        op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        nxt = a + 4
        if op == 0x0F:
            reg[rt] = imm << 16
        elif op == 0x09:
            base = GP if rs == 28 else reg.get(rs)
            reg[rt] = None if base is None else (base + _s16(imm)) & 0xFFFFFFFF
        elif op == 0x2B:
            st(w)
        elif op == 0x05 and rt == 0 and reg.get(rs):
            st(elfseg.word(elf, a + 4))          # delay slot (always a store here)
            nxt = a + 4 + 4 * _s16(imm)
        a = nxt
    return mem

def slots(mem):
    """[(list node address, label msg id, row)] in display order (26 lists)."""
    out = []
    for r in range(10):
        node = ROWS + r * NODE
        if r in TAB_ROWS:
            base = TAB_GROUPS[TAB_ROWS.index(r)]
            assert mem[node + 12] == base, hex(node)
            for t in range(5):
                out.append((mem[base + t * NODE + 4], mem[base + t * NODE], r))
        else:
            assert mem[node + 8] == 1, hex(node)
            out.append((mem[node + 4], mem[node], r))
    return out

def plain(b):
    return b''.join(t.raw for t in msgscript.tokens(b) if t.kind == 'text').decode('latin-1')

def key(title):
    s = ''.join(c for c in title.lower() if c.isalnum() or c == ' ').strip()
    return (s, title)

def groups(titles, n):
    """Sorted (title, record) list cut into n groups: [(label, [records])]."""
    order = sorted(range(len(titles)), key=lambda k: key(titles[k]))
    by = []
    for k in order:
        c = key(titles[k])[0][:1].upper()
        if by and by[-1][0] == c:
            by[-1][1].append(k)
        else:
            by.append((c, [k]))
    assert len(by) <= n, 'more initials than index slots: %d' % len(by)
    while len(by) < n:
        i = max(range(len(by)), key=lambda j: len(by[j][1]))
        ks = by[i][1]
        pre = [key(titles[k])[0][:2] for k in ks]
        cuts = [j for j in range(1, len(ks)) if pre[j] != pre[j - 1]]
        assert cuts, 'cannot split %s' % by[i][0]
        j = min(cuts, key=lambda j: abs(2 * j - len(ks)))
        a, b = ks[:j], ks[j:]
        def lab(part):
            a, b = (key(titles[part[k]])[0][:2].capitalize() for k in (0, -1))
            return a if a == b else '%s-%s' % (a, b)
        by[i:i + 1] = [(lab(a), a), (lab(b), b)]
    return by

def build(elf, seg, strs):
    """Patch elf (hook + stub + arrays in seg); returns {msg id: label bytes} for M_MSG.
    strs: M_MSG strings after translation (before name tokens)."""
    mem = init_stores(elf)
    ids = [mem[RECORDS + 12 * k] for k in range(NREC)]
    sl = slots(mem)
    old = [elfseg.word(elf, mem[l + 4] + 4 * i) for l, _, _ in sl for i in range(mem[l + 8])]
    assert sorted(old) == list(range(NREC)), 'JP lists do not cover records 0..%d' % (NREC - 1)
    titles = [plain(strs[i]) for i in ids]
    if any(not t or ord(max(t)) > 0x7E for t in titles):
        return {}                                 # glossary not translated: leave the kana index
    gs = groups(titles, len(sl))
    pairs, labels, rows = [], {}, {}
    for (lst, lab_id, r), (lab, recs) in zip(sl, gs):
        arr = seg.add(struct.pack('<%dI' % len(recs), *recs))
        pairs += [(lst + 4, arr), (lst + 8, len(recs))]
        labels[lab_id] = lab.encode() + END
        rows.setdefault(r, []).append(lab[0])
    for r, ini in rows.items():
        a, b = ini[0], ini[-1]
        labels[mem[ROWS + r * NODE]] = (a if a == b else '%s-%s' % (a, b)).encode() + END
    table = seg.add(b''.join(struct.pack('<II', a, w) for a, w in pairs) + bytes(8))
    stub = seg.code([
        ('lui', 't0', hi(table)), ('addiu', 't0', 't0', lo(table)),
        'loop:',
        ('lw', 't1', 0, 't0'), ('lw', 't2', 4, 't0'),
        ('beqz', 't1', 'done'), ('addiu', 't0', 't0', 8),
        ('sw', 't2', 0, 't1'),
        ('b', 'loop'), 'nop',
        'done:',
        ('jr', 'ra'), 'nop'])
    assert elfseg.word(elf, INIT_RET) == 0x03E00008 and elfseg.word(elf, INIT_RET + 4) == 0
    elfseg.patch(elf, INIT_RET, struct.pack('<I', 0x02 << 26 | (stub >> 2) & 0x3FFFFFF))
    return labels

if __name__ == '__main__':
    import msgfile, setup, tl
    members, _ = tl.build_all()
    strs = msgfile.strings(members['M_MSG.S9'])
    elf = bytearray(setup.Disc().elf)
    seg = elfseg.Segment()
    labels = build(elf, seg, strs)
    mem = init_stores(elf)
    ids = [mem[RECORDS + 12 * k] for k in range(NREC)]
    titles = [plain(strs[i]) for i in ids]
    for (lst, lab_id, r), (lab, recs) in zip(slots(mem), groups(titles, 26)):
        print('row %d %-4s %-3s %2d  %s .. %s' % (r, labels[mem[ROWS + r * NODE]][:-3].decode(), lab,
              len(recs), titles[recs[0]], titles[recs[-1]]))
