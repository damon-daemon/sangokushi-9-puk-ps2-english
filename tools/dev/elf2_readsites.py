"""elf2_readsites.py: the call sites of Read 0x29DF50(obj, record, buf, offsetBytes, sizeBytes, wait) with a simple
backward constant tracker (lui/addiu/ori/move/li within the same function, up to 40 instructions back)."""
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from elf_mips import Img, s16, REG
from elf_funcs import funcs, fn_of
import filetable
im = Img('jp'); starts, calls = funcs(im)
T0 = 0x42D0B0; SITE = [0]
names = {}
try:
    for t, nm, a, b, c in filetable.table('jp')[0]: names[t - 0x80 + 0x100000] = '%s (%d s)' % (nm.strip('\\').replace(';1', ''), c)
except Exception as e: print('filetable:', e)
def track(site, reg, depth=0):
    """value of reg just before the jal's delay slot executes; returns (text, [addr of constant instructions])"""
    lo = fn_of(starts, site); va = site + 4; consts = []
    hi_part = None
    while va >= max(lo, site - 240):
        w = im.word(va); op, rs, rt, rd, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, w & 0xFFFF
        if va != site:
            if op == 0x0F and rt == reg:
                return '0x%X' % ((imm << 16) + (hi_part or 0)), [va] + consts
            if op in (9, 0xD) and rt == reg:
                v = imm if op == 0xD else s16(imm)
                if rs == 0: return '0x%X' % (v & 0xFFFFFFFF), [va] + consts
                if rs == 29: return 'sp+0x%X' % v, [va]
                if rs == 28: return 'gp%+d' % v, [va]
                t, c = track_from(va - 4, rs, lo)
                consts.append(va)
                try: return '0x%X' % (int(t, 16) + v), c + consts
                except Exception: return '%s+0x%X' % (t, v & 0xFFFF), c + consts
            if op == 0 and rd == reg and (w & 0x7FF) in (0x21, 0x25, 0x2D) and (rt == 0 or rs == 0):
                src = rs if rt == 0 else rt
                if src == 0: return '0', [va]
                return track_from(va - 4, src, lo)
            if op == 0x23 and rt == reg: return 'lw %d(%s)' % (s16(imm), REG[rs]), [va]
            if op == 0 and rd == reg: return '(%s computed @%x)' % (REG[reg], va), [va]
        va -= 4
    return '%s?' % REG[reg], []
def track_from(va, reg, lo):
    while va >= lo:
        w = im.word(va); op, rs, rt, rd, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, w & 0xFFFF
        if op == 0x0F and rt == reg: return '0x%X' % (imm << 16), [va]
        if op in (9, 0xD) and rt == reg:
            v = imm if op == 0xD else s16(imm)
            if rs == 0: return '0x%X' % (v & 0xFFFFFFFF), [va]
            if rs == 29: return 'sp+0x%X' % v, [va]
            t, c = track_from(va - 4, rs, lo)
            try: return '0x%X' % (int(t, 16) + v), c + [va]
            except Exception: return '%s+0x%X' % (t, v & 0xFFFF), c + [va]
        if op == 0 and rd == reg and (w & 0x7FF) in (0x21, 0x25, 0x2D) and (rt == 0 or rs == 0):
            src = rs if rt == 0 else rt
            if src == 0: return '0', [va]
            return track_from(va - 4, src, lo)
        if op == 0x23 and rt == reg: return 'lw %d(%s)' % (s16(imm), REG[rs]), [va]
        if (op == 0 and rd == reg) or (op in (0x20, 0x21, 0x24, 0x25, 0x37, 0x27) and rt == reg): return '(%s computed @%x)' % (REG[reg], va), [va]
        if op == 3 and va != SITE[0]: return '(%s after call @%x)' % (REG[reg], va), [va]
        va -= 4
    return '%s=arg' % REG[reg], []
print('site\tfn\trecord\tfile\tbuf\toffset\tsize\twait\tconst_insns(record|buf|offset|size)')
for s in sorted(calls[0x29DF50]):
    out = []; cs = []; SITE[0] = s
    for reg in (5, 6, 7, 8, 9):
        t, c = track(s, reg); out.append(t); cs.append(','.join('%x' % x for x in sorted(set(c))))
    try: nm = names.get(int(out[0], 16), '')
    except Exception: nm = ''
    print('%x\t%x\t%s\t%s\t%s\t%s\t%s\t%s\t%s' % (s, fn_of(starts, s), out[0], nm, out[1], out[2], out[3], out[4], ' | '.join(cs[:4])))
