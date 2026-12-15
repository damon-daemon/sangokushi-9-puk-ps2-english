"""Text lengths taken as bytes x 11 where the text holds name tokens.

A name token (tools/tokens.py, 85 t1 86 t2) is 4 bytes but draws as a whole name, so code that
places text by `length x 11` (notes/survey/elf2/x11_sites.tsv: ~230 sites) puts the next item
too close. Fix per site, as overlaps are seen: the call that gives the length is redirected to
a wrapper that returns the token-aware cell count of vwf's MeasureCells (0x260540 stub:
expands tokens, ceil(longest line px / 11)). Plain text keeps its value or gets smaller
(VWF advances are <= 11).

SITES: {call site: kind}; kind 'cstr' = `jal CString::GetLength 0x28D040` (a0 = CString *).
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(__file__))
import elfseg, vwf

GETLENGTH = 0x28D040
SITES = {
    # battle zoom-in plates CZoomInDlg 0x1FF920: bottom force | unit | tactic, top force | unit
    # (top: force name right-aligned before the unit name; "Yellow Turbans" was drawn over
    # "Zhang Jiao Unit", phase 3 session 9)
    0x1FF98C: 'cstr', 0x1FF9A4: 'cstr', 0x1FFA08: 'cstr', 0x1FFA20: 'cstr',
    # map hover box 0x1D56D0 ("City (Area)", width = len x 11 + 24: clipped, phase 3 session 10)
    0x1D5760: 'cstr',
    # map city panel 0x1D3F50 (width = max(163, title len x 11 + 50 ...), grows left from x 624)
    0x1D3FE4: 'cstr',
}
# raw immediates {addiu / slti vaddr: (old imm, new imm)}: minimum widths of auto-sized boxes
IMM = {
    # map city panel minimum width 163 -> 180 px: the value column (Force ruler / CMDR names) was
    # ~101 px, "Cheng Yuanzhi" 109 px ran past the edge; 180 gives ~118 px (historical officers
    # <= 110 px). Wider would cover more of the speech box (text x 213..493).
    0x1D407C: (0xA3, 0xB4), 0x1D4088: (0xA3, 0xB4),
}
JAL = {'cstr': GETLENGTH}

def apply(elf, seg):
    """Returns the number of sites."""
    stub = {'cstr': seg.code([('lw', 'a0', 0, 'a0'), ('j', vwf.MEASURE), ('nop',)])}
    for va, kind in sorted(SITES.items()):
        old = 0x0C000000 | JAL[kind] >> 2
        assert elfseg.word(elf, va) == old, 'x11 site %x changed: %08x' % (va, elfseg.word(elf, va))
        elfseg.patch(elf, va, struct.pack('<I', 0x0C000000 | stub[kind] >> 2))
    for va, (old, new) in sorted(IMM.items()):
        w = elfseg.word(elf, va)
        assert w & 0xFFFF == old, 'x11 immediate %x changed: %08x' % (va, w)
        elfseg.patch(elf, va, struct.pack('<I', (w & 0xFFFF0000) | new))
    return len(SITES) + len(IMM)
