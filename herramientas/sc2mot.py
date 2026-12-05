import struct
class Bits:
    def __init__(s,d,p): s.d=d; s.p=p; s.b=0
    def peek_u(s,n):
        v=0; p,b=s.p,s.b
        for _ in range(n):
            byte=s.d[p] if p<len(s.d) else 0
            v=(v<<1)|((byte>>(7-b))&1); b+=1
            if b==8: b=0; p+=1
        return v,p,b
    def u(s,n):
        v,s.p,s.b=s.peek_u(n); return v
    def sgn(s,n):
        v=s.u(n)
        if n and v&(1<<(n-1)): v-=1<<n
        return v
    def rewind(s,n):
        t=s.p*8+s.b-n; s.p,s.b=t//8,t%8
class Huff:
    def __init__(s,bits,lenbits=4,nsym=18):
        lens=[bits.u(lenbits) for _ in range(nsym)]
        s.max=max(lens); s.ent=[]
        code=0; inc=1
        for L in range(s.max,0,-1):
            for sym in range(nsym):
                if lens[sym]==L: s.ent.append((code,L,sym)); code+=inc
            inc<<=1
        s.lens=lens
    def dec(s,bits):
        v=bits.u(s.max)
        e=s.ent[0]
        for ent in reversed(s.ent):
            if ent[0]<=v: e=ent; break
        bits.rewind(s.max-e[1])
        return e[2]
def bank(d):
    count,bid=struct.unpack_from('<II',d,0)
    offs=struct.unpack_from(f'<{count}I',d,8)
    return bid,offs
def blocks_of(frames,flags):
    if flags&8: frames=(frames+3)//4
    elif flags&4: frames=(frames+1)//2
    return (frames+7)//8
def header(m):
    frames,chb,flags,mask=struct.unpack_from('<HHIQ',m,0)
    return dict(frames=frames,ch=chb//2,flags=flags,mask=mask,x10=struct.unpack_from('<H',m,0x10)[0],x12=m[0x12:0x1c])
def stored_frames(h):
    f=h['frames']
    if h['flags']&8: return (f+3)//4
    if h['flags']&4: return (f+1)//2
    return f
def decode(m):
    h=header(m); ch=h['ch']; nb=blocks_of(h['frames'],h['flags']); nst=stored_frames(h)
    steps=struct.unpack_from(f'<{nb}h',m,0x1c)
    out=[]; pos=0x1c
    for b in range(nb):
        pos+=steps[b]
        val=list(struct.unpack_from(f'<{ch}h',m,pos)); out.append(list(val))
        nsteps=min(8,nst-8*b)-1
        if nsteps<=0: continue
        bits=Bits(m,pos+2*ch); hf=Huff(bits); dl=[0]*ch
        for st in range(1,nsteps+1):
            for c in range(ch):
                sym=hf.dec(bits)
                if sym<=3: d=sym-2
                else:
                    n=sym-2; v=bits.sgn(n)
                    d=(v ^ ~((1<<n)-1)) & 0xffff
                    if d>=0x8000: d-=0x10000
                dl[c]=(dl[c]+d+0x8000)%0x10000-0x8000
                val[c]=(val[c]+dl[c]+0x8000)%0x10000-0x8000
            out.append(list(val))
    return h,out

# ------------------------------------------------------------------ codificador
class BitW:
    def __init__(s): s.out=bytearray(); s.acc=0; s.n=0
    def put(s,v,n):
        for i in range(n-1,-1,-1):
            s.acc=(s.acc<<1)|((v>>i)&1); s.n+=1
            if s.n==8: s.out.append(s.acc); s.acc=0; s.n=0
    def flush(s):
        if s.n: s.out.append(s.acc<<(8-s.n)); s.acc=0; s.n=0
        return bytes(s.out)
def _w16(x): return (x+0x8000)%0x10000-0x8000
def sym_of(d):
    if -2<=d<=1: return d+2,0,0
    if d>0: n=d.bit_length(); v=d-(1<<n)
    else: n=(-d-1).bit_length(); v=d+(1<<n)
    return n+2,n,v & ((1<<n)-1)
def code_lengths(freq,maxlen=15):
    import heapq
    syms=[s for s in range(18) if freq[s]]
    if not syms: syms=[2]; freq=list(freq); freq[2]=1
    if len(syms)==1: L=[0]*18; L[syms[0]]=1; return L
    f=dict((s,freq[s]) for s in syms)
    while True:
        h=[(f[s],i,[s]) for i,s in enumerate(syms)]; heapq.heapify(h); depth={s:0 for s in syms}; k=len(h)
        while len(h)>1:
            a=heapq.heappop(h); b=heapq.heappop(h)
            for s in a[2]+b[2]: depth[s]+=1
            heapq.heappush(h,(a[0]+b[0],k,a[2]+b[2])); k+=1
        if max(depth.values())<=maxlen: break
        f={s:(v+1)//2+1 for s,v in f.items()}   # aplanar y reintentar
    L=[0]*18
    for s in syms: L[s]=depth[s]
    return L
def codes_from_lengths(L):
    mx=max(L); code=0; inc=1; tab={}
    for ln in range(mx,0,-1):
        for s in range(18):
            if L[s]==ln: tab[s]=(code>>(mx-ln),ln); code+=inc
        inc<<=1
    return tab
def encode(frames_vals,frames,flags,mask,x10=0,x12=b'\xfe'*9+b'\x00'):
    """frames_vals: lista (por frame almacenado) de listas de canales s16."""
    ch=len(frames_vals[0]); nb=blocks_of(frames,flags)
    stored=len(frames_vals)
    blocks=[]
    for b in range(nb):
        fr=frames_vals[8*b:8*b+8]
        kb=struct.pack(f'<{ch}h',*[_w16(v) for v in fr[0]])
        syms=[]
        dl=[0]*ch
        for t in range(1,len(fr)):
            for c in range(ch):
                delta=_w16(fr[t][c]-fr[t-1][c]); d=_w16(delta-dl[c]); dl[c]=delta
                syms.append(sym_of(d))
        freq=[0]*18
        for s,_,_ in syms: freq[s]+=1
        L=code_lengths(freq); tab=codes_from_lengths(L)
        w=BitW()
        for l in L: w.put(l,4)
        for s,n,v in syms:
            cd,ln=tab[s]; w.put(cd,ln)
            if n: w.put(v,n)
        data=kb+w.flush()
        if len(data)%2: data+=b'\0'
        blocks.append(data)
    head=struct.pack('<HHIQH',frames,2*ch,flags,mask,x10)+x12[:10]
    steps=[2*nb]+[len(blocks[i]) for i in range(nb-1)]
    out=head+struct.pack(f'<{nb}h',*steps)+b''.join(blocks)
    out+=b'\0'*((-len(out))%4)
    return out
