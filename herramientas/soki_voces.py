"""Voces de Soki (japonés): los contenedores de sonido 30-36 del bloque de Soki (copias de los de Nightmare) con sus
sonidos de voz cambiados por los de Soki. Cada sonido conserva su registro (parámetros de reproducción) y su
frecuencia: el WAV de Soki se lleva a esa frecuencia, se normaliza y se codifica en Xbox ADPCM. La sub-banca sin
cabecera ('lpb', sincronía de labios) queda como está.

Las dos series (30-32 y 34-36) son los dos idiomas del juego: las dos llevan la voz japonesa de Soki, así suena igual
con cualquier idioma elegido. Qué evento usa cada sonido aún es una suposición (por duración y por las copias entre
bancas); el exe registra qué sonido suena y con él se corrige el mapa."""
import os, struct, sys, wave
import numpy as np
sys.path.insert(0, '/home/claude/sc2/repo/tools/guests')
import sound

JP = '/home/claude/sc2/voces_in/Soki voces/Japanese'
C = lambda n: os.path.join(JP, 'combat', n)
L1, L2, L3 = C('soki_00normalhit1.wav'), C('soki_01normalhit2.wav'), C('soki_02normalhit3.wav')
M4, M5 = C('soki_03normal-attack4.wav'), C('soki_04normalhit5.wav')
H3, H2, H1 = C('soki_05hardhit3.wav'), C('soki_06hardhit2.wav'), C('soki_11-hardhit.wav')
D1, D2, D3 = C('soki_07Damage.wav'), C('soki_08-Damge2.wav'), C('soki_13-damage.wav')
KO, SC, DEF, DOD = C('soki_09K.O.wav'), C('soki_10soulcharge.wav'), C('soki_12-defeat.wav'), C('soki_14_dodge-or_parry.wav')
F = lambda n: os.path.join(JP, n + '.wav')

# banca 2 (gritos de ataque): por la duración del de Nightmare, los cortos -> golpes leves, los largos -> fuertes
ATAQUE = {0: M4, 1: H2, 2: M5, 3: L2, 4: M4, 5: H1, 6: M5, 7: L1, 8: L3, 9: H3, 10: L2, 11: L1, 12: H1,
          13: H2, 14: L3, 15: H3, 16: M5, 17: L1}
# banca 3: 3-6 y 17-27 son copias de la banca 2 (14-17 y 0-10); el resto, reacciones
REACCION = {0: D1, 1: D2, 2: DOD, 7: D3, 12: D1, 16: SC, 28: D2, 29: KO,
            # los sonidos largos (2-3 s en una de las dos series) son frases (presentación, victoria, burlas): las de
            # Soki, no gritos de combate
            8: F('pl10c8'), 9: F('pl10c9'), 10: F('pl10cb'), 11: F('pl10cc'), 13: F('pl10b0'), 14: F('pl10c5'),
            15: F('pl10c7')}
for i, j in zip(range(3, 7), range(14, 18)): REACCION[i] = ATAQUE[j]
for i, j in zip(range(17, 28), range(0, 11)): REACCION[i] = ATAQUE[j]
# banca 4: frases (presentación, victoria...)
FRASES = {0: F('pl1062'), 1: F('pl1000'), 2: F('pl100e'), 3: F('pl10ce'), 4: F('pl1011'), 5: F('pl1058')}
LARGAS = {0: F('pl10c5'), 1: F('pl10c7')}
MAPA = {30: ATAQUE, 31: REACCION, 32: FRASES, 33: LARGAS, 34: ATAQUE, 35: REACCION, 36: FRASES}


def leer(path, rate):
    w = wave.open(path)
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float)
    if w.getnchannels() == 2: a = a.reshape(-1, 2).mean(1)
    r = w.getframerate()
    if r != rate:
        n = int(round(len(a) * rate / r)); x = np.arange(n) * r / rate
        a = np.interp(x, np.arange(len(a)), a)
    a = a / max(1.0, np.abs(a).max()) * 20000.0             # como los de Nightmare (picos de 15000-22000)
    a = np.concatenate([a, np.zeros(int(rate * 0.05))])      # un respiro al final
    return [int(v) for v in np.clip(np.round(a), -32768, 32767)]


def rebuild(cont, mapa):
    banks, = struct.unpack_from('<I', cont, 0x14)
    at = (0x18 + 16 * banks + 0x1f) & ~0x1f
    parts, table = [], []
    for k in range(banks):
        ho, hs, do, ds = struct.unpack_from('<4I', cont, 0x18 + 16 * k)
        header, data = bytearray(cont[ho:ho + hs]), cont[do:do + ds]
        if hs:
            count, = struct.unpack_from('<H', header, 8)
            sa, za, sb, zb = struct.unpack_from('<4I', header, 0x10)
            new, placed = bytearray(), {}
            rates = [struct.unpack_from('<I', header, sb + 0x114 * i + 4)[0] for i in range(count)]
            comun = max(set(rates), key=rates.count)
            for i in range(count):
                b = sb + 0x114 * i
                rate, = struct.unpack_from('<I', header, b + 4)
                if i in mapa and rate != comun:    # un sonido vacío (8 kHz): con voz, a la frecuencia de su banca
                    rate = comun
                    struct.pack_into('<II', header, b + 4, rate, rate * 36 // 64)
                    struct.pack_into('<I', header, b + 0x28, rate)
                off, size = struct.unpack_from('<II', header, b + 0x14)
                # cada sonido con sus propios datos (un poco de silencio distinto al final): así el log del exe dice
                # exactamente qué número de sonido suena (si no, los que comparten WAV no se distinguen)
                key = ('wav', mapa[i], rate, i) if i in mapa else ('old', off, size)
                if key not in placed:
                    blob = sound.xbox_encode(leer(mapa[i], rate) + [0] * (64 * (i + 1))) if i in mapa else data[off:off + size]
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


if __name__ == '__main__':
    for s, mapa in MAPA.items():
        src = open('/home/claude/sc2/nm/nightmare/bloque10_pieza%02d.bin' % s, 'rb').read()
        out = rebuild(src, mapa)
        open('/home/claude/sc2/soki_block/e%02d_voz.bin' % s, 'wb').write(out)
        print(s, len(src), '->', len(out))
