"""ELF/overlay disassembly helpers for the survey (capstone MIPS, R5900).

Images: jp (SLPM_667.01), us (SLUS_208.79), ov1/ov2 (OVERLAY1/2.BIN, MWo3: whole file incl. 0x80 header is read to 0x1F3FF80).
  (San9: images jp = SLPM_656.73, us = SLUS_208.79; see also elf_x.py)
  refs IMG lo hi      lui+addiu/ori/load/store pairs and data words pointing into [lo, hi)
  dis IMG vaddr [n]   disassemble
  calls IMG vaddr     jal sites to vaddr
  find IMG hexbytes   byte search -> vaddrs
  str IMG vaddr       SJIS string at vaddr
usage: .venv/bin/python tools/dev/elf_mips.py dis jp 0x100008 40
"""
import os, struct, sys
import capstone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CODE_END = {'jp': 0x3F0000, 'us': 0x396000}
IMGS = {  # name: (path, file offset of image, vaddr, code end (survey))
    'jp': ('extract/jp/SLPM_656.73', 0x80, 0x100000, None),
    'us': ('extract/us/SLUS_208.79', 0x80, 0x100000, None),
}
md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS64 | capstone.CS_MODE_LITTLE_ENDIAN)
REG = ['zero', 'at', 'v0', 'v1', 'a0', 'a1', 'a2', 'a3', 't0', 't1', 't2', 't3', 't4', 't5', 't6', 't7',
       's0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 't8', 't9', 'k0', 'k1', 'gp', 'sp', 'fp', 'ra']

def s16(x):
    return x - 0x10000 if x & 0x8000 else x

def r5900(w):
    op, rs, rt, rd, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, w & 0xFFFF
    if op in (0x1E, 0x1F):
        return ('lq' if op == 0x1E else 'sq'), '$%s, %d($%s)' % (REG[rt], s16(imm), REG[rs])
    if op == 0 and (w & 0x3F) in (0x18, 0x19) and rd:
        return ('mult' if w & 1 == 0 else 'multu'), '$%s, $%s, $%s' % (REG[rd], REG[rs], REG[rt])
    if op == 0x1C:
        f = w & 0x3F
        name = {0x10: 'mfhi1', 0x12: 'mflo1', 0x18: 'mult1', 0x19: 'multu1', 0x1A: 'div1', 0x1B: 'divu1'}.get(f, 'mmi.%02x.%02x' % (f, (w >> 6) & 31))
        return name, '$%s, $%s, $%s' % (REG[rd], REG[rs], REG[rt])
    return None

class Img:
    def __init__(self, name):
        p, self.foff, self.base, _ = IMGS[name]
        self.name = name
        self.raw = open(os.path.join(ROOT, p), 'rb').read()
        self.d = self.raw[self.foff:]
        if name in ('jp', 'us'):
            fs, = struct.unpack_from('<I', self.raw, 52 + 16)
            self.d = self.d[:fs]
        self.end = self.base + len(self.d)
        self.code_end = CODE_END.get(name) or self.end

    def word(self, va):
        return struct.unpack_from('<I', self.d, va - self.base)[0]

    def has(self, va):
        return self.base <= va < self.end

    def cstr(self, va, enc='cp932'):
        o = va - self.base
        e = self.d.index(b'\0', o)
        return self.d[o:e].decode(enc, 'replace')

    def refs(self, lo, hi, code_end=None):
        out, lui = [], {}
        code_end = code_end or self.code_end
        for va in range(self.base, code_end, 4):
            w = self.word(va)
            op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
            if op == 0x0F:
                lui[rt] = (imm << 16, va)
                continue
            if op in (0x09, 0x0D) or 0x20 <= op <= 0x3F:
                if rs in lui and va - lui[rs][1] < 64:
                    t = lui[rs][0] + (imm if op == 0x0D else s16(imm))
                    if lo <= t < hi:
                        out.append((va, t))
            if op == 0x02 or op == 0x03 or (op == 0 and (w & 0x3F) in (8, 9)):
                pass
        for va in range(code_end & ~3, self.end - 3, 4):
            if lo <= self.word(va) < hi:
                out.append((va, self.word(va)))
        return out

    def calls(self, target):
        w = 0x0C000000 | ((target >> 2) & 0x3FFFFFF)
        j = 0x08000000 | ((target >> 2) & 0x3FFFFFF)
        return [va for va in range(self.base, self.code_end, 4) if self.word(va) in (w, j)]

    def dis(self, va, n=40):
        for a in range(va, va + 4 * n, 4):
            w = self.word(a)
            x = r5900(w)
            if not x:
                ins = next(md.disasm(struct.pack('<I', w), a), None)
                x = (ins.mnemonic, ins.op_str) if ins else ('.word', '0x%08x' % w)
            print('%08x  %-8s %s' % ((a,) + x))

    def find(self, b):
        out, p = [], self.d.find(b)
        while p >= 0:
            out.append(self.base + p); p = self.d.find(b, p + 1)
        return out

if __name__ == '__main__':
    cmd, im = sys.argv[1], Img(sys.argv[2])
    if cmd == 'find':
        print(' '.join('%08x' % v for v in im.find(bytes.fromhex(sys.argv[3]))))
        sys.exit()
    a = [int(x, 0) for x in sys.argv[3:]]
    if cmd == 'refs':
        for va, t in im.refs(a[0], a[1] if len(a) > 1 else a[0] + 1):
            print('%08x -> %08x' % (va, t))
    elif cmd == 'calls':
        print(' '.join('%08x' % v for v in im.calls(a[0])))
    elif cmd == 'str':
        print(repr(im.cstr(a[0])))
    else:
        im.dis(a[0], a[1] if len(a) > 1 else 40)
