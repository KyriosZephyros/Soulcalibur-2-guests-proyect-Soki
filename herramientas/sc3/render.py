import sys, numpy as np, struct
sys.path.insert(0,'/home/claude/sc3')
from nube import parts
from sc3mod import *
from PIL import Image, ImageDraw
def malla(k):
    m=parts(open('/home/claude/sc3/sc3_grupo7/7_%d.bin'%k,'rb').read())[0]
    fin=struct.unpack_from('<I',m,0x24)[0]; T=[]
    for at,q,ad in paquetes(m,fin):
        r=triangulos(m,q,ad)
        if r is None: continue
        pos,col,uv,tris=r
        for t in tris:
            c=col[list(t)].mean(0) if col is not None else np.array([128,128,128,128])
            T.append((pos[list(t)], c))
    return T
def vista(T, cam, mira, W=640, H=400, fov=60):
    cam=np.array(cam,float); f=np.array(mira,float)-cam; f/=np.linalg.norm(f)
    r=np.cross([0,1,0],f); r/=np.linalg.norm(r); u=np.cross(f,r)
    foc=(W/2)/np.tan(np.radians(fov/2))
    img=Image.new('RGB',(W,H),(30,30,40)); d=ImageDraw.Draw(img)
    items=[]
    for p,c in T:
        v=p-cam; z=v@f
        if (z<0.3).any(): continue
        x=v@r; y=v@u
        sx=W/2+foc*x/z; sy=H/2-foc*y/z
        if (np.abs(sx)>5*W).any() or (np.abs(sy)>5*H).any(): continue
        items.append((z.mean(), list(zip(sx,sy)), tuple(int(min(255,ch*1.6)) for ch in c[:3])))
    items.sort(key=lambda t:-t[0])
    for _,poly,c in items: d.polygon(poly, fill=c)
    return img
def planta(T, R=30, W=500, ymax=8):
    img=Image.new('RGB',(W,W),(30,30,40)); d=ImageDraw.Draw(img); items=[]
    for p,c in T:
        if (np.abs(p[:,[0,2]])>R*3).all(): continue
        if p[:,1].min()>ymax: continue
        sx=W/2+p[:,0]/R*W/2; sy=W/2-p[:,2]/R*W/2
        items.append((p[:,1].max(), list(zip(sx,sy)), tuple(int(min(255,ch*1.6)) for ch in c[:3])))
    items.sort(key=lambda t:t[0])
    for _,poly,c in items: d.polygon(poly, fill=c)
    return img
