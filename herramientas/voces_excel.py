"""Planilla para revisar / editar las voces de Soki: cada sonido de Nightmare (bancos 30-36 y la voz del traje),
qué es, qué lleva Soki ahora y una columna para elegir otro. Las copias (sonidos que el juego repite en otro banco)
toman lo del original con fórmula. `leer_planilla` devuelve lo elegido para armar las voces."""
import os, sys, wave, hashlib, glob, csv, collections
sys.path.insert(0, '/home/claude/sc2')
import soki_voces2 as V
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.comments import Comment

NM = '/home/claude/voces_rev/nightmare'
DOD_JP, DOD_EN = '/home/claude/voz/out/japones', '/home/claude/voz/out/ingles'
KAL = '/home/claude/sc2/voces_in/combat_kal'
DOD_C = '/home/claude/sc2/voces_in/Soki voces/Japanese/combat'
VI = '/home/claude/sc2/voces_in'


def dur(p):
    try:
        w = wave.open(p); return round(w.getnframes() / w.getframerate(), 2)
    except Exception:
        return None


# ---------- biblioteca: código -> ruta ----------
def biblioteca():
    cat = {r['id']: r['categoria'] for r in csv.DictReader(open('/home/claude/voz/clasificacion_voces.csv'))}
    B = []   # (código, origen, ruta, categoría)
    B.append(('silencio', 'Silencio', VI + '/silencio.wav', 'sin sonido (para trozos que sobran)'))
    import numpy as np
    def mudo(f):
        w = wave.open(f); return not np.abs(np.frombuffer(w.readframes(w.getnframes()), np.int16)).max()
    for f in sorted(glob.glob(KAL + '/[0-9][0-9][0-9].wav')):
        B.append(('TvC ' + os.path.basename(f)[:3], 'Tatsunoko vs. Capcom (pl21)', f,
                  'VACÍO: no suena (está en silencio)' if mudo(f) else ''))
    for f in sorted(glob.glob(DOD_JP + '/*.wav')):
        n = os.path.basename(f)[:-4]; B.append(('DoD ' + n, 'Dawn of Dreams (japonés)', f, cat.get(n, '')))
    for f in sorted(glob.glob(DOD_EN + '/*.wav')):
        n = os.path.basename(f)[:-4]; B.append(('DoD-EN ' + n, 'Dawn of Dreams (inglés)', f, cat.get(n, '')))
    for f in sorted(glob.glob(DOD_C + '/*.wav')):
        n = os.path.basename(f)[:-4]; B.append(('Combate ' + n, 'Dawn of Dreams (gritos, combat)', f, ''))
    for n in ('soki_12-defeat',):
        B.append(('Kal ' + n, 'Editado por Kal', KAL + '/%s.wav' % n, 'derrota'))
    for f in sorted(glob.glob(VI + '/KO_*.wav')):
        n = os.path.basename(f)[:-4]; B.append((n, 'K.O. (editado)', f, 'K.O.'))
    return B


def codigo_de(path, B):
    rp = os.path.realpath(path)
    for c, o, p, k in B:
        if os.path.realpath(p) == rp: return c
    # mismo contenido en otra carpeta (las de Kal = las de TvC / DoD)
    h = hashlib.md5(open(path, 'rb').read()).hexdigest()
    for c, o, p, k in B:
        if os.path.exists(p) and os.path.getsize(p) == os.path.getsize(path) and hashlib.md5(open(p, 'rb').read()).hexdigest() == h:
            return c
    return os.path.basename(path)


# ---------- qué es cada sonido de Nightmare (identificados por Kal / el log) ----------
D = {}
def frase(banco, idx, textos, nombre, cuando):
    for k, (i, t) in enumerate(zip(idx, textos)):
        D['b%d_%02d' % (banco, i)] = (t, nombre if len(idx) > 1 else '', '%d/%d' % (k + 1, len(idx)) if len(idx) > 1 else '', cuando)
def uno(banco, i, t, cuando): D['b%d_%02d' % (banco, i)] = (t, '', '', cuando)

C = 'combate'; P = 'presentación'; W = 'victoria'
frase(30, [0, 1], ["There's…", '…no turning back'], "P6 There's no turning back", P)
frase(30, [2, 3], ['Offer…', '…your soul!'], 'P1 Offer your soul!', P)
frase(30, [4, 5], ['Souls…', '…are my strength!'], 'P11 Souls are my strength!', P)
uno(30, 6, 'Massacre! (P5)', P)
frase(30, [7, 8], ['Thirst…', '…I thirst!'], 'Thirst… I thirst!', W)
frase(30, [9, 10, 11], ['I will…', '…show you…', '…the greatest nightmare'], 'P4 I will show you the greatest nightmare', P)
uno(30, 12, 'Do you want to die that badly? (P10)', P)
uno(30, 13, 'I will show you a nightmare. (P9)', P)
frase(30, [14, 15], ['Sword…', '…give me strength!'], 'P3 Sword, give me strength!', P)
frase(30, [16, 17], ['Souls…', '…come unto me!'], 'C5/V2 Souls, come unto me!', C)
frase(31, [0, 1, 2], ['Blood…', '…darkness…', '…come unto me!'], 'V5 Blood… darkness… come unto me!', W)
frase(31, [7, 8], ['I…', '…still need more souls.'], 'V15 I still need more souls.', W)
uno(31, 9, '(respiración)', C); uno(31, 10, '(grito de agonía)', C)
frase(31, [12, 13], ['Hurry,…', '…give me the next soul!'], 'V7 Hurry, give me the next soul!', W)
uno(31, 14, '(quejido)', C)
frase(31, [15, 16], ['Soon…', "…I'll be restored!"], "V11 Soon I'll be restored!", W)
uno(31, 28, '(risita)', C); uno(31, 29, '(risa)', C)
frase(32, [0, 1], ["I've been waiting for this day…", '…for too long!'], 'PE2 (contra Inferno)', P)
frase(32, [2, 3], ['Show me…', '…your madness!'], 'PE2 (contra Inferno)', P)
frase(32, [4, 5], ['This will do.', '…pathetic fool.'], 'VE1', W)
uno(33, 0, 'narrador (Arcade, habla de Nightmare)', 'Arcade'); uno(33, 1, 'narrador (Arcade, habla de Nightmare)', 'Arcade')
for i, t in {2: 'P1 Offer your soul!', 13: 'P2', 14: 'P3', 15: 'P4', 9: 'P5', 11: 'P6', 12: 'P7'}.items(): uno(34, i, t, P)
for i, t in {0: 'V1', 1: 'V2', 6: 'V3', 4: 'V4', 16: 'V5', 17: 'V6', 7: 'V7'}.items(): uno(34, i, t, W)
uno(34, 8, 'Anguish 1 (quejido)', C)
for i, t in {0: 'victoria', 1: 'V10', 2: 'V11', 11: 'otra victoria', 14: 'VE2', 15: 'VE1', 28: 'otra victoria'}.items(): uno(35, i, t, W)
uno(35, 7, 'D1 (al perder)', 'derrota'); uno(35, 8, 'D2 (al perder)', 'derrota'); uno(35, 12, 'D3 (pierde por tiempo)', 'derrota')
uno(35, 9, 'PE1 contra Raphael', P); uno(35, 13, 'PE2 contra Inferno', P)
uno(35, 25, 'Anguish 2 (quejido)', C); uno(35, 29, 'suena entre las frases de combate', C)
for i in (0, 1, 4): uno(36, i, 'frase larga de presentación', P)
for i in (2, 5): uno(36, i, 'frase larga de victoria', W)
for i in range(43):
    D['traje_b0_%02d' % i] = ('grito de daño' if 20 <= i <= 38 else 'grito de ataque', '', '', C)
for i in range(24):
    D['traje_b1_%02d' % i] = ('grito fuerte / frase de combate', '', '', C)
D['traje_b1_04'] = ('frase de combate (1er trozo)', 'traje 1: 04 + 05', '1/2', C)
D['traje_b1_05'] = ('frase de combate (2º trozo)', 'traje 1: 04 + 05', '2/2', C)
D['traje_b1_27'] = ('K.O. (grito final)', '', '', C)


def duplicados():
    """{copia: original}: el mismo sonido de Nightmare en dos lugares (el juego toca uno u otro según la escena); a
    Soki le va lo mismo en los dos. Los gritos repetidos del traje (banca 0) no: mejor variados."""
    grupos = collections.defaultdict(list)
    for f in sorted(glob.glob(NM + '/*.wav')):
        w = wave.open(f); fr = w.readframes(w.getnframes())
        if len(fr) > 400: grupos[hashlib.md5(fr).hexdigest()].append(os.path.basename(f)[:-4])
    copia = {}
    for v in grupos.values():
        v = [x for x in v if not x.startswith('traje_b0')]
        for x in v[1:]: copia[x] = v[0]
    return copia


def filas(B):
    actual = {}
    for b, m in {30: V.B30, 31: V.B31, 32: V.B32, 33: V.B33, 34: V.B34, 35: V.B35, 36: V.B36}.items():
        for i, p in m.items(): actual['b%d_%02d' % (b, i)] = p
    for hb, m in V.COS.items():
        for i, p in m.items(): actual['traje_b%d_%02d' % (hb, i)] = p
    copia = duplicados()
    out = []
    claves = sorted(os.path.basename(f)[:-4] for f in glob.glob(NM + '/*.wav'))
    claves = [c for c in claves if c.startswith('b')] + [c for c in claves if c.startswith('traje')]
    for k in claves:
        d_ = dur(NM + '/' + k + '.wav')
        if d_ is not None and d_ < 0.05: continue                 # vacíos: el juego no los usa
        orig = copia.get(k)
        t, g, tr, cu = D.get(orig or k, ('', '', '', ''))
        a = actual.get(k)
        ac = codigo_de(a, B) if a else 'Nightmare (sin cambiar)'
        aviso = ''
        if orig:
            ao = actual.get(orig)
            if (codigo_de(ao, B) if ao else 'Nightmare (sin cambiar)') != ac:
                aviso = 'MEZCLA: hoy suena distinto que %s (su original)' % orig
        elif not a and k.startswith('traje'):
            aviso = 'sigue con la voz de Nightmare'
        if k.startswith('traje'):
            paq, banco, idx = 'Traje (gritos)', 'traje %s' % k[7], int(k[-2:])
        else:
            paq, banco, idx = 'Diálogos', k[1:3], int(k[-2:])
        out.append(dict(paq=paq, banco=banco, idx=idx, clave=k, dur=d_, que=t, frase=g, trozo=tr, cuando=cu,
                        copia=orig or '', actual=ac, aviso=aviso))
    return out


def armar(path):
    B = biblioteca(); R = filas(B)
    wb = Workbook()
    F = 'Arial'
    hdr = Font(name=F, bold=True, color='FFFFFF'); hfill = PatternFill('solid', fgColor='2F3B52')
    inp = PatternFill('solid', fgColor='FFFF00'); grey = PatternFill('solid', fgColor='EDEDED')
    warn = Font(name=F, color='C00000', bold=True); base = Font(name=F, size=10); blue = Font(name=F, size=10, color='0000FF')
    thin = Side(style='thin', color='BFBFBF'); box = Border(top=thin, bottom=thin, left=thin, right=thin)

    # ----- Instrucciones -----
    ws = wb.active; ws.title = 'Instrucciones'
    txt = [
        ('Voces de Soki: revisar y cambiar', True),
        ('', False),
        ('Hoja "Voces Nightmare": una fila por cada sonido de voz que usa Nightmare y que Soki reemplaza.', False),
        ('  • Archivo NM: el sonido de Nightmare (está en nightmare_voces_revision.zip, con el mismo nombre) para escucharlo.', False),
        ('  • Frase / Trozo: Nightmare dice algunas frases partidas en 2 o 3 sonidos que el juego toca seguidos.', False),
        ('    Hoy Soki dice su frase entera en el 1er trozo y los demás trozos van en "silencio".', False),
        ('    Si quieres partir una frase de Soki entre los trozos, pon el mismo archivo en cada trozo con Desde / Hasta (segundos).', False),
        ('  • Copia de: el juego tiene ese mismo sonido de Nightmare en otro banco; la fila toma sola lo que elijas en el original.', False),
        ('  • Aviso "MEZCLA": la copia hoy suena distinta que su original (frases mezcladas). Se arregla solo en la próxima versión.', False),
        ('', False),
        ('Qué editar (celdas amarillas):', True),
        ('  • Nuevo: el código de la voz de Soki (lista desplegable, códigos de la hoja "Biblioteca Soki"). Vacío = se queda como está.', False),
        ('  • Desde / Hasta (s): opcional, para usar solo un pedazo del archivo (por ejemplo para partir una frase).', False),
        ('  • Notas: lo que quieras comentar (por ejemplo "muy bajo", "no corresponde").', False),
        ('  La columna "Queda" muestra lo que va a sonar (calculada: Nuevo si lo llenaste, si no el actual).', False),
        ('', False),
        ('Ejemplo (frase P4 de Nightmare, 3 trozos, con la frase TvC 037 de 2,2 s partida en dos):', True),
        ('  b30_09  Nuevo = TvC 037   Desde = 0     Hasta = 1.1', False),
        ('  b30_10  Nuevo = TvC 037   Desde = 1.1   Hasta = (vacío: hasta el final)', False),
        ('  b30_11  Nuevo = silencio', False),
        ('', False),
        ('Hoja "Biblioteca Soki": todas las voces disponibles (TvC, Dawn of Dreams japonés e inglés, gritos, K.O.)', False),
        ('con su duración; "Usada en" cuenta cuántos sonidos la usan (las de DoD con 0 son las líneas sin usar).', False),
        ('', False),
        ('Cuando termines, mándame el Excel y armo las voces con lo que elegiste.', True),
    ]
    for r, (t, b) in enumerate(txt, 1):
        c = ws.cell(r, 1, t); c.font = Font(name=F, bold=b, size=12 if r == 1 else 10)
    ws.column_dimensions['A'].width = 120

    # ----- Biblioteca -----
    wl = wb.create_sheet('Biblioteca Soki')
    cols = ['Código', 'Origen', 'Duración (s)', 'Categoría', 'Archivo', 'Usada en']
    for j, h in enumerate(cols, 1):
        c = wl.cell(1, j, h); c.font = hdr; c.fill = hfill; c.alignment = Alignment(horizontal='center')
    nb = len(B)
    for r, (cod, o, p, k) in enumerate(B, 2):
        vals = [cod, o, dur(p), k, os.path.basename(p)]
        for j, v in enumerate(vals, 1):
            c = wl.cell(r, j, v); c.font = base; c.border = box
        wl.cell(r, 3).number_format = '0.00'
        c = wl.cell(r, 6, "=COUNTIF('Voces Nightmare'!$Q:$Q,A%d)" % r); c.font = base; c.border = box
    for j, w_ in enumerate([22, 30, 12, 30, 34, 10], 1): wl.column_dimensions[chr(64 + j)].width = w_
    wl.freeze_panes = 'A2'; wl.auto_filter.ref = 'A1:F%d' % (nb + 1)

    # ----- Voces Nightmare -----
    wv = wb.create_sheet('Voces Nightmare', 1)
    cols = ['Paquete', 'Banco', 'Índice', 'Archivo NM', 'Dur. NM (s)', 'Nightmare dice / qué es', 'Frase completa',
            'Trozo', 'Cuándo suena', 'Copia de', 'Soki hoy', 'Aviso', 'Nuevo', 'Desde (s)', 'Hasta (s)', 'Notas',
            'Queda']
    widths = [14, 9, 7, 14, 10, 36, 38, 7, 13, 11, 22, 40, 22, 9, 9, 28, 22]
    for j, h in enumerate(cols, 1):
        c = wv.cell(1, j, h); c.font = hdr; c.fill = hfill; c.alignment = Alignment(horizontal='center', wrap_text=True)
        wv.column_dimensions[c.column_letter].width = widths[j - 1]
    n = len(R); fila = {x['clave']: i + 2 for i, x in enumerate(R)}
    for r, x in enumerate(R, 2):
        vals = [x['paq'], x['banco'], x['idx'], x['clave'] + '.wav', x['dur'], x['que'], x['frase'], x['trozo'],
                x['cuando'], x['copia'], x['actual'], x['aviso']]
        for j, v in enumerate(vals, 1):
            c = wv.cell(r, j, v); c.font = base; c.border = box
        wv.cell(r, 5).number_format = '0.00'
        if x['aviso']: wv.cell(r, 12).font = warn
        if x['copia']:
            o = fila[x['copia']]
            for j in (13, 14, 15):
                c = wv.cell(r, j, '=IF(%s%d="","",%s%d)' % ('MNO'[j - 13], o, 'MNO'[j - 13], o)); c.fill = grey; c.font = base; c.border = box
            c = wv.cell(r, 17, '=Q%d' % o)
        else:
            for j in (13, 14, 15, 16):
                c = wv.cell(r, j); c.fill = inp; c.font = blue; c.border = box
            c = wv.cell(r, 17, '=IF(M%d="",K%d,M%d)' % (r, r, r))
        c.font = base; c.border = box
        if x['copia']: wv.cell(r, 16).border = box
        for j in (14, 15): wv.cell(r, j).number_format = '0.00'
    dv = DataValidation(type='list', formula1="='Biblioteca Soki'!$A$2:$A$%d" % (nb + 1), allow_blank=True,
                        showErrorMessage=True, errorTitle='Código', error='Elige un código de la hoja "Biblioteca Soki".')
    wv.add_data_validation(dv)
    for r, x in enumerate(R, 2):
        if not x['copia']: dv.add('M%d' % r)
    wv.freeze_panes = 'E2'; wv.auto_filter.ref = 'A1:Q%d' % (n + 1)
    wv['M1'].comment = Comment('Celdas amarillas: elige la voz de Soki (vacío = queda como está).', 'Claude')
    wb.save(path)
    return R, B


def leer_planilla(path):
    """{clave: (ruta, desde, hasta)} de lo que quedó en la planilla (Nuevo o, en las copias, el del original)."""
    from openpyxl import load_workbook
    wb = load_workbook(path); B = {c: p for c, o, p, k in biblioteca()}
    ws = wb['Voces Nightmare']; rows = list(ws.iter_rows(min_row=2, values_only=True))
    por = {r[3][:-4]: r for r in rows if r[3]}
    out = {}
    for k, r in por.items():
        src = por[r[9]] if r[9] else r
        if src[12]: out[k] = (B[src[12]], src[13], src[14])
    return out


if __name__ == '__main__':
    R, B = armar(sys.argv[1])
    print(len(R), 'filas;', sum(1 for x in R if x['aviso'].startswith('MEZCLA')), 'mezclas;', len(B), 'en la biblioteca')
    for x in R:
        if x['aviso']: print(' ', x['clave'], x['aviso'], '| hoy', x['actual'])
