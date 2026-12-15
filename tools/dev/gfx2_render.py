#!/usr/bin/env python3
"""Render the redraw targets with the dimensions / CLUTs / sprite rectangles taken from the JP ELF code (see notes/survey/gfx2.md).
-> notes/survey/gfx2/*.png.  usage: gfx2_render.py [target ...]  (tri mapgrp system title start1 icons; default all)"""
import sys, os, struct, glob
sys.path.insert(0, os.path.dirname(__file__))
import gfx_s9lz as lz
from PIL import Image
OUT = 'notes/survey/gfx2'
ELF = open('extract/jp/SLPM_656.73', 'rb').read()
def W(va, n=1):
    r = struct.unpack_from('<%dI' % n, ELF, va - 0xFFF80)
    return r[0] if n == 1 else list(r)
def member(name, which='jp'):
    return open('extract/%s/pk/%s.S9' % (which, name), 'rb').read()
def clut(raw, i=0):
    """256 RGBA entries of CLUT i in a block of n x 0x400 bytes; CSM1 order undone; alpha 0x80 -> 255."""
    b = raw[i * 0x400:(i + 1) * 0x400]
    e = [tuple(b[4 * k:4 * k + 4]) for k in range(256)]
    out = []
    for k in range(256):
        s = k
        if (k & 0x18) == 0x08: s = k + 8
        elif (k & 0x18) == 0x10: s = k - 8
        r, g, bl, a = e[s]
        out.append((r, g, bl, min(255, a * 2)))
    return out
def img8(pix, w, h, pal):
    im = Image.new('RGBA', (w, h)); im.putdata([pal[p] for p in pix[:w * h]]); return im
def img4(pix, w, h, pal16):
    px = []
    for b in pix[:w * h // 2]: px.append(pal16[b & 15]); px.append(pal16[b >> 4])
    im = Image.new('RGBA', (w, h)); im.putdata(px); return im
def on(bg, im, xy=(0, 0)):
    bg.alpha_composite(im, xy)
def banner(page):
    """256x256 page -> 512x128 banner: sprite (0,0,256,128) = left half, (0,128,256,256) = right half (0x287850)."""
    out = Image.new('RGBA', (512, 128)); out.paste(page.crop((0, 0, 256, 128)), (0, 0)); out.paste(page.crop((0, 128, 256, 256)), (256, 0)); return out
BG = (40, 60, 90, 255)
# G_MAPGRP groups: starts 0x3F7600 (17), sub tables as used by 0x1D9AE0
MG_START = W(0x3F7600, 17)
def mapgrp():
    d = member('G_MAPGRP')
    g1 = [MG_START[1] + o for o in W(0x3F7650, 4)]
    c8 = d[MG_START[8]:MG_START[8] + 0x800]
    sheet = Image.new('RGBA', (512, 4 * 132), BG)
    for i, o in enumerate(g1):
        pix, _ = lz.decode(d, o)
        b = banner(img8(pix, 256, 256, clut(c8, i & 1)))
        b.save('%s/mapgrp_phase%d_layer%d.png' % (OUT, i // 2, i & 1)); on(sheet, b, (0, i * 132))
    sheet.save(OUT + '/mapgrp_phase.png')
    return d
def tri():
    d = member('G_MAPGRP'); c16 = d[MG_START[16]:MG_START[16] + 0x1000]
    ft = __import__('filetable').table('jp')[0]
    files = [r[1] for r in ft[0x20:0x42]]
    sheet = Image.new('RGBA', (2 * 512 + 8, 34 * 132), BG)
    for i, name in enumerate(files):
        p = 'extract/jp' + name.replace('\\', '/').split(';')[0]
        f = open(p, 'rb').read()
        size, ptr = W(0x4066C0 + 8 * i, 2); offs = W(ptr, 2)
        for s0 in (0, 1):
            pix, used = lz.decode(f, offs[s0])
            assert len(pix) == 0x10000
            slot = (0x42 if i < 2 else 0x40) + s0          # CLUT slot (0x287850); slots 0x40.. = G_MAPGRP group 16
            b = banner(img8(pix, 256, 256, clut(c16, slot - 0x40)))
            b.save('%s/tri/%02d_%s_%d.png' % (OUT, i, os.path.basename(p)[:-3], s0)); on(sheet, b, (s0 * 520, i * 132))
    sheet.save(OUT + '/tri_all.png')
    sheet.resize((sheet.width // 2, sheet.height // 2)).save(OUT + '/tri_all_half.png')
def system():
    for which, base, nclut in (('jp', 0x42000, 72), ('us', 0x40000, 64)):
        d = member('G_SYSTEM', which)
        pix = d[base + 12 * 0x10000: base + 13 * 0x10000]
        if which == 'jp': ci = (0x9A - 0x75, 0x9B - 0x75); jpc = [d[c * 0x400:(c + 1) * 0x400] for c in ci]
        else:
            ci = tuple(next((k for k in range(nclut) if d[k * 0x400:(k + 1) * 0x400] == c), -1) for c in jpc)
            print('US CLUT index with the same bytes as JP 37/38:', ci)
            if ci[0] < 0: ci = (37 - 8, 38 - 8)
        for k, c in enumerate(ci):
            im = img8(pix, 256, 256, clut(d, c)); bg = Image.new('RGBA', (256, 256), BG); on(bg, im)
            bg.save('%s/system_p12_%s_clut%d.png' % (OUT, which, c))
            bg.crop((0, 0, 200, 106)).resize((800, 424), Image.NEAREST).save('%s/system_diamond_%s_%d_x4.png' % (OUT, which, k))
def title():
    d = member('G_TITLE'); t = W(0x4611D0, 10)
    cl, _ = lz.decode(d, t[9])
    pix, _ = lz.decode(d, t[0])
    bg = Image.new('RGBA', (1024, 512), BG); on(bg, img8(pix, 1024, 512, clut(cl, 0))); bg.save(OUT + '/title_tex6_clut0.png')
    bg = Image.new('RGBA', (1024, 512), BG); on(bg, img8(pix, 1024, 512, clut(cl, 2))); bg.crop((640, 0, 912, 160)).save(OUT + '/title_press_start_clut2.png')
    sheet = Image.new('RGBA', (4 * 512, 2 * 512), BG)
    for i in range(8):
        pix, _ = lz.decode(d, t[1 + i])
        for pg in range(4):   # 4 pages of 256x256 (0x252330 n = 4), shown here as 2x2
            on(sheet, img8(pix[pg * 0x10000:(pg + 1) * 0x10000], 256, 256, clut(cl, 1)), ((i % 4) * 512 + (pg % 2) * 256, (i // 4) * 512 + (pg // 2) * 256))
    sheet.save(OUT + '/title_glint_clut1.png')
def start1():
    d = member('G_START1'); t = W(0x460DE0, 6)
    cl = d[t[3]:t[5]]
    pix = d[t[0]:t[0] + 0x80000]
    bg = Image.new('RGBA', (1024, 512), BG); on(bg, img8(pix, 1024, 512, clut(cl, 0x11))); bg.save(OUT + '/start1_tex6_clut11.png')
    out = Image.new('RGBA', (272, 288), BG)
    for (x0, y0, x1, y1, c) in ((752, 0, 1024, 56, 0x11), (752, 56, 1024, 112, 0x11), (752, 112, 968, 148, 0xC), (752, 148, 968, 184, 0xC), (752, 184, 848, 284, 0x1D), (848, 184, 944, 214, 0x1D), (848, 214, 944, 244, 0x1D)):
        on(out, img8(pix, 1024, 512, clut(cl, c)).crop((x0, y0, x1, y1)), (x0 - 752, y0))
    out.resize((544, 576), Image.NEAREST).save(OUT + '/start1_logo_sprites_x2.png')
def icons():
    d = member('G_SYSTEM'); pix = d[0x12000:0x22000]
    pal = clut(d, 0xB2 - 0x75)
    sub = lambda n: pal[n * 16:n * 16 + 16]
    bg = Image.new('RGBA', (512, 256), BG); on(bg, img4(pix, 512, 256, sub(0))); bg.resize((1024, 512), Image.NEAREST).save(OUT + '/system_tex1_4bpp_sub0_x2.png')
    tab = W(0x458E20, 48)
    recs = {}
    for i in range(761):
        r = W(0x419790 + 0x30 * i, 12); recs.setdefault(r[0], r)
    sheet = Image.new('RGBA', (16 * 52, 3 * 52), BG)
    for k, sid in enumerate(tab):
        if sid == 0xFFFFFFFF: continue
        r = recs[sid]; n = (r[8] >> 16) & 0xFF
        im = img4(pix, 512, 256, sub(n)).crop((r[4], r[5], r[6], r[7])).resize((48, 48), Image.NEAREST)
        on(sheet, im, ((k % 16) * 52 + 2, (k // 16) * 52 + 2))
    sheet.save(OUT + '/icons_f0b0.png')
if __name__ == '__main__':
    os.makedirs(OUT + '/tri', exist_ok=True)
    todo = sys.argv[1:] or ['tri', 'mapgrp', 'system', 'title', 'start1', 'icons']
    for t in todo: globals()[t]()
