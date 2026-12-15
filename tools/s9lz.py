"""S9 LZ chunks: decode() (gfx_s9lz.py, decoder in the JP ELF 0x23CAA0) + encode() (gfx2_s9lz_enc.py).
Format and limits: see tools/dev/gfx2_s9lz_enc.py and notes/survey/gfx2.md section 5."""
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
MAXCHAIN = (1024, 512, 384, 256)      # candidates tried per position, by type (type 0 = the whole 1K window)

def _longest(raw, W, maxlen, maxchain):
    """longest match (length, source) for every position; length 0 = none"""
    n = len(raw); mask = (1 << W) - 1; win = 1 << W
    best_len = [0] * n; best_src = [0] * n
    table = {}
    for i in range(n - 2):
        key = raw[i:i + 3]
        lst = table.get(key)
        if lst is None:
            table[key] = [i]
            continue
        lim = min(maxlen, n - i)
        bl = 0; bs = 0; tries = 0
        lo = i - win
        j = len(lst) - 1
        while j >= 0:
            s = lst[j]
            if s < lo: break
            j -= 1
            if (s & mask) == mask: continue          # not addressable (pos would be 0 = terminator)
            if bl and raw[s + bl] != raw[i + bl]:    # cannot beat the current best (bl < lim here)
                tries += 1
                if tries >= maxchain: break
                continue
            l = 3
            while l < lim and raw[s + l] == raw[i + l]: l += 1
            if l > bl:
                bl = l; bs = s
                if l >= lim: break
            tries += 1
            if tries >= maxchain: break
        if j < 0 or lst[j] < lo:
            # drop entries that left the window for good (keeps the lists short)
            if len(lst) > 4 * maxchain and lst[0] < lo:
                k = 0
                while k < len(lst) and lst[k] < lo: k += 1
                del lst[:k]
        best_len[i] = bl; best_src[i] = bs
        lst.append(i)
    return best_len, best_src

def _parse(raw, W, maxlen, level, maxchain):
    """-> list of tokens: int (literal position) or (pos, length, src)"""
    n = len(raw)
    if level == 0: return [('L', i) for i in range(n)]
    bl, bs = _longest(raw, W, maxlen, maxchain)
    toks = []
    if level == 1:
        i = 0
        while i < n:
            if bl[i] >= 3: toks.append(('M', i, bl[i], bs[i])); i += bl[i]
            else: toks.append(('L', i)); i += 1
        return toks
    # optimal: cost in bits (literal 1 + 8, match 1 + 16); any length 3..bl[i] with the same source is valid
    cost = [0] * (n + 1); choice = [0] * n
    for i in range(n - 1, -1, -1):
        c = 9 + cost[i + 1]; ch = 0
        L = bl[i]
        if L >= 3:
            seg = cost[i + 3:i + L + 1]
            m = min(seg)
            if 17 + m < c:
                c = 17 + m
                # the longest length with that cost
                k = len(seg) - 1
                while seg[k] != m: k -= 1
                ch = k + 3
        cost[i] = c; choice[i] = ch
    i = 0
    while i < n:
        if choice[i]: toks.append(('M', i, choice[i], bs[i])); i += choice[i]
        else: toks.append(('L', i)); i += 1
    return toks

def encode(raw, type=0, level=2, maxchain=None):
    assert 0 <= type <= 3
    raw = bytes(raw)
    W = 10 + type; mask = (1 << W) - 1; maxlen = 3 + (1 << (6 - type)) - 1
    toks = _parse(raw, W, maxlen, level, maxchain or MAXCHAIN[type])
    flags = []; matches = bytearray(); lits = bytearray()
    for t in toks:
        if t[0] == 'L':
            flags.append(1); lits.append(raw[t[1]])
        else:
            _, i, ln, src = t
            pos = (src & mask) + 1
            assert 1 <= pos <= mask and 3 <= ln <= maxlen and 0 < i - src <= mask + 1
            # the decoder's reconstruction of the source must give src back
            chk = (i & ~mask) + pos - 1
            if (i & mask) < pos: chk -= mask + 1
            assert chk == src, (i, src, pos)
            flags.append(0); matches += struct.pack('<H', pos | (ln - 3) << W)
    flags.append(0); matches += b'\0\0'                       # terminator: match word with pos 0
    fl = bytearray()
    for k in range(0, len(flags), 64):
        v = 0
        for b, f in enumerate(flags[k:k + 64]):
            if f: v |= 1 << (63 - b)
        fl += struct.pack('<Q', v)
    pad = lambda b: b + bytes(-len(b) % 8)
    matches = pad(matches); lits = pad(lits)
    m_off = 16 + len(fl); l_off = m_off + len(matches)
    return struct.pack('<4I', type, len(raw), m_off, l_off) + bytes(fl) + bytes(matches) + bytes(lits)

def encode_best(raw, types=(0, 1, 2, 3), level=2):
    best = None
    for t in types:
        e = encode(raw, t, level)
        if best is None or len(e) < len(best[0]): best = (e, t)
    return best

