"""Movimiento y ataques de Soki sobre los registros de Nightmare (e28).

Movimiento (índices de Nightmare hallados por el avance de la raíz):
  351 caminar de lado (izq.)  <- pl1000_04_036     354 (der.) <- pl1000_04_037
  325 dash de lado (izq.)     <- pl1000_04_070     323 (der.) <- pl1000_04_071
  320 dash adelante           <- pl1000_04_041
  357 / 358 dash atrás        <- pl1000_04_042
  123 salto vertical          <- pl1000_04_079 (en el aire), con la altura de Nightmare
La raíz en x/z sigue siendo la de Nightmare (las distancias y la física del juego no cambian).

Ataques: ATAQUES = {registro de Nightmare: animación de DoD}. Cada una se estira o se encoge por tramos para que el
golpe (el cuadro de más velocidad de la mano derecha) caiga en el mismo cuadro que el de Nightmare: el juego decide
cuándo pega por sus datos de movimiento, no por la animación."""
import numpy as np
import sc2mot, sc2pose as SP, soki_select as S, soki_std as T

MOV = {# de lado (caminar de lado y seguir corriendo de lado): 04_035; en diagonal: 04_036
       351: 'pl1000_04_035', 354: 'pl1000_04_035', 324: 'pl1000_04_035', 326: 'pl1000_04_035',
       327: 'pl1000_04_036', 328: 'pl1000_04_036', 329: 'pl1000_04_036', 330: 'pl1000_04_036',
       325: 'pl1000_04_070', 323: 'pl1000_04_071',                       # dash de lado
       320: 'pl1000_04_068',                                             # dash adelante
       # (correr adelante: 321, 205, 360, 362: el de Nightmare, que va fluido)
       357: 'pl1000_04_042', 358: 'pl1000_04_042', 359: 'pl1000_04_042', 361: 'pl1000_04_042', 322: 'pl1000_04_042',
       # caminar adelante / atrás (con o sin guardia): los pasos en guardia de Onimusha (sin ellos, Nightmare encorvado)
       199: 'pl1000_04_034', 201: 'pl1000_04_035'}
LOOPS = (351, 354, 324, 326, 327, 328, 329, 330, 321, 205, 322, 199, 201)
SOUL_CHARGE, SOUL_DOD = 400, 'pl1000_04_012'   # Soul Charge: 04_012 (180 cuadros: los primeros ~120, algo rápido)
# el golpe que se pasaba de largo (A): el barrido por delante dura más (±cuadros de Nightmare, ±cuadros de DoD)
BARRIDO = {}
# cuadros de Nightmare con la espada de Soki por delante (por omisión 6): el 2º A, que a veces no pegaba, más
VENTANA = {409: 10}
JUMP, JUMP_DOD = 123, 'pl1000_04_079'
# v139: ataques en el aire: la altura de la raíz de Nightmare (la de su salto), no la de DoD; con Nightmare en el
# suelo, la punta del pie más baja de Soki al suelo
ALTURA_NM = {'9A', '9A2'}
# v144: con las piernas (cadera y piernas, pistas 14-22) y la altura de la postura de pelea: 6A (04_087) y A,6 (Evil
# Eye, 04_086) abrían mucho las piernas
PIERNAS_POSTURA = {'6A': 0.5, 493: 0.5}   # v145: a medias (v144 del todo: quedaban quietas)
SIN_LATERAL = {'6A'}   # v144: sin el desplazamiento de lado de la raíz (el círculo del giro de Nightmare, 343)

# del registro de Practice (soki_registro.txt): A 319, A,A 256, A,A,B 409, Evil Eye 493 (A,6), Double Grounder
# (A,2A,A) 319 -> 111 -> 115, Soul Charge 343, A+B 432, 2A+B 400. (6A y 66A no salieron en el registro.)
# v90, de los scripts (vm/): A 319 (registro 282) -A-> 393 (256: el 1er golpe del A,A, cuadros 17-20; v94) -> 558 (409, el 2º golpe) -> B: 395
# (386) o, tarde, 559 (197). Antes el 409 tenía 06_082 (el B) y el B seguía siendo de Nightmare.
ATAQUES = {319: 'wp1000_06_080', 256: 'wp1000_06_080', 409: 'wp1000_06_081', 386: 'wp1000_06_082', 197: 'wp1000_06_082',
           493: 'pl1000_04_086', 111: 'pl1000_04_105', 115: 'pl1000_04_122',
           343: 'pl1000_04_104@0:64',     # 343: Quick Spin Slash, solo el 1º giro (v139: ya solo el Whirlwind, 4,6A)
           # 342 (6B): v154 con el Mist Thrust de Mitsurugi (ATAQUES_SC2); v139-153: 04_090
           165: 'pl1000_04_089'}          # v139: 44K (K corriendo hacia atrás, registro 305)
# comandos nuevos (vm/comandos.py): {nombre: (animación de Nightmare cuyo golpe toma, animación de DoD)}
NUEVOS = {'AAA': (409, 'wp1000_06_082'), 'AAAA': (409, 'wp1000_06_083'),
          '6AA': (343, 'pl1000_04_104@34:147'),
          'AAAAB': (386, 'wp1000_06_084'), 'AAAABB': (386, 'wp1000_06_123'),
          'BC': (386, 'wp1000_06_082'), 'BC0': (386, 'wp1000_06_082'),
          '6A': (343, 'pl1000_04_087@14:106'),                                     # v139: 6A (285 / 286) propio
          '9A': (394, 'pl1000_04_109@10:121'), '9A2': (395, 'pl1000_04_109@10:121')}   # v139: A en salto adelante / atrás (y tarde)      # v97: B cargado (B sostenido en A,A,B / A,A,A,A,B / A,A,(pausa),B)   # A,A,A,A,B y su 2º B     # 6A,A: el 2º giro del Whirlwind (el 1º queda en 6A)
# velocidad máxima respecto de DoD (antes, después del golpe): lo que no cabe se recorta (Evil Eye, algo más lenta)
VEL = {493: (1.9, 1.0), 343: (1.6, 1.0), '6AA': (1.6, 1.0)}
FIN_POSTURA = {343, '6A', 165, '9A', '9A2', 342}   # v144: + 6B   # v141: + 44K (terminaba con las piernas de DoD y saltaba a la guardia)
# v122: tras el golpe, a la postura baja de Nightmare (registro 229, animación 298): {movimiento: (cuadro del juego en
# que empieza a ir hacia el primer cuadro de la 298, cuadro en que llega)}; el cambio de registro es en el 2º
A_POSTURA = {'BC': (40, 52), 'BC0': (48, 60)}   # v137: el [B] de pie termina el tajo de Yoshimitsu (hasta su 26) antes de ir a la postura
#   # v126: el golpe termina su recorrido antes de ir a la postura
# v122: el B cargado desde el B de pie ([B]): una copia del cargado que empieza mezclándose desde la pose del B de
# Nightmare (Splitter, animación 255, la que ve el juego) en su cuadro 13: {movimiento: (animación de Nightmare, su
# cuadro del juego, cuadro del juego en que se entra, cuadros guardados de mezcla)}
ENTRADA = {'BC0': (255, 13, 0, 6)}   # v137: entra en el 0 (6 cuadros más de carga)
#   # v135: de vuelta al 6 (v134 en el 16: muy corto y seguía sin sonido); a la pose de Yoshimitsu en 12 cuadros
# v122: sin el giro de la raíz de la base (el Slash Cross de Nightmare gira ~90° y vuelve): desde el B (sin giro) el
# cuerpo saltaba de golpe 90° al entrar
# v123: el giro vuelve para el golpe (sin él no pegaba): 0 hasta el cuadro 16 (la entrada) y el de la base desde el
# 30, mezclado entre medio
SIN_GIRO = {'BC0': (0, 30), '6A': (), '9A': ()}   # v139: 6A y A en salto de DoD sin el giro de 360° de Nightmare (343 / 394)
# v97: el B cargado (B sostenido, registro nuevo): golpe fuerte (el de la v96): sube, se detiene arriba (HOLD cuadros
# del juego) y baja a la velocidad de DoD hasta el golpe. {movimiento: (cuadro de DoD arriba, cuadro de DoD inicial)}
FUERTE = {'BC': (22, 17, 1.0), 'BC0': (22, 17, 1.0)}   # v100: empieza ya arriba (la subida es la mezcla desde el B, cuadro 15): pausa larga
HOLD = 8
# v97: los B normales, como en la v95 pero con el tiempo en una curva suave (sin frenar en el golpe) y la vuelta a lo
# más a la velocidad de DoD (algo más pesada)
SUAVE = {386, 197, 'AAAAB', 'AAAABB'}
# v101: los B normales más rápidos (los registros usan el ataque 0x7c de Nightmare: activo 21-25, en vez del 31-35 del
# B cargado; los cuadros del script, 10 antes): {movimiento: (cuadros del golpe, cuadros de la animación)}
RAPIDO = {386: ((21, 25), 73), 'AAAAB': ((21, 25), 73), 'AAAABB': ((21, 25), 73),
          165: ((20, 22), 73)}   # v140: 44K 15 cuadros más rápido (golpe 20-22 en vez de 35-37; el script, vm/comandos.py)
# 6A: hasta el golpe como antes, después a su velocidad hasta el cuadro 30 de Nightmare (el cambio a 6A,A), y vuelta
PARES = {343: [(0, 0), (15, 19), (30, 34), (52, 63)],
         # v139: 6B (04_090: estocada, la espada al frente en DoD 15-28; golpe de Nightmare 24-31) y 44K (04_089:
         # patada, el pie al frente en DoD 12-24; golpe 35-37): (cuadro del juego, cuadro de DoD)
         342: [(0, 0), (24, 15), (31, 28), (79, 74)],
         165: [(0, 0), (20, 13), (23, 20), (72, 74)]}   # v140: más rápida (73 cuadros, golpe 20-22): DoD casi 1:1   # golpe del 6A: 12-18; solo: termina el giro (v95)
# continuaciones (v92): el juego cambia de movimiento en el cuadro del 3er argumento de la rama (ir a (destino, 0,
# cuadro)): los primeros cuadros de la siguiente salen de la pose de la anterior en ese cuadro, sin salto
CONT = {409: (256, 21), 386: (409, 25), 197: (409, 37), 'AAA': (409, 30), 'AAAA': ('AAA', 30), '6AA': (343, 30),
        'AAAAB': ('AAAA', 25), 'AAAABB': ('AAAAB', 30), 'BC': (386, 17)}   # cortada a mitad del giro: los últimos cuadros van a la postura de pelea
LLANOS = {}
MUSEUM_DOD = 'pl1000_04_016'
MUSEUM = (435, 436)  # el personaje en su perfil del Museum: la postura de Soki (04_016) repetida a su velocidad
# de otros personajes de SC2 (pieza 28 de su bloque): {registro de Nightmare: (archivo, animación)}
YOSHI, MITSU = '/home/claude/sc2/pj/yoshimitsu_pieza28.bin', '/home/claude/sc2/pj/mitsurugi_pieza28.bin'
# v130: el [B] de pie con el atrás+B de Yoshimitsu (animación 133, golpe en sus cuadros 12-14) en vez del cargado de
# DoD: {movimiento: (archivo, animación, [(cuadro del juego, cuadro de la de Yoshimitsu), ...])}: va a su pose (6-18),
# carga con la espada atrás (18-27, despacio), baja (27-31), golpea en el 31 (el 0x73: 31-35) y sigue como él
DE_SC2 = {'BC0': (YOSHI, 133, [(0, 0), (8, 8), (16, 11.5), (28, 11.8), (31, 12), (35, 14), (69, 50)])}   # v132: carga con la espada sobre la cabeza (11.5-11.8)
# v131: carga con la espada alta (11); v132: el golpe de Yoshimitsu (sus cuadros 12-14: arriba, al frente, abajo) en
# los cuadros activos del 0x73 (31-35): antes ya llegaba abajo (al suelo) en el 31 y casi nunca pegaba
# Ninja Blade Rush (Y313) no va en A+B: irá en su propio comando (B deslizado a A) cuando se pueda agregar uno
# v98: movimientos nuevos con la animación de otro personaje de SC2 (a su velocidad, con su avance), a media tasa
NUEVOS_SC2 = {'NBR': (None, 313),         # Ninja Blade Rush (Y313, registro 350 de Yoshimitsu): B, A
              'NBR2': (None, 308)}        # v104: su remate en counter (Y308, registro 181 de Yoshimitsu)
# v104: animaciones del rival (tal cual, sin pasar a Soki): la reacción al remate de Ninja Blade Rush (Y309)
RIVAL_SC2 = {'NBR3': (None, 309)}
# v106: el remate es un agarre: dura lo que el agarre de Nightmare que usa (el 9: 60 cuadros Soki, 79 el rival)
LARGO = {'NBR2': 60, 'NBR3': 79}
# v98: guardadas a media tasa (un cuadro de cada 2, como el B de Nightmare): espacio para los movimientos nuevos
MEDIA = {197, '6AA', '6A', 165, 343}   # v139: + 6A, 6B y 44K (espacio)
ATAQUES_SC2 = {342: (MITSU, 474),        # v154: 6B = Mist Thrust (1er golpe, M474)
               # v157: Double Scythe donde de verdad cae el paso de lado + A, A de Soki (registro: 306 -A-> 513, las
               # animaciones 149 / 150; v154-156 en otros A de lado, que se devuelven a Nightmare)
               149: (MITSU, 169), 150: (MITSU, 170),
               147: (MITSU, 167), 148: (MITSU, 168),   # v159: el otro lado (316 -A-> 509), con la otra versión
               # 338 (2A+B): v155 Cold Stitch entero (a su velocidad, con su ataque y su script: vm/comandos.py)
               241: (MITSU, 212)}        # v154: el intento de agarre (A+G / B+G): el de Mitsurugi (M212)
# v154: movimientos nuevos de Mitsurugi: {nombre: (archivo, animación, animación base de Nightmare, modo)}: 'ataque'
# con el golpe donde el de la base; 'pose' a su velocidad (agarres: la base es el agarre de Nightmare cuyo lugar usa)
# v155: cuadros activos (del juego) de los ataques de Mitsurugi que se copian (su tabla de ataques)
MIT_ACT = {474: (10, 11), 480: (18, 22), 389: (25, 31), 169: (15, 18), 170: (26, 30), 167: (15, 18), 168: (26, 30)}
MITSU_NUEVOS = {'MIST_B': (MITSU, 480, 342, 'ataque'),   # 6B,B: Mist Thrust, 2º golpe (AT)
                'MIST_T': (MITSU, 109, 465, 'agarre'),     # su agarre al conectar (como el AT 0x1007 de Nightmare)
                'AR': (MITSU, 389, 342, 'ataque'),       # B+K: Autumn Requiem (AT)
                'AR_T': (MITSU, 390, 469, 'agarre')}       # su agarre (como el AT 0x1008)
MITSU_RIVAL = {'MIST_R': (MITSU, 110), 'AR_R': (MITSU, 391),
               245: (MITSU, 409)}                        # Gates of Hell: el rival (agarre por la izquierda, 0x1004)
                         # Digging Spirit (Y268) irá en 2A+B cuando se sepa cuál es (343 era 6A)
# intro (252, 253, 171, 435, 436) y poses de victoria (246/248/250/145/494, con su bucle 247/249/251/146/495)
# (435 y 436 no: el Museum los usa para el personaje en su perfil)
POSES_SC2 = {252: (MITSU, 320), 253: (MITSU, 320), 171: (MITSU, 320),
             246: (MITSU, 324), 250: (MITSU, 324), 494: (MITSU, 324), 248: (MITSU, 326), 145: (MITSU, 326)}
BUCLES_SC2 = {247: (MITSU, 324), 251: (MITSU, 324), 495: (MITSU, 324), 249: (MITSU, 326), 146: (MITSU, 326)}
# v168: los bucles de las poses de victoria: los de Mitsurugi (324 -> 325, 326 -> 327: respira, se mueve un poco) en
# vez de su último cuadro quieto (Soki quedaba estático al terminar la pose)
CICLOS_SC2 = {247: (MITSU, 325), 251: (MITSU, 325), 495: (MITSU, 325), 249: (MITSU, 327), 146: (MITSU, 327)}


def warp(chs, pairs, n):
    """`n` cuadros: el cuadro d de salida toma el x de `chs` según los pares (d, x), en línea recta entre ellos."""
    ds, xs = zip(*pairs)
    out = []
    for f in range(n):
        x = float(np.interp(f, ds, xs)); x = min(max(x, 0), len(chs) - 1)
        a = int(np.floor(x)); t = x - a
        out.append(chs[a] if t < 1e-6 or a + 1 >= len(chs) else S.blend(chs[a], chs[a + 1], t))
    return out


def _hand_speed(J, frames):
    P = []
    for c in frames:
        W, _ = SP.pose(J, c); P.append(W[7] - W[0])
    return np.linalg.norm(np.diff(np.array(P), axis=0), axis=1)


def impacto(J, frames, lo=0.1, hi=0.8):
    v = _hand_speed(J, frames)
    a, b = int(len(v) * lo), max(int(len(v) * hi), int(len(v) * lo) + 1)
    return a + int(np.argmax(v[a:b]))


def toe_y(J, c):
    W, _ = SP.pose(J, c); return min(W[16][1], W[20][1])


def al_suelo(J, chs, ref):
    """DoD deja los pies ~8 cm bajo el suelo de SC2: todo sube hasta que la punta del pie más baja del primer cuadro
    quede a la altura de la de la postura (`ref`)."""
    lift = int(round((toe_y(J, ref) - toe_y(J, chs[0])) * 1000))
    out = []
    for c in chs:
        c = dict(c); c[1] = [c[1][0], c[1][1] + lift] + list(c[1][2:]); out.append(c)
    return out


_banks = {}


def _sc2_motion(path, k):
    import olnk
    if path not in _banks: _banks[path] = S.motions(olnk.pack_parts(open(path, 'rb').read())[1])
    return _banks[path][k]


def _frames(raw):
    h, f = sc2mot.decode(raw)
    return h, [SP.tracks(h, v) for v in f[:sc2mot.stored_frames(h)]]


def a_largo(raw, n):
    """v106: la animación con `n` cuadros del juego. v107: cada cuadro nuevo toma el guardado más cercano (sin
    mezclar: los giros van empaquetados y mezclarlos en línea recta deformaba el modelo)."""
    h, f = sc2mot.decode(raw)
    m0 = sc2mot.stored_frames(h); m1 = sc2mot.stored_frames(dict(h, frames=n))
    out = [list(f[int(round(ti))]) for ti in np.linspace(0, m0 - 1, m1)]
    return sc2mot.encode(out, n, h['flags'], h['mask'], h['x10'], h['x12'])


def pose_nm(J, raw, g, stance):
    """v122: la pose de una animación de Nightmare tal como la ve el juego en Soki (raíz a la escala del banco) en su
    cuadro del juego g, como cuadro de Soki (pistas 1-22, manos y codos de su FK)."""
    import soki_moveset as SM
    h, fr = _frames(raw); st = len(fr)
    f = fr[min(st - 1, int(round(g * (st - 1) / max(1, h['frames'] - 1))))]
    c = {i: list(v) for i, v in f.items() if 1 <= i <= 22}
    for i in range(1, 23): c.setdefault(i, list(stance[0][i]))   # (pistas que no guarda)
    c[1] = [c[1][0], int(round(c[1][1] * SM.ROOT_Y))] + list(c[1][2:])
    W = SP.pose(J, c)[0]
    c.update({'hR': W[7] - W[0], 'hL': W[11] - W[0], 'eR': W[6] - W[0], 'eL': W[10] - W[0]})
    return c


def sin_giro(raw, g0=None, g1=None):
    """v122: la animación con el giro de la raíz (pista 1, 4º valor) en 0; v123: 0 hasta el cuadro del juego g0, el
    original desde g1, y entre medio el original por una curva suave de 0 a 1."""
    h, f = sc2mot.decode(raw)
    off = sum(SP.NCH[t] for i, t in enumerate(SP.TYPES[:1]) if h['mask'] >> i & 1)
    st = sc2mot.stored_frames(h); r_ = (h['frames'] - 1) / max(1, st - 1)
    out = []
    for j, v in enumerate(f[:st]):
        v = list(v); g = j * r_
        if g0 is None: k = 0.0
        else:
            t = min(1.0, max(0.0, (g - g0) / (g1 - g0))); k = t * t * (3 - 2 * t)
        v[off + 3] = int(round(v[off + 3] * k)); out.append(v)
    return sc2mot.encode(out, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])


def ref_girada(ref, giro):
    """v166: la postura `ref` (pistas) girada `giro` (65536 = 360°) en el suelo: los huesos raíz (pistas 2 y 14, cuerpo
    y caderas) llevan la orientación completa; en las animaciones del juego cuerpo = postura girada lo que diga el giro
    de la raíz (pista 1, 4º valor)."""
    import math, retarget as RT
    a = giro / 65536 * 2 * math.pi; c, s_ = math.cos(a), math.sin(a)
    Ry = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
    out = dict(ref)
    for i in (2, 14):
        if i in out: out[i] = list(RT.rot_to_type2(Ry @ SP.qmat(SP.q_type2(out[i]))))
    return out


def fin_soki(raw, ref, frac=0.3, desde=None):
    """v161: el final de una animación de otro personaje pasando suave (curva) a la postura de Soki `ref` (pistas del
    cuadro 0 de su animación de postura ya codificada, con manos y arma): desde el cuadro `desde` (guardado) o el
    último `frac` de la animación. La raíz conserva x/z/giro; la altura y el cuerpo, manos y arma se mezclan. Antes
    quedaba en la pose de Mitsurugi y saltaba de golpe a la de Soki."""
    import retarget as RT
    h, f = sc2mot.decode(raw); st = sc2mot.stored_frames(h); f = [list(v) for v in f[:st]]
    n0 = int(desde if desde is not None else st * (1 - frac)); n0 = max(1, min(n0, st - 2))
    ref0, refs = ref, {}
    offs = {}; o = 0
    for i, t in enumerate(SP.TYPES):
        if h['mask'] >> i & 1: offs[i] = o; o += SP.NCH[t]
    for g in range(n0, st):
        w = (g - n0 + 1) / (st - n0); w = w * w * (3 - 2 * w)
        tr = SP.tracks(h, f[g]); m = {}
        # v166: hacia la postura de Soki girada como la raíz en ese cuadro (los agarres de Mitsurugi terminan con giro
        # -180 / -90: antes se mezclaba a la postura sin girar y Soki terminaba mirando hacia atrás / al lado)
        giro = tr[1][3] if 1 in tr and len(tr[1]) > 3 else 0
        if giro not in refs: refs[giro] = ref_girada(ref0, giro) if giro else ref0
        ref = refs[giro]
        for i in range(2, 23):
            if i not in tr or i not in ref: continue
            if SP.TYPES[i] == 6:
                d = ((ref[i][0] - tr[i][0] + 0x8000) % 0x10000) - 0x8000; m[i] = [int(round(tr[i][0] + d * w))]
            else:
                m[i] = RT.rot_to_type2(SP.qmat(S.slerp(S.q_of(tr[i]), S.q_of(ref[i]), w)))
        v = f[g]
        if 1 in offs: v[offs[1] + 1] = int(round(tr[1][1] + (ref[1][1] - tr[1][1]) * w))
        for i in range(2, 27):
            if i not in offs or i not in ref or i not in tr: continue
            if i <= 22:
                if i not in m: continue
                vals = m[i]
            else:     # manos y arma: valores de 16 bits, en línea recta (los ángulos por el camino corto)
                vals = [int(round(a + ((((b - a) + 0x8000) % 0x10000) - 0x8000) * w)) if i != 25 else
                        int(round(a + (b - a) * w)) for a, b in zip(tr[i], ref[i])]
            for k_, x in enumerate(vals): v[offs[i] + k_] = S.wrap16(x) if i != 25 else int(x)
    return sc2mot.encode(f, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])


def rebase(raw, x0, z0, yaw0):
    """v164: la raíz (x, z, giro) de una animación vista desde (x0, z0) mirando a yaw0 (unidades de 65536 = 360°):
    para un agarre cuyo cuadro 0 deja al que agarra en (x0, z0, yaw0), con esto parte en el origen mirando al frente."""
    import math
    h, f = sc2mot.decode(raw); st = sc2mot.stored_frames(h); f = [list(v) for v in f[:st]]
    a = -yaw0 / 65536 * 2 * math.pi; c, s_ = math.cos(a), math.sin(a)
    for v in f:
        dx, dz = v[0] - x0, v[2] - z0
        v[0] = int(round(c * dx + s_ * dz)); v[2] = int(round(-s_ * dx + c * dz)); v[3] = S.wrap16(v[3] - yaw0)
    return sc2mot.encode(f, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])


def solo_giro(raw, d):
    """v165: suma `d` (65536 = 360°) al giro de la raíz, sin tocar x / z."""
    h, f = sc2mot.decode(raw); st = sc2mot.stored_frames(h); out = []
    for v in f[:st]:
        v = list(v); v[3] = S.wrap16(v[3] + d); out.append(v)
    return sc2mot.encode(out, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])


def girar180(raw):
    """v164: la animación girada media vuelta en el suelo (raíz: x, z al revés y +180° de giro)."""
    h, f = sc2mot.decode(raw); st = sc2mot.stored_frames(h)
    off = sum(SP.NCH[t] for i, t in enumerate(SP.TYPES[:1]) if h['mask'] >> i & 1)
    out = []
    for v in f[:st]:
        v = list(v); v[off] = -v[off]; v[off + 2] = -v[off + 2]; v[off + 3] = S.wrap16(v[off + 3] + 0x8000)
        # v166: y los huesos raíz (cuerpo y caderas), que llevan la orientación: antes solo la raíz y Soki quedaba de
        # espaldas al rival
        tr = SP.tracks(h, v); g = ref_girada(tr, 0x8000); o = 0
        for i, t in enumerate(SP.TYPES):
            if h['mask'] >> i & 1:
                if i in (2, 14): v[o:o + 3] = [S.wrap16(int(x)) for x in g[i]]
                o += SP.NCH[t]
        out.append(v)
    return sc2mot.encode(out, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])


def recortar(raw, n):
    """v155: la animación con sus primeros n cuadros (para usarla de base más corta)."""
    h, f = sc2mot.decode(raw)
    st = sc2mot.stored_frames(dict(h, frames=n))
    return sc2mot.encode([list(v) for v in f[:st]], n, h['flags'], h['mask'], h['x10'], h['x12'])


def sin_lateral(raw):
    """v144: la animación sin el desplazamiento de lado de la raíz (pista 1, 1er valor)."""
    h, f = sc2mot.decode(raw)
    off = sum(SP.NCH[t] for i, t in enumerate(SP.TYPES[:1]) if h['mask'] >> i & 1)
    st = sc2mot.stored_frames(h); out = []
    for v in f[:st]:
        v = list(v); v[off] = 0; out.append(v)
    return sc2mot.encode(out, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])


def cuadros_sc2(J, raw, stance):
    """v130: los cuadros guardados de una animación de otro personaje de SC2 como cuadros de Soki (pistas 1-22 de
    ella; las que no guarda, de la postura; manos y codos de su FK sobre el modelo de Soki; pies al suelo)."""
    h, fr = _frames(raw); out = []
    for f in fr:
        c = {i: list(v) for i, v in f.items() if 1 <= i <= 22}
        for i in range(1, 23): c.setdefault(i, list(stance[0][i]))
        W = SP.pose(J, c)[0]
        c.update({'hR': W[7] - W[0], 'hL': W[11] - W[0], 'eR': W[6] - W[0], 'eL': W[10] - W[0]})
        out.append(c)
    return h, al_suelo(J, out, stance[0])


def a_media(raw):
    """La animación guardada a media tasa (marca 4: el juego interpola un cuadro de cada 2)."""
    h, f = sc2mot.decode(raw)
    if h['flags'] & 0xc: return raw
    return sc2mot.encode([list(v) for v in f[:h['frames']:2]], h['frames'], h['flags'] | 4, h['mask'], h['x10'], h['x12'])


def copiar_sc2(J, base_raw, src_raw, stance, modo, act=None, src_act=None):
    """Una animación de SC2 de otro personaje en el registro `base_raw` de Nightmare, para Soki: los huesos, las manos
    (23, 24) y el arma (25, 26: Lamentation corrida por la hoja para que el mango quede en el puño) de la otra; la
    cabecera de Nightmare. modo 'pose': a su velocidad, luego quieta en el último cuadro, con su raíz; 'bucle': su
    último cuadro todo el rato; 'ataque': estirada por tramos para que el golpe caiga donde el de Nightmare, con la
    raíz en x/z de Nightmare (la física del golpe). Los pies a la altura del suelo de la postura."""
    import numpy as np
    from soki_pelea import GRIP, WPN, SLIDE
    import retarget as RT
    hb, fb = _frames(base_raw); hs, fs = _frames(src_raw)
    nb, ns = len(fb), len(fs)
    if modo == 'bucle':
        idx = [ns - 1] * nb
    elif modo in ('pose', 'agarre', 'ciclo'):
        idx = [min(ns - 1, int(round(f * (hb['frames'] - 1) / max(1, nb - 1) * (ns - 1) / max(1, hs['frames'] - 1))))
               for f in range(nb)]
    elif act:
        # v155: los cuadros en que la punta del arma del otro va por delante (donde pega) en los cuadros activos del
        # ataque de Nightmare (antes: el máximo de velocidad de la mano; la estocada de Mist Thrust caía de lado y no
        # pegaba)
        import soki_pelea as P_
        sc = []
        for t in fs:
            W, _ = SP.pose(J, t); pw, Rw = P_.weapon_world(J, t); tip = pw + Rw[:, 0] * 1.3 - W[0]
            yaw = t[1][3] / 65536 * 2 * np.pi; c_, s_ = np.cos(yaw), np.sin(yaw)
            v = np.array([[c_, 0, s_], [0, 1, 0], [-s_, 0, c_]]) @ tip
            sc.append(v[2] - 1.5 * abs(v[0]))
        sc = np.array(sc); lo_, hi_ = int(ns * 0.1), max(int(ns * 0.85), int(ns * 0.1) + 2)
        pk = lo_ + int(np.argmax(sc[lo_:hi_])); s0 = s1 = pk
        while s0 > lo_ and sc[s0 - 1] > 0.85 * sc[pk]: s0 -= 1
        while s1 < hi_ - 1 and sc[s1 + 1] > 0.85 * sc[pk]: s1 += 1
        if src_act:   # v155: los cuadros activos del ataque del otro (sus datos): más seguros que la punta
            rs = (hs['frames'] - 1) / max(1, ns - 1); s0, s1 = src_act[0] / rs, src_act[1] / rs
        rb = (hb['frames'] - 1) / max(1, nb - 1); a0, a1 = act[0] / rb, act[1] / rb
        if s1 <= s0: s1 = s0 + 1
        if a1 <= a0: a1 = a0 + 1
        idx = [int(round(float(np.interp(f, [0, a0, a1, nb - 1], [0, s0, s1, ns - 1])))) for f in range(nb)]
        print('    sc2 ataque: punta al frente', (s0, s1), '/', ns, '-> cuadros', act)
    else:
        Js = T.std(J)
        ib, is_ = impacto(Js, fb), impacto(Js, fs)
        idx = [int(round(np.interp(f, [0, ib, nb - 1], [0, is_, ns - 1]))) for f in range(nb)]
    A = (RT.RY90 @ RT.sc2_rest(J)[7]).T; M = A @ WPN.T
    d = float((A @ GRIP) @ M[:, 0] + SLIDE)               # m: el origen del arma desde el puño, por la hoja
    lift = int(round((toe_y(J, stance[0]) - toe_y(J, fs[idx[0]])) * 1000))
    floor = toe_y(J, stance[0]) - 0.01
    b0, s0 = fb[0][1], fs[idx[0]][1]
    out = []
    for f in range(nb):
        b, t = fb[f], fs[idx[f]]
        vals = []
        for i in range(len(SP.TYPES)):
            if not (hb['mask'] >> i & 1): continue
            if i == 1:
                if modo == 'agarre':    # v159: su raíz tal cual (posición y giro respecto del rival): en los agarres
                    r = [t[1][0], t[1][1], t[1][2]] + list(t[1][3:])     # la del otro va con la de su rival
                elif modo == 'pose':      # su avance, desde donde empieza el de Nightmare (no su posición absoluta)
                    r = [b0[0] + t[1][0] - s0[0], t[1][1], b0[2] + t[1][2] - s0[2]] + list(t[1][3:])
                else:                   # bucle, ciclo y ataque: x/z de Nightmare
                    r = [b[1][0], t[1][1], b[1][2]] + list(t[1][3:] if modo in ('bucle', 'ciclo') else b[1][3:])
                r[1] = r[1] + lift
                dy = int(round((floor - toe_y(J, {**t, 1: r})) * 1000))
                if dy > 0: r[1] += dy             # nunca bajo el suelo
                vals += r
            elif 2 <= i <= 24 and i in t:
                vals += list(t[i])
            elif i == 25 and 25 in t and 26 in t:
                R = SP.qmat(SP.q_type2(t[26]))
                import soki_pelea as P
                sc = P.wscale(J)          # el juego multiplica la pista 25 por la escala de Soki (la del otro: ~1)
                vals += [int(round(v / sc)) for v in np.array(t[25][:3], float) + R @ np.array([d * 1000, 0, 0])] + list(t[25][3:])
            elif i == 26 and i in t:
                vals += list(t[26])
            else:
                vals += list(b[i])
        out.append(vals)
    x12 = bytes([hs['x12'][0]]) + bytes(hb['x12'][1:])
    return sc2mot.encode(out, hb['frames'], hb['flags'] & ~0x1000, hb['mask'], hb['x10'], x12)


def _rz(sg):
    a = 2 * np.arcsin(0.2079) * sg; c, si = np.cos(a), np.sin(a)
    return np.array([[c, -si, 0], [si, c, 0], [0, 0, 1]])


def _ventana(sc, lo, hi, umbral=0.9):
    """El tramo seguido de cuadros con la punta por delante (sc > umbral) alrededor del máximo entre lo y hi."""
    i = lo + int(np.argmax(sc[lo:hi]))
    if sc[i] <= umbral: return None
    a = i
    while a > lo and sc[a - 1] > umbral: a -= 1
    b = i
    while b < hi - 1 and sc[b + 1] > umbral: b += 1
    return a, b


def frente_nm(J, raw):
    """Los cuadros en que la punta del arma de Nightmare va por delante (ahí pega: el juego mira el arma)."""
    h, fr = _frames(raw); Js = T.std(J); par = h['x12'][0]; j = par - 2; sg = 1 if par == 9 else -1
    sc = []
    for t in fr:
        W, G = SP.pose(Js, t)
        tip = W[j] + G[j] @ (np.array(t[25][:3]) / 1000) + (G[j] @ SP.qmat(SP.q_type2(t[26])) @ _rz(sg))[:, 0] * 1.3 - W[0]
        sc.append(tip[2] - 0.5 * abs(tip[0]))
    sc = np.array(sc); n = len(sc)
    return _ventana(sc, int(n * 0.1), int(n * 0.85)), n


_ACT = None


def activos(k):
    """Los cuadros en que el golpe de la animación k de Nightmare pega, de sus datos (v93): el registro de
    movimiento (+0x58) da su ataque, una entrada de 96 bytes de la tabla del banco (+0x38): cuadros 27 y 28 (u16)."""
    global _ACT
    if _ACT is None:
        import struct as st, olnk
        d = olnk.pack_parts(open('/home/claude/sc2/nm/nightmare/bloque10_pieza28.bin', 'rb').read())[0]
        n = st.unpack_from('<H', d, 2)[0]; A, C = st.unpack_from('<I', d, 0x30)[0], st.unpack_from('<I', d, 0x38)[0]
        _ACT = {}
        for r in range(n):
            mot, a = st.unpack_from('<H', d, A + 96 * r)[0], st.unpack_from('<H', d, A + 96 * r + 0x58)[0]
            if a == 0xffff or a & 0x1000 or mot in _ACT: continue
            h = st.unpack_from('<48h', d, C + 96 * (a & 0xfff))
            if 0 < h[27] <= h[28]: _ACT[mot] = (h[27], h[28])
    return _ACT.get(k)


def _tip_speed(J, chs):
    import soki_pelea as P
    T = []
    for c in chs:
        a = P.armado(J, c); W, _ = SP.pose(J, a); pw, Rw = P.weapon_world(J, a); T.append(pw + Rw[:, 0] * 1.3 - W[0])
    return np.r_[0, np.linalg.norm(np.diff(np.array(T), axis=0), axis=1)]


def pares_suave(h, act_g, hdr, m, z):
    """Los B normales (v97): el golpe en los cuadros del juego (DoD h-0,5 .. h+1 en 4 cuadros), la vuelta a lo más 1:1
    (lo que no cabe se recorta: los últimos cuadros van a la pose final). Pares en cuadros del juego."""
    gA = act_g[0]; d0, d1 = h - 0.5, h + 1.0
    zz = min(z, d1 + (hdr - 1 - (gA + 4)))
    return [(0, 0), (gA, d0), (gA + 4, d1), (hdr - 1, zz)], zz


def warp_suave(chs, pares_g, hdr, m):
    """`m` cuadros guardados (de `hdr` del juego): el cuadro de DoD por una curva monótona suave (PCHIP) por los pares."""
    from scipy.interpolate import PchipInterpolator
    g, d = zip(*pares_g); fn = PchipInterpolator(g, d)
    r = (hdr - 1) / (m - 1); out = []
    for f in range(m):
        x = float(min(max(fn(f * r), 0), len(chs) - 1)); a = int(np.floor(x)); t = x - a
        out.append(chs[a] if t < 1e-6 or a + 1 >= len(chs) else S.blend(chs[a], chs[a + 1], t))
    return out


def pares_fuerte(J, chs, p, h, act_g, hdr, m, z, d_ini=0, vsub=None):
    """Los pares (cuadro guardado, cuadro de DoD) del golpe fuerte. Cuadros del juego: subida (a lo más a la velocidad
    de DoD, al menos 0,6), quieta arriba, bajada 1:1 hasta el golpe, el golpe algo más lento (3 cuadros: la espada por
    delante), el seguimiento 1:1 hasta que la espada frena, y la vuelta en lo que queda."""
    v = _tip_speed(J, chs)
    f = next((i for i in range(int(h) + 2, len(chs)) if v[i] < 0.35), min(len(chs) - 1, int(h) + 4))
    gA = act_g[0]; d0, d1 = h - 0.75, h + 1.5
    gs = gA - (d0 - p)                         # empieza a bajar
    avail = gs - HOLD
    vs = vsub or min(1.0, max(0.6, (p - 1 - d_ini) / max(avail, 1)))
    gw = min(avail, (p - 1 - d_ini) / vs)
    print('    pausa desde el cuadro', round(gw, 1), 'hasta', round(gs, 1))
    gf = gA + 3 + (f - d1)
    g = [(0, d_ini), (gw, p - 1), (gs, p), (gA, d0), (gA + 3, d1), (gf, f), (hdr - 1, z)]
    r = (hdr - 1) / (m - 1)
    return [(a / r, b) for a, b in g]


def frente_dod(J, chs):
    import soki_pelea as P
    sc = []
    for c in chs:
        a = P.armado(J, c); W, G = SP.pose(J, a); pw, Rw = P.weapon_world(J, a)
        tip = pw + Rw[:, 0] * 1.3 - W[0]
        sc.append(tip[2] - 1.5 * abs(tip[0]))     # v93: por delante y al centro (donde está el rival)
    sc = np.array(sc); n = len(sc)
    return _ventana(sc, int(n * 0.1), int(n * 0.85))


def reemplazos(ms, dod0, J, n, stance, encode_over, loop, nm_frames):
    def dod(name):                      # 'nombre@a:b': solo los cuadros a..b-1
        if '@' in name:
            nm_, r = name.split('@'); a, b = (int(x) for x in r.split(':'))
            return dod0(nm_)[a:b]
        return dod0(name)
    rep = {}
    for k, name in MOV.items():
        chs = al_suelo(J, dod(name), stance[0])
        if k in LOOPS: chs = loop(chs)
        rep[k] = encode_over(ms[k], chs, J)
    # salto: Nightmare se agacha (0-6), vuela (6-33) y cae (33-43); DoD 079 empieza ya en el aire (0-31) y cae (31-49)
    air = dod(JUMP_DOD); m = n(JUMP)
    nmf = nm_frames(JUMP)
    pre = [S.blend(stance[0], air[0], (f / 6) ** 2) for f in range(7)]
    body = pre[:-1] + warp(air, [(0, 0), (27, 31), (m - 7, len(air) - 1)], m - 6)
    floor, y0 = toe_y(J, stance[0]), nmf[-1][1][1]
    Js = T.std(J); g0 = toe_y(Js, nmf[-1])
    for f, c in enumerate(body):          # la altura de la raíz de Nightmare, sin que los pies pasen bajo el suelo
        y = stance[0][1][1] + nmf[f][1][1] - y0
        c = body[f] = dict(c); c[1] = [c[1][0], y] + list(c[1][2:])
        d = int(round((floor - toe_y(J, c)) * 1000))
        if d > 0 or toe_y(Js, nmf[f]) - g0 < 0.03: c[1][1] += d     # en el suelo (Nightmare también): pies al suelo
    rep[JUMP] = encode_over(ms[JUMP], body, J)
    # ataques, con el golpe alineado
    Js = T.std(J)
    hechos, hdrs = {}, {}
    for key, name in list(ATAQUES.items()) + [(kk, vv[1]) for kk, vv in NUEVOS.items()]:
        k = key if isinstance(key, int) else NUEVOS[key][0]     # los nuevos: con la base (y su golpe) de otro
        chs = al_suelo(J, dod(name), stance[0]); m = n(k)
        vn, nn = frente_nm(J, ms[k]); vd = frente_dod(J, chs)
        act = act_g = RAPIDO[key][0] if key in RAPIDO else activos(k)
        hdr = sc2mot.header(ms[k])['frames']
        if key in RAPIDO:
            hdr = RAPIDO[key][1]; m = sc2mot.stored_frames({'frames': hdr, 'flags': sc2mot.header(ms[k])['flags']})
        hdrs[key] = hdr
        if act and hdr != m:   # v94: los cuadros del ataque son del juego; la animación guarda uno de cada 2 (386)
            act = tuple(a_ * (m - 1) / (hdr - 1) for a_ in act)
        if act:                # v93: los cuadros en que el golpe pega (datos del ataque): ahí la punta de Soki al frente
            i_nm, i_nm1 = act; i_d, i_d1 = vd if vd else (impacto(J, chs),) * 2
            i_d, i_d1 = i_d - 0.5, i_d1 + 0.5      # sin congelar la pose en los cuadros del golpe
        elif vn and vd:          # la punta de Nightmare pasa por delante: en esos cuadros, la de Soki también
            w0, w1 = vn[0], min(vn[1], vn[0] + VENTANA.get(k, 6))
            i_nm, i_nm1 = w0 * (m - 1) // max(1, nn - 1), w1 * (m - 1) // max(1, nn - 1)
            i_d, i_d1 = vd
        else:
            i_nm = i_nm1 = impacto(Js, nm_frames(k)); i_d = i_d1 = impacto(J, chs)
        print('  ataque', key, name, 'Nightmare', (i_nm, i_nm1), 'DoD', (i_d, i_d1), '/', m)
        a, z = 0, len(chs) - 1
        if key in VEL:
            pre, post = VEL[key]
            a = max(0, int(round(i_d - i_nm * pre))); z = min(z, int(round(i_d1 + (m - 1 - i_nm1) * post)))
        if key in FUERTE and act_g:
            pf = pares_fuerte(J, chs, FUERTE[key][0], (vd[0] if vd else impacto(J, chs)), act_g, hdr, m, z,
                              *FUERTE[key][1:])
            print('    fuerte', [(round(a, 1), round(b, 1)) for a, b in pf])
            w = warp(chs, pf, m)
        elif key in SUAVE and act_g:
            pg, z = pares_suave((vd[0] if vd else impacto(J, chs)), act_g, hdr, m, z)
            print('    suave', [(round(a, 1), round(b, 1)) for a, b in pg])
            w = warp_suave(chs, pg, hdr, m)
        elif key in PARES:
            w = warp(chs, PARES[key], m)
        elif key in BARRIDO:
            bn, bd = BARRIDO[key]
            w = warp(chs, [(0, a), (i_nm - bn, i_d - bd), (i_nm + bn, i_d + bd), (m - 1, z)], m)
        else:
            w = warp(chs, [(0, a), (i_nm, i_d)] + ([(i_nm1, i_d1)] if i_nm1 > i_nm else []) + [(m - 1, z)], m)
        if key in FIN_POSTURA:
            suave = key in (165, '9A', '9A2', 342)    # v141: el 44K (v142: y la A en salto), más largo y suave (curva)
            nf_ = int(round(22 * (m - 1) / (hdr - 1))) if suave else 12
            for j in range(nf_):
                t = (j + 1) / nf_
                if suave: t = t * t * (3 - 2 * t)
                f = m - nf_ + j; w[f] = S.blend(w[f], stance[0], t)
        elif z < len(chs) - 1:               # recortada: los últimos cuadros van hacia su pose final (la de pelea)
            for j in range(8):
                f = m - 8 + j; w[f] = S.blend(w[f], chs[-1], (j + 1) / 8)
        if key in CONT and CONT[key][0] in hechos:
            pk = CONT[key][0]; pb = pk if isinstance(pk, int) else NUEVOS[pk][0]
            ph = hdrs[pk]; pw_ = hechos[pk]      # el cuadro del cambio, en cuadros guardados
            prev = pw_[min(len(pw_) - 1, int(round(CONT[key][1] * (len(pw_) - 1) / (ph - 1))))]
            for j in range(8):
                w[j] = S.blend(prev, w[j], (j + 1) / 9)
        if key in DE_SC2:                    # v130: la animación de otro personaje, con su tiempo rehecho
            pth, km, tl = DE_SC2[key]; r_ = (hdr - 1) / (m - 1)
            hy, yf = cuadros_sc2(J, _sc2_motion(pth, km), stance)
            ry = (hy['frames'] - 1) / max(1, len(yf) - 1)
            gs = [g for g, _ in tl]; ts = [t for _, t in tl]
            for j in range(m):
                t = float(np.interp(j * r_, gs, ts)) / ry
                a_ = min(len(yf) - 1, int(t)); b_ = min(len(yf) - 1, a_ + 1)
                w[j] = S.blend(yf[a_], yf[b_], t - a_) if b_ > a_ else yf[a_]
        if key in A_POSTURA:                 # v122: hacia el primer cuadro de la postura baja (sin corte al cambiar)
            g0, g1 = A_POSTURA[key]; r_ = (hdr - 1) / (m - 1)
            fb = pose_nm(J, ms[298], 0, stance)
            s0, s1 = g0 / r_, g1 / r_
            for f in range(len(w)):
                if f > s0:
                    t = min(1.0, (f - s0) / (s1 - s0)); t = t * t * (3 - 2 * t)
                    w[f] = S.blend(w[f], fb, t)
        if key in ENTRADA:                   # v122: desde la pose del B de Nightmare, al entrar
            nk, ng, eg, nm_ = ENTRADA[key]; r_ = (hdr - 1) / (m - 1)
            prev = pose_nm(J, ms[nk], ng, stance); e = int(round(eg / r_))
            for j in range(len(w)):
                if j <= e: w[j] = prev
                elif j <= e + nm_: t = (j - e) / (nm_ + 1); t = t * t * (3 - 2 * t); w[j] = S.blend(prev, w[j], t)
        if key in ALTURA_NM:
            nmf = nm_frames(k); ref = nm_frames(160)[0]; yr = ref[1][1]
            floor, g0 = toe_y(J, stance[0]), toe_y(Js, ref)
            for f in range(len(w)):
                c = dict(w[f]); y = stance[0][1][1] + nmf[min(f, len(nmf) - 1)][1][1] - yr
                c[1] = [c[1][0], y] + list(c[1][2:])
                d = int(round((floor - toe_y(J, c)) * 1000))
                if d > 0 or toe_y(Js, nmf[min(f, len(nmf) - 1)]) - g0 < 0.03: c[1][1] += d
                w[f] = c
        if key in PIERNAS_POSTURA:
            tp = PIERNAS_POSTURA[key]
            for f in range(len(w)):
                c = dict(w[f]); s_ = stance[f % len(stance)]; mz = S.blend(w[f], s_, tp)
                for i in range(14, 23):
                    if i in mz: c[i] = mz[i]
                c[1] = [c[1][0], int(round(c[1][1] + (s_[1][1] - c[1][1]) * tp))] + list(c[1][2:]); w[f] = c
        hechos[key] = w
        rep[key] = encode_over(ms[k], w, J, hdr if key in RAPIDO else None)
        if key in SIN_GIRO: rep[key] = sin_giro(rep[key], *SIN_GIRO[key])
        if key in SIN_LATERAL: rep[key] = sin_lateral(rep[key])
    pose16 = loop(al_suelo(J, dod(MUSEUM_DOD), stance[0]))   # v89: de verdad la 04_016 (antes la postura de pelea)
    for k in MUSEUM:
        hk = sc2mot.header(ms[k])
        rep[k] = encode_over(ms[k], [pose16[i % len(pose16)] for i in range(hk['frames'])], J)
    sc = []           # en cada cuadro, la punta del pie más baja en el suelo (en DoD se hunde al agacharse)
    for c in dod(SOUL_DOD):
        c = dict(c); d = int(round((toe_y(J, stance[0]) - toe_y(J, c)) * 1000))
        c[1] = [c[1][0], c[1][1] + d] + list(c[1][2:]); sc.append(c)
    fr = sc2mot.header(ms[SOUL_CHARGE])['frames']
    body = warp(sc, [(0, 0), (fr - 13, min(len(sc) - 1, 120))], fr - 12)
    body += [S.blend(body[-1], stance[0], (j + 1) / 12) for j in range(12)]      # vuelve suave a la guardia
    fl = toe_y(J, stance[0])
    for j, c in enumerate(body):     # también al volver a la guardia (la mezcla de las piernas hunde un poco los pies)
        c = dict(c); c[1] = [c[1][0], c[1][1] + int(round((fl - toe_y(J, c)) * 1000))] + list(c[1][2:]); body[j] = c
    rep[SOUL_CHARGE] = encode_over(ms[SOUL_CHARGE], body, J)
    for k, name in LLANOS.items():
        rep[k] = encode_over(ms[k], al_suelo(J, dod(name), stance[0]), J)
    for k in MEDIA:
        rep[k] = a_media(rep[k])
    for k, (path, i) in NUEVOS_SC2.items():
        src = _sc2_motion(path or YOSHI, i)
        rep[k] = a_media(copiar_sc2(J, src, src, stance, 'pose'))
    for k, (path, i) in RIVAL_SC2.items():
        rep[k] = _sc2_motion(path or YOSHI, i)
    for k, n in LARGO.items():
        rep[k] = a_largo(rep[k], n)
    for k, (path, i, base, modo) in MITSU_NUEVOS.items():
        rep[k] = a_media(copiar_sc2(J, ms[base], _sc2_motion(path, i), stance, modo,
                                    activos(base) if modo == 'ataque' else None, MIT_ACT.get(i)))
    # v159: Gates of Hell (agarre por la izquierda: registro 271, 0x1004, animación 244) con la raíz de Mitsurugi tal cual
    rep[244] = a_media(copiar_sc2(J, ms[244], _sc2_motion(MITSU, 408), stance, 'agarre'))
    # v155: Cold Stitch (2A+B, animación 338) entero: a su velocidad (70 cuadros en vez de 98)
    rep[338] = a_media(copiar_sc2(J, recortar(ms[338], 70), _sc2_motion(MITSU, 373), stance, 'pose'))
    for k, (path, i) in MITSU_RIVAL.items():
        rep[k] = a_media(_sc2_motion(path, i))
    for tabla, modo in ((ATAQUES_SC2, 'ataque'), (POSES_SC2, 'pose'), (CICLOS_SC2, 'ciclo')):
        for k, (path, i) in tabla.items():
            rep[k] = copiar_sc2(J, ms[k], _sc2_motion(path, i), stance, modo, activos(k) if modo == 'ataque' else None,
                                MIT_ACT.get(i) if path == MITSU else None)
            if modo == 'pose' or k in (244, 342, 338, 241, 149, 150, 147, 148): rep[k] = a_media(rep[k])      # v104: poses de intro / victoria a media tasa (espacio)
    # v161: los de Mitsurugi (golpes, agarres, Cold Stitch, Double Scythe, Gates of Hell) terminan pasando suave a la
    # postura de Soki
    hs_, fs_ = sc2mot.decode(encode_over(ms[160], [stance[0]], J)); ref = SP.tracks(hs_, fs_[0])
    # v168: y las presentaciones (Mitsurugi 320): terminaba en su postura, muy baja para Soki (quedaba casi en el suelo)
    for k_, fr_ in ((252, 0.3), (253, 0.3), (171, 0.3), (338, 0.4), ('MIST_T', 0.3), ('AR_T', 0.3), (342, 0.3), ('MIST_B', 0.3), ('AR', 0.3),
                    (149, 0.3), (150, 0.3), (147, 0.3), (148, 0.3), (244, 0.25), (241, 0.3)):
        if k_ in rep: rep[k_] = fin_soki(rep[k_], ref, fr_)
    # v164: el agarre de Autumn Requiem (Soki y el rival) girado media vuelta: el juego lo pone desde Soki mirando al
    # rival, y en estas animaciones Soki empieza delante mirando atrás: se daba vuelta y quedaban cambiados de lado
    for k_ in ('AR_T', 'AR_R'):
        if k_ in rep: rep[k_] = girar180(rep[k_])
    # v164: el agarre de Autumn Requiem (y la animación del rival) visto desde donde parte Soki: en el de Mitsurugi
    # Soki parte 0,78 m adelante y dado vuelta, y en el juego quedaban cambiados de lado (Soki se daba vuelta)
    if 'AR_T' in rep and 'AR_R' in rep:
        h_, f_ = sc2mot.decode(rep['AR_T']); x0, z0, y0 = f_[0][0], f_[0][2], f_[0][3]
        rep['AR_T'] = rebase(rep['AR_T'], x0, z0, y0); rep['AR_R'] = rebase(rep['AR_R'], x0, z0, y0)
        print('  Autumn Requiem: agarre desde', (x0, z0, y0))
    return rep
