#!/usr/bin/env python3
"""Split SAN9PK.BIN / SAN9.BIN into its virtual files (extract/<v>/pk/) using the ELF file table."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from filetable import table
BIN = {'jp': 'extract/jp/SAN9PK.BIN', 'us': 'extract/us/SAN9.BIN'}
for w in ('jp', 'us'):
    out, base = table(w)
    d = open(BIN[w], 'rb').read()
    os.makedirs('extract/%s/pk' % w, exist_ok=True)
    for t, s, a, b, c in out:
        off = (a - base) * 0x800
        if 0 <= off < len(d) and '\\' not in s[1:]:
            open('extract/%s/pk/%s' % (w, s[1:-2]), 'wb').write(d[off:off + c * 0x800])
