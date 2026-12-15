"""Box map helper: JP shape of each M_MSG string (lines, widest line in 11-px cells).
usage: box_shape.py first last [step]   print id, lines, max cells, start of text
import: shape(jp_notation) -> (lines, maxcells)"""
import json, os, re, sys, unicodedata
ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
CODE = re.compile(r'<[^>]*>')
def cells(s):
    n = 0
    for ch in s:
        if ord(ch) < 0x80: n += 1      # ASCII; half-width kana are expanded to full-width kana by the formatter
        else: n += 2
    return n
def shape(jp):
    # only the first variant matters for shape: cut at structural codes, measure every text run
    lines, best = 1, 0
    for seg in re.split(r'<(?:end|jump [0-9]+|skip[^>]*)>', jp):
        seg = re.sub(r'<if [^>]*>', '', seg)
        seg = re.sub(r'<(officer|force|unit|place|item|tactic|cat\d)\d[^>]*>', 'X' * 8, seg)
        seg = re.sub(r'<num\d[^>]*>', 'X' * 3, seg)
        seg = re.sub(r'<str\d[^>]*>', 'X' * 8, seg)
        seg = re.sub(r'<k>[\uff61-\uff9f]*', lambda m: 'x' * (len(m.group()) - 3), seg)   # raw half-width kana
        seg = CODE.sub('', seg)
        if not seg: continue
        ls = seg.split('\\n')
        lines = max(lines, len(ls))
        best = max([best] + [cells(l) for l in ls])
    return lines, best
def load():
    return {e['id']: e['jp'] for e in json.load(open(os.path.join(ROOT, 'script/msg/M_MSG.json')))}
if __name__ == '__main__':
    d = load(); a, b = int(sys.argv[1]), int(sys.argv[2]); st = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    for i in range(a, b + 1, st):
        l, c = shape(d[i]); print(i, l, c, d[i][:70])
