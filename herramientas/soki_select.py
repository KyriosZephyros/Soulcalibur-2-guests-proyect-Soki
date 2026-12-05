"""Las animaciones de Soki en el select: una copia de /4/1 (el moveset común del select) donde cada grupo de
personaje [espera, espera, transición, elegido] usa las de Soki: pl1000_04_016 al ponerle el cursor;
al elegirlo pl1200_03_000 y luego pl1200_03_001 en bucle. Va como la entrada 37 del bloque de Soki; el runtime pone su banco de
movimientos (la parte 1) en la ranura 2 del jugador que está en Soki (la que el select usa, 0x2NNN)."""
import sys, struct, math, numpy as np
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests'); sys.path.insert(0, '/home/claude/sc2/nm')
import olnk, sc2mot, sc2pose as SP, retarget as RT, render_vmx as R

HOVER, CHOOSE, CHOSEN = 'pl1000_04_016', 'pl1000_04_027', 'pl1000_04_017'   # al elegirlo: 027, luego quieto en 017
CHOSEN_FIJO = True   # la pose de elegido no se mueve (sin bucle): el primer cuadro de 017
FLAGS, MASK = 0x10080, 0x7ffffff
# el arma: su agarre de DoD (Lamentation en la mano derecha, en el marco de TE_R), como en la pelea


GRIP_DOD = np.array([-7.2, -1.9, -7.2]) * 0.01             # m: Lamentation (hueso 37) desde la mano 17 de DoD
WPN_DOD = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)


def motions(bank):
    c = struct.unpack_from('<I', bank)[0]
    offs = list(struct.unpack_from('<%dI' % c, bank, 8)); ends = offs[1:] + [len(bank)]
    return [bank[offs[i]:ends[i]] for i in range(c)]


def build_bank(ident, ms):
    c = len(ms)
    data = bytearray(struct.pack('<II', c, ident) + bytes(4 * c)); data += bytes(-len(data) & 7)
    offs = []
    for m in ms:
        offs.append(len(data)); data += m; data += bytes(-len(data) & 7)
    struct.pack_into('<%dI' % c, data, 8, *offs)
    return bytes(data)


def q_of(v):
    return SP.q_type2(v)


def slerp(a, b, t):
    d = float(np.dot(a, b))
    if d < 0: b, d = -b, -d
    if d > 0.9995:
        q = a + t * (b - a)
    else:
        th = math.acos(d); q = (math.sin((1 - t) * th) * a + math.sin(t * th) * b) / math.sin(th)
    return q / np.linalg.norm(q)


def blend(fa, fb, t):
    """Mezcla de dos cuadros (dict pista -> valores) de SC2."""
    out = {1: [int(round(x + (y - x) * t)) for x, y in zip(fa[1], fb[1])]}
    for i in range(2, 23):
        if SP.TYPES[i] == 6:
            d = ((fb[i][0] - fa[i][0] + 0x8000) % 0x10000) - 0x8000
            out[i] = [int(round(fa[i][0] + d * t))]
        else:
            out[i] = RT.rot_to_type2(SP.qmat(slerp(q_of(fa[i]), q_of(fb[i]), t)))
    for k in ('hR', 'hL', 'eR', 'eL'):      # manos y codos de DoD (posiciones): en línea recta
        if k in fa and k in fb: out[k] = fa[k] + (fb[k] - fa[k]) * t
    return out


def resample(chs, n):
    m = len(chs)
    if n == 1 or m == 1: return [chs[0]] * n
    out = []
    for f in range(n):
        x = f * (m - 1) / (n - 1); a = int(math.floor(x)); t = x - a
        out.append(chs[a] if t < 1e-6 or a + 1 >= m else blend(chs[a], chs[a + 1], t))
    return out


def wrap16(v):
    return ((int(v) + 0x8000) % 0x10000) - 0x8000


def STDJ(J):
    import soki_std
    return soki_std.std(J)


def encode(frames, J, x12):
    vals = []
    for ch in frames:
        import soki_pelea as P                    # manos y arma como en la pelea (como las dibuja el juego)
        ch = P.armado(J, ch, select=True)   # el select dibuja el antebrazo con el largo estándar
        t23, t24, t25, t26 = ch[23], ch[24], ch[25], ch[26]
        v = list(ch[1])
        for i in range(2, 23): v += [wrap16(x) for x in ch[i]]
        v += t23 + t24 + t25 + t26
        vals.append(v)
    return sc2mot.encode(vals, len(frames), FLAGS, MASK, 0, x12)


def build(common_pack):
    PAR, LOC, banks = RT.soki_data()
    dd = open('/home/claude/re/zip/soki/pl1200.ldt', 'rb').read()   # la variante de Soki (mismo esqueleto)
    for i, t, b in RT.D['link_entries'](dd):
        b = RT.D['cpk'](b)
        if RT.D['es_banco'](b):
            for idx, v in RT.D['leer_banco'](b).items(): banks[f'pl1200_{i:02d}_{idx:03d}'] = v
    J = R.vmx_joints(open('/home/claude/sc2/soki.vmx', 'rb').read())
    def dod(name):
        fr, tr = banks[name]
        chs = RT.retarget(PAR, LOC, tr, fr, J, escala_altura=1.0)
        for ch in chs:
            ch[1] = [0, ch[1][1], 0, 0]     # en su sitio: el select pone la escena
        return chs
    hover, choose = dod(HOVER), dod(CHOOSE)
    chosen = dod(CHOSEN) if CHOSEN else [choose[-1]] * 30       # sin espera propia: quieto en el final de CHOOSE
    # cierra los ciclos: los últimos cuadros vuelven al primero
    def loop(chs, k=8):
        chs = list(chs); k = min(k, len(chs) // 3)
        for j in range(k):
            t = (j + 1) / (k + 1)
            chs[len(chs) - k + j] = blend(chs[len(chs) - k + j], chs[0], t)
        return chs
    hover, chosen = loop(hover), loop(chosen, 5)
    if CHOSEN_FIJO: chosen = [chosen[0]] * len(chosen)
    # el elegir termina donde empieza la espera de elegido
    k = 8
    for j in range(k):
        t = (j + 1) / (k + 1)
        choose[len(choose) - k + j] = blend(choose[len(choose) - k + j], chosen[0], t)
    def cycles(chs, nf):
        # un bucle llenando nf cuadros con vueltas enteras (a su velocidad, ajustada a lo más un poco)
        n = max(1, round(nf / len(chs)))
        return resample(chs * n + [chs[0]], nf + 1)[:nf]
    parts = list(olnk.pack_parts(common_pack))
    moves, bank = bytearray(parts[0]), parts[1]
    ms = motions(bank); ident = struct.unpack_from('<I', bank, 4)[0]
    x12 = sc2mot.header(ms[0x11])['x12']
    n = struct.unpack_from('<H', moves, 0x2a)[0]; at = struct.unpack_from('<I', moves, 0x30)[0]
    rec = lambda i: struct.unpack_from('<H', moves, at + 96 * i)[0]
    done = {}
    for g in range(14, n, 4):
        a, b, c = rec(g) & 0xfff, rec(g + 2) & 0xfff, rec(g + 3) & 0xfff
        for k, kind in ((a, 'hover'), (b, 'trans'), (c, 'chosen')):
            nf = sc2mot.header(ms[k])['frames']
            if kind == 'hover': fr = cycles(hover, nf)
            elif kind == 'chosen': fr = cycles(chosen, nf)
            else: fr = resample(choose, nf)
            key = (kind, nf)
            if key not in done: done[key] = encode(fr, J, x12)
            ms[k] = done[key]
    # el guion del registro 0 elige el grupo por el ID del personaje (... 8b 00 11 89 00 <ID> a5 01 02 28 ...):
    # 16 no tiene caso; en esta copia (solo de Soki) los casos de Nightmare (17) pasan a ser suyos
    # (hay 3 comparaciones con 17: todas pasan a 16, así Soki hace en el guion lo mismo que Nightmare)
    # (son 7: el elegir grupo y los guiones de su grupo, que vuelven al registro 0 si el personaje no es el suyo)
    case = bytes.fromhex('8b0011890011a50102')     # f1(17 = el personaje, 17)
    k = moves.find(case); hits = 0
    while k >= 0:
        moves[k + 5] = 0x10; hits += 1; k = moves.find(case, k + 1)
    assert hits == 7, hits
    parts[0] = bytes(moves)
    parts[1] = build_bank(ident, ms)
    return olnk.build_pack(parts, alignment=olnk.pack_alignment(common_pack))


if __name__ == '__main__':
    src = open('/home/claude/sc2/comunes/4_1.bin', 'rb').read()
    out = build(src)
    open('/home/claude/sc2/soki_block/e37.bin', 'wb').write(out)
    print('e37', len(out), 'original', len(src))
