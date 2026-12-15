"""Texture redraws (phase 4). Lettering = the stroke glyphs of tools/latinfont.py (original drawings)
at any size; colours are quantised to the game's own CLUTs (they stay untouched).

Banners (notes/survey/gfx2.md 3.1 / 3.2): a 512x128 banner is one 256x256 8bpp page (left half on top,
right half below), LZ-packed (tools/s9lz.py), two versions per banner:
  chunk 0 = zoom-in animation picture (opaque CLUT: text on black / on index 0 = transparent),
  chunk 1 = final picture (CLUT with an alpha ramp: soft glow + drop shadow).
  - GR_TRI1/2: 34 files (records 0x20-0x41): STAGE CLEAR, TIME UP, 32 PUK stage titles. File = chunk 0
    at 0, chunk 1 at the next multiple of 16. Size word 0x4066C0 + 8i, chunk-1 offset 0x4926B4 + 8i,
    record (moved by build.py when it grows). CLUTs = G_MAPGRP group 16 (0/1 titles, 2/3 clear / time up).
  - G_MAPGRP group 1 (4 chunks, sub-table 0x3F7650): Strategy Phase / Action Phase, CLUTs group 8 0/1.
    Must stay inside 0x847F0..0x939E0 (G_MAPGRP <= 0x16F000).
Ability diamond (gfx2.md 3.3): G_SYSTEM raw page at 0x102000 (sprites 0x420 / 0x421, CLUT 37 / grey 38):
the JP picture is kept, the four kanji labels are covered with nearby background and redrawn (LDR WAR POL INT).
Text: tl/gfx.txt `key<TAB>English` overrides; defaults: stage titles = the scenario titles in tl/msg
(ids 72, 74 .. 134), the rest below; diamond.ldr / war / pol / int. `\\n` forces a line break.

usage: gfx.py banners [out.png]     preview sheet of every banner (chunk 1 over a map colour, chunk 0)
       gfx.py diamond [out.png]     ability diamond preview (CLUT 37 and grey 38)
       gfx.py banner TEXT [style]   one banner -> build/gfx/banner.png
"""
import os, struct, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import latinfont, s9lz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TL = os.path.join(ROOT, 'tl', 'gfx.txt')
VBASE, FOFF = 0x100000, 0x80
SS = 4

def off(va):
    return va - VBASE + FOFF

def words(elf, va, n):
    return list(struct.unpack_from('<%dI' % n, elf, off(va)))

# ---------------------------------------------------------------- CLUTs

def clut(raw, i=0):
    """256 RGBA entries of CLUT i in a block of n x 0x400 bytes; CSM1 order undone; alpha 0x80 -> 255."""
    b = raw[i * 0x400:(i + 1) * 0x400]
    out = []
    for k in range(256):
        s = k + 8 if (k & 0x18) == 0x08 else k - 8 if (k & 0x18) == 0x10 else k
        r, g, bl, a = b[4 * s:4 * s + 4]
        out.append((r, g, bl, min(255, a * 2)))
    return out

class Quant:
    """Nearest palette entry in premultiplied RGBA (alpha weighted), cached."""
    def __init__(self, pal, allowed=None, opaque_bg=None):
        self.pal = pal
        self.idx = [i for i in (allowed if allowed is not None else range(256))]
        self.pm = [self._pm(pal[i]) for i in self.idx]
        self.cache = {}
    @staticmethod
    def _pm(c):
        r, g, b, a = c
        return (r * a / 255, g * a / 255, b * a / 255, a)
    def __call__(self, c):
        q = (c[0] >> 2, c[1] >> 2, c[2] >> 2, c[3] >> 2)
        hit = self.cache.get(q)
        if hit is None:
            p = self._pm((q[0] * 4 + 2, q[1] * 4 + 2, q[2] * 4 + 2, min(255, q[3] * 4 + 2) if q[3] else 0))
            best, bd = 0, 1e18
            for i, e in zip(self.idx, self.pm):
                d = (p[0] - e[0]) ** 2 + (p[1] - e[1]) ** 2 + (p[2] - e[2]) ** 2 + 1.5 * (p[3] - e[3]) ** 2
                if d < bd:
                    best, bd = i, d
            hit = self.cache[q] = best
        return hit

def to_page(im, quant):
    """512x128 RGBA -> 256x256 8bpp page bytes (left half rows 0-127, right half rows 128-255)."""
    page = bytearray(0x10000)
    px = im.load()
    for y in range(128):
        for x in range(512):
            v = quant(px[x, y])
            if x < 256:
                page[y * 256 + x] = v
            else:
                page[(y + 128) * 256 + x - 256] = v
    return bytes(page)

def from_page(pix, pal):
    im = Image.new('RGBA', (256, 256))
    im.putdata([pal[p] for p in pix[:0x10000]])
    out = Image.new('RGBA', (512, 128))
    out.paste(im.crop((0, 0, 256, 128)), (0, 0))
    out.paste(im.crop((0, 128, 256, 256)), (256, 0))
    return out

# ---------------------------------------------------------------- lettering

def text_masks(text, cap, widths, condense=1.0, spacing=None):
    """Coverage images (PIL 'L', SS x final size) of one line drawn with each stroke width in widths
    (px): wider strokes give the outline layers. -> (images, (w, h) final scale, baseline y)."""
    stroke = widths[0]
    s = (cap - stroke) / latinfont.C
    spacing = stroke * 0.45 if spacing is None else spacing
    pad = max(widths) / 2 + 1
    xs, x = [], pad
    for c in text:
        w, _ = latinfont.GLYPHS[c]
        xs.append(x)
        x += (w * s * condense + stroke + spacing) if c != ' ' else cap * 0.34
    width = x - spacing + pad
    height = cap + stroke + 2 * pad + 3 * s
    base = pad + cap - stroke / 2
    out = []
    for sw in widths:
        im = Image.new('L', (int(width * SS) + 1, int(height * SS) + 1), 0)
        dr = ImageDraw.Draw(im)
        r = sw * SS / 2
        for c, x0 in zip(text, xs):
            for st in latinfont.GLYPHS[c][1]:
                pts = [((x0 + stroke / 2 + px * s * condense) * SS, (base - py * s) * SS) for px, py in st]
                for a, b in zip(pts, pts[1:]):
                    dr.line([a, b], fill=255, width=max(1, round(sw * SS)))
                for px, py in pts:
                    dr.ellipse((px - r, py - r, px + r, py + r), fill=255)
        out.append(im)
    return out, (width, height), base

# Banner styles. layers bottom-up: (extra stroke px over the core, blur px, RGBA, (dx, dy) offset, gradient
# bottom colour or None); the core is the last layer with extra 0. bg = background RGBA of chunk 0 (the
# animation picture) or None (transparent). Colours are only targets: quantise() snaps to the CLUT.
STYLES = {
    'title': dict(cap=44.0, stroke=7.0, shadow=True,
                  glow=(60, 62, 215, 255), core=(240, 240, 244, 255), core2=(205, 205, 222, 255)),
    'clear': dict(cap=46.0, stroke=7.5, shadow=True,
                  glow=(225, 165, 20, 255), core=(250, 246, 235, 255), core2=(225, 215, 190, 255)),
    'timeup': dict(cap=46.0, stroke=7.5, shadow=True,
                   glow=(60, 60, 60, 255), core=(225, 225, 225, 255), core2=(175, 175, 175, 255)),
    'phase': dict(cap=46.0, stroke=7.5, shadow=True,
                  glow=(150, 70, 10, 255), core=(250, 244, 240, 255), core2=(236, 226, 220, 255)),
}
ROOM = (472, 112)                      # usable part of the 512x128 banner (JP ink up to x 46..479)

def layout(text, st):
    """-> [(masks, size, base)], stroke widths, cap, pitch: the biggest fit of one line or two."""
    def render(lines, cap, condense):
        k = cap / st['cap']
        core = st['stroke'] * k ** 0.6
        ws = [core, core + 3 * k ** 0.6, core + 8 * k ** 0.6]
        rend = [text_masks(t, cap, ws, condense, spacing=core * 0.55) for t in lines]
        pad = max(ws) / 2 + 1
        ink = max(r[1][0] for r in rend) - 2 * pad + ws[1]
        pitch = cap * 1.42 + ws[1]
        return rend, ws, ink, cap + ws[1] + pitch * (len(lines) - 1), pitch
    def fit(lines, cap):
        condense = 1.0
        while True:
            r = render(lines, cap, condense)
            if (r[2] <= ROOM[0] and r[3] <= ROOM[1]) or cap < 10:
                return r + (cap,)
            if condense > 0.8 and r[2] > ROOM[0]:
                condense *= 0.97
            else:
                cap *= 0.97
    opts = [text.split('\\n')]
    if len(opts[0]) == 1 and ' ' in text:
        sp = [i for i, c in enumerate(text) if c == ' ']
        i = min(sp, key=lambda i: abs(len(text) - 2 * i))
        opts.append([text[:i], text[i + 1:]])
    best = None
    for o in opts:
        r = fit(o, st['cap'] * (0.78 if len(o) > 1 else 1))
        score = r[5] * (0.9 if len(o) > 1 else 1)        # two lines only when clearly bigger
        if best is None or score > best[0]:
            best = (score, r)
    return best[1]

def banner_images(text, style):
    """-> (chunk 0 RGBA, chunk 1 RGBA), 512x128 each."""
    st = STYLES[style]
    rend, ws, ink, ink_h, pitch, cap = layout(text, st)
    W, H = 512, 128
    pad = max(ws) / 2 + 1
    top = (H - ink_h) / 2 - pad + ws[1] / 2 - ws[0] / 2
    k = cap / st['cap']
    def mask(li, dx=0, dy=0):
        big = Image.new('L', (W, H), 0)
        for n, (masks, (w, h), base) in enumerate(rend):
            m = masks[li].resize((int(w) + 1, int(h) + 1), Image.BOX)
            x = round((W - w) / 2 + dx)
            y = round(top + pitch * n + dy)
            t = Image.new('L', (W, H), 0)
            t.paste(m, (x, y))
            big = ImageChops.lighter(big, t)
        return big
    core, edge, outer = mask(0), mask(1), mask(2)
    def fill(colour, a, grad=None):
        col = Image.new('RGBA', (W, H), colour)
        if grad:
            g = Image.new('RGBA', (1, H))
            for y in range(H):
                yy = (y - top - pad) % pitch if len(rend) > 1 and y > top + pad + pitch * 0.8 else y - top - pad
                f = min(1, max(0, yy / cap))
                g.putpixel((0, y), tuple(round(p + (q - p) * f) for p, q in zip(colour, grad)))
            col = g.resize((W, H), Image.NEAREST)
        col.putalpha(ImageChops.multiply(a, col.getchannel('A')))
        return col
    glowb = edge.filter(ImageFilter.GaussianBlur(0.7 * k ** 0.5))
    halo = outer.filter(ImageFilter.GaussianBlur(3.0 * k ** 0.5))
    # chunk 1: drop shadow, glow edge, core
    one = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if st['shadow']:
        sh = mask(2, 4 * k, 5 * k).filter(ImageFilter.GaussianBlur(4.0 * k ** 0.5))
        one.alpha_composite(fill((0, 0, 0, 255), sh.point(lambda v: v * 200 // 255)))
    one.alpha_composite(fill(st['glow'][:3] + (80,), halo))
    one.alpha_composite(fill(st['glow'], glowb))
    one.alpha_composite(fill(st['core'], core, st['core2']))
    # chunk 0: brighter glow on black
    zero = Image.new('RGBA', (W, H), (0, 0, 0, 255) if style != 'phase' else (0, 0, 0, 0))
    zero.alpha_composite(fill(st['glow'][:3] + (150,), halo))
    zero.alpha_composite(fill(st['glow'], glowb))
    zero.alpha_composite(fill(st['core'], core, st['core2']))
    return zero, one

# ---------------------------------------------------------------- texts

TRI_FILES = (['GR_TRI1/G_PHCLER.S9', 'GR_TRI1/G_PHTIME.S9']
             + ['GR_TRI1/G_PHGI%02d.S9' % i for i in range(1, 9)] + ['GR_TRI1/G_PHGO%02d.S9' % i for i in range(1, 9)]
             + ['GR_TRI2/G_PHSH%02d.S9' % i for i in range(1, 9)] + ['GR_TRI2/G_PHRY%02d.S9' % i for i in range(1, 5)]
             + ['GR_TRI2/G_PHBA%02d.S9' % i for i in range(1, 5)])
TRI_SIZES = 0x4066C0                   # 34 x {u32 read size, u32 ptr -> {chunk 0 offset, chunk 1 offset}}
TITLE_IDS = list(range(72, 136, 2))    # M_MSG scenario titles of the 32 stages, in file order
DEFAULTS = {'clear': 'Stage Clear', 'timeup': 'Time Up', 'phase.0': 'Strategy Phase', 'phase.1': 'Action Phase'}
MG_GROUPS = 0x3F7600                   # 17 group start offsets of G_MAPGRP
MG_G1 = 0x3F7650                       # group 1 sub-table (4 chunk offsets)
MG_G1_END = 0x939E0                    # = group 2 start
MG_LIMIT = 0x16F000

def load_tl(path=TL):
    out = {}
    if os.path.exists(path):
        for l in open(path, encoding='utf-8'):
            if '\t' in l and not l.startswith('#'):
                k, v = l.rstrip('\n').split('\t', 1)
                out[k] = v
    return out

def texts():
    """{key: English}: 'clear', 'timeup', 'tri.0'..'tri.31', 'phase.0', 'phase.1'."""
    import json, tl
    out = dict(DEFAULTS)
    tls = tl.expand('msg', tl.load_tl('msg'))
    jp = {r['id']: r['jp'] for r in json.load(open(os.path.join(ROOT, 'script/msg/M_MSG.json'), encoding='utf-8'))}
    en = {i: t for (i, u), t in tls.items() if u == 0 and t not in ('=', '<empty>', '')}
    for n, i in enumerate(TITLE_IDS):
        t = en.get(i) or next((en[j] for j in TITLE_IDS if jp[j] == jp[i] and j in en), None)
        if t:
            out['tri.%d' % n] = t
    out.update(load_tl())
    return out

def tri_jobs(tx):
    """[(file name, text, style, CLUT index pair in G_MAPGRP group 16)]"""
    jobs = [(TRI_FILES[0], tx['clear'], 'clear', (2, 3)), (TRI_FILES[1], tx['timeup'], 'timeup', (2, 3))]
    for n in range(32):
        if 'tri.%d' % n in tx:
            jobs.append((TRI_FILES[2 + n], tx['tri.%d' % n], 'title', (0, 1)))
    return jobs

CACHE = os.path.join(ROOT, 'build', 'gfx', 'cache')

def _code_hash():
    import hashlib
    h = hashlib.sha1()
    for m in ('gfx.py', 'latinfont.py', 's9lz.py'):
        h.update(open(os.path.join(os.path.dirname(__file__), m), 'rb').read())
    return h.hexdigest()

def chunks(text, style, pals):
    """-> (chunk 0 bytes, chunk 1 bytes); cached in build/gfx/cache by text, style, CLUTs and code."""
    import hashlib
    key = hashlib.sha1(repr((text, style, pals, _code_hash())).encode()).hexdigest()
    path = os.path.join(CACHE, key + '.bin')
    if os.path.exists(path):
        d = open(path, 'rb').read()
        n = struct.unpack_from('<I', d)[0]
        return d[4:4 + n], d[4 + n:]
    c0, c1, _ = render_chunks(text, style, pals)
    os.makedirs(CACHE, exist_ok=True)
    open(path, 'wb').write(struct.pack('<I', len(c0)) + c0 + c1)
    return c0, c1

def render_chunks(text, style, pals):
    """-> (chunk 0 bytes, chunk 1 bytes, preview images)"""
    zero, one = banner_images(text, style)
    q0 = Quant(pals[0], allowed=[0] + list(range(1, 256)) if style == 'phase' else range(1, 256))
    q1 = Quant(pals[1])
    p0, p1 = to_page(zero, q0), to_page(one, q1)
    return s9lz.encode(p0, 0), s9lz.encode(p1, 0), (from_page(p0, pals[0]), from_page(p1, pals[1]))

def pad16(b):
    return b + bytes(-len(b) % 16)

# ---------------------------------------------------------------- build

def apply(elf, members, disc, tx=None, log=print):
    """Redraw the banners: members[name] = new bytes for GR_TRI files and G_MAPGRP; ELF size / offset
    words patched. Returns the number of banners."""
    tx = tx or texts()
    mg = bytearray(members.get('G_MAPGRP.S9') or disc.member('G_MAPGRP.S9'))
    starts = words(elf, MG_GROUPS, 17)
    g16 = mg[starts[16]:starts[16] + 0x1000]
    n = 0
    for name, text, style, (a, b) in tri_jobs(tx):
        i = TRI_FILES.index(name)
        c0, c1 = chunks(text, style, (clut(g16, a), clut(g16, b)))
        data = pad16(c0) + c1
        size = (len(data) + 0x7FF) & ~0x7FF
        ptr = words(elf, TRI_SIZES + 8 * i + 4, 1)[0]
        struct.pack_into('<I', elf, off(TRI_SIZES + 8 * i), size)
        struct.pack_into('<2I', elf, off(ptr), 0, len(pad16(c0)))
        members[name] = data + bytes(size - len(data))
        n += 1
    # phase banners: G_MAPGRP group 1, 4 chunks inside [group 1 start, group 2 start)
    g8 = mg[starts[8]:starts[8] + 0x800]
    pals = (clut(g8, 0), clut(g8, 1))
    blob, offs = b'', []
    for p in (0, 1):
        c0, c1 = chunks(tx['phase.%d' % p], 'phase', pals)
        for c in (c0, c1):
            offs.append(len(blob))
            blob += pad16(c)
    base = starts[1]
    if base + len(blob) > MG_G1_END:
        raise ValueError('phase banners: %d bytes, room %d' % (len(blob), MG_G1_END - base))
    mg[base:base + len(blob)] = blob
    struct.pack_into('<4I', elf, off(MG_G1), *offs)
    assert len(mg) <= MG_LIMIT
    members['G_MAPGRP.S9'] = bytes(mg)
    log('banners: %d GR_TRI files, 2 phase banners (%d of %d bytes)' % (n, len(blob), MG_G1_END - base))
    apply_diamond(members, disc, tx, log)
    return n + 3

# ---------------------------------------------------------------- ability diamond (G_SYSTEM #15)

SYS_PAGE = 0x102000                    # raw 256x256 8bpp page; sprites 0x420 / 0x421 = (0,0)-(200,106)
SYS_CLUT = 37                          # CLUT 38 = grey variant, same index layout
# label: (JP ink box x0, x1, y0, y1, background source offset dx, dy, colour, colour bottom)
DIAMOND = {
    'ldr': ((117, 149, 10, 25), (-40, 0), (232, 220, 72), (176, 168, 56)),
    'war': ((77, 106, 47, 61), (0, -25), (224, 104, 72), (176, 80, 60)),
    'pol': ((164, 194, 47, 61), (0, -25), (96, 160, 216), (64, 116, 160)),
    'int': ((119, 147, 83, 95), (-40, 0), (120, 200, 104), (88, 150, 78)),
}
DIAMOND_TEXT = {'ldr': 'LDR', 'war': 'WAR', 'pol': 'POL', 'int': 'INT'}

def diamond_image(page, pal, tx=None):
    """-> RGBA 256x256 of the page with the four labels redrawn."""
    tx = tx or {}
    im = Image.new('RGBA', (256, 256))
    im.putdata([pal[p] for p in page])
    src = im.copy()
    for k, ((x0, x1, y0, y1), (dx, dy), col, col2) in DIAMOND.items():
        # erase: copy background from (dx, dy) away, feathered edge
        m = 3
        box = (x0 - m, y0 - m, x1 + m + 1, y1 + m + 1)
        patch = src.crop((box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy))
        mask = Image.new('L', patch.size, 0)
        ImageDraw.Draw(mask).rectangle((1, 1, patch.size[0] - 2, patch.size[1] - 2), fill=255)
        im.paste(patch, box[:2], mask.filter(ImageFilter.GaussianBlur(0.8)))
        # letters: core + dark outline, centred on the JP box
        text = tx.get('diamond.' + k, DIAMOND_TEXT[k])
        cap, core = 11.0, 2.4
        (mc, mo), (w, h), base = text_masks(text, cap, [core, core + 2.2], 1.0, spacing=1.5)
        size = (int(w) + 1, int(h) + 1)
        mc, mo = mc.resize(size, Image.BOX), mo.resize(size, Image.BOX)
        x = round((x0 + x1 + 1) / 2 - w / 2)
        y = round((y0 + y1 + 1) / 2 - (base - cap / 2))
        lay = Image.new('RGBA', size, (16, 14, 8, 255))
        lay.putalpha(mo)
        im.alpha_composite(lay, (x, y))
        g = Image.new('RGBA', (1, size[1]))
        for yy in range(size[1]):
            f = min(1, max(0, (yy - (base - cap)) / cap))
            g.putpixel((0, yy), tuple(round(p + (q - p) * f) for p, q in zip(col, col2)) + (255,))
        g = g.resize(size, Image.NEAREST)
        g.putalpha(mc)
        im.alpha_composite(g, (x, y))
    return im

def diamond_page(page, pal, tx=None):
    """-> new 256x256 page bytes: only the label areas are requantised."""
    im = diamond_image(page, pal, tx).load()
    q = Quant(pal, allowed=range(1, 256))
    out = bytearray(page)
    for (x0, x1, y0, y1), (dx, dy), _, _ in DIAMOND.values():
        for y in range(y0 - 6, y1 + 7):
            for x in range(x0 - 12, x1 + 13):
                if pal[page[y * 256 + x]] != im[x, y]:
                    out[y * 256 + x] = q(im[x, y])
    return bytes(out)

def apply_diamond(members, disc, tx, log=print):
    sy = bytearray(members.get('G_SYSTEM.S9') or disc.member('G_SYSTEM.S9'))
    page = bytes(sy[SYS_PAGE:SYS_PAGE + 0x10000])
    sy[SYS_PAGE:SYS_PAGE + 0x10000] = diamond_page(page, clut(sy, SYS_CLUT), tx)
    members['G_SYSTEM.S9'] = bytes(sy)
    log('ability diamond: 4 labels')

def diamond_preview(out):
    d = open(os.path.join(ROOT, 'extract/jp/pk/G_SYSTEM.S9'), 'rb').read()
    page = d[SYS_PAGE:SYS_PAGE + 0x10000]
    new = diamond_page(page, clut(d, SYS_CLUT), load_tl())
    sheet = Image.new('RGBA', (400, 212 * 2))
    for n, c in enumerate((SYS_CLUT, SYS_CLUT + 1)):
        im = Image.new('RGBA', (256, 256))
        im.putdata([clut(d, c)[p] for p in new])
        sheet.paste(im.crop((0, 0, 200, 106)).resize((400, 212), Image.NEAREST), (0, 212 * n))
    sheet.resize((800, 848), Image.NEAREST).save(out)
    print(out)

# ---------------------------------------------------------------- preview

def preview(out, only=None):
    elf = open(os.path.join(ROOT, 'extract/jp/SLPM_656.73'), 'rb').read()
    mg = open(os.path.join(ROOT, 'extract/jp/pk/G_MAPGRP.S9'), 'rb').read()
    starts = words(elf, MG_GROUPS, 17)
    g16 = mg[starts[16]:starts[16] + 0x1000]
    g8 = mg[starts[8]:starts[8] + 0x800]
    tx = texts()
    jobs = [(f, t, s, (clut(g16, a), clut(g16, b))) for f, t, s, (a, b) in tri_jobs(tx)]
    jobs += [('phase', tx['phase.%d' % p], 'phase', (clut(g8, 0), clut(g8, 1))) for p in (0, 1)]
    if only:
        jobs = jobs[:only]
    sheet = Image.new('RGBA', (1040, 136 * len(jobs)), (60, 80, 60, 255))
    for k, (f, t, s, pals) in enumerate(jobs):
        c0, c1, (i0, i1) = render_chunks(t, s, pals)
        sheet.alpha_composite(i1, (0, 136 * k))
        bg = Image.new('RGBA', (512, 128), (40, 60, 90, 255))
        bg.alpha_composite(i0)
        sheet.alpha_composite(bg, (528, 136 * k))
        print('%-22s %-32s %5d %5d' % (f, t, len(c0), len(c1)))
    sheet.save(out)
    print(out)

def main():
    a = sys.argv[1:]
    if a and a[0] == 'banners':
        os.makedirs(os.path.join(ROOT, 'build/gfx'), exist_ok=True)
        preview(a[1] if len(a) > 1 else os.path.join(ROOT, 'build/gfx/banners.png'),
                int(a[2]) if len(a) > 2 else None)
    elif a and a[0] == 'diamond':
        os.makedirs(os.path.join(ROOT, 'build/gfx'), exist_ok=True)
        diamond_preview(a[1] if len(a) > 1 else os.path.join(ROOT, 'build/gfx/diamond.png'))
    elif a and a[0] == 'banner':
        zero, one = banner_images(a[1], a[2] if len(a) > 2 else 'title')
        sheet = Image.new('RGBA', (512, 256), (60, 80, 60, 255))
        sheet.alpha_composite(one)
        sheet.alpha_composite(zero, (0, 128))
        os.makedirs(os.path.join(ROOT, 'build/gfx'), exist_ok=True)
        sheet.save(os.path.join(ROOT, 'build/gfx/banner.png'))
    else:
        print(__doc__)

if __name__ == '__main__':
    main()
