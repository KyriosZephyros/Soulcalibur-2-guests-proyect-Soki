"""El agarre de Lamentation de Soki para las pistas 25 y 26 de SC2 (lo usan soki_e28 y soki_select)."""
import sys
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests'); sys.path.insert(0, '/home/claude/sc2/nm')
import retarget as RT, render_vmx as R
STANCE = 'pl1000_04_016'


def grip():
    """Lamentation en la mano derecha como en DoD: (posición en mm, giro tipo 2) en el marco de TE_R (joint 7)."""
    import numpy as np
    PAR, LOC, banks = RT.soki_data(); D = RT.D
    J = R.vmx_joints(open('/home/claude/sc2/soki.vmx', 'rb').read()); Grest = RT.sc2_rest(J)
    WPN = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)
    fr, tr = banks[STANCE]; Wd, Gd = D['pose'](PAR, LOC, tr, 0)
    Gh = Gd[17] @ RT.RY90 @ Grest[7]
    pos = [int(round(x)) for x in Gh.T @ (Wd[37] - Wd[17]) * 10]
    return pos, RT.rot_to_type2(Gh.T @ Gd[37] @ WPN.T)


GRIP = grip()
