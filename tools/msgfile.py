"""Message files M_MSG.S9 / M_RTDN.S9: u16 count, u32 offsets (first = 2 + 4 * count),
strings back to back, zero padding to a sector. A message id is the string's index (the
code holds ids as immediates), so strings are never added, removed or reordered.
"""
import struct

FILES = ('M_MSG.S9', 'M_RTDN.S9')

def strings(b):
    n = struct.unpack_from('<H', b)[0]
    offs = list(struct.unpack_from('<%dI' % n, b, 2))
    end = len(b)
    while end > offs[-1] and b[end - 1] == 0:
        end -= 1
    assert offs[0] == 2 + 4 * n and offs == sorted(offs)
    return [bytes(b[a:z]) for a, z in zip(offs, offs[1:] + [end])]

def pack(strs):
    n = len(strs)
    assert n < 0x10000
    body, offs = bytearray(), []
    for s in strs:
        offs.append(2 + 4 * n + len(body))
        body += s
    b = struct.pack('<H%dI' % n, n, *offs) + bytes(body)
    return b + bytes(-len(b) % 2048)
