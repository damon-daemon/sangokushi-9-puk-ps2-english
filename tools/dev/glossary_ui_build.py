"""UI glossary, step 3: binding English for every collected term (glossary_ui_collect.rows()) from the
table in glossary_ui_terms.py; writes
  notes/glossary_ui.tsv        src key jp us en short conf kind note   (JP order per source)
  notes/glossary_ui.md         readable glossary (head sections are hand-written in HEAD below)
  build/glossary/ui_msg.txt    tl batch, M_MSG term strings (not applied)
  build/glossary/ui_elf.txt    tl/elfstr lines, ELF term strings + sure formats (not applied)
usage: glossary_ui_build.py [--check]   (--check: report unmatched strings, write nothing)"""
import sys, os, re, collections
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import ROOT
import glossary_ui_collect as C
import glossary_ui_terms as TT

TOPICS = collections.OrderedDict([
    ('sys', 'System, buttons, save / load'), ('cmd', 'Command names'), ('dlg', 'Command dialogs'),
    ('mil', 'Military, battle, tactics'), ('dip', 'Diplomacy'), ('per', 'Personnel, posts'),
    ('plot', 'Plots and events (choices, city features, disasters)'), ('stat', 'Stats and column headers'),
    ('enum', 'Status words and enumerations'), ('date', 'Dates, units, number formats'),
    ('opt', 'Options, game setup, title menu'), ('edit', 'Editors (title menu and PUK)'),
    ('help', 'Help-glossary titles (only where the title differs from the term)'),
    ('event', 'Events and BGM'), ('tuto', 'Tutorial chapter cards and hint titles'),
    ('name', 'Names in the ELF (item / scenery names with colour codes)'), ('data', 'Debug / data-table field names'),
])

# ELF strings that are sentences or developer messages (kind sent, no English here)
SENT_ELF = {'e452a40', 'e453210', 'e453960', 'e453980', 'e4539b0', 'e4539d0', 'e453a00', 'e453a20', 'e453a60',
            'e453a80', 'e453ab0', 'e453ae0', 'e453b00', 'e453b20', 'e453b40', 'e453b60', 'e454ed0', 'e454ef0',
            'e45c8f0', 'e45d100', 'e45d4a0', 'e460320', 'e4603e0', 'e460410',
            'e461bc0', 'e461c30', 'e461d00', 'e461dd0'}
SENT_MSG = {10182, 10217}
SENT_NOTE = {'e461bc0': 'name-entry grid (redo with the English name entry)', 'e461c30': 'name-entry grid',
             'e461d00': 'name-entry grid', 'e461dd0': 'name-entry grid (Latin page)',
             'e460320': 'developer message', 'e4603e0': 'developer message', 'e460410': 'developer message',
             'e45d100': 'debug message', 'e45d4a0': 'debug message'}
# formats not in the table (key -> English, sure?)
FORMATS = {'e453510': ('\\e[30mArrival\\e[7m %3d\\e[30m days\\e[m', False),
           'e453530': ('\\e[30mArrival     days\\e[m', False),
           'e454fc0': ('%d', False), 'e4557a0': (', %d other forces', True), 'e4557b8': ('%d officers', True),
           'e453c00': ('Repute +100', True)}
FORMAT_NOTE = {'e453510': 'ESC colour codes: hand edit in tl/elfstr (padding must match e453530)',
               'e453530': 'ESC colour codes; blank cell for the number',
               'e454fc0': '人 count; US "%dP" (context unknown: check on screen)',
               'e4557a0': 'US ", %d forces"', 'e4557b8': 'US "%d Officers"'}
ROWHEAD = {9972, 9991, 10056, 10152, 10213, 10222, 10263, 10276, 10291, 10304}
GAIJI = {'e453560', 'e4547d8', 'e4547e0', 'e4547e8', 'e4547f0'}

def table():
    d = {}
    for t, j, e, s, n in TT.table():
        k = 'help:' + j if t == 'help' and not j.startswith(('@', 'e4')) else j
        if k in d:
            if d[k][1] != e:
                raise SystemExit('conflict %s: %s / %s' % (k, d[k][1], e))
            continue
        d[k] = (t, e, s, n)
    return d

def strip_card(s):
    m = re.fullmatch(r'\\n\s*(.*?)\s*\\n', s)
    return m.group(1) if m else s

def us_norm(s):
    return re.sub(r'[^a-z0-9%]', '', re.sub(r'\{esc[^}]*\}|\x1b\[[0-9;]*[a-z]', '', s.lower()))

def resolve(r, d):
    """-> (en, short, topic, note, kind, tablekey) or None."""
    k = r['norm'].replace('\x1b', '\\e')
    if r['group'] in ('card', 'tuto'):
        k = strip_card(k)
    if r['src'] == 'elf' and r['key'] in SENT_ELF or r['src'] == 'msg' and r['id'] in SENT_MSG:
        return ('', '', 'sent', SENT_NOTE.get(r['key'], 'sentence'), 'sent', None)
    if r['key'] in FORMATS:
        return (FORMATS[r['key']][0], '', 'date', FORMAT_NOTE.get(r['key'], ''), 'format', None)
    if r['key'] in GAIJI:
        return ('', '', 'sys', 'pad-button gaiji: keep', 'term', None)
    m = re.fullmatch(r'勢力(\d+)(友好|親密)', k)
    if m:
        return ('Force %s %s' % (m.group(1), 'Relations' if m.group(2) == '友好' else 'Rapport'), '', 'data',
                'debug label', 'term', '勢力N' + m.group(2))
    if r['group'] == 'kana':
        return (None, '', 'help', '', 'term', 'kana')
    grp = {'label': 'label', 'elf': 'elf'}.get(r['group'], r['group'])
    for cand in (('@%s' % r['key']) if r['src'] == 'msg' else r['key'], '%s:%s' % (grp, k),
                 'help:' + k if r['group'] == 'help' else None, k):
        if cand and cand in d:
            t, e, s, n = d[cand]
            kind = 'name' if t == 'name' else 'format' if '%' in e else 'term'
            return (e, s, t, n, kind, cand)
    return None

def us_variants(note):
    return re.findall(r'"([^"]+)"', note)

def conf_of(r, en, note, usm):
    if r['src'] == 'msg' and r['group'] == 'kana':
        return 'sure'
    if not r['us'].strip():
        return 'none'
    ok = {us_norm(en)} | {us_norm(v) for v in us_variants(note)}
    if us_norm(r['us']) in ok or any(us_norm(r['us']).startswith(x) and x for x in ok if len(x) > 3):
        return 'sure'
    if r['src'] == 'msg':
        us, _ = usm
        u = r.get('usid')
        if u is not None:
            for dlt in range(-6, 7):
                if dlt and us_norm(us.get(u + dlt, '')) in ok:
                    return 'likely'
        return 'likely' if r['usconf'] in ('A', 'B') else 'guess'
    return 'likely'

def build(check=False):
    d = table()
    usm = C.us_msg()
    names = {int(l[1:]) for l in open(os.path.join(ROOT, 'build/glossary/names.txt')) if l.startswith('@')}
    out, miss, used = [], [], collections.OrderedDict()
    # kana index: letters as the US relabelled them (see HEAD)
    for r in C.rows():
        res = resolve(r, d)
        if res is None:
            miss.append(r)
            continue
        en, short, topic, note, kind, tk = res
        if tk == 'kana':
            en, note = r['us'].strip(), 'index letter; US relabelled A-Z (see help-index section)'
        conf = conf_of(r, en, note, usm) if kind != 'sent' else ('likely' if r['us'].strip() else 'none')
        if r['group'] in ('card', 'tuto') and r['jp'].startswith('\\n'):
            en_out = '\\n' + en + '\\n'
        elif r['src'] == 'msg' and r['jp'].startswith('<k>'):
            en_out = en
        else:
            en_out = en
        out.append(dict(r, en=en_out, short=short, conf=conf, kind=kind, note=note, topic=topic, tk=tk))
        if tk and tk != 'kana':
            used.setdefault(tk, []).append(out[-1])
    if check or miss:
        for r in miss:
            print('MISS', r['src'], r['key'], r['group'], repr(r['norm'])[:60], r['us'][:30])
        if check:
            return
    write_tsv(out)
    write_batches(out, names)
    write_md(out, used, d)
    c = collections.Counter((x['src'], x['kind'], x['conf']) for x in out)
    for k in sorted(c):
        print(k, c[k])

def esc(s):
    return s.replace('\x1b', '\\e').replace('\n', '\\n').replace('\t', ' ')

def write_tsv(out):
    with open(os.path.join(ROOT, 'notes/glossary_ui.tsv'), 'w', encoding='utf-8') as f:
        f.write('src\tkey\tjp\tus\ten\tshort\tconf\tkind\tnote\n')
        for src in ('elf', 'msg'):
            for x in sorted((x for x in out if x['src'] == src), key=lambda x: x['id']):
                f.write('\t'.join([src, x['key'], esc(x['jp']), esc(x['us'].strip()), esc(x['en']), x['short'],
                                   x['conf'], x['kind'], x['note']]) + '\n')

def write_batches(out, names):
    with open(os.path.join(ROOT, 'build/glossary/ui_msg.txt'), 'w', encoding='utf-8') as f:
        f.write('# UI glossary terms for M_MSG (tools/dev/glossary_ui_build.py); not applied\n')
        for x in sorted((x for x in out if x['src'] == 'msg'), key=lambda x: x['id']):
            if x['id'] in names or x['kind'] == 'sent' or not x['en'] or x['group'] == 'kana' or x['id'] in ROWHEAD:
                continue
            f.write('@%d\n%s\n' % (x['id'], x['en']))
    with open(os.path.join(ROOT, 'build/glossary/ui_elf.txt'), 'w', encoding='utf-8') as f:
        f.write('# UI glossary terms for ELF strings (tools/dev/glossary_ui_build.py); not applied\n')
        for x in sorted((x for x in out if x['src'] == 'elf'), key=lambda x: x['id']):
            if x['kind'] == 'sent' or not x['en'] or '\\e' in x['en'] or '\x1b' in x['jp']:
                continue
            if x['kind'] == 'format' and not (x['key'] not in FORMATS or FORMATS[x['key']][1]):
                continue
            if x['kind'] == 'format' and sorted(re.findall(r'%-?\d*[ds]', x['jp'])) != sorted(re.findall(r'%-?\d*[ds]', x['en'])):
                continue
            # '=' (keep) in the term table = '-' in tl/elfstr
            f.write('%s\t%s\n' % (x['key'], '-' if x['en'] == '=' else x['en']))

HEAD = r"""# UI glossary (Sangokushi IX PUK -> English)

Binding UI terms for labels, buttons, menus, column headers, status words, help-glossary titles,
tutorial titles, events and BGM names. Data names (officers, places, tactics, formations, structures,
items, ranks...) are in notes/glossary_data.md; policy and style in notes/glossary.md (both binding).
Generated by tools/dev/glossary_ui_build.py from the table in tools/dev/glossary_ui_terms.py (edit the
table, rerun). Per-string list: notes/glossary_ui.tsv. Batches (not applied): build/glossary/ui_msg.txt
(`tl.py apply msg`), build/glossary/ui_elf.txt (tl/elfstr format).

## Method

- ELF: the 1,145 `ui` strings of script/elfstr.json. The US ELF keeps the same source order of the UI
  string block (JP 0x452A10-0x456EA8 = US 0x3F3B70-0x3F80A8); pairs come from hand-checked positional runs
  (tools/dev/glossary_ui_elfalign.py SEGS), 958 strings paired. PUK-only blocks 0x458BE0+ and
  0x464AF0-0x465000 have no US counterpart.
- M_MSG: label tables 566-6032 (minus the name strings in build/glossary/names.txt), help-glossary titles
  9898-10544 / 10581-10775 (one-line strings up to 16 characters), kana index 10545-10580, events 8392-8405,
  BGM 8406-8429, event title cards 9116-9129, tutorial chapter cards and hint titles 10874-11421
  (tools/dev/glossary_ui_collect.py). US pairs from notes/survey/msg/align.tsv, which drifts near PUK
  inserts: every pair was checked by meaning; the help range 10738-10775 and the tutorial cards
  11053-11068 pair with unrelated US strings (marked guess).
- Each JP term was then given one English term (table), reused for every string with the same Japanese.
- conf (pairing of JP and US): **sure** = the US string is our term or the US variant named in the note;
  **likely** = pair from a checked run, US wording differs (or the US term sits a few ids away); **guess** =
  positional pair only, may be off; **none** = no US string (PUK only or US dropped it).
- kind: term / format (printf) / name / sent (sentence in a term range: left for the translation briefs).

## Counts

{STATS}

{UNIQ} distinct terms in the topic tables below; {PUK} of them PUK-only (no US string anywhere).

## US quirks found

- **軍師 = "Warlord"** in every menu and help page (it is the strategist / advisor; the US itself has
  "Advisor INT" for 軍師知力).
- One JP term, many US renderings: 特徴 = Stats / Weapon / Effects / Training; 委任 = District /
  Delegation / Normal; 耐久 = DEF / Defenses / Defense (and 守備 = Defense too); 商業 = Trade / Commerce;
  開墾 = Farm / Cultivate; 熟練 = Level / Experience / EXP; 状態 = Condition / State; 弩兵 = Bow / Archer;
  仕官 = Years / Service / Employment; 輸送 = Transport / Transfer.
- Clashes: 激励 and 鼓舞 both "Rally"; 落石 and 投石 both "Catapult"; 射台 and 井闌 both "Tower";
  我道 and 野望 both "Ambition"; 義理 "Duty" vs 忠義 "Duty"; 信用 "Trust" vs 民心 "Trust"; 進軍 "March" vs 出陣
  "March"; 前線 "Front" vs 前列 "Front"; 没収 "Seize" vs 施設攻略 "Seize"; 軍備 "Military" vs 軍事 "Military".
- Mistranslations: 造営 "Bargain", 教唆 kept as "Shield" (class 知識 "Protect"), 強襲 / 強攻 "Wood Ram" /
  "Steel Ram", 撤去 "Withdraw", 同討 "Subversion", 雲梯 "Bridge", 内政重視 "Fortify", 勧告 "Warn",
  標的 "Object", 一般人口 "Non D. Pool", 字 "Age" (the US removed courtesy names), 相国 / 大元帥 / 西域都護 =
  "Prime Minister" / "War Minister" / "Foreign Minister" (丞相 is already Prime Minister), 任免 "Commands",
  全選択 / 全解除 "Group" / "Ungroup", 大陸制覇型 / 国内繁栄型 "Expansion / Development Version".
- Typos: "Sieze" (施設攻略), "Runish" (処罰する), "Coloreed Facility", "Coalition Plug" / "Charm Plug"
  (フラグ = flag) in the debug labels.
- The US has strings the JP lacks (JAN-DEC, "1 day") and dropped JUMP; US event cards and BGM names are
  free renderings ("Wang's Plot", "A Prayer to Powers", "The Dethroned Emperor").

## Top deviations from the US

| JP | US | English | why |
|---|---|---|---|
| 軍師 | Warlord | Advisor | strategist, not a warlord |
| 任免 | Commands | Appoint | menu of appointments / rewards / dismissals |
| 委任 | District / Delegation / Normal | Delegate | one term for the command |
| 特徴 | Stats / Weapon / Effects / Training | Traits | one term |
| 耐久 | DEF / Defenses | Durability (DUR) | 守備 is Defense |
| 撤去 | Withdraw | Demolish | removes a structure |
| 激励 | Rally | Inspire | 鼓舞 is the tactic Rally |
| 勧告 | Warn | Ultimatum | call to surrender |
| 没収 | Seize | Confiscate | 施設攻略 is Seize |
| 標的 / 標的勢力 | Object | Enemy Target / Enemy Force | |
| 相国 | Prime Minister | Chancellor | 丞相 is Prime Minister |
| 大元帥 | War Minister | Generalissimo | head of the military |
| 西域都護 | Foreign Minister | Protector of the West | historical title |
| 字 | Age | Courtesy Name | courtesy names kept |
| 一般人口 | Non D. Pool | Civilians | |
| 我道 | Ambition | Own Way | 野望 is Ambition |
| 義理 | Duty / Obligation | Honor | 忠義 is Duty |
| 内政重視 | Fortify | Develop | district policy: domestic work |
| 処罰する | Runish | Punish | typo |
| 全選択 / 全解除 | Group / Ungroup | Select All / Clear All | |

(造営 Construct, 強襲 Boarding, 強攻 Storm Boarding, 落石 Rockfall, 射台 Platform, 無陣 Disarray: already in
glossary_data.md.) Every deviation is in the note column below ("US x").

## Help-glossary index (10545-10580)

- **JP**: the glossary is a list ordered by kana (gojuon). The ELF holds a static table of the body
  message ids in that order (u32 words at 0x493458; a 0 word means "the next entry has two body
  strings"; PUK entries 10621+ are interleaved in kana order; the tutorial-hint table follows at 11115).
  The index tabs are 36 strings 10545-10580, one kana each (ア イ オ カ キ ク ケ コ サ シ ス セ ソ タ チ ツ
  テ ト ナ ネ ノ ハ ヒ フ ヘ ホ ミ ム メ モ ヤ ユ ヨ ラ レ ロ: only kana that start an entry). Row headers
  ア行 9972, カ行 9991, サ行 10056, タ行 10152, ナ行 10213, ハ行 10222, マ行 10263, ヤ行 10276, ラ行 10291,
  ワ行 10304 sit between the entries. Which tab jumps to which entry is decided in code (not found yet).
- **US**: relabelled the tabs "A - I", "J - R", "S - Z", A..Z and 7 blanks, blanked the row headers, but
  **did not re-sort**: the US entries are still in kana order (9601 Hostile, 9603 Health, 9605 Balister,
  9607 Illusion = 険悪 健康 元戎 幻術), so its letters do not match the titles under them.
- **Recommendation**: re-sort at build time. Write the English titles, then rebuild the u32 table at
  0x493458 in alphabetical order of the English title (keep the 0 markers with their entries), turn the 10
  row headers into letter groups (or empty), and relabel the tabs with the Latin initials that occur, with
  the code that maps tab -> first entry patched to the new starts (needs a short ELF session: find the
  reader of 0x493458 and the tab handler). Until then the batch leaves 10545-10580 and the row headers out.
"""

def write_md(out, used, d):
    c = collections.Counter()
    for x in out:
        c[(x['kind'], x['conf'])] += 1
    terms = [x for x in out if x['kind'] != 'sent']
    uniq = {x['tk'] or x['key'] for x in terms}
    puk = [k for k, v in used.items() if all(not y['us'].strip() for y in v)]
    stats = ['| | elf | msg | all |', '|---|---|---|---|']
    for kind in ('term', 'format', 'name', 'sent'):
        for conf in ('sure', 'likely', 'guess', 'none'):
            a = sum(1 for x in out if x['kind'] == kind and x['conf'] == conf and x['src'] == 'elf')
            b = sum(1 for x in out if x['kind'] == kind and x['conf'] == conf and x['src'] == 'msg')
            if a or b:
                stats.append('| %s %s | %d | %d | %d |' % (kind, conf, a, b, a + b))
    stats.append('| **strings** | %d | %d | %d |' % (sum(x['src'] == 'elf' for x in out),
                                                    sum(x['src'] == 'msg' for x in out), len(out)))
    L = [HEAD.replace('{STATS}', '\n'.join(stats)).replace('{UNIQ}', str(len(uniq)))
         .replace('{PUK}', str(len(puk)))]
    L.append('\n## Glossary by topic\n\nUS = what the US release shows for the strings of this term (several = '
             'it varies; "-" = no US string: PUK only or not aligned). Short = form for a narrow cell.\n')
    by = collections.OrderedDict((t, []) for t in TOPICS)
    for k, v in used.items():
        t, e, s, n = d[k] if k in d else ('data', v[0]['en'], '', v[0]['note'])
        by.setdefault(t, []).append((k, v, e, s, n))
    for t, items in by.items():
        if not items:
            continue
        L.append('\n### %s\n\n| JP | US | English | short | note |\n|---|---|---|---|---|' % TOPICS.get(t, t))
        for k, v, e, s, n in items:
            usv = collections.Counter(re.sub(r'\{esc ?(\d+)\}b', '', y['us']).strip().replace('\\n', ' ')
                                      for y in v if y['us'].strip() and y['conf'] in ('sure', 'likely')
                                      and len(y['us']) < 40)
            us = ' / '.join(a for a, _ in usv.most_common(3)) or '-'
            jp = k.split(':', 1)[1] if ':' in k and not k.startswith('\\') else k
            if jp.startswith(('@', 'e4')):
                jp = '%s (%s)' % (v[0]['norm'], k)
            if k == '勢力N友好':
                jp, e = '勢力N友好 (1116-1165)', 'Force N Relations'
            if k == '勢力N親密':
                jp, e = '勢力N親密 (5182-5231)', 'Force N Rapport'
            if t == 'tuto' or k.startswith('event'):
                e = e
            L.append('| %s | %s | %s | %s | %s |' % (jp.replace('|', '/').replace('\\e', '\\\\e'),
                                                     us.replace('|', '/').replace('\x1b', ''),
                                                     e.replace('\\e', '\\\\e'), s, n.replace('|', '/')))
    sent = [x for x in out if x['kind'] == 'sent']
    L.append('\n## Sentences in the term ranges (not translated here)\n\n%d strings, kind `sent` in the tsv: %s.\n'
             % (len(sent), ', '.join(x['key'] for x in sent)))
    with open(os.path.join(ROOT, 'notes/glossary_ui.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')

if __name__ == '__main__':
    build('--check' in sys.argv)
