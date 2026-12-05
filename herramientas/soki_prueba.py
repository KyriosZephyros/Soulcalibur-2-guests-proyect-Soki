#!/usr/bin/env python3
"""Copia guests-root.olk / root.olk (o ISO) y pone el slash de Soki en la animacion #191 de Nightmare.
Uso: python soki_prueba.py ORIGEN SALIDA.olk"""
import base64, os, shutil, struct, sys, zlib

MOT = 191
DATOS = """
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
"""

SECTOR = 2048
def buscar_root_en_iso(f):
    for base in (0, 0x18300000, 0xFD90000, 0x2080000):
        f.seek(base + 32 * SECTOR)
        if f.read(20) == b"MICROSOFT*XBOX*MEDIA": break
    else: return None
    f.seek(base + 32 * SECTOR + 20); sector, size = struct.unpack("<II", f.read(8))
    f.seek(base + sector * SECTOR); data = f.read(size); res = []
    def walk(off):
        if off * 4 + 14 > len(data): return
        l, r, st, fs, at, nl = struct.unpack_from("<HHIIBB", data, off * 4)
        if l == 0xFFFF and r == 0xFFFF: return
        if l: walk(l)
        res.append((data[off*4+14:off*4+14+nl].decode("latin-1"), st, fs))
        if r: walk(r)
    walk(0)
    for name, st, fs in res:
        if name.lower() == "root.olk": return base + st * SECTOR, fs
    return None

def partes(p):
    c = struct.unpack_from("<I", p, 0)[0]
    o = struct.unpack_from("<%dI" % (c + 1), p, 4)
    return [p[a:b] for a, b in zip(o, o[1:])], o[0]

def armar(parts, al):
    c = len(parts); at = (4 + 4 * (c + 1) + al - 1) // al * al
    offs, body = [], bytearray()
    for x in parts:
        offs.append(at + len(body)); body += x; body += bytes(-len(body) % al)
    offs.append(at + len(body))
    h = bytearray(at); struct.pack_into("<I%dI" % (c + 1), h, 0, c, *offs)
    return bytes(h + body)

def nueva_pieza(vieja):
    mot = zlib.decompress(base64.b64decode("".join(DATOS.split())))
    parts, al = partes(vieja)
    bk = parts[1]; c = struct.unpack_from("<I", bk, 0)[0]
    if c != 508: sys.exit("Esa pieza no es el moveset de Nightmare (no toque nada importante, avisame).")
    of = list(struct.unpack_from("<%dI" % c, bk, 8))
    fin = of[MOT + 1] if MOT + 1 < c else len(bk)
    d = len(mot) - (fin - of[MOT])
    of2 = of[:MOT + 1] + [x + d for x in of[MOT + 1:]]
    parts[1] = bk[:8] + struct.pack("<%dI" % c, *of2) + bk[8 + 4 * c:of[MOT]] + mot + bk[fin:]
    return armar(parts, al)

def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    origen, salida = sys.argv[1], sys.argv[2]
    if os.path.abspath(origen) == os.path.abspath(salida): sys.exit("La salida debe ser distinta del origen.")
    with open(origen, "rb") as f:
        if f.read(8)[4:8] == b"olnk":
            f.close(); print("Copiando", origen, "->", salida); shutil.copyfile(origen, salida)
        else:
            r = buscar_root_en_iso(f)
            if not r: sys.exit("No encontre root.olk en la ISO")
            off, size = r; print("Extrayendo root.olk de la ISO ->", salida); f.seek(off)
            with open(salida, "wb") as o:
                while size:
                    b = f.read(min(size, 16 << 20)); o.write(b); size -= len(b)
    with open(salida, "r+b") as o:
        def u32(at): o.seek(at); return struct.unpack("<I", o.read(4))[0]
        off4 = u32(0x10) + u32(0x20 + 16 * 4); cnt4, hdr4 = u32(off4), u32(off4 + 0x10)
        idx = 46 + 39 * 10 + 28; ent = off4 + 0x20 + 16 * idx
        e_off, e_size = u32(ent), u32(ent + 4)
        o.seek(off4 + hdr4 + e_off); vieja = o.read(e_size)
        nueva = nueva_pieza(vieja)
        otros = [u32(off4 + 0x20 + 16 * k) for k in range(cnt4) if u32(off4 + 0x24 + 16 * k)]
        mayores = [x for x in otros if x > e_off]
        espacio = (min(mayores) - e_off) if mayores else (e_size + 0x7ff) // 0x800 * 0x800
        print("Entrada /4/%d: tamano actual %d, espacio %d, nueva %d" % (idx, e_size, espacio, len(nueva)))
        if len(nueva) > espacio: sys.exit("No cabe (avisame).")
        o.seek(off4 + hdr4 + e_off); o.write(nueva + b"\0" * max(0, e_size - len(nueva)))
        o.seek(ent + 4); o.write(struct.pack("<I", len(nueva)))
    print("Listo:", salida)

if __name__ == "__main__": main()
