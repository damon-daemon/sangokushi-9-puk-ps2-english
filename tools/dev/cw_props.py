"""Dump the list column property tables (phase 3 session 3).

Each data class has a getter (vtable slot 0x38: (obj, prop, out)) copying a 12-byte record
{u16 prop, u16 0, u32 header msg id, u8 width (cells of 11 px), u8 align, u16 0} from a table.
usage: .venv/bin/python tools/dev/cw_props.py [table-name]
"""
import json, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import tl, vwf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
O = 0xFFF80
# getter -> (table, count); names from the header strings
TABLES = [
    (0x155DC0, 0x3F28B0, 0x8E), (0x15BC00, 0x3F2F60, 0x8D), (0x15E680, 0x3F3600, 0x38),
    (0x160F40, 0x3F3910, 0xBC), (0x16D250, 0x3F41E0, 0x33), (0x16E570, 0x3F4450, 0x23),
    (0x16FEF0, 0x3F4600, 0x15), (0x170B50, 0x3F4700, 8), (0x1713E0, 0x3F4760, 8),
    (0x175270, 0x3F47E0, 0xD0), (0x18CA00, 0x3F5220, 0xF), (0x18FD40, 0x3F5300, 0x52),
    (0x289610, 0x42D060, 6),
]

def records(elf, table, n):
    for i in range(n):
        p, _, hid, wd, al = struct.unpack_from('<HHIBB', elf, table + 12 * i - O)
        yield i, p, hid, wd, al

def main():
    elf = open(os.path.join(ROOT, 'extract/jp/SLPM_656.73'), 'rb').read()
    jp = {r['id']: r['jp'] for r in json.load(open(os.path.join(ROOT, 'script/msg/M_MSG.json'), encoding='utf-8'))}
    en = tl.expand('msg', tl.load_tl('msg'))
    for g, t, n in TABLES:
        print('== getter %06X table %06X n %d' % (g, t, n))
        for i, p, hid, wd, al in records(elf, t, n):
            e = en.get((hid, 0), '')
            px = vwf.width(e) if e and e != '=' else 0
            print('%3d %3d %5d w%2d=%3dpx a%d  %-12s %s (%d px)' % (i, p, hid, wd, wd * 11, al, jp.get(hid, '?'), e, px))

if __name__ == '__main__':
    main()
