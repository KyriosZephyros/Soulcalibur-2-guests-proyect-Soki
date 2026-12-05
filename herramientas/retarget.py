import sys, math, struct, numpy as np
sys.path.insert(0,'/home/claude/sc2')
from sc2pose import *
from sk import Rax
# ---- DoD (Soki) ----
_src=open('/home/claude/re/importar_soki_dod.py').read().split("# ---------------------- malla y texturas")[0]
_src=_src.replace("import bpy, struct, os, math","import struct, os, math").replace("from mathutils import Matrix, Vector, Quaternion","")
D={}; exec(_src,D); D['EULER']='zyx'
def soki_data():
    d=open('/home/claude/re/zip/soki/pl1000.ldt','rb').read()
    ents=[(i,t,D['cpk'](b)) for i,t,b in D['link_entries'](d)]
    PAR,LOC=D['leer_esqueleto'](next(b for i,t,b in ents if (t&0xff)==0x85))
    banks={}
    for fn in ['pl1000','wp1000']:
        dd=open(f'/home/claude/re/zip/soki/{fn}.ldt','rb').read()
        for i,t,b in D['link_entries'](dd):
            b=D['cpk'](b)
            if D['es_banco'](b):
                for idx,v in D['leer_banco'](b).items(): banks[f'{fn}_{i:02d}_{idx:03d}']=v
    return PAR,LOC,banks
M=np.array([[0,0,-1],[0,1,0],[1,0,0]],float)   # DoD -> SC2 (x_s=-z_d, y_s=y_d, z_s=x_d)
# SC2 joint <- DoD bone
MAP={0:9,1:10,2:11,3:12, 4:13,5:14,6:15,7:17, 8:18,9:19,10:20,11:22, 12:0, 13:1,14:2,15:3,16:4, 17:5,18:6,19:7,20:8}
HINGE={6,10,14,18}
RY90=np.array([[0,0,1],[0,1,0],[-1,0,0]],float)   # reposo SC2 (mira -X) -> mira +Z
def sc2_rest(J):
    G={}
    for j in range(21):
        ax,ay,az=[v*2*math.pi for v in J[j]['a']]
        R=Rax('z',az)@Rax('y',ay)@Rax('x',ax); p=J[j]['parent']
        G[j]=R if p==255 else G[p]@R
    return G
def rot_to_type2(R):
    # matriz -> eje-angulo -> (theta, a, b) en s16 (vueltas*65536)
    q=mat_to_q(R)
    x,y,z,w=q
    if w<0: x,y,z,w=-x,-y,-z,-w
    s=math.sqrt(max(1-w*w,0)); th=2*math.acos(min(1,max(-1,w)))
    if s<1e-6: ax=(1.0,0.0,0.0)
    else: ax=(x/s,y/s,z/s)
    b=math.asin(max(-1,min(1,ax[1]))); a=math.atan2(-ax[2],ax[0])
    f=lambda r: int(round(r/(2*math.pi)*65536))
    return [f(th),f(a),f(b)]
def mat_to_q(R):
    t=np.trace(R)
    if t>0:
        s=math.sqrt(t+1)*2; w=0.25*s; x=(R[2,1]-R[1,2])/s; y=(R[0,2]-R[2,0])/s; z=(R[1,0]-R[0,1])/s
    elif R[0,0]>R[1,1] and R[0,0]>R[2,2]:
        s=math.sqrt(1+R[0,0]-R[1,1]-R[2,2])*2; w=(R[2,1]-R[1,2])/s; x=0.25*s; y=(R[0,1]+R[1,0])/s; z=(R[0,2]+R[2,0])/s
    elif R[1,1]>R[2,2]:
        s=math.sqrt(1+R[1,1]-R[0,0]-R[2,2])*2; w=(R[0,2]-R[2,0])/s; x=(R[0,1]+R[1,0])/s; y=0.25*s; z=(R[1,2]+R[2,1])/s
    else:
        s=math.sqrt(1+R[2,2]-R[0,0]-R[1,1])*2; w=(R[1,0]-R[0,1])/s; x=(R[0,2]+R[2,0])/s; y=(R[1,2]+R[2,1])/s; z=0.25*s
    return (x,y,z,w)
def retarget(PAR,LOC,tracks_dod,frames,J,escala_altura=1.04):
    Grest=sc2_rest(J); out=[]
    for f in range(frames):
        Wd,Gd=D['pose'](PAR,LOC,tracks_dod,f)
        Gs={}
        for j in range(21):
            Gs[j]=Gd[MAP[j]]@RY90@Grest[j]     # mismos ejes que DoD en el espacio de animacion (+Z al frente, -X derecha)
        ch={}
        root=Wd[0]*10.0*escala_altura           # cm -> mm
        ch[1]=[int(round(root[0])),int(round(root[1])),int(round(root[2])),0]
        # dónde están de verdad las manos en DoD (m, desde la raíz): con ellas se resuelven los brazos (soki_pelea.armado)
        ch['hR']=(Wd[17]-Wd[0])/100.0*escala_altura; ch['hL']=(Wd[22]-Wd[0])/100.0*escala_altura
        ch['eR']=(Wd[15]-Wd[0])/100.0*escala_altura; ch['eL']=(Wd[20]-Wd[0])/100.0*escala_altura   # y los codos
        Ga={}   # los giros que de verdad quedan: la bisagra (codo, rodilla) pierde lo que no es su eje, y el hijo lo
                # recupera (la mano y el pie quedan exactamente como en DoD)
        for j in range(21):
            p=J[j]['parent']
            L=Gs[j] if p==255 else Ga[p].T@Gs[j]
            if j in HINGE:
                ang=math.atan2(L[1,0],L[0,0]); ch[j+2]=[int(round(ang/(2*math.pi)*65536))]
                L=Rax('z',ang)
            else:
                ch[j+2]=rot_to_type2(L)
            Ga[j]=L if p==255 else Ga[p]@L
        out.append(ch)
    return out
