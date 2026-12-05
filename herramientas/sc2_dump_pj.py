#!/usr/bin/env python3
"""Saca de tu guests-root.olk los movimientos (pieza 28 del bloque /4) de Mitsurugi (bloque 0) y Yoshimitsu
(bloque 9), para ver sus ataques y llevar algunos a Soki. Solo lee el archivo.
Uso: python sc2_dump_pj.py GUESTS.olk SALIDA.zip"""
import struct, sys, zipfile


def entries(f, base):
    f.seek(base); h = f.read(0x20)
    assert h[4:8] == b"olnk", "no es olnk"
    n, hdr = struct.unpack_from("<I", h, 0)[0], struct.unpack_from("<I", h, 0x10)[0]
    f.seek(base + 0x20); t = f.read(16 * n)
    return [(base + hdr + struct.unpack_from("<I", t, 16 * i)[0], struct.unpack_from("<I", t, 16 * i + 4)[0]) for i in range(n)]


src, out = sys.argv[1], sys.argv[2]
with open(src, "rb") as f, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    top = entries(f, 0)
    e4 = entries(f, top[4][0])
    for name, block in (("mitsurugi", 0), ("yoshimitsu", 9)):
        i = 46 + 39 * block + 28
        a, s = e4[i]
        f.seek(a); z.writestr("%s_pieza28.bin" % name, f.read(s))
        print(name, "bloque", block, "pieza 28:", s, "bytes")
print("Listo:", out)
