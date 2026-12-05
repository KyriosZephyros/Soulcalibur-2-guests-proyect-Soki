import struct, sys, numpy as np
def parts(b):
    n=struct.unpack_from('<I',b,0)[0]; o=struct.unpack_from('<%dI'%(n+1),b,4); return [b[o[i]:o[i+1]] for i in range(n)]
def vif_pts(m):
    """busca UNPACK V3-32 / V4-32 (posiciones en float) alineados a 4 y junta puntos plausibles"""
    pts=[]; at=0; L=len(m)
    while at+4<=L:
        code=struct.unpack_from('<I',m,at)[0]; cmd=(code>>24)&0x7f
        if cmd in (0x68,0x6c):
            num=(code>>16)&0xff; comp=3 if cmd==0x68 else 4
            sz=num*comp*4
            if 0<num and at+4+sz<=L:
                a=np.frombuffer(m,np.float32,num*comp,at+4).reshape(num,comp)
                if np.all(np.isfinite(a)) and np.abs(a[:,:3]).max()<2000 and np.abs(a[:,:3]).max()>0.01:
                    pts.append(a[:,:3].copy()); at+=4+sz; continue
        at+=4
    return np.concatenate(pts) if pts else np.zeros((0,3))
