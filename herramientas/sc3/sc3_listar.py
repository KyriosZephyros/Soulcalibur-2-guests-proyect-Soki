#!/usr/bin/env python3
"""Lista lo que hay dentro del ROOT.OLK de SoulCalibur III (y de los .afs): carpetas, cantidad de archivos, tamaños
y las primeras letras de cada uno, para ubicar los escenarios y la música. Solo lee los archivos.
Uso: python sc3_listar.py "CARPETA_DE_SC3" sc3_lista.txt"""
import os, struct, sys


def olnk(f, base, size):
    f.seek(base); h = f.read(0x20)
    if len(h) < 0x20 or h[4:8] != b"olnk":
        return None
    n, hdr = struct.unpack_from("<I", h, 0)[0], struct.unpack_from("<I", h, 0x10)[0]
    if not 0 < n < 100000:
        return None
    f.seek(base + 0x20); t = f.read(16 * n)
    out = []
    for i in range(n):
        o, s = struct.unpack_from("<II", t, 16 * i)
        if s and base + hdr + o + s <= base + size:
            out.append((i, base + hdr + o, s))
    return out


def firma(f, a):
    f.seek(a); b = f.read(16)
    return "".join(chr(c) if 32 <= c < 127 else "." for c in b)


def recorrer(f, base, size, nivel, w, ruta):
    e = olnk(f, base, size)
    if e is None:
        return False
    w.write("%s%s: olnk con %d entradas (%d bytes)\n" % ("  " * nivel, ruta, len(e), size))
    for i, a, s in e:
        if nivel < 3 and recorrer(f, a, s, nivel + 1, w, "%s/%d" % (ruta, i)):
            continue
        w.write("%s%s/%d  %d bytes  [%s]\n" % ("  " * (nivel + 1), ruta, i, s, firma(f, a)))
    return True


def afs(f, w, nombre, size):
    f.seek(0); h = f.read(8)
    if h[:3] != b"AFS":
        w.write("%s: no es AFS\n" % nombre); return
    n = struct.unpack_from("<I", h, 4)[0]
    if not 0 < n < 200000 or 8 + 8 * n > size:
        f.seek(0); w.write("%s: cabecera AFS rara; inicio: %s\n" % (nombre, f.read(64).hex(" "))); return
    t = f.read(8 * n)
    w.write("%s: AFS con %d archivos (%d bytes)\n" % (nombre, n, size))
    # nombres (si los tiene): tabla al final de la lista
    f.seek(8 + 8 * n); no, ns = struct.unpack("<II", f.read(8))
    if no + ns > size: no = 0
    nombres = []
    if no and ns == 48 * n:
        f.seek(no); d = f.read(ns)
        nombres = [d[48 * i:48 * i + 32].split(b"\0")[0].decode("latin1") for i in range(n)]
    for i in range(n):
        o, s = struct.unpack_from("<II", t, 8 * i)
        w.write("  %s %d  %d bytes  %s  [%s]\n" % (nombre, i, s, nombres[i] if nombres else "", firma(f, o)))


carpeta, salida = sys.argv[1], sys.argv[2]
with open(salida, "w", encoding="utf-8") as w:
    for nombre in sorted(os.listdir(carpeta)):
        p = os.path.join(carpeta, nombre)
        if not os.path.isfile(p):
            continue
        size = os.path.getsize(p)
        with open(p, "rb") as f:
          try:
            if nombre.lower().endswith(".olk"):
                if not recorrer(f, 0, size, 0, w, nombre):
                    f.seek(0); w.write("%s: no es olnk; inicio: %s\n" % (nombre, f.read(64).hex(" ")))
            elif nombre.lower().endswith(".afs"):
                afs(f, w, nombre, size)
            else:
                w.write("%s  %d bytes  [%s]\n" % (nombre, size, firma(f, 0)))
          except Exception as ex:
            w.write("%s: error %r\n" % (nombre, ex))
print("Listo:", salida)
