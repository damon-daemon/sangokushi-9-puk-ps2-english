"""peek: raw-ish view of strings. usage: msg_peek.py jp|us FILE first count"""
import struct,sys
def load(p):
    b=open(p,'rb').read(); n=struct.unpack_from('<H',b,0)[0]
    offs=list(struct.unpack_from('<%dI'%n,b,2))
    end=len(b.rstrip(b'\0'))
    return [b[offs[i]:(offs[i+1] if i+1<n else end)] for i in range(n)]
def rawshow(s):
    o=[];i=0
    while i<len(s):
        x=s[i]
        if (0x81<=x<=0x9f or 0xe0<=x<=0xfc) and i+1<len(s) and s[i+1]>=0x40:
            try: o.append(s[i:i+2].decode('cp932'))
            except: o.append('[%02X%02X]'%(x,s[i+1]))
            i+=2; continue
        if 0x20<=x<0x7f: o.append(chr(x))
        elif 0xa1<=x<=0xdf: o.append(bytes([x]).decode('cp932'))
        else: o.append('<%02X>'%x)
        i+=1
    return ''.join(o)
if __name__=='__main__':
    ss=load('extract/%s/pk/%s.S9'%(sys.argv[1],sys.argv[2]))
    a=int(sys.argv[3]); n=int(sys.argv[4])
    for i in range(a,min(a+n,len(ss))): print(i,rawshow(ss[i])[:int(sys.argv[5]) if len(sys.argv)>5 else 300])
