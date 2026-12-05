import struct, sys, zipfile
def entries(f, base):
    f.seek(base); h = f.read(0x20)
    if h[4:8] != b"olnk": return None
    n, hdr = struct.unpack_from("<I", h, 0)[0], struct.unpack_from("<I", h, 0x10)[0]
    f.seek(base + 0x20); t = f.read(16 * n)
    return [(base + hdr + struct.unpack_from("<I", t, 16 * i)[0], struct.unpack_from("<I", t, 16 * i + 4)[0]) for i in range(n)]
def rango(s):
    a, _, b = s.partition("-"); return range(int(a), int(b or a) + 1)
olk, salida, pedidos = sys.argv[1], sys.argv[2], sys.argv[3:]
with open(olk, "rb") as f, zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
    top = entries(f, 0)
    for p in pedidos:
        g, r = p.strip("/").split("/")
        e = entries(f, top[int(g)][0])
        for i in rango(r):
            if i < len(e) and e[i][1]:
                f.seek(e[i][0]); z.writestr("%s_%d.bin" % (g, i), f.read(e[i][1]))
        print("listo", p)
print("Listo:", salida)
