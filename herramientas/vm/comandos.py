"""Comandos nuevos para Soki: registros de movimiento, scripts y animaciones agregados al e28 de Nightmare.

Datos de movimiento (pieza 28, parte 0): cuatro bancos de 0xa4 bytes al principio (+2 la cantidad, +0x30 los
registros de 96 bytes, +0x34 los scripts, +0x38 y +0x3c otras tablas; el juego les suma la base al cargar,
0x3DD90). Los bancos 1-3 apuntan dentro de la tabla de registros del 0, así que los registros nuevos van al final de
esa tabla y lo que sigue se corre. Un registro: +0 la animación, +0x50 su script (desde +0x34).
Script (0x9A0B0): una pila; los saltos van desde el inicio del script. call(7, n) = ir al registro (primer
argumento); call(1, n) = consulta: (6, botones) = botón apretado ahora (1 = A, 2 = B), (8, a, b) = cuadro de la
animación entre a y b."""
import struct, sys
sys.path.insert(0, '/home/claude/sc2/vm'); sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests')
import olnk, sc2vm as V

A_BTN, B_BTN = 1, 2


class Datos:
    def __init__(self, p0):
        self.d = bytearray(p0)
        self.M = V.Moves(bytes(self.d))

    def _refresh(self):
        self.M = V.Moves(bytes(self.d))

    def n(self):
        return struct.unpack_from('<H', self.d, 2)[0]

    def rec(self, i):
        return bytes(self.M.rec(i))

    def script(self, i):
        a, b = V.script_range(self.M, i)
        return [(n, arg) for _, n, arg in V.V_dis_all(bytes(self.d), a, b)], (a, b)

    def agregar_registros(self, recs):
        """Al final de la tabla del banco 0; devuelve el primer índice nuevo."""
        n = self.n(); A = struct.unpack_from('<I', self.d, 0x30)[0]; end = A + 96 * n
        blob = b''.join(recs); k = len(blob)
        for b in range(4):
            for f in range(4):
                o = 0xa4 * b + 0x30 + 4 * f
                v = struct.unpack_from('<I', self.d, o)[0]
                if v >= end and not (b > 0 and f == 0):
                    struct.pack_into('<I', self.d, o, v + k)
        self.d[end:end] = blob
        struct.pack_into('<H', self.d, 2, n + len(recs))
        self._refresh()
        return n

    def agregar_ataque(self, h):
        """v138: un ataque nuevo (48 halfwords) al final de la tabla C (+0x38), antes de la D (+0x3c): se corren la D y
        los scripts agregados detrás (los +0x50 de los registros, relativos a +0x34). Devuelve su índice."""
        S, C, Dt = struct.unpack_from('<3I', self.d, 0x34)
        for b in range(4):
            o = 0xa4 * b + 0x3c
            if struct.unpack_from('<I', self.d, o)[0] >= Dt:
                struct.pack_into('<I', self.d, o, struct.unpack_from('<I', self.d, o)[0] + 96)
        A = struct.unpack_from('<I', self.d, 0x30)[0]
        for r in range(self.n()):
            v = struct.unpack_from('<I', self.d, A + 96 * r + 0x50)[0]
            if v >= Dt - S:
                struct.pack_into('<I', self.d, A + 96 * r + 0x50, v + 96)
        self.d[Dt:Dt] = struct.pack('<48h', *h)
        self._refresh()
        return (Dt - C) // 96

    def poner_script(self, i, code):
        """El script `code` (bytes) al final de los datos, y el registro i apuntando a él."""
        self.d += bytes(-len(self.d) & 3)
        S = struct.unpack_from('<I', self.d, 0x34)[0]
        off = len(self.d) - S
        self.d += code + b'\x00'
        A = struct.unpack_from('<I', self.d, 0x30)[0]
        struct.pack_into('<I', self.d, A + 96 * i + 0x50, off)
        self._refresh()

    def poner_animacion(self, i, mot):
        A = struct.unpack_from('<I', self.d, 0x30)[0]
        struct.pack_into('<H', self.d, A + 96 * i, mot)
        self._refresh()


WHIRL_REACCION = 437                        # v138: el 2º golpe del 4,6A derriba
VENTANA_46 = 12                             # cuadros en que vale el atrás antes del adelante
DESPACHOS_6A = (1736, 1739, 1740, 1741, 1800, 1930, 2024)


def cuadros_script(ins, fmap):
    """v140: el script con sus cuadros cambiados por fmap: (8, F) / (8, A, B) en las consultas de cuadro, el cuadro del
    cambio de call(7, 3) y los dos cuadros de call(25, 3)."""
    ins = [list(x) for x in ins]
    for j, (n, a) in enumerate(ins):
        if n == 'call^' and a in ((1, 2), (1, 3)) and ins[j - a[1]] == ['imm11^', 8]:
            for k in range(j - a[1] + 1, j): ins[k][1] = fmap(ins[k][1])
        elif n == 'call' and a == (7, 3):
            ins[j - 1][1] = fmap(ins[j - 1][1])
        elif n == 'call' and a == (25, 3):
            ins[j - 3][1] = fmap(ins[j - 3][1]); ins[j - 1][1] = fmap(ins[j - 1][1])
    return [tuple(x) for x in ins]


K44, K44_ATK = 305, 0x1e     # v140: 44K (animación 165, 04_089)


MITSU = '/home/claude/sc2/pj/mitsurugi_pieza28.bin'


def bloque_at(lo, hi, destino):
    """v154: el bloque AT (ataque que agarra) del Autumn Requiem de Mitsurugi (su registro 366): en los cuadros lo-hi,
    si el golpe conectó (11, 34), el rival está cerca (20: hasta 1200) y en un estado que se puede agarrar (42, 29),
    marca (20: 14, 1) y va al agarre `destino`. Los saltos de adentro, relativos ('R', k); los de afuera, 'NEXT'."""
    M = Datos(olnk.pack_parts(open(MITSU, 'rb').read())[0])
    ins, _ = M.script(366)
    pos = [0]
    for name, arg in ins:
        op = V.NAMEOP[name.rstrip('^')]; pos.append(pos[-1] + 1 + V.OPS[op][1])
    i0 = next(j for j in range(len(ins)) if ins[j:j + 3] == [('imm11^', 8), ('imm^', 25), ('imm^', 32)])
    i1 = next(j for j in range(i0, len(ins)) if ins[j] == ('imm11^', 187) and ins[j + 1] == ('call', (7, 1))) + 3
    idx = {p_: k for k, p_ in enumerate(pos)}
    blk = []
    for j in range(i0, i1):
        n, a_ = ins[j]
        if n.rstrip('^') in V.JUMPS:
            t = idx[a_]; a_ = ('R', t - i0) if i0 <= t < i1 else 'NEXT'
        blk.append((n, a_))
    blk[1] = ('imm^', lo); blk[2] = ('imm^', hi)
    k = next(j for j, x in enumerate(blk) if x == ('imm11^', 187)); blk[k] = ('imm11^', destino)
    assert blk[-1] == ('abort', None), blk[-3:]
    return blk


def bloque_at_nm(D, lo, hi, destino):
    """v156: el bloque AT de Nightmare (su registro 491: golpe -> agarre 277), que sí funciona en su juego: si el golpe
    conectó (11, 34) en los cuadros lo-hi y el rival se puede agarrar (42, 29): al agarre `destino` y marca (20: 14, 1).
    (v154/155 usaban el de Mitsurugi: nunca agarraba.)"""
    ins, _ = D.script(491)
    pos = [0]
    for name, arg in ins:
        op = V.NAMEOP[name.rstrip('^')]; pos.append(pos[-1] + 1 + V.OPS[op][1])
    i0 = next(j for j in range(len(ins)) if ins[j:j + 3] == [('imm11^', 11), ('imm11^', 34), ('call^', (1, 2))])
    i1 = next(j for j in range(i0, len(ins)) if ins[j] == ('imm11^', 277) and ins[j + 1] == ('call', (7, 1)))
    i1 = next(j for j in range(i1, len(ins)) if ins[j] == ('abort', None)) + 1
    idx = {p_: k for k, p_ in enumerate(pos)}
    blk = []
    for j in range(i0, i1):
        n, a_ = ins[j]
        if n.rstrip('^') in V.JUMPS:
            t = idx[a_]; a_ = ('R', t - i0) if i0 <= t < i1 else 'NEXT'
        blk.append((n, a_))
    k = next(j for j, x in enumerate(blk) if x == ('imm11^', 8) and blk[j + 3] == ('call^', (1, 3)))
    blk[k + 1] = ('imm^', lo); blk[k + 2] = ('imm^', hi)
    k = next(j for j, x in enumerate(blk) if x == ('imm11^', 277)); blk[k] = ('imm11^', destino)
    return blk


def con_agarre(ins, rival, tid=None):
    """v154: el script de un agarre de Nightmare con otra animación del rival en (3: 26, id, animación). v158: `tid`, el
    id del agarre (la tabla de agarres es una para todos: Nightmare 8869+n, Mitsurugi 8750+n): con el de Mitsurugi, el
    rival queda donde lo pone él (con los de Nightmare quedaba separado / detrás)."""
    ins = list(ins)
    for j, (nm, a) in enumerate(ins):
        if nm == 'call' and a == (3, 3) and ins[j - 3] == ('imm11^', 26):
            ins[j - 1] = ('imm11^', rival)
            if tid is not None: ins[j - 2] = ('imm11^', tid)
    return ins


def rama(boton, lo, hi, destino):
    """Si `boton` se aprieta entre los cuadros lo y hi: al registro `destino` (como las ramas de Nightmare)."""
    return [('imm11^', 6), ('imm11^', boton), ('call^', (1, 2)), ('jz', 'NEXT'),
            ('imm11^', 8), ('imm^', lo), ('imm^', hi), ('call^', (1, 3)), ('jz', 'NEXT'),
            ('imm11^', destino), ('imm^', 0), ('imm^', hi), ('call', (7, 3)), ('abort', None)]


def con_ramas(ins, ramas, antes=None):
    """El script `ins` (lista de (op, arg) con saltos en bytes) con `ramas` insertadas antes de su primera rama de
    botón (imm11 6; imm11 x; call(1, 2)), los saltos corregidos. Devuelve bytes."""
    pos = [0]
    for name, arg in ins:
        op = V.NAMEOP[name.rstrip('^')]; pos.append(pos[-1] + 1 + V.OPS[op][1])
    at = None
    for j in range(len(ins) - 2):
        if isinstance(antes, list):              # v102: una secuencia de instrucciones
            if ins[j:j + len(antes)] == antes: at = j; break
        elif antes is not None:
            if ins[j] == antes: at = j; break
        elif ins[j] == ('imm11^', 6) and ins[j + 2] == ('call^', (1, 2)):
            at = j; break
    if at is None:   # sin ramas de botón: antes de lo común del final (imm11 12369), o del final
        at = next((j for j, x in enumerate(ins) if x == ('imm11^', 12369)), len(ins) - 1)
    # instrucciones como índices
    idx_of = {p: k for k, p in enumerate(pos)}
    prog = []
    for name, arg in ins:
        if name.rstrip('^') in V.JUMPS:
            prog.append([name, ('T', idx_of[arg])])
        else:
            prog.append([name, arg])
    new = []
    for r in ramas:
        blk = [[n, a] for n, a in r]
        new.append(blk)
    flat = prog[:at]
    for blk in new:
        start = len(flat)
        for n, a in blk:
            flat.append([n, a])
        nxt = len(flat)
        for k in range(start, nxt):
            if flat[k][1] == 'NEXT': flat[k][1] = ('N', nxt)   # al que sigue al bloque (se fija abajo)
            elif isinstance(flat[k][1], tuple) and flat[k][1][0] == 'R':   # v154: salto dentro del bloque
                flat[k][1] = ('N', start + flat[k][1][1])
    shift = len(flat) - at
    for n, a in prog[at:]:
        flat.append([n, a])
    # fijar destinos: los originales ('T', k) -> k (+shift si k >= at); los nuevos ('N', k) quedan
    out = []
    for n, a in flat:
        if isinstance(a, tuple) and a and a[0] == 'T':
            k = a[1]; a = ('L', k + shift if k > at else k)
        elif isinstance(a, tuple) and a and a[0] == 'N':
            a = ('L', a[1])
        out.append((n, a))
    return V.assemble(out)


def destinos(ins, mapa):
    """El script con los destinos de sus ramas (imm11 antes de call(7, n)) cambiados según `mapa`."""
    ins = list(ins)
    for j, (n, a) in enumerate(ins):
        if n == 'call' and isinstance(a, tuple) and a[0] == 7:
            k = j - a[1]
            if ins[k][0].startswith('imm') and ins[k][1] in mapa:
                ins[k] = (ins[k][0], mapa[ins[k][1]])
    return ins


def carga(ins, dest, lo, hi, n, sw, ini=0):
    """v97: la rama de B sostenido (a la postura de Nightmare, 229 / 227): con B sostenido `n` cuadros entre los
    cuadros lo y hi, al registro `dest` en el cuadro `sw`. dest None: la rama nunca se cumple (B sostenido 32767)."""
    ins = list(ins)
    for j, (nm, a) in enumerate(ins):
        if nm == 'call' and a == (7, 3) and ins[j - 3][1] in (229, 227, 224):
            k = max(i for i in range(j) if ins[i] == ('imm11^', 32) and ins[i + 1] == ('imm11^', 2))
            f = max(i for i in range(k) if ins[i] == ('imm11^', 8) and ins[i + 3] == ('call^', (1, 3)))
            if dest is None:
                ins[k + 2] = ('imm11^', 32767)
            elif lo is None:                         # v115: con los cuadros de Nightmare; solo el destino
                ins[j - 3] = (ins[j - 3][0], dest); ins[j - 2] = (ins[j - 2][0], ini)
            else:
                ins[f + 1] = (ins[f + 1][0], lo); ins[f + 2] = (ins[f + 2][0], hi); ins[k + 2] = (ins[k + 2][0], n)
                ins[j - 3] = (ins[j - 3][0], dest); ins[j - 2] = (ins[j - 2][0], ini); ins[j - 1] = (ins[j - 1][0], sw)
            return ins
    raise ValueError('sin rama de B sostenido')


CARGA = (1, 16, 16, 17, 16)  # B sostenido 16 cuadros (1-16): al B cargado en el 17, desde su cuadro 16 (v120b: antes 10; la pausa, 6 cuadros más corta)
RAPIDO_ATK, RAPIDO_D = 0x7c, 10   # v101: los B normales: el ataque 0x7c (activo 21-25) y sus cuadros 10 antes


def rapido(ins, d=RAPIDO_D):
    """v101: el script del B normal con sus consultas de cuadro (8, f) / (8, a, b) desde el 10 en adelante, y el
    primer argumento de call(25) (el comienzo del golpe), `d` cuadros antes."""
    ins = list(ins)
    for j in range(len(ins) - 3):
        if ins[j] == ('imm11^', 8) and ins[j + 1][0] == 'imm^':
            if ins[j + 2] == ('call^', (1, 2)) and ins[j + 1][1] >= 10:
                ins[j + 1] = ('imm^', ins[j + 1][1] - d)
            elif ins[j + 2][0] == 'imm^' and ins[j + 3] == ('call^', (1, 3)) and ins[j + 1][1] >= 10:
                ins[j + 1] = ('imm^', ins[j + 1][1] - d); ins[j + 2] = ('imm^', ins[j + 2][1] - d)
    for j, (nm, a) in enumerate(ins):
        if nm == 'call' and a == (25, 3):
            ins[j - 3] = (ins[j - 3][0], ins[j - 3][1] - d)
    return ins
YOSHI = '/home/claude/sc2/pj/yoshimitsu_pieza28.bin'
CARGADO_ATK, CARGADO_DE = 0x73, 0xf6   # v116: el ataque del B cargado y de dónde toma sus propiedades
CARGA_FX = 24   # v127: el destello de carga completa (con el arma ya brillando desde el 17); v126: antes (26) salía junto con el golpe; en el 20 se ve cargar arriba ~10 cuadros antes de bajar
# v114: el efecto de carga (el brillo) justo antes de bajar (golpe en el 31): al cargarse, golpea
CARGA_PAUSA = (16, 26)   # v100: los cuadros de la pausa arriba (después de la mezcla desde el B), antes de bajar


def cargando(r):
    """v100: el B cargado mientras B siga sostenido: en el cuadro 26, con B sostenido, vuelve a su cuadro 16 (ir a
    (r, 16): el 2º argumento es el cuadro con que empieza); al soltar B en la pausa (16-25), salta al 26 y baja."""
    a, b = CARGA_PAUSA
    soltar = [('imm11^', 8), ('imm^', a), ('imm^', b - 1), ('call^', (1, 3)), ('jz', 'NEXT'),
              ('imm11^', 32), ('imm11^', B_BTN), ('imm^', 1), ('call^', (1, 3)), ('jnz', 'NEXT'),
              ('imm11^', r), ('imm^', b), ('call', (7, 2)), ('abort', None)]
    seguir = [('imm11^', 8), ('imm^', b), ('call^', (1, 2)), ('jz', 'NEXT'),
              ('imm11^', 32), ('imm11^', B_BTN), ('imm^', 1), ('call^', (1, 3)), ('jz', 'NEXT'),
              ('imm11^', r), ('imm^', a), ('call', (7, 2)), ('abort', None)]
    return [soltar, seguir]


def efecto_carga(ins, f):
    """v99: el bloque de efectos de carga de Nightmare (en el cuadro 36 del 395, al pasar a la postura con B sostenido:
    imm11 8; imm 36; call^(1, 2) ... (2002, 259) ... efectos 2018/259, 2000/148, 1010/32789, 1012/192, 16/40), en el
    cuadro f."""
    ins = list(ins)
    j = next(j for j, (nm, a) in enumerate(ins) if nm == 'imm11^' and a == 2002 and ins[j + 1] == ('imm11^', 259))
    k = max(i for i in range(j) if ins[i] == ('imm11^', 8) and ins[i + 2] == ('call^', (1, 2)))
    ins[k + 1] = (ins[k + 1][0], f)
    ins[j] = ('imm11^', 8); ins[j + 1] = ('imm11^', f)     # siempre (antes, la consulta 2002/259: casi nunca)
    # v102: sin el último efecto del bloque (3: 16, 40): con él, el golpe no pegaba (en Nightmare va después del golpe)
    for i in range(j, len(ins) - 2):
        if ins[i] == ('imm11^', 16) and ins[i + 1][0] == 'imm^' and ins[i + 2] == ('call', (3, 2)):
            ins[i] = ('imm11^', 2000); ins[i + 1] = ('imm^', 0); break
    return ins


def como_549(ins):
    """v117: las variables del comienzo del B cargado (256, 5, 257, 42, 41: propiedades del golpe) con los valores del
    B de la postura de Nightmare (registro 549, el que lanza al rival)."""
    ins = list(ins); v = {256: 13, 5: 12, 257: 50, 42: 5, 41: 6}
    for j, (nm, a) in enumerate(ins[:40]):
        if nm == 'st' and a in v and ins[j - 1][0] == 'imm^': ins[j - 1] = ('imm^', v[a])
    return ins


def rama_sostenido(cuadro, n, destino):
    """En el cuadro `cuadro`, con B sostenido `n` cuadros: al registro `destino` al instante."""
    return [('imm11^', 8), ('imm^', cuadro), ('call^', (1, 2)), ('jz', 'NEXT'),
            ('imm11^', 32), ('imm11^', B_BTN), ('imm^', n), ('call^', (1, 3)), ('jz', 'NEXT'),
            ('imm11^', destino), ('imm11^', 30720), ('call', (7, 2)), ('abort', None)]


def ninja_blade_rush(remate=None):
    """El script del registro 350 de Yoshimitsu (Ninja Blade Rush) para Nightmare: su manejador 12375 -> el de
    Nightmare (12376); la rama al 181 de Yoshimitsu (su remate en counter, consulta 53) va a `remate` (v104), o sin
    remate, la condición queda siempre en 0."""
    Y = Datos(olnk.pack_parts(open(YOSHI, 'rb').read())[0])
    ins, _ = Y.script(350); ins = list(ins)
    for j, (nm, a) in enumerate(ins):
        if nm == 'imm11^' and a == 12375: ins[j] = (nm, 12376)
    j = next(j for j, (nm, a) in enumerate(ins) if nm == 'call' and a == (7, 1) and ins[j - 1] == ('imm11^', 181))
    if remate is not None:
        ins[j - 1] = ('imm11^', remate); return ins
    k = max(i for i in range(j) if ins[i] == ('imm11^', 53))      # imm11 53; call^(1,1); jz; imm^ 1; jmp; imm^ 0; jz
    assert ins[k + 3] == ('imm^', 1)
    ins[k + 3] = ('imm^', 0)
    return ins


NBR2_ATK, NBR2_REC = 0x1009, 277     # v106: el remate: como el agarre 9 de Nightmare (60 cuadros; el rival 79; daño 30)
                                     # (v104: el 8, de 145 cuadros: Soki quedaba quieto al final del remate)


def nbr_remate(reaccion):
    """v104: el script del registro 181 de Yoshimitsu (remate de Ninja Blade Rush en counter): 12375 -> 12376, y el
    agarre (3: 26, id, animación del rival): el id del agarre 8 de Nightmare (8869 + 8) y la reacción del rival."""
    Y = Datos(olnk.pack_parts(open(YOSHI, 'rb').read())[0])
    ins, _ = Y.script(181); ins = list(ins)
    for j, (nm, a) in enumerate(ins):
        if nm == 'imm11^' and a == 12375: ins[j] = (nm, 12376)
        if nm == 'call' and a == (3, 3) and ins[j - 3] == ('imm11^', 26):
            ins[j - 2] = ('imm11^', 8869 + (NBR2_ATK & 0xfff)); ins[j - 1] = ('imm11^', reaccion)
    return ins


def rama_ya(boton, lo, hi, destino):
    """Como `rama`, pero cambia al instante (ir a (destino, 0x7800)), como las de Yoshimitsu."""
    return [('imm11^', 6), ('imm11^', boton), ('call^', (1, 2)), ('jz', 'NEXT'),
            ('imm11^', 8), ('imm^', lo), ('imm^', hi), ('call^', (1, 3)), ('jz', 'NEXT'),
            ('imm11^', destino), ('imm11^', 30720), ('call', (7, 2)), ('abort', None)]


NB = 283        # B de pie (animación 255)
B6, DS = 287, 350   # v154: 6B (animación 342: Mist Thrust) y paso de lado + A (v155: 350, animación 348: Double Scythe)
BK_NEUTRO = 170     # v154: B+K de pie (la postura de Nightmare): en el despacho 2020 -> Autumn Requiem

NBR_ATK = 0xef  # v105: el ataque (tabla C): como el 0x8c de Yoshimitsu, h[1] = 0 (pega con las manos / el puño: la
                # estocada de Yoshimitsu lleva la hoja hacia atrás y pega el puño), activo 16-18, medio
                # (v103: 0xff, h[1] = 16, la hoja: no pegaba; v98: 0x28, h[1] = 2)
NBR_REC = 541   # el registro de Nightmare de ese ataque: la base del registro nuevo      # B sostenido 14 cuadros, entre el 1 y el 14: al B cargado en el 15


def aplicar(pack, nuevas):
    """El e28 `pack` con los comandos nuevos; `nuevas`: {nombre: animación codificada}."""
    import soki_select as S
    parts = list(olnk.pack_parts(pack))
    bank = parts[1]; ident = struct.unpack_from('<I', bank, 4)[0]
    ms = S.motions(bank)
    mot = {}
    for k in sorted(nuevas):
        mot[k] = len(ms); ms.append(nuevas[k])
    parts[1] = S.build_bank(ident, ms)
    print('  animaciones nuevas:', ', '.join('%s=%d' % (k, v) for k, v in sorted(mot.items(), key=lambda x: x[1])))
    D = Datos(parts[0])
    AA = 558                                   # A,A (animación 409): sus ramas de B van a 395 / 559
    QS = 286                                   # 6A, Quick Spin Slash (343, tras 285): su rama de A sostenido -> 207
    BF = 395                                   # A,A,B (386)
    LB = 559                                   # A,A,(pausa),B (197)
    r = D.agregar_registros([D.rec(AA), D.rec(AA), D.rec(QS), D.rec(BF), D.rec(BF), D.rec(BF), D.rec(NBR_REC),
                             D.rec(NBR2_REC), D.rec(BF), D.rec(QS), D.rec(QS),
                             D.rec(B6), D.rec(275), D.rec(B6), D.rec(276), D.rec(DS)])
    rMB, rMT, rAR, rAT, rDS2 = r + 11, r + 12, r + 13, r + 14, r + 15   # v154: Mitsurugi
    rAAA, rAAAA, r6AA, rB5, rB6, rBC, rNBR, rNBR2 = r, r + 1, r + 2, r + 3, r + 4, r + 5, r + 6, r + 7
    rBC0 = r + 8          # v122: el B cargado desde el B de pie (su animación empieza desde la pose del B)
    rW1, rW2 = r + 9, r + 10   # v138: atrás, adelante + A: el Whirlwind entero (los dos giros, sin volver a apretar A)
    if 'NBR' in mot:
        D.poner_animacion(rNBR, mot['NBR'])
        A0 = struct.unpack_from('<I', D.d, 0x30)[0]; struct.pack_into('<H', D.d, A0 + 96 * rNBR + 0x58, NBR_ATK)
        remate = None
        if 'NBR2' in mot:                                                  # v104: el remate en counter
            remate = rNBR2
            D.poner_animacion(rNBR2, mot['NBR2'])
            struct.pack_into('<H', D.d, A0 + 96 * rNBR2 + 0x58, NBR2_ATK)
            D.poner_script(rNBR2, con_ramas(nbr_remate(mot['NBR3']), []))
            print('  comandos: remate de Ninja Blade Rush = registro %d (animación %d, rival %d)'
                  % (rNBR2, mot['NBR2'], mot['NBR3']))
        D.poner_script(rNBR, con_ramas(ninja_blade_rush(remate), []))
        nb, _ = D.script(NB)
        # v119: B sostenido desde el inicio (18 cuadros sostenido, mirado en los cuadros 18-22): la ventana de Nightmare
        # (1-27) tomaba también un 2º B mantenido (B,B), que así iba al B cargado en vez de al B,B (495, anim 141)
        # v120: B sostenido 16 cuadros desde el inicio (mirado en 16-18): al B cargado en el 19, antes del golpe del B
        # (0x9, activo 22-26), así sale un solo golpe (antes: el B y luego el cargado)
        # v122: B sostenido 10 cuadros (mirado en 10-12): al B cargado en el 13, cuando el B aún sube (en el 19 ya
        # bajaba y el salto a la espada en alto se veía raro)
        nb = carga(nb, rBC0 if 'BC0' in mot else rBC, 10, 12, 10, 13, 0)   # v137: al cuadro 0 (carga más larga)
        # v102: antes del bloque de la consulta (1, 0x4004) (antes quedaba dentro: casi nunca se cumplía)
        D.poner_script(NB, con_ramas(nb, [rama_ya(A_BTN, 0, 8, rNBR)], antes=[('imm11^', 1), ('imm11^', 16388)]))
        print('  comandos: Ninja Blade Rush = registro %d (animación %d)' % (rNBR, mot['NBR']))
    base, _ = D.script(AA)
    D.poner_animacion(rAAA, mot['AAA']); D.poner_animacion(rAAAA, mot['AAAA'])
    D.poner_script(rAAA, con_ramas(base, [rama(A_BTN, 1, 30, rAAAA)]))     # A,A,A -> A: A,A,A,A
    D.poner_script(rAAAA, con_ramas(destinos(base, {395: rB5, 559: rB5}), []))   # A,A,A,A -> B: A,A,A,A,B
    bf0, _ = D.script(BF)
    D.poner_animacion(rBC, mot['BC'])
    sin = carga(bf0, None, 0, 0, 0, 0)                                    # B cargado: sin la postura de Nightmare
    # v127: el brillo de carga de Nightmare (como en sus cargados, registros 416 y 430): el arma brilla y el aura sale
    # desde que la espada queda arriba (17) hasta justo antes de bajar (29); el destello de carga completa en el 24
    BRILLO_ON = [('imm11^', 8), ('imm^', 17), ('call^', (1, 2)), ('jz', 'NEXT'),
                 ('imm11^', 1007), ('imm^', 20), ('imm^', 14745), ('call', (3, 3)),
                 ('imm11^', 1014), ('imm11^', 96), ('imm11^', 65532), ('call', (3, 3)),
                 ('imm11^', 1005), ('imm11^', 21), ('imm^', 30), ('imm11^', 0), ('imm11^', 128), ('call', (3, 5)),
                 ('imm11^', 1006), ('imm11^', 21), ('imm^', 30), ('imm11^', 1), ('imm11^', 128), ('call', (3, 5))]
    BRILLO_OFF = [('imm11^', 8), ('imm^', 29), ('call^', (1, 2)), ('jz', 'NEXT'),
                  ('imm11^', 1014), ('imm11^', 0), ('imm11^', 65533), ('call', (3, 3))]
    base_bc = como_549(efecto_carga(sin, CARGA_FX))
    # v133: el sonido de carga del B del A,A,B (su (3: 2001, 4103, 8) en el 15, antes de pasar al cargado en el 17):
    # el [B] de pie (rBC0, desde el B de pie) no lo tenía: en su cuadro 14
    SONIDO_CARGA = [('imm11^', 8), ('imm^', 14), ('call^', (1, 2)), ('jz', 'NEXT'),
                    ('imm11^', 2001), ('imm11^', 4103), ('imm11^', 8), ('call', (3, 3))]
    # v136: lo que de verdad suena al empezar la carga en A,A,[B] (registro de efectos del exe v56b): el B del A,A,B
    # (559) en su cuadro 15, antes de pasar: la voz 179, el destello 1010 (21, 1), 1016 (1, 35) y 1012 (32, -2).
    # El [B] de pie (rBC0) no lo tenía: en su cuadro 15
    INICIO_CARGA = [('imm11^', 8), ('imm^', 15), ('call^', (1, 2)), ('jz', 'NEXT'),
                    ('imm11^', 2000), ('imm11^', 179), ('call', (3, 2)),
                    ('imm11^', 1010), ('imm11^', 21), ('imm11^', 1), ('call', (3, 3)),
                    ('imm11^', 1016), ('imm11^', 1), ('imm11^', 35), ('call', (3, 3)),
                    ('imm11^', 1012), ('imm11^', 32), ('imm11^', 65534), ('call', (3, 3))]
    ramas_bc = [BRILLO_ON, BRILLO_OFF,
                   [('imm11^', 8), ('imm^', 31), ('call^', (1, 2)),
                   ('jz', 'NEXT'), ('imm11^', 16), ('imm^', 25), ('call', (3, 2))],
                   # v120: tras el golpe (activo 31-35), a la postura baja de Nightmare (229, como tras su A,A,[B])
                   # v122: en el 46 (la animación ya llega ahí al primer cuadro de la postura); v126: en el 52
                   [('imm11^', 8), ('imm^', 51), ('call^', (1, 2)), ('jz', 'NEXT'),
                    ('imm11^', 229), ('imm^', 0), ('imm^', 52), ('call', (7, 3)), ('abort', None)]]
    code_bc = con_ramas(base_bc, ramas_bc)
    D.poner_script(rBC, code_bc)   # v117: (3: 16, 25) en el golpe    # v102: dura siempre lo mismo (sin seguir cargando)
    if 'BC0' in mot:                                                      # v122: la copia para [B] de pie
        D.poner_animacion(rBC0, mot['BC0'])
        # v137: a la postura en el 60 (su animación termina el tajo antes)
        POSTURA_60 = [('imm11^', 8), ('imm^', 59), ('call^', (1, 2)), ('jz', 'NEXT'),
                      ('imm11^', 229), ('imm^', 0), ('imm^', 60), ('call', (7, 3)), ('abort', None)]
        D.poner_script(rBC0, con_ramas(base_bc, [INICIO_CARGA] + ramas_bc[:-1] + [POSTURA_60]))   # v136: + el inicio de la carga
    bf = rapido(carga(bf0, rBC, *CARGA))                                   # B sostenido: al B cargado
    A0 = struct.unpack_from('<I', D.d, 0x30)[0]
    # v129: los otros registros con la animación del A,A,B (386, que v101 hizo más rápida: golpe en 21-25) seguían
    # con ataques de golpe en 30-35 y no pegaban (p. ej. el B de A+K,A,B: 423): el mismo trato que el B del A,A,B
    OTROS386 = [rr for rr in (396, 423, 424) if D.rec(rr)[:2] == D.rec(BF)[:2]]
    for rr in OTROS386:
        sc_, _ = D.script(rr)
        try: sc_ = carga(sc_, rBC, *CARGA)
        except Exception as e: print('  (sin rama de B sostenido en', rr, e, ')')
        D.poner_script(rr, con_ramas(rapido(sc_), []))
    for rr in [BF, rB5, rB6] + OTROS386:                                   # v101: B normal, más rápido
        struct.pack_into('<H', D.d, A0 + 96 * rr + 0x58, RAPIDO_ATK)
    D._refresh()
    # v116: el B cargado (rBC, ataque 0x73: ya solo lo usa él) con las propiedades del B de la postura de Nightmare
    # (0xf6, registros 549/550, animación 477: lanza al rival, su reacción 527), con los cuadros del 0x73 (31-35...)
    Ct = struct.unpack_from('<I', D.d, 0x38)[0]
    assert all(struct.unpack_from('<H', D.d, A0 + 96 * r + 0x58)[0] != CARGADO_ATK for r in range(D.n()) if r not in (rBC, rBC0))
    h = list(struct.unpack_from('<48h', D.d, Ct + 96 * CARGADO_DE)); h0 = struct.unpack_from('<48h', D.d, Ct + 96 * CARGADO_ATK)
    h[27:36] = h0[27:36]
    # v118: cubriéndose, como el B de Nightmare (0x73 / 0xfe: lo empuja hacia atrás, reacción 596): h[37] (reacción
    # al cubrirse), h[39] y el empuje h[16:20]; golpe directo, como el 0xf6 (lo lanza: h[36] = 168)
    h[16:20] = h0[16:20]; h[37] = h0[37]; h[39] = 17
    # v128: rompe la guardia, como las variantes "cargadas" de Nightmare (p. ej. su Splitter 0x7a frente al 0x9): la
    # marca 0x8000 en h[39] y, al cubrirse, la reacción 437
    h[37] = 437; h[39] = -0x8000 | 17
    # v131: con eso solo no rompía la guardia: el resto de lo que distingue al Splitter cargado de Nightmare (0x7a) del
    # normal (0x9): h[4:6] y h[10:12] en 0, h[7:9] y h[13:15] = (100, -20), h[23] y h[38] en 0
    h[4] = h[5] = h[10] = h[11] = 0; h[7], h[8], h[13], h[14] = 100, -20, 100, -20; h[23] = 0; h[38] = 0
    struct.pack_into('<48h', D.d, Ct + 96 * CARGADO_ATK, *h)
    D.poner_script(BF, con_ramas(bf, []))
    lb, _ = D.script(LB)
    D.poner_script(LB, con_ramas(carga(lb, rBC, *CARGA), []))
    print('  comandos: B cargado = registro %d (animación %d)' % (rBC, mot['BC']))
    D.poner_animacion(rB5, mot['AAAAB']); D.poner_animacion(rB6, mot['AAAABB'])
    D.poner_script(rB5, con_ramas(bf, [rama(B_BTN, 1, 30, rB6)]))   # A,A,A,A,B -> B (v101: cambia en el 30, tras su golpe, 21-25)
    D.poner_script(rB6, con_ramas(bf, []))
    print('  comandos: A,A,A,A,B = %d (%d), ...,B = %d (%d)' % (rB5, mot['AAAAB'], rB6, mot['AAAABB']))
    D.poner_script(AA, con_ramas(base, [rama(A_BTN, 1, 30, rAAA)]))          # A,A -> A: A,A,A
    qs, _ = D.script(QS)
    D.poner_animacion(r6AA, mot['6AA'])
    D.poner_script(r6AA, con_ramas(qs, []))                                  # 6A,A: el 2º giro del Whirlwind
    # v139: sin 6A,A (el Whirlwind entero va en 4,6A); r6AA queda sin entrada
    # D.poner_script(QS, con_ramas(qs, [rama(A_BTN, 1, 30, r6AA)]))          # 6A -> A (1-30, cambia en el 30)
    print('  comandos: 6A,A = registro %d (animación %d)' % (r6AA, mot['6AA']))
    # v138: atrás, adelante + A = el Whirlwind de una vez. rW1: el 1er giro (el 6A como tras el 285: registro 286,
    # animación 343, ataque 0xc), que pasa solo en el 30 a rW2: el 2º giro (animación del 6A,A), con un ataque nuevo
    # copia del 0xc (mismo daño y cuadros) que derriba (h36 = 437, como los golpes fuertes de Nightmare: 0x7a ...)
    Ct = struct.unpack_from('<I', D.d, 0x38)[0]
    hw = list(struct.unpack_from('<48h', D.d, Ct + 96 * 0xc)); hw[36] = WHIRL_REACCION
    w_atk = D.agregar_ataque(hw)
    A0 = struct.unpack_from('<I', D.d, 0x30)[0]
    D.poner_animacion(rW2, mot['6AA']); struct.pack_into('<H', D.d, A0 + 96 * rW2 + 0x58, w_atk); D._refresh()
    D.poner_script(rW2, con_ramas(qs, []))
    SIGUE = [('imm11^', 8), ('imm^', 1), ('imm^', 30), ('call^', (1, 3)), ('jz', 'NEXT'),
             ('imm11^', rW2), ('imm^', 0), ('imm^', 30), ('call', (7, 3)), ('abort', None)]
    D.poner_script(rW1, con_ramas(qs, [SIGUE], antes=[('imm11^', 8), ('imm^', 1), ('imm^', 20), ('call^', (1, 3))]))
    # la entrada: en los despachos que van al 6A (285) con adelante sostenido ((36, 4104) / (2, 4104)), antes de esa
    # consulta: la 120 del exe v57 (atrás 1/2/3 en los últimos VENTANA cuadros y ahora adelante 7/8/9) + A
    n46 = 0
    for dsp in DESPACHOS_6A:
        ins, _ = D.script(dsp)
        hechos = 0
        for j in range(len(ins) - 6):
            if ins[j][0] == 'imm11^' and ins[j][1] in (36, 2) and ins[j + 1] == ('imm11^', 4104) \
                    and any(x == ('imm11^', 285) for x in ins[j + 2:j + 8]):
                antes = ins[j:j + 5]; hechos += 1; break
        if not hechos:
            print('  (sin 6A en el despacho', dsp, ')'); continue
        ENTRADA46 = [('imm11^', 120), ('imm11^', 0b1110), ('imm11^', 0b1110000000), ('imm^', VENTANA_46),
                     ('call^', (1, 4)), ('jz', 'NEXT'), ('imm11^', rW1), ('call', (7, 1)), ('abort', None)]
        D.poner_script(dsp, con_ramas(ins, [ENTRADA46], antes=antes)); n46 += 1
    print('  comandos: 4,6A (Whirlwind) = registros %d -> %d (ataque 0x%x), en %d despachos' % (rW1, rW2, w_atk, n46))
    # v140: 44K 15 cuadros más rápido (su animación dura 73, golpe 20-22) y pega con el pie derecho (h1 = 2: el pie de la
    # pierna 13-16, como las patadas derechas de Nightmare, con su h0 0x5040; antes h1 = 0, otra parte del cuerpo)
    Ct = struct.unpack_from('<I', D.d, 0x38)[0]
    hk = list(struct.unpack_from('<48h', D.d, Ct + 96 * K44_ATK))
    if hk[27] == 35:
        hk[27], hk[28] = 20, 22; hk[0], hk[1] = 0x5040, 2
        # v143: al pegar, lo lanza hacia atrás como el 66B de Nightmare (Grim Stride, ataque 0x17: reacción 494 y su
        # empuje h16-19); v142 probó 596 (es una reacción al cubrirse: el rival caía en el lugar)
        h17 = struct.unpack_from('<48h', D.d, Ct + 96 * 0x17)
        hk[36] = h17[36]; hk[16:20] = h17[16:20]
        hk[16] = 180          # v145: más lejos (el 0x17 tiene 120)
        struct.pack_into('<48h', D.d, Ct + 96 * K44_ATK, *hk); D._refresh()
        fm = lambda f: f if f < 8 else (int(round(8 + (f - 8) * 12 / 27)) if f <= 35 else f - 15)
        k44, _ = D.script(K44)
        D.poner_script(K44, con_ramas(cuadros_script(k44, fm), []))
        print('  comandos: 44K más rápido (golpe 20-22, pie derecho)')
    # v154: los de Mitsurugi
    if 'MIST_B' in mot:
        A0 = struct.unpack_from('<I', D.d, 0x30)[0]
        Ct = struct.unpack_from('<I', D.d, 0x38)[0]
        h6 = struct.unpack_from('<48h', D.d, Ct + 96 * struct.unpack_from('<H', D.d, A0 + 96 * B6 + 0x58)[0])
        lo6, hi6 = h6[27], h6[28]
        b6, _ = D.script(B6)
        # v156: los ataques de Mitsurugi para los golpes AT (Mist Thrust 2º: 0xaf, Autumn Requiem: 0xa8), con los cuadros
        # activos del 6B de Nightmare (24-31, donde quedó su golpe); el 6B (0xd / 0xe) con el empuje y la reacción del
        # 1er Mist Thrust (0xac): v155 lo mandaba lejos y el 2º no llegaba
        M = Datos(olnk.pack_parts(open(MITSU, 'rb').read())[0]); CtM = struct.unpack_from('<I', M.d, 0x38)[0]
        hM = lambda a: list(struct.unpack_from('<48h', M.d, CtM + 96 * a))
        for a6 in (0xd, 0xe):
            hh = list(struct.unpack_from('<48h', D.d, Ct + 96 * a6)); m_ = hM(0xac)
            hh[16:20] = m_[16:20]; hh[36] = m_[36]; hh[37] = m_[37]
            struct.pack_into('<48h', D.d, Ct + 96 * a6, *hh)
        D._refresh()
        nuevos_atk = {}
        for nm_, am in (('MB', 0xaf), ('AR', 0xa8)):
            hh = hM(am); hh[27], hh[28] = lo6, hi6
            nuevos_atk[nm_] = D.agregar_ataque(hh)
        A0 = struct.unpack_from('<I', D.d, 0x30)[0]; Ct = struct.unpack_from('<I', D.d, 0x38)[0]
        struct.pack_into('<H', D.d, A0 + 96 * rMB + 0x58, nuevos_atk['MB'])
        struct.pack_into('<H', D.d, A0 + 96 * rAR + 0x58, nuevos_atk['AR']); D._refresh()
        b6, _ = D.script(B6)
        # v157: sin el B,B de Nightmare (B en 11-14 -> 569) en los golpes AT: al apretar B de más se iba ahí y no agarraba
        b6 = list(b6); k569 = next(j for j, x in enumerate(b6) if x == ('imm11^', 569))
        kf = max(j for j in range(k569) if b6[j] == ('imm11^', 8) and b6[j + 3] == ('call^', (1, 3)))
        b6[kf + 1] = ('imm^', 200); b6[kf + 2] = ('imm^', 200)
        # Mist Thrust: 6B (1er golpe) -B-> rMB (2º golpe, AT) -conecta-> rMT (su agarre)
        D.poner_animacion(rMB, mot['MIST_B'])
        D.poner_script(rMB, con_ramas(b6, [bloque_at_nm(D, lo6, hi6 + 2, rMT)]))
        for rr in (B6, 288):
            sc_, _ = D.script(rr)
            D.poner_script(rr, con_ramas(sc_, [rama(B_BTN, 1, 34, rMB)]))
        D.poner_animacion(rMT, mot['MIST_T'])
        # v165: el script del agarre de Mitsurugi (registro 188): el de Nightmare (275) cierra con (3: 14, 3) y
        # (2001: 4102), hechos para su animación que termina mirando al otro lado; con la de Mitsurugi Soki terminaba
        # mirando hacia atrás y se volteaba de golpe
        Mx = Datos(olnk.pack_parts(open(MITSU, 'rb').read())[0])
        t_, _ = Mx.script(188); D.poner_script(rMT, con_ramas(con_agarre(t_, mot['MIST_R'], 8758), []))
        # Autumn Requiem: B+K de pie (antes la postura de Nightmare, 170) -> rAR (AT) -conecta-> rAT
        D.poner_animacion(rAR, mot['AR'])
        D.poner_script(rAR, con_ramas(b6, [bloque_at_nm(D, lo6, hi6 + 2, rAT)]))
        D.poner_animacion(rAT, mot['AR_T'])
        # v160: el script del agarre de Mitsurugi (su registro 187) tal cual: el de Nightmare (276) lo marcaba como agarre
        # que da vuelta al rival ((3: 14, 3), (20: 14, 2)): quedaba detrás de Soki
        Mx = Datos(olnk.pack_parts(open(MITSU, 'rb').read())[0]); t_, _ = Mx.script(187)
        D.poner_script(rAT, con_ramas(con_agarre(t_, mot['AR_R'], 8757), []))
        # v162: y los campos del registro de Mitsurugi (0x02-0x4f: entre ellos 0x34-0x3b, que en sus agarres son
        # distintos de los de Nightmare): con los de Nightmare, Soki y el rival quedaban cambiados de lado
        A0 = struct.unpack_from('<I', D.d, 0x30)[0]
        D.d[A0 + 96 * rAT + 2:A0 + 96 * rAT + 0x50] = Mx.rec(187)[2:0x50]
        # v163: el agarre como 0x1007 (el de Mist Thrust, que no cambia de lado) en vez de 0x1008: el 0x1008 de Nightmare
        # es su agarre que da vuelta al rival (su entrada en la tabla de agarres lo cambiaba de lado)
        struct.pack_into('<H', D.d, A0 + 96 * rAT + 0x58, 0x1007); D._refresh()
        # v155: Autumn Requiem en adelante + A+B (Nightmare no lo usaba: caía en su 6A); B+K vuelve a la postura
        dsp, _ = D.script(2020)
        AB6 = [('imm11^', 2), ('imm11^', 4104), ('call^', (1, 2)), ('jz', 'NEXT'),
               ('imm11^', 6), ('imm11^', 768), ('call^', (1, 2)), ('jz', 'NEXT'),
               ('imm11^', rAR), ('call', (7, 1)), ('abort', None)]
        D.poner_script(2020, con_ramas(dsp, [AB6], antes=[('imm11^', 1), ('imm11^', 16388), ('call^', (1, 2))]))
        # v157: Double Scythe: va en las animaciones 149 / 150 (306 -A-> 513 de Nightmare, soki_movs.py); rDS2 sin uso
        # Cold Stitch (2A+B, registro 434) entero: el script del registro 326 de Mitsurugi y su ataque 0x89
        M = Datos(olnk.pack_parts(open(MITSU, 'rb').read())[0])
        ms_, _ = M.script(326); D.poner_script(434, con_ramas(ms_, []))
        CtM = struct.unpack_from('<I', M.d, 0x38)[0]; Ct = struct.unpack_from('<I', D.d, 0x38)[0]
        a434 = struct.unpack_from('<H', D.d, A0 + 96 * 434 + 0x58)[0]
        D.d[Ct + 96 * a434:Ct + 96 * a434 + 96] = M.d[CtM + 96 * 0x89:CtM + 96 * 0x89 + 96]; D._refresh()
        print('  comandos: Mitsurugi: 6B,B = %d -> %d, 6A+B = %d -> %d' % (rMB, rMT, rAR, rAT))
    # v139: animaciones propias: 6A (285 / 286; la 343 queda para el 1er giro del Whirlwind, rW1) y la A en salto
    # adelante / atrás (373 / 376, tarde 382 / 385; el salto vertical, 370 / 379, sigue igual)
    for rr, k in ((285, '6A'), (286, '6A'), (373, '9A'), (376, '9A'), (382, '9A2'), (385, '9A2')):
        if k in mot: D.poner_animacion(rr, mot[k])
    print('  comandos: 6A = %s, A en salto 9/7 = %s / %s' % (mot.get('6A'), mot.get('9A'), mot.get('9A2')))
    parts[0] = bytes(D.d)
    print('  comandos: A,A,A = registro %d (animación %d), A,A,A,A = %d (%d)' % (rAAA, mot['AAA'], rAAAA, mot['AAAA']))
    return olnk.build_pack(parts, alignment=olnk.pack_alignment(pack))
