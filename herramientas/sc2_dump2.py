#!/usr/bin/env python3
"""Saca de tu guests-root.olk las piezas del menu (/2) que necesito para el slot de Soki. Solo lee.
Uso: python sc2_dump2.py GUESTS.olk SALIDA.zip"""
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
    e2 = entries(f, top[2][0]); e4 = entries(f, top[4][0])
    info = ["top %d" % len(top), "/2 %d" % len(e2), "/4 %d" % len(e4)]
    info += ["top[%d] %d %d" % (i, a, s) for i, (a, s) in enumerate(top)]
    info += ["/2/%d %d" % (i, s) for i, (a, s) in enumerate(e2)]
    info += ["/4/%d %d" % (i, s) for i, (a, s) in enumerate(e4)]
    z.writestr("info.txt", "\n".join(info))
    want = {5, 9, 10, 343, 344, 345, 346}
    for b in (57, 119, 151, 257, 395):
        want |= {b + 16, b + 17, b + 27, b + 29}
    for i in sorted(want):
        if i < len(e2) and e2[i][1]:
            f.seek(e2[i][0]); z.writestr("2_%03d.bin" % i, f.read(e2[i][1]))
    for i in (46 + 39 * 23 + 38, 46 + 39 * 24 + 38, 46 + 39 * 25 + 38):
        if i < len(e4) and e4[i][1]:
            f.seek(e4[i][0]); z.writestr("4_%04d.bin" % i, f.read(e4[i][1]))
print("Listo:", out)
