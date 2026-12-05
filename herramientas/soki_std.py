"""El esqueleto estándar del juego: con él calcula las poses de todos (la tabla 0x17C8D0 del XBE: el desplazamiento de
cada joint 0-20 desde su padre). Las manos van a sus objetivos (pistas 23, 24) y el arma a la mano izquierda (25, 26)
en ESTE esqueleto, no en el del modelo; así que las pistas se calculan con él."""
import sys, struct, copy, numpy as np
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests')
STD = [(0, 0, 0), (0.13, 0, 0), (0.24, 0, 0), (0.07, 0, 0), (0.22, 0, -0.1), (0.14, 0, 0), (0.3, 0.001, 0), (0.23, -0.001, 0),
       (0.22, 0, 0.1), (0.14, 0, 0), (0.3, 0.001, 0), (0.23, -0.001, 0), (0, 0, 0), (0.16, 0, -0.1), (0.44, -0.002, 0),
       (0.42, 0.002, 0), (0.096, -0.132, 0), (0.16, 0, 0.1), (0.44, -0.002, 0), (0.42, 0.002, 0), (0.096, -0.132, 0)]


def std(J):
    J = copy.deepcopy(J)
    for j, t in enumerate(STD):
        J[j]['t'] = np.array(t, float)
    return J
