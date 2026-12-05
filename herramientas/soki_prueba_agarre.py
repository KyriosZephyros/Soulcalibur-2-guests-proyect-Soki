"""Prueba del agarre (3 maneras de que el juego ponga el arma o las manos), sobre la e28 de pelea:
  160 postura          A: como ahora (arma respecto de la mano del esqueleto estándar)
  221-223 guardia      B: arma respecto de la mano del MODELO (la que se dibuja)
  225/227/228 guardia agachado  C: arma como ahora, objetivos de las manos (23/24) desde la clavícula ESTÁNDAR"""
import sys, numpy as np
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests'); sys.path.insert(0, '/home/claude/sc2/nm')
import olnk, sc2mot, sc2pose as SP, soki_select as S, render_vmx as R, soki_std as T, retarget as RT
J = R.vmx_joints(open('/home/claude/sc2/soki.vmx', 'rb').read()); Js = T.std(J)
pk = open('/home/claude/sc2/soki_block/e28_pelea.bin', 'rb').read()
parts = list(olnk.pack_parts(pk)); ms = S.motions(parts[1])
VAR = {221: 'B', 222: 'B', 223: 'B', 225: 'C', 227: 'C', 228: 'C'}
for k, var in VAR.items():
    h, fr = sc2mot.decode(ms[k]); n = sc2mot.stored_frames(h); out = []
    for f in range(n):
        t = SP.tracks(h, fr[f]); Ws, Gs = SP.pose(Js, t); Wm, Gm = SP.pose(J, t)
        if var == 'B':
            pw = Ws[7] + Gs[7] @ (np.array(t[25][:3]) / 1000); Rw = Gs[7] @ SP.qmat(SP.q_type2(t[26]))
            t[25] = [int(round(v)) for v in Gm[7].T @ (pw - Wm[7]) * 1000]
            t[26] = [S.wrap16(v) for v in RT.rot_to_type2(Gm[7].T @ Rw)]
        else:
            t[23] = [int(round(v)) for v in Gs[4].T @ (Wm[7] - Ws[4]) * 1000]
            t[24] = [int(round(v)) for v in Gs[8].T @ (Wm[11] - Ws[8]) * 1000]
        vals = []
        for i in range(len(SP.TYPES)):
            if h['mask'] >> i & 1: vals += list(t[i])
        out.append(vals)
    ms[k] = sc2mot.encode(out, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])
parts[1] = S.build_bank(__import__('struct').unpack_from('<I', parts[1], 4)[0], ms)
open('/home/claude/sc2/soki_block/e28_prueba_agarre.bin', 'wb').write(olnk.build_pack(parts, alignment=olnk.pack_alignment(pk)))
print('ok')
