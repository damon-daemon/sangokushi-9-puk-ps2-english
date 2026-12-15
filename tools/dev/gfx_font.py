#!/usr/bin/env python3
"""F_FONT.S9 survey: render the JP and US fonts to PNG sheets + code coverage table.
JP: u32 n | u16 sjis[n] | 256 x 144 B half-width (12x24 4bpp, slot = byte code) | n x 288 B (24x24 4bpp)
US: u32 n | u16 sjis[n] | pad to 24 | 99 x 192 (16x24 serif, 0x20..) | 8 B | n x 288 | 99 x 72 (12x12) | 8 B | 99 x 144 (12x24)
4bpp: low nibble = left pixel, value 0..15 = coverage."""
import struct, sys, os
from PIL import Image
OUT = 'notes/survey/gfx'
def cells(d, base, n, w, h, cols=64, scale=1):
    st = w // 2
    im = Image.new('L', (cols * (w + 1) + 1, ((n + cols - 1) // cols) * (h + 1) + 1), 70)
    for i in range(n):
        g = d[base + i * st * h: base + (i + 1) * st * h]
        px = bytearray()
        for b in g: px += bytes(((b & 15) * 17, (b >> 4) * 17))
        im.paste(Image.frombytes('L', (w, h), bytes(px)), (1 + (i % cols) * (w + 1), 1 + (i // cols) * (h + 1)))
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST) if scale > 1 else im
def jp():
    d = open('extract/jp/pk/F_FONT.S9', 'rb').read()
    n = struct.unpack_from('<I', d)[0]
    codes = struct.unpack_from('<%dH' % n, d, 4)
    hw = 4 + 2 * n; fw = hw + 256 * 144
    assert fw + n * 288 <= len(d) and not any(d[fw + n * 288:])
    assert list(codes) == sorted(codes)
    cells(d, hw, 256, 12, 24, 32, 2).save(OUT + '/font_jp_half.png')
    for k in range(0, n, 1024):
        cells(d, fw + k * 288, min(1024, n - k), 24, 24, 64).save(OUT + '/font_jp_full_%d.png' % (k // 1024))
    used = [i for i in range(256) if any(d[hw + i * 144: hw + (i + 1) * 144])]
    with open(OUT + '/font_jp_codes.txt', 'w') as f:
        f.write('JP F_FONT: %d full-width glyphs, fw data at 0x%X, end 0x%X of 0x%X\n' % (n, fw, fw + n * 288, len(d)))
        f.write('half-width slots with pixels: ' + ' '.join('%02X' % i for i in used) + '\n')
        # ranges by lead byte
        rows = {}
        for c in codes: rows.setdefault(c >> 8, []).append(c)
        for hi in sorted(rows):
            cs = rows[hi]; runs = []; a = p = cs[0]
            for c in cs[1:]:
                if c != p + 1: runs.append((a, p)); a = c
                p = c
            runs.append((a, p))
            f.write('%02X: %3d  %s\n' % (hi, len(cs), ' '.join('%04X' % a if a == b else '%04X-%04X' % (a, b) for a, b in runs)))
        f.write('\nindex code char\n')
        for i, c in enumerate(codes):
            try: ch = struct.pack('>H', c).decode('cp932')
            except Exception: ch = '?'
            f.write('%d %04X %s\n' % (i, c, ch))
    return codes
def us():
    d = open('extract/us/pk/F_FONT.S9', 'rb').read()
    n = struct.unpack_from('<I', d)[0]
    print('US codes', ['%04X' % c for c in struct.unpack_from('<%dH' % n, d, 4)])
    parts = [cells(d, 24, 99, 16, 24, 32, 2), cells(d, 19040, n, 24, 24, 32, 2), cells(d, 21632, 99, 12, 12, 32, 2), cells(d, 28768, 99, 12, 24, 32, 2)]
    im = Image.new('L', (max(p.width for p in parts), sum(p.height + 4 for p in parts)), 0); y = 0
    for p in parts: im.paste(p, (0, y)); y += p.height + 4
    im.save(OUT + '/font_us_all.png')
    print('US end of data', len(d.rstrip(b'\0')), 'computed end', 28768 + 99 * 144, 'file', len(d))
if __name__ == '__main__':
    c = jp(); us(); print('JP glyphs', len(c))
