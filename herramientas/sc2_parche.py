#!/usr/bin/env python3
"""
Crea una COPIA de root.olk (o de guests-root.olk) con una pieza de personaje reemplazada.
No modifica tu ISO ni tus archivos originales.

Uso:
  python sc2_parche.py ORIGEN PIEZA.bin SALIDA.olk [bloque] [pieza]

  ORIGEN  tu ISO de SoulCalibur II (Xbox) o un .olk (por ejemplo guests-root.olk)
  PIEZA   el archivo .bin que te mando (por defecto reemplaza bloque 10 = Nightmare, pieza 28 = moveset)
"""
import os, shutil, struct, sys

SECTOR = 2048
MAGIC = b"MICROSOFT*XBOX*MEDIA"


def buscar_root_en_iso(f):
    for base in (0, 0x18300000, 0xFD90000, 0x2080000):
        f.seek(base + 32 * SECTOR)
        if f.read(20) == MAGIC:
            break
    else:
        return None
    f.seek(base + 32 * SECTOR + 20)
    sector, size = struct.unpack("<II", f.read(8))

    def dir_(sector, size):
        f.seek(base + sector * SECTOR); data = f.read(size); res = []
        def walk(off):
            if off * 4 + 14 > len(data): return
            l, r, st, fs, at, nl = struct.unpack_from("<HHIIBB", data, off * 4)
            if l == 0xFFFF and r == 0xFFFF: return
            name = data[off * 4 + 14: off * 4 + 14 + nl].decode("latin-1")
            if l: walk(l)
            res.append((name, st, fs, at))
            if r: walk(r)
        walk(0); return res

    for name, st, fs, at in dir_(sector, size):
        if name.lower() == "root.olk":
            return base + st * SECTOR, fs
    return None


def main():
    if len(sys.argv) < 4:
        print(__doc__); sys.exit(1)
    origen, pieza_path, salida = sys.argv[1], sys.argv[2], sys.argv[3]
    bloque = int(sys.argv[4]) if len(sys.argv) > 4 else 10
    pieza_n = int(sys.argv[5]) if len(sys.argv) > 5 else 28
    nueva = open(pieza_path, "rb").read()

    if os.path.abspath(origen) == os.path.abspath(salida):
        sys.exit("La salida debe ser un archivo distinto del origen.")

    with open(origen, "rb") as f:
        cab = f.read(8)
        if cab[4:8] == b"olnk":
            print("Copiando", origen, "->", salida)
            f.close(); shutil.copyfile(origen, salida)
        else:
            r = buscar_root_en_iso(f)
            if not r: sys.exit("No encontre root.olk en la ISO")
            off, size = r
            print(f"Extrayendo root.olk de la ISO ({size / 1048576:.0f} MB) -> {salida}")
            f.seek(off)
            with open(salida, "wb") as o:
                resto = size
                while resto:
                    b = f.read(min(resto, 16 << 20)); o.write(b); resto -= len(b)

    with open(salida, "r+b") as o:
        def u32(at):
            o.seek(at); return struct.unpack("<I", o.read(4))[0]
        assert u32(4) == struct.unpack("<I", b"olnk")[0], "no es un olnk"
        top_hdr = u32(0x10)
        off4 = top_hdr + u32(0x20 + 16 * 4)             # entrada /4
        cnt4, hdr4 = u32(off4), u32(off4 + 0x10)
        idx = 46 + 39 * bloque + pieza_n
        if idx >= cnt4: sys.exit("bloque/pieza fuera de rango")
        ent = off4 + 0x20 + 16 * idx
        e_off, e_size = u32(ent), u32(ent + 4)
        siguientes = [u32(off4 + 0x20 + 16 * k) for k in range(cnt4) if u32(off4 + 0x20 + 16 * k + 4)]
        mayores = [x for x in siguientes if x > e_off]
        espacio = (min(mayores) - e_off) if mayores else (e_size + 0x7ff) // 0x800 * 0x800
        print(f"Entrada /4/{idx}: tamano actual {e_size}, espacio {espacio}, nueva {len(nueva)}")
        if len(nueva) > espacio:
            sys.exit("La pieza nueva no cabe en el espacio original (avisame y lo resuelvo).")
        o.seek(off4 + hdr4 + e_off)
        o.write(nueva + b"\0" * (max(e_size, len(nueva)) - len(nueva)))
        o.seek(ent + 4); o.write(struct.pack("<I", len(nueva)))
    print("Listo:", salida)


if __name__ == "__main__":
    main()
