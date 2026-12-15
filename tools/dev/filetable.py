#!/usr/bin/env python3
"""List the virtual file table of the ELF (32-byte records: u64 name ptr, start LBA, end LBA, sectors)."""
import struct, sys
ELF = {'jp': ('extract/jp/SLPM_656.73', 1100000), 'us': ('extract/us/SLUS_208.79', 1050000)}
def table(which='jp'):
    path, base = ELF[which]
    d = open(path, 'rb').read()
    V = lambda o: o - 0x80 + 0x100000
    o = d.find(b'\\F_FONT.S9;1')
    t = d.find(struct.pack('<Q', V(o))) 
    # walk back to the first record
    def rec(p):
        n, a, b, c = struct.unpack_from('<QQQQ', d, p)
        if not (0x100000 <= n < 0x100000 + len(d)) or b - a + 1 != c: return None
        s = d[n - 0x100000 + 0x80:].split(b'\0')[0].decode()
        return s, a, b, c
    while rec(t - 32): t -= 32
    out = []
    while rec(t):
        out.append((t,) + rec(t)); t += 32
    return out, base
if __name__ == '__main__':
    w = sys.argv[1] if len(sys.argv) > 1 else 'jp'
    out, base = table(w)
    for t, s, a, b, c in out:
        print('%06x %-28s lba %8d (+%6d) sectors %6d' % (t, s, a, a - base, c))
