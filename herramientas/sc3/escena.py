import sys, struct, numpy as np
sys.path.insert(0,'/home/claude/sc3')
from nube import parts
from sc3mod import unpacks, triangulos, u32
def lista_paquetes(m, at, prof=0):
    out=[]; tex=None
    for _ in range(4000):
        tag,size=m[at],m[at+1]
        if tag==0 or size==0: break
        if tag==3: tex=u32(m,at+4)
        elif tag==2 and size==24: out.append((struct.unpack_from('<H',m,at+2)[0], u32(m,at+20), tex))
        elif tag==5 and prof<4:
            p=u32(m,at+4)
            if 0<p<len(m): out+=lista_paquetes(m,p,prof+1)
        at+=size
    return out
def escena(m):
    n=struct.unpack_from('<H',m,8)[0]; tab=struct.unpack_from('<%dI'%n,m,u32(m,0x3c))
    M=np.eye(4); res=[]; tipos=[]
    for i,a in enumerate(tab):
        t=m[a]; tipos.append(t)
        if t==4:
            M=np.array(struct.unpack_from('<16f',m,a+0x10)).reshape(4,4)
        elif t in (0,1):
            p=u32(m,a+8) if t==0 else u32(m,a+0x28)
            if not 0<p<len(m)-8: continue
            fl,lst=u32(m,p),u32(m,p+4)
            if 0<lst<len(m): res.append((i,t,M.copy(),lista_paquetes(m,lst)))
        elif t==3:
            M=np.eye(4)
    return res,tipos
def triangulos_mundo(m):
    res,_=escena(m); T=[]
    for i,t,M,pk in res:
        for q,ad,tex in pk:
            r=triangulos(m,q,ad)
            if r is None: continue
            pos,col,uv,tris=r
            P=np.c_[pos,np.ones(len(pos))]@M; P=P[:,:3]
            for tr in tris:
                c=col[list(tr)].mean(0) if col is not None else np.array([128,128,128,128])
                T.append((P[list(tr)],c))
    return T
def cmds_lista(m, at, prof=0):
    out=[]
    for _ in range(4000):
        tag,size=m[at],m[at+1]
        if tag==0 or size==0: break
        if tag==2 and size==24: out.append(at)
        elif tag==5 and prof<4:
            p=u32(m,at+4)
            if 0<p<len(m): out+=cmds_lista(m,p,prof+1)
        at+=size
    return out
def triangulos_todos(m):
    from sc3mod import paquetes
    n=struct.unpack_from('<H',m,8)[0]; tab=struct.unpack_from('<%dI'%n,m,u32(m,0x3c))
    mat={}; M=None
    for a in tab:
        t=m[a]
        if t==4: M=np.array(struct.unpack_from('<16f',m,a+0x10)).reshape(4,4)
        elif t in (0,1) and M is not None:
            p=u32(m,a+8) if t==0 else u32(m,a+0x28)
            if 0<p<len(m)-8:
                lst=u32(m,p+4)
                if 0<lst<len(m):
                    for c in cmds_lista(m,lst): mat[c]=M
        elif t==3: M=None
    fin=u32(m,0x24); T=[]
    for at,q,ad in paquetes(m,fin):
        r=triangulos(m,q,ad)
        if r is None: continue
        pos,col,uv,tris=r; P=pos
        if at in mat: P=(np.c_[pos,np.ones(len(pos))]@mat[at])[:,:3]
        for tr in tris:
            c=col[list(tr)].mean(0) if col is not None else np.array([128,128,128,128])
            T.append((P[list(tr)],c))
    return T, len(mat)
