"""Bonus save step 3: register every hidden officer with the game's own linked-officer routine (PINE, RAM only).

On entering Main menu > Register New Officers and Items > Register a New Officer with an (empty) BISLPM-65423SAN9PS2
folder on card slot 1, 0x39CF80 calls 0x39CCA0(obj, k) for k = 0..6: person = 0x1827A0(0x43BDB0[k]), relative link
(+0x14C) = person(0x43BDD0[k])->id, type (+0x148) = 0x18DFB0(person +0x8C, +0x90). Then the game asks to save.

`all` (run while the Register New Officers and Items submenu is shown, BEFORE pressing X on Register a New Officer):
  - loop count 7 -> len(LIST) (0x39CFFC), pid table -> RAM table (0x39CD30 / 0x39CD38),
  - link + type: 0x39CE2C..0x39CE68 = type from our table via 0x18DFA0 (as the clear-bonus routine 0x184440 does),
    link via 0x182750 (= person->id, -1 if none; same result as the original code, no crash on -1),
  - tables at 0x399D00.. = body of the ancient-name check 0x399D00 (name entry only, not run on this screen).
Types: derived as 0x18DFB0 would from the live person array (0x776F40 + slot * 0x148), except the four challenge
women, which get the clear-bonus values (EvtChallenge0/1/5/6: a3 of 0x184440). Links: linked officers = 0x43BDD0,
ancient officers = 0x43B134[pid] (0x375 = none), women = none (as the clear bonuses).
`all pid...` registers only those pids (works with an existing registered-officer save too: retested from a fresh
boot; the earlier "hang" came from a savestate made with another card). Always boot fresh after swapping cards. JP vaddrs (= our build, checked).
"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'emu'))
import pine
from asm import assemble

ELF = os.path.join(os.path.dirname(__file__), '..', '..', 'extract', 'jp', 'SLPM_656.73')
DATA = open(ELF, 'rb').read()
def orig(va, n):
    return DATA[va - 0xFFF80: va - 0xFFF80 + n]
def w32(va):
    return struct.unpack('<i', orig(va, 4))[0]

LINKED = [567, 568, 566, 694, 569, 664, 665]             # 0x43BDB0 order
CHALLENGE = {686: 2, 687: 2, 690: 1, 691: 2}              # clear-bonus type values
WOMEN = [686, 687, 688, 689, 690, 691, 692, 693]
ANCIENT = list(range(695, 720))
TAB = 0x399D00

def derived(p8c, p90):
    if p8c >= 11:
        return 1 if p90 < 11 else 0
    if p8c >= 6:
        return 2 if p90 < 11 else 3
    return 4

def entries():
    raw = pine.dump(0x776F40, 0x375 * 0x148)
    person = {}
    for i in range(0x375):
        o = i * 0x148
        pid = struct.unpack('<i', raw[o + 0x38:o + 0x3C])[0]
        person[pid] = struct.unpack('<ii', raw[o + 0x8C:o + 0x94])
    out = []
    for k, pid in enumerate(LINKED):
        out.append((pid, w32(0x43BDD0 + 4 * k), derived(*person[pid])))
    for pid in WOMEN:
        out.append((pid, -1, CHALLENGE.get(pid, derived(*person[pid]))))
    for pid in ANCIENT:
        link = w32(0x43B134 + 4 * pid)
        out.append((pid, -1 if link == 0x375 else link, derived(*person[pid])))
    return out

def wr(va, b):
    for i in range(0, len(b), 4):
        pine.write32(va + i, struct.unpack('<I', b[i:i + 4])[0])

def hi_lo(va):
    lo = va & 0xFFFF
    lo = lo - 0x10000 if lo & 0x8000 else lo
    return (va - lo) >> 16, lo

ITEMS, ITEM = 0x772860, 0x58           # 0xCE item objects (0x1822B0), +0x34 = type; gallery items = ids 0..0x9B

def canon(types, i):
    """0x18B8E0: types 13..32 collapse to the first id >= 0x6A of that type (one gallery entry per type)."""
    t = types[i]
    if 13 <= t < 0x21:
        for j in range(0x6A, 0x9C):
            if types[j] == t:
                return j
    return i

def flags():
    """Unlock flags in the system struct [0x74EC68] + 0x34F8 (saved at file 0x1E0 of the play-data save):
    item obtained (+0x00) + viewed (+0x1C) bitsets with the game's own canonical ids, +0x38 bits 0-4 (start places),
    18 (all items viewed: unlimited tactics), 19 (2 challenge scenarios, msg 13210), 25 / 26 (caps 50 / 100), 27 (5 extra scenarios), +0x3C bits 3-17
    (movie events = 0x18B2B0 range; gallery = 4..17). +0x54, +0x5E untouched."""
    raw = pine.dump(ITEMS, 0xCE * ITEM)
    types = [struct.unpack('<i', raw[i * ITEM + 0x34:i * ITEM + 0x38])[0] for i in range(0xCE)]
    ids = sorted({canon(types, i) for i in range(0x9C)})
    total = sum(1 for i in range(0x9C) if types[i] < 13) + 20      # 0x394AA0: per type 0..12 + 20 for type 13
    print('item types', types[:0x9C])
    print(len(ids), 'canonical ids, game total', total)
    words = [0] * 7
    for i in ids:
        words[i >> 5] |= 1 << (i & 31)
    base = struct.unpack('<I', pine.dump(0x74EC68, 4))[0] + 0x34F8
    old = pine.dump(base, 0x68)
    for k in range(5):
        pine.write32(base + 4 * k, words[k])
    for k in range(7):
        pine.write32(base + 0x1C + 4 * k, words[k])
    f38, f3c = struct.unpack('<II', old[0x38:0x40])
    pine.write32(base + 0x38, f38 | 0x1F | 0xC0000 | 0x0E000000)
    pine.write32(base + 0x3C, f3c | 0x3FFF8)
    print('before', old.hex())
    print('after ', pine.dump(base, 0x68).hex())

def main():
    cmd = sys.argv[1]
    if cmd == 'all':
        ents = entries()
        if len(sys.argv) > 2:                             # `all pid...` = only these (retest / partial runs)
            want = {int(a) for a in sys.argv[2:]}
            ents = [e for e in ents if e[0] in want]
        n = len(ents)
        pids, links, types = TAB, TAB + 4 * n, TAB + 8 * n
        assert types + 4 * n <= 0x399F60
        wr(pids, struct.pack('<%di' % n, *[e[0] for e in ents]))
        wr(links, struct.pack('<%di' % n, *[e[1] for e in ents]))
        wr(types, struct.pack('<%di' % n, *[e[2] for e in ents]))
        h, l = hi_lo(pids)
        wr(0x39CD30, assemble(0x39CD30, [('lui', 'v0', h)]))
        wr(0x39CD38, assemble(0x39CD38, [('addiu', 'v0', 'v0', l)]))
        th, tl = hi_lo(types)
        lh, ll = hi_lo(links)
        assert th == lh
        b = assemble(0x39CE2C, [
            ('lui', 'at', th), ('addu', 'at', 'at', 's0'), ('addu', 'a0', 's3', 'zero'),
            ('jal', 0x18DFA0), ('lw', 'a1', tl, 'at'),
            ('lui', 'at', lh), ('addu', 'at', 'at', 's0'),
            ('jal', 0x182750), ('lw', 'a0', ll, 'at'),
            ('addu', 'a1', 'v0', 'zero'), ('jal', 0x18E090), ('addu', 'a0', 's3', 'zero')])
        wr(0x39CE2C, b + b'\0' * (0x39CE6C - 0x39CE2C - len(b)))
        wr(0x39CFFC, assemble(0x39CFFC, [('slti', 'v0', 's0', n)]))
        for e in ents:
            print(*e)
        print(n, 'entries')
    elif cmd == 'flags':
        flags()
    elif cmd == 'restore':
        for va, n in ((0x39CD30, 0x10), (0x39CE2C, 0x40), (0x39CFFC, 4), (TAB, 0x260)):
            wr(va, orig(va, n))
        print('restored')

if __name__ == '__main__':
    main()
