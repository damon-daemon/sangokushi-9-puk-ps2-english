"""elf2_class.py NAME.. : runtime-class record -> GetRuntimeClass fn -> vtable (word pointing at that fn) -> code refs to the vtable (ctor/dtor).
Prints the vtable's function words too (V=1 env)."""
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img
from elf_funcs import funcs, fn_of
from elf_x import allrefs
im = Img('jp'); starts, calls = funcs(im)
rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(os.path.dirname(__file__), '../../notes/survey/elf/classes_jp.tsv'))][1:]
for name in sys.argv[1:]:
    for r in rows:
        if r[0] != name: continue
        for rec in r[2].split():
            rec = int(rec, 16)
            size = im.word(rec + 4)
            getters = [x for x in allrefs(im, rec, rec + 1) if x[2] == 'code']
            for g in getters:
                f = fn_of(starts, g[0])
                vt = [x[0] for x in allrefs(im, f, f + 1) if x[2] == 'ptr' and x[0] >= 0x477000]
                for v in vt:
                    # vtable start: walk back to find the address that code references
                    cands = [x for x in allrefs(im, v - 0x10, v + 4) if x[2] == 'code']
                    print('%s rec %x size %x getter %x vtslot %x ctor/dtor refs: %s' % (name, rec, size, f, v,
                          ' '.join('%x(fn %x)->%x' % (c[0], fn_of(starts, c[0]) or 0, c[1]) for c in cands)))
                    if os.environ.get('V'):
                        a = v - 8; out = []
                        while im.word(a) == 0 or 0x100000 <= im.word(a) < 0x3F0000:
                            out.append('%x' % im.word(a)); a += 4
                            if len(out) > 80: break
                        print('   vt from %x: %s' % (v - 8, ' '.join(out)))
            if not getters: print(name, 'rec %x size %x: no getter' % (rec, size))
