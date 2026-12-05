import sys; sys.path.insert(0,'/home/claude/sc2'); sys.path.insert(0,'/home/claude/sc2/repo/tools/guests'); sys.path.insert(0,'/home/claude/sc2/nm')
import sc2pose as SP, soki_select as S, retarget as RT, numpy as np
Q=lambda v: SP.qmat(SP.q_type2(v))
SW=np.diag([-1.,1,1]); SZ=np.diag([1.,1,-1])
T2=lambda M:[S.wrap16(x) for x in RT.rot_to_type2(M)]
def espejo_piernas(c, sw=SW, sz=SZ):
    d=dict(c)
    if 14 in c: d[14]=T2(sw@Q(c[14])@sz)
    for a,b in zip(range(15,19),range(19,23)):
        va,vb=c.get(a),c.get(b)
        f=lambda v: None if v is None else (list(v) if len(v)!=3 else T2(sz@Q(v)@sz))
        if vb is not None: d[a]=f(vb)
        elif a in d: del d[a]
        if va is not None: d[b]=f(va)
        elif b in d: del d[b]
    return d
