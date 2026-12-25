"""Jesus é o Centro (Lavras): folhas 1 e 2 viram uma folha só, em 2 colunas; a folha 3 (teclados) sai.
Coluna esquerda = folha 1 no mesmo lugar (os traços de caneta antigos continuam valendo);
coluna direita = folha 2 deslocada DX para a direita. As cifras trocáveis acompanham o deslocamento."""
import cv2, numpy as np, json, os
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
M = os.path.join(RAIZ, 'public/midias/lavras2')
P1, P2 = '/midias/lavras2/jesuscentro-1.jpg', '/midias/lavras2/jesuscentro-2.jpg'
NOVO = '/midias/lavras2/jesuscentro-2col-v1.jpg'
DX = 1200
a = cv2.imread(RAIZ+'/public'+P1, 0); b = cv2.imread(RAIZ+'/public'+P2, 0)
H, W = a.shape
C = np.full((H, W), 255, np.uint8)
C[:, :1300] = a[:, :1300]                      # tira o logo do Cifra Club (canto direito da folha 1)
C[:, 1300:] = 255
C[:, 100+DX:1240+DX] = b[:, 100:1240]
C[330:3250, 1283:1286] = 215                    # filete entre as colunas
cv2.imwrite(M+'/jesuscentro-2col-v1.jpg', C, [cv2.IMWRITE_JPEG_QUALITY, 90])
J = RAIZ+'/public/data/cifras/lavras.json'
d = json.load(open(J)); F = d['folhas']
c1 = F[P1]['c']; c2 = [[e[0]+DX, *e[1:]] for e in F[P2]['c']]
assert max(e[0]+e[2] for e in c1) < 1300 and max(e[0]+e[2] for e in c2) < W-40
F[NOVO] = {**{k: v for k, v in F[P1].items() if k != 'c'}, 'c': c1+c2}
for velho in (P1, P2, '/midias/lavras2/jesuscentro-3.jpg'): F.pop(velho, None)
open(J, 'w').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
print(W, H, len(c1), len(c2))
