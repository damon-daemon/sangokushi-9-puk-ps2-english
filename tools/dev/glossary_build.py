#!/usr/bin/env python3
"""Binding English terms for the names of the game data (phase 1 session 7).

Reads notes/survey/msg/glossary_seed.tsv (JP -> official US term, aligned by the msg survey),
script/msg/M_MSG.json (Japanese), notes/survey/msg/m_msg_us.tsv (US per-field names) and the
San11 project (rank titles, officer / courtesy names), applies our corrections (tables below) and
writes

    notes/glossary_data.md          the binding table: id, JP, US, English, note   [git-ignored]
    build/glossary/names.txt        tl batch (@id + English) -> `tl.py apply msg` it

Terms only: no sentence of the US release is used. Readings (kana sort keys) are not written:
see notes/glossary.md "Readings". Scenario titles and descriptions are left to the translators.

Courtesy names and the PUK random-name tables (no US text) are romanised syllable by syllable:
a kanji -> pinyin map learnt from the San11 + US officer names (same character, same reading in
those names), pypinyin (.venv) where the map has nothing.
"""
import collections, functools, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S11 = os.path.expanduser('~/Projects/sangokushi_11_puk_translation')
SEED = os.path.join(ROOT, 'notes', 'survey', 'msg', 'glossary_seed.tsv')
US_TSV = os.path.join(ROOT, 'notes', 'survey', 'msg', 'm_msg_us.tsv')
OUT_MD = os.path.join(ROOT, 'notes', 'glossary_data.md')
OUT_TL = os.path.join(ROOT, 'build', 'glossary', 'names.txt')

# ---------------------------------------------------------------- corrections (by JP index)

PEOPLES = {'Wu Wan': 'Wuwan', 'Shan Yue': 'Shanyue', 'Nan Man': 'Nanman'}

PROVINCE = {164: ('Tribes', 'US "Yi Min" (romanised 異民 = foreign peoples)')}

# Area names: US "Dai- fang" -> "Dai Fang" (one word per syllable, as the cities); these differ.
AREA = {
    '壷関': ('Hu Gate', 'US "Hu"'), '虎牢関': ('Hu Lao Gate', 'US "Hu- lao"'),
    '潼関': ('Tong Gate', 'US "Tong"'), '武関': ('Wu Gate', 'US "Wu"'),
    '陽平関': ('Yang Ping Gate', 'US "Yang- ping"'), '葭萌関': ('Jia Meng Gate', 'US "Jia- meng"'),
    '<g F06A>水関': ('Fu Shui Gate', 'US "Fu- shui"'), '子午谷': ('Zi Wu Valley', 'US "Ziwu- gu"'),
    '五丈原': ('Wu Zhang Plains', 'US "Wuzhang- yuan"'), '定軍山': ('Mt. Ding Jun', 'US "Dingjun- shan"'),
    '鳥鼠山': ('Mt. Niao Shu', 'US "Wushu- shan" (鳥 = niao)'), '東阿': ('Dong E', 'US "Dong- a"'),
    '曲阿': ('Qu E', 'US "Qu- a"'), '頓丘': ('Dun Qiu', ''),
}
SECTOR_DIR = {'東': 'E', '西': 'W', '南': 'S', '北': 'N', '南東': 'SE', '南西': 'SW', '北東': 'NE',
              '北西': 'NW', '中央': 'Mid'}

CITY = {}            # peoples only (PEOPLES)

TACTIC = {
    1281: ('Construct', 'US "Bargain" (造営: building costs less)'),
    1323: ('Boarding', 'US "Wood Ram" (強襲: navy boarding attack)'),
    1326: ('Storm Boarding', 'US "Steel Ram" (強攻: stronger 強襲)'),
    1341: ('Rockfall', 'US "Catapult" (落石: facility drops rocks; clashed with 投石)'),
    1344: ('Platform', 'US "Tower" (射台: facility range up; clashed with 井闌)'),
}
FORMATION = {
    5735: ('Disarray', 'US "Null" (無陣: broken formation)'),
    5696: ('Transport', 'US "Transports"'),
}
ITEM = {
    1418: ('Blue Dragon', 'US "Black Dragon" (青龍; RTK XI "Blue Dragon")'),
    1448: ('Throwing Blade', 'US "Throwing blade"'),
    1502: ('Annals of Lu Buwei', 'US "Lu Zhi\'s Annals"'),
    1508: ('Analects', 'US "Confucius" (論語)'),
    1564: ('He Shi Jade', 'US "He\'s Jade"'),
    1584: ('Abacus', 'US "Abascus"'),
    1586: ('Wine Cup', 'US "Wine Urn" (酒盃)'),
    1596: ('Zither', 'US "Koto" (Japanese)'),
    1598: ('Kusanagi Sword', 'US "Sword of the Avatar" (神剣草薙)'),
    1608: ('Ginseng', 'US "Mandrake" (朝鮮人参)'),
}
COURT = {1791: ('Grand Marshal', 'US "Chancellor" (clashed with the rank 光禄勲)'),
         1795: ('Household General', 'US "Regent" (中郎将 is a general\'s title)')}
KINGDOM = {5642: ('Han', 'US "Zhou" (韓)'), 5624: ('Yellow Turbans', 'US "Yellow Turban"')}
STRUCTURE = {}
# terrain 706-722 (JP -> (English, note)); US index = JP - 64
TERRAIN = {'森': ('Forest', ''), '岩': ('Hills', ''), '土': ('Barren', 'US "Desert"'),
           '草': ('Plains', ''), '土草': ('Barren Plains', 'US "Dirt Plains"'),
           '草森': ('Light Forest', 'US "Grass Forest"'), '湿地': ('Swamp', ''),
           '土湿': ('Mudflat', 'US "Dirt Swamp"'), '草湿': ('Marsh', 'US "Grass Swamp"'),
           '浅瀬': ('Shallows', ''), '水': ('Water', ''), '橋': ('Bridge', ''),
           '水辺': ('Riverbank', 'US "Water Area"'), '岩草': ('Rocky Plains', 'US "Hill Grass"'),
           '岩土': ('Rocky Ground', 'US "Hill Dirt"'), '水弐': ('Water 2', ''), '水参': ('Water 3', '')}

# Ranks: the RTK XI terms of the San11 glossary by Japanese title (decision 3); San9-only titles:
RANK_NEW = {'威東将軍': 'E Off. (might)', '威南将軍': 'S Off. (might)', '威西将軍': 'W Off. (might)',
            '威北将軍': 'N Off. (might)', '光禄大夫': 'Court Counselor'}
# Top tier: RTK XI terms are wrong there (大都督 "Minister", 車騎将軍 "Marshal"); US RTK IX where sound.
RANK_TOP = {'丞相': 'Prime Minister', '司空': 'Minister of Works', '太尉': 'Supreme Commander',
            '司徒': 'Minister of Interior', '大都督': 'Grand Commander', '衛将軍': 'Guard General',
            '驃騎将軍': 'Cavalry General', '車騎将軍': 'Chariot General'}
# 校尉: RTK XI "Officer" for all eight -> "Colonel" (San11 wave D prose term).

# Officers by officer number: (surname, given name); '' = no given name (no space, no token).
OFFICER = {
    3: ('Yin', 'Shang'), 61: ('E', 'Huan'),
    97: ('Guanqiu', 'Jian'), 98: ('Guanqiu', 'Xiu'), 99: ('Guanqiu', 'Dian'),
    152: ('Yan', 'Yu'), 270: ('Zhuge', 'Ke'), 285: ('Shen', 'Yi'), 288: ('Shen', 'Dan'),
    294: ('Sui', 'Gu'), 298: ('Sheng', 'Man'), 306: ('Shan', 'Jing'), 328: ('Cao', 'Chong'),
    369: ('Taishi', 'Xiang'), 483: ('Dong', 'Chao'), 484: ('Dong', 'Tuna'), 524: ('Fu', 'Shiren'),
    538: ('Pang', 'Xi'), 545: ('Mu', 'Shun'), 547: ('King Mulu', ''), 553: ('Mao', 'Jiong'),
    645: ('Leng', 'Bao'), 726: ('Yang', 'Dayan'), 728: ('Gao', 'Changgong'), 734: ('Genghis', 'Khan'),
    650: ('Wo', 'Queen'), 651: ('Wo', 'Priestess'), 652: ('Wo', 'Minister'), 653: ('Wo', 'Captain'),
    654: ('Wo', 'Officer'),
    655: ('Wuwan', 'King'), 656: ('Wuwan', 'Chieftain'), 657: ('Wuwan', 'Leader'),
    658: ('Wuwan', 'Commander'), 659: ('Wuwan', 'Officer'),
    660: ('Qiang', 'King'), 661: ('Qiang', 'Minister'), 662: ('Qiang', 'Marshal'),
    663: ('Qiang', 'Chief'), 664: ('Qiang', 'Officer'),
    665: ('Shanyue', 'King'), 666: ('Shanyue', 'Champion'), 667: ('Shanyue', 'Hero'),
    668: ('Shanyue', 'Warrior'), 669: ('Shanyue', 'Officer'),
    670: ('Nanman', 'King'), 671: ('Nanman', 'Chieftain'), 672: ('Nanman', 'Shaman'),
    673: ('Nanman', 'Lieutenant'), 674: ('Nanman', 'Officer'),
    675: ('Emperor Ling', ''), 676: ('Emperor Shao', ''), 677: ('Emperor Xian', ''),
    693: ('Thief', ''), 694: ('Official', ''), 695: ('Soldier', ''), 696: ('Man', ''),
    697: ('Woman', ''), 698: ('Old Man', ''), 699: ('Child', ''),
    700: ('Lady Zou', ''), 701: ('Lady Zhen', ''), 705: ('Lady Fan', ''),
}
OFFICER_NOTE = {
    3: 'US "Yi Shang"', 97: 'US "GuanQiu"', 98: 'US "GuanQiu"', 99: 'US "GuanQiu"', 152: 'US "Yan Xing"',
    270: 'US "Zhuge Luo"', 285: 'US "Ying Yi"', 288: 'US "Ying Dan"', 294: 'US "Gui Gu"',
    298: 'US "Cheng Man"', 306: 'US "Shan Shan"', 328: 'US "Cao Choun"', 369: 'US "Taishi Heng"',
    483: 'US "Dong Zhao"', 484: 'US "Dong Tu Na"', 524: 'US "FuShi Ren"', 538: 'US "Pang Yi"',
    545: 'US "Mu Shuen"', 547: 'US "King" + "Mulu"', 553: 'US "Mao Jiung"', 645: 'US "Ling Bao"',
    726: 'US "Yang Daiyan"', 728: 'US "Gao Zhanggong"', 734: 'US "Chengji Sihan"',
    652: 'US "Wo Shogun" (大夫)', 653: 'US "Wo Samurai" (卑狗)', 656: 'US "Lord" (大人)',
    657: 'US "Captain" (率衆)', 658: 'US "Marshal" (都督)', 662: 'US "Lord" (元帥)',
    666: 'US "Master" (猛者)', 668: 'US "Lord" (戦士)', 669: 'US "Chief" (武将)', 671: 'US "Lord" (洞主)',
    672: 'US "Master" (方士)', 673: 'US "Chief" (副将)', 675: 'US "Emperor" + "Ling"',
    693: 'US "Thieves"', 695: 'US "Troops"', 696: 'US "Male"', 697: 'US "Female"', 698: 'US "Old" + "man"',
    700: 'US "Mistress Zou"', 701: 'US "Mistress Zhen"', 705: 'US "Mistress Fan"',
}
# Readings the romaniser picks wrong (heteronyms)
CHAR = {'其': 'qi', '紅': 'hong', '莉': 'li', '柏': 'bai'}

# Courtesy names that the romaniser gets wrong (JP -> English)
COURTESY = {'子<g F09D>': 'Zichi', '子<g F07A>': 'Zihuang',
            '儁艾': 'Junyi'}              # Zhang He: 儁乂 (Koei writes 艾)     # Qin Mi, Quan Cong

# ---------------------------------------------------------------- data

def load():
    jp = [r['jp'].replace('<end>', '') for r in json.load(open(os.path.join(ROOT, 'script', 'msg', 'M_MSG.json'), encoding='utf-8'))]
    us = []
    for line in open(US_TSV, encoding='utf-8'):
        k, _, v = line.rstrip('\n').partition('\t')
        us.append(v.replace('{end}', ''))
    seed = [l.rstrip('\n').split('\t') for l in open(SEED, encoding='utf-8')][1:]
    return jp, us, seed

def chars(s):
    return re.findall(r'<g [0-9A-F]+>|\{[0-9A-F]{2}\}\{[0-9A-F]{2}\}|\{[0-9A-F]{2}\}.|[^<>{}]', s)

PY_INIT = '(?:zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])?'
PY_FIN = '(?:iang|iong|uang|ang|eng|ing|ong|ian|iao|uai|uan|ai|ei|ao|ou|an|en|in|un|ia|ie|iu|ua|uo|ue|ui|er|a|e|i|o|u|v)'
SYL = re.compile(PY_INIT + PY_FIN)

def syllables(en):
    en = en.lower().replace("'", '').replace('-', '')
    @functools.lru_cache(None)
    def f(i):
        if i == len(en):
            return []
        for n in range(6, 0, -1):
            if SYL.fullmatch(en[i:i + n]):
                r = f(i + n)
                if r is not None:
                    return [en[i:i + n]] + r
        return None
    return f(0) if en else None

class Romaniser:
    """kanji -> pinyin learnt from names with the same number of kanji and syllables."""
    def __init__(self):
        self.map = collections.defaultdict(collections.Counter)

    def learn(self, j, e):
        c, s = chars(j), syllables(e)
        if s and len(s) == len(c):
            for a, b in zip(c, s):
                self.map[a][b] += 1

    def char(self, c):
        if c in CHAR:
            return CHAR[c]
        cand = self.map.get(c)
        py = set()
        try:
            import pypinyin
            u = c
            if c.startswith('{'):
                u = bytes(int(x, 16) for x in re.findall(r'\{([0-9A-F]{2})\}', c)) + \
                    re.sub(r'\{[0-9A-F]{2}\}', '', c).encode('cp932')
                u = u.decode('cp932')
            if len(u) == 1:
                for p in pypinyin.pinyin(u, style=pypinyin.Style.NORMAL, heteronym=True)[0]:
                    py.add(p.replace('v', 'u').replace('ü', 'u'))
        except ImportError:
            pass
        if cand:
            both = [(n, s) for s, n in cand.items() if s in py]
            if both:
                return max(both)[1]
            if not py:                       # gaiji: only the names know it
                return cand.most_common(1)[0][0]
        if py:
            import pypinyin
            return pypinyin.lazy_pinyin(u, style=pypinyin.Style.NORMAL)[0].replace('v', 'u')
        raise KeyError(c)

    def word(self, j):
        out = ''
        for k, c in enumerate(chars(j)):
            s = self.char(c)
            if k and s[0] in 'aeo':
                out += "'"
            out += s
        return out[:1].upper() + out[1:]

def san11():
    """{(surname JP, given JP): (surname, given, courtesy)}, rank titles {JP: English}."""
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(S11, 'notes', 'survey', 'data', 'glossary_officers.tsv'), encoding='utf-8')]
    nm = {}
    for f in ('names.txt', 'azana.txt'):
        for l in open(os.path.join(S11, 'tl', 'data', f), encoding='utf-8'):
            if l.startswith('officer.'):
                k, v = l.rstrip('\n').split('\t')
                nm[k] = v
    off = {}
    for r in rows:
        i = r[0]
        off[(r[1], r[2])] = (r[3] if len(r) > 3 else '', nm.get('officer.%s.surname' % i, ''),
                             nm.get('officer.%s.given' % i, ''), nm.get('officer.%s.azana' % i, ''))
    ranks, sec = {}, None
    for l in open(os.path.join(S11, 'notes', 'glossary_data.md'), encoding='utf-8'):
        if l.startswith('## '):
            sec = l[3:].strip()
        elif sec == 'Court titles' and l.startswith('| ') and l.split('|')[1].strip().isdigit():
            c = [x.strip() for x in l.split('|')]
            ranks[c[2]] = c[3]
    return off, ranks

# ---------------------------------------------------------------- build

def main():
    jp, us, seed = load()
    off11, ranks11 = san11()
    rom = Romaniser()
    for (sj, gj), (cj, s, g, c) in off11.items():
        rom.learn(sj, s); rom.learn(gj, g)
        if cj:
            rom.learn(cj, c)
    for r in seed:
        if r[0] == 'officer':
            j, u = int(r[1]), int(r[2])
            rom.learn(jp[j], us[u].strip()); rom.learn(jp[j + 1], us[u + 1].strip())

    rows = collections.defaultdict(list)       # section -> (id, jp, us, en, note)
    out = {}                                    # id -> English
    def put(sec, i, en, note='', usv=None):
        u = usv if usv is not None else ''
        rows[sec].append((i, jp[i], u, en, note))
        out[i] = en

    by_type = collections.defaultdict(list)
    for r in seed:
        by_type[r[0]].append(r)

    for r in by_type['province']:
        i = int(r[1]); en, note = PROVINCE.get(i, (r[5], ''))
        put('Provinces', i, en, note, r[5])
    area_en = {}
    for r in by_type['area']:
        i = int(r[1]); u = r[5]
        if jp[i] in AREA:
            en, note = AREA[jp[i]]
            if not note:
                note = 'US "%s"' % u
        else:
            en, note = ' '.join(p.strip().replace("'", '').capitalize() for p in u.split('-')), ''
        area_en[jp[i]] = en
        put('Areas', i, en, note, u)
    for i in range(5759, 6027):
        a, _, d = jp[i].partition('・')
        en = area_en[a] + (' ' + SECTOR_DIR[d] if d else '')
        put('Area sectors', i, en, '', '')
    for r in by_type['city']:
        i = int(r[1]); en = PEOPLES.get(r[5], r[5])
        put('Cities', i, en, 'US "%s"' % r[5] if en != r[5] else '', r[5])
    for r in by_type['structure']:
        i = int(r[1]); put('Structures', i, r[5], '', r[5])
    for i in range(706, 723):
        en, note = TERRAIN[jp[i]]
        put('Terrain', i, en, note, us[i - 64].strip())
    for r in by_type['tactic']:
        i = int(r[1]); en, note = TACTIC.get(i, (r[5], ''))
        put('Tactics', i, en, note, r[5])
    for r in by_type['formation']:
        i = int(r[1])
        if i >= 5738:
            continue                                   # field labels
        en, note = FORMATION.get(i, (PEOPLES.get(r[5], r[5]), ''))
        if en != r[5] and not note:
            note = 'US "%s"' % r[5]
        put('Formations / ships', i, en, note, r[5])
    for r in by_type['item']:
        i = int(r[1]); en, note = ITEM.get(i, (r[5], ''))
        put('Items', i, en, note, r[5])
    for r in by_type['court title']:
        i = int(r[1]); en, note = COURT.get(i, (r[5], ''))
        put('Court titles (ruler)', i, en, note, r[5])
    for r in by_type['rank']:
        i = int(r[1]); j = jp[i]
        if j in RANK_TOP:
            en = RANK_TOP[j]
            note = '' if en == r[5] else 'own (RTK XI "%s")' % ranks11.get(j, '-')
        elif j.endswith('校尉'):
            en, note = 'Colonel', 'RTK XI "Officer"'
        elif j in RANK_NEW:
            en, note = RANK_NEW[j], 'own (not in RTK XI)'
        elif j in ranks11:
            en, note = ranks11[j], ''
        else:
            en, note = r[5], 'US'
        put('Ranks', i, en, note, r[5])
    for r in by_type['kingdom']:
        i = int(r[1]); en, note = KINGDOM.get(i, (PEOPLES.get(r[5], r[5]), ''))
        if en != r[5] and not note:
            note = 'US "%s"' % r[5]
        put('Kingdoms', i, en, note, r[5])

    # officers
    for r in by_type['officer']:
        i, u = int(r[1]), int(r[2])
        n = int(r[8].split(';')[0][3:])
        s, g = us[u].strip(), us[u + 1].strip()
        if n in OFFICER:
            s, g = OFFICER[n]
        note = OFFICER_NOTE.get(n, '')
        cj = jp[i + 2]
        c = ''
        if cj:
            m = off11.get((jp[i], jp[i + 1]))
            if cj in COURTESY:
                c = COURTESY[cj]
            elif m and m[0] == cj and m[3]:
                c = m[3]
            else:
                c = rom.word(cj)
                note = (note + '; ' if note else '') + 'courtesy romanised'
        rows['Officers'].append((n, '%s %s%s' % (jp[i], jp[i + 1], ' (%s)' % cj if cj else ''),
                                 '%s %s' % (us[u].strip(), us[u + 1].strip()),
                                 '%s%s%s' % (s, ' ' + g if g else '', ' (%s)' % c if c else ''), note))
        out[i], out[i + 1] = s, g
        if cj:
            out[i + 2] = c
    # PUK random-name tables
    for i in list(range(14544, 14648)) + list(range(14752, 15227)):
        en = rom.word(jp[i])
        sec = 'PUK random surnames' if i < 14648 else 'PUK random given names'
        put(sec, i, en, '', '')

    # write
    os.makedirs(os.path.dirname(OUT_TL), exist_ok=True)
    with open(OUT_TL, 'w', encoding='utf-8') as f:
        f.write('# generated by tools/dev/glossary_build.py: edit its tables, not this file\n')
        for i in sorted(out):
            if not jp[i]:
                continue                                   # empty in the Japanese too
            f.write('@%d\n%s\n' % (i, out[i] if out[i] else '<empty>'))
    with open(OUT_MD, 'w', encoding='utf-8') as f:
        f.write('# Glossary data: names of the game data (generated)\n\n'
                'Generated by `tools/dev/glossary_build.py` (edit its tables, then rerun and `tl.py apply msg '
                'build/glossary/names.txt`). Binding for all translation. Policy: notes/glossary.md.\n'
                'Columns: message id (officers: officer number), JP, official US (RTK IX), our English, note.\n'
                'A note "US ..." marks a deviation from the US release.\n')
        for sec, rs in rows.items():
            f.write('\n## %s\n\n| id | JP | US | English | note |\n|---|---|---|---|---|\n' % sec)
            for r in rs:
                f.write('| %s |\n' % ' | '.join(str(x).replace('|', '/') for x in r))
    print('%d strings -> %s' % (len(out), OUT_TL))

if __name__ == '__main__':
    main()
