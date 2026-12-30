"""Hinos 23, 67 e 368 do Novo Cântico refeitos a partir de fotos novas (30/12).

uso: python3 refazer_23_67_368.py <foto_23.jpg> <foto_67.jpg> <foto_368.jpg>

(as fotos têm a orientação EXIF aplicada antes: PIL.ImageOps.exif_transpose)

- 23 e 67: página desentortada com um cisalhamento vertical suave (ângulo medido pelas pautas, de cima para baixo),
  fundo normalizado (limpar) e recorte.
- 368: foto de duas páginas, com a página direita bem ondulada. Cada pauta é seguida da esquerda para a direita
  (casamento de "pente" de 5 linhas) e a página é remapeada para que todas fiquem retas (dewarp).
  O quadro com a biografia do autor (sem cifras) fica de fora; as duas páginas vão lado a lado.
- As cifras (posição, linha de base, largura, tamanho) são achadas como grupos de letras acima de cada pauta
  e recebem o texto na ordem em que estão impressas (listas CIF_*, conferidas contra as fotos).
Gera public/midias/nc/nc-023-1-v2.png, nc-067-1-v2.png e nc-368-1-v2.png e atualiza public/data/cifras/novocantico.json.
"""
import cv2, numpy as np, json, os, sys
from scipy.ndimage import gaussian_filter1d
from PIL import Image, ImageOps

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
F23, F67, F368 = sys.argv[1:4]


def carrega(caminho):
    return np.array(ImageOps.exif_transpose(Image.open(caminho)).convert('L'))


CIF_23 = [['G7', 'Cm', 'Bb/D', 'Cm/Eb', 'Cm', 'Bm', 'Bm6', 'Ab', 'Eb/Bb', 'Bb', 'Eb', 'G7/D'],
          ['Cm', 'G7/D', 'Cm/Eb', 'Fm11', 'Fm6', 'Cm/Eb', 'Fm6', 'Cm/G', 'G', 'G7', 'Cm'],
          ['Cm', 'Bb', 'Eb', 'G7/D', 'Cm', 'Gm/D', 'D7', 'Gm', 'G7'],
          ['Cm', 'G7/D', 'Cm/Eb', 'Fm11', 'Fm6', 'Cm/Eb', 'Fm6', 'Cm/G', 'G', 'G7', 'Cm']]
CIF_67 = [['F', 'Bb', 'Bbm6', 'F', 'C6', 'C7', 'F'],
          ['Bb', 'Bb6', 'Bdim', 'F', 'Dm7', 'G', 'G7/9', 'G6', 'G7', 'C', 'C5aum'],
          ['F', 'Bb', 'Bbm6', 'F', 'C6', 'C7', 'C#dim', 'Dm'],
          ['Bb', 'Bb6', 'Bdim', 'F/C', 'F/Eb', 'D5aum', 'D7', 'G', 'C7', 'F', 'Bb', 'F']]
CIF_368 = [['C', 'C/E', 'G', 'C'],
           ['F', 'F/C', 'C', 'G', 'G7'],
           ['C', 'F/C', 'C', 'C/E', 'F6', 'C/G', 'G7', 'C'],
           ['C', 'C9/11', 'C', 'C/E', 'F', 'F9', 'F'],            # a palavra CORO fica de fora
           ['C', 'F/C', 'C', 'G', 'C', 'C9/11', 'C', 'C/E'],
           ['F', 'F9', 'F', 'C', 'C/E', 'F6', 'C/G', 'G7', 'C']]


def limpar(g, pb=0.80, pp=0.38):
    g = g.astype(np.float32)
    k = max(31, (min(g.shape)//12) | 1)
    fundo = cv2.morphologyEx(g, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
    fundo = cv2.GaussianBlur(fundo, (0, 0), k/3)
    n = np.clip(g/np.maximum(fundo, 1), 0, 1.2)
    return (np.clip((n-pp)/(pb-pp), 0, 1)*255).astype(np.uint8)


def desentortar(o, pontos, fill=255):
    """cisalhamento vertical suave: pontos = [(y, ângulo)] medidos nas pautas"""
    h, w = o.shape
    ys = np.array([p[0] for p in pontos], float); an = np.array([p[1] for p in pontos], float)
    s = np.tan(np.radians(np.interp(np.arange(h), ys, an)))
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    return cv2.remap(o, X, Y+(s[:, None].astype(np.float32))*(X-w/2), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=fill)


def seguir_pauta(gl, x0, x1, yc, sp, larg=28, passo=14, jan=16):
    """segue o centro de uma pauta (5 linhas, espaçamento sp) de x0 a x1 por casamento de pente"""
    escuro = 255-gl.astype(np.float32)
    xs, ys = [], []; slope = 0.0; y = float(yc); x = x0
    while x+larg <= x1:
        pr = gaussian_filter1d(escuro[:, x:x+larg].mean(1), 1.0)
        pred = y+slope*passo; melhor = None
        for c in np.arange(pred-jan, pred+jan+0.01, 0.5):
            s = sum(np.interp(c+k*sp, np.arange(len(pr)), pr) for k in (-2, -1, 0, 1, 2))
            if melhor is None or s > melhor[0]: melhor = (s, c)
        c = melhor[1]
        slope = 0.5*slope+0.5*(c-y)/passo if xs else 0.0
        y = c; xs.append(x+larg/2); ys.append(c); x += passo
    return np.array(xs), np.array(ys)


def dewarp(gl, x0, x1, centros, sp, sig):
    """deixa retas as pautas de uma página (remapeamento vertical suave entre as pautas)"""
    h, w = gl.shape
    trs = []
    for c in centros:
        xs, ys = seguir_pauta(gl, x0, x1, c, sp)
        trs.append(gaussian_filter1d(ys, sig, mode='nearest'))
    trs = np.array(trs); ref = trs.mean(1)
    X = np.arange(w, dtype=np.float32); Y = np.arange(h, dtype=np.float32)
    offx = np.stack([np.interp(X, xs, t-r) for t, r in zip(trs, ref)])
    mapy = np.empty((h, w), np.float32)
    for x in range(w): mapy[:, x] = Y+np.interp(Y, ref, offx[:, x])
    return cv2.remap(gl, np.tile(X, (h, 1)), mapy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=255)


def grupos(o, bandas, xr, hmin, hmax, gap, wmin=6):
    b = (o < 150).astype(np.uint8)*255
    l = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (45, 1)))
    b2 = cv2.subtract(b, cv2.dilate(l, np.ones((3, 1), np.uint8)))   # tira as linhas da pauta
    res = []
    for (y0, y1), (xa, xb), g_ in zip(bandas, xr, gap):
        n, _, st, _ = cv2.connectedComponentsWithStats(b2[y0:y1, xa:xb], 8)
        cs = sorted((st[i][0]+xa, st[i][1]+y0, st[i][2], st[i][3]) for i in range(1, n) if hmin <= st[i][3] <= hmax and st[i][2] <= 60)
        gs = []
        for c in cs:
            if gs and c[0]-(gs[-1][-1][0]+gs[-1][-1][2]) <= g_: gs[-1].append(c)
            else: gs.append([c])
        row = []
        for g in gs:
            x0 = min(c[0] for c in g); x1 = max(c[0]+c[2] for c in g)
            if x1-x0 < wmin: continue                      # risquinhos (barras de compasso etc.)
            row.append((int(x0), int(x1-x0), int(min(c[1] for c in g)), int(np.median([c[1]+c[3] for c in g]))))
        res.append(row)
    return res


def salvar(o, caminho):
    q = (np.round(o/17.0)*17).astype(np.uint8)          # 16 tons de cinza: PNG bem menor, olho não nota
    cv2.imwrite(caminho, q, [cv2.IMWRITE_PNG_COMPRESSION, 9])


def entradas(rows, listas, cap):
    fs = round(cap/0.711, 1); out = []
    for row, tx in zip(rows, listas):
        assert len(row) == len(tx), (len(row), len(tx), row, tx)
        for (x, w, yt, yb), t in zip(row, tx): out.append([x, yb, w, fs, t])
    return out


def altura(rows):
    return float(np.median([yb-yt for r in rows for (x, w, yt, yb) in r if w < 40]))


# ---------- 23 ----------
g = carrega(F23)
p23 = limpar(desentortar(g, [(500, 4.2), (700, 3.0), (900, 2.5), (1300, -0.25), (1700, -1.25), (1900, -1.9), (2100, -3.25), (2300, -3.75)], 128))[140:2570, 235:1830]
r23 = grupos(p23, [(345, 420), (830, 920), (1360, 1450), (1900, 2010)], [(100, 1595)]*4, 18, 48, [11, 6, 11, 11])
assert [len(r) for r in r23] == [len(t) for t in CIF_23], [len(r) for r in r23]

# ---------- 67 ----------
g = carrega(F67)
p67 = limpar(desentortar(g, [(500, -3.5), (700, -2.0), (900, -1.0), (1100, -0.5), (1300, 0.25), (1700, 1.0), (1850, 1.9), (1950, 1.8), (2100, 1.25), (2300, 2.75)], 128))[20:2440, 290:1875]
r67 = grupos(p67, [(385, 445), (880, 945), (1385, 1455), (1880, 1950)], [(150, 1450), (150, 1585), (150, 1585), (150, 1500)], 17, 48, [8]*4, wmin=8)
assert [len(r) for r in r67] == [len(t) for t in CIF_67], [len(r) for r in r67]

# ---------- 368 ----------
gl = limpar(carrega(F368))
L = dewarp(gl, 100, 1240, [469, 748, 1035, 1316, 1608], 12, 6)
R = dewarp(gl, 1440, 2440, [225, 424, 607, 814, 994, 1212], 11.8, 3)
R = desentortar(R, [(1240, 0), (1330, -2.4), (1500, -3.2), (1750, -4.4), (1930, -4.8)], 255)   # (só pra a página ficar reta)
Lc = L[110:1932, 30:1250]
Rc = np.full((1822, 1080), 255, np.uint8); Rr = R[90:1290, 1390:2470]; Rc[:Rr.shape[0]] = Rr    # sem o quadro da biografia
p368 = np.hstack([Lc, np.full((1822, 30), 255, np.uint8), Rc])
bandas = [(290, 345), (850, 905), (1430, 1485), (80, 135), (440, 495), (800, 855)]
xr = [(150, 1190), (150, 1190), (100, 1190)] + [(1370, 2330)]*3
r368 = grupos(p368, bandas, xr, 12, 48, [7]*6)
assert [len(r) for r in r368] == [len(t) for t in CIF_368], [len(r) for r in r368]

# ---------- grava ----------
M = os.path.join(RAIZ, 'public/midias/nc')
salvar(p23, os.path.join(M, 'nc-023-1-v2.png')); salvar(p67, os.path.join(M, 'nc-067-1-v2.png')); salvar(p368, os.path.join(M, 'nc-368-1-v2.png'))
J = os.path.join(RAIZ, 'public/data/cifras/novocantico.json')
d = json.load(open(J))
for velho in ('/midias/nc/nc-023-1.png', '/midias/nc/nc-067-1.png', '/midias/nc/nc-368-1.png'): d['folhas'].pop(velho, None)
d['folhas']['/midias/nc/nc-023-1-v2.png'] = dict(w=p23.shape[1], h=p23.shape[0], f='s', k='Cm', c=entradas(r23, CIF_23, altura(r23)))
d['folhas']['/midias/nc/nc-067-1-v2.png'] = dict(w=p67.shape[1], h=p67.shape[0], f='s', k='F', c=entradas(r67, CIF_67, altura(r67)))
d['folhas']['/midias/nc/nc-368-1-v2.png'] = dict(w=p368.shape[1], h=p368.shape[0], f='s', k='C',
                                                 c=entradas(r368[:3], CIF_368[:3], altura(r368[:3]))+entradas(r368[3:], CIF_368[3:], altura(r368[3:])))
open(J, 'w').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
print('23', p23.shape, '| 67', p67.shape, '| 368', p368.shape)
