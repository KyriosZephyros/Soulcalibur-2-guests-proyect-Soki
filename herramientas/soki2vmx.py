"""Soki (Onimusha: Dawn of Dreams, pl1000) como modelo VMX de SoulCalibur II (Xbox).

Esqueleto: los 148 joints de Nightmare; los 21 del cuerpo con las proporciones de Soki (exactas respecto del
retarget: Gs[j] = Gd[MAP[j]] @ RY90 @ Grest[j]). Malla: toda con skin sobre esos 21 joints.
"""
import math, struct, sys
import numpy as np
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests')
sys.path.insert(0, '/home/claude/sc2/nm')
import retarget as RT
from sk import model as nm_model, joints as nm_joints
import vmp2vmx as V
import textures

D = RT.D
S = 0.01  # cm -> m

_src = open('/home/claude/re/importar_soki_dod.py').read()
_mesh = _src.split("# ---------------------- malla y texturas --------------------")[1].split("def leer_texturas")[0]
exec(_mesh.replace("np.", "np."), D)   # leer_partes, triangulos


def oim_rgba(d):
    """[(w, h, rows RGBA 0-255)] de un banco OIM3 (PSMT8 / PSMT4)."""
    nimg, npal = d[11], d[12]
    ents = [struct.unpack_from("<IIBBBBI", d, 16 + 16 * i) for i in range(nimg + npal)]
    imgs, pals = ents[:nimg], ents[nimg:]
    out = []
    for k, (off, sz, lw, lh, psm, _, idx) in enumerate(imgs):
        w, h = 1 << lw, 1 << lh
        po = pals[min(k, len(pals) - 1)][0]
        pal = [tuple(d[po + 4 * i: po + 4 * i + 4]) if po + 4 * i + 4 <= len(d) else (0, 0, 0, 0) for i in range(256)]
        for i in range(0, 256, 32):
            pal[i + 8:i + 16], pal[i + 16:i + 24] = pal[i + 16:i + 24], pal[i + 8:i + 16]
        pal = [(r, g, b, min(255, a * 2)) for r, g, b, a in pal]
        if psm == 0x13:
            idxs = d[off:off + w * h]
        elif psm == 0x14:
            idxs = bytearray()
            for c in d[off:off + w * h // 2]:
                idxs += bytes((c & 15, c >> 4))
        else:
            out.append(None); continue
        out.append((w, h, [[pal[idxs[y * w + x]] for x in range(w)] for y in range(h)]))
    return out


def soki_source():
    d = open('/home/claude/re/zip/soki/pl1000.ldt', 'rb').read()
    ents = [(i, t, D['cpk'](b)) for i, t, b in D['link_entries'](d)]
    mdl = next(b for i, t, b in ents if (t & 0xff) == 0x85)
    tex = next(b for i, t, b in ents if (t & 0xff) == 0x84)
    PAR, LOC = D['leer_esqueleto'](mdl)
    return PAR, LOC, D['leer_partes'](mdl, (18,)), oim_rgba(tex)


def rest_positions(PAR, LOC):
    W = {}
    for b in range(len(PAR)):
        W[b] = np.array(LOC[b]) if PAR[b] == 255 else W[PAR[b]] + LOC[b]
    return W


def dod_to_sc2_bone(PAR):
    inv = {v: k for k, v in RT.MAP.items() if k != 0}   # (MUNE1 y KOSHI comparten la cadera; MUNE1 <- 9)
    inv[9] = 0; inv[0] = 12
    out = {}
    for b in range(len(PAR)):
        c = b
        while c not in inv and c != 255:
            c = PAR[c]
        out[b] = inv.get(c, 12)
    return out


def build(nm_vmx_path='/home/claude/sc2/nm/nightmare/bloque10_pieza00.bin', spec=0.15):
    PAR, LOC, groups, images = soki_source()
    Pd = rest_positions(PAR, LOC)
    m = nm_model(nm_vmx_path)
    J = nm_joints(m)
    Grest = RT.sc2_rest(J)
    C = {j: RT.RY90 @ Grest[j] for j in range(21)}          # marco del joint con Soki en su reposo DoD

    # dónde cae cada joint SC2 en el espacio de Soki (cm): las raíces en la cadera
    A = {j: (Pd[0] if J[j]['parent'] == 255 else Pd[RT.MAP[j]]) for j in range(21)}
    new_t = {}
    for j in range(21):
        p = J[j]['parent']
        new_t[j] = np.zeros(3) if p == 255 else C[p].T @ (A[j] - A[p]) * S

    joints_raw = [bytearray(j['raw']) for j in J]
    for j in range(21):
        struct.pack_into("<3f", joints_raw[j], 0x10, *new_t[j])

    bone_of = dod_to_sc2_bone(PAR)

    # vértices con skin (posición local ponderada, como el Xbox los guarda)
    def influences(pos, nrm, bw):
        acc = {}
        for b, w in bw:
            j = bone_of[b]
            acc[j] = acc.get(j, 0.0) + w
        out = []
        for j, w in sorted(acc.items(), key=lambda kv: -kv[1]):
            if w < 1e-4:
                continue
            l = C[j].T @ (np.array(pos) - A[j]) * S
            n = C[j].T @ np.array(nrm)
            out.append(Influence(j, float(w), tuple(float(x) * w for x in l), tuple(float(x) * w for x in n)))
        tot = sum(i.weight for i in out)
        return tuple(Influence(i.bone, i.weight / tot, tuple(x / tot for x in i.position),
                               tuple(x / tot for x in i.normal)) for i in out)

    # materiales: uno por textura usada
    used = sorted({g['tex'] for g in groups})
    mat_of = {t: k for k, t in enumerate(used)}
    imgs = []
    for t in used:
        w, h, rows = images[t] if t < len(images) and images[t] else (8, 8, [[(255, 255, 255, 255)] * 8] * 8)
        alphas = [px[3] for row in rows for px in row]
        tested = any(a < 255 for a in alphas)
        imgs.append((w, h, rows, tested))

    meshes = {}
    for g in groups:
        tris = D['triangulos'](g)
        if not tris:
            continue
        verts = []
        for k in range(g['nv']):
            (b0, b1), (w, _) = g['bon'][k], g['wt'][k]
            bw = [(b0 // 4, 1.0)] if b1 == 0 else [(b0 // 4, w / 255.0), (b1 // 4, 1.0 - w / 255.0)]
            verts.append(Vtx(influences(g['pos'][k], g['nrm'][k], bw), 0xFFFFFFFF, tuple(g['uv'][k])))
        lst = meshes.setdefault(mat_of[g['tex']], [])
        back = [Vtx(tuple(Influence(i.bone, i.weight, i.position, tuple(-x for x in i.normal)) for i in v.skin),
                    v.colour, v.uv) for v in verts]
        for a, b, c in tris:
            lst.append([verts[a], verts[b], verts[c]])
            lst.append([back[a], back[c], back[b]])   # la otra cara (Onimusha dibuja las dos)
    return dict(joints=joints_raw, nm=m, meshes=meshes, images=imgs, spec=spec, new_t=new_t, A=A, C=C,
                Pd=Pd, PAR=PAR)


class Influence:
    __slots__ = ('bone', 'weight', 'position', 'normal')

    def __init__(self, bone, weight, position, normal):
        self.bone, self.weight, self.position, self.normal = bone, weight, position, normal

    def key(self):
        return (self.bone, round(self.weight, 6), tuple(round(x, 6) for x in self.position),
                tuple(round(x, 6) for x in self.normal))


class Vtx:
    __slots__ = ('skin', 'colour', 'uv')

    def __init__(self, skin, colour, uv):
        self.skin, self.colour, self.uv = skin, colour, uv

    def key(self):
        return (tuple(i.key() for i in self.skin), self.colour, tuple(round(x, 6) for x in self.uv))


def write_vmx(src):
    nm = src['nm']
    joints = src['joints']
    meshes = sorted(src['meshes'].items())
    out = V._Out()
    nmesh = len(meshes)
    out.put(b"VMX." + bytes((4, 0x10, 13, 0, 0, 1))
            + struct.pack("<7H", 1, nmesh, 0, 0, len(joints), len(meshes), 1) + bytes(0x4c - 0x18))
    records = [out.put(bytes(0x28)) for _ in meshes]
    out.u32(0x2c, records[0]); out.u32(0x30, len(out.data)); out.u32(0x34, len(out.data))

    stages = bytearray()
    for _ in meshes:
        stages += struct.pack("<HH2f", 1, 0x24, 1.0, 1.0) + bytes(0x18)
    stages += b"\xff" * 4
    stage_x = out.put(bytes(stages))
    out.u32(0x20, stage_x)
    skin_x = out.put(bytes(0x1c))
    work_x = out.put(bytes(8))
    out.u32(0x28, work_x)
    out.u32(0x38, skin_x)

    out.align(0x10)
    node_x = len(out.data)
    out.data += bytes(16) + struct.pack("<16f", 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) + bytes(0x190 - 0x50)
    out.u32(0x24, node_x)

    material_x = len(out.data)
    sp = src['spec']
    for k, _ in enumerate(meshes):
        out.data += struct.pack("<8I12f", 0x08000002, 0, 0, 0, 0, stage_x + 0x24 * k, 0, 0,
                                0, 0, 0, 0, 1, 1, 1, 1, sp, sp, sp, 20.0)
    out.u32(0x1c, material_x)

    # el stream compartido
    keyed = {}
    for _, tris in meshes:
        for t in tris:
            for v in t:
                k = v.key()
                if k not in keyed:
                    keyed[k] = v
    order = sorted(keyed, key=lambda k: (min(len(k[0]), 4), len(k[0])))
    index = {k: n for n, k in enumerate(order)}
    assert len(order) < 65536, len(order)
    counts = [sum(1 for k in order if min(len(k[0]), 4) == n) for n in (1, 2, 3, 4)]
    colour_x = out.put(b"".join(struct.pack("<I2f", keyed[k].colour, *keyed[k].uv) for k in order), 0x10)
    pose = V._bind(joints)
    stream = bytearray()
    for k in order:
        p, n = V._skinned_point(keyed[k], pose)
        ln = math.sqrt(sum(a * a for a in n)) or 1.0
        stream += struct.pack("<8f", *p, 1.0, *(a / ln for a in n), 1.0)
    stream += bytes(4 * 32)
    stream_x = out.put(bytes(stream), 0x10)
    stream2_x = out.put(bytes(stream), 0x10)
    infl = bytearray()
    for v, k in enumerate(order):
        skin = keyed[k].skin
        for e, inf in enumerate(skin):
            bone = inf.bone
            if e == len(skin) - 1 and len(skin) >= 4:
                following = len(order[v + 1][0]) if v + 1 < len(order) else len(skin)
                bone |= (following - len(skin)) << 8
            infl += struct.pack("<4f3fI", *inf.position, inf.weight, *inf.normal, bone)
    infl += b"\xff" * 16 + bytes(16)
    infl += bytes(3 * 4 * 32)
    infl_x = out.put(bytes(infl), 0x10)
    out.data[skin_x:skin_x + 0x1c] = struct.pack("<4I3I", *counts, infl_x, stream_x, stream2_x)

    for r, (mat, tris) in enumerate(meshes):
        strips = [(1, [index[v.key()] for v in t]) for t in tris]
        seq = V._join(strips)
        idx_x = out.put(struct.pack("<%dH" % len(seq), *seq), 0x10)
        out.data[records[r]:records[r] + 0x28] = struct.pack("<10I", 4, len(seq), node_x, material_x + 0x50 * r,
                                                             idx_x, colour_x, stream_x, stream2_x, 0, 0)

    # joints, texturas, sello y nombres (de Nightmare)
    out.align(0x10)
    joint_x = len(out.data)
    for j in joints:
        out.data += j
    out.u32(0x40, joint_x)
    bank_x = out.put(V.texture_bank(src['images']), 0x400)
    out.u32(0x18, bank_x)
    for k, _ in enumerate(meshes):
        out.u32(material_x + 0x50 * k + 8, bank_x + 0x14 + 0x24 * k)
    stamp_at = struct.unpack_from("<I", nm, 0x48)[0]
    names_at = struct.unpack_from("<I", nm, 0x44)[0]
    stamp_x = out.put(nm[stamp_at:stamp_at + 0x28], 0x10)
    out.u32(0x48, stamp_x)
    names_end = len(nm)
    names_x = out.put(nm[names_at:names_end], 4)
    out.u32(0x44, names_x)
    for i, j in enumerate(joints):
        p = struct.unpack_from("<I", j, 0x2c)[0]
        out.u32(joint_x + 0x40 * i + 0x2c, names_x + (p - names_at) if p else 0)
    out.u32(work_x + 4, material_x)
    out.align(0x80)
    return bytes(out.data)


if __name__ == "__main__":
    import pickle, time
    t0 = time.time()
    src = build()
    print("mallas", {k: len(v) for k, v in src['meshes'].items()}, "texturas", [(w, h, t) for w, h, _, t in src['images']])
    data = write_vmx(src)
    open('/home/claude/sc2/soki.vmx', 'wb').write(data)
    print(len(data), "bytes", round(time.time() - t0, 1), "s")


# ---------------- arma: Lamentation (wp1000) ----------------
WPN = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)   # DoD (x ancho, y grosor, z hoja) -> SC2 (X hoja)


def lamentation_source():
    d = open('/home/claude/re/zip/soki/wp1000.ldt', 'rb').read()
    ents = [(i, t, D['cpk'](b)) for i, t, b in D['link_entries'](d)]
    mod = next(b for i, t, b in ents if (t & 0xffff) == 0x0485)
    tex = next(b for i, t, b in ents if (t & 0xffff) == 0x0484)
    return D['leer_partes'](mod), oim_rgba(tex)


def write_weapon_vmx(template, groups, images, spec=0.3):
    """VMX de arma rígida (un joint BUKI_1, un nodo) con la estructura del arma `template` de Nightmare."""
    tj = struct.unpack_from("<I", template, 0x40)[0]
    joint = template[tj:tj + 0x40]
    used = sorted({g['tex'] for g in groups})
    mat_of = {t: k for k, t in enumerate(used)}
    imgs = []
    for t in used:
        w, h, rows = images[t]
        imgs.append((w, h, rows, any(px[3] < 255 for r in rows for px in r)))
    meshes = {}
    for g in groups:
        tris = D['triangulos'](g)
        vs = []
        for k in range(g['nv']):
            p = WPN @ np.array(g['pos'][k]) * S
            n = WPN @ np.array(g['nrm'][k])
            vs.append((tuple(float(x) for x in p), tuple(float(x) for x in n), 0xFFFFFFFF, tuple(g['uv'][k])))
        bk = [(p, tuple(-x for x in n), col, uv) for p, n, col, uv in vs]
        for a, b, c in tris:
            meshes.setdefault(mat_of[g['tex']], []).append((vs[a], vs[b], vs[c]))
            meshes[mat_of[g['tex']]].append((bk[a], bk[c], bk[b]))
    meshes = sorted(meshes.items())

    out = V._Out()
    out.put(b"VMX." + bytes((4, 0x10, 13, 0, 0, 2))
            + struct.pack("<7H", 1, len(meshes), 0, 0, 1, len(meshes), 0) + bytes(0x4c - 0x18))
    records = [out.put(bytes(0x28)) for _ in meshes]
    out.u32(0x2c, records[0]); out.u32(0x30, len(out.data)); out.u32(0x34, len(out.data))
    stages = bytearray()
    for _ in meshes:
        stages += struct.pack("<HH2f", 1, 0x24, 1.0, 1.0) + bytes(0x18)
    stages += b"\xff" * 4
    stage_x = out.put(bytes(stages)); out.u32(0x20, stage_x)
    work_x = out.put(bytes(8)); out.u32(0x28, work_x)
    out.u32(0x38, len(out.data))
    out.align(0x10)
    node_x = len(out.data)
    out.data += bytes((2, 0)) + bytes(14) + struct.pack("<16f", 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) \
        + bytes(0x190 - 0x50)
    out.u32(0x24, node_x)
    material_x = len(out.data)
    for k, _ in enumerate(meshes):
        out.data += struct.pack("<8I12f", 0x08000002, 0, 0, 0, 0, stage_x + 0x24 * k, 0, 0,
                                0, 0, 0, 0, 1, 1, 1, 1, spec, spec, spec, 20.0)
    out.u32(0x1c, material_x)
    for r, (mat, tris) in enumerate(meshes):
        local, buf, strips = {}, bytearray(), []
        for t in tris:
            ids = []
            for v in t:
                if v not in local:
                    local[v] = len(local)
                    buf += struct.pack("<6fI2f", *v[0], *v[1], v[2], *v[3]) + bytes(4)
                ids.append(local[v])
            strips.append((1, ids))
        buf_x = out.put(bytes(buf), 0x10)
        pts = np.array([v[0] for v in local])
        centre = pts.mean(0); radius = float(np.max(np.linalg.norm(pts - centre, axis=1)))
        bounds_x = out.put(struct.pack("<4f", *centre, radius), 0x10)
        seq = V._join(strips)
        idx_x = out.put(struct.pack("<%dH" % len(seq), *seq), 0x10)
        out.data[records[r]:records[r] + 0x28] = struct.pack("<10I", 0, len(seq), node_x, material_x + 0x50 * r,
                                                             idx_x, buf_x, 0, 0, 0, bounds_x)
    out.align(0x10)
    joint_x = len(out.data); out.data += joint; out.u32(0x40, joint_x)
    bank_x = out.put(V.texture_bank(imgs), 0x400); out.u32(0x18, bank_x)
    for k, _ in enumerate(meshes):
        out.u32(material_x + 0x50 * k + 8, bank_x + 0x14 + 0x24 * k)
    st = struct.unpack_from("<I", template, 0x48)[0]; na = struct.unpack_from("<I", template, 0x44)[0]
    stamp_x = out.put(template[st:st + 0x28], 0x10); out.u32(0x48, stamp_x)
    names_x = out.put(b"BUKI_1\x00" + bytes(1), 4); out.u32(0x44, names_x)
    out.u32(joint_x + 0x2c, names_x)
    out.u32(work_x + 4, material_x)
    out.align(0x80)
    return bytes(out.data)
