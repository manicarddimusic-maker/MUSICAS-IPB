#!/usr/bin/env python3
"""Mil Motivos Para Agradecer (Rachel Novaes) em dois tons, D e E, a partir dos PDFs do Cifra Club (30/12).
Lê as cifras e a letra direto do PDF (letra em máquina de escrever: uma coluna = um caractere), desenha uma folha limpa
por tom (2 colunas) e grava as cifras de cada folha em public/data/cifras/lavras.json, a letra em public/data/letras.json
e o item em dados/fonte.json (seção Músicas Lavras, 2 folhas, cada uma com o tom só dela).

Uso: python3 ferramentas/hinos-cifra/mil_motivos.py  &&  python3 scripts/gerar_catalogo.py
"""
import json, os, re, unicodedata
import pdfplumber
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTES = RAIZ + '/ferramentas/hinos-cifra/fontes/'
W, H = 1800, 2400
LAT = '/usr/share/fonts/truetype/liberation/'
F_CIFRA = RAIZ + '/node_modules/@fontsource/roboto-condensed/files/roboto-condensed-latin-700-normal.woff'
F_LETRA, F_TIT, F_TXT = LAT + 'LiberationMono-Regular.ttf', LAT + 'LiberationSans-Bold.ttf', LAT + 'LiberationSans-Regular.ttf'
LARANJA = (200, 121, 26); TINTA_HEX = 'c8791a'
CW = 4.91  # largura de um caractere da letra no PDF (pt)
TITULO = 'Mil Motivos Para Agradecer'
SUB = 'Rachel Novaes'
EXTRA = 'Composição de: Marcelo Novaes / Rachel Nogueira / Hananiel Eduardo Henklein'
TONS = [('D', 'mil-motivos-D.pdf', '/midias/lavras2/milmotivos-D-v1.png'), ('E', 'mil-motivos-E.pdf', '/midias/lavras2/milmotivos-E-v1.png')]


def ler_pdf(arq):
    """-> [coluna][linha] = dict(letra, cifras=[(coluna, texto)], top); linhas na ordem de leitura"""
    pg = pdfplumber.open(FONTES + arq).pages[0]
    chars = [c for c in pg.chars if c['top'] > 170]
    cols = []
    for a, b in ((0, 295), (295, 700)):
        cs = [c for c in chars if a <= c['x0'] < b]
        xb = min(c['x0'] for c in cs)
        linhas = {}
        for c in cs: linhas.setdefault(round(c['top'] / 3), []).append(c)
        out = []
        for t in sorted(linhas):
            L = sorted(linhas[t], key=lambda c: c['x0'])
            ch, cur, last, cx = [], '', 0, 0
            lt = ''
            for c in L:
                laranja = c['non_stroking_color'] != (0.0, 0.0, 0.0) and 'Bold' in c['fontname']
                if laranja:
                    if cur and c['x0'] - last > CW * 1.5: ch.append((cx, cur)); cur = ''
                    if not cur: cx = round((c['x0'] - xb) / CW)
                    cur += c['text']; last = c['x0']
                else:
                    lt = lt.ljust(round((c['x0'] - xb) / CW)) + c['text']
            if cur: ch.append((cx, cur))
            out.append(dict(letra=lt.strip(), col0=len(lt) - len(lt.lstrip()), cifras=ch, top=min(c['top'] for c in L)))
        cols.append(out)
    return cols


def montar(cols):
    """-> lista de blocos; cada bloco = lista de (letra, [(coluna, cifra)], 'junto'?)  — separados pelos vãos do PDF"""
    saida = []
    for col in cols:
        blocos, bloco, pend, ult = [], [], None, None
        for ln in col:
            if ult is not None and ln['top'] - ult > 15 and bloco:   # linha em branco no PDF
                blocos.append(bloco); bloco = []
            ult = ln['top']
            if ln['letra'].startswith('[') and ln['cifras']:        # [Intro] D2 G2  /  [Solo] A2 G2 A2
                bloco.append((ln['letra'], [(c + 0, t) for c, t in ln['cifras']], 'junto'))
                pend = None
            elif ln['letra'].startswith('['):
                bloco.append((ln['letra'], [], 'junto')); pend = None
            elif not ln['letra']:                                    # linha só de cifras
                if pend: bloco.append(('', pend, 'junto')); 
                pend = ln['cifras']
            else:
                bloco.append((ln['letra'], pend or [], None)); pend = None
        if pend: bloco.append(('', pend, 'junto'))
        if bloco: blocos.append(bloco)
        saida.append(blocos)
    return saida


def desenhar(tom, colunas, fs_l=30, fs_c=27, passo=70, vao=26, topo=440):
    img = Image.new('RGB', (W, H), (255, 255, 255)); d = ImageDraw.Draw(img)
    fl = ImageFont.truetype(F_LETRA, fs_l); fc = ImageFont.truetype(F_CIFRA, fs_c)
    cw = fl.getlength('M')
    x0, x_col2 = 110, 960
    d.text((x0, 150), TITULO, font=ImageFont.truetype(F_TIT, 62), fill=(25, 25, 25))
    fsub = ImageFont.truetype(F_TIT, 40)
    d.text((x0, 235), SUB, font=fsub, fill=LARANJA)
    d.line((x0, 285, x0 + fsub.getlength(SUB), 285), fill=LARANJA, width=4)
    d.text((x0, 345), EXTRA, font=ImageFont.truetype(F_TXT, 30), fill=(70, 70, 70), anchor='ls')
    entradas = []
    desloc = round(fs_l * 1.24)
    maior = 0
    for k, blocos in enumerate(colunas):
        x, y, primeiro = (x0 if k == 0 else x_col2), topo + 40, True
        for bloco in blocos:
            if not primeiro: y += vao
            primeiro = False
            for letra, acordes, junto in bloco:
                if junto:
                    base_l = base_c = y + desloc
                else:
                    base_c, base_l = y, y + desloc
                fim = -1e9
                if junto and letra.startswith('['):
                    # a cifra vem depois do rótulo, na mesma linha
                    pass
                for col, txt in acordes:
                    xc = max(x + col * cw, fim + 12); w = fc.getlength(txt); fim = xc + w
                    d.text((xc, base_c), txt, font=fc, fill=LARANJA, anchor='ls')
                    entradas.append([round(xc), round(base_c), round(w + 1), fs_c, txt, 'ffffff', TINTA_HEX])
                if letra:
                    d.text((x, base_l), letra, font=fl, fill=(110, 110, 110) if letra.startswith('[') else (30, 30, 30), anchor='ls')
                y += (desloc + 36 if not letra else round(passo * 0.62)) if junto else passo
        maior = max(maior, y)
    assert maior < H - 60, maior
    return img, entradas, maior


def texto_da_letra(colunas):
    t = ' '.join(l for col in colunas for b in col for (l, a, j) in b if l and not l.startswith('['))
    t = unicodedata.normalize('NFC', t).lower()
    return re.sub(r'\s+', ' ', re.sub(r'[^0-9a-zà-öø-ÿ]+', ' ', t)).strip()


def main():
    os.makedirs(RAIZ + '/public/midias/lavras2', exist_ok=True)
    pa = f'{RAIZ}/public/data/cifras/lavras.json'; J = json.load(open(pa))
    letras_txt = ''
    for tom, arq, caminho in TONS:
        colunas = montar(ler_pdf(arq))
        img, ent, fim = desenhar(tom, colunas)
        img.save(RAIZ + '/public' + caminho)
        J['folhas'][caminho] = {'w': W, 'h': H, 'f': 's', 'k': tom, 'c': ent}
        letras_txt = texto_da_letra(colunas)
        print(caminho, len(ent), 'cifras; fim em y =', fim)
    json.dump(J, open(pa, 'w'), ensure_ascii=False, separators=(',', ':'))
    # letra (busca por trecho)
    pl = f'{RAIZ}/public/data/letras.json'; L = json.load(open(pl)); L['lavras-mil-motivos-para-agradecer'] = letras_txt
    json.dump(L, open(pl, 'w'), ensure_ascii=False, separators=(',', ':'))
    # item
    pf = f'{RAIZ}/dados/fonte.json'; raw = open(pf).read(); F = json.loads(raw)
    F['lavras'] = [i for i in F['lavras'] if i['titulo'] != TITULO]
    F['lavras'].append({'titulo': TITULO, 'outrosTitulos': ['Rachel Novaes', 'Graças dou Jesus'],
                        'paginas': [{'img': c, 'nome': f'em {t}', 'tomProprio': True, 'tom': t} for t, a, c in TONS]})
    open(pf, 'w').write(json.dumps(F, ensure_ascii=False, indent=1) + ('\n' if raw.endswith('\n') else ''))


main()
