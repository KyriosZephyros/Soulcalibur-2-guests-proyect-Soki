#!/usr/bin/env python3
"""Busca en los .olk del juego los textos de la biografía (Museum > Character Profiles) y los guarda en un zip,
para poner la de Soki. Solo lee los archivos.
Uso: python sc2_buscar_bio.py SALIDA.zip ARCHIVO.olk [OTRO.olk ...]"""
import struct, sys, zipfile

CLAVES = (b"Siegfried", b"Soul Edge", b"Nightmare")


def entries(f, base):
    f.seek(base); h = f.read(0x20)
    if len(h) < 0x20 or h[4:8] != b"olnk":
        return None
    n, hdr = struct.unpack_from("<I", h, 0)[0], struct.unpack_from("<I", h, 0x10)[0]
    f.seek(base + 0x20); t = f.read(16 * n)
    return [(base + hdr + struct.unpack_from("<I", t, 16 * i)[0], struct.unpack_from("<I", t, 16 * i + 4)[0])
            for i in range(n)]


out = sys.argv[1]
informe = []
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for ruta in sys.argv[2:]:
        nombre = ruta.replace("\\", "/").split("/")[-1].replace(".olk", "")
        with open(ruta, "rb") as f:
            top = entries(f, 0)
            if not top:
                informe.append("%s: no es olnk" % ruta); continue
            for t, (a, s) in enumerate(top):
                sub = entries(f, a) if s else None
                if not sub:
                    continue
                for i, (b, n) in enumerate(sub):
                    if not n or n > 4_000_000:
                        continue
                    f.seek(b); d = f.read(n)
                    hits = {k.decode(): d.count(k) for k in CLAVES if k in d}
                    if "Siegfried" in hits or ("Nightmare" in hits and "Soul Edge" in hits):
                        z.writestr("%s_%d_%d.bin" % (nombre, t, i), d)
                        informe.append("%s /%d/%d  %d bytes  %s" % (nombre, t, i, n, hits))
                        print("encontrado:", nombre, "/%d/%d" % (t, i), n, "bytes", hits)
    z.writestr("informe.txt", "\n".join(informe) + "\n")
print("Listo:", out, "(%d entradas)" % (len(informe)))
