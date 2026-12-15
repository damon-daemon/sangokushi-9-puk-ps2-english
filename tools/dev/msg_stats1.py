import sys,collections
sys.path.insert(0,'tools/dev')
from msg_peek import load
for v in ('jp','us'):
    ss=load('extract/%s/pk/M_MSG.S9'%v)
    c=collections.Counter(); nx=collections.defaultdict(collections.Counter); c1=collections.Counter()
    for s in ss:
        i=0
        while i<len(s):
            x=s[i]
            if x==2 and i+2<len(s):
                c[s[i+1]]+=1; nx[s[i+1]][s[i+2]]+=1; i+=2; continue
            if x==1: c1[s[i+1]]+=1; i+=2; continue
            if (0x81<=x<=0x9f or 0xe0<=x<=0xfc): i+=2; continue
            i+=1
    print(v,'01:',{chr(k):n for k,n in c1.items()})
    for k in sorted(c):
        print(' 02 %02X x%-5d next: %s'%(k,c[k],' '.join('%02X:%d'%(a,b) for a,b in nx[k].most_common(14))))
