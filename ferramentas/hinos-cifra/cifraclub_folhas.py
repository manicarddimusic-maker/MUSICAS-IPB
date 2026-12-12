#!/usr/bin/env python3
"""Folhas limpas (letra + cifras) refeitas a partir de cifras do Cifra Club, no tom original, prontas para a troca de tom.
Pedido do Guilherme (12/12): inserir "O Primeiro Natal" (hino 231, tom A) e "Gênesis" (Projeto Sola, tom D).

Gera  public/midias/h231_cifraclub_v1.png  e  public/midias/genesis_cifraclub_v1.png
e grava as cifras de cada folha (posição de cada cifra) nos arquivos public/data/cifras/<seção>.json das seções
onde a música entra; também acrescenta a letra em public/data/letras.json (busca por trecho).
As colunas (em qual letra cai cada cifra) foram lidas dos PDFs do Cifra Club (letra em máquina de escrever, uma coluna = um caractere).
As linhas que o Cifra Club quebrou por falta de espaço foram juntadas de novo.
Fontes: Roboto Condensed 700 (a mesma que o app usa para desenhar cifras), Liberation Mono/Sans.

Uso: python3 ferramentas/hinos-cifra/cifraclub_folhas.py
"""
import json, os, re, unicodedata
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 1800, 2400
LAT = '/usr/share/fonts/truetype/liberation/'
F_CIFRA = RAIZ + '/node_modules/@fontsource/roboto-condensed/files/roboto-condensed-latin-700-normal.woff'
F_LETRA = LAT + 'LiberationMono-Regular.ttf'
F_TIT = LAT + 'LiberationSans-Bold.ttf'
F_TXT = LAT + 'LiberationSans-Regular.ttf'
LARANJA = (200, 121, 26)
TINTA_HEX = 'c8791a'

# ---------------------------------------------------------------- dados (cada linha: (letra, [(coluna, cifra)...]))
N231 = {
    'arquivo': '/midias/h231_cifraclub_v1.png',
    'titulo': 'Hino 231 - O Primeiro Natal',
    'sub': 'Hinário Novo Cântico',
    'extra': None,
    'tom': 'A',
    'colunas': 1,
    'fs_l': 30, 'fs_c': 27, 'passo': 82, 'vao': 30, 'topo': 345,
    'blocos': [
        [('Eis que um anjo proclamou o primeiro Natal', [(11, 'A'), (22, 'C#m'), (31, 'D'), (39, 'A')]),
         ('A uns pobres pastores ao pé de Belém', [(6, 'F#m'), (17, 'E'), (26, 'D'), (34, 'A')]),
         ('Que, nos campos, a guardar seu rebanho, afinal', [(9, 'F#m'), (24, 'C#m'), (34, 'D'), (39, 'A')]),
         ('Suportavam, da noite, o frio também', [(5, 'F#m'), (16, 'E'), (25, 'D'), (33, 'A')])],
        [('Natal! Natal! Natal! Natal!', [(0, 'E'), (2, 'A'), (9, 'C#m'), (16, 'D'), (23, 'A')]),
         ('É vindo ao mundo o Rei divinal!', [(0, 'F#m'), (12, 'E'), (20, 'D'), (28, 'A')])],
        [('De repente, lá no céu, linda estrela surgiu', [(5, 'A'), (18, 'C#m'), (31, 'D'), (40, 'A')]),
         ('E no oriente brilhou com estranho fulgor', [(8, 'F#m'), (17, 'E'), (28, 'D'), (41, 'A')]),
         ('Veio à terra forte luz que do céu lhe caiu', [(7, 'F#m'), (20, 'C#m'), (31, 'D'), (39, 'A')]),
         ('Muitas noites, ainda, em fulgente esplendor', [(7, 'F#m'), (17, 'E'), (29, 'D'), (44, 'A')])],
        [('Tal estrela apareceu e os magos guiou', [(6, 'A'), (17, 'C#m'), (26, 'D'), (35, 'A')]),
         ('Pela estrada a Belém, rumo certo os conduz', [(7, 'F#m'), (18, 'E'), (28, 'D'), (40, 'A')]),
         ('E chegando ali, por fim, a estrela parou', [(5, 'F#m'), (21, 'C#m'), (30, 'D'), (41, 'A')]),
         ('Mesmo acima da casa em que estava Jesus', [(7, 'F#m'), (16, 'E'), (30, 'D'), (37, 'A')])],
        [('E os magos, com afã e sublime temor', [(5, 'A'), (16, 'C#m'), (24, 'D'), (32, 'A')]),
         ('Os joelhos dobraram naquele lugar', [(5, 'F#m'), (14, 'E'), (23, 'D'), (31, 'A')]),
         ('Para ofertas liberais, e de raro valor', [(6, 'F#m'), (18, 'C#m'), (29, 'D'), (36, 'A')]),
         ('Qual incenso, ouro e mirra, ao Menino entregar', [(7, 'F#m'), (22, 'E'), (34, 'D'), (39, 'A')])],
        [('E como eles, vimos nós, com intenso fervor', [(7, 'A'), (19, 'C#m'), (30, 'D'), (39, 'A')]),
         ('Dar louvores sinceros a quem nos amou', [(7, 'F#m'), (17, 'E'), (25, 'D'), (35, 'A')]),
         ('Adorar de coração o Supremo Senhor', [(3, 'F#m'), (15, 'C#m'), (23, 'D'), (31, 'A')]),
         ('Que, morrendo na cruz, nossas almas salvou!', [(7, 'F#m'), (18, 'E'), (31, 'D'), (40, 'A')])],
    ],
    # seção -> cifras gravadas em public/data/cifras/<seção>.json
    'secoes': ['hinos', 'novocantico', 'lavras'],
    # id do item -> como entra a letra na busca por trecho (item novo = cria; item que já existe = acrescenta)
    'letras': ['hino-231', 'nc-231', 'lavras-o-primeiro-natal'],
}

PAZ = [('Paz na terra entre os homens', [(7, 'G'), (22, 'D')]),
       ('A quem ele quer bem', [(6, 'A'), (17, 'Bm')]),
       ('Paz na terra entre os homens', [(7, 'G'), (22, 'Bm')]),
       ('A quem ele quer bem', [(6, 'A'), (12, 'G'), (17, 'D')])]
PAZ_FIM = PAZ[:3] + [('A quem Ele quer bem', [(6, 'A'), (12, 'G'), (17, 'D')])]
INTRO = ('[Intro]', [(8, 'G'), (11, 'D'), (14, 'A'), (17, 'Bm'), (21, 'G'), (24, 'D'), (27, 'A'), (30, 'D')], 'junto')
SOLO = ('[Solo Intro]', [], 'junto')

GENESIS = {
    'arquivo': '/midias/genesis_cifraclub_v1.png',
    'titulo': 'Gênesis',
    'sub': 'Projeto Sola',
    'extra': 'Composição de: Guilherme Andrade',
    'tom': 'D',
    'colunas': 2,
    'fs_l': 36, 'fs_c': 32, 'passo': 104, 'vao': 44, 'topo': 450,
    'blocos': [
        [INTRO, SOLO],
        [('Trago boas notícias', [(1, 'D'), (8, 'A/C#'), (16, 'Bm')]),
         ('De paz e alegria', [(3, 'G'), (13, 'Bm')]),
         ('Vos nasceu o Salvador', [(6, 'G'), (19, 'Bm')]),
         ('Que é Cristo o Senhor', [(6, 'A'), (13, 'G'), (19, 'D')])],
        [('Toda sua majestade', [(1, 'D'), (6, 'A/C#'), (14, 'Bm')]),
         ('A manjedoura acolheu', [(2, 'G'), (17, 'Bm')]),
         ('Para reescrever a nossa história', [(4, 'G'), (25, 'Bm')]),
         ('O menino Deus', [(4, 'A'), (7, 'G'), (12, 'D')])],
        PAZ,
        'COLUNA',
        [('Numa noite escura', [(2, 'D'), (7, 'A/C#'), (14, 'Bm')]),
         ('Veio ao mundo a luz dos homens', [(7, 'G'), (25, 'Bm')]),
         ('A esperança e ancora da alma', [(5, 'G'), (24, 'Bm')]),
         ('Que a estrela anunciou', [(5, 'A'), (15, 'G'), (22, 'D')])],
        [('O messias prometido', [(1, 'D'), (6, 'A/C#'), (15, 'Bm')]),
         ('Profeta, rei de justiça', [(3, 'G'), (20, 'Bm')]),
         ('Sacerdote para sempre', [(4, 'G'), (16, 'Bm')]),
         ('Jesus Cristo, o Senhor', [(6, 'A'), (14, 'G'), (22, 'D')])],
        PAZ,
        PAZ_FIM,
    ],
    'secoes': ['lavras', 'palavra'],
    'letras': ['lavras-genesis-projeto-sola', 'palavra-genesis-projeto-sola'],
}


# ---------------------------------------------------------------- desenho
def desenhar(S):
    img = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    fl = ImageFont.truetype(F_LETRA, S['fs_l'])
    fc = ImageFont.truetype(F_CIFRA, S['fs_c'])
    cw = fl.getlength('M')
    ft = ImageFont.truetype(F_TIT, 62)
    fsub = ImageFont.truetype(F_TIT, 40)
    x0 = 190 if S['colunas'] == 1 else 110
    x_col2 = 960
    d.text((x0, 150), S['titulo'], font=ft, fill=(25, 25, 25))
    d.text((x0, 235), S['sub'], font=fsub, fill=LARANJA)
    d.line((x0, 285, x0 + fsub.getlength(S['sub']), 285), fill=LARANJA, width=4)
    if S['extra']:
        d.text((x0, 345), S['extra'], font=ImageFont.truetype(F_TXT, 32), fill=(70, 70, 70), anchor='ls')
    entradas = []
    desloc = round(S['fs_l'] * 1.24)  # da linha de base da cifra à da letra
    y = S['topo']
    x = x0
    maior_y = 0
    primeiro = True
    for bloco in S['blocos']:
        if bloco == 'COLUNA':  # passa para a segunda coluna
            maior_y = max(maior_y, y)
            x, y, primeiro = x_col2, S['topo'], True
            continue
        if not primeiro:
            y += S['vao']
        primeiro = False
        for lin in bloco:
            letra, acordes = lin[0], lin[1]
            junto = len(lin) > 2 and lin[2] == 'junto'  # cifras na mesma linha do texto (ex.: [Intro])
            if junto:
                base_l = y + desloc
                base_c = base_l
            else:
                base_c = y
                base_l = y + desloc
            fim = -1e9
            for col, txt in acordes:
                xc = max(x + col * cw, fim + 12)  # não deixa duas cifras coladas
                w = fc.getlength(txt)
                fim = xc + w
                d.text((xc, base_c), txt, font=fc, fill=LARANJA, anchor='ls')
                entradas.append([round(xc), round(base_c), round(w + 1), S['fs_c'], txt, 'ffffff', TINTA_HEX])
            d.text((x, base_l), letra, font=fl, fill=(30, 30, 30), anchor='ls')
            y += round(S['passo'] * 0.62) if junto else S['passo']
    maior_y = max(maior_y, y)
    assert maior_y < H - 60, maior_y
    # a linha mais comprida tem que caber na coluna
    return img, entradas, maior_y


# ---------------------------------------------------------------- gravação
def gravar_cifras(secao, caminho_img, folha):
    p = f'{RAIZ}/public/data/cifras/{secao}.json'
    J = json.load(open(p))
    J['folhas'][caminho_img] = folha
    json.dump(J, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))


def texto_da_letra(S):
    linhas = []
    for bloco in S['blocos']:
        if bloco == 'COLUNA':
            continue
        for lin in bloco:
            if lin[0].startswith('['):
                continue
            linhas.append(lin[0])
    t = unicodedata.normalize('NFC', ' '.join(linhas)).lower()
    t = re.sub(r'[^0-9a-zà-öø-ÿ]+', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def gravar_letras(S):
    p = f'{RAIZ}/public/data/letras.json'
    L = json.load(open(p))
    t = S['titulo'].lower() if False else ''
    texto = texto_da_letra(S)
    for ident in S['letras']:
        atual = L.get(ident)
        if atual and texto in atual:
            continue  # já está (rodou antes)
        L[ident] = (atual + ' | ' + texto) if atual else texto
    json.dump(L, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))


def main():
    for S in (N231, GENESIS):
        img, entradas, fim = desenhar(S)
        img.save(RAIZ + '/public' + S['arquivo'])
        folha = {'w': W, 'h': H, 'f': 's', 'k': S['tom'], 'c': entradas}
        for secao in S['secoes']:
            gravar_cifras(secao, S['arquivo'], folha)
        gravar_letras(S)
        print(S['arquivo'], len(entradas), 'cifras; fim em y =', fim)


main()
