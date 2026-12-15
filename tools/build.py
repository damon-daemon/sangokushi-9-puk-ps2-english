"""Rebuild the disc image with the translation and produce a patch.

usage: .venv/bin/python tools/build.py [clean.iso] [out.iso]

Environment (pipeline tests: the rebuilt image must still boot):
  MOVE=1     move M_MSG / M_RTDN to the free area even though they fit (file table patched)
  GROW=hex   pad M_MSG by this many bytes (size constants patched)
  MSG=1      put two English test strings into M_MSG (scenario 1 title and description)
  SEG=1      load a test English segment (heap moved) and repoint one UI string into it
  VWF=1      Latin font + proportional advances even without tl/ (always on with tl/ or MSG=1)
"""
import os, struct, subprocess, sys

sys.path.insert(0, os.path.dirname(__file__))
import codefix, gfx, colwidth, nameentry, elfseg, infopanel, elfstr, filetable, helpindex, iso, msgfile, setup, stackbuf, tl, tokens, vwf, wrap, x11

END = b'\x05\x05\x05'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'build', 'sangokushi_9_puk_en.iso')

def build(disc):
    """iso.Layout of the patched image."""
    env = os.environ.get
    layout = iso.Layout(disc.path)
    elf = bytearray(disc.elf)
    seg = elfseg.Segment()
    members, errors = tl.build_all()                    # name -> new bytes
    if errors:
        sys.exit('%d errors in tl/: fix them first (tools/tl.py check)' % len(errors))
    try:
        nstr, moved = elfstr.apply(elf, disc.elf, seg)
    except ValueError as e:
        sys.exit('%s\nerrors in tl/elfstr: fix them first (tools/elfstr.py check)' % e)
    if nstr:
        print('%s: %d UI strings (%d moved to the English segment)' % (iso.ELF_NAME, nstr, moved))
    if env('GROW'):
        members['M_MSG.S9'] = disc.member('M_MSG.S9') + bytes(int(env('GROW'), 16))
    if env('MSG'):
        strs = msgfile.strings(members.get('M_MSG.S9') or disc.member('M_MSG.S9'))
        strs[0] = b'184: Yellow Turban Rebellion' + END
        strs[1] = (b'The prologue of the Three Kingdoms:\nthe "Yellow Turban Rebellion". Wide\n'
                   b'letters WWWW and narrow ones illi,\ndigits 0123456789 and symbols !?()-.' + END)
        members['M_MSG.S9'] = msgfile.pack(strs)
    pre, ex = (), None
    if 'M_MSG.S9' in members:
        strs = msgfile.strings(members['M_MSG.S9'])
        labels = helpindex.build(elf, seg, strs)
        if labels:
            for i, b in labels.items():
                strs[i] = b
            members['M_MSG.S9'] = msgfile.pack(strs)
            print('help glossary index: re-sorted alphabetically (%d labels)' % len(labels))
        jp = msgfile.strings(disc.member('M_MSG.S9'))
        strs, entries, bad = tokens.names(jp, msgfile.strings(members['M_MSG.S9']))
        for i, m in bad:
            print('error: msg:%d: %s' % (i, m))
        if bad:
            sys.exit('%d errors in name strings' % len(bad))
        if entries:
            members['M_MSG.S9'] = msgfile.pack(strs)
            tokens.elf_names(elf, entries)
            ex = tokens.Expander(elf, seg, entries, max(len(strs), max(entries) + 1))
            pre = ex.call('a0')
            print('name tokens: %d entries, dictionary %d bytes' % (len(entries), ex.size))
    if members or nstr or env('VWF'):
        members['F_FONT.S9'] = vwf.font(disc.member('F_FONT.S9'))
        table = vwf.apply(elf, seg, pre)
        wrap.apply(elf, seg, table, ex.call('a0') if ex else ())
        wrap.apply_cells(elf, seg, table, ex.call('a0') if ex else ())
        wrap.apply_biocopy(elf, seg)
        print('%s: sprintf stack buffers grown: %d functions, %d buffers' % ((iso.ELF_NAME,) + stackbuf.apply(elf, disc.elf)))
        print('%s: list column widths: %d columns' % (iso.ELF_NAME, colwidth.apply(elf, disc.elf, *colwidth.tl_inputs())))
        print('%s: info panels: %d immediates' % (iso.ELF_NAME, infopanel.apply(elf, disc.elf, *infopanel.tl_inputs(), seg=seg)))
        print('%s: token-aware lengths: %d sites' % (iso.ELF_NAME, x11.apply(elf, seg)))
        print('%s: code fixes: %d sites' % (iso.ELF_NAME, codefix.apply(elf, seg)))
        print('%s: Latin name entry: %d sites' % (iso.ELF_NAME, nameentry.apply(elf, seg, table)))
    if members or nstr:
        gfx.apply(elf, members, disc)
    if env('MOVE'):
        for name in msgfile.FILES:
            members.setdefault(name, disc.member(name))
    for name, data in members.items():
        va, lba, have = disc.table[name]
        new, n = layout.virtual(name, data, lba, have, bool(env('MOVE')))
        if (new, n) != (lba, have):
            filetable.set_record(elf, va, new, n)
        if n != have and name in msgfile.FILES:
            print('%s: read size 0x%X' % (name, filetable.set_size(elf, name, len(data))))
        print('%s: LBA %d, %d sectors (was %d, %d)' % (name, new, n, lba, have))
    if env('SEG'):
        seg_test(elf, seg)
    heap = elfseg.apply(elf, seg)
    if seg.data:
        print('%s: English segment %d bytes, heap from 0x%X' % (iso.ELF_NAME, len(seg.data), heap))
    if elf != disc.elf:
        layout.files({iso.ELF_NAME: bytes(elf)})
    return layout

def seg_test(elf, seg):
    """Pipeline test: a 64 KB segment (forces the ELF to grow by 32 sectors, so IOPRP300.IMG
    moves) holding one string, and the pointer word of a title-menu string aimed at it."""
    seg.reserve(0x10000)
    va = seg.add(b'English segment OK\0')
    word, old = SEG_TEST
    assert elfseg.word(elf, word) == old
    elfseg.patch(elf, word, struct.pack('<I', va))

SEG_TEST = (0x416324, 0x455120)   # main menu "load data"

def write(layout, out, clean):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    layout.write(out)
    print('rebuilt %s%s' % (out, ' (moved: %s)' % ', '.join(layout.moved) if layout.moved else ''))
    layout.verify(out)
    patch = os.path.splitext(out)[0] + '.xdelta'
    try:
        subprocess.run(['xdelta3', '-e', '-f', '-9', '-S', 'djw', '-B', str(1 << 30), '-s', clean, out, patch], check=True)
        print('patch %s (%d bytes)' % (patch, os.path.getsize(patch)))
    except FileNotFoundError:
        print('xdelta3 not installed; skipped patch')

def main():
    clean = sys.argv[1] if len(sys.argv) > 1 else setup.CLEAN
    out = sys.argv[2] if len(sys.argv) > 2 else OUT
    write(build(setup.Disc(clean)), out, clean)

if __name__ == '__main__':
    main()
