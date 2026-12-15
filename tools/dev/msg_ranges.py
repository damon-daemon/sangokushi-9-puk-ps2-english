"""Index map of JP M_MSG.S9 (survey part 2): hand-labelled contiguous ranges + computed statistics.
writes notes/survey/msg/ranges_jp.tsv; prints the volume summary.
Boundaries were read off notes/survey/msg/m_msg_jp.tsv; labels are from the content (the code that uses each
table was not traced: the ELF survey has the id constants)."""
import collections, os, sys, unicodedata
sys.path.insert(0, os.path.dirname(__file__))
import msg_grammar as g

# first index, group, label, shape
R = [
 (0, 'scen', 'scenario title + description pairs: 36 base scenarios (0-19 historical, 20-39 what-if, 40-49 tutorial, 50-71 challenge)', 'title 1 line / box text'),
 (72, 'scen', 'PUK trial-story stage title + description pairs (32 stages)', 'title 1 line / box text'),
 (136, 'names', 'province names + reading (15 pairs: 13 provinces, 異民)', 'cell + reading'),
 (166, 'names', 'area names + reading (137 pairs 帯方..南城)', 'cell + reading'),
 (440, 'unused', 'area table filler: なし + ナシ (63 pairs)', 'cell + reading'),
 (566, 'labels', 'field labels of the area table (list column headers / debug names; contains a copy of the 41 tactic names 627-667 and terrain names 706-722)', 'cell'),
 (723, 'names', 'city names + reading (50 pairs: 45 cities, 5 barbarian bases)', 'cell + reading'),
 (823, 'labels', 'field labels of the city/facility table (same header set as 566-)', 'cell'),
 (963, 'names', 'structure names (都市 港 関 陣 砦 櫓 城塞 柵 土砂 土塁 石兵)', 'cell'),
 (980, 'labels', 'field labels of the structure table (+ tactic names copy)', 'cell'),
 (1037, 'labels', 'field labels of the force table (incl. 勢力N友好 x50, tactic names copy)', 'cell'),
 (1224, 'terms', 'tactics: name, reading, 1-line description (41 triples)', 'cell + reading + help line'),
 (1347, 'labels', 'field labels of the tactic table, terrain, formation names (魚鱗..無陣)', 'cell'),
 (1398, 'names', 'item names + reading (176 pairs; 1710-1749 = 20 x 追加アイテム placeholders)', 'cell + reading'),
 (1750, 'labels', 'field labels of the item table (stats, tactic classes)', 'cell'),
 (1785, 'terms', 'court titles 官爵 + reading (皇帝 王 公 大司馬 大将軍 中郎将 州刺史 州牧, 1 empty pair)', 'cell + reading'),
 (1803, 'labels', 'field labels of the title table', 'cell'),
 (1811, 'names', 'officer names, 4 strings each: surname, given name, courtesy name, reading (735 officers: historical, barbarian/generic, emperors, bonus ancient heroes)', 'cell x3 + reading'),
 (4751, 'names', 'created-officer placeholders, 4 strings each: 男/女, number, empty, empty (100)', 'cell'),
 (5151, 'labels', 'field labels of the officer table (incl. 勢力N親密 x50, tactic names copy, stats)', 'cell'),
 (5355, 'terms', 'ranks 爵位 + reading (77 pairs 丞相..武衛校尉, なし)', 'cell + reading'),
 (5509, 'labels', 'field labels of the rank table and of the unit table (orders, states, formations)', 'cell'),
 (5606, 'terms', 'kingdom names 国号 + reading (20 pairs 魏..晋)', 'cell + reading'),
 (5646, 'labels', 'field labels of the kingdom table', 'cell'),
 (5654, 'terms', 'formations / ships: name, reading, 1-line description (30 triples)', 'cell + reading + help line'),
 (5744, 'labels', 'field labels of the formation table', 'cell'),
 (5759, 'names', 'area sector names (楽浪・東 .. 南城・南: area + compass word)', 'cell'),
 (6027, 'labels', 'field labels (建設 到着 州 都市)', 'cell'),
 (6033, 'dialogue', 'officer dialogue scripts: replies to commands, appointments, plots (variants by sex/personality via if/jump + random)', 'speech box, 3 lines'),
 (6497, 'ui', 'command help lines, error messages, order confirmations (PUK additions scattered)', '1 line / small box'),
 (6762, 'dialogue', 'officer dialogue scripts: recruitment, diplomacy, battle shouts, tactics, duels, advice, reports', 'speech box, 3 lines'),
 (8382, 'ui', 'system prompts, event names (8392-8405), BGM track names (8406-8429)', '1 line'),
 (8430, 'ui', 'memory card / HDD / save-load messages (incl. officer-voiced prompts), officer-editor prompts, PUK save-data bonus notices', 'message box'),
 (8571, 'ending', 'unification ending: kingdom choice, narration pages, court dialogue, unlock notices, advisor verdicts', 'narration pages'),
 (8686, 'desc', 'item descriptions (114, 4 lines x 10 full-width)', 'box 4x20 cells'),
 (8800, 'desc', 'kingdom descriptions (20) + title / rank descriptions', '1 line'),
 (8912, 'dialogue', 'random-event and visitor dialogues, event choices', 'speech box'),
 (9116, 'ui', 'event title cards (14), save / return-to-title confirmations', 'card / message box'),
 (9149, 'help', 'bottom help line for every menu item and setting (PUK edit-mode lines 9737-9897)', '1 line'),
 (9898, 'help', 'help glossary: term title + body pairs (body: pages of 4-5 lines x 17 full-width, coloured keywords)', 'title cell + box'),
 (10545, 'ui', 'kana index letters of the glossary (あ..ろ)', '1 char'),
 (10581, 'help', 'help glossary continued: screens, options, editor, PUK terms (title + body pairs)', 'title cell + box'),
 (10776, 'event', 'historical / court event narration ({year}年{month}月 ...), coalition messages', 'narration box'),
 (10874, 'tutorial', 'tutorial: prompts, advisor dialogue, lesson titles, hint pages, step instructions', 'speech box / hint page / 1 line'),
 (11422, 'log', 'report / log one-liners with arguments ({officer}が...)', '1 line'),
 (11669, 'dialogue', 'field / battle dialogue scripts (march, attack, tactics success and failure, retreat)', 'speech box, 2-3 lines'),
 (12882, 'scen', 'challenge scenario periods and victory / defeat conditions (36 lines)', '1 line'),
 (12918, 'event', 'challenge / what-if scenario event dialogue and ending texts (13211-13214 = last strings shared with US)', 'speech box / narration'),
 (13215, 'trial', 'PUK trial stories: stage narration, scripted dialogue (coloured names), "Ａ" placeholders', 'narration box / speech box'),
 (14402, 'trial', 'PUK trial stories: stage periods and victory / defeat conditions, then more stage dialogue and result notices', '1 line / speech box'),
 (14544, 'names', 'PUK random-name tables: surnames (104) + readings (104)', 'cell + reading'),
 (14752, 'names', 'PUK random-name tables: given names male (444) + female (31), then readings (475)', 'cell + reading'),
 (15702, 'training', 'PUK soldier-promotion / officer-training feature: UI lines and dialogue scripts', '1 line / speech box'),
 (16012, None, None, None),
]

def cells(s):
    return sum(2 if unicodedata.east_asian_width(c) in 'WFA' else 1 for c in s)

def measure(raw):
    """(displayed chars, lines of the longest variant, widest line in cells, has variables)."""
    toks = g.parse(raw)
    chars, var = 0, False
    lines, cur, w, maxw, maxl = 1, 0, 0, 0, 0
    kata = False
    for t in toks:
        k = t[0]
        if k == 'text':
            s = g.kana(t[1], kata)
            chars += len(s); w += cells(s)
            continue
        if k == 'esc' and t[3] is None:
            kata = t[2] in (0x4B, 0x6B)
            continue
        kata = False
        if k == 'nl':
            maxw = max(maxw, w); w = 0; lines += 1
        elif k == 'end':
            maxw = max(maxw, w); maxl = max(maxl, lines); w = 0; lines = 1
        elif k == 'val' and t[1][0][1] != 0x8C:
            var = True; w += 6           # nominal width of an inserted name
    return chars, maxl, maxw, var

def main():
    jp = g.load('jp', 'M_MSG')
    al = [l.rstrip('\n').split('\t') for l in open(os.path.join(g.OUT, 'align.tsv'))][1:]
    puk = [a[2] == '-' for a in al]
    seen = set()
    rows, tot = [], collections.Counter()
    grp = collections.defaultdict(collections.Counter)
    for (a, group, label, shape), (b, _, _, _) in zip(R, R[1:]):
        n = b - a
        ne = uniq = chars = uchars = pk = pkc = byt = scr = pure = 0
        ws, ls = [], []
        for i in range(a, b):
            raw = jp[i]
            byt += len(raw)
            if len(raw) <= 3:
                continue
            ne += 1
            c, l, w, var = measure(raw)
            if c == 0:
                pure += 1
            chars += c
            ws.append(w); ls.append(l)
            scr += any(t[0] in ('if', 'skip', 'jump', 'call') for t in g.parse(raw))
            reading = raw[:2] == b'\x1bk'
            if raw not in seen:
                seen.add(raw)
                if not reading and c:
                    uniq += 1; uchars += c
            if puk[i]:
                pk += 1; pkc += c
        ws.sort(); ls.sort()
        med = lambda v: v[len(v) // 2] if v else 0
        rows.append((a, b - 1, n, ne, byt, chars, uniq, uchars, pk, pkc, scr, pure, med(ws), max(ws or [0]), med(ls), max(ls or [0]), group, shape, label))
        for k, v in zip(('n', 'ne', 'bytes', 'chars', 'uniq', 'uchars', 'puk', 'pukchars'), (n, ne, byt, chars, uniq, uchars, pk, pkc)):
            grp[group][k] += v; tot[k] += v
    with open(os.path.join(g.OUT, 'ranges_jp.tsv'), 'w', encoding='utf-8') as f:
        f.write('first\tlast\tstrings\tnon_empty\tbytes\tjp_chars\tunique_to_translate\tunique_chars\tpuk_only\tpuk_only_chars\tscripted\tcodes_only\twidth_median\twidth_max\tlines_median\tlines_max\tgroup\tshape\tlabel\n')
        for r in rows:
            f.write('\t'.join(map(str, r)) + '\n')
    print('group      strings non-empty   bytes  jpchars  unique  uniqchars  puk-only  pukchars')
    for k, c in list(grp.items()) + [('TOTAL', tot)]:
        print('%-10s %7d %9d %7d %8d %7d %10d %9d %9d' % (k, c['n'], c['ne'], c['bytes'], c['chars'], c['uniq'], c['uchars'], c['puk'], c['pukchars']))

if __name__ == '__main__':
    main()
