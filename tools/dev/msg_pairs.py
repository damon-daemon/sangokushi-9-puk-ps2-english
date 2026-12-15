"""show aligned pairs: msg_pairs.py FIRST COUNT [conf letters]"""
import sys,os
sys.path.insert(0, os.path.dirname(__file__))
import msg_grammar as g
def tsv(n):
    return [l.rstrip('\n').split('\t',1)[1] for l in open(os.path.join(g.OUT,n),encoding='utf-8')]
jp,us=tsv('m_msg_jp.tsv'),tsv('m_msg_us.tsv')
al=[l.rstrip('\n').split('\t') for l in open(os.path.join(g.OUT,'align.tsv'))][1:]
a,n=int(sys.argv[1]),int(sys.argv[2]); cf=sys.argv[3] if len(sys.argv)>3 else None; w=int(sys.argv[4]) if len(sys.argv)>4 else 34
for i,u,c in al[a:a+n]:
    if cf and c not in cf: continue
    i=int(i)
    print('%d %s %s | %s | %s'%(i,u,c,jp[i][:w].replace('{end}',''),(us[int(u)][:w*2].replace('{end}','') if u else '')))
