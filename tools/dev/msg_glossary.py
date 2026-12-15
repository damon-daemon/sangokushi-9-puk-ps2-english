"""Glossary seed (terms only) from the JP<->US alignment of M_MSG: notes/survey/msg/glossary_seed.tsv
columns: type, jp_index, us_index, jp, reading, us, conf, san11 (English of the San11 PUK project for the same
officer, when found by JP name or reading), note.   Only short term strings are exported, never sentences."""
import collections, json, os, sys, unicodedata
sys.path.insert(0, os.path.dirname(__file__))
import msg_grammar as g

S11 = os.path.expanduser('~/Projects/sangokushi_11_puk_translation')

def load_tsv(n):
    return [l.rstrip('\n').split('\t', 1)[1] for l in open(os.path.join(g.OUT, n), encoding='utf-8')]

def clean(s):
    return s[:-5] if s.endswith('{end}') else s

def san11():
    en = {}
    for l in open(os.path.join(S11, 'tl/data/names.txt'), encoding='utf-8'):
        if l.startswith('officer.'):
            k, v = l.rstrip('\n').split('\t', 1)
            en[k] = v
    by_name, by_read = {}, {}
    data = json.load(open(os.path.join(S11, 'script/data.json'), encoding='utf-8'))
    rec = collections.defaultdict(dict)
    for e in data:
        if e['key'].startswith('officer.'):
            _, n, f = e['key'].split('.')
            rec[n][f] = e['jp']
    for n, r in rec.items():
        e = ' '.join(x for x in (en.get('officer.%s.surname' % n, ''), en.get('officer.%s.given' % n, '')) if x)
        if not e:
            continue
        by_name.setdefault(r.get('surname', '') + r.get('given', ''), e)
        if r.get('reading'):
            by_read.setdefault(r['reading'], e)
    return by_name, by_read

def main():
    jp, us = [clean(s) for s in load_tsv('m_msg_jp.tsv')], [clean(s) for s in load_tsv('m_msg_us.tsv')]
    al = {}
    for l in open(os.path.join(g.OUT, 'align.tsv')):
        a = l.rstrip('\n').split('\t')
        if a[0].isdigit() and a[1]:
            al[int(a[0])] = (int(a[1]), a[2])
    U = lambda i: us[al[i][0]] if i in al else ''
    UI = lambda i: al[i][0] if i in al else ''
    C = lambda i: al[i][1] if i in al else '-'
    rd = lambda i: jp[i][3:] if jp[i].startswith('{k}') else ''
    rows = []
    add = lambda typ, i, j, r, u, note='', s11='': rows.append((typ, i, UI(i), j, r, u, C(i), s11, note))

    for i in range(0, 72, 2):
        add('scenario', i, jp[i], '', U(i))
    for i in range(72, 136, 2):
        add('scenario (PUK trial stage)', i, jp[i], '', '', 'PUK only')
    def pairs(typ, a, b, step=2):
        for i in range(a, b, step):
            if jp[i]:
                add(typ, i, jp[i], rd(i + 1), U(i))
    pairs('province', 136, 166)
    pairs('area', 166, 440)
    pairs('city', 723, 823)
    for i in range(963, 980):
        add('structure', i, jp[i], '', U(i))
    pairs('tactic', 1224, 1347, 3)
    pairs('item', 1398, 1710)
    pairs('court title', 1785, 1801)
    pairs('rank', 5355, 5509)
    pairs('kingdom', 5606, 5646)
    pairs('formation', 5654, 5744, 3)
    for i in range(5759, 6027):
        add('area sector', i, jp[i], '', U(i))
    for i in range(8392, 8406):
        add('event name', i, jp[i], '', U(i))
    for i in range(8406, 8430):
        add('bgm name', i, jp[i], '', U(i))
    # officers
    by_name, by_read = san11()
    n_off = n_us = n_s11 = n_same = 0
    missing, differ = [], []
    norm = lambda s: ''.join(ch for ch in s.lower() if ch.isalpha())
    for k, i in enumerate(range(1811, 4751, 4)):
        sur, giv, az, r = jp[i], jp[i + 1], jp[i + 2], rd(i + 3)
        if not (sur or giv):
            continue
        n_off += 1
        e = ' '.join(x for x in (U(i), U(i + 1)) if x)
        s11 = by_name.get(sur + giv) or by_read.get(r, '')
        n_us += bool(e)
        if s11:
            n_s11 += 1
            if norm(s11) == norm(e):
                n_same += 1
            elif e:
                differ.append((k, sur + giv, e, s11))
        if not e:
            missing.append((k, sur + giv, r))
        add('officer', i, sur + ' ' + giv, r, e, ('id %d' % k) + ('; courtesy %s' % az if az else ''), s11)
    # field labels and other short table terms: every distinct (jp, us) pair
    seen = set()
    import msg_ranges
    R = msg_ranges.R
    votes, first = collections.defaultdict(collections.Counter), {}
    for (a, group, _, _), (b, _, _, _) in zip(R, R[1:]):
        if group != 'labels':
            continue
        for i in range(a, b):
            if jp[i] and not jp[i].startswith('{k}'):
                first.setdefault(jp[i], i)
                if U(i):
                    votes[jp[i]][U(i)] += 1
    for j, i in sorted(first.items(), key=lambda kv: kv[1]):
        v = votes[j].most_common()
        if not v:
            add('label', i, j, '', '', 'no US text (unused / debug label or PUK only)')
            continue
        seen.add((j, v[0][0]))
        rows.append(('label', i, UI(i), j, '', v[0][0], 'B' if v[0][1] >= 2 else 'C', '',
                     'x%d' % v[0][1] + (('; also ' + ', '.join('%s x%d' % x for x in v[1:4])) if len(v) > 1 else '')))
    # help-glossary titles (commands, parameters, screens): the title string of each title/body pair
    for a, b in ((9898, 10545), (10581, 10776)):
        for i in range(a, b):
            j, u = jp[i], U(i)
            if j and '\\n' not in j and '{' not in j and len(j) <= 10 and (not u or (len(u) <= 28 and '\\n' not in u and '{' not in u)):
                if (j, u) not in seen:
                    seen.add((j, u))
                    add('help term', i, j, '', u, '' if i in al else 'PUK only')
    with open(os.path.join(g.OUT, 'glossary_seed.tsv'), 'w', encoding='utf-8') as f:
        f.write('type\tjp_index\tus_index\tjp\treading\tus\tconf\tsan11\tnote\n')
        for r in rows:
            f.write('\t'.join(map(str, r)) + '\n')
    cnt = collections.Counter(r[0] for r in rows)
    print('rows %d: %s' % (len(rows), dict(cnt)))
    print('officers %d, with US name %d, found in the San11 list %d (same spelling ignoring spaces/case %d, different %d), without US name %d' % (
        n_off, n_us, n_s11, n_same, len(differ), len(missing)))
    print('different (first 25):', differ[:25])
    print('no US (first 20):', missing[:20])
    nos11 = [r for r in rows if r[0] == 'officer' and not r[7]]
    print('not in San11 list: %d, e.g. %s' % (len(nos11), [(r[3], r[5]) for r in nos11[:40]]))

if __name__ == '__main__':
    main()
