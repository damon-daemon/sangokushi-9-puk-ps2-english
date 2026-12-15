#!/usr/bin/env python3
"""GR_TRI1/2 (PUK trial-story pictures): each file = 2 S9 LZ chunks of 0x10000 = 512x128 8bpp layers (text, glow)
stacked here, no CLUT in the file (rendered grey). -> notes/survey/gfx/jp/GR_TRI.png"""
import sys, os, glob
sys.path.insert(0, os.path.dirname(__file__))
import gfx_map
from PIL import Image, ImageDraw
files = sorted(glob.glob('extract/jp/GR_TRI*/*.S9'))
sheet = Image.new('RGB', (4 * 512, ((len(files) + 3) // 4) * 268), (40, 0, 60)); dr = ImageDraw.Draw(sheet)
for i, p in enumerate(files):
    d, segs = gfx_map.map_file(p)
    lz = [s[3][2] for s in segs if s[0] == 'lz']
    assert len(lz) == 2 and all(len(b) == 0x10000 for b in lz), p
    x, y = (i % 4) * 512, (i // 4) * 268
    for k, b in enumerate(lz): sheet.paste(Image.frombytes('L', (512, 128), b), (x, y + 12 + k * 128))
    dr.text((x + 2, y), p[11:], fill=(255, 255, 0))
sheet.save('notes/survey/gfx/jp/GR_TRI.png'); print(len(files), sheet.size)
sheet.resize((1024, sheet.height // 2)).save(sys.argv[1])
