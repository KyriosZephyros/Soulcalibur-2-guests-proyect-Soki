"""Las 39 entradas del bloque de Soki (bloque 26 del archivo de invitados), sobre las de Nightmare (bloque 10)."""
import sys, os, struct
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests')
import olnk, soki_moveset as SM, retarget as RT, render_vmx as R
from xbe import XBE

NM = '/home/claude/sc2/nm/nightmare/bloque10_pieza%02d.bin'
OUT = '/home/claude/sc2/soki_block'


def piece(k):
    p = NM % k
    return open(p, 'rb').read() if os.path.exists(p) else None


def repack(pack, changes):
    parts = list(olnk.pack_parts(pack))
    for k, v in changes.items():
        parts[k] = v
    return olnk.build_pack(parts, alignment=olnk.pack_alignment(pack))


def profile(x):
    """GPRF de Soki: el registro de Nightmare con sus textos; la celda de Nightmare con ID 16 (los íconos los pone
    el parche según lo que haya en el archivo)."""
    rec = bytearray(x.read(0x19D438 + 0xf8 * 17, 0xf8))
    out = bytearray(0x10 + 0xf8)
    strings = {}

    def place(text):
        b = text.encode('cp932') if isinstance(text, str) else text
        if b not in strings:
            strings[b] = len(out); out.extend(b + b'\0')
        return strings[b]
    texts = {0x00: 'Soki', 0x04: '蒼鬼', 0x18: 'SOKI', 0x1c: '蒼鬼', 0x30: 'Lamentation', 0x34: 'ラメンテーション',
             0x48: 'Japan', 0x4c: '日本', 0x60: 'Unknown'}
    for at in range(0, 0x78, 4):
        struct.pack_into('<I', rec, at, place(texts[at]) if at in texts else 0)
    struct.pack_into('<h', rec, 0x86, 16)   # el personaje con que pelea (0x47C10): el suyo, no el de Nightmare
    name = place(b'SO$l2K$l2I')
    cell = bytearray(x.read(0x17A390 + 36 * 0x10, 36))   # la de Nightmare
    struct.pack_into('<h', cell, 0, 16)
    cell_at = len(out); out.extend(cell)
    out[0:0x10] = b'GPRF' + struct.pack('<III', 16, name, cell_at)
    out[0x10:0x10 + 0xf8] = rec
    out += bytes(-len(out) & 0xf)
    return bytes(out)


def build():
    os.makedirs(OUT, exist_ok=True)
    vmx = open('/home/claude/sc2/soki.vmx', 'rb').read()
    lam = open('/home/claude/sc2/lamentation.vmx', 'rb').read()
    ents = [None] * 39
    # armas (16-27): Lamentation con los sonidos y datos de cada arma de Nightmare
    for k in range(16, 28):
        ents[k] = repack(piece(k), {0: lam})
    # trajes (0-2, 8-10): el modelo de Soki y Lamentation como arma por defecto
    for k in (0, 1, 2, 8, 9, 10):
        p = piece(k)
        weapon = olnk.pack_parts(p)[13]
        ents[k] = repack(p, {0: vmx, 13: repack(weapon, {0: lam})})
    # movimientos (28, 29): los de Nightmare a la altura de Soki; el slash horizontal en la #191
    PAR, LOC, banks = RT.soki_data()
    J = R.vmx_joints(vmx)
    nm28 = piece(28)
    bank = olnk.pack_parts(nm28)[1]
    c = struct.unpack_from('<I', bank)[0]; offs = list(struct.unpack_from('<%dI' % c, bank, 8))
    ends = offs[1:] + [len(bank)]
    slash = SM.soki_motion('wp1000_06_080', bank[offs[191]:ends[191]], J, PAR, LOC, banks)
    ents[28] = SM.scale_pack(nm28, {191: slash})
    ents[29] = SM.scale_pack(piece(29))
    for k in range(30, 37):
        ents[k] = piece(k)
    ents[38] = profile(XBE('/home/claude/sc2/xbe/Default.xbe'))
    for k, e in enumerate(ents):
        if e is not None:
            open(os.path.join(OUT, 'e%02d.bin' % k), 'wb').write(e)
    return ents


if __name__ == '__main__':
    ents = build()
    print([(k, len(e)) for k, e in enumerate(ents) if e])
