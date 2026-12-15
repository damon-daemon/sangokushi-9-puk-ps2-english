"""elf2_ctx.py before after site [site..]: compact disassembly windows around sites (JP)."""
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, r5900, md
im = Img('jp'); b, a = int(sys.argv[1]), int(sys.argv[2])
for s in sys.argv[3:]:
    s = int(s, 16); print('--- %x' % s)
    for va in range(s - 4 * b, s + 4 * a + 4, 4):
        w = im.word(va); x = r5900(w)
        if not x:
            i = next(md.disasm(struct.pack('<I', w), va), None); x = (i.mnemonic, i.op_str) if i else ('.word', '%08x' % w)
        if w == 0: continue
        print('%x %s %s' % (va, x[0], x[1].replace('$', '').replace(' ', '')))
