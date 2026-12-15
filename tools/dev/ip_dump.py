"""Dump the Info panel (C*InfoDIB = list Details tab) layout calls (phase 3 session 4).

Each panel's layout method calls MakePoint 0x28F3A0(out, x, y) then a CInfoDIB helper
(this, a1, point, a3, t0, t1). Prints one line per helper call: function, site, helper, a1, x, y,
a3, t0, t1 (register immediates set since the previous call; '-' = not an immediate).
usage: .venv/bin/python tools/dev/ip_dump.py [lo hi]
"""
import os, re, struct, sys
import capstone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
O = 0xFFF80
MAKEPOINT = 0x28F3A0
HELPERS = range(0x2355F0, 0x237800)
md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS64 | capstone.CS_MODE_LITTLE_ENDIAN)

def insns(elf, lo, hi):
    for a in range(lo, hi, 4):
        w = elf[a - O:a - O + 4]
        ins = next(md.disasm(w, a), None)
        if ins is None:
            yield a, '?', []
        else:
            yield a, ins.mnemonic, [x.strip() for x in ins.op_str.split(',')] if ins.op_str else []

def calls(elf, lo, hi):
    """-> [(func, site, target, regs, (x, y) or None)]"""
    out, regs, func, pt = [], {}, None, None
    it = list(insns(elf, lo, hi))
    i = 0
    def apply(m, ops):
        if m in ('addiu', 'ori') and len(ops) == 3 and ops[1] == '$zero':
            regs[ops[0]] = int(ops[2], 0)
        elif m == 'move' and ops[1] == '$zero':
            regs[ops[0]] = 0
        elif m == 'move':
            regs.pop(ops[0], None)
        elif ops and m not in ('jal', 'jalr', 'sw', 'sd', 'sq', 'sb', 'sh', 'b', 'beq', 'bne', 'beqz', 'bnez', 'jr'):
            regs.pop(ops[0], None)
    while i < len(it):
        a, m, ops = it[i]
        if m == 'addiu' and ops[:2] == ['$sp', '$sp'] and ops[2].startswith('-'):
            func, regs, pt = a, {}, None
        if m == 'jal':
            t = int(ops[0], 0)
            if i + 1 < len(it):
                apply(it[i + 1][1], it[i + 1][2])
            if t == MAKEPOINT:
                pt = (regs.get('$a1'), regs.get('$a2'))
            elif t in HELPERS:
                out.append((func, a, t, dict(regs), pt))
                pt = None
            for r in ('$a0', '$a1', '$a2', '$a3', '$t0', '$t1', '$v0', '$v1'):
                regs.pop(r, None)
            i += 2
            continue
        apply(m, ops)
        i += 1
    return out

def main():
    lo, hi = (int(sys.argv[1], 0), int(sys.argv[2], 0)) if len(sys.argv) > 2 else (0x230000, 0x238000)
    elf = open(os.path.join(ROOT, 'extract/jp/SLPM_656.73'), 'rb').read()
    f0 = None
    for func, site, t, regs, pt in calls(elf, lo, hi):
        if func != f0:
            print('== func %06X' % func); f0 = func
        g = lambda r: '%d' % regs[r] if r in regs else '-'
        print('  %06X %06X a1=%-4s pt=%-10s a3=%-3s t0=%-3s t1=%s' % (
            site, t, g('$a1'), '%s,%s' % pt if pt else '-', g('$a3'), g('$t0'), g('$t1')))

if __name__ == '__main__':
    main()
