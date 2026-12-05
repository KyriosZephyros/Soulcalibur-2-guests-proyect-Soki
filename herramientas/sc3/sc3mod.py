import struct, numpy as np
def u32(m,a): return struct.unpack_from('<I',m,a)[0]
def unpacks(m, at, qwc):
    end, out = at + qwc*16, []
    while at < end:
        code = u32(m, at); cmd = (code>>24)&0x7f
        if cmd & 0x60 == 0x60:
            num = (code>>16)&0xff or 256; vn=(cmd>>2)&3; vl=cmd&3
            size = ((32>>vl)*(vn+1)*num + 31)//32*4
            out.append((cmd, code&0x3ff, num, m[at+4:at+4+size])); at += 4+size
        elif cmd in (0x50,0x51): at = (at+4+(code&0xffff)*16+15)&~15
        elif cmd == 0x20: at += 8
        elif cmd in (0x30,0x31): at += 20
        else: at += 4
    return out
def listas(m, at, depth=0, seen=None):
    """camina una lista de comandos; devuelve [(tex_regs_ptr, [(qwc, addr, esfera)])]"""
    out=[]; tex=None; pk=[]
    for _ in range(4000):
        tag,size,arg=m[at],m[at+1],struct.unpack_from('<H',m,at+2)[0]
        if tag==0 or size==0: break
        if tag==3: tex=u32(m,at+4)
        elif tag==2: pk.append((arg, u32(m,at+20), struct.unpack_from('<4f',m,at+4)))
        elif tag==4: pass
        at+=size
    return tex, pk
def paquetes(m, fin):
    """todos los comandos 'paquete VIF' (tag 2, 24 bytes) de las listas, con la textura vigente"""
    out=[]; at=0x400
    while at < fin-24:
        if m[at]==2 and m[at+1]==24:
            qwc=struct.unpack_from('<H',m,at+2)[0]; ad=u32(m,at+20)
            if 0<qwc<4096 and ad%16==0 and ad+qwc*16<=fin:
                c=u32(m,ad); 
                if (c>>24)&0x7f in (0,1,0x6c,0x20,0x30,0x14,0x17,0x10,0x11):
                    out.append((at,qwc,ad)); at+=24; continue
        at+=4
    return out
def triangulos(m, qwc, ad):
    """vértices (pos, rgba, uv) y triángulos de un paquete rígido (tiras con ADC)"""
    pos=col=uv=None
    for cmd,addr,num,d in unpacks(m,ad,qwc):
        if cmd==0x6c and addr==3: p=np.frombuffer(d,np.float32).reshape(-1,4).copy(); w=np.frombuffer(d,np.uint32).reshape(-1,4)[:,3]; pos=p[:,:3]; adc=(w&0x8000)!=0
        elif cmd==0x6c and addr==2: col=np.frombuffer(d,np.float32).reshape(-1,4)
        elif cmd==0x64 and addr==1: uv=np.frombuffer(d,np.float32).reshape(-1,2)
    if pos is None: return None
    tris=[]
    for i in range(2,len(pos)):
        if not adc[i]: tris.append((i-2,i-1,i) if i%2==0 else (i-1,i-2,i))
    return pos,col,uv,tris
