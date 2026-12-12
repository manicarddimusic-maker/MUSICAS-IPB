#!/usr/bin/env python3
"""Hino 266 (Rude Cruz) em Mi: folha refeita limpa (letra + cifras) com as cifras da folha em Sol já passadas para Mi.
Pedido do Guilherme (11/12): uma versão fixa em Mi, sem precisar trocar o tom; a troca de tom continua funcionando nela.

Gera  public/midias/h266_mi_v1.png  e  grava as cifras dessa folha em public/data/cifras/hinos.json (tom E).
As colunas (em qual letra cai cada cifra) foram lidas da folha original em Sol.
Fontes: Roboto Condensed 700 (@fontsource, a mesma que o app usa para desenhar cifras), Liberation Mono/Sans.
"""
import json, os
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAIDA = '/midias/h266_mi_v1.png'
W, H = 1800, 2400
LAT = '/usr/share/fonts/truetype/liberation/'
F_CIFRA = RAIZ + '/node_modules/@fontsource/roboto-condensed/files/roboto-condensed-latin-700-normal.woff'
F_LETRA = LAT + 'LiberationMono-Regular.ttf'
F_TIT = LAT + 'LiberationSans-Bold.ttf'
LARANJA = (200, 121, 26)
TINTA_HEX = 'c8791a'
FS_L, FS_C = 29, 26

# G -> E (3 semitons abaixo), escrito como se escreve em Mi (sustenidos)
PARA_MI = {'G': 'E', 'G°': 'E°', 'C/G': 'A/E', 'G7': 'E7', 'C': 'A', 'E7/B': 'C#7/G#', 'A7': 'F#7', 'D': 'B', 'D7': 'B7',
           'C/D': 'A/B', 'Am': 'F#m', 'D7/F#': 'B7/D#', 'G7/F': 'E7/D', 'C/E': 'A/C#', 'Cm/Eb': 'Am/C'}

# (letra, [(coluna, cifra em Sol)...])  — em branco = separa as estrofes
ESTROFES = [
    [('Rude cruz se erigiu', [(5, 'G'), (11, 'G°'), (14, 'C/G'), (18, 'G'), (21, 'G7')]),
     ('Dela o dia fugiu', [(7, 'C'), (10, 'E7/B'), (16, 'A7')]),
     ('Como emblema de vergonha e dor', [(8, 'D'), (16, 'D7'), (28, 'G'), (33, 'D7')]),
     ('Mas eu sei que na cruz,', [(7, 'G'), (12, 'G°'), (15, 'C/G'), (19, 'G'), (22, 'G7')]),
     ('Nesse dia Jesus', [(5, 'C'), (8, 'E7/B'), (13, 'A7')]),
     ('Deu a vida por mim, pecador', [(6, 'D'), (16, 'D7'), (25, 'G'), (32, 'C/D')])],
    [('Sim, eu amo a mensagem da cruz', [(8, 'Am'), (17, 'D7/F#'), (26, 'G'), (30, 'G7')]),
     ('Seu triunfo meu gozo será!', [(6, 'C'), (24, 'G'), (27, 'D7')]),
     ('Pois um dia em lugar de uma cruz', [(9, 'G'), (17, 'G7/F'), (26, 'C/E'), (31, 'Cm/Eb')]),
     ('A coroa Jesus me dará!', [(3, 'G'), (10, 'D7'), (19, 'G'), (26, 'C/D')])],
    [('Desde a glória dos céus', [(7, 'G'), (14, 'G°'), (16, 'C/G'), (20, 'G'), (23, 'G7')]),
     ('O Cordeiro de Deus', [(6, 'C'), (10, 'E7/B'), (16, 'A7')]),
     ('Ao Calvário humilhante baixou', [(7, 'D'), (17, 'D7'), (28, 'G'), (32, 'D7')]),
     ('Nessa cruz, para mim', [(6, 'G'), (12, 'G°'), (15, 'C/G'), (18, 'G'), (21, 'G7')]),
     ('Há mistério sem fim,', [(6, 'C'), (11, 'E7/B'), (16, 'A7')]),
     ('Porque nela Jesus me salvou', [(6, 'D'), (15, 'D7'), (24, 'G'), (30, 'C/D')])],
    [('Nessa cruz padeceu', [(6, 'G'), (11, 'G°'), (14, 'C/G'), (17, 'G'), (20, 'G7')]),
     ('Desprezado morreu', [(6, 'C'), (10, 'E7/B'), (16, 'A7')]),
     ('Meu Jesus, para dar-me perdão', [(7, 'D'), (17, 'D7'), (27, 'G'), (32, 'D7')]),
     ('Eu me alegro na cruz', [(7, 'G'), (11, 'G°'), (14, 'C/G'), (17, 'G'), (20, 'G7')]),
     ('Dela vem graça e luz', [(6, 'C'), (11, 'E7/B'), (16, 'A7')]),
     ('Para minha santificação', [(6, 'D'), (14, 'D7'), (20, 'G'), (25, 'C/D')])],
]


def main():
    img = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    fl = ImageFont.truetype(F_LETRA, FS_L)
    fc = ImageFont.truetype(F_CIFRA, FS_C)
    cw = fl.getlength('M')
    ft = ImageFont.truetype(F_TIT, 62)
    fs_sub = ImageFont.truetype(LAT + 'LiberationSans-Bold.ttf', 40)
    x0 = 190
    d.text((x0, 150), 'Hino 266 - Rude Cruz', font=ft, fill=(25, 25, 25))
    d.text((x0, 235), 'Hinário Novo Cântico', font=fs_sub, fill=LARANJA)
    d.line((x0, 285, x0 + fl.getlength('Hinário Novo Cântico') * 0 + fs_sub.getlength('Hinário Novo Cântico'), 285), fill=LARANJA, width=4)
    d.text((x0 + 480, 243), 'em Mi', font=ImageFont.truetype(LAT + 'LiberationSans-Bold.ttf', 34), fill=(60, 60, 60))
    entradas = []
    y = 372
    for est in ESTROFES:
        for letra, acordes in est:
            base_c = y
            base_l = y + 36
            fim = -1e9
            for col, g in acordes:
                txt = PARA_MI[g]
                x = max(x0 + col * cw, fim + 12)   # não deixa duas cifras coladas
                w = fc.getlength(txt)
                fim = x + w
                d.text((x, base_c), txt, font=fc, fill=LARANJA, anchor='ls')
                entradas.append([round(x), round(base_c), round(w + 1), FS_C, txt, 'ffffff', TINTA_HEX])
            d.text((x0, base_l), letra, font=fl, fill=(30, 30, 30), anchor='ls')
            y += 82
        y += 34
    assert y < H - 60, y
    img.save(RAIZ + '/public' + SAIDA)
    # cifras da folha nova (para a troca de tom)
    p = RAIZ + '/public/data/cifras/hinos.json'
    J = json.load(open(p))
    J['folhas'][SAIDA] = {'w': W, 'h': H, 'f': 's', 'k': 'E', 'c': entradas}
    json.dump(J, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('ok', len(entradas), 'cifras; fim em y =', y)


main()
