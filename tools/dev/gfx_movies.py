#!/usr/bin/env python3
"""Movies: read every PSS from the JP and US disc images by LBA (ELF file table), compare, probe with ffprobe and
write a contact sheet (12 frames spread over the movie) to notes/survey/gfx/movies/. Table -> movies.txt"""
import sys, os, hashlib, subprocess, json, tempfile
sys.path.insert(0, os.path.dirname(__file__))
import filetable
from PIL import Image
ISO = {'jp': 'sangokushi_9_puk.iso', 'us': os.path.expanduser('~/Games/ROMS/PS2/Romance of the Three Kingdoms IX (USA)/Romance of the Three Kingdoms IX (USA).iso')}
OUT = 'notes/survey/gfx/movies'; TMP = sys.argv[1]
def movies(which):
    return {s: (a, c) for t, s, a, b, c in filetable.table(which)[0] if s.upper().endswith('.PSS;1')}
def read(which, a, c):
    with open(ISO[which], 'rb') as f:
        f.seek(a * 2048); return f.read(c * 2048)
def sheet(path, name, dur):
    n = 12; frames = []
    for i in range(n):
        t = dur * (i + 0.5) / n
        fp = '%s/f_%d.png' % (TMP, i)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '%.2f' % t, '-i', path, '-frames:v', '1', '-vf', 'scale=320:-1', fp])
        if os.path.exists(fp): frames.append(Image.open(fp).convert('RGB')); os.remove(fp)
    if not frames: return
    w, h = frames[0].size
    im = Image.new('RGB', (4 * w, ((len(frames) + 3) // 4) * h))
    for i, f in enumerate(frames): im.paste(f, ((i % 4) * w, (i // 4) * h))
    im.save('%s/%s.jpg' % (OUT, name), quality=80)
def main():
    os.makedirs(OUT, exist_ok=True)
    mj, mu = movies('jp'), movies('us')
    rep = open(OUT + '/movies.txt', 'w')
    for s, (a, c) in mj.items():
        name = s.split('\\')[-1].split('.')[0]
        d = read('jp', a, c); h = hashlib.sha1(d).hexdigest()
        if s in mu:
            du = read('us', *mu[s]); same = 'identical' if du == d else 'DIFFERENT (US %d bytes)' % len(du)
        else: du = None; same = 'JP only'
        p = TMP + '/m.pss'; open(p, 'wb').write(d)
        pr = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_name,width,height,r_frame_rate', '-of', 'json', p], capture_output=True, text=True)
        try:
            j = json.loads(pr.stdout); dur = float(j['format'].get('duration', 0)); st = ' '.join('%s%s' % (x.get('codec_name'), (' %sx%s %s' % (x['width'], x['height'], x.get('r_frame_rate'))) if 'width' in x else '') for x in j['streams'])
        except Exception as e: dur = 0; st = 'ffprobe failed'
        sheet(p, name, dur or 60)
        if du is not None and du != d:
            open(p, 'wb').write(du); sheet(p, name + '_US', dur or 60)
        line = '%-10s lba %7d  %9d bytes  %6.1f s  %s  vs US: %s  sha1 %s' % (name, a, len(d), dur, st, same, h[:12])
        print(line); rep.write(line + '\n'); rep.flush(); sys.stdout.flush()
    for s in mu:
        if s not in mj: rep.write('US only: %s\n' % s)
main()
