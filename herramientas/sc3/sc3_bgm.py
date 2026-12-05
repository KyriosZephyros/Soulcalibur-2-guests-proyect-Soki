import struct, sys, os, wave, math
afs, carpeta = sys.argv[1], sys.argv[2]
segs = float(sys.argv[3]) if len(sys.argv) > 3 else 45
os.makedirs(carpeta, exist_ok=True)
def adx_wav(d, ruta):
    if d[0:2] != b"\x80\x00": return "no es ADX"
    off = struct.unpack(">H", d[2:4])[0] + 4
    tipo, bs, bits, ch = d[4], d[5], d[6], d[7]
    rate, total = struct.unpack(">II", d[8:16]); hp = struct.unpack(">H", d[16:18])[0]
    if tipo not in (3, 4) or bits != 4: return "tipo %d" % tipo
    if d[0x13] & 8: return "cifrado"
    a = math.sqrt(2) - math.cos(2 * math.pi * hp / rate); b = math.sqrt(2) - 1
    c = (a - math.sqrt((a + b) * (a - b))) / b
    k1, k2 = int(c * 8192), int(c * c * -4096)
    n = min(total, int(segs * rate)); spb = (bs - 2) * 2
    h1 = [0] * ch; h2 = [0] * ch; out = bytearray(); p = off; hecho = 0
    while hecho < n and p + bs * ch <= len(d):
        bloques = []
        for c_ in range(ch):
            blk = d[p:p + bs]; p += bs
            esc = struct.unpack(">H", blk[:2])[0] & 0x1fff
            s1, s2, m = h1[c_], h2[c_], []
            for byte in blk[2:]:
                for nib in (byte >> 4, byte & 15):
                    if nib > 7: nib -= 16
                    v = nib * esc + ((k1 * s1 + k2 * s2) >> 12)
                    v = -32768 if v < -32768 else 32767 if v > 32767 else v
                    m.append(v); s2, s1 = s1, v
            h1[c_], h2[c_] = s1, s2; bloques.append(m)
        for i in range(min(spb, n - hecho)):
            for c_ in range(ch): out += struct.pack("<h", bloques[c_][i])
        hecho += spb
    w = wave.open(ruta, "wb"); w.setnchannels(ch); w.setsampwidth(2); w.setframerate(rate); w.writeframes(out); w.close()
    return "ok"
with open(afs, "rb") as f:
    h = f.read(8); n = struct.unpack_from("<I", h, 4)[0]; t = f.read(8 * n)
    f.seek(8 + 8 * n); no, ns = struct.unpack("<II", f.read(8)); f.seek(no); nm = f.read(ns)
    for i in range(n):
        nombre = nm[48 * i:48 * i + 32].split(b"\0")[0].decode("latin1")
        if "stg" not in nombre: continue
        o, s = struct.unpack_from("<II", t, 8 * i); f.seek(o); d = f.read(s)
        base = os.path.join(carpeta, os.path.basename(nombre)[:-4])
        open(base + ".adx", "wb").write(d)
        print(nombre, adx_wav(d, base + ".wav"), flush=True)
print("Listo:", carpeta)
