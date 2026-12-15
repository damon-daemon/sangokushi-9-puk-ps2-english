"""UI glossary, step 2: collect every term string of the brief (notes/glossary_ui_brief.md).
ELF: script/elfstr.json kind 'ui' + US pair from glossary_ui_elfalign.align().
M_MSG: label ranges (minus build/glossary/names.txt), help-glossary titles, kana index, event / BGM names,
event title cards, tutorial lesson titles; US pair from notes/survey/msg/align.tsv.
rows() -> [dict(src, key, id, jp (as stored), norm (readable JP, NFKC), us, usconf, group)]."""
import sys, os, re, json, unicodedata
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from elf_mips import ROOT
import glossary_ui_elfalign as EA
import tl, msgscript

LABELS = [(566, 722), (823, 962), (980, 1036), (1037, 1223), (1347, 1397), (1750, 1784), (1803, 1810),
          (5151, 5354), (5509, 5605), (5646, 5653), (5744, 5758), (6027, 6032)]
HELP = [(9898, 10544), (10581, 10775)]
KANA = (10545, 10580)
EVENTS, BGM, CARDS = (8392, 8405), (8406, 8429), (9116, 9129)
MENU = [9140]                                   # title-card range: one menu label
TUTO = (10874, 11421)
HINTS = [(11114, 11146), (11188, 11191), (11244, 11244), (11301, 11379)]   # tutorial hint-page titles

def norm(s):
    s = s.replace('<k>', '').replace('　', ' ')
    return unicodedata.normalize('NFKC', s).strip()

def msg_text(e):
    """Readable Japanese of message e (all units joined, codes kept in notation)."""
    toks, spans = tl.units_of('msg', e)
    return ''.join(tl.unit_str(toks[x:z]) for x, z in spans)

def us_msg():
    us = {}
    for l in open(os.path.join(ROOT, 'notes/survey/msg/m_msg_us.tsv'), encoding='utf-8'):
        a, b = l.rstrip('\n').split('\t', 1)
        us[int(a)] = b.replace('{end}', '')
    al = {}
    for l in list(open(os.path.join(ROOT, 'notes/survey/msg/align.tsv')))[1:]:
        j, u, c = l.rstrip('\n').split('\t')
        if u != '':
            al[int(j)] = (int(u), c)
    return us, al

def visible(s):
    return re.sub(r'<[^>]*>', '', s)

def msg_ids():
    names = {int(l[1:]) for l in open(os.path.join(ROOT, 'build/glossary/names.txt')) if l.startswith('@')}
    jp = tl.rows_of('msg')
    out = []
    for a, b in LABELS:
        out += [(e, 'label') for e in range(a, b + 1) if e not in names]
    for a, b in HELP:
        for e in range(a, b + 1):
            t = msg_text(e)
            if '\n' not in t and '\\n' not in t and len(visible(t)) <= 16 and msgscript.has_japanese(tl.units_of('msg', e)[0]):
                out.append((e, 'help'))
    out += [(e, 'kana') for e in range(KANA[0], KANA[1] + 1)]
    out += [(e, 'event') for e in range(EVENTS[0], EVENTS[1] + 1)]
    out += [(e, 'bgm') for e in range(BGM[0], BGM[1] + 1)]
    out += [(e, 'card') for e in range(CARDS[0], CARDS[1] + 1)] + [(e, 'menu') for e in MENU]
    for e in range(TUTO[0], TUTO[1] + 1):
        t = msg_text(e)
        if re.fullmatch(r'\\n[ \u3000]*.{1,24}\\n', t) or (any(a <= e <= b for a, b in HINTS)
                                                         and '\\n' not in t and len(visible(t)) <= 12):
            out.append((e, 'tuto'))
    return sorted(set(out))

def rows():
    out = []
    al = EA.align()
    for r in json.load(open(os.path.join(ROOT, 'script/elfstr.json'), encoding='utf-8')):
        if r['kind'] != 'ui':
            continue
        u = al.get(r['va'])
        out.append(dict(src='elf', key=r['key'], id=r['va'], jp=r['jp'], norm=norm(r['jp']),
                        us=u[1] if u else '', usconf='pos' if u else '', group='elf'))
    us, alm = us_msg()
    for e, g in msg_ids():
        u = alm.get(e)
        t = msg_text(e)
        out.append(dict(src='msg', key=str(e), id=e, jp=t, norm=norm(visible(t)), us=us[u[0]] if u else '',
                        usid=u[0] if u else None, usconf=u[1] if u else '', group=g))
    return out

if __name__ == '__main__':
    import collections
    R = rows()
    print(len(R), collections.Counter(r['group'] for r in R))
    d = collections.OrderedDict()
    for r in R:
        d.setdefault(r['norm'], []).append(r)
    with open(sys.argv[1] if len(sys.argv) > 1 else '/dev/stdout', 'w') as f:
        for k, v in d.items():
            c = collections.Counter(x['us'].strip() for x in v if x['us'].strip())
            f.write('%s\t%s\t%s\t%s\n' % (k.replace('\n', '\\n'), ','.join(sorted({x['group'] for x in v})), len(v),
                                          '; '.join('%s x%d' % (a.replace('\n', '\\n')[:40], n) for a, n in c.most_common())))
    print(len(d))
