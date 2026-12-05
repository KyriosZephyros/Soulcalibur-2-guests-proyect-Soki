"""Íconos del 2º traje de Soki (v112): su retrato chico (/2/5 parte 2) y su silueta grande (/2/9 y /2/10 parte 0),
agregados al final de cada banco de texturas; la celda del perfil (e38) los apunta en el traje 2.
Uso: python3 soki_iconos2.py   (escribe soki_block/menu_5.bin, menu_9.bin, menu_10.bin y e38.bin)"""
import sys, struct, numpy as np
sys.path.insert(0, '/home/claude/tmpb'); sys.path.insert(0, '/home/claude/sc2'); sys.path.insert(0, '/home/claude/sc2/repo/tools/guests')
import olnk, textures as TX
from PIL import Image, ImageDraw, ImageFilter
MENUS = '/home/claude/tmpb/m5/soki_sc2_v1/soki_datos'      # los menús instalados (v5: con los íconos del traje 1)


def p8(img, flags=0x241b):
    q = img.convert('RGBA').quantize(256, method=Image.Quantize.FASTOCTREE)
    pal = q.getpalette(rawmode='RGBA')[:1024]; pal += [0] * (1024 - len(pal))
    bgra = bytearray()
    for i in range(256):
        r, g, b, a = pal[4 * i:4 * i + 4]; bgra += bytes((b, g, r, a))
    return (flags, img.width, img.height, bytes(bgra), bytes(q.tobytes()))


def retrato():
    import icono2 as I2
    import sc2pose as SP, retarget as RT, raster
    fr, tr = I2.SI.banks['pl1000_04_016']
    c = RT.retarget(I2.SI.PAR, I2.SI.LOC, tr, fr, I2.J2, escala_altura=1.0)[0]; c[1] = [0, c[1][1], 0, 0]
    W, G = SP.pose(I2.J2, c); h = W[3]
    cam = np.eye(3)
    im = raster.render(W, G, I2.m2, I2.im2, cam, np.array([h[0], h[1] - 0.02, h[2]]), size=(256, 256), scale=2.5,
                       bg=(0, 0, 0, 0))
    bg = Image.new('RGBA', (256, 256)); dr = ImageDraw.Draw(bg)
    for y in range(256): dr.line([(0, y), (255, y)], fill=(20 + y // 6, 30 + y // 8, 90 + y // 3, 255))
    bg.alpha_composite(im)
    # la silueta: el traje 2 de frente (yaw 0), con la pose del Museum, a la altura de la del traje 1 (tmpb/sil3.py)
    return bg.resize((64, 64), Image.LANCZOS), Image.open('/home/claude/sc2/icono_traje2_silueta_src.png').convert('RGBA')


def main():
    chico, silueta = retrato()
    chico.save('/home/claude/sc2/icono_traje2_chico.png'); silueta.save('/home/claude/sc2/icono_traje2_silueta.png')
    m5 = open(MENUS + '/menu_5.bin', 'rb').read(); p5 = list(olnk.pack_parts(m5))
    n5 = struct.unpack_from('<I', p5[2], 8)[0]
    p5[2] = TX.append_p8(p5[2], [p8(chico)])
    m10 = open(MENUS + '/menu_10.bin', 'rb').read(); p10 = list(olnk.pack_parts(m10))
    n10 = struct.unpack_from('<I', p10[0], 8)[0]
    p10[0] = TX.append_p8(p10[0], [p8(silueta)])
    m9 = open(MENUS + '/menu_9.bin', 'rb').read(); n9 = struct.unpack_from('<I', m9, 8)[0]
    assert n9 == n10 - 2
    m9n = TX.append_p8(m9, [p8(silueta)])
    open('/home/claude/sc2/soki_block/menu_5.bin', 'wb').write(olnk.build_pack(p5, alignment=olnk.pack_alignment(m5)))
    open('/home/claude/sc2/soki_block/menu_10.bin', 'wb').write(olnk.build_pack(p10, alignment=olnk.pack_alignment(m10)))
    open('/home/claude/sc2/soki_block/menu_9.bin', 'wb').write(m9n)
    e38 = bytearray(open('/home/claude/tmpb/e38_v9.bin', 'rb').read())
    cell = struct.unpack_from('<4I', e38, 0)[3]
    e38[cell + 9] = n5; e38[cell + 17] = n10            # traje 2: los íconos nuevos
    open('/home/claude/sc2/soki_block/e38.bin', 'wb').write(e38)
    print('chico', n5, 'grande', n10, '(/2/9: %d)' % n9, 'celda', list(e38[cell + 8:cell + 12]), list(e38[cell + 16:cell + 20]))


if __name__ == '__main__':
    main()
