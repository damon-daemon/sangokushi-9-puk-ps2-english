"""Check your own disc image and create the working folder script/ from it.

script/ holds the Japanese text extracted from the disc, so it is generated on each machine
and never distributed. Run this once after cloning, then tools/build.py.

usage: .venv/bin/python tools/setup.py [clean.iso]
"""
import hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(__file__))
import filetable, iso, msgfile, msgscript

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'script')
CLEAN = os.path.join(ROOT, 'sangokushi_9_puk.iso')
CLEAN_SHA1 = '40d4915105bfb333db1435b48d667df02d24bc02'

def sha1(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        while chunk := f.read(1 << 24):
            h.update(chunk)
    return h.hexdigest()

def msg_json(name):
    return os.path.join(SCRIPT, 'msg', os.path.splitext(name)[0] + '.json')

def check_clean(path):
    digest = sha1(path)
    if digest != CLEAN_SHA1:
        sys.exit('%s: SHA-1 %s does not match the clean dump (%s)' % (path, digest, CLEAN_SHA1))

class Disc:
    """The clean disc: ELF, file table and members."""
    def __init__(self, path=CLEAN):
        self.path = path
        self.recs = iso.records(path)
        self.elf = iso.read_file(path, iso.ELF_NAME, self.recs)
        self.table = filetable.records(self.elf)

    def member(self, name):
        _, lba, n = self.table[name]
        return iso.read_sectors(self.path, lba, n * iso.SECTOR)

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else CLEAN
    check_clean(path)
    disc = Disc(path)
    os.makedirs(os.path.join(SCRIPT, 'msg'), exist_ok=True)
    for name in msgfile.FILES:                 # [{'id', 'jp'}], jp in the notation of msgscript.py
        rows = []
        for i, raw in enumerate(msgfile.strings(disc.member(name))):
            jp = msgscript.show(msgscript.tokens(raw))
            assert msgscript.compile(jp) == raw, (name, i)
            rows.append({'id': i, 'jp': jp})
        with open(msg_json(name), 'w', encoding='utf-8') as f:
            json.dump(rows, f, ensure_ascii=False, indent=0)
        print('%s: %d strings' % (name, len(rows)))
    print('script/ ready; now run tools/build.py')

if __name__ == '__main__':
    main()
