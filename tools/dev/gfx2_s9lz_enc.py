#!/usr/bin/env python3
"""S9 LZ compressor (counterpart of gfx_s9lz.decode; decoder in the JP ELF 0x23CAA0 -> 0x23C6E0/7D0/8C0/9B0).

    encode(raw, type=0, level=2) -> bytes      one chunk, same layout as Koei's:
        +00 u32 type (0..3)   +04 u32 decoded size   +08 u32 offset of the match stream   +0C u32 offset of the literal stream
        +10 flag stream (64-bit LE words, MSB first: 1 = literal, 0 = match word), padded to 8
        match stream (u16 LE words, terminated by a 0 word), padded to 8; literal stream (bytes), padded to 8
    encode_best(raw, types=(0, 1, 2, 3)) -> (bytes, type)   smallest of the given types

Limits read from the decoder code (not from the data):
  - window bits W = 10 + type, match word = pos | (len - 3) << W, so len = 3 .. 3 + (2^(6-type) - 1) = 66 / 34 / 18 / 10;
  - pos = (src & mask) + 1 where mask = 2^W - 1; pos = 0 is the terminator, so a source whose offset inside its 2^W block
    is `mask` (the last byte of a block) can NOT be addressed; every other source at distance 1 .. 2^W can
    (decoder: src = (out & ~mask) + pos - 1, minus 2^W when (out & mask) < pos);
  - the copy is a forward byte loop: overlapping matches (distance < length) are fine;
  - the decoder never looks at the size field and has no bounds checks: it stops at the terminator only;
  - flag words are read with `ld` (chunk must sit on an 8-byte boundary in RAM; all file offsets of chunks are
    multiples of 8), the two stream offsets are masked with ~3 (we align them to 8 like the originals).
level 0 = literals only (trivial chunk), 1 = greedy, 2 = optimal parse over the longest match of every position.

Test (round trip + size against Koei's):  gfx2_s9lz_enc.py test [n_other=120]  -> notes/survey/gfx2/lz_test.txt
"""
import struct, sys, os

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

def _test(n_other):
    import glob, random, time
    sys.path.insert(0, os.path.dirname(__file__))
    import gfx_map, gfx_s9lz as lz
    out = open('notes/survey/gfx2/lz_test.txt', 'w')
    def P(*a):
        s = ' '.join(str(x) for x in a); print(s); out.write(s + '\n'); out.flush()
    chunks = {}                                    # (member, index) -> (data, offset, used)
    for p in sorted(glob.glob('extract/jp/pk/G_*.S9')) + sorted(glob.glob('extract/jp/GR_TRI*/*.S9')):
        d, segs = gfx_map.map_file(p); k = 0
        for kind, o, used, inf in segs:
            if kind == 'lz': chunks[(os.path.basename(p)[:-3], k)] = (d, o, used); k += 1
    targets = [k for k in chunks if k[0].startswith('G_PH')] + [('G_MAPGRP', i) for i in range(4)] + [('G_TITLE', i) for i in range(10)]
    rest = [k for k in chunks if k not in set(targets)]
    random.seed(9); random.shuffle(rest)
    # sample: every member represented, small chunks preferred to keep the run time sane
    rest.sort(key=lambda k: len(chunks[k][0]) and lz.header(chunks[k][0], chunks[k][1])[1] > 0x20000)
    sample = rest[:n_other]
    tot = {}
    def run(keys, label, best_types=False):
        to = tk = tb = 0; worst = (0, None); bigger = []; t0 = time.time(); fails = 0
        for key in keys:
            d, o, used = chunks[key]
            typ = lz.header(d, o)[0]
            raw, used2 = lz.decode(d, o)
            enc = encode(raw, typ)
            back, used3 = lz.decode(enc, 0)
            ok = back == raw and used3 <= len(enc)
            if not ok: fails += 1
            koei = (used + 7) & ~7
            line = '%-9s #%-3d type %d raw %6x koei %6x ours %6x %5.1f%% %s' % (key[0], key[1], typ, len(raw), koei, len(enc), 100.0 * len(enc) / koei, 'ok' if ok else 'ROUND TRIP FAILED')
            if best_types:
                eb, tb_ = encode_best(raw)
                assert lz.decode(eb, 0)[0] == raw
                line += '   best type %d %6x %5.1f%%' % (tb_, len(eb), 100.0 * len(eb) / koei); tb += len(eb)
            P(line)
            to += len(enc); tk += koei
            if len(enc) > koei: bigger.append((key, len(enc) - koei))
            if len(enc) / koei > worst[0]: worst = (len(enc) / koei, key)
        P('== %s: %d chunks, round-trip failures %d, koei %d bytes, ours %d bytes = %.2f%%%s; larger than the original: %d (max +%d bytes); worst ratio %.1f%% %s; %.0f s'
          % (label, len(keys), fails, tk, to, 100.0 * to / tk, (', best-type %d = %.2f%%' % (tb, 100.0 * tb / tk)) if best_types else '',
             len(bigger), max([b for _, b in bigger] or [0]), 100 * worst[0], worst[1], time.time() - t0))
        return fails
    f = run(sorted(targets), 'redraw targets (GR_TRI 68, G_MAPGRP #1-4, G_TITLE #0-9)')
    sub = [('G_MAPGRP', i) for i in range(4)] + [('G_PHCLER', 0), ('G_PHCLER', 1), ('G_PHGI01', 0), ('G_PHGI01', 1), ('G_PHSH02', 0), ('G_PHSH02', 1), ('G_TITLE', 0), ('G_TITLE', 1)]
    f += run(sub, 'best type per chunk instead of the original type (subset of the targets)', best_types=True)
    f += run(sorted(sample), 'sample of other chunks')
    # edge cases
    import random as R
    R.seed(1)
    cases = [b'', b'\0', b'ab', bytes(5000), bytes(range(256)) * 20, bytes(R.randrange(256) for _ in range(3000)),
             bytes(R.randrange(4) for _ in range(9000)), b'\xff' * 1023 + b'\x01' + b'\xff' * 2000, (b'abc' * 700)[:2047]]
    bad = 0
    for c in cases:
        for t in range(4):
            for lv in (0, 1, 2):
                e = encode(c, t, lv)
                if lz.decode(e, 0)[0] != c: bad += 1
    P('== edge cases (empty, 1 byte, runs, random, block-boundary sources): %d inputs x 4 types x 3 levels, failures %d' % (len(cases), bad))
    P('RESULT:', 'ALL OK' if f + bad == 0 else 'FAILURES')

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        _test(int(sys.argv[2]) if len(sys.argv) > 2 else 120)
    else:
        print(__doc__)
