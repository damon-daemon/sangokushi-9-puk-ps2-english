"""Referenced-string inventory -> notes/survey/elf/strings_IMG.tsv
columns: vaddr, bytes, slot (bytes up to the next string/ref target, incl. NUL padding), kind (J = has SJIS, A = ASCII),
refs code/sinit/gp/ptr (counts), first ref addrs, text.  Rows with 0 refs are kept (flag: unreferenced).
usage: elf_strrefs.py IMG lo hi [lo hi ...]   (string regions, vaddr)"""
import sys, os, re, collections
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, ROOT, s16
from elf_funcs import SINIT
im = Img(sys.argv[1]); regs = [(int(a, 0), int(b, 0)) for a, b in zip(sys.argv[2::2], sys.argv[3::2])]
GP = {'jp': 0x49A570, 'us': 0x431570}[im.name]
inreg = lambda t: any(a <= t < b for a, b in regs)
R = {k: collections.defaultdict(list) for k in ('code', 'sinit', 'gp', 'ptr')}
for kind, (a, b) in (('code', (im.base, im.code_end)), ('sinit', SINIT[im.name])):
    lui = {}
    for va in range(a, b, 4):
        w = im.word(va); op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        if op == 0x0F: lui[rt] = (imm << 16, va); continue
        if op in (0x09, 0x0D) and rs in lui and va - lui[rs][1] < 256:
            t = lui[rs][0] + (imm if op == 0x0D else s16(imm))
            if inreg(t): R[kind][t].append(va)
        if op == 9 and rs == 28 and inreg(GP + s16(imm)): R['gp'][GP + s16(imm)].append(va)
for va in range(im.code_end, im.end - 3, 4):
    if SINIT[im.name][0] <= va < SINIT[im.name][1]: continue
    w = im.word(va)
    if inreg(w): R['ptr'][w].append(va)
targets = set().union(*[set(r) for r in R.values()])
PAT = re.compile(rb'(?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc]|[\x20-\x7e\xa1-\xdf\n\x1b\t])+\x00')
starts = {}
for a, b in regs:
    for m in PAT.finditer(im.d, a - im.base, b - im.base):
        o = m.start(); va = im.base + o
        if o and im.d[o - 1] != 0 and va not in targets: continue
        s = m.group()[:-1]
        try: t = s.decode('cp932')
        except Exception: continue
        nd = len(re.findall(rb'[\x81-\x9f\xe0-\xfc][\x40-\xfc]', s))
        if nd == 0 and va not in targets and len(s) < 4: continue
        starts[va] = (len(s), 'J' if nd else 'A', t)
for t in targets:   # refs into the middle of a string / non-strings
    if t not in starts:
        o = t - im.base; e = im.d.index(b'\0', o); s = im.d[o:e]
        try: starts[t] = (len(s), '?', s.decode('cp932'))
        except Exception: starts[t] = (len(s), '?', repr(s))
order = sorted(starts); tot = collections.Counter(); rows = []
for i, va in enumerate(order):
    n, k, t = starts[va]; nxt = order[i + 1] if i + 1 < len(order) else va + n + 1
    cnt = [len(R[x].get(va, ())) for x in ('code', 'sinit', 'gp', 'ptr')]
    raw = t.encode('cp932', 'replace')
    nd = len(re.findall(rb'[\x81-\x9f\xe0-\xfc][\x40-\xfc]', raw))
    if k == '?': k = 'J' if nd and len(raw) >= 2 and t.isprintable() and not re.search(r'[\uff61-\uff9f]', t) else '?'
    if k == '?' or (k == 'J' and not any(cnt) and (nd < 2 or va % 4 or re.search(r'[\uff61-\uff9f\x00-\x1f]', t.replace('\n', '').replace('\x1b', '')))): continue
    if k == 'A' and not any(cnt): continue
    slot = min(nxt - va, ((n + 1 + 7) & ~7) if (nxt - va) > 64 else nxt - va)
    tot[k] += 1; tot[k + '_bytes'] += n + 1; tot[k + '_unref'] += not any(cnt)
    for x, c in zip(('code', 'sinit', 'gp', 'ptr'), cnt): tot['refs_' + x] += c; tot['strs_' + x] += bool(c)
    ra = sum((R[x].get(va, []) for x in ('code', 'sinit', 'gp', 'ptr')), [])
    rows.append('%08x\t%d\t%d\t%s\t%s\t%s\t%s' % (va, n, slot, k, '/'.join(map(str, cnt)), ' '.join('%x' % x for x in ra[:6]),
                t.replace('\\', '\\\\').replace('\n', '\\n').replace('\x1b', '\\e').replace('\t', '\\t')))
open(os.path.join(ROOT, 'notes/survey/elf/strings_%s.tsv' % im.name), 'w').write('vaddr\tbytes\tslot\tkind\trefs code/sinit/gp/ptr\tref addrs\ttext\n' + '\n'.join(rows) + '\n')
for k, v in sorted(tot.items()): print(k, v)
