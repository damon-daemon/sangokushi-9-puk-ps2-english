"""UI glossary, step 1: align the JP ELF UI strings (script/elfstr.json kind 'ui') with the US ELF (SLUS_208.79).
Both UI string blocks are in source order (JP 0x452A10-0x456EA8, US 0x3F3B70-0x3F80A8). Raw string scan of
both (junk filtered), then SEGS = hand-made positional runs (checked by meaning, see notes/glossary_ui.md).
align() -> {jp vaddr: (us vaddr, us text)}.  `python glossary_ui_elfalign.py lists` dumps the indexed lists."""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, ROOT

def scan(im, lo, hi):
    out, va = [], lo
    while va < hi:
        o = va - im.base
        if im.d[o] and va % 4 == 0 and im.d[o - 1] == 0:
            e = im.d.index(b'\0', o)
            try:
                s = im.d[o:e].decode('cp932')
                if all(c.isprintable() or c in '\n\x1b　' for c in s): out.append((va, s))
            except UnicodeDecodeError: pass
            va = (e + 1 + im.base + 3) & ~3
            continue
        va += 4
    return out

CLS = re.compile(r'^C[A-Z][A-Za-z0-9]+$')
def usok(s):
    if CLS.match(s) or '%' in s: return True
    if re.fullmatch(r'.{1,2}[?!"\']', s) and s != '??': return False
    if re.fullmatch(r'.{1,2} ', s) and not re.search('[A-Za-z]{2}', s): return False
    return all(ord(c) < 0x7f or c in '\n\x1b○◎×△∞' for c in s)

def lists():
    jp, us = Img('jp'), Img('us')
    ui = {e['va']: e for e in json.load(open(os.path.join(ROOT, 'script/elfstr.json'))) if e['kind'] == 'ui'}
    jok = lambda va, s: va in ui or CLS.match(s) or '%' in s or not re.search(r'[\x00-\x7f]', s)
    J = [(va, s) for va, s in scan(jp, 0x452A00, 0x456EB0) if jok(va, s)]
    U = [(va, s) for va, s in scan(us, 0x3F3B00, 0x3F80B0) if usok(s)]
    return J, U, ui

# (jp index, us index, count): positional runs over the lists above; JP items outside every run have no US twin
SEGS = [(0, 1, 16), (16, 17, 65), (81, 84, 52), (133, 138, 1), (134, 141, 29), (163, 170, 3), (166, 174, 59),
        (225, 234, 3), (228, 238, 2), (230, 240, 2), (235, 242, 5), (243, 252, 18), (261, 271, 4), (265, 275, 40),
        (305, 315, 14), (319, 329, 14), (333, 343, 52), (385, 395, 11), (396, 406, 42), (448, 448, 8), (456, 456, 9),
        (465, 477, 28), (493, 505, 87), (581, 592, 8), (589, 601, 11), (601, 612, 2), (605, 616, 6), (611, 624, 3),
        (614, 627, 47), (661, 675, 16), (677, 702, 16), (693, 718, 11), (704, 729, 1), (705, 731, 4), (709, 735, 17),
        (742, 755, 8), (751, 764, 6), (757, 770, 15), (772, 785, 9), (781, 794, 4), (785, 798, 11), (796, 691, 5),
        (802, 696, 1), (807, 699, 3), (810, 822, 3), (813, 810, 12), (855, 825, 10), (865, 835, 2), (868, 837, 1),
        (870, 839, 3), (875, 842, 3), (879, 845, 13), (892, 858, 1), (894, 859, 2), (896, 862, 2), (898, 865, 1),
        (988, 946, 14), (1002, 960, 6), (1009, 966, 1), (1011, 967, 9), (1020, 976, 11), (1031, 987, 9), (1040, 996, 11),
        (1051, 1007, 9), (1060, 1016, 7), (1067, 1023, 2), (1069, 1026, 5), (1074, 1025, 1), (1077, 1032, 2),
        (1079, 1034, 13), (1092, 1047, 11), (1103, 1058, 9), (1121, 1067, 37), (1158, 1104, 17), (1176, 1121, 1),
        (1178, 1122, 4), (1182, 1126, 13)]
# outside the scanned blocks (JP vaddr -> US vaddr)
EXTRA = {0x45AB38: 0x3FC798, 0x4617C0: 0x402AE0, 0x454740: 0x3F5D20, 0x454748: 0x3F5D28}

def align():
    J, U, ui = lists()
    out = {}
    for j, u, n in SEGS:
        for k in range(n): out[J[j + k][0]] = U[u + k]
    us = Img('us')
    for j, u in EXTRA.items(): out[j] = (u, us.cstr(u))
    return out

if __name__ == '__main__' and sys.argv[1:] == ['lists']:
    J, U, ui = lists()
    for i, (va, s) in enumerate(J): print('J%d\t%x\t%s\t%s' % (i, va, '*' if va in ui else '', s.replace('\n', '\\n')))
    for i, (va, s) in enumerate(U): print('U%d\t%x\t%s' % (i, va, s.replace('\n', '\\n')))
