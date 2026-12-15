"""find candidate message-expander code: sltiu/slti immediates typical of the variable classifier"""
import struct,sys
d=open('extract/jp/SLPM_656.73','rb').read()
base=0x100000-0x80
want=[int(x,16) for x in sys.argv[1:]]
hits={w:[] for w in want}
for o in range(0x80,0x300000,4):
    w=struct.unpack_from('<I',d,o)[0]
    op=w>>26
    if op in (0x0a,0x0b,0x09,0x08,0x0c,0x0e,0x0d) :
        imm=w&0xffff
        if imm>=0x8000: imm=0x10000-imm
        if imm in hits: hits[imm].append(o+base)
# cluster: addresses where all wanted appear within 0x200
import bisect
first=hits[want[0]]
for a in first:
    ok=all(any(abs(b-a)<0x300 for b in hits[w]) for w in want[1:])
    if ok: print(hex(a))
