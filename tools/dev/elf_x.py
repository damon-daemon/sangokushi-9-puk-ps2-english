"""Survey helper. usage:
  elf_x.py IMG sref TEXT        find ASCII/SJIS string(s) and their refs (lui pairs in code+sinit, data words)
  elf_x.py IMG ref lo [hi]      refs with function start
  elf_x.py IMG fn va [maxins]   disassemble the function containing va, annotating jal call counts / strings
  elf_x.py IMG callers va       callers grouped by function
"""
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, s16, r5900, md, REG
from elf_funcs import funcs, fn_of, SINIT
def allrefs(im, lo, hi):
    out, lui = [], {}
    for a, b in ((im.base, im.code_end), SINIT[im.name]):
        lui = {}
        for va in range(a, b, 4):
            w = im.word(va); op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
            if op == 0x0F: lui[rt] = (imm << 16, va); continue
            if (op in (0x09, 0x0D) or 0x20 <= op <= 0x3F) and rs in lui and va - lui[rs][1] < 96:
                t = lui[rs][0] + (imm if op == 0x0D else s16(imm))
                if lo <= t < hi: out.append((va, t, 'code'))
    gp = {'jp': 0x49A570, 'us': 0x431570}[im.name]
    for a, b in ((im.base, im.code_end), SINIT[im.name]):
        for va in range(a, b, 4):
            w = im.word(va); op, rs, imm = w >> 26, (w >> 21) & 31, w & 0xFFFF
            if rs == 28 and (op == 9 or 0x20 <= op <= 0x3F) and lo <= gp + s16(imm) < hi: out.append((va, gp + s16(imm), 'gp'))
    for va in range(im.code_end, im.end - 3, 4):
        if SINIT[im.name][0] <= va < SINIT[im.name][1]: continue
        if lo <= im.word(va) < hi: out.append((va, im.word(va), 'ptr'))
    return out
def disfn(im, starts, calls, va, maxins=400, exact=False):
    s = fn_of(starts, va); i = starts.index(s); e = starts[i + 1] if i + 1 < len(starts) else s + 4 * maxins
    print('; fn %x..%x callers %d' % (s, e, len(calls.get(s, []))))
    lui = {}
    for a in range(s, min(e, s + 4 * maxins), 4):
        w = im.word(a); x = r5900(w)
        if not x:
            ins = next(md.disasm(struct.pack('<I', w), a), None)
            x = (ins.mnemonic, ins.op_str) if ins else ('.word', '0x%08x' % w)
        note = ''
        op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        if op == 3: t = (w & 0x3FFFFFF) << 2; note = ' ; calls=%d' % len(calls.get(t, []))
        if op == 0x0F: lui[rt] = imm << 16
        elif (op in (9, 0xD) or 0x20 <= op <= 0x3F) and rs in lui:
            t = lui[rs] + (imm if op == 0xD else s16(imm)); note = ' ; =%x' % t
            if im.has(t) and t >= im.code_end and op in (9, 0xD):
                try:
                    st = im.cstr(t)
                    if len(st) >= 2 and st.isprintable(): note += ' "%s"' % st[:40]
                except Exception: pass
        if w == 0 : x = ('nop', '')
        print('%08x  %-8s %s%s' % (a, x[0], x[1], note))
if __name__ == '__main__':
    im = Img(sys.argv[1]); cmd = sys.argv[2]
    starts, calls = funcs(im)
    if cmd == 'sref':
        b = sys.argv[3].encode('cp932'); p = im.d.find(b)
        while p >= 0:
            va = im.base + p
            print('%08x' % va, ' '.join('%x(%s,fn %x)' % (r, k, fn_of(starts, r) or 0) for r, t, k in allrefs(im, va, va + 1)))
            p = im.d.find(b, p + 1)
    elif cmd == 'ref':
        lo = int(sys.argv[3], 0); hi = int(sys.argv[4], 0) if len(sys.argv) > 4 else lo + 1
        for r, t, k in allrefs(im, lo, hi): print('%08x -> %08x %s fn %x' % (r, t, k, fn_of(starts, r) or 0))
    elif cmd == 'fn':
        disfn(im, starts, calls, int(sys.argv[3], 0), int(sys.argv[4]) if len(sys.argv) > 4 else 400)
    elif cmd == 'callers':
        t = int(sys.argv[3], 0); c = calls.get(t, []); h = {}
        for v in c: h.setdefault(fn_of(starts, v), []).append(v)
        print(len(c), 'calls from', len(h), 'functions')
        for f, v in sorted(h.items())[:int(os.environ.get('N', 60))]: print('  fn %x: %s' % (f, ' '.join('%x' % x for x in v[:8])))
