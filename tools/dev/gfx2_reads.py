#!/usr/bin/env python3
"""Read(obj, record, buf, offBytes, sizeBytes, wait) 0x29DF50 call sites: print the instructions before each call
(with lui pair annotations and file-table record names). usage: gfx2_reads.py [n_before]"""
import sys, os, io, contextlib
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img
from elf_x import disfn
from elf_funcs import funcs, fn_of
import filetable
im = Img('jp'); starts, calls = funcs(im)
recs = {t - 0x80 + 0x100000: (i, s) for i, (t, s, a, b, c) in enumerate(filetable.table('jp')[0])}
N = int(sys.argv[1]) if len(sys.argv) > 1 else 22
for site in calls[0x29DF50]:
    f = fn_of(starts, site)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): disfn(im, starts, calls, site, 2000)
    lines = buf.getvalue().split('\n')
    k = next(i for i, l in enumerate(lines) if l.startswith('%08x' % site))
    print('=== site %x fn %x' % (site, f))
    for l in lines[max(1, k - N):k + 2]:
        if '; =' in l:
            try:
                t = int(l.split('; =')[1].split()[0], 16)
                if t in recs: l += '   <== record %d %s' % recs[t]
            except ValueError: pass
        print(l)
