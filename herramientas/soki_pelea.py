"""e28 de Soki (pelea): el moveset de Nightmare a la altura de Soki, con animaciones de Soki en su lugar.
  #160 (registro 0, la postura)        <- pl1000_04_016
  #222 (la guardia de pie, en bucle)   <- pl1000_04_192 entera (la guardia de Onimusha, piernas incluidas)
  #221 / #223 (entrar / salir de ella) <- mezclas entre las dos
  #225 (la guardia agachado)           <- piernas y altura de la de Nightmare, torso y brazos de pl1000_04_192
  #224 / #226 (entrar / salir de ella) <- igual, con la primera pose de la guardia arriba
Manos (pistas 23, 24): objetivos en el marco de SAKOTSU. Arma (25 posición en mm, 26 giro como los huesos): relativas
a su padre, que es el primer byte de x12 en la cabecera (9 = TE_R, 13 = TE_L; Nightmare usa 13): aquí 9, la mano
derecha, con el agarre fijo de DoD (Lamentation es el hueso 37, fijo a la mano 17).
La raíz en x/z y su giro, de la animación de Nightmare.
Todo con el esqueleto estándar del juego (soki_std): con él calcula las poses."""
import sys
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests'); sys.path.insert(0, '/home/claude/sc2/nm')
import numpy as np
import olnk, sc2mot, sc2pose as SP, retarget as RT, render_vmx as R
import soki_moveset as SM, soki_select as S, soki_std as T

STANCE, GUARD = 'pl1000_04_017', 'pl1000_04_192'   # la guardia de Onimusha (su bucle, cuerpo entero)
GUARD_DROP = 10      # grados: la guardia un poco más baja que la de 04_069 (el pecho algo inclinado)
GRIP = np.array([-7.2, -1.9, -7.2]) * 0.01                 # m: el hueso 37 desde la mano 17, en sus ejes (sin giro)
WPN = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)   # DoD -> el VMX de Lamentation (soki2vmx.WPN)
SLIDE = 0.227                                               # m: el arma hacia la punta, con el mango en el puño


def hands(W, G):
    t23 = [int(round(x)) for x in G[4].T @ (W[7] - W[4]) * 1000]
    t24 = [int(round(x)) for x in G[8].T @ (W[11] - W[8]) * 1000]
    return t23, t24


def weapon(J, W, G, ch=None):
    """El arma en la mano DERECHA (padre 9 = TE_R en la cabecera de la animación): su agarre de DoD, constante."""
    A = (RT.RY90 @ RT.sc2_rest(J)[7]).T             # ejes de la mano de SC2 -> los de la mano 17 de DoD
    M = A @ WPN.T                                   # ejes del arma en la mano (su X: la hoja)
    # el agarre de DoD deja el puño sobre la hoja; se corre el arma hacia la punta para que el mango pase por el puño
    # (el puño ocupa z -5..+5 cm en la mano): la guarda queda justo delante de él
    p = A @ GRIP + SLIDE * M[:, 0]
    if W is not None:
        # el juego pega el arma a la mano del esqueleto estándar, pero dibuja la mano (la malla) con los huesos del
        # modelo de Soki: el brazo va al objetivo de la pista 23 desde la clavícula DEL MODELO (en otro lugar que la
        # estándar), así que la mano dibujada queda corrida lo mismo que esa clavícula: se corre el arma igual
        Wm, _ = SP.pose(J, ch)
        p = p + G[7].T @ (Wm[4] - W[4])
    t25 = [int(round(x)) for x in p * 1000]
    return t25, [S.wrap16(x) for x in RT.rot_to_type2(M)]


def _rot_between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = np.dot(a, b); s = np.linalg.norm(v)
    if s < 1e-9: return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]) / s; ang = np.arctan2(s, c)
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


def game_hand(J, ch, target, side):
    """La mano que DIBUJA el juego: el brazo del modelo de Soki (sus largos) llevado al objetivo (en mm, en el marco de
    su clavícula, que es la del modelo) con la bisagra del codo; el giro de la mano, el de la animación sobre ese
    antebrazo. side 'R' (joints 4-7) o 'L' (8-11). Devuelve la posición de la mano y los ejes del antebrazo."""
    c, u, e, h = (4, 5, 6, 7) if side == 'R' else (8, 9, 10, 11)
    W, G = SP.pose(J, ch)
    Tg = W[c] + G[c] @ (np.array(target) / 1000)
    Sh = W[u]; a = np.linalg.norm(J[e]['t']); b = np.linalg.norm(J[h]['t'])
    d = min(np.linalg.norm(Tg - Sh), a + b - 1e-6)
    q = SP.q_type6(ch[e + 2]); ang0 = 2 * np.arctan2(q[2], q[3])
    ang = np.arccos(np.clip((d * d - a * a - b * b) / (2 * a * b), -1, 1)) * (np.sign(ang0) or 1)
    Ge = G[u] @ SP.qmat(SP.q_axis((0, 0, 1), ang))
    P = Sh + G[u] @ J[e]['t'] + Ge @ J[h]['t']
    Rm = _rot_between(P - Sh, Tg - Sh)
    return Sh + Rm @ (P - Sh), Rm @ Ge


def game_pose(J, ch, t23, t24):
    """La pose como la dibuja el juego (para las previas): el modelo, con cada brazo llevado a su objetivo."""
    W, G = SP.pose(J, ch); W = dict(W); G = dict(G)
    for side, tg, (c, u, e, h) in (('R', t23, (4, 5, 6, 7)), ('L', t24, (8, 9, 10, 11))):
        Tg = W[c] + G[c] @ (np.array(tg) / 1000)
        Sh = W[u]; a = np.linalg.norm(J[e]['t']); b = np.linalg.norm(J[h]['t'])
        d = min(np.linalg.norm(Tg - Sh), a + b - 1e-6)
        q = SP.q_type6(ch[e + 2]); ang0 = 2 * np.arctan2(q[2], q[3])
        ang = np.arccos(np.clip((d * d - a * a - b * b) / (2 * a * b), -1, 1)) * (np.sign(ang0) or 1)
        Ge = G[u] @ SP.qmat(SP.q_axis((0, 0, 1), ang))
        P = Sh + G[u] @ J[e]['t'] + Ge @ J[h]['t']
        Rm = _rot_between(P - Sh, Tg - Sh)
        G[u] = Rm @ G[u]; W[e] = Sh + G[u] @ J[e]['t']; G[e] = Rm @ Ge
        W[h] = Sh + Rm @ (P - Sh); G[h] = G[e] @ SP.qmat(SP.q_type2(ch[h + 2]))
    return W, G


ARMS_STD = False    # v85: el juego posa a Soki con SU esqueleto (el del modelo, medido en el juego: soki_huesos.bin)


def wscale(J):
    """La escala del personaje (fighter +0x3c0 = el largo del joint 1 / 0,13): el juego multiplica por ella la
    posición del arma en la mano (pista 25), así que se divide aquí. Medido: 0,19 / 0,13 = 1,4615."""
    return float(J[1]['t'][0]) / 0.13


def weapon_world(J, ch):
    """El arma como la pone el juego (padre 9, el de Soki forzado a 9 en el exe): mano 7 del modelo, pista 25 por la
    escala, giro de la 26."""
    W, G = SP.pose(J, ch)
    return W[7] + G[7] @ (np.array(ch[25][:3]) / 1000 * wscale(J)), G[7] @ SP.qmat(SP.q_type2(ch[26]))
LEFT_HOLE = np.array([0.078, -0.019, 0.0])   # m: el eje del mango en el puño izquierdo (medido en DoD; v86: y al revés)
LEFT_U = 0.30        # m: el hueco del puño izquierdo desde la guarda, hacia el pomo (el mango mide 0,49)


def RT_axis(n, a):
    K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def solve_arm(J, ch, side, D, Gdes, pole=None):
    """Gira el brazo (hombro, codo, mano) para que en el MODELO de Soki (sus largos) la mano quede en D con los ejes
    Gdes: el codo se dobla en su bisagra (mismo plano y sentido que en la animación) y el brazo apunta a D. Cambia las
    pistas del hombro, el codo y la mano de `ch` (en su lugar)."""
    c, u, e, h = (4, 5, 6, 7) if side == 'R' else (8, 9, 10, 11)
    W, G = SP.pose(J, ch)
    Sh = W[u]; a = np.linalg.norm(J[e]['t']); b = np.linalg.norm(J[h]['t'])
    d = min(np.linalg.norm(D - Sh), a + b - 1e-4)
    q = SP.q_type6(ch[e + 2]); ang0 = 2 * np.arctan2(q[2], q[3])
    if pole is not None:
        # el codo donde está en DoD (su plano y su lado): el brazo en el plano hombro-codo-mano de DoD, con los largos
        # del modelo, la mano en D; el eje de la bisagra (Z del brazo) es la normal de ese plano
        uu = (D - Sh) / np.linalg.norm(D - Sh)
        vv = (pole - Sh) - ((pole - Sh) @ uu) * uu; vv /= np.linalg.norm(vv)
        al = np.arccos(np.clip((a * a + d * d - b * b) / (2 * a * d), -1, 1))
        E = Sh + a * (np.cos(al) * uu + np.sin(al) * vv)
        x = (E - Sh) / np.linalg.norm(E - Sh); fd = (Sh + uu * d - E); fd /= np.linalg.norm(fd)
        z = np.cross(x, fd); z /= np.linalg.norm(z)
        ang = np.arctan2(fd @ np.cross(z, x), fd @ x)
        if ang0 and np.sign(ang) != np.sign(ang0):
            z = -z; ang = -ang
        Gu = np.column_stack([x, np.cross(z, x), z])
        ch[u + 2] = [S.wrap16(x_) for x_ in RT.rot_to_type2(G[c].T @ Gu)]
        ch[e + 2] = [S.wrap16(int(round(ang / (2 * np.pi) * 65536)))]
        Ge = Gu @ SP.qmat(SP.q_type6(ch[e + 2]))
        ch[h + 2] = [S.wrap16(x_) for x_ in RT.rot_to_type2(Ge.T @ Gdes)]
        return
    ang = np.arccos(np.clip((d * d - a * a - b * b) / (2 * a * b), -1, 1)) * (np.sign(ang0) or 1)
    Le = SP.qmat(SP.q_axis((0, 0, 1), ang))
    P = Sh + G[u] @ J[e]['t'] + G[u] @ Le @ J[h]['t']
    Gu = _rot_between(P - Sh, D - Sh) @ G[u]
    ch[u + 2] = [S.wrap16(x) for x in RT.rot_to_type2(G[c].T @ Gu)]
    ch[e + 2] = [S.wrap16(int(round(ang / (2 * np.pi) * 65536)))]
    Ge = Gu @ SP.qmat(SP.q_type6(ch[e + 2]))
    ch[h + 2] = [S.wrap16(x) for x in RT.rot_to_type2(Ge.T @ Gdes)]


def lower_hips(ch, J, drop):
    """Baja la cadera `drop` metros con los pies quietos en el suelo (mismo lugar y giro): cada pierna se dobla en su
    rodilla, en el plano en que ya estaba (más flexionada, como la guardia baja de Onimusha)."""
    W, G = SP.pose(J, ch)
    out = {k: (list(v) if not isinstance(v, np.ndarray) else v.copy()) for k, v in ch.items()}
    out[1] = list(ch[1]); out[1][1] = int(round(ch[1][1] - drop * 1000))
    for u, e, h, toe in ((13, 14, 15, 16), (17, 18, 19, 20)):
        # el pie; la rodilla, hacia donde ya se doblaba (y hacia la punta del pie: con la pierna recta, solo hacia allá)
        mid = (W[u] + W[h]) / 2; bend = W[e] - mid; fwd = W[toe] - W[h]; fwd[1] = 0
        dirp = bend / (np.linalg.norm(bend) + 1e-9) * min(1, np.linalg.norm(bend) / 0.05) + 0.5 * fwd / np.linalg.norm(fwd)
        D, Gd, pole = W[h], G[h], mid + 0.5 * dirp / np.linalg.norm(dirp)
        Wn, Gn = SP.pose(J, out)
        Sh = Wn[u]; a = np.linalg.norm(J[e]['t']); b = np.linalg.norm(J[h]['t'])
        d = min(np.linalg.norm(D - Sh), a + b - 1e-4)
        uu = (D - Sh) / np.linalg.norm(D - Sh)
        vv = (pole - Sh) - ((pole - Sh) @ uu) * uu; vv /= np.linalg.norm(vv)
        al = np.arccos(np.clip((a * a + d * d - b * b) / (2 * a * d), -1, 1))
        E = Sh + a * (np.cos(al) * uu + np.sin(al) * vv)
        x = (E - Sh) / np.linalg.norm(E - Sh); fd = Sh + uu * d - E; fd /= np.linalg.norm(fd)
        z = np.cross(x, fd); z /= np.linalg.norm(z)
        ang = np.arctan2(fd @ np.cross(z, x), fd @ x)
        q = SP.q_type6(ch[e + 2]); ang0 = 2 * np.arctan2(q[2], q[3])
        if ang0 and np.sign(ang) != np.sign(ang0):
            z = -z; ang = -ang
        Gu = np.column_stack([x, np.cross(z, x), z])
        out[u + 2] = [S.wrap16(v) for v in RT.rot_to_type2(Gn[12].T @ Gu)]
        out[e + 2] = [S.wrap16(int(round(ang / (2 * np.pi) * 65536)))]
        Ge = Gu @ SP.qmat(SP.q_type6(out[e + 2]))
        out[h + 2] = [S.wrap16(v) for v in RT.rot_to_type2(Ge.T @ Gd)]
    return out


STANCE_HIP = 0.13


def plant_feet(ch, J, floor):
    """Cada pie sube o baja (sin girar) hasta que su punta quede en `floor`; la rodilla se dobla para llegar, con la
    cadera quieta (la misma resolución de pierna que lower_hips)."""
    W, G = SP.pose(J, ch)
    out = {k: (list(v) if not isinstance(v, np.ndarray) else v.copy()) for k, v in ch.items()}
    for u, e, h, toe in ((13, 14, 15, 16), (17, 18, 19, 20)):
        D = W[h] + np.array([0, floor - W[toe][1], 0]); Gd = G[h]
        mid = (W[u] + W[h]) / 2; bend = W[e] - mid; fwd = W[toe] - W[h]; fwd[1] = 0
        dirp = bend / (np.linalg.norm(bend) + 1e-9) * min(1, np.linalg.norm(bend) / 0.05) + 0.5 * fwd / np.linalg.norm(fwd)
        pole = mid + 0.5 * dirp / np.linalg.norm(dirp)
        Wn, Gn = SP.pose(J, out)
        Sh = Wn[u]; a = np.linalg.norm(J[e]['t']); b = np.linalg.norm(J[h]['t'])
        d = min(np.linalg.norm(D - Sh), a + b - 1e-4)
        uu = (D - Sh) / np.linalg.norm(D - Sh)
        vv = (pole - Sh) - ((pole - Sh) @ uu) * uu; vv /= np.linalg.norm(vv)
        al = np.arccos(np.clip((a * a + d * d - b * b) / (2 * a * d), -1, 1))
        E = Sh + a * (np.cos(al) * uu + np.sin(al) * vv)
        x = (E - Sh) / np.linalg.norm(E - Sh); fd = Sh + uu * d - E; fd /= np.linalg.norm(fd)
        z = np.cross(x, fd); z /= np.linalg.norm(z)
        ang = np.arctan2(fd @ np.cross(z, x), fd @ x)
        q = SP.q_type6(ch[e + 2]); ang0 = 2 * np.arctan2(q[2], q[3])
        if ang0 and np.sign(ang) != np.sign(ang0):
            z = -z; ang = -ang
        Gu = np.column_stack([x, np.cross(z, x), z])
        out[u + 2] = [S.wrap16(v) for v in RT.rot_to_type2(Gn[12].T @ Gu)]
        out[e + 2] = [S.wrap16(int(round(ang / (2 * np.pi) * 65536)))]
        Ge = Gu @ SP.qmat(SP.q_type6(out[e + 2]))
        out[h + 2] = [S.wrap16(v) for v in RT.rot_to_type2(Ge.T @ Gd)]
    return out


SC2_FLOOR = -0.015   # m: la punta del pie en el suelo de SC2 (la postura 04_016, ya probada en el juego)


def stance_soki(J, dod, loop):
    """La postura: 04_017 con la cadera y las piernas (pistas 14-22) de la guardia 04_192 bajada GUARD_HIP; sube hasta
    que el pie más alto toque el suelo de SC2 y el otro pie se apoya también (los dos a nivel)."""
    up = loop(dod(STANCE)); legs = [lower_hips(c, J, GUARD_HIP) for c in loop(dod(GUARD))]
    def toes(c):
        W, _ = SP.pose(J, c); return W[16][1], W[20][1]
    out = []
    for i, c in enumerate(up):
        g = legs[i % len(legs)]; d = dict(c)
        for k in range(14, 23): d[k] = g[k]
        d[1] = [c[1][0], g[1][1]] + list(c[1][2:])
        out.append(d)
    lift = int(round((SC2_FLOOR - max(toes(out[0]))) * 1000))
    res = []
    for d in out:
        d[1] = [d[1][0], d[1][1] + lift] + list(d[1][2:])
        res.append(plant_feet(d, J, SC2_FLOOR))
    return res


STANCE_HIP = 0.13
GUARD_ARMS = 0.11    # m: manos, codos y espada de la guardia más abajo (respecto del cuerpo), como en Onimusha
GUARD_HIP = 0.15     # m: la cadera de la guardia, más baja que en 04_192 (como se ve en Onimusha)


def select_skeleton(J):
    """El esqueleto con que el SELECT dibuja a Soki (medido con capturas): el del modelo, pero con el antebrazo
    estándar (23 cm, no 28,5): allí no hay IK que lleve la mano al objetivo, así que la mano queda donde la deja ese
    antebrazo más corto."""
    import copy
    Jd = copy.deepcopy(J)
    for j in (7, 11): Jd[j]['t'] = np.array(T.STD[j], float)
    return Jd


def armado(J, ch, select=False):
    """Manos y arma. El juego calcula la pose con el esqueleto estándar y pega el arma a ESA mano derecha, pero dibuja
    los brazos con el modelo de Soki (otros largos y clavículas). Así que los brazos se resuelven en el modelo: cada
    mano DIBUJADA queda donde debe (posición y giro de la animación de DoD), con los objetivos 23/24 en ese mismo
    punto; y el arma se pone en la mano derecha dibujada (agarre de DoD, mango en el puño) y se pasa al marco de la
    mano estándar (el de las pistas 25/26). Con las dos manos juntas (guardia), la izquierda va al mango."""
    Jp = T.std(J) if (select or ARMS_STD) else J
    Ws, Gs = SP.pose(Jp, ch)                        # la animación: dónde y cómo van las manos
    out = {k: list(v) for k, v in ch.items()}
    A = (RT.RY90 @ RT.sc2_rest(J)[7]).T             # ejes de la mano de SC2 -> los de la mano 17 de DoD
    M = A @ WPN.T                                   # ejes del arma en la mano (su X: la hoja)
    p = A @ GRIP + SLIDE * M[:, 0]                  # el mango en el puño (el agarre de DoD, corrido hacia la punta)
    DR, GR = Ws[7], Gs[7]
    Wmod = SP.pose(J, ch)[0]; W0 = Wmod[0]
    # v84: en la pelea el juego dibuja con el esqueleto estándar (torso ~10 cm más bajo, hombros en otro lugar): la
    # mano de DoD se lleva desde el hombro del modelo al hombro estándar (misma dirección, largo de brazo a escala), si
    # no quedaba alta respecto del torso y los brazos se doblaban y cruzaban
    std_arms = ARMS_STD and not select
    ka = (0.30 + 0.23) / (np.linalg.norm(J[6]['t']) + np.linalg.norm(J[7]['t']))
    def mapR(P): return Ws[5] + (P - Wmod[5]) * ka if std_arms else P
    def mapL(P): return Ws[9] + (P - Wmod[9]) * ka if std_arms else P
    if 'hR' in ch:                                  # donde están de verdad en DoD (no donde caen con el esqueleto estándar)
        DR = mapR(W0 + ch['hR'])
    # la izquierda: sola, donde la pone la animación; junto a la derecha (a menos de 25 cm), con el puño en el mango
    # cerca del pomo, como en DoD (la derecha junto a la guarda, la izquierda arriba, con un puño de espacio entre
    # las dos): su eje Z (el hueco del puño) se gira hacia el mango, por el lado más cercano
    pw, dh = DR + GR @ p, -(GR @ M)[:, 0]           # la guarda y la dirección hacia el pomo
    k = np.clip((0.35 - np.linalg.norm(Ws[11] - Ws[7])) / 0.10, 0, 1)
    z = Gs[11][:, 2]
    R = _rot_between(z, dh if z @ dh >= 0 else -dh)
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    ang = np.arctan2(np.linalg.norm(ax) / 2, (np.trace(R) - 1) / 2)
    GL = (np.eye(3) if ang < 1e-6 else RT_axis(ax / np.linalg.norm(ax), k * ang)) @ Gs[11]
    junto = pw + LEFT_U * dh - GL @ LEFT_HOLE
    DL = Ws[11] + k * (junto - Ws[11])
    if 'hL' in ch:                                  # la de DoD (ya va en el mango, a ~25 cm de la guarda), con el
        DL = mapL(W0 + ch['hL'])                    # hueco del puño llevado justo al eje del mango si van juntas
        hole = DL + GL @ LEFT_HOLE; u = (hole - pw) @ dh
        DL = DL + k * (pw + u * dh - hole)
    eR = mapR(W0 + ch['eR']) if 'eR' in ch else None
    eL = mapL(W0 + ch['eL']) if 'eL' in ch else None
    # con el que se dibujan los brazos: en la pelea, el ESTÁNDAR (v83: el juego dibuja la mano donde la mano estándar,
    # así que el arma va fija en ella, como en todos los personajes); en el select, el del modelo con antebrazo estándar
    Jd = select_skeleton(J) if select else (T.std(J) if ARMS_STD else J)
    solve_arm(Jd, out, 'R', DR, GR, eR)
    solve_arm(Jd, out, 'L', DL, GL, eL)
    Wm, Gm = SP.pose(Jd, out)                       # las manos dibujadas
    mm = lambda v: [int(round(x)) for x in v * 1000]
    t23 = mm(Gm[4].T @ (Wm[7] - Wm[4])); t24 = mm(Gm[8].T @ (Wm[11] - Wm[8]))
    W2, G2 = SP.pose(Jp, out)                       # la mano con estos brazos: el marco de 25/26
    t25 = mm(G2[7].T @ (Wm[7] + Gm[7] @ p - W2[7]) / (1.0 if Jp is not J else wscale(J)))
    t26 = [S.wrap16(x) for x in RT.rot_to_type2(G2[7].T @ Gm[7] @ M)]
    out.update({23: t23, 24: t24, 25: t25, 26: t26})
    return out


def lower_arms(ch, J, deg):
    """Baja las dos manos (y con ellas la espada) inclinando el pecho (joint 1) hacia adelante sobre el eje de lado a
    lado: los dos brazos y la espada bajan juntos, sin que cambie el agarre; el cuello se gira al revés para que la
    cabeza siga mirando igual."""
    W, G = SP.pose(T.std(J), ch)
    n = W[9] - W[5]; n[1] = 0; n /= np.linalg.norm(n)          # de la derecha a la izquierda, horizontal
    a = np.radians(deg); K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    Rw = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
    out = {k: list(v) for k, v in ch.items()}
    G1 = Rw @ G[1]
    out[3] = [S.wrap16(x) for x in RT.rot_to_type2(G[0].T @ G1)]          # pecho
    out[4] = [S.wrap16(x) for x in RT.rot_to_type2(G1.T @ G[2])]          # cuello: la cabeza como estaba
    return out


def encode_over(base_raw, frames, J, nframes=None):
    h, nf = sc2mot.decode(base_raw)
    if nframes: h = dict(h, frames=nframes)       # v101: más corta que la de Nightmare
    nst = sc2mot.stored_frames(h)
    frames = S.resample(frames, nst)
    out = []
    for f in range(nst):
        base = SP.tracks(h, nf[f]); src = frames[f]
        src = armado(J, src)               # manos y arma, como las dibuja el juego (y el giro de las manos)
        extra = {k: src[k] for k in (23, 24, 25, 26)}
        vals = []
        for i, t in enumerate(SP.TYPES):
            if not (h['mask'] >> i & 1):
                continue
            if i == 1:
                b = list(base[1]); vals += [b[0], src[1][1], b[2]] + b[3:]
            elif 2 <= i <= 22:
                vals += [S.wrap16(x) for x in src[i]]
            elif i in extra:
                vals += extra[i]
            else:
                vals += list(base[i])
        out.append(vals)
    # la cabecera: el arma (accesorio 0) con la mano derecha (pista 9) de padre, y sin el giro extra que el juego le
    # da al arma en la mano con la marca 0x1000 (0x7FA2B): el agarre ya va completo en las pistas 25 y 26
    x12 = bytes([9]) + bytes(h['x12'][1:])
    return sc2mot.encode(out, h['frames'], h['flags'] & ~0x1000, h['mask'], h['x10'], x12)


def build():
    PAR, LOC, banks = RT.soki_data()
    J = R.vmx_joints(open('/home/claude/sc2/soki.vmx', 'rb').read())
    def dod(name):
        fr, tr = banks[name]
        return RT.retarget(PAR, LOC, tr, fr, J, escala_altura=1.0)
    def loop(chs, k=8):
        chs = list(chs)
        for j in range(k):
            t = (j + 1) / (k + 1)
            chs[len(chs) - k + j] = S.blend(chs[len(chs) - k + j], chs[0], t)
        return chs
    def mix(a, b, n):
        out = []
        for f in range(n):
            t = f / max(1, n - 1); t = t * t * (3 - 2 * t)
            out.append(S.blend(a, b, t))
        return out
    stance = stance_soki(J, dod, loop)      # 04_017 con las piernas de la guardia
    def arms_down(c, dy):
        c = dict(c)
        for kk in ('hR', 'hL', 'eR', 'eL'):
            if kk in c: c[kk] = c[kk] - np.array([0, dy, 0])
        return c
    guard = [arms_down(lower_hips(c, J, GUARD_HIP), GUARD_ARMS) for c in loop(dod(GUARD))]   # 04_192, cadera y brazos más bajos
    # los pies de 04_192 quedan ~8 cm más abajo que los de la postura (el suelo de DoD): todo sube hasta que la punta
    # del pie más baja quede a la altura de las de la postura (el suelo de SC2); las piernas no cambian
    def toe_y(c):
        W, _ = SP.pose(J, c); return min(W[16][1], W[20][1])
    lift = toe_y(stance[0]) - toe_y(guard[0])
    for c in guard: c[1] = [c[1][0], int(round(c[1][1] + lift * 1000))] + list(c[1][2:])
    nm28 = open('/home/claude/sc2/nm/nightmare/bloque10_pieza28.bin', 'rb').read()
    ms = S.motions(olnk.pack_parts(nm28)[1])
    n = lambda k: sc2mot.stored_frames(sc2mot.header(ms[k]))
    def nm(k):
        h, f = sc2mot.decode(ms[k])
        return [SP.tracks(h, v) for v in f[:sc2mot.stored_frames(h)]]
    def crouched(k, upper, legs=None, ry=SM.ROOT_Y, girar=True):
        # piernas (KOSHI y piernas: pistas 14-22) y altura de Nightmare (a la de Soki), el resto de `upper`; la cadera
        # de Nightmare girada en vertical, con UN solo ángulo (el del primer cuadro), hacia donde mira la de Soki
        # v146: `legs`: las piernas de otra animación (de otro personaje de SC2), con su altura por `ry`
        legs = legs or nm(k); upper = S.resample(upper, len(legs)); out = []
        yaw = lambda M: np.arctan2(M[0, 2], M[2, 2])     # el eje Z de la cadera: de lado a lado, horizontal
        d = yaw(SP.qmat(SP.q_type2(upper[0][14]))) - yaw(SP.qmat(SP.q_type2(legs[0][14]))) if girar else 0.0
        Ry = np.array([[np.cos(d), 0, np.sin(d)], [0, 1, 0], [-np.sin(d), 0, np.cos(d)]])
        for a, b in zip(legs, upper):
            ch = {1: [a[1][0], int(round(a[1][1] * ry)), a[1][2]] + list(a[1][3:])}
            for i in range(2, 23): ch[i] = list(a[i] if i >= 14 and i in a else b[i])
            for kk in ('hR', 'hL', 'eR', 'eL'):
                if kk in b: ch[kk] = b[kk]
            ch[14] = [S.wrap16(x) for x in RT.rot_to_type2(Ry @ SP.qmat(SP.q_type2(a[14])))]
            out.append(ch)
        return out
    g222 = guard                    # la guardia de pie: 04_192 entera
    rep = {
        160: encode_over(ms[160], stance, J),
        222: encode_over(ms[222], g222, J),
        221: encode_over(ms[221], mix(stance[0], g222[0], n(221)), J),
        223: encode_over(ms[223], mix(g222[0], stance[0], n(223)), J),
        225: encode_over(ms[225], crouched(225, guard), J),
        224: encode_over(ms[224], crouched(224, [guard[0]]), J),
        226: encode_over(ms[226], crouched(226, mix(guard[0], stance[0], n(226))), J),   # v142: a la postura
    }
    # v142: agacharse sin guardia con la espada como en la postura de pelea (antes: los brazos de Nightmare): 209
    # agachado, 219 / 220 bajar / subir; y las transiciones entre guardia y agachado, mezclando guardia y postura
    rep[224] = encode_over(ms[224], crouched(224, mix(stance[0], guard[0], n(224))), J)
    rep[209] = encode_over(ms[209], crouched(209, stance), J)
    for k_, a_, b_ in ((219, stance[0], stance[0]), (220, stance[0], stance[0]), (229, guard[0], stance[0]),
                       (230, stance[0], guard[0]), (231, guard[0], stance[0]), (232, stance[0], guard[0]),
                       (227, guard[0], guard[0]), (228, guard[0], guard[0])):
        rep[k_] = encode_over(ms[k_], crouched(k_, mix(a_, b_, n(k_))), J)
    import soki_movs
    rep.update(soki_movs.reemplazos(ms, dod, J, n, stance, lambda raw, fr, J, nf=None: encode_over(raw, fr, J, nf), loop, nm))
    # v145: caminar / correr en ciclo (adelante, atrás, de lado): el ciclo de DoD (2 pasos, ~2 m, cuadro 29 = 0) entero y
    # a la velocidad de Nightmare: la animación dura lo que tarda Nightmare en recorrer esos 2 m (adelante 83 cuadros en
    # vez de 30), con la raíz avanzando parejo; antes el ciclo de DoD iba en 30 cuadros (piernas al doble o más de
    # rápido, pies resbalando: entrecortado). v144 (piernas de Nightmare) se veía igual de entrecortado
    import soki_movs as SMV
    def ciclo(k, name):
        h, f = sc2mot.decode(ms[k]); N = sc2mot.stored_frames(h); f = f[:N]
        x0, z0 = f[0][0], f[0][2]; dx, dz = f[-1][0] - x0, f[-1][2] - z0
        dn = float(np.hypot(dx, dz)); v = dn / (N - 1); ux, uz = dx / dn, dz / dn
        chs = SMV.al_suelo(J, dod(name), stance[0])
        dd = float(np.hypot(chs[-1][1][0] - chs[0][1][0], chs[-1][1][2] - chs[0][1][2]))
        # v147: tantos ciclos de DoD como quepan en lo que recorre Nightmare (correr: 2), a su misma velocidad
        nc = max(1, int(round(v * (N - 1) / dd)))
        if nc > 1:
            ch1 = chs; chs = []
            for c_ in range(nc):
                for q in ch1[:-1]:
                    q = dict(q); q[1] = [q[1][0] + c_ * (ch1[-1][1][0] - ch1[0][1][0]), q[1][1],
                                         q[1][2] + c_ * (ch1[-1][1][2] - ch1[0][1][2])] + list(q[1][3:]); chs.append(q)
            q = dict(ch1[-1]); q[1] = [q[1][0] + (nc - 1) * (ch1[-1][1][0] - ch1[0][1][0]), q[1][1],
                                       q[1][2] + (nc - 1) * (ch1[-1][1][2] - ch1[0][1][2])] + list(q[1][3:]); chs.append(q)
            dd *= nc
        L = int(round(dd / v)) + 1
        fr = []
        for g in range(L):
            vv = list(f[0]); d = dd * g / (L - 1)
            vv[0] = int(round(x0 + ux * d)); vv[2] = int(round(z0 + uz * d)); fr.append(vv)
        base = sc2mot.encode(fr, L, h['flags'], h['mask'], h['x10'], h['x12'])
        print('  ciclo', k, name, N, '->', L, 'cuadros')
        return encode_over(base, chs, J)
    def por_distancia(k, name):     # no cíclicas (el paso de lado que arranca y se detiene): el ciclo de DoD entero
        h, f = sc2mot.decode(ms[k]); N = sc2mot.stored_frames(h); f = f[:N]
        d = [float(np.hypot(v_[0] - f[0][0], v_[2] - f[0][2])) for v_ in f]
        chs = SMV.al_suelo(J, dod(name), stance[0]); out = []
        for g in range(N):
            dm = max(max(d[:g + 1]), 1e-6) if False else max(d)
            t = min(1.0, max(d[:g + 1]) / max(dm, 1)) * (len(chs) - 1); a_ = min(int(t), len(chs) - 1); b_ = min(a_ + 1, len(chs) - 1)
            out.append(S.blend(chs[a_], chs[b_], t - a_) if b_ > a_ else chs[a_])
        return encode_over(ms[k], out, J)
    # v146: (PIERNAS=MITSU / YOSHI) las piernas de la caminata de Mitsurugi o de Yoshimitsu (son de SC2: sus pasos van
    # con lo que avanza la raíz, igual que Nightmare: mismos registros, mismo avance) y el cuerpo de la postura de Soki
    import os
    PIERNAS = os.environ.get('PIERNAS', 'MITSU2')   # v149: todo el desplazamiento con el de Mitsurugi (v147/148: DoD)
    if PIERNAS == 'MITSU2':
        # v149: caminar, correr, dashes, pasos de lado, arranques y frenadas: las piernas, la cadera y el balanceo del
        # torso (columna, cuello y cabeza, como cambio respecto de su postura) de Mitsurugi; brazos y espada en la
        # postura de Soki. Sus animaciones van con el sistema de movimiento de SC2 (mismos registros y avance)
        pp = olnk.pack_parts(open(SMV.MITSU, 'rb').read()); oms = S.motions(pp[1])
        def otro(m):
            h, f = sc2mot.decode(oms[m]); return [SP.tracks(h, v) for v in f[:sc2mot.stored_frames(h)]]
        ref = otro(172)[0]                                  # la postura de Mitsurugi
        ry = nm(160)[0][1][1] * SM.ROOT_Y / ref[1][1]
        Q = lambda v: SP.qmat(SP.q_type2(v))
        from scipy.spatial.transform import Rotation as Rot
        BAL = float(os.environ.get('BALANCEO', '0.75'))   # v150: más (0.5: torso tieso al correr)
        # v152: Mitsurugi pelea con el otro lado adelante que Soki: sus piernas en espejo (izquierda <-> derecha), y para
        # los que van de lado, el del lado contrario (en espejo va hacia el mismo lado que el de Nightmare)
        import espejo as ESP
        MIT = {199: 239, 201: 241, 320: 95, 321: 99, 322: 100, 323: 97, 324: 101, 325: 98, 326: 102, 327: 103,
               328: 104, 329: 105, 330: 106, 351: 290, 352: 292, 353: 303, 354: 291, 355: 293, 356: 304, 357: 317,
               358: 96, 359: 294, 360: 289, 361: 311, 362: 312, 205: 221, 236: 247, 237: 248, 238: 249}
        for k_, m_ in MIT.items():
            # v151: la cadera tal cual la de Mitsurugi (girar=False): girada hacia donde mira la de la postura de Soki
            # (de lado), las piernas corrían apuntando a otro lado
            src = otro(m_); legs = [ESP.espejo_piernas(c) for c in src]
            fr = crouched(k_, [stance[0]], legs=legs, ry=ry, girar=False)
            for ch, a in zip(fr, src):
                for i in (2, 3, 4, 5):
                    if i in a and i in ref:
                        dM = ESP.SZ @ (Q(ref[i]).T @ Q(a[i])) @ ESP.SZ                  # en espejo
                        dR = Rot.from_matrix(dM).as_rotvec() * BAL   # el balanceo, a medias
                        ch[i] = [S.wrap16(x) for x in RT.rot_to_type2(Q(stance[0][i]) @ Rot.from_rotvec(dR).as_matrix())]
            # v153: las manos y codos (hR / hL / eR / eL, desde los que el juego arma brazos y espada) eran los de la
            # postura, fijos respecto de la raíz: al balancearse el torso el brazo izquierdo se hundía en el cuerpo.
            # Ahora siguen al pecho (articulación 1): la misma posición respecto del pecho que en la postura
            Ws, Gs = SP.pose(J, stance[0])
            for ch in fr:
                Wn, Gn = SP.pose(J, ch)
                for kk in ('hR', 'hL', 'eR', 'eL'):
                    if kk in stance[0]:
                        loc = Gs[1].T @ (Ws[0] + np.asarray(stance[0][kk], float) - Ws[1])
                        ch[kk] = Gn[1] @ loc + Wn[1] - Wn[0]
            # v150: los pies al suelo: v149 dejaba la raíz ~12 cm alta (las piernas de Mitsurugi en el esqueleto de
            # Soki): pies flotando, sin sonido de pasos. La altura se corre para que el pie más bajo de toda la
            # animación toque el suelo de la postura (las fases en el aire al correr se mantienen)
            tmin = min(min(SP.pose(J, c)[0][16][1], SP.pose(J, c)[0][20][1]) for c in fr)
            off = int(round((toe_y(stance[0]) - tmin) * 1000))
            for c in fr: c[1] = [c[1][0], c[1][1] + off] + list(c[1][2:])
            rep[k_] = SMV.a_media(encode_over(ms[k_], fr, J))   # v154: a media tasa (espacio para lo de Mitsurugi)
        print('  desplazamiento con el de Mitsurugi:', len(MIT), 'animaciones')
    elif PIERNAS in ('MITSU', 'YOSHI'):
        path = SMV.MITSU if PIERNAS == 'MITSU' else SMV.YOSHI
        pp = olnk.pack_parts(open(path, 'rb').read()); oms = S.motions(pp[1])
        CAM = {'MITSU': {199: 239, 201: 241, 351: 291, 354: 290, 324: 102, 326: 101, 327: 104, 328: 103, 329: 106,
                         330: 105, 160: 172},
               'YOSHI': {199: 190, 201: 192, 351: 52, 354: 57, 324: 297, 326: 298, 327: 303, 328: 304, 329: 302,
                         330: 301, 160: 94}}[PIERNAS]
        def otro(m):
            h, f = sc2mot.decode(oms[m]); return [SP.tracks(h, v) for v in f[:sc2mot.stored_frames(h)]]
        ry = nm(160)[0][1][1] * SM.ROOT_Y / otro(CAM[160])[0][1][1]
        for k_, m_ in CAM.items():
            if k_ == 160: continue
            rep[k_] = encode_over(ms[k_], crouched(k_, [stance[0]], legs=otro(m_), ry=ry), J)
        print('  caminata con las piernas de', PIERNAS, '(altura x%.3f)' % ry)
    else:
        # v147: + correr adelante (321, el de Nightmare hasta ahora: con su cuerpo) con la carrera de DoD (04_033, 2
        # ciclos) y correr atrás (322: antes el dash atrás 04_042 forzado a bucle) con el caminar atrás
        for k_, nm_ in ((199, 'pl1000_04_034'), (201, 'pl1000_04_035'), (324, 'pl1000_04_037'), (326, 'pl1000_04_036'),
                        (327, 'pl1000_04_037'), (328, 'pl1000_04_036'), (329, 'pl1000_04_037'), (330, 'pl1000_04_036'),
                        (321, 'pl1000_04_033'), (322, 'pl1000_04_035')):
            rep[k_] = SMV.a_media(ciclo(k_, nm_))      # a media tasa (espacio: son más largas)
        # v147: los que arrancan o frenan (dash adelante / atrás / de lado, paso de lado): la animación de DoD según lo
        # que avanza Nightmare (los pies van con el cuerpo; antes por tiempo)
        # v148: arranques, dashes y frenadas (antes las frenadas y 205 / 360 / 362 eran de Nightmare, con sus brazos): la
        # animación de DoD según lo que avanza el cuerpo (los ciclos siguen dando pasos; los dashes, una vez) y unidos a lo
        # que viene antes y después: entran desde la postura (o el ciclo del que vienen) y salen hacia el ciclo que
        # sigue (o la postura), mezclando, para que no salte la pose al cambiar de animación
        P4 = lambda n: 'pl1000_04_%03d' % n
        cache = {}
        def dchs(n):
            if n not in cache: cache[n] = SMV.al_suelo(J, dod(P4(n)), stance[0])
            return cache[n]
        def pose_de(x):
            return stance[0] if x == 'P' else dchs(x)[0]
        def locomocion(k, n, ciclo_, entra, sale):
            h, f = sc2mot.decode(ms[k]); N = sc2mot.stored_frames(h); f = f[:N]
            chs = dchs(n); M = len(chs) - 1
            d = [float(np.hypot(v_[0] - f[0][0], v_[2] - f[0][2])) for v_ in f]
            run = [max(d[:g + 1]) for g in range(N)]
            dd = float(np.hypot(chs[-1][1][0] - chs[0][1][0], chs[-1][1][2] - chs[0][1][2]))
            out = []
            for g in range(N):
                t = (run[g] / dd * M) % M if ciclo_ else min(1.0, run[g] / max(run[-1], 1)) * M
                a_ = int(t); b_ = min(a_ + 1, M)
                c = S.blend(chs[a_], chs[b_], t - a_) if b_ > a_ else chs[a_]
                c = dict(c); c[1] = [0, c[1][1], 0] + list(c[1][3:])
                out.append(c)
            nin = min(8, N // 3)
            pe = pose_de(entra)
            for g in range(nin):
                w = (g + 1) / (nin + 1); w = w * w * (3 - 2 * w); out[g] = S.blend(pe, out[g], w)
            frena = sale == 'P' and entra != 'P'
            nout = max(1, int(N * 0.6)) if frena else min(10, N // 3)
            ps = pose_de(sale)
            for j in range(nout):
                g = N - nout + j; w = (j + 1) / nout; w = w * w * (3 - 2 * w); out[g] = S.blend(out[g], ps, w)
            return encode_over(ms[k], out, J)
        LOCO = [(320, 68, False, 'P', 33), (323, 71, False, 'P', 37), (325, 70, False, 'P', 36),
                (357, 42, False, 'P', 'P'), (358, 42, False, 'P', 35), (359, 42, False, 'P', 'P'),
                (361, 42, False, 35, 'P'), (351, 36, True, 'P', 'P'), (354, 37, True, 'P', 'P'),
                (236, 33, True, 33, 'P'), (237, 33, True, 33, 'P'), (238, 33, True, 33, 'P'),
                (352, 36, True, 36, 'P'), (353, 36, True, 36, 'P'), (355, 37, True, 37, 'P'), (356, 37, True, 37, 'P'),
                (205, 34, True, 'P', 'P'), (360, 34, True, 'P', 'P'), (362, 34, True, 'P', 'P')]
        for k_, n_, c_, e_, s_ in LOCO:
            rep[k_] = locomocion(k_, n_, c_, e_, s_)
    nuevas = {k: rep.pop(k) for k in list(rep) if isinstance(k, str)}
    sys.path.insert(0, '/home/claude/sc2/vm')
    import comandos
    return comandos.aplicar(SM.scale_pack(nm28, rep), nuevas)


if __name__ == '__main__':
    out = build()
    open('/home/claude/sc2/soki_block/e28_pelea.bin', 'wb').write(out)
    print('e28', len(out))
