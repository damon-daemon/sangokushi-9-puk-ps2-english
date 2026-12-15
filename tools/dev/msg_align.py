"""JP <-> US alignment of M_MSG by content (survey part 2).

The two files are the same sequence of tables; the Power-Up Kit inserted strings and whole tables.
1. Signature of a string = its code skeleton: every non-text token as bytes, text runs collapsed to 'T'
   (newlines and kana-mode escapes dropped: the US text has neither; jump/call targets relative).
   Pure number strings keep their value ('N13').
2. Patience anchors: signatures unique in both files (long ones only), longest increasing chain.
3. Needleman-Wunsch with affine gaps (Gotoh) between the anchors. Score of a cell = class score (empty / reading / number / text /
   script) + equal-skeleton bonus + language-independent cues for plain text:
   - repetition: distance back to the previous identical string is the same on both sides;
   - dictionary: the pair (JP text, US text) was seen aligned in the previous pass (bootstrapped, 3 passes);
   - plausible length ratio.
confidence: D = both are scripts on the diagonal of the alignment but their skeletons differ (US edit or
PUK edit of the same string: check); A = unique anchor; B = equal skeleton or equal set of code tokens (English reorders the arguments), equal number, or dictionary-supported text pair
(the same JP text is paired with the same US text at >= 2 places); C = text pair by position/shape only.
writes notes/survey/msg/align.tsv, puk_only.tsv (runs of JP strings without US counterpart), us_only.tsv
"""
import bisect, collections, os, sys, unicodedata
sys.path.insert(0, os.path.dirname(__file__))
import msg_grammar as g

# checked by hand: the last four US strings (ending texts) are JP 13211-13214, the PUK text follows them
FORCED = [(13211, 12684), (13212, 12685), (13213, 12686), (13214, 12687)]
LOG = __import__('math').log
E, R, N, T, X = range(5)
#            US:  E     R    N     T     X
SCORE = [[1.0, 0, -2.0, -0.6, -1.5],     # JP E
         [1.5, 0, -2.0, -1.5, -1.5],     # JP R (reading: US emptied them)
         [-2.0, 0, -3.0, -2.0, -2.0],    # JP N (equal value: bonus)
         [-0.1, 0, -2.0, 0.6, -1.5],     # JP T
         [-1.0, 0, -2.0, -1.5, -0.7]]    # JP X (equal skeleton: bonus)
OPEN, EXT, NEG = -2.0, -0.3, -1e9


def sig(raw, idx=0):
    toks = g.parse(raw)
    o = []
    for t in toks:
        k = t[0]
        if k in ('call', 'jump'):
            o.append('%s%+d' % (k[0], t[1] - idx) if abs(t[1] - idx) < 16 else k[0])
            continue
        if k in ('cut', 'nl') or (k == 'esc' and t[3] is None):
            continue
        if k == 'text':
            if not o or o[-1] != 'T':
                o.append('T')
        else:
            o.append(g.build([t]).hex())
    if o and o[-1] == '050505':
        o.pop()
    if o == ['T']:
        s = unicodedata.normalize('NFKC', g.show(toks[:-1])).strip()
        if s.isdigit():
            return 'N' + s
    return ' '.join(o)


def klass(raw, s, is_jp):
    if s == '':
        return E
    if s[0] == 'N':
        return N
    if s != 'T':
        return X
    if is_jp and raw[:2] == b'\x1bk':
        return R
    return T


def lis(pairs):
    tails, idx, prev = [], [], [None] * len(pairs)
    for n, (_, u) in enumerate(pairs):
        k = bisect.bisect_left(tails, u)
        if k == len(tails):
            tails.append(u); idx.append(n)
        else:
            tails[k] = u; idx[k] = n
        prev[n] = idx[k - 1] if k else None
    out, n = [], idx[-1] if idx else None
    while n is not None:
        out.append(pairs[n]); n = prev[n]
    return out[::-1]


def back_dist(strs):
    last, out = {}, []
    for i, s in enumerate(strs):
        out.append(i - last[s] if s in last and len(s) > 3 else 0)
        last[s] = i
    return out


class Aligner:
    def __init__(self):
        self.jp, self.us = g.load('jp', 'M_MSG'), g.load('us', 'M_MSG')
        jp, us = self.jp, self.us
        self.sj = [sig(s, i) for i, s in enumerate(jp)]
        self.su = [sig(s, i) for i, s in enumerate(us)]
        bag = lambda x: ' '.join(sorted(t for t in x.split() if t != 'T' and not t.startswith('028c')))
        self.bj, self.bu = [bag(x) for x in self.sj], [bag(x) for x in self.su]
        self.kj = [klass(s, x, True) for s, x in zip(jp, self.sj)]
        self.ku = [klass(s, x, False) for s, x in zip(us, self.su)]
        self.dj, self.du = back_dist(jp), back_dist(us)
        self.lj = [len(unicodedata.normalize('NFKC', g.show(g.parse(s)[:-1]))) if k == T else 0 for s, k in zip(jp, self.kj)]
        self.lu = [len(s) - 3 for s in us]
        cj, cu = collections.Counter(self.sj), collections.Counter(self.su)
        pos_u = {s: i for i, s in enumerate(self.su)}
        cand = [(i, pos_u[s]) for i, s in enumerate(self.sj)
                if cj[s] == 1 and cu.get(s) == 1 and self.kj[i] == X and len(s) > 20]
        self.anchors = lis(sorted(cand + FORCED))
        self.dic = {}              # jp text -> set of us texts

    def nw(self, ja, ua):
        sj, su, kj, ku, dj, du, lj, lu = self.sj, self.su, self.kj, self.ku, self.dj, self.du, self.lj, self.lu
        n, m = len(ja), len(ua)
        rows = [[SCORE[c][ku[u]] for u in ua] for c in range(5)]
        where, wdist, wtext = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
        wbag = collections.defaultdict(list)
        for x, u in enumerate(ua):
            if ku[u] in (N, X):
                where[su[u]].append(x)
                if ku[u] == X and self.bu[u]:
                    wbag[self.bu[u]].append(x)
            elif ku[u] == T:
                wtext[self.us[u]].append(x)
            if du[u]:
                wdist[du[u]].append(x)
        ulen = [lu[u] for u in ua]
        utext = [ku[u] == T for u in ua]
        pm = [0.0] + [NEG] * m
        px = [NEG] * (m + 1)
        py = [NEG] + [OPEN + EXT * x for x in range(m)]
        back = []
        for y in range(n):
            i = ja[y]
            k = kj[i]
            sc = rows[k]
            if k in (N, X):
                if sj[i] in where or (k == X and self.bj[i] in wbag):
                    sc = list(sc)
                    for x in wbag.get(self.bj[i], ()) if k == X and self.bj[i] else ():
                        sc[x] = 3.0 + min(len(sj[i]), 60) / 30
                    for x in where.get(sj[i], ()):
                        sc[x] = 4.0 + min(len(sj[i]), 60) / 20
            elif k == T:
                e = 2.2 * lj[i] + 2          # expected English length; bonus falls off with the log ratio
                sc = [s + (0.5 - 0.5 * min(1.0, abs(LOG(L / e)) / 1.2) if t else 0.0) for s, t, L in zip(sc, utext, ulen)]
                for y_us in self.dic.get(self.jp[i], ()):
                    for x in wtext.get(y_us, ()):
                        sc[x] += 3.0
            if dj[i] and dj[i] in wdist and k in (T, R, E):
                if sc is rows[k]:
                    sc = list(sc)
                for x in wdist[dj[i]]:
                    sc[x] += 1.5
            # Gotoh (affine gaps): m_ = ends in a pair, x_ = JP string unpaired, y_ = US string unpaired
            cm, cx, cy = [NEG], [max(pm[0] + OPEN, px[0] + EXT)], [NEG]
            bk = bytearray(m + 1)
            lm, lx, ly = NEG, cx[0], NEG
            am, ax, ay = cm.append, cx.append, cy.append
            x = 1
            pen = 1e-6 * y             # ties: pair with the earliest JP candidate (inserts are appended)
            for dm, dx, dy, um, ux, uy, s in zip(pm, px, py, pm[1:], px[1:], py[1:], sc):
                s -= pen
                # pair
                if dm >= dx:
                    if dm >= dy:
                        vm = dm + s; c = 0
                    else:
                        vm = dy + s; c = 2
                elif dx >= dy:
                    vm = dx + s; c = 1
                else:
                    vm = dy + s; c = 2
                # JP unpaired (from the row above)
                v = um + OPEN; d = 0
                w = ux + EXT
                if w > v:
                    v = w; d = 4
                w = uy + OPEN
                if w > v:
                    v = w; d = 8
                vx = v
                # US unpaired (from the left)
                v = lm + OPEN; e = 0
                w = ly + EXT
                if w > v:
                    v = w; e = 32
                w = lx + OPEN
                if w > v:
                    v = w; e = 16
                am(vm); ax(vx); ay(v)
                bk[x] = c | d | e
                lm, lx, ly = vm, vx, v
                x += 1
            back.append(bk)
            pm, px, py = cm, cx, cy
        out, y, x = [], n, m
        st = max((pm[m], 0), (px[m], 1), (py[m], 2))[1]
        while y > 0 and x > 0:
            c = back[y - 1][x]
            if st == 0:
                i, u = ja[y - 1], ua[x - 1]
                a, b = kj[i], ku[u]
                if a in (N, X):
                    if sj[i] == su[u] or (a == X and b in (X, T)):
                        out.append((i, u))
                elif a == T and b == X:
                    out.append((i, u))
                elif b in (E, T) and not (a == R and b == T) and not (a == E and b == T):
                    out.append((i, u))
                st = c & 3
                y -= 1; x -= 1
            elif st == 1:
                st = (c >> 2) & 3
                st = {0: 0, 1: 1, 2: 2}[st]
                y -= 1
            else:
                st = {0: 0, 1: 1, 2: 2}[(c >> 4) & 3]
                x -= 1
        return out[::-1]

    def run(self):
        pairs = list(self.anchors)
        bounds = [(-1, -1)] + self.anchors + [(len(self.jp), len(self.us))]
        for (a0, b0), (a1, b1) in zip(bounds, bounds[1:]):
            ja, ua = list(range(a0 + 1, a1)), list(range(b0 + 1, b1))
            if ja and ua:
                pairs += self.nw(ja, ua)
        return sorted(pairs)

    def learn(self, pairs):
        """Dictionary for the next pass: (JP text, US text) pairs seen at >= 2 places, or 1:1 exclusive."""
        co = collections.Counter()
        for i, u in pairs:
            if self.kj[i] == T and self.ku[u] == T:
                co[(self.jp[i], self.us[u])] += 1
        self.co = co
        best = collections.defaultdict(list)
        for (a, b), n in co.items():
            best[a].append((n, b))
        self.dic = {}
        for a, lst in best.items():
            top = max(n for n, _ in lst)
            if top >= 2:
                self.dic[a] = {b for n, b in lst if n >= max(2, top / 3)}


def main():
    al = Aligner()
    print('anchors %d' % len(al.anchors))
    for it in range(3):
        pairs = al.run()
        al.learn(pairs)
        print('pass %d: paired %d, dictionary %d' % (it, len(pairs), len(al.dic)))
    jp, us = al.jp, al.us
    anchor = set(al.anchors)
    pair = {}
    for i, u in pairs:
        if (i, u) in anchor:
            c = 'A'
        elif al.kj[i] == T and al.ku[u] == X:
            c = 'D'
        elif al.kj[i] in (N, X) and al.sj[i] != al.su[u]:
            c = 'B' if al.bj[i] == al.bu[u] and al.bj[i] else 'D'
        elif al.kj[i] in (N, X) or al.co.get((jp[i], us[u]), 0) >= 2:
            c = 'B'
        elif al.kj[i] in (E, R) and al.ku[u] == E:
            c = 'B' if al.kj[i] == R else 'C'
        else:
            c = 'C'
        pair[i] = (u, c)
    with open(os.path.join(g.OUT, 'align.tsv'), 'w', encoding='utf-8') as f:
        f.write('jp\tus\tconf\n')
        for i in range(len(jp)):
            f.write('%d\t%s\t%s\n' % ((i,) + (pair[i] if i in pair else ('', '-'))))
    used = {u for u, _ in pair.values()}
    conf = collections.Counter(c for _, c in pair.values())
    print('paired %d (%s), JP without US %d, US without JP %d' % (len(pair), dict(conf), len(jp) - len(pair), len(us) - len(used)))
    runs, i = [], 0
    while i < len(jp):
        if i not in pair:
            j = i
            while j + 1 < len(jp) and j + 1 not in pair:
                j += 1
            runs.append((i, j)); i = j + 1
        else:
            i += 1
    with open(os.path.join(g.OUT, 'puk_only.tsv'), 'w', encoding='utf-8') as f:
        f.write('first\tlast\tcount\tbytes\tnon_empty\tsample\n')
        for a, b in runs:
            f.write('%d\t%d\t%d\t%d\t%d\t%s\n' % (a, b, b - a + 1, sum(len(jp[k]) for k in range(a, b + 1)),
                    sum(1 for k in range(a, b + 1) if len(jp[k]) > 3), g.show(g.parse(jp[a]))[:60]))
    with open(os.path.join(g.OUT, 'us_only.tsv'), 'w', encoding='utf-8') as f:
        f.write('us\ttext\n')
        for u in range(len(us)):
            if u not in used:
                f.write('%d\t%s\n' % (u, g.show(g.parse(us[u]))[:80]))
    ne = sum(1 for a, b in runs for k in range(a, b + 1) if len(jp[k]) > 3)
    print('JP-only runs: %d; strings %d (non-empty %d); bytes %d' % (
        len(runs), sum(b - a + 1 for a, b in runs), ne, sum(len(jp[k]) for a, b in runs for k in range(a, b + 1))))


if __name__ == '__main__':
    main()
