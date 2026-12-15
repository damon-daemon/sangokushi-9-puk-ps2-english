#!/usr/bin/env python3
"""S9 LZ chunks (decoder in the JP ELF: 0x23CAA0 dispatch -> 0x23C6E0/7D0/8C0/9B0).
header 16 B: u32 type (0..3 -> window bits W = 10+type, length bits 6-type), u32 out size,
u32 offset of the match stream, u32 offset of the literal stream (both from the chunk start, low 2 bits masked).
+0x10: flag stream, 64-bit LE words, MSB first: 1 = literal byte, 0 = match word (u16 LE):
pos = v & (2^W-1) (0 = end), len = (v >> W) + 3; source = (out & ~mask) + pos - 1, minus 2^W if pos > (out & mask)
(= absolute position inside the current/previous 2^W window)."""
import struct
def header(d, o=0):
    return struct.unpack_from('<4I', d, o)
def is_chunk(d, o=0):
    if o + 16 > len(d): return False
    t, n, m, l = header(d, o)
    return t < 4 and 0 < n <= 0x400000 and n % 0x400 == 0 and 16 < m <= l and o + l < len(d) and m % 8 == 0
def decode(d, o=0):
    """-> (output bytes, compressed length incl. header)"""
    t, n, m, l = header(d, o)
    W = 10 + t; mask = (1 << W) - 1
    fp = o + 16; mp = o + (m & ~3); lp = o + (l & ~3)
    out = bytearray(); bit = 0; flags = 0
    while True:
        if bit == 0:
            flags = struct.unpack_from('<Q', d, fp)[0]; fp += 8; bit = 1 << 63
        if flags & bit:
            out.append(d[lp]); lp += 1
        else:
            v = d[mp] | d[mp + 1] << 8
            pos = v & mask
            if pos == 0: break
            mp += 2
            cur = len(out)
            src = (cur & ~mask) + pos - 1
            if (cur & mask) < pos: src -= mask + 1
            ln = (v >> W) + 3
            if src < 0: raise ValueError('bad src')
            for i in range(ln): out.append(out[src + i])
        bit >>= 1
    return bytes(out), lp - o
if __name__ == '__main__':
    import sys
    d = open(sys.argv[1], 'rb').read(); o = 0; k = 0
    while o < len(d):
        if not is_chunk(d, o):
            print('%08x not a chunk: %s' % (o, d[o:o + 16].hex())); break
        out, used = decode(d, o)
        t, n, m, l = header(d, o)
        print('%3d @%08x type %d out %x (got %x) m %x l %x used %x' % (k, o, t, n, len(out), m, l, used))
        o += (used + 15) & ~15 if len(sys.argv) < 3 else (used + int(sys.argv[2]) - 1) // int(sys.argv[2]) * int(sys.argv[2]); k += 1
