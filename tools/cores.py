#!/usr/bin/env python3
"""Etapa 2, as cores: a vista C (escolhida em 05/12/2026) em alguns esquemas de cor, com as regras
de cor do TK2000 (tools/maquete.py).

    .venv/bin/python tools/cores.py      -> build/cores.png e build/cores-{A,B,C,D}.png

No TK2000 cada byte (7 pixels) tem uma paleta: verde e azul de um lado, vermelho e ciano do outro
(preto e branco nas duas). Uma cor de uma paleta encostada numa da outra, no mesmo byte, borra.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from maquete import IDX, OUT, canvas, to_tk, show, score, person, ball, shadow  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

# escolhido em 06/12/2026: B
# mesa, chão, parede (faixa do fundo), sua camisa, sua raquete, camisa do computador, raquete dele
SCHEMES = {
    'A': ('mesa azul, chao verde', dict(table='blue', floor='green', wall='black', you='black',
                                        you_p='green', cpu='white', cpu_p='blue')),
    'B': ('mesa azul, chao preto', dict(table='blue', floor='black', wall='black', you='white',
                                        you_p='green', cpu='red', cpu_p='cyan')),
    'C': ('mesa verde, chao preto', dict(table='green', floor='black', wall='black', you='blue',
                                         you_p='blue', cpu='red', cpu_p='red')),
    'D': ('mesa ciano, chao preto', dict(table='cyan', floor='black', wall='black', you='red',
                                         you_p='red', cpu='white', cpu_p='red')),
}


def vista_c(c, players=True):
    im, d = canvas(c['wall'])
    d.rectangle((0, 40, 279, 191), fill=IDX[c['floor']])
    score(d)

    def proj(xn, z, h=0.0):
        s = 1.0 / (1.0 + 0.7 * z)
        return 140 + xn * 122 * s, -81 + 257 * s - 150 * h * s

    q = [proj(-1, 1), proj(1, 1), proj(1, 0), proj(-1, 0)]
    d.polygon(q, fill=IDX[c['table']])
    W = IDX['white']
    d.line((q[0], q[1]), fill=W); d.line((q[2], q[3]), fill=W)
    d.line((q[0], q[3]), fill=W); d.line((q[1], q[2]), fill=W)
    d.line((proj(0, 0), proj(0, 1)), fill=W)
    d.rectangle((q[3][0], q[3][1] + 1, q[2][0], q[3][1] + 4), fill=IDX[c['table']])
    nl, nr = proj(-1.12, 0.5), proj(1.12, 0.5)
    nh = proj(1.12, 0.5, 0.10)[1]
    d.rectangle((nl[0], nh, nr[0], nl[1]), fill=IDX['black'])
    for xx in range(int(nl[0]) // 4 * 4, int(nr[0]) + 1, 4):
        d.line((xx, nh + 1, xx, nl[1]), fill=W)
    for yy in range(int(nh) + 2, int(nl[1]), 2):
        d.line((nl[0], yy, nr[0], yy), fill=IDX['black'])
    d.line((nl[0], nh, nr[0], nh), fill=W)
    if players:
        fx, fy = proj(0.25, 1.12)
        person(d, fx, fy, 0.75, c['cpu'], facing=-1, paddle=c['cpu_p'])
        bx, by = proj(-0.35, 0.22)
        _, byh = proj(-0.35, 0.22, 0.25)
        shadow(d, bx, by, 2)
        ball(d, bx, byh, 3)
        person(d, 186, 206, 1.55, c['you'], facing=-1, back=True, paddle=c['you_p'])
    return im, d, proj


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet = Image.new('RGB', (2 * 560 + 3 * 16, 2 * (384 + 40) + 16), (40, 40, 40))
    d = ImageDraw.Draw(sheet)
    for i, (k, (name, c)) in enumerate(SCHEMES.items()):
        tk = show(to_tk(vista_c(c)[0])).resize((560, 384), Image.NEAREST)
        tk.resize((840, 576), Image.NEAREST).save('%s/cores-%s.png' % (OUT, k))
        x, y = 16 + (i % 2) * (560 + 16), 8 + (i // 2) * (384 + 40)
        sheet.paste(tk, (x, y + 28))
        d.text((x, y + 8), '%s: %s' % (k, name), fill=(255, 255, 255))
    sheet.save(OUT + '/cores.png')
    print('ok', OUT + '/cores.png')


if __name__ == '__main__':
    main()
