"""El 2º traje de Soki (v110): el modelo de pl1010 (armadura plateada de DoD) en las piezas 8-10 (el traje del
jugador 2), con el mismo proceso que soki.vmx (pl1000). Uso: python3 soki_traje2.py
v111: el traje N son las piezas N-1 y N+7 (0/8, 1/9, 2/10: el mismo modelo; cambian las voces): el 2º, 1 y 9."""
import sys
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests'); sys.path.insert(0, '/home/claude/sc2/nm')
import olnk, soki2vmx as S2, retarget as RT

D = RT.D
TRAJE2 = '/home/claude/re/zip/trajes/pl1010.ldt'


def fuente(p):
    """Como soki2vmx.soki_source, para otro traje: en estos archivos la textura es la entrada 2 y el modelo la 3."""
    def f():
        d = open(p, 'rb').read(); ents = [(i, t, D['cpk'](b)) for i, t, b in D['link_entries'](d)]
        mdl, tex = ents[3][2], ents[2][2]
        PAR, LOC = D['leer_esqueleto'](mdl)
        return PAR, LOC, D['leer_partes'](mdl, (18,)), S2.oim_rgba(tex)
    return f


def vmx_de(p=None):
    orig = S2.soki_source
    try:
        if p: S2.soki_source = fuente(p)
        return S2.write_vmx(S2.build())
    finally:
        S2.soki_source = orig


if __name__ == '__main__':
    assert vmx_de() == open('/home/claude/sc2/soki.vmx', 'rb').read(), 'el proceso no da soki.vmx'
    v2 = vmx_de(TRAJE2)
    open('/home/claude/sc2/soki_traje2.vmx', 'wb').write(v2)
    for e in (1, 9):
        pk = open('/home/claude/sc2/soki_block/e%02d_voz.bin' % e, 'rb').read()
        parts = list(olnk.pack_parts(pk)); parts[0] = v2
        out = olnk.build_pack(parts, alignment=olnk.pack_alignment(pk))
        open('/home/claude/sc2/soki_block/e%02d_traje2.bin' % e, 'wb').write(out)
        print('pieza', e, len(out))
