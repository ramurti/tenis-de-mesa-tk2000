#!/usr/bin/env python3
"""Os desenhos dos jogadores (etapa 2, o desenho final): formas desenhadas com 4x mais detalhe e
reduzidas aos pares de pixels do TK2000 (cada par = 2 pixels de largura, 1 linha), com cotovelo,
orelhas, gola, cabo da raquete e contornos pretos em pares (preto e branco num mesmo par viram cor).

Três estilos para escolher (--opcoes): A limpo, B com contorno preto em volta, C com o uniforme
colorido (você: gola, mangas e calção verdes; o computador: faixa na cabeça e calção vermelhos).

    .venv/bin/python tools/arte.py --opcoes   -> build/arte.png (as poses ampliadas) e
                                                 build/arte-cena.png (cada estilo no jogo)

figure(...) tem a mesma assinatura de tools/jogadores.py, para tools/mkgfx.py usar.
"""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from maquete import IDX, to_tk, show  # noqa: E402
from jogadores import CLEAR  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build')
SS = 4                           # supersampling: 4 subpixels por par e por linha
STYLE = {'outline': False, 'kit': False}


class Pen:
    """Desenha em coordenadas de pixel da tela (x 0-279, y 0-191) numa grade de 140 pares x 192
    linhas, com supersampling; depois reduz por maioria."""

    def __init__(self):
        self.im = Image.new('P', (140 * SS, 192 * SS), CLEAR)
        self.d = ImageDraw.Draw(self.im)

    def P(self, x, y):
        return x / 2 * SS, y * SS

    def ellipse(self, cx, cy, rx, ry, c):
        (x0, y0), (x1, y1) = self.P(cx - rx, cy - ry), self.P(cx + rx, cy + ry)
        self.d.ellipse((x0, y0, x1, y1), fill=IDX[c])

    def poly(self, pts, c):
        self.d.polygon([self.P(x, y) for x, y in pts], fill=IDX[c])

    def limb(self, a, b, w, c):
        """Um membro de a a b, w pixels de largura, com as pontas arredondadas."""
        (ax, ay), (bx, by) = a, b
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy) or 1
        px, py = -dy / n * w / 2, dx / n * w / 2
        self.poly([(ax + px, ay + py), (bx + px, by + py), (bx - px, by - py), (ax - px, ay - py)], c)
        self.ellipse(ax, ay, w / 2, w / 2, c)
        self.ellipse(bx, by, w / 2, w / 2, c)

    def reduce(self):
        """Grade de pares: a cor mais comum de cada célula (transparente se for maioria)."""
        a = np.array(self.im).reshape(192, SS, 140, SS).transpose(0, 2, 1, 3).reshape(192, 140, SS * SS)
        out = np.full((192, 140), CLEAR, np.uint8)
        for y in range(192):
            for x in range(140):
                vals, cnt = np.unique(a[y, x], return_counts=True)
                order = np.argsort(-cnt)
                v = vals[order[0]]
                if v == CLEAR and cnt[order[0]] < SS * SS * 0.6 and len(vals) > 1:
                    v = vals[order[1]]          # meio coberto: fica a cor (traços finos não somem)
                out[y, x] = v
        return out


def figure_grid(x, y, s, shirt, paddle, pose, front):
    """O jogador em pares: (x, y) = os pés em pixels da tela, s = escala (1 = 40 pixels)."""
    p = Pen()
    W, K = 'white', 'black'
    kit = STYLE['kit']
    m = -1 if front else 1                      # o lado da raquete na tela
    h = 40 * s
    lean = {'pronto': 0, 'pronto_e': 0, 'direita': 1.5, 'esquerda': -1.5, 'saque': 0}[pose] * s * m
    trim = ('green' if not front else 'red') if kit else None
    shorts = (trim if kit else (W if front else K))
    # pernas (com o vão entre elas), calção
    for sx in (-1, 1):
        p.limb((x + sx * 3.2 * s, y + 2), (x + sx * 2.8 * s, y - h * 0.40), 3.4 * s, K)
        p.limb((x + sx * 3.2 * s, y + 2), (x + sx * 2.8 * s, y - h * 0.40), 2.4 * s, W)
    p.poly([(x - 5.2 * s, y - h * 0.48), (x + 5.2 * s, y - h * 0.48), (x + 5.6 * s, y - h * 0.36),
            (x + 0.6 * s, y - h * 0.35), (x - 0.6 * s, y - h * 0.35), (x - 5.6 * s, y - h * 0.36)], shorts)
    if front and not kit:
        p.poly([(x - 0.5 * s, y - h * 0.38), (x + 0.5 * s, y - h * 0.38), (x + 0.5 * s, y), (x - 0.5 * s, y)], K)
    # tronco: ombros largos, cintura estreita
    top, waist = y - h * 0.80, y - h * 0.46
    p.poly([(x - 6.0 * s + lean, top + 1.2 * s), (x - 4.6 * s + lean, top), (x + 4.6 * s + lean, top),
            (x + 6.0 * s + lean, top + 1.2 * s), (x + 4.8 * s, waist), (x - 4.8 * s, waist)], shirt)
    # gola
    p.ellipse(x + lean, top + 0.3 * s, 2.4 * s, 1.1 * s, trim or (K if not front else W))
    p.ellipse(x + lean, top + 0.3 * s, 1.5 * s, 0.6 * s, W if not front else (shirt if shirt != W else K))
    # cabeça: pescoço, orelhas, cabelo
    hr = 3.6 * s
    cx, cy = x + lean, top - hr * 0.95
    p.limb((cx, top + 0.5 * s), (cx, cy), 2.6 * s, W)
    p.ellipse(cx - hr * 0.95, cy + 0.4 * s, 0.9 * s, 1.3 * s, W)
    p.ellipse(cx + hr * 0.95, cy + 0.4 * s, 0.9 * s, 1.3 * s, W)
    p.ellipse(cx, cy, hr, hr * 1.08, W)
    if front:
        if kit:
            p.poly([(cx - hr, cy - hr * 0.55), (cx + hr, cy - hr * 0.55), (cx + hr, cy - hr * 0.15),
                    (cx - hr, cy - hr * 0.15)], trim)
        p.ellipse(cx - hr * 0.38, cy + hr * 0.15, 0.45 * s, 0.6 * s, K)
        p.ellipse(cx + hr * 0.38, cy + hr * 0.15, 0.45 * s, 0.6 * s, K)
    else:
        p.ellipse(cx, cy - hr * 0.12, hr * 1.02, hr * 0.98, K)
    # braços: ombro -> cotovelo -> mão; raquete (aro preto, cabo)
    sh_r = (x + lean + m * 5.0 * s, top + 1.6 * s)
    sh_l = (x + lean - m * 5.0 * s, top + 1.6 * s)
    J = {   # (cotovelo, mão, raquete) do braço da raquete; (cotovelo, mão) do outro; em (s, fração de h)
        'pronto': (((9, 0.66), (12, 0.60), (16, 0.64)), ((-8, 0.62), (-8, 0.55))),
        'pronto_e': (((-9, 0.66), (-12, 0.60), (-16, 0.64)), ((8, 0.62), (8, 0.55))),
        'direita': (((12, 0.74), (17, 0.76), (21, 0.82)), ((-8, 0.64), (-6, 0.58))),
        'esquerda': (((-4, 0.66), (-10, 0.64), (-15, 0.70)), ((-8, 0.62), (-5, 0.56))),
        'saque': (((9, 0.60), (11, 0.50), (13, 0.44)), ((-7, 0.88), (-6, 1.02))),
    }[pose]

    def pt(v):
        return x + m * v[0] * s, y - h * v[1]
    (el, ha, pa), (el2, ha2) = J
    el, ha, pa, el2, ha2 = pt(el), pt(ha), pt(pa), pt(el2), pt(ha2)
    for a, b, c in ((sh_l, el2, ha2), (sh_r, el, ha)):
        p.limb(a, b, 3.6 * s, K)                  # o contorno do braço (separa da camisa)
        p.limb(b, c, 3.2 * s, K)
        p.limb(a, b, 2.2 * s, trim if kit and not front else W)
        p.limb(b, c, 2.0 * s, W)
    p.limb(ha, pa, 1.4 * s, K)                    # o cabo
    r = 3.7 * s
    p.ellipse(pa[0], pa[1], r + 0.7 * s, r * 0.95 + 0.6 * s, K)
    p.ellipse(pa[0], pa[1], r, r * 0.95, paddle)
    grid = p.reduce()
    if STYLE['outline']:                          # contorno preto de um par em volta da figura
        on = grid != CLEAR
        ring = np.zeros_like(on)
        ring[:, 1:] |= on[:, :-1]
        ring[:, :-1] |= on[:, 1:]
        ring[1:, :] |= on[:-1, :]
        ring[:-1, :] |= on[1:, :]
        grid[ring & ~on] = IDX['black']
    return grid


def figure(d, x, y, s, shirt, paddle, pose, front, toss_ball=True):
    """Como tools/jogadores.py: desenha numa camada P (transparente = CLEAR)."""
    grid = figure_grid(x, y, s, shirt, paddle, pose, front)
    im = d._image
    px = im.load()
    for yy in range(192):
        for xx in range(140):
            v = grid[yy, xx]
            if v != CLEAR:
                px[2 * xx, yy] = px[2 * xx + 1, yy] = int(v)
    if pose == 'saque' and toss_ball:
        bx, by = x - (-1 if front else 1) * 6 * s, y - 40 * s * 1.12
        ImageDraw.Draw(im).ellipse((bx - 1.6 * s, by - 1.6 * s, bx + 1.6 * s, by + 1.6 * s), fill=IDX['white'])


def options():
    from cores import SCHEMES, vista_c
    from jogadores import layer, figure as old_figure
    col = SCHEMES['B'][1]
    styles = {'A': ('limpo', False, False), 'B': ('com contorno', True, False), 'C': ('uniforme colorido', False, True),
              'hoje': ('os de agora', None, None)}
    poses = ['pronto', 'direita', 'esquerda', 'saque']
    sheet = Image.new('RGB', (4 * 410 + 20, len(styles) * 420 + 10), (40, 40, 40))
    scenes = Image.new('RGB', (2 * 576, 2 * 420), (40, 40, 40))
    dd, ds = ImageDraw.Draw(sheet), ImageDraw.Draw(scenes)
    for si, (k, (name, outl, kit)) in enumerate(styles.items()):
        fig = old_figure if outl is None else figure
        if outl is not None:
            STYLE['outline'], STYLE['kit'] = outl, kit
        y0 = si * 420 + 4
        dd.text((10, y0), '%s: %s' % (k, name), fill=(255, 255, 255))
        for pi, pose in enumerate(poses):
            im, d, proj = vista_c(col, players=False)
            lay, ld = layer()
            fig(ld, 160, round(proj(0.25, 1.12)[1]), 0.75, col['cpu'], col['cpu_p'], pose, True, toss_ball=False)
            fig(ld, 140, 206, 1.55, col['you'], col['you_p'], pose, False, toss_ball=False)
            a = np.array(lay)
            pxs = im.load()
            for yy in range(192):
                for xx in range(280):
                    if a[yy, xx] != CLEAR:
                        pxs[xx, yy] = int(a[yy, xx])
            tk = show(to_tk(im))
            x0 = 10 + pi * 410
            sheet.paste(tk.crop((90, 134, 190, 192)).resize((400, 232), Image.NEAREST), (x0, y0 + 18))
            sheet.paste(tk.crop((130, 30, 190, 66)).resize((300, 180 - 15), Image.NEAREST), (x0 + 50, y0 + 255))
            if pose == 'direita':
                sx, sy = (si % 2) * 576 + 8, (si // 2) * 420
                scenes.paste(tk.resize((560, 384), Image.NEAREST), (sx, sy + 30))
                ds.text((sx + 2, sy + 8), '%s: %s' % (k, name), fill=(255, 255, 255))
    sheet.save(OUT + '/arte.png')
    scenes.save(OUT + '/arte-cena.png')
    print('ok', OUT + '/arte.png', OUT + '/arte-cena.png')


if __name__ == '__main__':
    if '--opcoes' in sys.argv:
        options()
