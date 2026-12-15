"""Chunk plan for the translation agents: M_MSG game text (ids >= 6033) and M_RTDN split at string
boundaries into chunks of about SIZE bytes of unique untranslated Japanese; a chunk never crosses a
range of notes/survey/msg/ranges_jp.tsv (one text type per chunk). Units already translated (tl/ or
translation memory) and name strings are not counted.
usage: tl_chunks.py [SIZE] > notes/tl_chunks.tsv"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import tl, msgscript, tokens

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 30000

def ranges():
    out = []
    for line in open(os.path.join(ROOT, 'notes/survey/msg/ranges_jp.tsv'), encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if f[0].isdigit():
            out.append((int(f[0]), int(f[1]), f[16]))
    return out

tls = tl.load_all()
tm = tl.memory(tls)
seen = set()
READINGS = set(tokens.reading_of())   # built at build time, never in tl/
print('chunk\tfile\tfrom\tto\tunits\tbytes\tgroup\tsinks')

def plan(n, spans):
    for a, b, group in spans:
        acc = units = 0
        first, sinks = a, []

        def flush(to):
            nonlocal acc, units, first, sinks
            if units:
                print('%s_%05d\t%s\t%d\t%d\t%d\t%d\t%s\t%s' % (n, first, n, first, to, units, acc, group,
                                                          ','.join(sinks)))
            acc = units = 0
            first, sinks = to, []

        for e in range(a, b + 1):
            if n == 'msg' and (tl.domain(n, e) != 'text' or e in READINGS):
                continue
            toks, us = tl.units_of(n, e)
            whole = (e, -2) in tls[n]
            for u, (x, z) in enumerate(us):
                if not msgscript.has_japanese(toks[x:z]) or whole or (e, u) in tls[n]:
                    continue
                r = tl.raw(toks[x:z])
                if r in tm or r in seen:
                    continue
                seen.add(r)
                acc += len(r)
                units += 1
                s = tl.sink_name(n, e)
                if s not in sinks:
                    sinks.append(s)
            if acc >= SIZE:
                flush(e + 1)
        flush(b + 1)

plan('msg', [r for r in ranges()])
plan('rtdn', [(0, len(tl.rows_of('rtdn')) - 1, 'bio')])
