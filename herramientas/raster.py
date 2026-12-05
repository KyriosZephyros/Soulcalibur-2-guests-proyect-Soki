import sys, math, numpy as np
sys.path.insert(0,'/home/claude/sc2'); sys.path.insert(0,'/home/claude/sc2/repo/tools/guests'); sys.path.insert(0,'/home/claude/sc2/nm')
import vmx, render_vmx as R, retarget as RT, sc2pose as SP, soki2vmx as S2
from PIL import Image

def render(W, G, model, imgs, cam_R, cam_t, size=(512,512), scale=1.0, light=np.array([0.3,0.5,1.0]), bg=(0,0,0,0)):
    w,h=size; img=np.zeros((h,w,4),float); img[:]=np.array(bg)/255.0; zb=np.full((h,w),-1e9)
    light=light/np.linalg.norm(light)
    texs=[np.array([[px for px in row] for row in t[2]],float)/255.0 for t in imgs]
    for m in model.meshes:
        T=texs[m.bone]; th,tw=T.shape[:2]
        for tri in m.triangles:
            P=[];N=[];UV=[]
            for v in tri:
                p=np.zeros(3); n=np.zeros(3)
                for inf in v.skin:
                    Gb=G.get(inf.bone,np.eye(3)); Wb=W.get(inf.bone,np.zeros(3))
                    p+=Gb@np.array(inf.position)+Wb*inf.weight; n+=Gb@np.array(inf.normal)
                P.append(cam_R@(p-cam_t)); N.append(cam_R@n); UV.append(v.uv)
            P=np.array(P); N=np.array(N); UV=np.array(UV)
            sx=w/2+P[:,0]*scale*w; sy=h/2-P[:,1]*scale*w
            x0,x1=int(max(0,np.floor(sx.min()))),int(min(w-1,np.ceil(sx.max())))
            y0,y1=int(max(0,np.floor(sy.min()))),int(min(h-1,np.ceil(sy.max())))
            if x0>x1 or y0>y1: continue
            d=(sx[1]-sx[0])*(sy[2]-sy[0])-(sx[2]-sx[0])*(sy[1]-sy[0])
            if abs(d)<1e-9: continue
            xs,ys=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
            l1=((sx[2]-xs)*(sy[0]-ys)-(sx[0]-xs)*(sy[2]-ys))/d
            l2=((sx[0]-xs)*(sy[1]-ys)-(sx[1]-xs)*(sy[0]-ys))/d
            l0=1-l1-l2
            msk=(l0>=0)&(l1>=0)&(l2>=0)
            if not msk.any(): continue
            z=l0*P[0,2]+l1*P[1,2]+l2*P[2,2]
            sub=zb[y0:y1+1,x0:x1+1]; msk&=z>sub
            if not msk.any(): continue
            u=(l0*UV[0,0]+l1*UV[1,0]+l2*UV[2,0])%1; v=(l0*UV[0,1]+l1*UV[1,1]+l2*UV[2,1])%1
            c=T[(v*th).astype(int)%th,(u*tw).astype(int)%tw]
            n=l0[...,None]*N[0]+l1[...,None]*N[1]+l2[...,None]*N[2]; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
            sh=0.45+0.75*np.clip(np.abs(n@light),0,1)
            col=np.clip(c[...,:3]*sh[...,None],0,1)
            alpha=c[...,3]>0.3
            msk&=alpha
            sub[msk]=z[msk]
            reg=img[y0:y1+1,x0:x1+1]; reg[msk,:3]=col[msk]; reg[msk,3]=1
    return Image.fromarray((img*255).astype(np.uint8),'RGBA')
