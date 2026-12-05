# Importador de esqueleto y animaciones de Soki - Onimusha: Dawn of Dreams (PS2)
# Blender 4.2+  |  Pestana Scripting -> Open -> Run Script
#
# Lee directamente los .ldt extraidos de IMAGE.AFS:
#   pl1000.ldt  -> esqueleto + animaciones generales de Soki
#   wp1000.ldt  -> Lamentation (animaciones propias del arma)
# Crea un armature "Soki_DoD" y una Action por animacion (IK del juego ya resuelto).

import bpy, struct, os, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion

# ======================= CONFIGURACION =======================
CARPETA     = r"A:\onimusha dod\soki"      # carpeta con los .ldt
PERSONAJE   = "pl1000.ldt"
ARMAS       = ["wp1000.ldt"]               # Lamentation. Agrega mas si quieres
EULER       = "zyx"                        # orden de rotacion del juego (verificado contra capturas)
ROOT_MOTION = True                         # False = animaciones en el sitio
FPS         = 60
CARA_ONI    = False                        # True = cara de la transformacion Oni (pieza 18)
# =============================================================

NOMBRES = ["root", "thigh_R", "shin_R", "foot_R", "toe_R", "thigh_L", "shin_L", "foot_L", "toe_L",
           "spine", "spine1", "chest", "head",
           "clavicle_R", "upperarm_R", "forearm_R", "forearm_twist_R", "hand_R",
           "clavicle_L", "upperarm_L", "forearm_L", "forearm_twist_L", "hand_L",
           "sode_R", "sode_L", "kusazuri_R", "kusazuri_R_tip", "kusazuri_L", "kusazuri_L_tip",
           "back_cloth_0", "back_cloth_1", "back_cloth_2", "back_cloth_3", "back_cloth_4", "back_cloth_5",
           "back_cloth_6", "extra_36", "weapon_attach"]

# ---------------------- contenedores ------------------------
def lzss(src, outsize):
    N, F, TH = 4096, 18, 2
    buf = bytearray(N); r = N - F
    out = bytearray(); p = 0; flags = 0; ls = len(src)
    while len(out) < outsize and p < ls:
        flags >>= 1
        if not flags & 0x100:
            flags = src[p] | 0xff00; p += 1
        if flags & 1:
            c = src[p]; p += 1; out.append(c); buf[r] = c; r = (r + 1) & 0xfff
        else:
            if p + 1 >= ls: break
            i = src[p] | ((src[p + 1] & 0xf0) << 4); j = (src[p + 1] & 0x0f) + TH; p += 2
            for k in range(j + 1):
                c = buf[(i + k) & 0xfff]; out.append(c); buf[r] = c; r = (r + 1) & 0xfff
    return bytes(out[:outsize])

def cpk(b):
    if b[:4] != b"CPK0": return b
    _, dsz = struct.unpack_from("<II", b, 4)
    return lzss(b[16:], dsz)

def link_entries(d):
    assert d[:4] == b"LINK", "no es un archivo LINK"
    cnt = d[4]; prev = struct.unpack_from("<I", d, 12)[0]; res = []
    for i in range(cnt):
        size, flag, typ, end = struct.unpack_from("<4I", d, 16 + 16 * i)
        start = end - size if end else prev
        if end: prev = end
        res.append((i, typ, d[start:start + size]))
    return res

# ---------------------- esqueleto ---------------------------
def leer_esqueleto(model):
    # busca la tabla: [0x10, offPadres+..., offPos, nHuesos] seguida de padres (0xFF primero)
    for base in range(0, len(model) - 16, 4):
        a, b, c, n = struct.unpack_from("<4I", model, base)
        if a == 0x10 and 4 < n < 200 and b == 0x10 + n and model[base + 16] == 0xFF and c < 0x1000:
            par = list(model[base + 16: base + 16 + n])
            loc = [np.array(struct.unpack_from("<3f", model, base + c + 16 * k)) for k in range(n)]
            if all(p == 255 or p < k for k, p in enumerate(par)):
                return par, loc
    raise RuntimeError("no se encontro el esqueleto")

# ---------------------- animaciones -------------------------
def al(x, a): return (x + a - 1) // a * a

def canal(d, p):
    n = struct.unpack_from("<I", d, p)[0]
    t = [0] + list(struct.unpack_from(f"<{n-1}H", d, p + 4)) if n > 1 else [0]
    q = al(p + 4 + 2 * (n - 1), 4)
    k = [struct.unpack_from("<3f", d, q + 12 * j) for j in range(n)]
    return (t, k), q + 12 * n

def es_banco(d):
    return len(d) > 1028 and struct.unpack_from("<I", d, 0)[0] == 256

def leer_banco(d):
    offs = struct.unpack_from("<256I", d, 4); res = {}
    for idx, o in enumerate(offs):
        if not o: continue
        try:
            frames, ntr = struct.unpack_from("<HB", d, o)
            types = list(d[o + 3:o + 3 + ntr]); bones = list(d[o + 3 + ntr:o + 3 + 2 * ntr])
            up = al(o + 3 + 2 * ntr, 4)
            toffs = struct.unpack_from(f"<{ntr}I", d, up + 4)
            tracks = {}
            for ty, bo, s in zip(types, bones, toffs):
                p = o + s; ch = []
                for _ in range(3):
                    c, p = canal(d, p); ch.append(c)
                tracks[(ty, bo)] = ch
            res[idx] = (frames, tracks)
        except Exception as ex:
            print("  animacion", idx, "omitida:", ex)
    return res

def herm(c, f):
    t, k = c
    if f <= t[0] or len(t) == 1: return k[0][0]
    for j in range(len(t) - 1):
        t0, t1 = t[j], t[j + 1]
        if t0 <= f <= t1:
            dt = max(t1 - t0, 1); s = (f - t0) / dt
            return ((2*s**3 - 3*s**2 + 1) * k[j][0] + (s**3 - 2*s**2 + s) * k[j][2] * dt
                    + (-2*s**3 + 3*s**2) * k[j+1][0] + (s**3 - s**2) * k[j+1][1] * dt)
    return k[-1][0]

def muestra(tracks, key, f, defecto=None):
    if key not in tracks: return defecto
    return np.array([herm(c, f) for c in tracks[key]])

def R(e):
    x, y, z = e
    Rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Rz = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    M = {"x": Rx, "y": Ry, "z": Rz}; r = np.eye(3)
    for a in EULER: r = r @ M[a]
    return r

def nz(v):
    n = np.linalg.norm(v); return v / n if n > 1e-9 else v

def base_dir(direc, eje):
    y = nz(direc); x = nz(eje - np.dot(eje, y) * y)
    if np.linalg.norm(x) < 1e-6: x = nz(np.cross(y, [0, 0, 1.0]))
    return np.column_stack([x, y, np.cross(x, y)])

# ---------------------- pose de un frame --------------------
def pose(PAR, LOC, tracks, f):
    I = np.eye(3)
    rot = {}
    for (ty, bo) in tracks:
        if ty == 2: rot[bo] = R(muestra(tracks, (2, bo), f))
    rm = muestra(tracks, (5, 0), f, np.zeros(3)); rm = np.array([rm[0], 0, rm[2]])
    if not ROOT_MOTION: rm = np.zeros(3)
    W = {0: muestra(tracks, (4, 0), f, LOC[0]) + rm}
    G = {0: rot.get(0, I)}

    def fk(b):
        if b in W: return
        p = PAR[b]; fk(p)
        W[b] = W[p] + G[p] @ LOC[b]; G[b] = G[p] @ rot.get(b, I)

    for b in (9, 10, 11, 12, 13, 18): fk(b)

    def cadena(i0, i1, dir1, dir2, objetivo, eje, signo, eje_rest):
        fk(i0); H = W[i0]
        L1 = np.linalg.norm(dir1); L2 = np.linalg.norm(dir2)
        d = objetivo - H; dist = min(max(np.linalg.norm(d), 1e-3), L1 + L2 - 1e-3); dh = nz(d)
        a = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist); h = math.sqrt(max(L1 * L1 - a * a, 0))
        K = H + a * dh + h * nz(np.cross(eje, dh)) * signo
        E = H + dh * dist
        G[i0] = base_dir(K - H, eje) @ base_dir(dir1, eje_rest).T
        W[i1] = K
        G[i1] = base_dir(E - K, eje) @ base_dir(dir2, eje_rest).T
        return E

    # (cadera, rodilla, tobillo, punta, signo, eje de bisagra en reposo)
    for i0, i1, i2, i3, sg, er in [(1, 2, 3, 4, 1, np.array([-1.0, 0, 0])),
                                   (5, 6, 7, 8, -1, np.array([1.0, 0, 0]))]:
        T = muestra(tracks, (4, i2), f); eje = muestra(tracks, (16, i0), f)
        if eje is not None: eje = G[0] @ eje          # el eje viene en espacio del root
        if T is None or eje is None:
            for b in (i0, i1, i2, i3): fk(b)
            continue
        E = cadena(i0, i1, LOC[i1], LOC[i2], T, nz(eje), sg, er)
        W[i2] = E; G[i2] = rot.get(i2, G[i1])
        W[i3] = E + G[i2] @ LOC[i3]; G[i3] = G[i2] @ rot.get(i3, I)

    # (hombro, codo, giro, mano, signo, eje de bisagra en reposo)
    for i0, i1, itw, ih, sg, er in [(14, 15, 16, 17, 1, np.array([0, -1.0, 0])),
                                    (19, 20, 21, 22, -1, np.array([0, -1.0, 0]))]:
        T = muestra(tracks, (4, ih), f); eje = muestra(tracks, (16, i0), f)
        if eje is not None: eje = G[0] @ eje          # el eje viene en espacio del root
        if T is None or eje is None:
            for b in (i0, i1, itw, ih): fk(b)
            continue
        E = cadena(i0, i1, LOC[i1], LOC[itw] + LOC[ih], T + rm, nz(eje), sg, er)
        W[itw] = W[i1] + G[i1] @ LOC[itw]; G[itw] = G[i1]
        W[ih] = E; G[ih] = rot.get(ih, G[itw])

    for b in range(len(PAR)):
        if b not in W: fk(b)
    return W, G


# ---------------------- malla y texturas --------------------
def leer_partes(d, omitir=()):
    nparts = struct.unpack_from("<H", d, 0)[0]
    res = []
    for i in range(nparts):
        o = 0x20 + 0x50 * i
        off, ngr = struct.unpack_from("<II", d, o + 0x10)
        if d[o + 8] == 2 or i in omitir:   # proxy de sombra / piezas omitidas
            continue
        p = off; hdrs = []
        for g in range(ngr):
            nv, tex = struct.unpack_from("<HH", d, p)
            offs = struct.unpack_from("<6I", d, p + 4); p += 28
            hdrs.append((nv, tex, offs))
        for nv, tex, offs in hdrs:
            g = dict(nv=nv, tex=tex)
            g["pos"] = [struct.unpack_from("<3f", d, offs[0] + 12 * k) for k in range(nv)]
            g["nrm"] = [struct.unpack_from("<3f", d, offs[1] + 12 * k) for k in range(nv)]
            g["uv"] = [tuple(x / 4096 for x in struct.unpack_from("<2H", d, offs[2] + 4 * k)) for k in range(nv)]
            g["bon"] = [struct.unpack_from("<2B", d, offs[3] + 2 * k) for k in range(nv)]
            g["wt"] = [struct.unpack_from("<2B", d, offs[4] + 2 * k) for k in range(nv)] if offs[4] else [(31, 0)] * nv
            res.append(g)
    return res

def triangulos(g):
    pos = g["pos"]; nrm = g["nrm"]; tris = []
    for k in range(2, g["nv"]):
        if g["wt"][k][1] & 8: continue
        a, b, c = k - 2, k - 1, k
        if len({pos[a], pos[b], pos[c]}) < 3: continue
        pa, pb, pc = np.array(pos[a]), np.array(pos[b]), np.array(pos[c])
        fn = np.cross(pb - pa, pc - pa)
        vn = np.array(nrm[a]) + np.array(nrm[b]) + np.array(nrm[c])
        tris.append((a, b, c) if np.dot(fn, vn) >= 0 else (a, c, b))
    return tris

def leer_texturas(d, prefijo):
    assert d[:4] == b"OIM3"
    nimg, npal = d[11], d[12]
    ents = [struct.unpack_from("<IIBBBBI", d, 16 + 16 * i) for i in range(nimg + npal)]
    imgs, pals = ents[:nimg], ents[nimg:]
    res = []
    for k, (off, sz, lw, lh, psm, _, idx) in enumerate(imgs):
        w, h = 1 << lw, 1 << lh
        po = pals[min(k, len(pals) - 1)][0]
        pal = [tuple(d[po + 4 * i: po + 4 * i + 4]) if po + 4 * i + 4 <= len(d) else (0, 0, 0, 0) for i in range(256)]
        for i in range(0, 256, 32):
            pal[i + 8:i + 16], pal[i + 16:i + 24] = pal[i + 16:i + 24], pal[i + 8:i + 16]
        pal = [(r / 255, g / 255, b / 255, min(255, a * 2) / 255) for r, g, b, a in pal]
        if psm == 0x13:
            idxs = d[off:off + w * h]
        elif psm == 0x14:
            idxs = bytearray()
            for c in d[off:off + w * h // 2]: idxs += bytes((c & 15, c >> 4))
        else:
            res.append(None); continue
        px = [0.0] * (w * h * 4)
        for y in range(h):
            fila = (h - 1 - y) * w          # Blender guarda de abajo hacia arriba
            for x in range(w):
                c = pal[idxs[y * w + x]]; j = (fila + x) * 4
                px[j:j + 4] = c
        im = bpy.data.images.new(f"{prefijo}_tex{k}", w, h, alpha=True)
        im.pixels.foreach_set(px); im.pack()
        res.append(im)
    return res

def material(im):
    m = bpy.data.materials.new(im.name if im else "sin_textura")
    m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.8
    if im:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; t.interpolation = "Closest"
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
    try: m.surface_render_method = "DITHERED"
    except Exception: m.blend_method = "HASHED"
    return m

def crear_malla(nombre, grupos, texturas, arm_obj, huesos_fijos=None, desplazar=(0, 0, 0)):
    verts, faces, uvs, mats, vg = [], [], [], [], []
    for g in grupos:
        base = len(verts)
        verts += [tuple(np.array(p) + np.array(desplazar)) for p in g["pos"]]
        for a, b, c in triangulos(g):
            faces.append((base + a, base + b, base + c))
            uvs.append((g["uv"][a], g["uv"][b], g["uv"][c])); mats.append(g["tex"])
        for (b0, b1), (w, _) in zip(g["bon"], g["wt"]):
            if huesos_fijos is not None:
                vg.append(((huesos_fijos, 1.0),))
            elif b1 == 0:
                vg.append(((b0 // 4, 1.0),))
            else:
                w0 = w / 255.0
                vg.append(((b0 // 4, w0), (b1 // 4, 1.0 - w0)))
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], faces); me.update()
    uvl = me.uv_layers.new(name="UV")
    for poly, tri in zip(me.polygons, uvs):
        for li, (u, v) in zip(poly.loop_indices, tri):
            uvl.data[li].uv = (u, 1 - v)
    for t in texturas: me.materials.append(material(t))
    for poly, m in zip(me.polygons, mats): poly.material_index = min(m, len(texturas) - 1)
    for poly in me.polygons: poly.use_smooth = True
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(ob)
    ob.parent = arm_obj
    grupos_v = {}
    for vi, lista in enumerate(vg):
        for b, w in lista:
            nm = NOMBRES[b] if b < len(NOMBRES) else f"bone_{b}"
            if nm not in grupos_v: grupos_v[nm] = ob.vertex_groups.new(name=nm)
            grupos_v[nm].add([vi], w, "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE"); mod.object = arm_obj
    return ob

# ---------------------- Blender -----------------------------
def crear_armature(PAR, LOC):
    n = len(PAR); W = {}
    for b in range(n):
        W[b] = LOC[b] if PAR[b] == 255 else W[PAR[b]] + LOC[b]
    hijos = {b: [c for c in range(n) if PAR[c] == b] for b in range(n)}
    arm = bpy.data.armatures.new("Soki_DoD")
    obj = bpy.data.objects.new("Soki_DoD", arm)
    bpy.context.collection.objects.link(obj)
    obj.rotation_euler = (math.radians(90), 0, 0)   # Y-arriba del juego -> Z-arriba de Blender
    obj.scale = (0.01, 0.01, 0.01)                   # cm -> m
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for b in range(n):
        e = arm.edit_bones.new(NOMBRES[b] if b < len(NOMBRES) else f"bone_{b}")
        h = Vector(W[b]); e.head = h
        cand = [c for c in hijos[b] if np.linalg.norm(LOC[c]) > 1e-3]
        if b in (16, 21): cand = [b + 1]
        if cand:
            t = Vector(W[cand[0]])
        elif PAR[b] != 255 and np.linalg.norm(LOC[b]) > 1e-3:
            t = h + Vector(nz(LOC[b]) * 5)
        else:
            t = h + Vector((0, 5, 0))
        if (t - h).length < 1e-3: t = h + Vector((0, 5, 0))
        e.tail = t; e.roll = 0
        eb[b] = e
    for b in range(n):
        if PAR[b] != 255: eb[b].parent = eb[PAR[b]]
    bpy.ops.object.mode_set(mode="OBJECT")
    rest = {b: np.array(arm.bones[eb_name].matrix_local.to_3x3()) for b, eb_name in
            ((b, NOMBRES[b] if b < len(NOMBRES) else f"bone_{b}") for b in range(n))}
    return obj, W, rest

def crear_accion(obj, nombre, PAR, LOC, Wrest, rest, frames, tracks):
    act = bpy.data.actions.new(nombre); act.use_fake_user = True
    n = len(PAR); nf = max(frames, 1)
    datos = {b: [] for b in range(n)}; loc0 = []
    for f in range(nf):
        W, G = pose(PAR, LOC, tracks, f)
        for b in range(n):
            Gp = G[PAR[b]] if PAR[b] != 255 else np.eye(3)
            L = Gp.T @ G[b]
            Rb = rest[b]
            basis = Rb.T @ L @ Rb
            q = Matrix(basis.tolist()).to_quaternion()
            datos[b].append(q)
        loc0.append(rest[0].T @ (W[0] - Wrest[0]))
    for b in range(n):
        nm = NOMBRES[b] if b < len(NOMBRES) else f"bone_{b}"
        path = f'pose.bones["{nm}"].rotation_quaternion'
        qs = datos[b]
        for k in range(1, len(qs)):           # continuidad de cuaterniones
            if qs[k].dot(qs[k - 1]) < 0: qs[k].negate()
        for i in range(4):
            fc = act.fcurves.new(path, index=i, action_group=nm)
            fc.keyframe_points.add(nf)
            co = []
            for fr, q in enumerate(qs): co += [fr, q[i]]
            fc.keyframe_points.foreach_set("co", co)
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    path = f'pose.bones["{NOMBRES[0]}"].location'
    for i in range(3):
        fc = act.fcurves.new(path, index=i, action_group=NOMBRES[0])
        fc.keyframe_points.add(nf)
        co = []
        for fr, v in enumerate(loc0): co += [fr, float(v[i])]
        fc.keyframe_points.foreach_set("co", co)
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    act.frame_range = (0, nf - 1)
    return act

def main():
    d = open(os.path.join(CARPETA, PERSONAJE), "rb").read()
    ents = [(i, t, cpk(b)) for i, t, b in link_entries(d)]
    modelo = next(b for i, t, b in ents if (t & 0xff) == 0x85)
    PAR, LOC = leer_esqueleto(modelo)
    print("Esqueleto:", len(PAR), "huesos")
    obj, Wrest, rest = crear_armature(PAR, LOC)
    tex_b = next(b for i, t, b in ents if (t & 0xff) == 0x84)
    crear_malla("Soki_cuerpo", leer_partes(modelo, () if CARA_ONI else (18,)), leer_texturas(tex_b, "soki"), obj)
    for p in obj.pose.bones: p.rotation_mode = "QUATERNION"
    bpy.context.scene.render.fps = FPS
    fuentes = [(PERSONAJE, ents)]
    for a in ARMAS:
        da = open(os.path.join(CARPETA, a), "rb").read()
        lista = [(i, t, cpk(b)) for i, t, b in link_entries(da)]
        fuentes.append((a, lista))
        try:
            mod_a = next(b for i, t, b in lista if (t & 0xffff) == 0x0485)
            tex_a = next(b for i, t, b in lista if (t & 0xffff) == 0x0484)
            crear_malla(a[:-4], leer_partes(mod_a), leer_texturas(tex_a, a[:-4]), obj, huesos_fijos=37, desplazar=Wrest[37])
        except StopIteration:
            print("sin modelo de arma en", a)
    total = 0; primera = None
    for nombre, lista in fuentes:
        for i, t, b in lista:
            if not es_banco(b): continue
            banco = leer_banco(b)
            print(f"{nombre} entrada {i}: {len(banco)} animaciones")
            for idx, (frames, tracks) in banco.items():
                if (4, 0) not in tracks or (4, 3) not in tracks: continue   # omite capas parciales
                an = f"{nombre[:-4]}_{i:02d}_{idx:03d}"
                act = crear_accion(obj, an, PAR, LOC, Wrest, rest, frames, tracks)
                total += 1
                if primera is None and nombre != PERSONAJE: primera = act
    obj.animation_data_create()
    if primera: obj.animation_data.action = primera
    print("Listo:", total, "acciones creadas")

main()
