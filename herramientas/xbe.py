import struct
class XBE:
    def __init__(s,p):
        d=s.d=open(p,'rb').read(); assert d[:4]==b'XBEH'
        s.base=struct.unpack_from('<I',d,0x104)[0]
        n,hdr=struct.unpack_from('<II',d,0x11C)
        s.secs=[]
        for i in range(n):
            o=hdr-s.base+i*0x38
            fl,va,vs,ra,rs,name=struct.unpack_from('<IIIIII',d,o)
            nm=d[name-s.base:name-s.base+16].split(b'\0')[0].decode()
            s.secs.append((nm,va,vs,ra,rs))
    def off(s,va):
        for nm,v,vs,ra,rs in s.secs:
            if v<=va<v+rs: return ra+va-v
        return None
    def read(s,va,n):
        o=s.off(va); return s.d[o:o+n] if o is not None else None
x=XBE('xbe/Default.xbe')
for sct in x.secs: print(sct[0],hex(sct[1]),hex(sct[2]),hex(sct[3]),hex(sct[4]))
