#!/usr/bin/env python3
"""O protótipo jogável no PC (etapa 3): o modelo (tools/modelo.py) com a vista C, as cores B e
os jogadores A, para acertar a sensação do jogo antes do TK2000. O desenho é o das maquetes
(o fundo com as regras de cor do TK2000; os jogadores e a bola desenhados por cima, sem elas).

    .venv/bin/python tools/prototipo.py [--nivel 1|2|3]

Teclas: ← → andar; ESPAÇO golpe (no saque: lança, e de novo para bater); com ← ou → o golpe vai
para esse lado; ↑ + ESPAÇO cortada (bola alta), ↓ + ESPAÇO bola cortada para trás (lenta);
1, 2, 3 recomeça nesse nível; P pausa; ESC sai.
Ajustes: Ctrl+N liga/desliga a dica (um anel na bola quando ela pode ser rebatida); Ctrl+R troca
o jogador por só uma raquete grande (e volta); V troca a velocidade do andar (lenta, normal,
rápida: em todas ele acelera enquanto a seta fica apertada).

Teste sem janela: --auto (o computador joga por você) --quadros N --capturas PASTA
(--raquete e --dica começam com esses ajustes ligados)
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pygame  # noqa: E402
from PIL import Image  # noqa: E402
from maquete import IDX, NAMES, RGB, to_tk, show  # noqa: E402
from cores import SCHEMES, vista_c  # noqa: E402
from jogadores import figure, layer, CLEAR, POSES  # noqa: E402
import modelo as M  # noqa: E402

SCALE = 3
COL = SCHEMES['B'][1]
YOU_FEET, YOU_SCALE, CPU_SCALE = 206, 1.55, 0.75
ANCHOR = 140


def proj(x, z, h=0):
    """Unidades do modelo (8.8) -> pixel da tela do TK2000 (280x192), a câmera das maquetes."""
    zn = z / M.TABLE_Z
    s = 1.0 / (1.0 + 0.7 * zn)
    return 140 + (x / M.HALF_W) * 122 * s, -81 + 257 * s - 150 * (h / (76 * M.U)) * s


def sprite(scale, feet, shirt, paddle, pose, front):
    lay, d = layer()
    figure(d, ANCHOR, feet, scale, shirt, paddle, pose, front, toss_ball=False)
    a = np.array(lay)
    rgba = np.zeros((192, 280, 4), np.uint8)
    for i, n in enumerate(NAMES):
        rgba[a == i, :3] = RGB[n]
        rgba[a == i, 3] = 255
    img = Image.fromarray(rgba, 'RGBA').resize((280 * SCALE, 192 * SCALE), Image.NEAREST)
    return pygame.image.frombuffer(img.tobytes(), img.size, 'RGBA').convert_alpha()


def tone(freq, ms, vol=0.35, noise=False):
    n = int(44100 * ms / 1000)
    t = np.arange(n)
    if noise:
        w = np.sign(np.random.RandomState(freq).uniform(-1, 1, n))
    else:
        w = np.sign(np.sin(2 * np.pi * freq * t / 44100))
    w = (w * vol * 32767 * np.exp(-t / (n / 3))).astype(np.int16)
    return pygame.mixer.Sound(buffer=np.ascontiguousarray(w).tobytes())


def main():
    args = sys.argv[1:]
    level = int(args[args.index('--nivel') + 1]) if '--nivel' in args else 2
    auto = '--auto' in args
    frames = int(args[args.index('--quadros') + 1]) if '--quadros' in args else None
    shots = args[args.index('--capturas') + 1] if '--capturas' in args else None
    pygame.mixer.pre_init(44100, -16, 1, 256)
    pygame.init()
    screen = pygame.display.set_mode((280 * SCALE, 192 * SCALE))
    pygame.display.set_caption('Tênis de mesa (protótipo)')
    bg_img = show(to_tk(vista_c(COL, players=False)[0])).resize((280 * SCALE, 192 * SCALE), Image.NEAREST)
    bg = pygame.image.frombuffer(bg_img.tobytes(), bg_img.size, 'RGB').convert()
    _, cpu_feet = proj(0, M.CPU_Z)
    you_spr = {p: sprite(YOU_SCALE, YOU_FEET, COL['you'], COL['you_p'], p, False) for p in POSES + ['pronto_e']}
    cpu_spr = {p: sprite(CPU_SCALE, cpu_feet, COL['cpu'], COL['cpu_p'], p, True) for p in POSES}
    try:
        snd = {'hit': tone(330, 30, noise=True), 'bounce': tone(1200, 12), 'net': tone(180, 60),
               'point': tone(880, 160)}
    except pygame.error:
        snd = {}
    font = pygame.font.Font(None, 14 * SCALE)
    small = pygame.font.Font(None, 9 * SCALE)
    hint, racket, move = '--dica' in args, '--raquete' in args, 'normal'
    note, note_t = '', 0

    def new_game():
        return M.Game(level=level, auto=auto, racket_only=racket, move=move)
    def draw_ball():
        b = game.ball
        if b.live or game.state in ('serve', 'toss'):
            if b.over_table():
                sx, sy = proj(b.x, b.z, 0)
                r = 3 * SCALE * (sy / 176)
                pygame.draw.ellipse(screen, (0, 0, 0), (sx * SCALE - r * 1.4, sy * SCALE - r * 0.6, r * 2.8, r * 1.2))
            bx, by = proj(b.x, b.z, b.h)
            r = max(SCALE, 3 * SCALE * (by / 176) ** 0.5)
            pygame.draw.circle(screen, (255, 255, 255), (bx * SCALE, by * SCALE), r)
            if hint and game.can_hit(0):
                pygame.draw.circle(screen, (32, 176, 176), (bx * SCALE, by * SCALE), r + 4 * SCALE, 2 * SCALE)

    game = new_game()
    clock = pygame.time.Clock()
    paused, n = False, 0
    if shots:
        os.makedirs(shots, exist_ok=True)
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                level = e.key - pygame.K_0
                game = new_game()
            ctrl = e.type == pygame.KEYDOWN and e.mod & pygame.KMOD_CTRL
            if ctrl and e.key == pygame.K_n:
                hint = not hint
                note, note_t = 'dica: %s' % ('ligada' if hint else 'desligada'), 120
            if ctrl and e.key == pygame.K_r:
                racket = game.racket_only = not game.racket_only
                note, note_t = 'so a raquete' if racket else 'com o jogador', 120
            if e.type == pygame.KEYDOWN and e.key == pygame.K_v:
                move = game.move = {'lenta': 'normal', 'normal': 'rapida', 'rapida': 'lenta'}[game.move]
                note, note_t = 'velocidade: %s' % move, 120
            if e.type == pygame.KEYDOWN and e.key == pygame.K_p:
                paused = not paused
        if not paused:
            k = pygame.key.get_pressed()
            keys = {name for name, key in (('left', pygame.K_LEFT), ('right', pygame.K_RIGHT),
                                           ('up', pygame.K_UP), ('down', pygame.K_DOWN),
                                           ('space', pygame.K_SPACE)) if k[key]}
            game.step(keys)
            for ev in game.events:
                if ev in snd:
                    snd[ev].play()
        # desenho: do fundo para a frente (computador, bola, você)
        screen.blit(bg, (0, 0))
        cx, _ = proj(game.cpu.x, M.CPU_Z)
        screen.blit(cpu_spr[game.cpu.pose], ((cx - ANCHOR) * SCALE, 0))
        b = game.ball
        if not game.racket_only:
            draw_ball()
        if game.racket_only:
            # a raquete grande, na altura da bola quando ela vem (senão a meia altura)
            rh = 10 * M.U
            if b.live and game.last_hit == 1 and b.z < 50 * M.U:
                rh = max(0, min(30 * M.U, b.h))
            rx, ry = proj(game.racket_x(), M.HIT_Z, rh)
            rw = M.BIG_RACKET_R / M.U * 122 / 38 * 1.04
            if game.you.swing:
                ry -= 5
            pygame.draw.line(screen, (255, 255, 255), (rx * SCALE, ry * SCALE),
                             ((rx + rw * 0.5) * SCALE, (ry + rw * 1.2) * SCALE), 4 * SCALE)
            pygame.draw.ellipse(screen, (255, 255, 255), ((rx - rw - 2) * SCALE, (ry - rw * 0.85 - 2) * SCALE,
                                                         (2 * rw + 4) * SCALE, (1.7 * rw + 4) * SCALE))
            pygame.draw.ellipse(screen, (32, 192, 0), ((rx - rw) * SCALE, (ry - rw * 0.85) * SCALE,
                                                       2 * rw * SCALE, 1.7 * rw * SCALE))
        else:
            ux, _ = proj(game.you.x, M.YOU_Z)
            screen.blit(you_spr[game.you.pose], ((ux - ANCHOR) * SCALE, 0))
        if game.racket_only:
            draw_ball()
        pygame.draw.rect(screen, (0, 0, 0), (0, 0, 280 * SCALE, 15 * SCALE))
        txt = 'VOCE %2d     %d-%d     CPU %2d' % (game.score[0], game.sets[0], game.sets[1], game.score[1])
        s = font.render(txt, False, (255, 255, 255))
        screen.blit(s, ((280 * SCALE - s.get_width()) // 2, 3 * SCALE))
        msg = ''
        if game.state == 'serve' and game.server == 0 and not auto:
            msg = 'ESPACO: lancar a bola'
        elif game.state == 'toss' and game.server == 0 and not auto:
            msg = 'ESPACO de novo: bater'
        elif game.state == 'point':
            msg = game.reason
        elif game.state == 'over':
            msg = 'fim: %s (1, 2, 3: de novo)' % ('voce ganhou' if game.sets[0] > game.sets[1] else 'o computador ganhou')
        if note_t:
            note_t -= 1
            msg = note
        if paused:
            msg = 'pausa (P)'
        if msg:
            s = small.render(msg, False, (255, 255, 255))
            screen.blit(s, ((280 * SCALE - s.get_width()) // 2, 182 * SCALE))
        pygame.display.flip()
        n += 1
        if shots and n % 60 == 0:
            pygame.image.save(screen, '%s/q%05d.png' % (shots, n))
        if frames and n >= frames:
            return
        clock.tick(60 if not frames else 0)


if __name__ == '__main__':
    main()
