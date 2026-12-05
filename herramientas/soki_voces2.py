"""Voces de Soki, v44: cada sonido en su función, según la pantalla Voice del Museo (78 voces) y la lista de frases
de Nightmare (presentación, victoria, combate, derrota), con las frases que eligió Kal.

Dónde está cada cosa (medido con el log del exe v42 y la v43):
  bancos 34/35/36 (bloque 30-36): presentaciones, victorias, especiales, derrota (voces 1-27 de la lista)
  bancos 30/31: frases durante el combate (C1-C21; 31 repite 30 en 3-6 y 17-27)
  paquetes de traje (e00-e02 y e08-e10, parte 12): banca 0 = gritos de ataque (0-19, 39-41) y de daño (20-38);
  banca 1 = gritos fuertes (0-23) y el K.O. (27)
Las frases se dejan más fuertes que los gritos (en la v41 los diálogos se oían bajos)."""
import os, struct, sys
import numpy as np
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests')
import sound, olnk, wave

JP = '/home/claude/sc2/voces_in/Soki voces/Japanese'
TV = '/home/claude/sc2/tvc/soki_tvc'
O = lambda n: os.path.join(JP, n + '.wav')
C = lambda n: os.path.join(JP, 'combat', n + '.wav')
T = lambda n: os.path.join(TV, '%s.wav' % n)
K = lambda n: os.path.join('/home/claude/sc2/voces_in/combat_kal', n + '.wav')

# ---- lo que eligió Kal ----
INTRO = [T('030'), T('031'), T('032'), T('037')]          # P1, P6, P5, P4 (y PE2 = 037)
WIN = [O('pl10b0'), T('036')]                              # V1, V4
DEFEAT = os.path.join('/home/claude/sc2/voces_in/combat_kal', 'soki_12-defeat.wav')                               # D1, D2
TIMEOUT = DEFEAT                                           # D3: también soki_12-defeat (Kal)                                      # D3 (por tiempo)
KO = '/home/claude/sc2/voces_in/KO_soki_kal_3s.wav'   # el K.O. que editó Kal, recortado a 3 s
KO_SECO = '/home/claude/sc2/voces_in/KO_D.wav'   # T010 recortado (sin el silencio del inicio), elegido por Kal
QUOTES = [T('049'), T('025'), T('050'), T('026'), T('045'), T('024'), T('046'), T('040'), K('051'), T('052')]   # C18 = 051 (Kal)
#          C2        C3        C4        C5        C6        C10       C13       C14       C18       C19
# el zip de Kal (combat.zip): los gritos de Onimusha y los de Tatsunoko vs. Capcom (pl21), por duración
# solo lo que trae el combat.zip actualizado de Kal (sin los gritos de Onimusha): los de Tatsunoko vs. Capcom
# lo que asignó Kal (combat.zip): leves, fuertes y daño
ATK = [K(n) for n in ('000', '004', '005', '006', '007')]
HARD = [K(n) for n in ('027', '047', '048', '008', '009')]
DMG = [K(n) for n in ('014', '015', '016', '017', '018', '019')]
MORE_QUOTES = [K(n) for n in ('021', '022', '027', '041', '042', '043', '064', '067', '070', '072', '084')]
cyc = lambda pool, i: pool[i % len(pool)]

# ---- bancos 34/35/36: voces 1-27 de la lista (índice del banco -> archivo) ----
B34 = {2: T('030'),                     # 1  P1 Offer your soul! (presentación)
       13: T('031'), 14: T('032'),      # 2  P2, 3 P3
       15: T('037'), 9: T('032'),       # 4  P4 (=037), 5 P5 (=032)
       11: T('031'), 12: T('030'),      # 6  P6 (=031), 7 P7
       0: O('pl10b0'), 1: T('036'),     # 8  V1 (=pl10b0), 9 V2
       6: O('pl10b0'), 4: T('036'),     # 10 V3, 11 V4 (=036)
       16: O('pl10b0'), 17: T('036'),   # 12 V5, 13 V6
       7: O('pl10cb'),                  # 14 V7 (=pl10cb, Kal)
       8: DMG[0]}                       # 15 (Anguish 1)
B35 = {25: DMG[1],                      # 16 (Anguish 2)
       27: T('036'), 0: O('pl10b0'),    # 17, 18 (victoria)
       1: T('036'), 2: T('035'),     # 19 V10, 20 V11 (=035, Kal)
       7: DEFEAT, 8: DEFEAT,            # 21, 22: suenan al perder (D1, D2)
       12: TIMEOUT,                     # 23 (D3, por tiempo)
       13: T('037'),                    # 24 PE2 contra Inferno (=037)
       9: T('030'),                     # 25 PE1 contra Raphael
       14: T('036'), 15: T('036'),   # 26 VE2, VE1 (=036, Kal)
       11: T('036'), 28: O('pl10b0'),   # otras victorias
       29: T('049')}                    # suena entre las frases de combate
for i in range(11):                     # 35[17-27] repite 34[0-10]; 35[3-6] repite 34[14-17]
    if i in B34: B35.setdefault(17 + i, B34[i])
for i in range(4):
    B35.setdefault(3 + i, B34[14 + i])
B36 = {0: INTRO[0], 1: INTRO[1], 2: WIN[0], 4: INTRO[3], 5: WIN[1]}   # frases largas (presentación / victoria)

# ---- bancos 30/31: frases de combate ----
# banco 30: frases de Nightmare en trozos (identificados por Kal); la frase de Soki va entera en el primer trozo
# y los trozos que siguen quedan en silencio
SIL = '/home/claude/sc2/voces_in/silencio.wav'
B30 = {0: T('031'), 1: SIL,                 # P6  There's | no turning back
       2: T('030'), 3: SIL,                 # P1  offer | your soul!
       4: T('032'), 5: SIL,                 # P11 Souls | are my strength!
       6: T('032'),                         # P5  Massacre
       7: WIN[0], 8: WIN[1],                # thirst.. / I thirst! (victoria)
       9: T('037'), 10: SIL, 11: SIL,       # P4  I will | show you | the greatest nightmare
       12: T('031'),                        # P10 Do you want to die that badly?
       13: T('037'),                        # P9  I will show you a nightmare.
       14: T('030'), 15: SIL,               # P3  Sword | give me strength!
       16: T('026'), 17: SIL}               # C5/V2 Souls | come unto me!
# banco 31: 3-6 y 17-27 copian el 30; el resto, identificado por Kal (frases en trozos y sonidos)
B31 = {}
for i in range(4): B31[3 + i] = B30[14 + i]
for i in range(11): B31[17 + i] = B30[i]
B31.update({0: WIN[0], 1: SIL, 2: SIL,      # V5  Blood.. | ..darkness.. | ..come unto me!
            7: WIN[1], 8: SIL,              # V15 I.. | ..still need more souls.
            9: SIL,                         # (respiración)
            10: KO,                         # (grito de agonía)
            12: O('pl10cb'), 13: SIL,            # V7  Hurry, | give me the next soul!
            14: DMG[0],                     # (quejido)
            15: SIL, 16: T('035'),            # V11 soon | I'll be restored!
            28: SIL, 29: SIL})              # (risita, risa): Soki no tiene
# banco 32: especiales en trozos
B32 = {0: T('037'), 1: SIL,                 # PE2 I've been waiting for this day.. | ..for too long!
       2: T('037'), 3: SIL,                 #     show me.. | your madness! (contra Inferno)
       4: T('036'), 5: SIL}                   # VE1 This will do. | pathetic fool.
# banco 33: el narrador hablando de Nightmare (Arcade): en silencio para Soki
B33 = {0: SIL, 1: SIL}

# ---- paquetes de traje, parte 12 ----
COS = {0: {i: (cyc(DMG, i) if 20 <= i <= 38 else cyc(ATK, i)) for i in range(43)},
       # banca 1: las frases de combate de Nightmare; cada una con la que eligió Kal (t1_05 sigue a t1_04: silencio)
       # (t1_03 = 049 para más variedad; el resto como lo eligió Kal)
       1: {0: K('047'), 1: K('009'), 2: K('027'), 3: K('049'), 4: K('052'), 5: SIL, 6: K('051'), 7: K('046'),
           8: K('024'), 9: K('044'), 10: K('040'), 11: K('041'), 12: K('027'), 13: K('052'), 14: K('048'),
           15: K('051'), 16: K('050'), 18: K('045'), 20: K('025'), 22: K('041'), 23: K('052'), 27: KO}}

PHRASES = set([KO_SECO, KO] + INTRO + WIN + QUOTES + [DEFEAT, TIMEOUT, KO, O('pl10c5'), O('pl10c7')])


def comprimir(a, rate, ratio=5.0):
    """Compresor suave (como el de las voces de SC2): baja las partes fuertes respecto de las suaves siguiendo la
    envolvente (~25 ms), sin tocar la forma de la onda; así se puede subir el volumen sin saturar."""
    k = max(1, int(rate * 0.025))
    env = np.sqrt(np.convolve(a * a, np.ones(k) / k, 'same')) + 1e-6
    thr = np.percentile(env[env > env.max() * 0.05], 20) if np.any(env > env.max() * 0.05) else env.max()
    g = np.where(env > thr, (env / thr) ** (1.0 / ratio - 1.0), 1.0)
    return a * np.convolve(g, np.ones(k) / k, 'same')


def limitar(a, rate, ceil=29000.0):
    """Limitador de picos sin distorsión: baja la ganancia un instante donde la onda pasaría del techo (ataque
    ~2 ms, salida ~60 ms), en vez de recortar o saturar la onda (tanh), que era lo que se oía "saturado"."""
    need = np.minimum(1.0, ceil / np.maximum(np.abs(a), 1e-9))
    w = max(1, int(rate * 0.002))
    from numpy.lib.stride_tricks import sliding_window_view as swv
    pad = np.concatenate([np.ones(w), need, np.ones(w)])
    g = swv(pad, 2 * w + 1).min(axis=1)                    # mira un poco antes y después
    rel = max(1, int(rate * 0.06))
    for i in range(1, len(g)):                             # suelta de a poco
        g[i] = min(g[i], g[i - 1] + 1.0 / rel)
    return np.clip(a * g, -32767, 32767)


def leer(path, rate):
    desde = hasta = None
    if isinstance(path, tuple): path, desde, hasta = path       # v167: un pedazo (segundos), desde la planilla
    w = wave.open(path)
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float)
    if w.getnchannels() == 2: a = a.reshape(-1, 2).mean(1)
    r = w.getframerate()
    if desde or hasta:
        a = a[int(float(desde or 0) * r):int(float(hasta) * r) if hasta else len(a)]
    if r != rate:
        n = int(round(len(a) * rate / r)); a = np.interp(np.arange(n) * r / rate, np.arange(len(a)), a)
    # al volumen de Nightmare: sus voces vienen muy comprimidas (RMS de la parte con voz ~13000-16000, casi en el
    # tope); se sube la de Soki a ~15000 y los picos se redondean (limitador suave) para que no se saturen
    act = a[np.abs(a) > 0.05 * max(1.0, np.abs(a).max())]
    rms = float(np.sqrt(np.mean(act ** 2))) if len(act) else 1.0
    if not np.abs(a).max(): return [0] * len(a)
    if path == KO:                           # el K.O. de Kal: más fuerte que las demás (es el grito final)
        act = a[np.abs(a) > 0.05 * np.abs(a).max()]; rms = float(np.sqrt(np.mean(act ** 2)))
        a = comprimir(a, rate); act = a[np.abs(a) > 0.05 * np.abs(a).max()]; rms = float(np.sqrt(np.mean(act ** 2)))
        a = limitar(a * (23000.0 / rms), rate, 30500.0)
        return [int(v) for v in np.clip(np.round(a), -32768, 32767)]
    a = comprimir(a, rate); act = a[np.abs(a) > 0.05 * max(1.0, np.abs(a).max())]
    rms = float(np.sqrt(np.mean(act ** 2))) if len(act) else 1.0
    a = limitar(a * (17500.0 / max(1.0, rms)), rate, 30500.0)
    return [int(v) for v in np.clip(np.round(a), -32768, 32767)]


def rebuild(cont, maps):
    """maps: {banca con cabecera (0, 1...): {índice: wav}}. Los sonidos de 1000/8000 Hz vacíos se dejan."""
    banks, = struct.unpack_from('<I', cont, 0x14)
    at = (0x18 + 16 * banks + 0x1f) & ~0x1f
    parts, table, hb = [], [], 0
    for k in range(banks):
        ho, hs, do, ds = struct.unpack_from('<4I', cont, 0x18 + 16 * k)
        header, data = bytearray(cont[ho:ho + hs]), cont[do:do + ds]
        if hs:
            mapa = maps.get(hb, {}); hb += 1
            count, = struct.unpack_from('<H', header, 8)
            sb = struct.unpack_from('<I', header, 0x18)[0]
            rates = [struct.unpack_from('<I', header, sb + 0x114 * i + 4)[0] for i in range(count)]
            comun = max(set(rates), key=rates.count)
            new, placed = bytearray(), {}
            for i in range(count):
                b = sb + 0x114 * i
                rate = rates[i]; off, size = struct.unpack_from('<II', header, b + 0x14)
                use = i in mapa and size > 200            # (los vacíos, de 36 bytes, siguen vacíos)
                if use and rate != comun:
                    rate = comun
                    struct.pack_into('<II', header, b + 4, rate, rate * 36 // 64)
                    struct.pack_into('<I', header, b + 0x28, rate)
                key = ('wav', mapa[i], rate, i) if use else ('old', off, size)
                if key not in placed:
                    # un silencio distinto al final de cada uno: así el log dice qué número suena
                    blob = sound.xbox_encode(leer(mapa[i], rate) + [0] * (64 * (i + 1))) if use else data[off:off + size]
                    placed[key] = (len(new), len(blob)); new += blob
                struct.pack_into('<II', header, b + 0x14, *placed[key])
            struct.pack_into('<I', header, 0x0c, len(new))
            data = bytes(new)
        h_at = at; at = (at + len(header) + 0x1f) & ~0x1f
        d_at = at; at = (at + len(data) + 0x1f) & ~0x1f
        table.append((h_at, len(header), d_at, len(data))); parts.append((h_at, bytes(header), d_at, data))
    out = bytearray(at)
    out[:0x18] = cont[:0x18]
    struct.pack_into('<I', out, 4, at)
    for k, row in enumerate(table): struct.pack_into('<4I', out, 0x18 + 16 * k, *row)
    for h_at, header, d_at, data in parts:
        out[h_at:h_at + len(header)] = header; out[d_at:d_at + len(data)] = data
    return bytes(out)


def aplicar_planilla(xlsx=None):
    """v167: lo elegido en la planilla (soki_voces_revision.xlsx) y las copias: cada sonido que Nightmare repite en
    otro banco lleva lo mismo que su original (antes 31[17-27] y 35[17-27] se copiaban corridos y mezclaban frases)."""
    import voces_excel as X
    M = {'b%d' % b: m for b, m in {30: B30, 31: B31, 32: B32, 33: B33, 34: B34, 35: B35, 36: B36}.items()}
    M.update({'traje_b%d' % k: m for k, m in COS.items()})
    def ref(k):
        b, i = k.rsplit('_', 1); return M[b], int(i)
    if xlsx:
        for k, v in X.leer_planilla(xlsx).items():
            m, i = ref(k); m[i] = v[0] if not (v[1] or v[2]) else v
    n = 0
    for c, o in X.duplicados().items():
        mc, ic = ref(c); mo, io = ref(o)
        if io in mo:
            if mc.get(ic) != mo[io]: n += 1
            mc[ic] = mo[io]
        elif ic in mc:
            del mc[ic]; n += 1
    print('copias corregidas:', n)


if __name__ == '__main__':
    aplicar_planilla(sys.argv[1] if len(sys.argv) > 1 else None)
    for s, m in {30: B30, 31: B31, 32: B32, 33: B33, 34: B34, 35: B35, 36: B36}.items():
        src = open('/home/claude/sc2/nm/nightmare/bloque10_pieza%02d.bin' % s, 'rb').read()
        open('/home/claude/sc2/soki_block/e%02d_voz.bin' % s, 'wb').write(rebuild(src, {0: m}))
    for e in (0, 1, 2, 8, 9, 10):
        pk = open('/tmp/v63/soki_datos/e%02d.bin' % e, 'rb').read()   # v167: los trajes del paquete actual (con sus texturas)
        parts = list(olnk.pack_parts(pk))
        parts[12] = rebuild(parts[12], COS)
        open('/home/claude/sc2/soki_block/e%02d_voz.bin' % e, 'wb').write(olnk.build_pack(parts, alignment=olnk.pack_alignment(pk)))
    print('ok')
