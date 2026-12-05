"""e28 de Soki: el moveset de Nightmare a la altura de Soki, con animaciones de Soki en su lugar.
  #160 (registro 0, la postura)       <- pl1000_04_016
  #222 (la guardia de pie, en bucle)  <- pl1000_04_192
  #221 / #223 (entrar / salir de ella) <- mezclas entre las dos
  #225 (la guardia agachado)          <- piernas de la de Nightmare, torso y brazos de pl1000_04_192
  #224 / #226 (entrar / salir de ella) <- mezclas desde / hacia el agacharse de Nightmare (#209)
Las pistas de las manos (23, 24) salen de su propio esqueleto; el arma (25, 26) es su agarre de DoD: Lamentation
(el hueso 37 de DoD) en su mano derecha, en el marco de TE_R; la raíz en x/z y su giro, de la de Nightmare."""
import sys, struct
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests'); sys.path.insert(0, '/home/claude/sc2/nm')
import olnk, sc2mot, sc2pose as SP, retarget as RT, render_vmx as R
import soki_moveset as SM, soki_select as S
import numpy as np

# DoD: el arma (hueso 37) en la mano derecha (17): sin giro, desplazada (cm, en los ejes de la mano)
GRIP = np.array([-7.2, -1.9, -7.2]) * 0.01
WPN = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)   # DoD -> el VMX de Lamentation (soki2vmx.WPN)

STANCE, GUARD = 'pl1000_04_016', 'pl1000_04_192'
UPPER = range(2, 14)      # pistas de MUNE1..TE_L (joints 0-11): el torso, la cabeza y los brazos
LOWER = range(14, 23)     # KOSHI y las piernas (joints 12-20)


from soki_grip import GRIP


def hands(J, ch):
    W, G = SP.pose(J, ch)
    t23 = [int(round(x)) for x in G[4].T @ (W[7] - W[4]) * 1000]
    t24 = [int(round(x)) for x in G[8].T @ (W[11] - W[8]) * 1000]
    return t23, t24


def encode_over(base_raw, frames, J, soki_grip=True):
    """`frames` (cuadros de SC2: dict pista -> valores, 1..22) con la cabecera y el arma de `base_raw`."""
    h, nf = sc2mot.decode(base_raw)
    nst = sc2mot.stored_frames(h)
    frames = S.resample(frames, nst)
    out = []
    for f in range(nst):
        base = SP.tracks(h, nf[f]); src = frames[f]
        t23, t24 = hands(J, src)
        t25, t26 = weapon(J, src)
        vals = []
        for i, t in enumerate(SP.TYPES):
            if not (h['mask'] >> i & 1):
                continue
            if i == 1:
                b = list(base[1]); vals += [b[0], src[1][1], b[2]] + b[3:]
            elif 2 <= i <= 22:
                vals += [S.wrap16(x) for x in src[i]]
            elif i == 23:
                vals += t23
            elif i == 24:
                vals += t24
            elif i == 25 and soki_grip:
                vals += GRIP[0]
            elif i == 26 and soki_grip:
                vals += GRIP[1]
            else:
                vals += list(base[i])
        out.append(vals)
    return sc2mot.encode(out, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])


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
    stance, guard = loop(dod(STANCE)), loop(dod(GUARD))
    nm28 = open('/home/claude/sc2/nm/nightmare/bloque10_pieza28.bin', 'rb').read()
    ms = S.motions(olnk.pack_parts(nm28)[1])
    n = lambda k: sc2mot.stored_frames(sc2mot.header(ms[k]))
    def nm(k):
        h, fr = sc2mot.decode(ms[k]); nst = sc2mot.stored_frames(h)
        out = []
        for f in range(nst):
            t = SP.tracks(h, fr[f]); out.append({i: list(t.get(i, stance[0][i])) for i in range(1, 23)})
        return out
    crouch_guard = []
    low = nm(225)
    for f, l in enumerate(low):
        u = guard[int(f * (len(guard) - 1) / max(1, len(low) - 1))]
        c = {1: [l[1][0], l[1][1], l[1][2], 0]}
        for i in UPPER: c[i] = list(u[i])
        for i in LOWER: c[i] = list(l[i])
        crouch_guard.append(c)
    crouch = nm(209)[0]
    def nm(k):
        h, f = sc2mot.decode(ms[k])
        return [SP.tracks(h, v) for v in f[:sc2mot.stored_frames(h)]]
    def crouched(k, upper):
        # piernas (KOSHI y piernas: pistas 14-22) y altura de Nightmare (a la de Soki), el resto de `upper`
        legs = nm(k); upper = S.resample(upper, len(legs)); out = []
        for a, b in zip(legs, upper):
            ch = {1: [a[1][0], int(round(a[1][1] * SM.ROOT_Y)), a[1][2]] + list(a[1][3:])}
            for i in range(2, 23): ch[i] = list(a[i] if i >= 14 else b[i])
            out.append(ch)
        return out
    rep = {
        225: encode_over(ms[225], crouch_guard, J),
        224: encode_over(ms[224], mix(crouch, crouch_guard[0], n(224)), J),
        226: encode_over(ms[226], mix(crouch_guard[0], crouch, n(226)), J),
        160: encode_over(ms[160], stance, J),
        222: encode_over(ms[222], guard, J),
        221: encode_over(ms[221], mix(stance[0], guard[0], n(221)), J),
        223: encode_over(ms[223], mix(guard[0], stance[0], n(223)), J),
        225: encode_over(ms[225], crouched(225, guard), J),
        224: encode_over(ms[224], crouched(224, [guard[0]]), J),
        226: encode_over(ms[226], crouched(226, [guard[0]]), J),
    }
    return SM.scale_pack(nm28, rep)


if __name__ == '__main__':
    out = build()
    open('/home/claude/sc2/soki_block/e28.bin', 'wb').write(out)
    print('e28', len(out))
