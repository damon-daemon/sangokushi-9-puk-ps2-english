"""Box map, step 3: message id -> sink (box) for all 16,012 M_MSG ids -> notes/boxmap/boxmap.tsv.

Order of evidence per id:
  1. name ranges (tokens)                                         [V]
  2. Msg call sites resolved by box_trace.py (notes/boxmap/trace.tsv)  [V] / [I] per sink
  3. inherited from strings that reach it by <jump N> / <call N>  (same evidence as the source)
  4. default of its JP range + shape (ranges_jp.tsv, box_shape.py)       [G]
usage: box_map.py [--ranges]     write boxmap.tsv (+ id-level boxmap_ids.tsv), print counts
"""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from box_shape import load, shape

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
N = 16012

# (callee:reg) of box_trace -> sink, evidence
SINK = {
    '1520e0:a0': ('narration', 'V'), '246d40:a1': ('narration', 'V'), '152c00:a0': ('narration', 'V'),
    '152620:a1': ('still', 'V'), '1525f0:a1': ('still', 'V'), '152650:a1': ('still', 'V'),
    '152210:a0': ('speech', 'V'), '152ac0:a0': ('speech', 'V'), '152980:a0': ('speech', 'V'),
    'msgarg:152210:a1': ('speech', 'I'),
    '152750:a0': ('log', 'V'), '152c00:a1': ('log', 'V'), '152ac0:a2': ('log', 'V'),
    '1528a0:a0': ('mapspeech', 'V'), '152980:a2': ('mapspeech', 'V'),
    '203e30:a2': ('duel', 'I'),
    '151e40:a0': ('sysdlg', 'V'), '151ec0:a0': ('sysdlg', 'V'), '151f60:a0': ('sysdlg', 'V'),
    '245f70:a1': ('sysdlg', 'V'), '2469c0:a1': ('sysdlg', 'I'), '3825e0:a0': ('sysdlg', 'I'),
    '39d940:a0': ('sysdlg', 'V'), '39da10:a0': ('sysdlg', 'V'), '39d9a0:a0': ('sysdlg', 'V'),
    '39d860:a1': ('sysdlg', 'I'), '39d380:a1': ('sysdlg', 'I'), '284ac0:a1': ('sysdlg', 'I'),
    '2853e0:a1': ('sysdlg', 'I'), '241be0:a0': ('sysdlg', 'I'),
    '152000:a2': ('choice', 'V'), '262d60:a3': ('choice', 'V'), '152060:a1': ('choice', 'I'),
    '1bf390:a1': ('ending', 'V'), '265d30:a1': ('ending', 'I'),
    '251810:a1': ('helpline', 'V'), '251770:a1': ('helpline', 'V'),
    '2c9380:a1': ('tutorial-hint', 'I'), '1d3080:a1': ('helpline', 'V'), '1c05a0:a1': ('helpline', 'I'),
    '3c1a20:a1': ('desc-1line', 'I'),
    '2a34c0:a1': ('cell', 'I'), '2a2ae0:a1': ('cell', 'I'), '24e810:a1': ('cell', 'I'),
    '23e880:a2': ('cell', 'I'), '23ec10:a1': ('help', 'V'), '23e7a0:a1': ('cell', 'I'),
    '290290:a1': ('cell', 'I'), '3d1e40:a0': ('speech', 'V'), '2134d0:a0': ('help', 'G'),
}
# lower = preferred when an id has several sinks (the tighter box wins for wrapping)
PRIO = ['name', 'cell', 'log', 'helpline', 'tutorial-hint', 'desc-1line', 'duel', 'mapspeech', 'speech',
        'still', 'narration', 'choice', 'sysdlg', 'help', 'tutorial-page', 'desc-item', 'scenario-desc',
        'ending', 'macro', 'unknown', 'unused']

def default(i, jp):
    """range default by JP shape -> (sink, note)"""
    l, c = shape(jp)
    t = jp.strip()
    if t in ('', '<end>'):
        return 'unused', 'empty string'
    if i <= 135:
        return ('cell', 'scenario / stage title') if i % 2 == 0 else ('scenario-desc', 'scenario / stage description')
    if 1224 <= i <= 1346:
        return ('desc-1line', 'tactic description') if (i - 1224) % 3 == 2 else ('cell', 'tactic name / reading')
    if 5654 <= i <= 5743:
        return ('desc-1line', 'formation description') if (i - 5654) % 3 == 2 else ('cell', 'formation name / reading')
    if 1811 <= i <= 4750 or 14544 <= i <= 15701:
        return 'name', 'name token table'
    if i <= 6032:
        return 'cell', 'data table: names / readings / field labels'
    if 6033 <= i <= 6496 or 6762 <= i <= 8381 or 8912 <= i <= 9115:
        return 'speech', 'officer dialogue'
    if 6497 <= i <= 6761:
        return 'helpline', 'command error / order help line'
    if 8382 <= i <= 8429:
        return 'cell', 'prompt / event name / BGM title'
    if 8430 <= i <= 8570:
        return 'sysdlg', 'save / load / editor message'
    if 8571 <= i <= 8685:
        return 'ending', 'unification ending'
    if 8686 <= i <= 8799:
        return 'desc-item', 'item description'
    if 8800 <= i <= 8911:
        return 'desc-1line', 'kingdom / title / rank description'
    if 9116 <= i <= 9148:
        return 'sysdlg', 'event title card / confirmation'
    if 9149 <= i <= 9897:
        return 'helpline', 'bottom help line (menu tables)'
    if 9898 <= i <= 10544 or 10581 <= i <= 10775:
        return ('cell', 'help term title') if l == 1 and c <= 24 and i % 2 == (0 if i <= 10544 else 1) else ('help', 'help body page')
    if 10545 <= i <= 10580:
        return 'cell', 'help index letter'
    if 10776 <= i <= 10873:
        return 'narration', 'event narration'
    if 10874 <= i <= 11421:
        if l >= 5:
            return 'tutorial-page', 'tutorial hint page'
        return 'speech', 'tutorial advisor line / prompt'
    if 11422 <= i <= 11668:
        return 'log', 'report one-liner'
    if 11669 <= i <= 12881:
        return 'speech', 'field / battle dialogue'
    if 12882 <= i <= 12917:
        return 'desc-1line', 'challenge period / victory condition'
    if 12918 <= i <= 13214:
        return ('narration', 'event narration') if l > 3 else ('speech', 'event dialogue')
    if 13215 <= i <= 14401:
        return ('narration', 'trial narration') if l > 3 else ('speech', 'trial dialogue')
    if 14402 <= i <= 14543:
        return ('desc-1line', 'trial period / condition / notice') if l == 1 else ('speech', 'trial dialogue')
    if 15702 <= i <= 16011:
        return ('desc-1line', 'training UI line') if l == 1 else ('speech', 'training dialogue')
    return 'unknown', ''

def main():
    d = load()
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'notes/boxmap/trace.tsv'))][1:]
    site = collections.defaultdict(collections.Counter)
    unres = collections.Counter()
    for s, api, mid, fn, sink, chain in rows:
        if mid == '?':
            continue
        k = sink[7:] if sink.startswith('msgarg:') and sink[7:] in SINK else sink
        if k in SINK:
            site[int(mid)][SINK[k]] += 1
        else:
            unres[int(mid)] += 1
    for l in open(os.path.join(ROOT, 'notes/boxmap/wrapsites.tsv')).readlines()[1:]:
        c, f, mid, inner, sink, via = l.rstrip('\n').split('\t')
        if sink in SINK and int(mid) < N:
            site[int(mid)][SINK[sink]] += 1
    final, ev, note = {}, {}, {}
    for i in range(N):
        if 1811 <= i <= 4750 or 14544 <= i <= 15701:
            final[i], ev[i], note[i] = 'name', 'V', 'name token table'
        elif i in site:
            sinks = sorted(site[i], key=lambda se: PRIO.index(se[0]))
            final[i], ev[i] = sinks[0]
            note[i] = 'site' + ('' if len(sinks) == 1 else ' (also %s)' % ','.join(sorted(set(x[0] for x in sinks[1:]))))
    # inheritance through <jump N> / <call N>
    refs = collections.defaultdict(set)
    for i in range(N):
        for kind, n in re.findall(r'<(jump|call) (\d+)>', d[i]):
            refs[int(n)].add((i, kind))
    changed = True
    while changed:
        changed = False
        for t, srcs in refs.items():
            if t < 6033:          # data-table strings inserted by <call>: keep their own (list) sink
                continue
            if t in final and not note[t].startswith('via'):
                continue
            got = [(final[s], ev[s], s, k) for s, k in srcs if s in final]
            if not got:
                continue
            got.sort(key=lambda g: PRIO.index(g[0]))
            best = got[0]
            nn = 'via %s %d' % (best[3], best[2])
            if final.get(t) != best[0]:
                final[t], ev[t], note[t] = best[0], best[1], nn
                changed = True
    for i in range(N):
        if i not in final:
            s, nt = default(i, d[i])
            final[i], ev[i], note[i] = s, 'G', nt
            if i in unres:
                note[i] += '; site not resolved'
            if i < 6033 and i in refs:
                note[i] += '; also inserted by <call>'
    # id-level file + ranges
    with open(os.path.join(ROOT, 'notes/boxmap/boxmap_ids.tsv'), 'w') as f:
        f.write('id\tsink\tev\tlines\tcells\tnote\n')
        for i in range(N):
            l, c = shape(d[i])
            f.write('%d\t%s\t%s\t%d\t%d\t%s\n' % (i, final[i], ev[i], l, c, note[i]))
    out = []
    a = 0
    for i in range(1, N + 1):
        if i == N or final[i] != final[a]:
            evc = collections.Counter(ev[j] for j in range(a, i))
            evs = '[%s]' % ' '.join('%s%s' % (e, '' if len(evc) == 1 else ' %d' % evc[e]) for e in 'VIG' if evc[e])
            ns = collections.Counter('via jump/call' if note[j].startswith('via') else note[j].split(' (')[0].split(';')[0]
                                     for j in range(a, i))
            also = sorted(set(x for j in range(a, i) if '(also ' in note[j] for x in note[j].split('(also ')[1].rstrip(')').split(',')))
            txt = '; '.join(k if len(ns) == 1 else '%s %d' % (k, v) for k, v in ns.most_common(4))
            if also:
                txt += '; some ids also reach ' + ','.join(also)
            out.append((a, i - 1, final[a], evs + ' ' + txt))
            a = i
    with open(os.path.join(ROOT, 'notes/boxmap/boxmap.tsv'), 'w') as f:
        f.write('first\tlast\tsink\tnote\n')
        for r in out:
            f.write('%d\t%d\t%s\t%s\n' % r)
    cnt = collections.Counter(final.values())
    print(len(out), 'ranges')
    for k, v in cnt.most_common():
        print('%6d %s  (V %d, I %d, G %d)' % (v, k, *[sum(1 for i in range(N) if final[i] == k and ev[i] == e) for e in 'VIG']))

if __name__ == '__main__':
    main()
