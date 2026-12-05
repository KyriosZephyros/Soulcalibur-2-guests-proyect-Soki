"""Las armas de Soki (piezas 16-27 del bloque 26): un arma de Dawn of Dreams en cada una (v108).
Cada pieza es la de Nightmare (sonidos, datos del arma) con su modelo (parte 0) cambiado por el arma de DoD, hecha con
el mismo molde que Lamentation (la parte 0 de la pieza 18 de Nightmare). Uso: python3 soki_armas.py"""
import sys, os
sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests'); sys.path.insert(0, '/home/claude/sc2/nm')
import olnk, soki2vmx as S2, soki_block as B, retarget as RT

D = RT.D
# el orden de las armas (pieza 16 = la 1ª); la 12ª (pieza 27): Lamentation
ARMAS = ['wp1000', 'wp1001', 'wp1008', 'wp1009', 'wp1012', 'wp1014', 'wp101D', 'wp1011', 'wp101B', 'wp1013', 'wp1015',
         'wp1000']


def arma_vmx(fn, molde):
    d = open('/home/claude/re/zip/soki/%s.ldt' % fn, 'rb').read()
    ents = [(i, t, D['cpk'](b)) for i, t, b in D['link_entries'](d)]
    mods = [b for i, t, b in ents if (t & 0xffff) == 0x0485] or \
           [b for i, t, b in ents if (t & 0xffff) == 0x0186 and not D['es_banco'](b)]
    tex = next(b for i, t, b in ents if (t & 0xffff) == 0x0484)
    return S2.write_weapon_vmx(molde, D['leer_partes'](mods[0]), S2.oim_rgba(tex))


def build():
    molde = olnk.pack_parts(B.piece(18))[0]
    lam = open('/home/claude/sc2/lamentation.vmx', 'rb').read()
    assert arma_vmx('wp1000', molde) == lam
    out = {}
    for k, fn in zip(range(16, 28), ARMAS):
        out[k] = B.repack(B.piece(k), {0: arma_vmx(fn, molde)})
        open(os.path.join(B.OUT, 'e%02d.bin' % k), 'wb').write(out[k])
        print('pieza %d: %s (%d bytes)' % (k, fn, len(out[k])))
    return out


if __name__ == '__main__':
    build()
