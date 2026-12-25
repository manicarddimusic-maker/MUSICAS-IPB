"""Hinos 86 e 213 do Novo Cântico refeitos a partir de fotos novas (25/12).

uso: python3 refazer_86_213.py <foto_86.jpg> <foto_213.jpg> [pasta_de_trabalho]

- 86: foto deitada (gira 90° p/ a direita), recorta a página, normaliza o fundo (limpar).
- 213: foto de duas páginas (326 e 327): cada página é desentortada com um cisalhamento vertical
  suave (o ângulo das pautas muda de cima para baixo) e recortada; as duas vão lado a lado.
- As cifras (posição, linha de base, largura, tamanho) são achadas como grupos de letras acima de cada pauta
  e recebem o texto na ordem em que estão impressas (listas CIF_86 / CIF_213, conferidas contra a foto).
Gera public/midias/nc/nc-086-1-v2.png e nc-213-1-v2.png e atualiza public/data/cifras/novocantico.json.
"""
import cv2, numpy as np, json, os, sys
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
FOTO86, FOTO213 = sys.argv[1], sys.argv[2]
TMP = sys.argv[3] if len(sys.argv) > 3 else '/tmp/nn'
os.makedirs(TMP, exist_ok=True)

CIF_86 = [['Eb','Bb','Eb7','Ab','Eb','Bb','Eb'],
          ['Eb','Ab/Eb','Eb','Ab','Bb','Bb6','Bb7','Eb'],
          ['Eb7','Ab','Eb','Cm','F','Bb'],
          ['Bb7','Eb','Bb','Eb7','Ab','Eb','Eb','Bb','Eb','Ab','Eb']]
CIF_213 = [['Eb','Ab/Eb','Eb','Ebsus4/9','Eb'],
           ['Bb7','Bb6','Bb7','Eb'],
           ['Ab/Eb','Eb','Ebsus4/9','Eb','Bb7','Bb6','Bb7'],
           ['Eb','Ab','Bb/Ab','Ab'],            # a palavra CORO fica de fora
           ['Eb','Bb','Ab/Bb','Bb'],
           ['Eb','Ab','Bb/Ab','Ab','Eb'],
           ['Eb','Bb','Ab/Bb','Bb6','Bb7','Eb/Bb','Bb7','Eb']]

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

def grupos(o, bandas, xr, hmin, hmax, gap):
    b = (o < 150).astype(np.uint8)*255
    l = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (45, 1)))
    b2 = cv2.subtract(b, cv2.dilate(l, np.ones((3, 1), np.uint8)))   # tira as linhas da pauta
    res = []
    for (y0, y1), (xa, xb) in zip(bandas, xr):
        n, _, st, _ = cv2.connectedComponentsWithStats(b2[y0:y1, xa:xb], 8)
        cs = sorted((st[i][0]+xa, st[i][1]+y0, st[i][2], st[i][3]) for i in range(1, n) if hmin <= st[i][3] <= hmax and st[i][2] <= 60)
        gs = []
        for c in cs:
            if gs and c[0]-(gs[-1][-1][0]+gs[-1][-1][2]) <= gap: gs[-1].append(c)
            else: gs.append([c])
        row = []
        for g in gs:
            x0 = min(c[0] for c in g); x1 = max(c[0]+c[2] for c in g)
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

# ---------- 86 ----------
a = cv2.rotate(cv2.imread(FOTO86), cv2.ROTATE_90_CLOCKWISE)
p86 = limpar(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)[58:2576, 116:1786])
r86 = grupos(p86, [(395, 478), (900, 985), (1420, 1495), (1925, 2012)], [(240, 1670)]*4, 17, 34, 9)
assert [len(r) for r in r86] == [7, 8, 6, 11], [len(r) for r in r86]
cap86 = float(np.median([yb-yt for r in r86 for (x, w, yt, yb) in r]))

# ---------- 213 ----------
a = cv2.cvtColor(cv2.imread(FOTO213), cv2.COLOR_BGR2GRAY)
L = limpar(desentortar(a[:, :1290], [(700, -2.5), (1150, -2.0), (1575, -1.75)], 128), 0.82, 0.40)
R = limpar(desentortar(a[:, 1290:], [(420, 0), (820, 0), (1150, -1.75), (1500, -3.0)], 128), 0.82, 0.40)
Lc = L[190:1925, 110:1236]; Rc = R[150:1885, 20:1130]
Lc[1690:, :45] = 255; Rc[1690:, :45] = 255                     # canto escuro da capa
p213 = np.hstack([Lc, np.full((1735, 30), 255, np.uint8), Rc])
bandas = [(272, 309), (755, 792), (1235, 1274), (35, 90), (525, 570), (865, 908), (1225, 1265)]
xr = [(150, 1126)]*3 + [(1180, 2266)]*4
r213 = grupos(p213, bandas, xr, 11, 26, 4)
r213[3] = [g for g in r213[3] if abs(g[0]-1536) > 20]            # palavra CORO
assert [len(r) for r in r213] == [len(t) for t in CIF_213], [len(r) for r in r213]
cap213 = float(np.median([yb-yt for r in r213 for (x, w, yt, yb) in r if w < 30]))

# ---------- grava ----------
M = os.path.join(RAIZ, 'public/midias/nc')
salvar(p86, os.path.join(M, 'nc-086-1-v2.png')); salvar(p213, os.path.join(M, 'nc-213-1-v2.png'))
J = os.path.join(RAIZ, 'public/data/cifras/novocantico.json')
d = json.load(open(J))
for velho in ('/midias/nc/nc-086-1.png', '/midias/nc/nc-213-1.png'): d['folhas'].pop(velho, None)
d['folhas']['/midias/nc/nc-086-1-v2.png'] = dict(w=p86.shape[1], h=p86.shape[0], f='s', k='Eb', c=entradas(r86, CIF_86, cap86))
d['folhas']['/midias/nc/nc-213-1-v2.png'] = dict(w=p213.shape[1], h=p213.shape[0], f='s', k='Eb', c=entradas(r213, CIF_213, cap213))
open(J, 'w').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
print('86', p86.shape, 'cap', cap86, '| 213', p213.shape, 'cap', cap213)
