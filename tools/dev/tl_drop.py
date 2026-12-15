"""tl_drop.py SRC_TL DST_TL a-b [a-b...]: copy tl/ without the msg keys whose id is in the ranges (bisecting a bad
build: S9_TL=DST_TL tools/build.py sangokushi_9_puk.iso build/bis.iso, then tools/emu/hgame.sh)."""
import sys, os, re, shutil
src, dst = sys.argv[1], sys.argv[2]
R = [tuple(map(int, r.split('-'))) for r in sys.argv[3:]]
shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
d = os.path.join(dst, 'msg')
for f in os.listdir(d):
    if not f.endswith('.txt'): continue
    out, keep = [], True
    for line in open(os.path.join(d, f), encoding='utf-8'):
        m = re.match(r'@(\d+)', line)
        if m:
            i = int(m.group(1)); keep = not any(a <= i <= b for a, b in R)
        if keep: out.append(line)
    open(os.path.join(d, f), 'w', encoding='utf-8').write(''.join(out))
