"""JP -> US term pairs from the parallel string-pointer tables of the two ELFs (glossary seed, terms only).
Tables (ptr words): JP 0x415A50/0x415C40/0x492828 <-> US 0x3BB3A0/0x3BB590/0x429708.
Equal-size table: by index. Others: difflib on a signature (printf specs / ASCII / 'T'), equal-size blocks by position.
-> notes/survey/elf/termpairs.tsv (table, jp_idx, us_idx, conf, jp, us). conf: idx = same index in an equal-size table (reliable),
   unverified = positional guess only (tables B, C drift: US inserts JAN..DEC etc., JP has PUK inserts) -> realign by hand
   or with M_MSG pairs in the glossary phase; - = unaligned."""
import sys, os, re, difflib
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, ROOT
jp, us = Img('jp'), Img('us')
TABLES = [('A', (0x415A50, 0x415BEC), (0x3BB3A0, 0x3BB53C)), ('B', (0x415C40, 0x416408), (0x3BB590, 0x3BBCA0)),
          ('C', (0x492828, 0x492E60), (0x429708, 0x429D00))]
def entries(im, lo, hi, slo, shi):
    out = []
    for va in range(lo, hi, 4):
        w = im.word(va)
        if slo <= w < shi:
            try: out.append((va, im.cstr(w)))
            except Exception: pass
    return out
def sig(s):
    f = re.findall(r'%[-0-9]*[sdxc]', s)
    a = re.sub(r'[^\x21-\x7e]', '', s) if not re.search(r'[A-Za-z]{2}', s) else ''
    return ''.join(f) or ('N' + a if a else 'T')
rows = []
for name, (jl, jh), (ul, uh) in TABLES:
    J = entries(jp, jl, jh, 0x450000, 0x465000); U = entries(us, ul, uh, 0x3F2000, 0x403000)
    print(name, len(J), len(U))
    if len(J) == len(U):
        for i, (a, b) in enumerate(zip(J, U)): rows.append((name, i, i, 'idx', a[1], b[1]))
        continue
    sm = difflib.SequenceMatcher(None, [sig(s) for _, s in J], [sig(s) for _, s in U], autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1): rows.append((name, i1 + k, j1 + k, 'unverified', J[i1 + k][1], U[j1 + k][1]))
        else:
            for k in range(i1, i2): rows.append((name, k, '', '-', J[k][1], ''))
            for k in range(j1, j2): rows.append((name, '', k, '-', '', U[k][1]))
esc = lambda t: t.replace('\n', '\\n').replace('\x1b', '\\e').replace('\t', '\\t')
with open(os.path.join(ROOT, 'notes/survey/elf/termpairs.tsv'), 'w') as f:
    f.write('table\tjp_idx\tus_idx\tconf\tjp\tus\n')
    for r in rows:
        if len(r[5]) > 40: r = r[:5] + ('(long: not copied)',)
        f.write('\t'.join(map(str, r[:4])) + '\t' + esc(r[4]) + '\t' + esc(r[5]) + '\n')
import collections
print(collections.Counter(r[3] for r in rows))
