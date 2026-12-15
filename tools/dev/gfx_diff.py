#!/usr/bin/env python3
"""JP vs US member diff of the G_*.S9 files (blobs from gfx_dump.blobs, compared by content)."""
import sys, os, glob, hashlib, difflib
sys.path.insert(0, os.path.dirname(__file__))
import gfx_dump as g
out = open('notes/survey/gfx/diff_jp_us.txt', 'w')
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); out.write(s + '\n')
for pj in sorted(glob.glob('extract/jp/pk/G_*.S9')):
    name = os.path.basename(pj)[:-3]; pu = pj.replace('/jp/', '/us/')
    if name == 'G_FACE': continue
    dj = open(pj, 'rb').read(); du = open(pu, 'rb').read()
    if dj == du:
        P('%-9s IDENTICAL file (%d bytes)' % (name, len(dj))); continue
    bj = g.blobs(pj); bu = g.blobs(pu)
    hj = [hashlib.md5(b[2]).hexdigest() for b in bj]; hu = [hashlib.md5(b[2]).hexdigest() for b in bu]
    sm = difflib.SequenceMatcher(None, hj, hu, autojunk=False)
    P('%-9s JP %d blobs / US %d blobs' % (name, len(bj), len(bu)))
    same = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal': same += i2 - i1; continue
        def desc(bl, a, b): return ', '.join('#%d(%x)' % (i, len(bl[i][2])) for i in range(a, b)) or '-'
        if tag == 'replace' and i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                a = bj[i1 + k][2]; b = bu[j1 + k][2]
                nd = sum(1 for x, y in zip(a, b) if x != y) if len(a) == len(b) else -1
                P('   changed  JP #%d (%x) <-> US #%d (%x)  %s' % (i1 + k, len(a), j1 + k, len(b), ('%d bytes differ (%.1f%%)' % (nd, nd * 100 / len(a))) if nd >= 0 else 'size differs'))
        else:
            P('   %-8s JP %s  <->  US %s' % ({'delete': 'JP-only', 'insert': 'US-only', 'replace': 'replaced'}[tag], desc(bj, i1, i2), desc(bu, j1, j2)))
    P('   identical blobs: %d' % same)
