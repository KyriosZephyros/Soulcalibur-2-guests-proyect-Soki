import sys, math, struct, numpy as np
sys.path.insert(0,'/home/claude/sc2'); sys.path.insert(0,'/home/claude/sc2/repo/tools/guests'); sys.path.insert(0,'/home/claude/sc2/nm')
import vmx, retarget as RT, sc2pose as SP
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

def vmx_joints(data):
    n=struct.unpack_from('<H',data,0x12)[0]; b=struct.unpack_from('<I',data,0x40)[0]
    J=[]
    for k in range(n):
        r=data[b+0x40*k:b+0x40*(k+1)]
        J.append(dict(q=struct.unpack_from('<4f',r,0),t=np.array(struct.unpack_from('<3f',r,0x10)),
                      a=struct.unpack_from('<3f',r,0x20),parent=r[0x3d],raw=r))
    return J

def skin_tris(model, W, G):
    """triángulos en espacio de animación (vértices con skin)"""
    out=[]
    for m in model.meshes:
        for t in m.triangles:
            pts=[]
            for v in t:
                p=np.zeros(3)
                for inf in v.skin:
                    b=inf.bone
                    Gb=G.get(b,np.eye(3)); Wb=W.get(b,np.zeros(3))
                    p+=Gb@np.array(inf.position)+Wb*inf.weight
                pts.append(p)
            out.append((pts, m.material, [v.uv for v in t]))
    return out

def draw(ax, tris, view, colors):
    # view: 'front' mira desde +Z hacia -Z (x horizontal); 'side' desde +X
    polys=[];cols=[];depth=[]
    for pts,mat,uv in tris:
        P=np.array(pts)
        if view=='front': xy=P[:,[0,1]]*[-1,1]; d=P[:,2].mean()
        else: xy=P[:,[2,1]]; d=-P[:,0].mean()
        polys.append(xy); depth.append(d)
        n=np.cross(P[1]-P[0],P[2]-P[0]); ln=np.linalg.norm(n)+1e-9
        shade=0.45+0.55*abs(n[2 if view=='front' else 0]/ln)
        c=np.array(colors(mat,uv))*shade; cols.append(np.clip(c,0,1))
    o=np.argsort(depth)
    ax.add_collection(PolyCollection([polys[i] for i in o],facecolors=[cols[i] for i in o],edgecolors='none'))
    allp=np.concatenate(polys); ax.set_xlim(allp[:,0].min()-.1,allp[:,0].max()+.1); ax.set_ylim(allp[:,1].min()-.1,allp[:,1].max()+.1)
    ax.set_aspect('equal'); ax.axis('off')
