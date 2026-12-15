import struct,sys,collections
def load(p):
    b=open(p,'rb').read(); n=struct.unpack_from('<H',b,0)[0]
    offs=list(struct.unpack_from('<%dI'%n,b,2))
    return b,n,offs
for v in ('jp','us'):
  for f in ('M_MSG','M_RTDN'):
    b,n,offs=load('extract/%s/pk/%s.S9'%(v,f))
    end=len(b.rstrip(b'\0'))
    print(v,f,len(b),n,offs[:3],offs[-1],'dataend',end, 'mono',all(offs[i]<=offs[i+1] for i in range(n-1)), b[end-6:end].hex())
    c=collections.Counter()
    ss=[b[offs[i]:(offs[i+1] if i+1<n else end)] for i in range(n)]
    notend=sum(1 for s in ss if not s.endswith(b'\x05\x05\x05'))
    print(' not ending 050505',notend, 'empty',sum(1 for s in ss if s==b'\x05\x05\x05'))
    # control byte count with naive sjis skipping
    for s in ss:
        i=0
        while i<len(s):
            x=s[i]
            if (0x81<=x<=0x9f or 0xe0<=x<=0xfc) and v=='jp' or (v=='us' and (0x81<=x<=0x9f or 0xe0<=x<=0xfc)):
                i+=2; continue
            if x<0x20: c[x]+=1
            i+=1
    print(' ',' '.join('%02X:%d'%(k,c[k]) for k in sorted(c)))
