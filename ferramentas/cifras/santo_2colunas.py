"""Santo (Pasta de Louvor, Lavras): folhas 65 e 66 viram uma folha só, em 2 colunas (cada folha reduzida a S).
As cifras trocáveis são levadas junto (posição, largura e tamanho × S)."""
import cv2, numpy as np, json, os
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
P1, P2 = '/midias/lavras2/louvor-065.jpg', '/midias/lavras2/louvor-066.jpg'
NOVO = '/midias/lavras2/santo-2col-v1.jpg'
S, W, H = 0.56, 2481, 1860
XC, YC = 170, 160                    # canto do conteúdo nas folhas originais
X1, X2, Y0 = 50, 50+int(round((2104-170)*S))+110, 70
a = cv2.imread(RAIZ+'/public'+P1, 0); b = cv2.imread(RAIZ+'/public'+P2, 0)
for im in (a, b): im[:260, 1950:] = 255                          # número da folha (65 / 66)
def reduz(im, x0, x1, y0, y1): return cv2.resize(im[y0:y1, x0:x1], None, fx=S, fy=S, interpolation=cv2.INTER_AREA)
c1 = reduz(a, XC-10, 2200, YC-10, 3240); c2 = reduz(b, XC-10, 2200, YC-10, 3240)
C = np.full((H, W), 255, np.uint8)
def cola(c, x, y): C[y:y+c.shape[0], x:x+c.shape[1]] = np.minimum(C[y:y+c.shape[0], x:x+c.shape[1]], c)
ox1, ox2 = X1-int(round(10*S)), X2-int(round(10*S)); oy = Y0-int(round(10*S))
assert ox2+c2.shape[1] <= W+0 and oy+c2.shape[0] <= H, (ox2+c2.shape[1], oy+c2.shape[0])
cola(c1, ox1, oy); cola(c2, ox2, oy)
sx = X2-55
C[120:H-120, sx:sx+3] = 215
cv2.imwrite(RAIZ+'/public'+NOVO, C, [cv2.IMWRITE_JPEG_QUALITY, 90])
J = RAIZ+'/public/data/cifras/lavras.json'
d = json.load(open(J)); F = d['folhas']
def leva(c, X):
    return [[round((e[0]-XC)*S+X, 1), round((e[1]-YC)*S+Y0, 1), round(e[2]*S, 1), round(e[3]*S, 1), *e[4:]] for e in c]
c = leva(F[P1]['c'], X1)+leva(F[P2]['c'], X2)
F[NOVO] = {**{k: v for k, v in F[P1].items() if k not in ('c', 'w', 'h')}, 'w': W, 'h': H, 'c': c}
for velho in (P1, P2): F.pop(velho, None)
open(J, 'w').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
print(len(c), 'cifras; colunas em', ox1, ox2)
