#!/usr/bin/env python3
"""Os dados do TK2000 (etapa 4): as imagens dos jogadores e da bola em pares de pixels (fonte do
pré-deslocamento feito pelo 6502 ao ligar, src/shift.s), as tabelas da perspectiva, os dígitos e
os textos, a mesa (fundo) e a tela de título compactadas (tools/lz.py).

    .venv/bin/python tools/mkgfx.py     -> src/gfx.inc, build/fundo.lz, build/titulo.lz,
                                           build/sprites.bin (o que o 6502 tem de gerar, para
                                           tools/confere_shift.py), build/fundo.png, build/titulo.png

O pré-deslocamento: cada imagem (sprite) é guardada uma vez, em pares de pixels; ao ligar, o 6502
monta 7 cópias, uma para cada posição dentro de um grupo de 7 pares (2 bytes), no formato de
desenho: por cópia, o número de linhas e, por linha, dx (o primeiro byte, a partir da coluna da
imagem), n (bytes), n máscaras (AND: 1 = fica o fundo) e n dados (OR). A palavra de cada par na
fonte (4 bits): 0 = transparente; 4 + bit esquerdo * 2 + bit direito = um par opaco.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from maquete import IDX, NAMES, PAIR, RGB, to_tk, show, canvas  # noqa: E402
from cores import SCHEMES, vista_c  # noqa: E402
from jogadores import layer, CLEAR  # noqa: E402
from arte import figure  # noqa: E402  (o desenho final, estilo A: escolhido em 06/12/2026)
import lz  # noqa: E402
import modelo as M  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
B = os.path.join(ROOT, 'build')
COL = SCHEMES['B'][1]
YOU_SCALE, YOU_FEET, CPU_SCALE = 1.55, 206, 0.75
ANCHOR = 70                       # o par do corpo (x = 140) nas imagens dos jogadores
BAND = 16                         # as linhas do placar (0-15): os objetos não passam daí

# --- a perspectiva (a mesma conta das maquetes, tools/cores.py) ---------------------------------
def s_of(zu):
    """A escala na profundidade zu (unidades a partir da rede)."""
    zn = (zu - M.TABLE_NEAR // M.U) / 137.0
    return 1.0 / (1.0 + 0.7 * zn)


def proj_tables():
    sy0, kx, kh = [], [], []
    for zi in range(256):
        s = s_of(zi - 128)
        sy0.append(max(0, min(255, round(-81 + 257 * s))))
        kx.append(min(255, round(61 / 38 * s * 64)))
        kh.append(min(255, round(150 / 76 * s * 64)))
    return sy0, kx, kh


def screen(x, z, h, tabs):
    """Como o 6502: (par, linha) de um ponto (8.8), com as tabelas."""
    sy0, kx, kh = tabs
    zi = (z >> 8) + 128
    xu, hu = x >> 8, h >> 8

    def mul(v, k):
        q = (abs(v) * k) >> 6
        return -q if v < 0 else q
    return 70 + mul(xu, kx[zi]), sy0[zi] - mul(hu, kh[zi])


# --- as imagens em pares ----------------------------------------------------------------------
def pairs_of(lay, rows_range=range(192)):
    """Camada (P, CLEAR = transparente) -> {linha: [palavra de 4 bits por par]}."""
    a = np.array(lay)
    rows = {}
    for y in rows_range:
        r = []
        for p in range(140):
            l, rr = a[y, 2 * p], a[y, 2 * p + 1]
            if l == CLEAR and rr == CLEAR:
                r.append(0)
                continue
            names = [NAMES[v] if v != CLEAR else None for v in (l, rr)]
            if 'white' in names:
                r.append(4 + 3)
                continue
            bits = [0 if (n is None or n == 'black') else PAIR[n][k] for k, n in enumerate(names)]
            r.append(4 + bits[0] * 2 + bits[1])
        if any(r):
            rows[y] = r
    return rows


def sprite_from_rows(rows, anchor):
    """{linha: palavras} -> (topo, esquerda relativa ao anchor, [(início, palavras)])."""
    ys = sorted(rows)
    top = ys[0]
    left = min(next(i for i, v in enumerate(rows[y]) if v) for y in ys)
    out = []
    for y in range(top, ys[-1] + 1):
        r = rows.get(y, [0] * 140)
        idx = [i for i, v in enumerate(r) if v]
        if not idx:
            out.append((0, []))
            continue
        out.append((idx[0] - left, r[idx[0]:idx[-1] + 1]))
    return top, left - anchor, out


def player_sprite(scale, feet, shirt, paddle, pose, front):
    lay, d = layer()
    figure(d, ANCHOR * 2, feet, scale, shirt, paddle, pose, front, toss_ball=False)
    return sprite_from_rows(pairs_of(lay), ANCHOR)


def small_sprite(art):
    """Arte em texto ('W' branco, 'K' preto, '.' transparente), um caractere por par; o centro é
    o meio da arte."""
    rows = []
    for line in art:
        r = [{'W': 7, 'K': 4, '.': 0}[c] for c in line]
        idx = [i for i, v in enumerate(r) if v]
        rows.append((idx[0], r[idx[0]:idx[-1] + 1]) if idx else (0, []))
    return -(len(art) // 2), -(len(art[0]) // 2), rows


BALL_BIG = ['.W.', 'WWW', 'WWW', 'WWW', '.W.']
BALL_MID = ['WW', 'WW', 'WW', 'WW']
BALL_SMALL = ['W', 'W', 'W']
SHADOW_BIG = ['.KKK.', 'KKKKK', '.KKK.']
SHADOW_SMALL = ['KKK', 'KKK']
RING = ['..WWWW..', '.W....W.', 'W......W', 'W......W', 'W......W', 'W......W', '.W....W.', '..WWWW..']
# o segundo anel (com a dica: a bola alta o bastante para a cortada), em volta do primeiro
RING2 = ['....WWWW....', '..WW....WW..', '.W........W.', 'W..........W', 'W..........W', 'W..........W',
         'W..........W', 'W..........W', 'W..........W', '.W........W.', '..WW....WW..', '....WWWW....']


def shift_records(top_rows, s, pal):
    """As linhas pré-deslocadas de s pares, como src/shift.s as monta."""
    out = bytearray([len(top_rows)])
    for start, words in top_rows:
        data, mask, touched = {}, {}, set()
        for i, w in enumerate(words):
            if not w:
                continue
            p = s + start + i
            for k, bit in ((0, (w >> 1) & 1), (1, w & 1)):
                x = 2 * p + k
                b, m = x // 7, 1 << (x % 7)
                data[b] = data.get(b, 0) | (m if bit else 0)
                mask[b] = mask.get(b, 0xFF) & ~m & 0xFF
                touched.add(b)
        if not touched:
            out += bytes([0, 0])
            continue
        b0, b1 = min(touched), max(touched)
        ms, ds = [], []
        for b in range(b0, b1 + 1):
            m, d = mask.get(b, 0xFF), data.get(b, 0)
            if pal and b in touched:
                m &= 0x7F
                d |= 0x80
            ms.append(m)
            ds.append(d)
        out += bytes([b0, b1 - b0 + 1]) + bytes(ms) + bytes(ds)
    return bytes(out)


# os ciclos de src/draw.s (Draw, Erase) por linha e por byte, contados nas instruções, mais o
# trabalho por objeto (DrawObj, EraseAll); tools/confere_custo.py compara com o py65
D_OBJ, D_ROW, D_BYTE, D_EMPTY = 170, 116, 28, 36
E_OBJ, E_ROW, E_BYTE, E_EMPTY = 90, 103, 18, 36


def copy_cost(rec):
    """(ciclos de desenhar, ciclos de apagar) uma cópia pré-deslocada."""
    d, e = D_OBJ, E_OBJ
    i = 1
    for _ in range(rec[0]):
        n = rec[i + 1]
        if n:
            d += D_ROW + D_BYTE * n
            e += E_ROW + E_BYTE * n
        else:
            d += D_EMPTY
            e += E_EMPTY
        i += 2 + 2 * n
    return d, e


def source_bytes(rows):
    out = bytearray([len(rows)])
    for start, words in rows:
        out += bytes([start, len(words)])
        for i in range(0, len(words), 2):
            lo = words[i]
            hi = words[i + 1] if i + 1 < len(words) else 0
            out.append(lo | hi << 4)
    return bytes(out)


# --- texto ------------------------------------------------------------------------------------
FONT = {  # 3x5
    '0': '111101101101111', '1': '010110010010111', '2': '111001111100111', '3': '111001111001111',
    '4': '101101111001001', '5': '111100111001111', '6': '111100111101111', '7': '111001001001001',
    '8': '111101111101111', '9': '111101111001111', '-': '000000111000000', ' ': '0' * 15,
    'A': '010101111101101', 'B': '110101110101110', 'C': '111100100100111', 'D': '110101101101110',
    'E': '111100110100111', 'F': '111100110100100', 'G': '111100101101111', 'H': '101101111101101',
    'I': '111010010010111', 'J': '001001001101111', 'K': '101101110101101', 'L': '100100100100111',
    'M': '101111111101101', 'N': '110101101101101', 'O': '111101101101111', 'P': '111101111100100',
    'Q': '111101101111001', 'R': '110101110101101', 'S': '111100111001111', 'T': '111010010010010',
    'U': '101101101101111', 'V': '101101101101010', 'W': '101101111111101', 'X': '101101010101101',
    'Y': '101101010010010', 'Z': '111001010100111', ':': '000010000010000', '.': '000000000000010',
    '+': '000010111010000', '!': '010010010000010', '(': '010100100100010', ')': '010001001001010',
    '/': '001001010100100', ',': '000000000010100',
}


def text(d, x, y, s, color='white', scale=2):
    """Texto na fonte 3x5, cada ponto scale x scale pixels (x par: os pares ficam alinhados)."""
    for ch in s:
        g = FONT[ch]
        for i, c in enumerate(g):
            if c == '1':
                cx, cy = x + (i % 3) * scale, y + (i // 3) * scale
                d.rectangle((cx, cy, cx + scale - 1, cy + scale - 1), fill=IDX[color])
        x += 4 * scale


def text_bytes(s, scale=2):
    """Um texto branco sobre preto em bytes do TK2000: linhas de 5 * scale, colunas de bytes a
    partir de um byte par (o texto começa no pixel 0 do byte)."""
    w = len(s) * 4 * scale
    nb = (w + 6) // 7 + ((w + 6) // 7) % 2
    im, d = canvas('black')
    text(d, 0, 0, s, scale=scale)
    lines = to_tk(im)
    return nb, [lines[y][:nb] for y in range(5 * scale)]


DIGIT_ROWS = 10


def digit_glyphs():
    """Os dígitos (e o espaço) de 2 pixels por ponto: 6 pixels, um byte por linha."""
    out = []
    for ch in '0123456789 ':
        im, d = canvas('black')
        text(d, 0, 0, ch)
        lines = to_tk(im)
        out.append([lines[y][0] for y in range(DIGIT_ROWS)])
    return out


# o placar: colunas de byte (pares) dos dígitos
SCORE_COLS = {'you': (6, 8), 'cpu': (32, 34), 'sets': (18, 22)}


def background():
    im, d, proj = vista_c(COL, players=False)
    d.rectangle((0, 0, 279, BAND - 1), fill=IDX['black'])
    text(d, 8, 3, 'VOCE')
    text(d, 140, 3, '-')
    text(d, 196, 3, 'CPU')
    return im


TITLE_ROWS = {'level': 104, 'hint': 118, 'move': 132}
TITLE_COL = 26                    # a coluna (byte, par) dos campos que mudam


def title():
    im, d = canvas('black')
    text(d, 32, 14, 'TENIS DE MESA', scale=4)
    # uma mesa pequena, como a do jogo
    d.polygon([(100, 52), (180, 52), (204, 88), (76, 88)], fill=IDX['blue'])
    d.line((100, 52, 180, 52), fill=IDX['white'], width=2)
    d.line((76, 88, 204, 88), fill=IDX['white'], width=2)
    d.line((100, 52, 76, 88), fill=IDX['white'], width=2)
    d.line((180, 52, 204, 88), fill=IDX['white'], width=2)
    d.rectangle((140, 52, 141, 88), fill=IDX['white'])
    d.rectangle((84, 66, 196, 70), fill=IDX['white'])
    d.ellipse((150, 40, 156, 46), fill=IDX['white'])
    text(d, 40, TITLE_ROWS['level'], 'NIVEL    (1-5):')
    text(d, 40, TITLE_ROWS['hint'], 'DICA       (D):')
    text(d, 40, TITLE_ROWS['move'], 'ANDAR      (V):')
    text(d, 40, 152, 'ESPACO: JOGAR')
    text(d, 8, 168, 'SETAS: ANDAR   ESPACO: BATER')
    text(d, 8, 180, 'SETA+ESPACO: MIRAR  CIMA: CORTAR')
    return im


FONT58 = os.path.join(ROOT, 'reference/5x8-ISO8859-1.pcf.gz')


def text58(d, x, y, s, color='white'):
    """Texto na fonte 5x8 do X11 (com minúsculas; reference/): cada ponto vira um par de pixels
    (x par), 8 linhas a partir de y."""
    import gzip
    from PIL import ImageFont, PcfFontFile
    pil = os.path.join(B, 'font5x8')
    if not os.path.exists(pil + '.pil'):
        PcfFontFile.PcfFontFile(gzip.open(FONT58)).save(pil)
    font = ImageFont.load(pil + '.pil')
    img = Image.new('1', (len(s) * 5 + 8, 10), 0)
    ImageDraw.Draw(img).text((0, 0), s, font=font, fill=1)
    px = img.load()
    for gy in range(8):
        for gx in range(img.size[0]):
            if px[gx, gy]:
                d.rectangle((x + 2 * gx, y + gy, x + 2 * gx + 1, y + gy), fill=IDX[color])


CREDIT = 'by Claude & Ramurti'


def splash():
    """A tela de abertura (enquanto o jogo prepara as imagens): o jogo, o título e o crédito."""
    im, d, proj = vista_c(COL, players=False)
    d.rectangle((0, 0, 279, 30), fill=IDX['black'])
    lay, ld = layer()
    cpu_feet = round(proj(0.25, 1.12)[1])
    figure(ld, 160, cpu_feet, CPU_SCALE, COL['cpu'], COL['cpu_p'], 'esquerda', True, toss_ball=False)
    figure(ld, 56, YOU_FEET, YOU_SCALE, COL['you'], COL['you_p'], 'direita', False, toss_ball=False)
    a = np.array(lay)
    px = im.load()
    for yy in range(192):
        for xx in range(280):
            if a[yy, xx] != CLEAR:
                px[xx, yy] = int(a[yy, xx])
    bx, by = proj(0.30, 0.45, 0.30)
    d.ellipse((bx - 3, by - 3, bx + 3, by + 3), fill=IDX['white'])
    sx, sy = proj(0.30, 0.45)
    d.ellipse((sx - 4, sy - 1, sx + 4, sy + 1), fill=IDX['black'])
    text(d, 32, 6, 'TENIS DE MESA', scale=4)
    w = len(CREDIT) * 10
    text58(d, (276 - w) & ~1, 182, CREDIT)
    return im


def page_image(im):
    """A imagem como a página 1 inteira ($2000-$3FFF, com os buracos da hi-res em zero)."""
    lines = to_tk(im)
    mem = bytearray(0x2000)
    for y, row in enumerate(lines):
        a = (y & 7) * 0x400 + ((y >> 3) & 7) * 0x80 + (y >> 6) * 40
        mem[a:a + 40] = bytes(row)
    return bytes(mem)


def inc_bytes(name, data, per=16):
    out = ['%s:' % name]
    for i in range(0, len(data), per):
        out.append('        .byte   ' + ', '.join('$%02X' % v for v in data[i:i + per]))
    return out


def main():
    os.makedirs(B, exist_ok=True)
    # as imagens: (nome, topo, esquerda, linhas, paleta 1?)
    sprites = []
    for pose in ('pronto', 'direita', 'esquerda', 'saque'):
        top, left, rows = player_sprite(YOU_SCALE, YOU_FEET, COL['you'], COL['you_p'], pose, False)
        sprites.append(('you_' + pose, top, left, rows, 0))
    tabs = proj_tables()
    cpu_feet = tabs[0][(M.CPU_Z >> 8) + 128]
    for pose in ('pronto', 'direita', 'esquerda', 'saque'):
        top, left, rows = player_sprite(CPU_SCALE, cpu_feet, COL['cpu'], COL['cpu_p'], pose, True)
        sprites.append(('cpu_' + pose, top, left, rows, 1))
    for name, art in (('ball_big', BALL_BIG), ('ball_mid', BALL_MID), ('ball_small', BALL_SMALL),
                      ('shadow_big', SHADOW_BIG), ('shadow_small', SHADOW_SMALL), ('ring', RING),
                      ('ring2', RING2)):
        top, left, rows = small_sprite(art)
        sprites.append((name, top, left, rows, 0))

    # os jogadores, nos limites do andar, ficam inteiros na tela (pares 0-139)
    for name, top, left, rows, pal in sprites[:8]:
        zi, lim = ((M.YOU_Z >> 8) + 128, (M.PLAYER_MIN, M.PLAYER_MAX)) if name.startswith('you') else \
            ((M.CPU_Z >> 8) + 128, (-M.CPU_MAX, M.CPU_MAX))
        right = left + max(st + len(w) for st, w in rows) - 1
        lo, hi = screen(lim[0], 0, 0, tabs)[0], screen(lim[1], 0, 0, tabs)[0]
        kx = tabs[1][zi]
        lo = 70 - ((-lim[0] >> 8) * kx >> 6)
        hi = 70 + ((lim[1] >> 8) * kx >> 6)
        assert lo + left >= 0 and hi + right <= 139, '%s sai da tela: %d..%d' % (name, lo + left, hi + right)
    # onde vão as cópias pré-deslocadas: as do computador em $0400 (livre depois da carga), as suas e
    # as da bola sob a ROM
    # (a abertura compactada, em $F700, já foi para a tela quando as imagens são montadas: elas podem
    # ocupar o lugar dela)
    regions = {'high': [0xC200, 0xFFF0], 'low': [0x0400, 0x2000]}
    ptrs, expected = [], {}
    for name, top, left, rows, pal in sprites:
        reg = regions['low'] if name.startswith('cpu_') or name == 'ring2' else regions['high']
        for s in range(7):
            rec = shift_records(rows, s, pal)
            ptrs.append(reg[0])
            expected[reg[0]] = rec
            reg[0] += len(rec)
        assert reg[0] <= reg[1], '%s: não cabe (%04X > %04X)' % (name, reg[0], reg[1])
    print('imagens: sob a ROM até $%04X, em $0400 até $%04X' % (regions['high'][0], regions['low'][0]))
    blob = bytearray()
    for a in sorted(expected):
        blob += a.to_bytes(2, 'little') + len(expected[a]).to_bytes(2, 'little') + expected[a]
    open(B + '/sprites.bin', 'wb').write(blob)

    out = ['; Gerado por tools/mkgfx.py: não edite.', '']
    out.append('SPRITES = %d' % len(sprites))
    for i, (name, *_rest) in enumerate(sprites):
        out.append('SPR_%s = %d' % (name.upper(), i))
    out.append('ANCHOR = %d' % ANCHOR)
    out.append('BAND = %d' % BAND)
    out.append('DIGIT_ROWS = %d' % DIGIT_ROWS)
    for k, (a, b) in SCORE_COLS.items():
        out.append('SCORE_%s_A = %d' % (k.upper(), a))
        out.append('SCORE_%s_B = %d' % (k.upper(), b))
    for k, v in TITLE_ROWS.items():
        out.append('TITLE_%s = %d' % (k.upper(), v))
    out.append('TITLE_COL = %d' % TITLE_COL)
    out.append('ZI_YOU = %d' % ((M.YOU_Z >> 8) + 128))
    # o tamanho da bola e da sombra pela distância (z, unidades): onde a mesa passa das linhas 130,
    # 90 e 110 da tela (antes o tamanho vinha da linha da bola, e uma bola alta perto de você
    # parecia menor)
    sy0 = tabs[0]
    for name, row in (('Z_BALL_BIG', 130), ('Z_BALL_MID', 90), ('Z_SHADOW_BIG', 110)):
        out.append('%s = %d' % (name, max(zi - 128 for zi in range(256) if sy0[zi] >= row)))
    out.append('ZI_CPU = %d' % ((M.CPU_Z >> 8) + 128))
    out.append('HIGH_END = $%04X' % regions['high'][0])
    out.append('LOW_END = $%04X' % regions['low'][0])
    out.append('')
    out.append('        .rodata')
    out.append('SprSrcLo:   .byte   ' + ', '.join('<Src_%s' % n for n, *_ in sprites))
    out.append('SprSrcHi:   .byte   ' + ', '.join('>Src_%s' % n for n, *_ in sprites))
    out.append('SprPal:     .byte   ' + ', '.join(str(p) for *_, p in sprites))
    out.append('SprTop:     .byte   ' + ', '.join(str(t & 0xFF) for _, t, *_ in sprites))
    out.append('SprLeft:    .byte   ' + ', '.join(str(l & 0xFF) for _, _, l, *_ in sprites))
    out.append('SprRows:    .byte   ' + ', '.join(str(len(r)) for _, _, _, r, _ in sprites))
    dcost, ecost = [], []
    for name, top, left, rows, pal in sprites:
        for sh in range(7):
            d, e = copy_cost(shift_records(rows, sh, pal))
            dcost.append(d // 8)
            ecost.append(e // 8)
    x0s, x1s, krows = [], [], []
    for name, top, left, rows, pal in sprites:
        for sh in range(7):
            rec = shift_records(rows, sh, pal)
            lo, hi, i = 99, 0, 1
            for _ in range(rec[0]):
                n = rec[i + 1]
                if n:
                    lo, hi = min(lo, rec[i]), max(hi, rec[i] + n)
                i += 2 + 2 * n
            x0s.append(lo)
            x1s.append(hi)
            krows.append(rec[0])
    out.append('SprX0:      .byte   ' + ', '.join(str(v) for v in x0s))
    out.append('SprX1:      .byte   ' + ', '.join(str(v) for v in x1s))
    out.append('SprKRows:   .byte   ' + ', '.join(str(v) for v in krows))
    out.append('SprDCostLo: .byte   ' + ', '.join(str(c & 0xFF) for c in dcost))
    out.append('SprDCostHi: .byte   ' + ', '.join(str(c >> 8) for c in dcost))
    out.append('SprECostLo: .byte   ' + ', '.join(str(c & 0xFF) for c in ecost))
    out.append('SprECostHi: .byte   ' + ', '.join(str(c >> 8) for c in ecost))
    out.append('SprPtrLo:   .byte   ' + ', '.join('$%02X' % (p & 0xFF) for p in ptrs))
    out.append('SprPtrHi:   .byte   ' + ', '.join('$%02X' % (p >> 8) for p in ptrs))
    for name, top, left, rows, pal in sprites:
        out += inc_bytes('Src_%s' % name, source_bytes(rows))
    sy0, kx, kh = tabs
    out += inc_bytes('ProjY0', sy0)
    out += inc_bytes('ProjKX', kx)
    out += inc_bytes('ProjKH', kh)
    glyphs = digit_glyphs()
    out += inc_bytes('Digits', [g[r] for g in glyphs for r in range(DIGIT_ROWS)])
    # textos (título e fim de jogo): largura em bytes, depois as linhas
    texts = {'SIM': 'SIM   ', 'NAO': 'NAO   ', 'LENTA': 'LENTA ', 'NORMAL': 'NORMAL', 'RAPIDA': 'RAPIDA',
             'WIN': ' VOCE GANHOU! ', 'LOSE': 'O CPU GANHOU! ', 'AGAIN': 'ESPACO: DE NOVO',
             'DEMO': 'DEMONSTRACAO'}
    for k, v in texts.items():
        nb, lines = text_bytes(v)
        out.append('TXT_%s_W = %d' % (k, nb))
        out += inc_bytes('Txt_%s' % k, [b for line in lines for b in line])
    open(os.path.join(ROOT, 'src/gfx.inc'), 'w').write('\n'.join(out) + '\n')

    for name, im in (('fundo', background()), ('titulo', title()), ('abertura', splash())):
        mem = page_image(im)
        comp = lz.compress(mem)
        assert lz.decompress(comp) == mem
        open(B + '/%s.lz' % name, 'wb').write(comp)
        show(to_tk(im)).resize((560, 384), Image.NEAREST).save(B + '/%s.png' % name)
        print('%s: %d bytes compactados' % (name, len(comp)))
    print('ok src/gfx.inc')


if __name__ == '__main__':
    main()
