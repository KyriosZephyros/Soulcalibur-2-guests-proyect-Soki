#!/usr/bin/env python3
"""
Extrae lo necesario de la ISO de SoulCalibur II (Xbox) sin extraer el disco completo.
Solo lee tu ISO; lo que escribe queda en la carpeta de salida que indiques.

Uso:
  python sc2_iso.py JUEGO.iso archivos            -> lista los archivos del disco
  python sc2_iso.py JUEGO.iso xbe     SALIDA       -> extrae Default.xbe
  python sc2_iso.py JUEGO.iso bloques              -> tamanos de los bloques de personaje de root.olk (/4)
  python sc2_iso.py JUEGO.iso bloque N SALIDA      -> extrae las 39 piezas del bloque de personaje N
"""
import os, struct, sys

MAGIC = b"MICROSOFT*XBOX*MEDIA"
SECTOR = 2048


class XIso:
    def __init__(self, path):
        self.f = open(path, "rb")
        self.base = None
        for base in (0, 0x18300000, 0xFD90000, 0x2080000):
            self.f.seek(base + 32 * SECTOR)
            if self.f.read(20) == MAGIC:
                self.base = base; break
        if self.base is None:
            raise SystemExit("No encontre el sistema de archivos de Xbox (XDVDFS) en la ISO")
        self.f.seek(self.base + 32 * SECTOR + 20)
        self.root_sector, self.root_size = struct.unpack("<II", self.f.read(8))

    def read(self, offset, size):
        self.f.seek(offset); return self.f.read(size)

    def _dir(self, sector, size, prefix=""):
        data = self.read(self.base + sector * SECTOR, size)
        files = []
        def walk(off):
            if off * 4 + 14 > len(data): return
            left, right, start, fsize, attr, nlen = struct.unpack_from("<HHIIBB", data, off * 4)
            if left == 0xFFFF and right == 0xFFFF: return
            name = data[off * 4 + 14: off * 4 + 14 + nlen].decode("latin-1")
            if left: walk(left)
            full = prefix + name
            if attr & 0x10:
                if fsize: files.extend(self._dir(start, fsize, full + "/"))
            else:
                files.append((full, start, fsize))
            if right: walk(right)
        walk(0)
        return files

    def files(self):
        return self._dir(self.root_sector, self.root_size)

    def find(self, name):
        for full, start, size in self.files():
            if full.lower() == name.lower():
                return self.base + start * SECTOR, size
        raise SystemExit(f"No encontre {name} en la ISO")


class Olnk:
    def __init__(self, iso, offset):
        self.iso, self.off = iso, offset
        h = iso.read(offset, 0x20)
        if h[4:8] != b"olnk": raise SystemExit("root.olk no tiene el formato esperado")
        self.count = struct.unpack_from("<I", h, 0)[0]
        self.header = struct.unpack_from("<I", h, 0x10)[0]
        self.table = iso.read(offset + 0x20, 16 * self.count)

    def entry(self, i):
        o, s = struct.unpack_from("<II", self.table, 16 * i)
        return self.off + self.header + o, s

    def child(self, i):
        o, s = self.entry(i)
        return Olnk(self.iso, o)


def main():
    if len(sys.argv) < 3: print(__doc__); sys.exit(1)
    iso = XIso(sys.argv[1]); cmd = sys.argv[2]
    if cmd == "archivos":
        for full, start, size in iso.files(): print(f"{size:12}  {full}")
    elif cmd == "xbe":
        out = sys.argv[3]; os.makedirs(out, exist_ok=True)
        o, s = iso.find("default.xbe")
        open(os.path.join(out, "Default.xbe"), "wb").write(iso.read(o, s))
        print("Default.xbe extraido:", s, "bytes")
    elif cmd in ("bloques", "bloque"):
        o, s = iso.find("root.olk")
        chars = Olnk(iso, o).child(4)
        print("root.olk /4 tiene", chars.count, "entradas")
        if cmd == "bloques":
            k = 0
            while 46 + 39 * k + 38 < chars.count:
                sizes = [chars.entry(46 + 39 * k + j)[1] for j in range(39)]
                print(f"bloque {k:2}: total {sum(sizes)/1048576:6.2f} MB  modelo traje0 {sizes[0]:8}  moveset {sizes[28]:8}")
                k += 1
        else:
            n = int(sys.argv[3]); out = sys.argv[4]; os.makedirs(out, exist_ok=True)
            for j in range(39):
                eo, es = chars.entry(46 + 39 * n + j)
                if es: open(os.path.join(out, f"bloque{n:02d}_pieza{j:02d}.bin"), "wb").write(iso.read(eo, es))
            print("bloque", n, "extraido en", out)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
