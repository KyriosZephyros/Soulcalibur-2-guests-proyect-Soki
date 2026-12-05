import sys, math, struct, numpy as np
sys.path.insert(0,'/home/claude/sc2'); sys.path.insert(0,'/home/claude/sc2/repo/tools/guests'); sys.path.insert(0,'/home/claude/sc2/nm')
import olnk, sc2mot
from sk import model, joints, names
TYPES=[18,19,2,2,2,2,2,2,6,2,2,2,6,2,2,2,6,2,2,2,6,2,2,20,21,3,22]
NCH={18:0,19:4,2:3,6:1,20:3,21:3,3:3,22:3}
S=1/65536
def qmul(a,b):
    x1,y1,z1,w1=a; x2,y2,z2,w2=b
    return np.array([w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2, w1*w2-x1*x2-y1*y2-z1*z2])
def qmat(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def q_axis(axis,ang):
    s=math.sin(ang/2); return np.array([axis[0]*s,axis[1]*s,axis[2]*s,math.cos(ang/2)])
def q_type2(v):
    th,a,b=[x*S*2*math.pi for x in v]
    axis=(math.cos(a)*math.cos(b), math.sin(b), -math.sin(a)*math.cos(b))
    return q_axis(axis,th)
def q_type6(v):
    return q_axis((0,0,1),v[0]*S*2*math.pi)
def tracks(h,frame):
    out={}; c=0
    for i,t in enumerate(TYPES):
        if h['mask']>>i&1: out[i]=frame[c:c+NCH[t]]; c+=NCH[t]
    return out
def pose(J,tr,transpose=False):
    W={};G={}
    for j in range(21):
        i=j+2
        if i in tr:
            q=q_type2(tr[i]) if TYPES[i]==2 else q_type6(tr[i])
            R=qmat(q)
            if transpose: R=R.T
        else: R=np.eye(3)
        p=J[j]['parent']
        if p==255:
            base=np.zeros(3)
            if 1 in tr: base=np.array(tr[1][:3])/1000.0
            W[j]=base+J[j]['t']; G[j]=R
        else:
            W[j]=W[p]+G[p]@J[j]['t']; G[j]=G[p]@R
    return W,G
