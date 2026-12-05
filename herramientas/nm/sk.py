import sys, struct, math, numpy as np, re
sys.path.insert(0,'/home/claude/sc2/repo/tools/guests')
import olnk
def model(path):
    return olnk.pack_parts(open(path,'rb').read())[0]
def joints(m):
    n=struct.unpack_from('<H',m,0x12)[0]; b=struct.unpack_from('<I',m,0x40)[0]
    J=[]
    for k in range(n):
        r=m[b+0x40*k:b+0x40*(k+1)]
        q=struct.unpack_from('<4f',r,0); t=struct.unpack_from('<3f',r,0x10); a=struct.unpack_from('<3f',r,0x20)
        J.append(dict(q=q,t=np.array(t),a=a,parent=r[0x3d],idx=r[0x3e],kind=r[0x3f],raw=r))
    return J
def names(m):
    na=struct.unpack_from('<I',m,0x44)[0]
    return [s.decode() for s in re.findall(rb'[\x20-\x7e]+',m[na:])]
def Rax(ax,ang):
    c,s=math.cos(ang),math.sin(ang)
    if ax=='x': return np.array([[1,0,0],[0,c,-s],[0,s,c]])
    if ax=='y': return np.array([[c,0,s],[0,1,0],[-s,0,c]])
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def qm(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def world(J,order='zyx'):
    W={};G={}
    for i,j in enumerate(J):
        ax,ay,az=[v*2*math.pi for v in j['a']]
        Rr=np.eye(3)
        for c in order:
            Rr=Rr@Rax(c,{'x':ax,'y':ay,'z':az}[c])
        L=Rr@qm(j['q'])
        p=j['parent']
        if p==255: W[i]=j['t'].copy(); G[i]=L
        else: W[i]=W[p]+G[p]@j['t']; G[i]=G[p]@L
    return W,G
