#!/usr/bin/env python3
"""Etapa 2, os jogadores: três estilos de desenho na vista C com as cores B (mesa azul, chão
preto; você de branco, o computador de vermelho), cada um em quatro poses (pronto, golpe de
direita, de esquerda, saque). Regras de cor do TK2000 (tools/maquete.py).

    .venv/bin/python tools/jogadores.py   -> build/jogadores.png (as três cenas) e
                                             build/jogadores-{A,B,C}.png (as poses ampliadas)
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from maquete import IDX, NAMES, RGB, OUT, to_tk, show, ball, shadow  # noqa: E402
from cores import SCHEMES, vista_c  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

COL = SCHEMES['B'][1]
CLEAR = len(NAMES)          # índice transparente das camadas
POSES = ['pronto', 'direita', 'esquerda', 'saque']

# estilos: (nome, escala do seu jogador, y dos seus pés, contorno?)
STYLES = {
    'A': ('corpo inteiro, cheio', 1.55, 206, False),
    'B': ('corpo inteiro, contorno (a mesa aparece atraves)', 1.55, 206, True),
    'C': ('menor, cheio, atras da mesa', 1.05, 196, False),
}


def layer():
    im = Image.new('P', (280, 192), CLEAR)
    im.putpalette(sum((list(RGB[n]) for n in NAMES), []) + [255, 0, 255])
    return im, ImageDraw.Draw(im)


def figure(d, x, y, s, shirt, paddle, pose, front, toss_ball=True):
    """Um jogador: (x, y) = os pés, s = escala (1 = 40 pixels). front: virado para a tela (o
    computador; a direita dele é a esquerda da tela), senão de costas (você)."""
    h = 40 * s
    m = -1 if front else 1                        # o lado da mão da raquete na tela
    W, K = IDX['white'], IDX['black']
    lw = max(2, round(2 * s))
    # pernas e calção
    for sx in (-1, 1):
        d.line((x + sx * 3 * s, y, x + sx * 2.5 * s, y - h * 0.40), fill=W, width=lw)
    # calção: preto (você, sobre a mesa); branco no computador (preto sumiria no chão preto),
    # com a fresta entre as pernas
    d.rectangle((x - 4.5 * s, y - h * 0.47, x + 4.5 * s, y - h * 0.36), fill=W if front else K)
    if front:
        d.rectangle((x - 0.5 * s, y - h * 0.38, x + 0.5 * s, y), fill=K)
    # tronco (um pouco virado no golpe)
    lean = {'pronto': 0, 'pronto_e': 0, 'direita': 1.5, 'esquerda': -1.5, 'saque': 0}[pose] * s * m
    d.polygon([(x - 5 * s + lean, y - h * 0.80), (x + 5 * s + lean, y - h * 0.80),
               (x + 4.5 * s, y - h * 0.46), (x - 4.5 * s, y - h * 0.46)], fill=IDX[shirt])
    # cabeça: de costas, cabelo preto em cima; de frente, rosto branco com cabelo por cima
    hr = 4 * s
    cx, cy = x + lean, y - h * 0.80 - hr - 0.5 * s
    d.ellipse((cx - hr, cy - hr, cx + hr, cy + hr), fill=W)
    if not front:     # de frente: o rosto inteiro branco (cabelo preto sumiria no fundo preto)
        d.chord((cx - hr, cy - hr, cx + hr, cy + hr * 0.9), 160, 380, fill=K)
    # braços: ombro -> mão (em unidades de s; y em frações da altura)
    sh_r = (x + lean + m * 5 * s, y - h * 0.76)
    sh_l = (x + lean - m * 5 * s, y - h * 0.76)
    arms = {   # (mão da raquete), (outra mão), (raquete: centro)
        'pronto': ((m * 11, 0.60), (-m * 7, 0.56), (m * 15.5, 0.66)),
        'pronto_e': ((-m * 11, 0.60), (m * 7, 0.56), (-m * 15.5, 0.66)),
        'direita': ((m * 16, 0.72), (-m * 8, 0.62), (m * 20, 0.82)),
        'esquerda': ((-m * 9, 0.64), (-m * 8, 0.58), (-m * 14, 0.70)),
        'saque': ((m * 10, 0.50), (-m * 6, 1.02), (m * 12, 0.44)),
    }[pose]
    hand = (x + arms[0][0] * s, y - h * arms[0][1])
    other = (x + arms[1][0] * s, y - h * arms[1][1])
    pad = (x + arms[2][0] * s, y - h * arms[2][1])
    for a, b in ((sh_l, other), (sh_r, hand)):     # braço com borda escura (separa da camisa)
        d.line((a, b), fill=K, width=lw + 4)
    for a, b in ((sh_l, other), (sh_r, hand)):
        d.line((a, b), fill=W, width=lw)
    d.line((hand, pad), fill=W, width=max(1, lw // 2))
    r = max(2.5, 3.6 * s)
    d.ellipse((pad[0] - r, pad[1] - r * 0.9, pad[0] + r, pad[1] + r * 0.9), fill=IDX[paddle])
    if pose == 'saque' and toss_ball:                 # a bola lançada acima da mão livre
        bx, by = other[0], other[1] - 7 * s
        d.ellipse((bx - 1.5 * s, by - 1.5 * s, bx + 1.5 * s, by + 1.5 * s), fill=W)


def outline(lay):
    """Só a borda (2 pixels) do branco e da camisa; a raquete e a cabeça ficam cheias."""
    src = lay.copy()
    a, b = src.load(), lay.load()
    keep = {IDX['black'], IDX['green'], IDX['red'], IDX['cyan']}
    for y in range(192):
        for x in range(280):
            if a[x, y] == CLEAR or a[x, y] in keep:
                continue
            edge = any(not (0 <= x + dx < 280 and 0 <= y + dy < 192) or a[x + dx, y + dy] == CLEAR
                       for dx in (-2, -1, 0, 1, 2) for dy in (-1, 0, 1))
            if not edge:
                b[x, y] = CLEAR


def mask(lay):
    return Image.frombytes('L', lay.size, bytes(0 if v == CLEAR else 255 for v in lay.tobytes()))


def scene(style, pose_you='pronto', pose_cpu='pronto', with_ball=True):
    _, scale, feet, out = STYLES[style]
    im, d, proj = vista_c(COL, players=False)
    lay, ld = layer()
    fx, fy = proj(0.25, 1.12)
    figure(ld, fx, fy, 0.75, COL['cpu'], COL['cpu_p'], pose_cpu, True)
    im.paste(lay, (0, 0), mask(lay))
    if with_ball:
        bx, by = proj(-0.35, 0.22)
        _, byh = proj(-0.35, 0.22, 0.25)
        shadow(d, bx, by, 2)
        ball(d, bx, byh, 3)
    lay, ld = layer()
    figure(ld, 186, feet, scale, COL['you'], COL['you_p'], pose_you, False)
    if out:
        outline(lay)
    im.paste(lay, (0, 0), mask(lay))
    return show(to_tk(im))


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet = Image.new('RGB', (3 * 560 + 4 * 16, 384 + 48), (40, 40, 40))
    d = ImageDraw.Draw(sheet)
    for i, (k, st) in enumerate(STYLES.items()):
        x = 16 + i * 576
        sheet.paste(scene(k).resize((560, 384), Image.NEAREST), (x, 40))
        d.text((x, 14), '%s: %s' % (k, st[0]), fill=(255, 255, 255))
        # as poses ampliadas: você (recorte de baixo, 3x) e o computador (recorte de cima, 5x)
        poses = Image.new('RGB', (4 * 330 + 5 * 12, 300 + 230 + 60), (40, 40, 40))
        pd = ImageDraw.Draw(poses)
        for j, p in enumerate(POSES):
            sc = scene(k, p, p, with_ball=False)
            px = 12 + j * 342
            poses.paste(sc.crop((130, 92, 240, 192)).resize((330, 300), Image.NEAREST), (px, 30))
            poses.paste(sc.crop((122, 22, 192, 71)).resize((330, 230), Image.NEAREST), (px, 350))
            pd.text((px, 10), p, fill=(255, 255, 255))
        poses.save('%s/jogadores-%s.png' % (OUT, k))
    sheet.save(OUT + '/jogadores.png')
    print('ok', OUT + '/jogadores.png')


if __name__ == '__main__':
    main()
