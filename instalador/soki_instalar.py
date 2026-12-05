#!/usr/bin/env python3
"""Agrega a Soki (bloque 26) a tu archivo de invitados de SoulCalibur II Recomp.

  python soki_instalar.py            (usa %APPDATA%\\Soulcalibur II\\guest\\guests-root.olk)
  python soki_instalar.py --quitar   (vuelve al archivo sin Soki)
  python soki_instalar.py --usar trajes,armas   (prueba: solo esas partes de Soki; el resto, las de Nightmare)
      partes: trajes, armas, movs, sonidos (por defecto todas)

Guarda tu archivo actual como guests-root.SINSOKI.olk y escribe uno nuevo con Soki: el original no se toca.
Los datos de Soki se agregan al final del archivo; las tablas de /4 (personajes) y /2 (menús) apuntan a ellos.
"""
import hashlib, os, shutil, struct, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, "soki_datos")
SOKI_ID, NIGHTMARE_ID = 16, 17
BLOQUE, BLOQUE_NM = 26, 10
POR_ID = (57, 119, 151, 257, 395)   # entradas de /2 por personaje (perfil, voces, arte del select, retrato, poses)


def carpeta_guest():
    return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Soulcalibur II", "guest")


class Olk:
    def __init__(self, f, base):
        self.f, self.base = f, base
        f.seek(base); h = f.read(0x20)
        if h[4:8] != b"olnk":
            raise SystemExit("no es un contenedor olnk en %#x" % base)
        self.count, = struct.unpack_from("<I", h, 0)
        self.header, self.size = struct.unpack_from("<II", h, 0x10)
        f.seek(base + 0x20); self.table = bytearray(f.read(16 * self.count))

    def entry(self, i):
        return struct.unpack_from("<IIII", self.table, 16 * i)

    def data_at(self):
        return self.base + self.header


def u32(f, at, v=None):
    f.seek(at)
    if v is None:
        return struct.unpack("<I", f.read(4))[0]
    f.write(struct.pack("<I", v))


def sin_soki(ruta):
    """True si el archivo de invitados no tiene a Soki (/4 termina en el bloque 25)."""
    with open(ruta, "rb") as f:
        top = Olk(f, 0)
        return Olk(f, top.data_at() + top.entry(4)[0]).count == 46 + 39 * BLOQUE


def instalar(ruta):
    respaldo = ruta.replace("guests-root.olk", "guests-root.SINSOKI.olk")
    if sin_soki(ruta):
        # un archivo de invitados limpio (recién construido por el launcher, p. ej. tras actualizar el juego):
        # pasa a ser el respaldo, en lugar del respaldo viejo
        print("Archivo de invitados sin Soki: lo guardo como respaldo nuevo:", respaldo)
        shutil.copyfile(ruta, respaldo)
    elif not os.path.exists(respaldo):
        raise SystemExit("tu archivo ya tiene a Soki y no hay respaldo: reconstruye los invitados en el launcher")
    print("Copiando el respaldo a", ruta, "(un momento)...")
    shutil.copyfile(respaldo, ruta)
    entradas = {}
    for k in range(39):
        p = os.path.join(DATOS, "e%02d.bin" % k)
        if os.path.exists(p):
            entradas[k] = open(p, "rb").read()
    if 38 not in entradas or 28 not in entradas:
        raise SystemExit("faltan archivos en soki_datos")
    with open(ruta, "r+b") as f:
        top = Olk(f, 0)
        c4 = Olk(f, top.data_at() + top.entry(4)[0])
        c2 = Olk(f, top.data_at() + top.entry(2)[0])
        primero = 46 + 39 * BLOQUE
        if c4.count != primero:
            raise SystemExit("/4 tiene %d entradas (esperaba %d): ¿ya tiene a Soki o es otro archivo?" % (c4.count, primero))
        nuevo = primero + 39
        if 0x20 + 16 * nuevo > c4.header:
            raise SystemExit("no cabe la tabla de /4 (avísame)")
        # los datos de Soki al final del archivo (0x800), cada contenido una vez
        f.seek(0, 2); fin = f.tell()
        hechos, filas = {}, []
        grupos = {"trajes": (0, 1, 2, 8, 9, 10), "armas": tuple(range(16, 28)), "movs": (28, 29),
                  "sonidos": tuple(range(30, 37))}
        nm0 = 46 + 39 * BLOQUE_NM
        for k in range(39):
            e = entradas.get(k)
            propio = k in (37, 38) or any(k in grupos.get(g, ()) for g in USAR)   # 37: el select con sus animaciones
            if e and not propio:   # la fila de Nightmare, tal cual
                off, size, _, _ = c4.entry(nm0 + k)
                filas.append((off, size)); continue
            if not e:
                filas.append((0, 0)); continue
            h = hashlib.sha1(e).digest()
            if h not in hechos:
                fin = (fin + 0x7ff) & ~0x7ff
                f.seek(fin); f.write(e); hechos[h] = fin; fin += len(e)
            filas.append((hechos[h] - c4.data_at(), len(e)))
        fin = (fin + 0x7ff) & ~0x7ff
        f.seek(fin - 1); f.write(b"\0")
        # la tabla de /4: 39 filas nuevas, con los tiempos del bloque de Nightmare
        for k, (off, size) in enumerate(filas):
            tiempo = c4.entry(nm0 + k)[2]
            f.seek(c4.base + 0x20 + 16 * (primero + k)); f.write(struct.pack("<IIII", off, size, tiempo, 0))
        u32(f, c4.base, nuevo)
        u32(f, c4.base + 0x14, fin - c4.data_at())
        # íconos de Soki, si vienen (entradas /2 completas que reemplazan a las del disco)
        menus = sorted(int(n[5:-4]) for n in os.listdir(DATOS) if n.startswith("menu_") and n.endswith(".bin"))
        for i in menus:
            p = os.path.join(DATOS, "menu_%d.bin" % i)
            if i >= c2.count: continue
            e = open(p, "rb").read()
            fin = (fin + 0x7ff) & ~0x7ff
            f.seek(fin); f.write(e)
            tiempo = c2.entry(i)[2]
            f.seek(c2.base + 0x20 + 16 * i); f.write(struct.pack("<IIII", fin - c2.data_at(), len(e), tiempo, 0))
            print("  menú /2/%d: %d bytes" % (i, len(e)))
            fin += len(e)
        fin = (fin + 0x7ff) & ~0x7ff
        f.seek(fin - 1); f.write(b"\0")
        u32(f, c2.base + 0x14, max(c2.size, fin - c2.data_at()))
        # el nivel de arriba: /2 y /4 llegan hasta el final
        for i, c in ((2, c2), (4, c4)):
            off, size, tiempo, _ = top.entry(i)
            f.seek(0x20 + 16 * i); f.write(struct.pack("<IIII", off, fin - c.base, tiempo, 0))
        u32(f, 0x14, max(top.size, fin - top.data_at()))
    print("  e28 (movimientos): %d bytes" % len(entradas[28]))
    print("Listo (v168): Soki agregado en", ruta)


def quitar(ruta):
    respaldo = ruta.replace("guests-root.olk", "guests-root.SINSOKI.olk")
    if not os.path.exists(respaldo):
        raise SystemExit("no hay respaldo (guests-root.SINSOKI.olk): nada que quitar")
    os.remove(ruta); os.rename(respaldo, ruta)
    print("Listo: volviste al archivo sin Soki")


USAR = ("trajes", "armas", "movs", "sonidos")

if __name__ == "__main__":
    if "--usar" in sys.argv:
        i = sys.argv.index("--usar"); USAR = tuple(sys.argv[i + 1].split(",")); del sys.argv[i:i + 2]
        print("Partes de Soki:", ", ".join(USAR) or "ninguna (clon de Nightmare)")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ruta = args[0] if args else os.path.join(carpeta_guest(), "guests-root.olk")
    if not os.path.exists(ruta):
        raise SystemExit("no encuentro " + ruta)
    (quitar if "--quitar" in sys.argv else instalar)(ruta)
