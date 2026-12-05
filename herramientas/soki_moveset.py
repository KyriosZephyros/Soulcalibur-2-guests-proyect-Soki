"""Moveset de Soki: el de Nightmare con la altura de la raíz a la escala de Soki, y las animaciones de Soki que haya."""
import sys, struct
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests')
import olnk, sc2mot

ROOT_Y = 0.971


def scale_bank(bank, replace=None, scale=ROOT_Y):
    replace = replace or {}
    c, ident = struct.unpack_from('<II', bank, 0)
    offs = list(struct.unpack_from('<%dI' % c, bank, 8))
    ends = offs[1:] + [len(bank)]
    out = []
    for m in range(c):
        raw = bank[offs[m]:ends[m]]
        if m in replace:
            out.append(replace[m]); continue
        h, fr = sc2mot.decode(raw)
        if not (h['mask'] >> 1 & 1):
            out.append(raw); continue
        nst = sc2mot.stored_frames(h)
        fr = [list(v) for v in fr[:nst]]
        for v in fr:
            v[1] = int(round(v[1] * scale))
        enc = sc2mot.encode(fr, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])
        out.append(enc)
    head = 8 + 4 * c
    head = (head + 7) & ~7
    data = bytearray(struct.pack('<II', c, ident) + bytes(4 * c))
    data += bytes(head - len(data))
    new_offs = []
    for m in out:
        new_offs.append(len(data)); data += m; data += bytes(-len(data) & 7)
    struct.pack_into('<%dI' % c, data, 8, *new_offs)
    return bytes(data)


def scale_pack(pack, replace=None):
    parts = olnk.pack_parts(pack)
    parts = list(parts)
    parts[1] = scale_bank(parts[1], replace)
    return olnk.build_pack(parts, alignment=olnk.pack_alignment(pack))


if __name__ == '__main__':
    b = olnk.pack_parts(open('nm/nightmare/bloque10_pieza28.bin', 'rb').read())[1]
    c = struct.unpack_from('<I', b)[0]; offs = struct.unpack_from('<%dI' % c, b, 8)
    print('first offset', offs[0], 'header', 8 + 4 * c)
    nb = scale_bank(b, scale=1.0)
    print('identity rebuild equal:', nb == b, len(nb), len(b))


def soki_motion(name, base_raw, J, PAR, LOC, banks, frame_map=None):
    """Una animación de Soki (DoD) en el formato de SC2 para su esqueleto `J`, con las pistas de arma (23-26) y la
    cabecera de la animación `base_raw` de Nightmare a la que reemplaza."""
    import retarget as RT, sc2pose as SP
    h, nf = sc2mot.decode(base_raw)
    nst = sc2mot.stored_frames(h)
    frames, tracks = banks[name]
    chs = RT.retarget(PAR, LOC, tracks, frames, J, escala_altura=1.0)
    out = []
    for f in range(nst):
        src = chs[min(frames - 1, int(round(f * (frames - 1) / max(1, nst - 1))))] if frame_map is None else chs[frame_map(f)]
        base = SP.tracks(h, nf[f])
        vals = []
        for i, t in enumerate(SP.TYPES):
            if not (h['mask'] >> i & 1):
                continue
            if i == 1:
                vals += list(src[1])
            elif 2 <= i <= 22:
                vals += list(src[i])
            else:
                vals += list(base[i])
        out.append(vals)
    return sc2mot.encode(out, h['frames'], h['flags'], h['mask'], h['x10'], h['x12'])
