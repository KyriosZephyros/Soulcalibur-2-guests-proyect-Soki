"""Prueba del arma: e28 de v24 con el arma fija respecto de la mano izquierda, para ver en el juego sus ejes.
  #160 postura: t25 = 0, t26 = sin giro            (la hoja sigue el eje X de la mano)
  #222 guardia: t25 = 0, t26 = 90 grados en Z      (la hoja sigue el eje Y de la mano)
  #225 guardia agachado: t25 = (300, 0, 0) mm, sin giro"""
import sys, numpy as np
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests')
import olnk, sc2mot, sc2pose as SP, retarget as RT, soki_select as S, soki_moveset as SM
from sk import Rax
Rz = Rax('z', np.pi / 2); Ry = Rax('y', -np.pi / 2)
assert np.allclose(Rz @ [1, 0, 0], [0, 1, 0]) and np.allclose(Ry @ [1, 0, 0], [0, 0, 1])
TEST = {160: ([0, 0, 0], RT.rot_to_type2(Rz)), 222: ([0, 0, 0], RT.rot_to_type2(Ry)), 225: ([0, 0, 0], RT.rot_to_type2(Rz))}
pk = open('/home/claude/sc2/soki_block/e28_pelea.bin', 'rb').read()
parts = list(olnk.pack_parts(pk)); ms = S.motions(parts[1])
for k, (p, r) in TEST.items():
    h, nf = sc2mot.decode(ms[k]); nst = sc2mot.stored_frames(h)
    out = []
    for f in range(nst):
        v = list(nf[f]); tr = SP.tracks(h, nf[f])
        # las pistas 25 y 26 son los últimos 6 valores (máscara con 25 y 26)
        v[-6:-3] = p; v[-3:] = [S.wrap16(x) for x in r]
        out.append(v)
    ms[k] = sc2mot.encode(out, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])
    print(k, SP.tracks(*[sc2mot.decode(ms[k])[0], sc2mot.decode(ms[k])[1][0]])[25:27] if False else SP.tracks(sc2mot.decode(ms[k])[0], sc2mot.decode(ms[k])[1][0])[25], SP.tracks(sc2mot.decode(ms[k])[0], sc2mot.decode(ms[k])[1][0])[26])
parts[1] = S.build_bank(SP and __import__('struct').unpack_from('<I', parts[1], 4)[0], ms)
open('/home/claude/sc2/soki_block/e28_calib2.bin', 'wb').write(olnk.build_pack(parts, alignment=olnk.pack_alignment(pk)))
print('ok')
