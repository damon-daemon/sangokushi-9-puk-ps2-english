"""Dump the half-width font section of F_FONT.S9 (256 glyphs, 12x24 4bpp, 0x90 bytes each, after the SJIS code list)
and the first full-width glyphs to PNG (x2), + print the US width tables from SLUS_208.79.
usage: elf_font_dump.py  -> notes/survey/elf/font_half_{jp,us}.png, font_full_{jp,us}_head.png"""
import struct, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, ROOT
def sheet(data, n, w, h, per_row=16, scale=2, low_first=True):
    bpr = w // 2; rows = (n + per_row - 1) // per_row
    im = Image.new('L', (per_row * (w + 1), rows * (h + 1)), 64)
    for i in range(n):
        g = data[i * bpr * h:(i + 1) * bpr * h]
        for y in range(h):
            for x in range(w):
                b = g[y * bpr + x // 2]; v = (b & 15) if (x & 1) == 0 else (b >> 4)
                if not low_first: v = (b >> 4) if (x & 1) == 0 else (b & 15)
                im.putpixel((i % per_row * (w + 1) + x, i // per_row * (h + 1) + y), v * 17)
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)
for reg in ('jp', 'us'):
    d = open(os.path.join(ROOT, 'extract', reg, 'pk', 'F_FONT.S9'), 'rb').read()
    n, = struct.unpack_from('<I', d); half = 4 + 2 * n; full = half + 0x9000
    if reg == 'jp': print(reg, 'glyphs', n, 'half-width at 0x%x' % half, 'full-width at 0x%x' % full, 'end 0x%x' % (full + n * 0x120), 'file 0x%x' % len(d))
    if reg == 'us':   # US layout (offsets from the table at ELF 0x3F9780): 0x20 font0 99 x 16x24, 0x4A60 full-width, 0x5480 font1 99 x 12x12, 0x7060 font2 99 x 12x24
        sheet(d[0x20:0x4A60], 99, 16, 24).save(os.path.join(ROOT, 'notes/survey/elf/font_us_0_16x24.png'))
        sheet(d[0x5480:0x7060], 99, 12, 12).save(os.path.join(ROOT, 'notes/survey/elf/font_us_1_12x12.png'))
        sheet(d[0x7060:0x7060 + 99 * 0x90], 99, 12, 24).save(os.path.join(ROOT, 'notes/survey/elf/font_us_2_12x24.png'))
        sheet(d[0x4A60:0x5480], 9, 24, 24).save(os.path.join(ROOT, 'notes/survey/elf/font_full_us.png'))
        continue
    sheet(d[half:full], 256, 12, 24).save(os.path.join(ROOT, 'notes/survey/elf/font_half_%s.png' % reg))
    m = min(n, 64)
    sheet(d[full:full + m * 0x120], m, 24, 24).save(os.path.join(ROOT, 'notes/survey/elf/font_full_%s_head.png' % reg))
    # measured ink width of half-width glyphs 0x20..0x7e
    ws = []
    for c in range(0x20, 0x7f):
        g = d[half + c * 0x90: half + (c + 1) * 0x90]; mx = 0
        for y in range(24):
            for x in range(12):
                b = g[y * 6 + x // 2]; v = (b & 15) if (x & 1) == 0 else (b >> 4)
                if v and x + 1 > mx: mx = x + 1
        ws.append(mx)
    print(' ink right edge 0x20..0x7e:', ''.join('%x' % w for w in ws))
us = Img('us')
for f in range(3):
    t = [us.word(0x3D4A70 + f * 0x180 + 4 * i) for i in range(96)]
    print('US font %d widths 0x20..0x7f:' % f, ' '.join(map(str, t)))
print('US space width[4]', [us.word(0x3D4A60 + 4 * i) for i in range(4)], 'extra spacing[4]', [us.word(0x3D4A50 + 4 * i) for i in range(4)])
