"""List column widths for English (phase 3 session 3, notes/emu_pass.md "Phase 3 session 3").

The list widget (Info lists, command officer / city pickers...) takes every column from a per-class
property table: getter = vtable slot 0x38 (obj, prop, out) copying a 12-byte record
    {u16 prop, u16 0, u32 header msg id, u8 width, u8 align, u16 0}
width in cells of 11 px (column = width * 11 + 8 px, 0x2155F4), align 0 left / 1 right / 2 centre
(text wider than a centred column starts at its left edge). The table is read when a list opens
(live RAM patch + reopen = new width). Tabs = {u8 *props, int n, char *name} records, lists =
32-byte descriptors {.., +4 title msg id, +0x14 frozen first column prop, +0x18 tabs, +0x1C n}
(0x4187F0..0x419640). The list window follows the total width.

Rules (data only, in the ELF; the tables are in PT_LOAD0 and never move):
  1. Reading (ルビ) columns -> width 0: the readings are blank in English (READING tokens), a 0-width
     column takes no room (8 px margin only).
  2. Name columns -> the widest English name of that kind (vwf widths, NAME_CELLS), by table/prop.
  3. Every column used by some tab -> at least as wide as its English header (header msg in tl/msg).
Widths never shrink below the JP width (except readings).
"""
import json, math, os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import filetable

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# property tables: (table vaddr, records), getter in a comment
TABLES = {
    'port': (0x3F28B0, 0x8E),     # 0x155DC0 ports / gates (frozen 施設); also the area list
    'city': (0x3F2F60, 0x8D),     # 0x15BC00 cities (frozen 都市); also the area list
    'structure': (0x3F3600, 0x38),  # 0x15E680 structures
    'force': (0x3F3910, 0xBC),    # 0x160F40 forces + districts
    'tactic': (0x3F41E0, 0x33),   # 0x16D250
    'item': (0x3F4450, 0x23),     # 0x16E570
    'formation': (0x3F4600, 0x15),  # 0x16FEF0 formations + ships
    'title': (0x3F4700, 8),       # 0x170B50 court titles 官爵
    'kingdom': (0x3F4760, 8),     # 0x1713E0 国号
    'officer': (0x3F47E0, 0xD0),  # 0x175270
    'rank': (0x3F5220, 0xF),      # 0x18CA00 爵位
    'unit': (0x3F5300, 0x52),     # 0x18FD40
    'build': (0x42D060, 6),       # 0x289610
}
# list descriptors -> tables (frozen prop at +0x14, tabs at +0x18 / +0x1C)
LISTS = {0x4188C0: ('port',), 0x418960: ('port', 'city'), 0x418980: ('port', 'city'),
         0x418AC0: ('city',), 0x418AE0: ('city',), 0x418B60: ('force',), 0x418BA0: ('structure',),
         0x418D10: ('force',), 0x418D30: ('force',), 0x418D70: ('tactic',), 0x418E00: ('item',),
         0x418E20: ('item',), 0x418E60: ('formation',), 0x418EB0: ('title',), 0x418EE0: ('kingdom',),
         0x418F10: ('officer',), 0x419480: ('officer',), 0x4194A0: ('officer',), 0x4194C0: ('officer',),
         0x419510: ('rank',), 0x419550: ('formation',), 0x419620: ('unit',)}

CELL = 11
OFFICER, CITY, AREA, TACTIC, ITEM = 10, 8, 11, 8, 15
# (table, prop) -> cells for columns holding names / words (English value widths, measured with
# vwf.width over the glossary names: officers 110 px but ~20 generic NPC names wider, cities 86, areas
# and gates 117, ranks 149, court titles 137, kingdoms 111, tactics 110 (Storm Boarding; p90 73),
# formations 76, structures 75, items 198 (p90 133)).
NAME_CELLS = {
    ('port', 16): AREA, ('port', 104): AREA, ('city', 104): AREA, ('port', 31): CITY, ('city', 31): CITY,
    ('port', 28): OFFICER, ('port', 29): OFFICER, ('city', 28): OFFICER, ('city', 29): OFFICER,
    ('port', 44): OFFICER, ('city', 44): OFFICER, ('port', 13): 7, ('city', 13): 7,
    ('port', 48): 6, ('city', 48): 6, ('port', 102): TACTIC, ('city', 102): TACTIC,
    ('port', 136): TACTIC, ('city', 136): TACTIC, ('city', 140): TACTIC, ('city', 128): 10,
    ('city', 18): 6,
    ('structure', 1): 7, ('structure', 54): TACTIC,
    ('force', 2): OFFICER, ('force', 4): OFFICER, ('force', 6): 10, ('force', 10): OFFICER,
    ('force', 14): 13, ('force', 72): TACTIC, ('force', 79): AREA, ('force', 131): OFFICER,
    ('force', 132): AREA,
    ('tactic', 1): TACTIC, ('tactic', 4): 7,
    ('item', 1): ITEM, ('item', 5): 7, ('item', 11): TACTIC, ('item', 13): OFFICER,
    ('formation', 1): 7, ('formation', 19): 7,
    ('title', 1): 13, ('kingdom', 1): 10, ('rank', 1): 14, ('rank', 9): OFFICER,
    ('officer', 1): 6, ('officer', 2): 7, ('officer', 3): OFFICER, ('officer', 4): 8,
    ('officer', 13): AREA, ('officer', 14): AREA, ('officer', 16): OFFICER, ('officer', 18): OFFICER,
    ('officer', 22): 7, ('officer', 26): 5, ('officer', 83): 14, ('officer', 88): 7,
    ('officer', 90): OFFICER, ('officer', 115): TACTIC, ('officer', 117): 7, ('officer', 119): OFFICER,
    ('unit', 12): OFFICER, ('unit', 16): 6, ('unit', 21): 7, ('unit', 27): AREA,
    ('unit', 34): OFFICER, ('unit', 35): OFFICER, ('unit', 42): 7, ('unit', 43): 7,
}

# (table, prop) -> cells, set as is (may shrink). A column is dropped (not drawn, not even its header)
# when the row passes the list window's width cap (~480 px of columns, observed: officer Horse tab lost
# Onslaught at ~483 px; title list 467 px shown, last column clipped at x 555): the tactic list Info tab
# (40 cells = 448 px + the frozen tactic column) was empty. Tactic descriptions are <= 329 px.
SET_CELLS = {('tactic', 46): 30}

def _w(elf, va):
    return struct.unpack_from('<I', elf, filetable.off(va))[0]

def record_off(name, prop):
    t, n = TABLES[name]
    assert 0 <= prop < n
    return filetable.off(t + 12 * prop)

def records(elf, name):
    """-> [(prop, header msg id, width, align)]"""
    t, n = TABLES[name]
    out = []
    for p in range(n):
        q, _, hid, wd, al = struct.unpack_from('<HHIBB', elf, filetable.off(t + 12 * p))
        out.append((q, hid, wd, al))
    return out

TABS = (0x4187F0, 0x419640)

def tab_records(elf):
    """-> [(record vaddr, [props], tab name vaddr, descriptor)]: every tab record in TABS, owned by the
    first list descriptor after it (descriptor tabs and the command pickers' single tabs, e.g. 0x419100..
    登用 / 出陣 for the officer table, sit just before their descriptor)."""
    out, descs = [], sorted(LISTS)
    va = TABS[0]
    while va < TABS[1]:
        ids, n, name = _w(elf, va), _w(elf, va + 4), _w(elf, va + 8)
        if 0x492000 <= ids < 0x494000 and 0 < n < 40 and 0x450000 <= name < 0x460000:
            d = next((d for d in descs if d > va), None)
            if d:
                out.append((va, list(elf[filetable.off(ids):filetable.off(ids) + n]), name, d))
            va += 12
        else:
            va += 4
    return out

def used(elf):
    """{(table name, prop)} of every column some list shows (frozen + tabs)."""
    out = set()
    props = {d: [_w(elf, d + 0x14)] for d in LISTS}
    for va, ids, name, d in tab_records(elf):
        props[d] += [x for x in ids if x < 250]
    for d, names in LISTS.items():
        for name in names:
            for p in props[d]:
                if p < TABLES[name][1]:
                    out.add((name, p))
    return out

def plan(elf, jp_msg, en_msg, width):
    """-> {(table, prop): (old, new)} for every width that changes.
    jp_msg / en_msg: msg id -> JP notation / English text (None if untranslated); width(text) -> px."""
    out = {}
    use = used(elf)
    for name in TABLES:
        for p, (q, hid, wd, al) in enumerate(records(elf, name)):
            jp = jp_msg.get(hid, '')
            if (name, p) in SET_CELLS:
                new = SET_CELLS[(name, p)]
            elif 'ﾙﾋﾞ' in jp:
                new = 0
            else:
                new = max(wd, NAME_CELLS.get((name, p), 0))
                en = en_msg.get(hid)
                if (name, p) in use and en:
                    new = max(new, math.ceil(width(en) / CELL))
            if new != wd:
                out[(name, p)] = (wd, new)
    return out

def apply(elf, clean, jp_msg, en_msg, width):
    """Patch the widths in elf (bytearray); tables / tabs are read from clean (elfstr repoints tab
    names). -> number of columns changed."""
    changes = plan(clean, jp_msg, en_msg, width)
    for (name, p), (old, new) in changes.items():
        elf[record_off(name, p) + 8] = new
    return len(changes)

def tl_inputs():
    import tl, vwf
    jp = {r['id']: r['jp'] for r in json.load(open(os.path.join(ROOT, 'script/msg/M_MSG.json'), encoding='utf-8'))}
    tls = tl.expand('msg', tl.load_tl('msg'))
    en = {}
    for (i, u), t in tls.items():
        if u == 0 and t not in ('=', '<empty>', ''):
            en[i] = t
    return jp, en, vwf.width

def main():
    """show: every change (table prop JP header / English header old -> new cells)."""
    elf = open(os.path.join(ROOT, 'extract/jp/SLPM_656.73'), 'rb').read()
    jp, en, width = tl_inputs()
    use = used(elf)
    ch = plan(elf, jp, en, width)
    for (name, p), (old, new) in sorted(ch.items()):
        q, hid, wd, al = records(elf, name)[p]
        print('%-9s %3d %s %-14s %-18s %2d -> %2d%s' % (name, p, 'LRC'[al] if al < 3 else al,
              jp.get(hid, '').replace('<end>', ''), en.get(hid, ''), old, new, '' if (name, p) in use else '  (unused)'))
    print('%d columns changed' % len(ch))

if __name__ == '__main__':
    main()
