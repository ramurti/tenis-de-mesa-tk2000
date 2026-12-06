#!/usr/bin/env python3
"""Maquetes das vistas (etapa 1): cada vista desenhada em 280x192 com nomes de cor por pixel,
convertida em bytes da alta resolução do TK2000 e mostrada com as regras de cor do emulador
(tk2000/src/Video.cpp: pares de pixels a partir de x = 0, o bit de paleta por byte de 7 pixels),
então a mistura de cores aparece como apareceria na máquina. (A conversão vem do
tools/mockup.py do porte do Tennis.)

    .venv/bin/python tools/maquete.py      -> build/vistas.png e build/vista-{A,B,C}.png
"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'build')

# cor de um par de pixels: (bit da esquerda, bit da direita, paleta) e o RGB do emulador
PAIR = {'black': (0, 0, None), 'white': (1, 1, None), 'green': (1, 0, 0), 'blue': (0, 1, 0),
        'cyan': (1, 0, 1), 'red': (0, 1, 1)}
RGB = {'black': (0, 0, 0), 'white': (255, 255, 255), 'blue': (0, 128, 255), 'red': (250, 16, 0),
       'green': (32, 192, 0), 'cyan': (32, 176, 176)}
NAMES = list(PAIR)
IDX = {n: i for i, n in enumerate(NAMES)}


def canvas(bg='black'):
    im = Image.new('P', (280, 192), IDX[bg])
    im.putpalette(sum((list(RGB[n]) for n in NAMES), []))
    return im, ImageDraw.Draw(im)


def to_tk(im):
    """Nomes de cor por pixel -> bytes do TK2000 (192 x 40). Branco e preto valem por pixel; as
    cores valem pelo par (o bit do pixel é o do lado dele no par). A paleta do byte: a da maioria
    das cores dele (vermelho/ciano ganham se forem ao menos 1/4, senão somem)."""
    im = im.copy()
    px = im.load()
    # branco fino não existe sobre cor nem sem franja sobre preto: um pixel branco enche o par dele
    # (é como as imagens do jogo serão desenhadas: em pares, a partir de x par)
    for y in range(192):
        for x in range(0, 280, 2):
            if IDX['white'] in (px[x, y], px[x + 1, y]):
                px[x, y] = px[x + 1, y] = IDX['white']
    lines = []
    for y in range(192):
        row = []
        for b in range(40):
            v, pal = 0, []
            for k in range(7):
                x = b * 7 + k
                n = NAMES[px[x, y]]
                if n in ('black', 'white'):
                    bit = 1 if n == 'white' else 0
                else:
                    bit = PAIR[n][x % 2]
                    pal.append(PAIR[n][2])
                v |= bit << k
            if pal and pal.count(1) * 4 >= len(pal):
                v |= 0x80
            row.append(v)
        lines.append(row)
    return lines


def show(lines):
    img = Image.new('RGB', (280, 192))
    px = img.load()
    for y, row in enumerate(lines):
        bits = [(row[x // 7] >> (x % 7)) & 1 for x in range(280)]
        for x in range(0, 280, 2):
            pal = row[x // 7] >> 7
            lb, rb = bits[x], bits[x + 1]
            name = ('white' if lb else 'black') if lb == rb else \
                (('cyan' if pal else 'green') if lb else ('red' if pal else 'blue'))
            px[x, y] = px[x + 1, y] = RGB[name]
    return img


# --- peças ------------------------------------------------------------------------------------
FONT = {  # 3x5
    '0': '111101101101111', '1': '010110010010111', '2': '111001111100111', '3': '111001111001111',
    '4': '101101111001001', '5': '111100111001111', '6': '111100111101111', '7': '111001001001001',
    '8': '111101111101111', '9': '111101111001111', '-': '000000111000000', ' ': '0' * 15,
    'V': '101101101101010', 'C': '111100100100111', 'O': '111101101101111', 'E': '111100110100111',
    'S': '111100111001111', 'T': '111010010010010', 'U': '101101101101111', 'M': '101111111101101',
    'P': '111101111100100', 'A': '010101111101101', 'R': '110101110101101', 'D': '110101101101110',
    'J': '001001001101111', 'G': '111100101101111', 'L': '100100100100111', 'I': '111010010010111',
}


def text(d, x, y, s, color='white', scale=2):
    for ch in s:
        g = FONT[ch]
        for i, c in enumerate(g):
            if c == '1':
                cx, cy = x + (i % 3) * scale, y + (i // 3) * scale
                d.rectangle((cx, cy, cx + scale - 1, cy + scale - 1), fill=IDX[color])
        x += 4 * scale


def score(d, me=7, cpu=5, sets='1-0'):
    text(d, 8, 4, 'VOCE %2d' % me)
    text(d, 280 - 8 - 4 * 2 * 7, 4, 'CPU %2d' % cpu if cpu < 10 else 'CPU%3d' % cpu)
    text(d, 140 - 12, 4, sets)


def person(d, x, y, s, shirt, facing=1, back=False, paddle='red'):
    """Um jogador em pé: (x, y) = os pés, s = escala (1 = 40 pixels de altura)."""
    h = int(40 * s)
    head = max(3, int(4 * s))
    W = IDX['white']
    # pernas
    d.line((x - 3 * s, y, x - 2 * s, y - h * 0.38), fill=IDX['white'], width=max(1, int(2 * s)))
    d.line((x + 3 * s, y, x + 2 * s, y - h * 0.38), fill=IDX['white'], width=max(1, int(2 * s)))
    # calção e camisa
    d.rectangle((x - 4 * s, y - h * 0.45, x + 4 * s, y - h * 0.36), fill=IDX['black'] if shirt != 'black' else W)
    d.rectangle((x - 5 * s, y - h * 0.78, x + 5 * s, y - h * 0.45), fill=IDX[shirt])
    # cabeça
    cy = y - h * 0.78 - head - 1
    d.ellipse((x - head, cy - head, x + head, cy + head), fill=W)
    if back:
        d.chord((x - head, cy - head, x + head, cy + head), 180, 360, fill=IDX['black'])
    # braço e raquete
    ax, ay = x + facing * 6 * s, y - h * 0.70
    px, py = x + facing * 13 * s, y - h * 0.62
    d.line((ax, ay, px, py), fill=W, width=max(1, int(2 * s)))
    r = max(2, int(3.5 * s))
    d.ellipse((px - r, py - r, px + r, py + r), fill=IDX[paddle])


def ball(d, x, y, r=2):
    d.ellipse((x - r, y - r, x + r, y + r), fill=IDX['white'])


def shadow(d, x, y, r=2):
    d.ellipse((x - r - 1, y - r + 1, x + r + 1, y + r - 1), fill=IDX['black'])


# --- vista A: de lado -------------------------------------------------------------------------
def vista_a():
    im, d = canvas('black')
    score(d)
    floor = 176
    d.rectangle((0, floor, 279, 191), fill=IDX['green'])                # chão
    t0, t1, ty = 50, 230, 128                                            # mesa: tampo
    d.rectangle((t0, ty, t1, ty + 5), fill=IDX['blue'])
    d.line((t0, ty, t1, ty), fill=IDX['white'])
    for lx in (t0 + 10, t1 - 10):                                        # pernas
        d.rectangle((lx - 1, ty + 6, lx + 1, floor - 1), fill=IDX['white'])
    d.rectangle((139, ty - 14, 140, ty - 1), fill=IDX['white'])          # rede
    for yy in range(ty - 13, ty, 3):
        d.line((136, yy, 143, yy), fill=IDX['white'])
    person(d, 26, floor, 1.25, 'blue', facing=1)                         # você, à esquerda
    person(d, 254, floor, 1.25, 'red', facing=-1)                        # o computador
    bx, by = 172, 92                                                     # a bola no ar
    ball(d, bx, by)
    shadow(d, bx, ty + 2, 1)
    return im


# --- vista B: de cima, inclinada (como o Tennis) ------------------------------------------------
def vista_b():
    im, d = canvas('green')
    score(d)
    d.rectangle((0, 0, 279, 15), fill=IDX['black'])
    text(d, 8, 4, 'VOCE  7')
    text(d, 280 - 8 - 4 * 2 * 7, 4, 'CPU  5')
    text(d, 140 - 12, 4, '1-0')
    top, bot = 58, 170
    xt0, xt1, xb0, xb1 = 92, 188, 80, 200                                # mesa: leve trapézio
    d.polygon([(xt0, top), (xt1, top), (xb1, bot), (xb0, bot)], fill=IDX['blue'])
    d.line((xt0, top, xt1, top), fill=IDX['white']); d.line((xb0, bot, xb1, bot), fill=IDX['white'])
    d.line((xt0, top, xb0, bot), fill=IDX['white']); d.line((xt1, top, xb1, bot), fill=IDX['white'])
    d.line((140, top, 140, bot), fill=IDX['white'])                      # linha do meio
    ny = (top + bot) // 2                                                # rede
    d.rectangle((xt0 - 10, ny - 4, xt1 + 10, ny), fill=IDX['black'])
    for xx in range(xt0 - 10, xt1 + 11, 3):
        d.point((xx, ny - 2), fill=IDX['white'])
    d.line((xt0 - 10, ny - 4, xt1 + 10, ny - 4), fill=IDX['white'])
    person(d, 120, 54, 0.85, 'red', facing=1)                             # o computador lá em cima
    person(d, 162, 191, 0.95, 'blue', facing=-1, back=True)               # você embaixo, de costas
    bx, by, bz = 122, 138, 20                                            # bola: posição e altura
    shadow(d, bx, by)
    ball(d, bx, by - bz)
    return im


# --- vista C: por trás do jogador, em perspectiva ---------------------------------------------------
def vista_c():
    im, d = canvas('black')
    d.rectangle((0, 16, 279, 191), fill=IDX['green'])                    # chão/parede
    d.rectangle((0, 16, 279, 40), fill=IDX['black'])                     # fundo escuro
    score(d)
    # câmera: atrás e acima da ponta de perto. Mesa: profundidade z de 0 (perto) a 1 (longe)
    def proj(xn, z, h=0.0):        # xn: -1..1 (lado), h: altura em larguras de mesa
        s = 1.0 / (1.0 + 0.7 * z)
        y = -81 + 257 * s - 150 * h * s                                  # perto: 176, longe: 70
        return 140 + xn * 122 * s, y
    c = [proj(-1, 1), proj(1, 1), proj(1, 0), proj(-1, 0)]
    d.polygon(c, fill=IDX['blue'])
    d.line((c[0], c[1]), fill=IDX['white']); d.line((c[2], c[3]), fill=IDX['white'])
    d.line((c[0], c[3]), fill=IDX['white']); d.line((c[1], c[2]), fill=IDX['white'])
    d.line((proj(0, 0), proj(0, 1)), fill=IDX['white'])
    # frente da mesa (espessura) e pernas
    d.rectangle((c[3][0], c[3][1] + 1, c[2][0], c[3][1] + 4), fill=IDX['blue'])
    # rede no meio (z = 0.5), com altura
    nl, nr = proj(-1.12, 0.5), proj(1.12, 0.5)
    nh = proj(1.12, 0.5, 0.10)[1]
    d.rectangle((nl[0], nh, nr[0], nl[1]), fill=IDX['black'])
    for xx in range(int(nl[0]) // 4 * 4, int(nr[0]) + 1, 4):
        d.line((xx, nh + 1, xx, nl[1]), fill=IDX['white'])
    for yy in range(int(nh) + 2, int(nl[1]), 2):
        d.line((nl[0], yy, nr[0], yy), fill=IDX['black'])
    d.line((nl[0], nh, nr[0], nh), fill=IDX['white'])
    # o computador atrás da ponta de longe (pequeno)
    fx, fy = proj(0.25, 1.12)
    person(d, fx, fy, 0.75, 'red', facing=-1)
    # a bola chegando, com sombra na mesa
    bx, by = proj(-0.35, 0.22)
    _, byh = proj(-0.35, 0.22, 0.25)
    shadow(d, bx, by, 2)
    ball(d, bx, byh, 3)
    # você, de costas, embaixo à direita (cortado pela borda)
    person(d, 186, 206, 1.55, 'blue', facing=-1, back=True)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    views = {'A': ('de lado', vista_a()), 'B': ('de cima, inclinada', vista_b()),
             'C': ('por tras, em perspectiva', vista_c())}
    sheet = Image.new('RGB', (3 * 560 + 4 * 16, 384 + 56), (40, 40, 40))
    d = ImageDraw.Draw(sheet)
    for i, (k, (name, im)) in enumerate(views.items()):
        tk = show(to_tk(im)).resize((560, 384), Image.NEAREST)
        tk.resize((840, 576), Image.NEAREST).save('%s/vista-%s.png' % (OUT, k))
        x = 16 + i * (560 + 16)
        sheet.paste(tk, (x, 40))
        d.text((x, 14), '%s: %s' % (k, name), fill=(255, 255, 255))
    sheet.save(OUT + '/vistas.png')
    print('ok', OUT + '/vistas.png')


if __name__ == '__main__':
    main()
