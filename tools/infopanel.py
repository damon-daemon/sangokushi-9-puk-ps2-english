"""Info panels (C*InfoDIB: list Details tab + Info dialogs) re-laid out for English
(phase 3 session 5, notes/emu_pass.md "Phase 3 session 4/5").

Each panel's layout method is straight-line code: MakePoint 0x28F3A0(out, x, y) then a CInfoDIB helper
(this, a1, point, a3 = cells, t0, t1); x, y, cells are `addiu reg, $zero, imm` immediates, absolute screen
coordinates (640 x 448). Helpers (box px):
  0x235600 label pill, text = list header of prop a1 (0x16C360)   cells*11 + 32 (text area cells*11)
  0x2360A0 label pill with a given string (a1 = char *)           cells*11 + 32
  0x236170 / 0x236240 sub-labels                                    cells*11 + 16
  0x235700 value text of prop a1 (vtable +0x34)                     cells*11 + 8
  0x2357F0 value number of prop ("%*d", a3 cells)                   cells*11 + 8
  0x236310 value string (bars "380/ 600")                           cells*11 + 8
  others: pictures / icons / grids (kept, moved with their column).
Text wider than a control is clipped ("Kingdo").

Re-flow (plan): every text element gets cells >= its English width (label: header in tl/msg or the ELF
string; value: colwidth.NAME_CELLS of (table, prop)); columns (elements sharing an original x) keep their
alignment and are pushed right by the growth of the elements before them on the same row (original gaps
kept); list versions first move right by the growth of the list's frozen name column (colwidth).
OVERRIDES then place elements by hand where the automatic result passes the right edge. The patch rewrites
the immediates in place.
Code the parser cannot follow (branches, base register + offset positions: item mastery grid 0x237F30, Map tabs
0x219DC0 / 0x21CA00) is patched through RAW {addiu vaddr: (old imm, new imm)} (phase 3 session 6).
usage: .venv/bin/python tools/infopanel.py [report|plan] [func hex]
"""
import math, os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import colwidth, filetable

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAKEPOINT = 0x28F3A0
CSTRING = 0x28FE70     # CString(out, char *) for the given-text labels
GP = 0x49A570
CELL = 11
LABEL, VALUE, NUMBER, STRING, SUB = 'label', 'value', 'number', 'string', 'sub'
HELPERS = {0x235600: (LABEL, 32), 0x2360A0: (LABEL, 32), 0x236170: (SUB, 16), 0x236240: (SUB, 16),
           0x235700: (VALUE, 8), 0x2357F0: (NUMBER, 8), 0x236310: (STRING, 8)}
HELPER_RANGE = (0x2355F0, 0x237800)
RIGHT = 612          # right edge of the panel area (JP panels end <= 613)

# layout function -> (panel name, property table, list descriptor of the list version or None = dialog)
PANELS = {
    0x231560: ('area', 'port', 0x418960), 0x231A70: ('area', 'port', None),
    0x2321C0: ('city', 'city', 0x418AC0), 0x232830: ('city', 'city', None),
    0x233350: ('district', 'force', 0x418B60), 0x2337F0: ('district', 'force', None),
    0x233FF0: ('structure', 'structure', None),
    0x234410: ('force', 'force', 0x418D10), 0x234940: ('force', 'force', None),
    0x237700: ('item', 'item', 0x418E00), 0x237A90: ('item', 'item', None),
    0x2384B0: ('formation', 'formation', None),
    0x2389B0: ('unit', 'unit', 0x419620), 0x238E90: ('unit', 'unit', None),
    0x26AEE0: ('officer', 'officer', 0x418F10), 0x26B480: ('officer', 'officer', None),
}

def _s16(x):
    return x - 0x10000 if x & 0x8000 else x

def _w(elf, va):
    return struct.unpack_from('<I', elf, filetable.off(va))[0]

def _decode(w):
    """-> (op, rs, rt, imm) for the few I-type forms we track, else None."""
    return w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF

A0, A1, A2, A3, T0, T1, V0, V1 = 4, 5, 6, 7, 8, 9, 2, 3

def _dest(w):
    """register written by instruction w (None if none / unknown store / branch)."""
    op = w >> 26
    if op == 0:
        fn = w & 63
        if fn in (8, 9, 0x0C, 0x0D, 0x0F) or (fn in (0x18, 0x19, 0x1A, 0x1B) and (w >> 11) & 31 == 0):
            return None if fn != 9 else (w >> 11) & 31
        return (w >> 11) & 31
    if op in (2, 3, 4, 5, 6, 7, 1, 0x14, 0x15, 0x16, 0x17):   # jumps / branches
        return None
    if op in (0x28, 0x29, 0x2B, 0x3F, 0x1F, 0x2E, 0x2A, 0x2C, 0x2D, 0x39, 0x3D):  # stores (sb sh sw sd sq ...)
        return None
    if op in (0x10, 0x11, 0x12, 0x1C):   # cop / mmi: may write rd
        return (w >> 11) & 31
    return (w >> 16) & 31

def calls(elf, func, end):
    """-> [{site, helper, a1, x, y, cells, t0, sx, sy, sc, sa1}] for the helper calls in [func, end):
    values are immediates (None if not), s* = vaddr of the addiu that set them (patch sites)."""
    out, regs, pts, text = [], {}, [], [None]
    a = func
    def step(a):
        w = _w(elf, a)
        op, rs, rt, imm = _decode(w)
        if op == 9 and rs == 0:                    # addiu rt, $zero, imm
            regs[rt] = (_s16(imm), a)
        elif op == 0x0D and rs == 0:               # ori rt, $zero, imm
            regs[rt] = (imm, a)
        elif op == 0x23 and rs == 28:              # lw rt, imm($gp): data pointer
            regs[rt] = (_w(elf, GP + _s16(imm)), None)
        elif op == 0x0F:                           # lui
            regs[rt] = ((imm << 16) & 0xFFFFFFFF, None)
        elif op == 9 and rs == rt and rt in regs and regs[rt][1] is None:   # lui + addiu
            regs[rt] = ((regs[rt][0] + _s16(imm)) & 0xFFFFFFFF, None)
        elif op == 0 and (w & 63) in (0x25, 0x2D) and rt == 0 and (w >> 11) & 31:     # move rd, $zero / rs
            rd = (w >> 11) & 31
            if rs == 0:
                regs[rd] = (0, None)
            elif rs in regs and regs[rs][1] is not None and rs != rd:   # move from an immediate:
                regs[rd] = (regs[rs][0], a)        # patchable as addiu rd, $zero, imm
            else:
                regs.pop(rd, None)
        else:
            d = _dest(w)
            if d:
                regs.pop(d, None)
    while a < end:
        w = _w(elf, a)
        if w >> 26 == 3:                           # jal
            t = (w & 0x3FFFFFF) << 2
            step(a + 4)
            if t == CSTRING:
                text[0] = regs.get(A1, (None, None))[0]
            elif t == MAKEPOINT:
                pts.append((regs.get(A1, (None, None)), regs.get(A2, (None, None))))
            elif HELPER_RANGE[0] <= t < HELPER_RANGE[1]:
                g = lambda r: regs.get(r, (None, None))
                (x, sx), (y, sy) = pts[0] if pts else ((None, None), (None, None))
                extra = [(px, psx, py, psy) for (px, psx), (py, psy) in pts[1:]]
                a1 = text[0] if t == 0x2360A0 else g(A1)[0]
                out.append(dict(site=a, helper=t, a1=a1, sa1=g(A1)[1], x=x, sx=sx, y=y, sy=sy,
                                cells=g(A3)[0], sc=g(A3)[1], t0=g(T0)[0], extra=extra))
                pts = []
            for r in (A0, A1, A2, A3, T0, T1, V0, V1):
                regs.pop(r, None)
            a += 8
            continue
        step(a)
        a += 4
    return out

def func_end(elf, func):
    """first `jr $ra` + delay slot after func."""
    a = func
    while _w(elf, a) != 0x03E00008:
        a += 4
    return a + 8

def elements(elf, func, en_header, en_elf, width):
    """-> [element dict] with kind, pad, text, need (px of the English text, 0 = unknown/none)."""
    name, table, desc = PANELS[func]
    recs = colwidth.records(elf, table)
    out = []
    for c in calls(elf, func, func_end(elf, func)):
        kind, pad = HELPERS.get(c['helper'], ('pic', None))
        c.update(kind=kind, pad=pad, text='', need=0)
        if c['helper'] == 0x235600 and c['a1'] is not None and c['a1'] < len(recs):
            c['text'] = en_header.get(recs[c['a1']][1], '')
            c['need'] = width(c['text']) if c['text'] else 0
        elif c['helper'] == 0x2360A0 and c['a1'] is not None:
            c['text'] = en_elf.get(c['a1'], '')
            c['need'] = width(c['text']) if c['text'] else 0
        elif kind == VALUE and c['a1'] is not None:
            nc = VALUE_CELLS.get((table, c['a1'])) or colwidth.NAME_CELLS.get((table, c['a1']))
            if nc:
                c['text'] = '<%s %d>' % (table, c['a1'])
                c['need'] = nc * CELL
        out.append(c)
    return out

def box(e, cells=None):
    cells = e['cells'] if cells is None else cells
    return cells * CELL + e['pad'] if e['pad'] is not None and cells is not None else 0

def frozen_end(elf, desc, plan_cw):
    """screen x where the list's frozen name column ends (English widths, colwidth plan)."""
    name = colwidth.LISTS[desc][0]
    p = _w(elf, desc + 0x14)
    cells = plan_cw.get((name, p), (None, colwidth.records(elf, name)[p][2]))[1]
    return LIST_X + cells * CELL + 8

# Label text is centred on the pill and may run over its end dots (seen: "Tactics" 53 px in a 4-cell
# pill reads well); value text is left-aligned when too wide and clipped at the box end (box = cells*11+8).
LABEL_SLACK, VALUE_SLACK = 8, 4
OFFICER, AREA = colwidth.OFFICER, colwidth.AREA
# (table, prop) -> cells of panel values not covered by colwidth.NAME_CELLS (widest English value)
VALUE_CELLS = {('city', 1): OFFICER, ('city', 7): OFFICER, ('city', 6): OFFICER, ('force', 5): 10,
               ('force', 13): 13, ('item', 12): OFFICER, ('item', 4): 6, ('unit', 1): OFFICER,
               ('unit', 6): OFFICER, ('unit', 26): AREA, ('unit', 25): AREA}
LIST_X = 120         # list window: first column starts here (JP panels start at frozen end + 4..6)
GAP = 4
MAXY = 340           # lowest row y (box 24 px tall; the window frame is at ~383)

def groups(els):
    """-> {head index: [member indexes]}: a group starts at a label pill or a picture with an id
    (its frame picture and the values / sub-labels that follow belong to it)."""
    out, head = {}, None
    for i, e in enumerate(els):
        if e['kind'] == LABEL or (e['kind'] == 'pic' and e['a1'] is not None and e['x'] is not None):
            head = i
            out[i] = [i]
        elif head is not None:
            out[head].append(i)
    return out

def place(els, members, hx, hy, cells):
    """Move a group: head to (hx, hy); same-row members after the head keep their gaps and are pushed
    by the growth of what precedes them; members on other rows keep their offset from the head.
    cells: {index: new cells}. -> ({index: (x, y, cells)}, width of the head row)."""
    h = els[members[0]]
    dx, dy = hx - h['x'], hy - h['y']
    out = {}
    row = sorted((i for i in members if els[i]['y'] == h['y'] and els[i]['x'] is not None), key=lambda i: els[i]['x'])
    grow, right = 0, hx
    for x in sorted({els[i]['x'] for i in row}):
        g = None
        for i in row:
            if els[i]['x'] == x:
                e = els[i]
                c = cells.get(i, e['cells'])
                out[i] = (x + dx + grow, hy, c)
                if e['pad'] is not None and c is not None:
                    g = box(e, c) - box(e) if g is None else max(g, box(e, c) - box(e))
                    right = max(right, x + dx + grow + box(e, c))
        grow += g or 0
    for i in members:
        if i not in out:
            e = els[i]
            out[i] = (None if e['x'] is None else e['x'] + dx, None if e['y'] is None else e['y'] + dy,
                      cells.get(i, e['cells']))
    return out, right - hx

def default_cells(e, overrides, i):
    if e['site'] in overrides:
        return overrides[e['site']]
    if e['pad'] is None or e['cells'] is None:
        return e['cells']
    if e['kind'] in (LABEL, SUB) and e['need']:
        return max(2, math.ceil((e['need'] - LABEL_SLACK) / CELL))
    return max(e['cells'], math.ceil((e['need'] - VALUE_SLACK) / CELL))

def layout(els, spec, fx):
    """spec = [block]: {x: int | ('F', dx) = frozen column end + dx, y, dy (34), gap (4),
    rows: [[label site | ('pic', site, width) | None]], uniform (True: the labels of a column share
    one width), cells: {site: cells}}. -> {index: (x, y, cells)} for the groups laid out."""
    grp = groups(els)
    by_site = {els[i]['site']: i for i in grp}
    out = {}
    for b in spec:
        x0 = b['x'] if isinstance(b['x'], int) else fx + b['x'][1]
        dy, gap, ov = b.get('dy', 34), b.get('gap', GAP), b.get('cells', {})
        cells = {i: default_cells(e, ov, i) for i, e in enumerate(els)}
        ncol = max([len(r) for r in b.get('rows', [])] or [0])
        if b.get('uniform', True):
            for j in range(ncol):
                heads = [by_site[r[j]] for r in b['rows'] if j < len(r) and isinstance(r[j], int)]
                labs = [h for h in heads if els[h]['site'] not in ov]
                if labs:
                    m = max(cells[h] for h in labs)
                    for h in labs:
                        cells[h] = m
        widths = [0] * ncol
        for r in b.get('rows', []):
            for j, it in enumerate(r):
                if it is None or (j == len(r) - 1 and len(r) < ncol):   # a short row's last item
                    continue                                            # may run past the grid
                if isinstance(it, tuple):
                    widths[j] = max(widths[j], it[2])
                else:
                    h = by_site[it]
                    widths[j] = max(widths[j], place(els, grp[h], 0, els[h]['y'], cells)[1])
        for k, r in enumerate(b.get('rows', [])):
            x = x0
            for j, it in enumerate(r):
                if it is not None:
                    h = by_site[it[1] if isinstance(it, tuple) else it]
                    out.update(place(els, grp[h], x, b['y'] + k * dy, cells)[0])
                x += widths[j] + gap
        for site, (ax, ay, ac) in b.get('at', {}).items():   # single elements placed by hand
            i = next(i for i, e in enumerate(els) if e['site'] == site)   # (None = keep)
            e = els[i]
            ox, oy, oc = out.get(i, (e['x'], e['y'], cells.get(i, e['cells'])))
            if isinstance(ax, tuple):
                ax = fx + ax[1]
            out[i] = (ox if ax is None else ax, oy if ay is None else ay, oc if ac is None else ac)
        for site, p2 in b.get('at2', {}).items():   # second MakePoint of a call (0x236E10) placed by hand
            i = next(i for i, e in enumerate(els) if e['site'] == site)
            out[('p2', i)] = p2
    return out

def _is_move(elf, site):
    w = _w(elf, site)
    return w >> 26 == 0 and w & 0x7FF in (0x25, 0x2D)

def patches(elf, els, new):
    """-> [(vaddr of an addiu, new imm)] for every changed x / y / cells; raises if one is not an
    immediate. A value set by `move rd, rs` from another immediate (`move a2, a1`: y = x) is always rewritten
    as its own addiu, else a change of the source would carry over."""
    out = []
    for i, v in new.items():
        if not isinstance(i, int):
            continue
        (x, y, c), e = v, els[i]
        for val, old, site, what in ((x, e['x'], e['sx'], 'x'), (y, e['y'], e['sy'], 'y'), (c, e['cells'], e['sc'], 'cells')):
            if val != old or (site is not None and val is not None and _is_move(elf, site)):
                if site is None:
                    raise ValueError('%06X: %s %s -> %s is not an immediate' % (e['site'], what, old, val))
                out.append((site, val))
        for k, (px, psx, py, psy) in enumerate(e['extra']):   # further MakePoints of the call move along
            nx = px + (x - e['x']) if px is not None and x is not None else px
            ny = py + (y - e['y']) if py is not None and y is not None else py
            if k == 0 and ('p2', i) in new:                      # or are placed by hand (at2)
                nx, ny = new[('p2', i)]
            for val, old, site, what in ((nx, px, psx, 'x2'), (ny, py, psy, 'y2')):
                if val != old or (site is not None and val is not None and _is_move(elf, site)):
                    if site is None:
                        raise ValueError('%06X: %s %s -> %s is not an immediate' % (e['site'], what, old, val))
                    out.append((site, val))
    return out

def apply(elf, clean, jp, en, en_elf, width, seg=None):
    """Patch every panel in LAYOUTS (immediates in place) + RAW; the grid-width stub goes into seg.
    -> number of immediates changed."""
    plan_cw = colwidth.plan(clean, jp, en, width)
    n = 0
    for func, spec in LAYOUTS.items():
        els = elements(clean, func, en, en_elf, width)
        desc = PANELS[func][2]
        fx = frozen_end(clean, desc, plan_cw) if desc else 0
        for va, imm in patches(clean, els, layout(els, spec, fx)):
            o = filetable.off(va)
            w = struct.unpack_from('<I', clean, o)[0]
            assert 0 <= imm < 0x8000
            if w >> 26 in (9, 0x0D) and (w >> 21) & 31 == 0:          # addiu / ori rt, $zero, imm
                w = (w & 0xFFFF0000) | imm
            elif w >> 26 == 0 and w & 0x7FF in (0x25, 0x2D) and (w >> 16) & 31 == 0:   # move rd, rs
                w = 0x24000000 | ((w >> 11) & 31) << 16 | imm
            else:
                raise ValueError('%x: not addiu/ori reg, $zero or move' % va)
            struct.pack_into('<I', elf, o, w)
            n += 1
    for va, (old, new) in RAW.items():
        o = filetable.off(va)
        w = struct.unpack_from('<I', clean, o)[0]
        assert w >> 26 == 9 and w & 0xFFFF == old, '%x' % va      # addiu rt, rs, old
        struct.pack_into('<I', elf, o, (w & 0xFFFF0000) | new)
        n += 1
    if seg is not None:                       # ra is saved by 0x2365B0 and clobbered by its next jal anyway
        o = filetable.off(GRID_SITE)
        assert struct.unpack_from('<I', clean, o)[0] == GRID_WORD
        struct.pack_into('<I', elf, o, 0x0C000000 | seg.code(GRID_STUB) >> 2)
    return n

def tl_inputs():
    import elfstr
    jp, en, width = colwidth.tl_inputs()
    en_elf = {elfstr.parse_key(k): v for k, v in elfstr.load_tl().items() if v != '-'}
    return jp, en, en_elf, width

# Panels whose lower block is a set of tab views drawn one at a time: {func: [(first site, last site)]};
# elements of different views never overlap (elements outside every range are common to all views).
VIEWS = {
    0x234940: [(0x234CB0, 0x234E08), (0x234E3C, 0x235190), (0x2351D4, 0x23551C)],   # Strength / Economy / Diplomacy
    0x2337F0: [(0x233A84, 0x233B90), (0x233BC4, 0x233F18)],                         # Strength / Economy
    0x232830: [(0x232CD0, 0x232FC0), (0x232FEC, 0x233288)],                         # Domestic / Strength
    0x26B480: [(0x26B870, 0x26BD98), (0x26BDCC, 0x26C02C), (0x26C064, 0x26C1E8), (0x26C234, 0x26C6F4),
               (0x26C75C, 0x26C884)],
    0x238E90: [(0x2390C8, 0x239258), (0x23928C, 0x239460), (0x2394A4, 0x23971C), (0x239764, 0x2399C4),
               (0x2399F8, 0x239B20)],                                          # Status / Orders / Land / Water / Form.
}

def _view(func, site):
    for k, (a, b) in enumerate(VIEWS.get(func, ())):
        if a <= site <= b:
            return k
    return -1

def check(els, new, func=None):
    """-> [problem strings]: text wider than its box, boxes overlapping on a row, right / bottom edge."""
    out, boxes = [], []
    for i, e in enumerate(els):
        x, y, c = new.get(i, (e['x'], e['y'], e['cells']))
        if e['pad'] is None or x is None or y is None or c is None:
            continue
        if e['need'] > c * CELL + (LABEL_SLACK if e['kind'] in (LABEL, SUB) else VALUE_SLACK):
            out.append('%06X %s %r needs %d px > %d' % (e['site'], e['kind'], e['text'], e['need'], c * CELL))
        r = x + box(e, c)
        if r > RIGHT:
            out.append('%06X right edge %d' % (e['site'], r))
        if y > MAXY:
            out.append('%06X y %d' % (e['site'], y))
        boxes.append((i, x, r, y))
    for a in range(len(boxes)):
        for b in range(a + 1, len(boxes)):
            i, x1, r1, y1 = boxes[a]
            j, x2, r2, y2 = boxes[b]
            vi, vj = _view(func, els[i]['site']), _view(func, els[j]['site'])
            if vi != vj and vi >= 0 and vj >= 0:
                continue
            if y1 == y2 and x1 < r2 and x2 < r1 and (els[i]['x'], els[i]['y']) != (els[j]['x'], els[j]['y']):
                out.append('%06X / %06X overlap at y %d (%d-%d, %d-%d)' % (els[i]['site'], els[j]['site'], y1, x1, r1, x2, r2))
    return out

def report(elf, funcs=None):
    jp, en, en_elf, width = tl_inputs()
    plan_cw = colwidth.plan(elf, jp, en, width)
    for func in funcs or sorted(PANELS):
        name, table, desc = PANELS[func]
        els = elements(elf, func, en, en_elf, width)
        fx = frozen_end(elf, desc, plan_cw) if desc else 0
        new = layout(els, LAYOUTS[func], fx) if func in LAYOUTS else {}
        print('== %06X %s (%s) %s%s%s' % (func, name, table, 'list, frozen column ends %d' % fx if desc else 'dialog',
              '' if func in LAYOUTS else '  (no layout)', ''))
        for i, e in enumerate(els):
            x, y, c = new.get(i, (e['x'], e['y'], e['cells']))
            print('  %06X %-6s a1=%-6s (%s,%s) c=%-3s need=%-3d %-20s -> (%s,%s) c=%s%s' % (
                e['site'], e['kind'], e['a1'] if e['a1'] is None or e['a1'] < 0x10000 else '%X' % e['a1'],
                e['x'], e['y'], e['cells'], e['need'], e['text'][:20], x, y, c,
                '' if (x, y, c) == (e['x'], e['y'], e['cells']) else ' *'))
        for p in check(els, new, func):
            print('  !! ' + p)

# Hand layouts (phase 3 session 5). Label = site of its pill call; the values after it move with it.
LAYOUTS = {
    0x231560: [   # area list: frozen area column 11 cells (was 6)
        dict(x=('F', 6), y=60, dy=32, rows=[[0x2315EC, 0x23167C], [0x231634, 0x2316C8], [0x231714, 0x2317EC]],
             uniform=False, cells={0x231814: 3}),
        dict(x=('F', 6), y=156, dy=32, rows=[[0x23175C], [0x2317A4], [0x231838], [0x2318C4], [0x23195C], [0x2319E0]]),
    ],
    0x2321C0: [   # city list: frozen city column 8 cells (was 4); bars "1000/1000" = 89 px -> 8 cells
        dict(x=('F', 6), y=60, dy=32, rows=[[0x232254, 0x2322E4], [0x23229C, 0x232330]]),
        dict(x=('F', 6), y=124, dy=32, rows=[[0x23237C, 0x232494], [0x232408, 0x232520], [0x2325AC, 0x232744],
                                             [0x2325F8, 0x2327DC], [0x232644], [0x2326C8]],
             cells={0x2323E4: 8, 0x232470: 8, 0x2324FC: 8, 0x232588: 8}),
    ],
    0x233350: [   # district list: frozen 10 cells (was 8); City / Officer move under the face
        dict(x=('F', 4), y=60, rows=[[('pic', 0x2333DC, 100)]]),
        dict(x=('F', 108), y=60, dy=32, rows=[[0x233424], [0x23346C], [0x2334C0]]),
        dict(x=('F', 4), y=172, dy=32, rows=[[0x2335A0, 0x233684], [0x2335EC, 0x233734], [0x233638, 0x233508],
                                             [None, 0x233554]]),
    ],
    0x234410: [   # force list: frozen 10 cells (was 8); Repute / City / Officer move under the face
        dict(x=('F', 4), y=60, rows=[[('pic', 0x23449C, 100)]]),
        dict(x=('F', 108), y=60, dy=32, rows=[[0x2344EC], [0x234534], [0x23457C]]),
        dict(x=('F', 4), y=172, dy=32, rows=[[0x2346A8, 0x2347D4], [0x2346F4, 0x234884], [0x234740, 0x2345C4],
                                             [0x23478C, 0x234610], [None, 0x23465C]]),
    ],
    0x2389B0: [   # unit list: frozen 10 cells (unchanged); lower block re-paired
        dict(x=('F', 4), y=60, rows=[[('pic', 0x238A34, 100)]]),
        dict(x=('F', 108), y=60, dy=32, rows=[[0x238A8C], [0x238AD4], [0x238B1C]]),
        # 'Change Orders' is wide: the lower rows are packed one by one (second column not aligned)
        dict(x=('F', 4), y=172, dy=32, rows=[[0x238B64, 0x238D9C], [0x238BE8, 0x238DE8]], cells={0x238BC4: 10, 0x238C10: 10}),
        dict(x=('F', 4), y=236, rows=[[0x238C7C, 0x238D54]]),
        dict(x=('F', 4), y=268, rows=[[0x238C34, 0x238D0C]], cells={0x238C58: 8}),
        dict(x=('F', 4), y=300, rows=[[0x238CC4, 0x238E34]], cells={0x238CE8: 8}),
    ],
    0x237700: [   # item list: frozen 15 cells (was ~12): picture + labels right of it; the effect string
        # (horse trait "Sure Retreat", was after the Type value at 516) goes to the empty Effect row;
        # the Exp / Mastery block moves right as far as its frame picture allows (248 px wide, ends 610)
        dict(x=('F', 4), y=60, rows=[[('pic', 0x23778C, 116)]]),
        dict(x=('F', 118), y=60, rows=[[0x2377D0], [0x237864], [0x237954]], cells={0x237978: 10}),
        dict(x=('F', 4), y=188, rows=[[0x2379A8]],
             at={0x237840: (('F', 84), 188, 16), 0x2379D8: (('F', 4), None, None), 0x237A08: (('F', 4), None, None),
                 0x237A2C: (('F', 69), None, None), 0x237A50: (('F', 69), None, None)},
             # manuals: the formation pill (0x236E10 second point, 80 px) has no room on the Stats row ->
             # Effect row, where the horse-trait string goes (an item has one or the other)
             at2={0x23792C: (377, 188)}),
    ],
    0x237A90: [   # item Info dialog (X on an item row): Owner 10 cells; manuals: Stats value 6 cells, then the
        # formation pill (80 px, RAW 0x2367FC) at value + 77
        dict(x=0, y=0, at={0x237D58: (None, None, 10), 0x237D0C: (None, None, 6)}, at2={0x237D0C: (466, 94)}),
    ],
    # Info dialogs (X on a list row; phase 3 session 8). The dialog's list column sits at x ~16 with the colwidth
    # width: city 8 cells (ends ~112), area 11 cells (ends ~145: the JP panel at 124 covered it).
    0x234940: [   # force Info dialog: Kingdom / Title / Advisor / Tactics (5-cell labels, Title 12 cells: "Household
        # General" 137 px) | TP / Repute / City / Officer (4-cell labels) from x 244 (face 140..240); ends 611
        dict(x=244, y=60, rows=[[0x234A5C, 0x234B7C], [0x234AA4, 0x234BC8], [0x234AEC, 0x234C14], [0x234B34, 0x234C60]],
             cells={0x234AC8: 12}),
        # Diplomacy view: Enemy 11 cells (force names), Coalition block right of it
        dict(x=0, y=0, at={0x235288: (None, None, 11), 0x23532C: (398, None, 6),
                           0x23535C: (406, None, None), 0x23538C: (406, None, None), 0x2353BC: (406, None, None),
                           0x235438: (474, None, None), 0x235470: (474, None, None), 0x235498: (474, None, None),
                           0x2354D4: (474, None, None), 0x2354F8: (474, None, None), 0x23551C: (474, None, None)}),
    ],
    0x2337F0: [   # district Info dialog: only Target (city / area names, 11 cells) is short
        dict(x=0, y=0, at={0x2339C4: (None, None, 11)}),
    ],
    0x232830: [   # city Info dialog from x 120: Province / Force / District / CMDR (9-cell names) | TP Earned /
        # Serving / Prisoner / Free | Merchant / Han
        dict(x=120, y=60, rows=[[0x232904, 0x232A30], [0x23294C, 0x232AAC, 0x232B90], [0x232994, 0x232AF8, 0x232C38],
                                [0x2329DC, 0x232B44]],
             cells={0x232970: 9, 0x2329B8: 9, 0x232A00: 9, 0x232A30: 6},   # names > 103 px clip (few rulers)
             # Merchant / Han value: picture + text (the picture heads its own group): after the 6-cell label
             at={0x232BCC: (560, None, None), 0x232BFC: (560, None, None), 0x232C74: (560, None, None),
                 0x232CA4: (560, None, None)}),
        dict(x=120, y=204, rows=[[0x232CD0, 0x232F00], [0x232D5C, 0x232F4C], [0x232DE8, 0x232F98], [0x232E74]]),
        dict(x=120, y=204, rows=[[0x232FEC, 0x233184], [0x233038, 0x23321C], [0x233084, 0x233264], [0x233108]]),
    ],
    0x231A70: [   # area Info dialog from x 150 (area column ends ~145)
        dict(x=150, y=60, rows=[[0x231B44, 0x231C70], [0x231B8C, 0x231CEC], [0x231BD4, 0x231D38], [0x231C1C, 0x231D84]],
             cells={0x231C70: 6}),
        dict(x=150, y=204, rows=[[0x231DD0, 0x231EF4], [0x231E18, 0x231F80], [0x231E60, 0x232018], [0x231EA8, 0x23209C]]),
    ],
    0x233FF0: [   # structure panel = Select Structure picker (Army > Build > Structure): drawn ~70 px right of these
        # coordinates (measured on screen); English column ends at screen ~205 -> panel from 140, right end <= 540
        dict(x=140, y=64, rows=[[('pic', 0x234088, 116)]]),
        # Direction | Cost, Max DUR, Recovery, Tactics (8-cell tactic names) in 32-px rows; 5-cell labels (Recovery
        # 68 px runs over the pill dots a little)
        dict(x=256, y=60, dy=32, rows=[[0x2340D4, 0x2341D4], [0x23411C], [0x234178], [0x234230]],
             cells={0x2340D4: 5, 0x23411C: 5, 0x234178: 5, 0x234230: 5, 0x2341D4: 4, 0x23420C: 3, 0x234254: 8},
             at={0x234278: (140, None, 4), 0x2342A4: (144, None, None), 0x2342E0: (148, None, None),
                 0x23430C: (220, None, None), 0x234348: (224, None, None)}),
    ],
    0x2384B0: [   # formation panel = Select Formation picker (March > Form.): drawn ~50 px right of these
        # coordinates (screen = x + 50; JP formation column 4 cells). English column 7 cells ends at screen 205 ->
        # panel from x 160; right end <= 562 (screen 612).
        dict(x=160, y=64, rows=[[('pic', 0x238548, 116)]]),
        # Vs. Units / Vs. Garrison / Vs. Walls (7-cell labels: "Vs. Garrison" 89 px runs over the pill dots a
        # little) | Defense / Mobility / Cost (5 cells), 3-cell numbers
        dict(x=280, y=60, rows=[[0x238594, 0x2386C0], [0x2385F8, 0x238724], [0x23865C, 0x238788]],
             cells={0x238594: 7, 0x2385F8: 7, 0x23865C: 7, 0x238700: 3, 0x238764: 3, 0x2387C8: 3}),
        # Effect / Info: label 160, box 240 (width RAW 360 -> 322), text 244 (wrap 32 -> 28 cells, RAW)
        dict(x=0, y=0, at={0x2387EC: (160, None, None), 0x238810: (240, None, None), 0x238860: (244, None, None),
                           0x238884: (160, None, 4), 0x2388A8: (240, None, None), 0x2388F8: (244, None, None)}),
    ],
    0x238E90: [   # unit Info dialog (X on a unit row; phase 3 session 9, JP positions kept): Force / District /
        # Base values 10 / 10 / 11 cells; Status view Serving / Prisoner 5-cell labels, numbers at 520; Land /
        # Water views 7-cell labels ("Vs. Garrison" 89 px), numbers at 506, Formation 6-cell label + value at 288.
        # Orders view as JP (policy values fit 4 cells; "Change Orders" runs over its pill dots a little).
        dict(x=0, y=0, at={0x239010: (None, None, 10), 0x239058: (None, None, 10), 0x2390A0: (None, None, 11),
                           0x2391E4: (None, None, 5), 0x239230: (None, None, 5),
                           0x23920C: (520, None, None), 0x239258: (520, None, None),
                           0x2394A4: (None, None, 6), 0x2394E8: (288, None, 7),
                           0x239A50: (None, None, 7), 0x239A7C: (None, None, 7), 0x239B20: (None, None, 7),
                           **{va: (None, None, 7) for va in (0x2395C4, 0x239610, 0x23965C, 0x2396A8, 0x2396F4,
                                                             0x23986C, 0x2398B8, 0x239904, 0x239950, 0x23999C)},
                           **{va: (506, None, None) for va in (0x2395EC, 0x239638, 0x239684, 0x2396D0, 0x23971C,
                                                               0x239894, 0x2398E0, 0x23992C, 0x239978, 0x2399C4)}}),
    ],
    0x26AEE0: [   # officer list (All Officers Details; frozen column unchanged, JP x 212 kept)
        # upper: face | stats (3-cell labels) | Status / LOY / Health / Tactics with 8-cell values (Tactics 53 px
        # in a 4-cell pill reads well)
        dict(x=212, y=60, rows=[[('pic', 0x26AF18, 100)]]),
        dict(x=316, y=60, rows=[[0x26AF5C, 0x26B08C], [0x26AFA8, 0x26B0D4], [0x26AFF4, 0x26B15C], [0x26B040, 0x26B1A4]],
             cells={0x26B08C: 4, 0x26B0D4: 4, 0x26B15C: 4, 0x26B1A4: 4, 0x26B0B0: 8, 0x26B180: 8, 0x26B1C8: 8}),
        # lower: Force | Target, Base | Goal, Command | ETA with the right column at 414 (JP); Rank (13 cells:
        # "Supreme Commander" 149 px) pushes Orders to 447
        dict(x=212, y=204, rows=[[0x26B1EC, 0x26B358], [0x26B234, 0x26B3A0], [None, None], [0x26B2C4, 0x26B3F4]],
             uniform=False,
             cells={0x26B1EC: 4, 0x26B234: 4, 0x26B2C4: 6, 0x26B210: 10, 0x26B258: 10, 0x26B2EC: 5,
                    0x26B358: 4, 0x26B3A0: 4, 0x26B3F4: 4, 0x26B37C: 10, 0x26B3C4: 10}),
        dict(x=212, y=272, rows=[[0x26B27C, 0x26B310]], uniform=False,
             cells={0x26B27C: 4, 0x26B2A0: 13, 0x26B310: 4, 0x26B334: 7}),
    ],
    0x26B480: [   # officer Info dialog (X on an officer in a list; tabs = views of the lower block, VIEWS)
        dict(x=140, y=60, rows=[[('pic', 0x26B564, 100)]]),
        # top: Force / District / Base / Location (5-cell labels, 10-cell values) | Service / Status / Stipend / LOY
        dict(x=244, y=60, rows=[[0x26B5A8, 0x26B6C8], [0x26B5F0, 0x26B714], [0x26B638, 0x26B75C], [0x26B680, 0x26B7E4]],
             cells={0x26B5A8: 5, 0x26B5F0: 5, 0x26B638: 5, 0x26B680: 5,
                    0x26B5CC: 10, 0x26B614: 10, 0x26B65C: 10, 0x26B6A4: 10,
                    0x26B6C8: 4, 0x26B714: 4, 0x26B75C: 4, 0x26B7E4: 4,
                    0x26B6F0: 6, 0x26B738: 6, 0x26B78C: 6, 0x26B7C0: 6, 0x26B814: 6, 0x26B848: 6}),
        # Rank view: Rank (13 cells) / Command / Deployment / Tactics | Orders / Target / Goal / ETA
        dict(x=140, y=204, rows=[[0x26BDCC, 0x26BEF0], [0x26BE14, 0x26BF38], [0x26BE60, 0x26BF80], [0x26BEA8, 0x26BFC8]],
             cells={0x26BDF0: 13, 0x26BE3C: 5, 0x26BF14: 7, 0x26BF5C: 10, 0x26BFA4: 10},
             # ETA icon + days: label + 80 / + 168 (pitch of the list version; JP here + 80 / + 190)
             at={0x26BFEC: (488, None, None), 0x26C02C: (576, None, None)}),
        # Personal view: Gender / Personality / Parent (10 cells) | Age / Health (7 cells)
        dict(x=140, y=204, rows=[[0x26C064, 0x26C13C], [0x26C0AC, 0x26C1C4], [0x26C0F4]],
             cells={0x26C088: 10, 0x26C0D0: 10, 0x26C118: 10, 0x26C1E8: 7},
             at={0x26C160: (455, None, None), 0x26C1A0: (466, None, None)}),   # Age icon + number
    ],
}

# Raw immediates {addiu vaddr: (old, new)} outside the parsed straight-line code: the item mastery grid
# 0x237F30 (list mode = branch a2 == 2) draws pill text controls (60 px wide, 0x23662C) at frame x + 6 + 64 k
# (frame picture now at 362, JP 340). Screenshots are scaled ~0.93 horizontally: measure in game units.
# The controls get 62 px ("Horsebow" / "Schemes" / "Protect" overflowed 60); 0x2365B0 is used by this grid only.
# Exp row (0x2363E0, 4 short stat names) keeps the 64 px pitch; the 3 x 3 mastery grid (0x2365B0, "Horsebow"
# 71 px) at a 76 px pitch (ends 592 inside the frame); control width see the dialog mode below.
# Dialog mode of 0x237F30: see GRID_STUB below.
_FRAME = 362
RAW = {va: (old, _FRAME + 6 + 64 * k) for k, va, old in
       ((0, 0x237F70, 0x15A), (1, 0x237FCC, 0x19A), (2, 0x238028, 0x1DA), (3, 0x238084, 0x21A))}
RAW.update({va: (old, _FRAME + 6 + 76 * k) for k, sites, old in
            ((0, (0x2380E0, 0x2381F4, 0x238308), 0x15A), (1, (0x23813C, 0x238250, 0x238364), 0x19A),
             (2, (0x238198, 0x2382AC, 0x2383C0), 0x1DA)) for va in sites})
# Dialog mode (Effect view of the item Info dialog, 5 columns, JP 270 + 64 k). The text is clipped to the control
# (centred: "orsebo"), so the control width (0x23662C, 60) comes from a stub (GRID_STUB): 74 px for "Horsebow" (71
# px, label index 2) and "Schemes" (63, index 7), 62 for the rest. Index 2 / 7 share a column in this mode:
# x 266 / 331 / 396 / 473 / 537 (ends 599, frame ~597). List mode: Horsebow col 2 (520 + 74 = 594).
_GX = (266, 331, 396, 473, 537)
RAW.update({va: (old, _GX[k]) for k, sites, old in
            ((0, (0x2380F4, 0x2382C0), 0x10E), (1, (0x238150, 0x23831C), 0x14E), (2, (0x2381AC, 0x238378), 0x18E),
             (3, (0x238208, 0x2383D4), 0x1CE), (4, (0x238264,), 0x20E)) for va in sites})
GRID_SITE, GRID_WORD = 0x23662C, 0x24050000 | 0x3C      # addiu a1, $zero, 60 (s4 = label index)
GRID_STUB = [('addiu', 'a1', 'zero', 62), ('addiu', 'at', 'zero', 2), ('beq', 's4', 'at', 'wide'),
             ('addiu', 'at', 'zero', 7), ('bne', 's4', 'at', 'done'), ('nop',),
             'wide:', ('addiu', 'a1', 'zero', 74), 'done:', ('jr', 'ra'), ('nop',)]
# Formation pill of manuals (0x236790, used by 0x236E10 only): text control 60 -> 80 px (widest "Main Camp"
# 76); the frame 0x2369A0 of 0x236E10 spanned value + pill (cells*11 + 0x4C) -> value box only (+ 8), the pill
# now sits on its own (list: Effect row; dialog: after the value).
RAW[0x2367FC] = (0x3C, 80)
RAW[0x236E68] = (0x4C, 8)

# Map tabs (prop 255) of the city / area list 0x219DC0 and the force list 0x21CA00: two rows of sub-label
# (0x236170, cells*11+16) + value string (0x236310, cells*11+8) groups, two modes chosen by vfunc 0x1B8: list
# mode B (rows y 269 / 309, base x 184 / 224: under the widened frozen column) and the L2 full-map mode A (rows
# y 308 / 344, base x 136, room to ~625). Positions = base register (s5 / s0, mode immediates) + offsets; the
# second half of each row is code shared by both modes -> one relative layout that fits mode B from the frozen
# column end (city 216 -> 220, force 238 -> 242) to <= 625 (JP's own right end). Gaps: sub -> value 2, value -> sub 4.
_MAP = [  # (vaddr, old, new)
    # city / area 0x219DC0. Row 1, mode A: City | Force, mode B: Province | District; shared: Serving
    (0x21A1F4, 0xC8, 198), (0x21A210, 4, 8), (0x21A230, 0x104, 298), (0x21A284, 0x144, 360), (0x21A2A0, 8, 9),
    (0x21A2A8, 0x124, 335),
    (0x21A2B4, 0xB8, 220), (0x21A32C, 0xF8, 282), (0x21A348, 8, 4), (0x21A368, 0x160, 338), (0x21A3BC, 0x1A0, 400),
    (0x21A3D8, 8, 9), (0x21A3DC, 0x150, 291),
    (0x21A460, 0x40, 62),
    # row 2, mode A: Province, mode B: Force; shared: CMDR | Free
    (0x21A514, 0xC8, 198), (0x21A538, 0x7C, 118),
    (0x21A544, 0xB8, 220), (0x21A580, 4, 3), (0x21A5BC, 0xF8, 271), (0x21A5D8, 8, 9), (0x21A5DC, 0xA8, 162),
    (0x21A618, 4, 3), (0x21A650, 0x40, 51), (0x21A670, 8, 9), (0x21A68C, 0xA8, 162), (0x21A6AC, 4, 2),
    (0x21A6F0, 0xE8, 202), (0x21A710, 3, 2),
    # force 0x21CA00 (base x: mode A 136 kept, mode B 0xE0 -> 242). Row 1: Force (c8 branch) or Kingdom (c6
    # branch) | Relations | City
    (0x21CEF0, 0xE0, 242),
    (0x21CF88, 0x40, 62), (0x21CFA8, 8, 10), (0x21CFB0, 0xA4, 184),
    (0x21D028, 0x40, 62), (0x21D048, 6, 10), (0x21D04C, 0x8E, 184),
    (0x21D068, 0xB, 0), (0x21D088, 4, 5), (0x21D0C0, 0x4B, 73), (0x21D0E0, 4, 3),
    (0x21D0FC, 0x8E, 118), (0x21D11C, 4, 3), (0x21D160, 0xCE, 169), (0x21D180, 3, 2),
    # row 2: Title (court titles up to 137 px: c11 clips only "Household General") | Repute | Serving
    (0x21D1A8, 0xE0, 242), (0x21D1E8, 4, 3),
    (0x21D234, 0x40, 51), (0x21D254, 8, 11), (0x21D25C, 0xA4, 184),
    (0x21D260, 0x40, 51), (0x21D280, 6, 11), (0x21D284, 0x8E, 184),
    (0x21D2A0, 0xB, 0), (0x21D2C0, 4, 3), (0x21D348, 0x4B, 51), (0x21D368, 4, 3),
    (0x21D384, 0x8E, 94), (0x21D3E8, 0xCE, 156),
]
# Officer Info dialog tactic grids (Tactic 1-3 views of 0x26B480): per row a frame box 0x236B00 (width 0x148 at
# 0x236B48) from x 216, the level number, then 3-4 tactic names drawn by 0x26C8C0(this, first, x 0x118, y, n) at a
# 64 px pitch (0x26C940) in 60 px text controls (0x2366A0, 0x236724; both helpers are used by this grid only).
# Widest name "Arrowstorm" 83 px -> names from 268, pitch 85, controls 84 (ends 607), frame 396 (216..612).
_MAP += [(0x236724, 0x3C, 84), (0x26C940, 0x40, 85), (0x236B48, 0x148, 396)]
_MAP += [(va, 0x118, 268) for va in (0x26C2A4, 0x26C31C, 0x26C394, 0x26C45C, 0x26C4D4, 0x26C54C, 0x26C614,
                                      0x26C68C, 0x26C704)]
# Formation panel Effect / Info boxes (0x2369A0 width) and their text (0x241BE0 wrap cells, 0x236A40 width cells)
_MAP += [(0x23880C, 0x168, 322), (0x2388A4, 0x168, 322)]
_MAP += [(va, 0x20, 28) for va in (0x238830, 0x2388C8, 0x23885C, 0x2388F4)]
for _va, _old, _new in _MAP:
    assert _va not in RAW
    RAW[_va] = (_old, _new)

if __name__ == '__main__':
    elf = open(os.path.join(ROOT, 'extract/jp/SLPM_656.73'), 'rb').read()
    funcs = [int(a, 16) for a in sys.argv[2:]] or None
    report(elf, funcs)
