#!/usr/bin/env python3
"""O protótipo jogável no PC (etapa 3): o modelo (tools/modelo.py) com a vista C, as cores B e
os jogadores A, para acertar a sensação do jogo antes do TK2000. O desenho é o das maquetes
(o fundo com as regras de cor do TK2000; os jogadores e a bola desenhados por cima, sem elas).

    .venv/bin/python tools/prototipo.py [--nivel 1-5]

Teclas: ← → andar (acelera enquanto a seta fica apertada); ESPAÇO golpe (no saque: lança, e de
novo para bater); com ← ou → o golpe vai para esse lado; ↑ + ESPAÇO cortada (bola alta), ↓ +
ESPAÇO bola cortada para trás (lenta); 1 a 5 recomeça nesse nível; P pausa; ESC sai.
Joystick ou controle: a alavanca (ou a cruz) anda e mira, qualquer botão é o golpe.
Ajustes: Ctrl+N liga/desliga a dica (um anel na bola quando é hora de bater; ligada no começo
dos níveis 1 e 2); V troca a velocidade do andar (lenta, normal, rápida).

Sem janela / vídeo: --robo (tools/robo.py joga por você, como uma pessoa) --auto (o computador
joga por você, sabendo tudo) --quadros N --capturas PASTA --video ARQ.mp4 (com o som)
--um-set (para no fim do primeiro set)
"""
import os
import subprocess
import sys
import wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pygame  # noqa: E402
from PIL import Image  # noqa: E402
from maquete import IDX, NAMES, RGB, to_tk, show  # noqa: E402
from cores import SCHEMES, vista_c  # noqa: E402
from jogadores import layer, CLEAR, POSES  # noqa: E402
from arte import figure  # noqa: E402
import modelo as M  # noqa: E402
from robo import Robo  # noqa: E402

SCALE = 3
COL = SCHEMES['B'][1]
YOU_FEET, YOU_SCALE, CPU_SCALE = 206, 1.55, 0.75
ANCHOR = 140


def proj(x, z, h=0):
    """Unidades do modelo (8.8) -> pixel da tela do TK2000 (280x192), a câmera das maquetes."""
    zn = (z - M.TABLE_NEAR) / (M.TABLE_FAR - M.TABLE_NEAR + M.U)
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


def tone_wave(freq, ms, vol=0.35, noise=False):
    n = int(44100 * ms / 1000)
    t = np.arange(n)
    if noise:
        w = np.sign(np.random.RandomState(freq).uniform(-1, 1, n))
    else:
        w = np.sign(np.sin(2 * np.pi * freq * t / 44100))
    return (w * vol * 32767 * np.exp(-t / (n / 3))).astype(np.int16)


SOUNDS = {'hit': (330, 30, 0.35, True), 'bounce': (1200, 12, 0.35, False), 'net': (180, 60, 0.35, False),
          'point': (880, 160, 0.35, False)}


def joy_keys(joys):
    """Joystick ou controle: alavanca ou cruz = setas, qualquer botão = espaço."""
    keys = set()
    for j in joys:
        x = y = 0.0
        if j.get_numaxes() >= 2:
            x, y = j.get_axis(0), j.get_axis(1)
        if j.get_numhats():
            hx, hy = j.get_hat(0)
            x, y = x or hx, y or -hy
        if x < -0.5:
            keys.add('left')
        if x > 0.5:
            keys.add('right')
        if y < -0.5:
            keys.add('up')
        if y > 0.5:
            keys.add('down')
        if any(j.get_button(i) for i in range(j.get_numbuttons())):
            keys.add('space')
    return keys


def main():
    args = sys.argv[1:]
    opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d  # noqa: E731
    level = int(opt('--nivel', 2))
    auto, robot = '--auto' in args, '--robo' in args
    frames = int(opt('--quadros', 0)) or None
    shots, video = opt('--capturas'), opt('--video')
    one_set, set_end = '--um-set' in args, None
    pygame.mixer.pre_init(44100, -16, 1, 256)
    pygame.init()
    screen = pygame.display.set_mode((280 * SCALE, 192 * SCALE))
    pygame.display.set_caption('Tênis de mesa (protótipo)')
    bg_img = show(to_tk(vista_c(COL, players=False)[0])).resize((280 * SCALE, 192 * SCALE), Image.NEAREST)
    bg = pygame.image.frombuffer(bg_img.tobytes(), bg_img.size, 'RGB').convert()
    _, cpu_feet = proj(0, M.CPU_Z)
    you_spr = {p: sprite(YOU_SCALE, YOU_FEET, COL['you'], COL['you_p'], p, False) for p in POSES + ['pronto_e']}
    cpu_spr = {p: sprite(CPU_SCALE, cpu_feet, COL['cpu'], COL['cpu_p'], p, True) for p in POSES}
    waves = {k: tone_wave(*v) for k, v in SOUNDS.items()}
    try:
        snd = {k: pygame.mixer.Sound(buffer=np.ascontiguousarray(w).tobytes()) for k, w in waves.items()}
    except pygame.error:
        snd = {}
    font = pygame.font.Font(None, 14 * SCALE)
    small = pygame.font.Font(None, 9 * SCALE)
    move = 'normal'
    hint_set = None                 # Ctrl+N: None = o padrão do nível
    note, note_t = '', 0
    joys = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]

    def new_game():
        g = M.Game(level=level, auto=auto, move=move)
        g.robo = Robo(g, hint=M.YOU_LEVELS[level][5] if hint_set is None else hint_set) if robot else None
        return g

    def hint_on():
        return M.YOU_LEVELS[level][5] if hint_set is None else hint_set

    game = new_game()
    clock = pygame.time.Clock()
    paused, n = False, 0
    audio_events = []
    ff = None
    if video:
        os.makedirs(os.path.dirname(os.path.abspath(video)), exist_ok=True)
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                               '-s', '%dx%d' % (280 * SCALE, 192 * SCALE), '-framerate', '60', '-i', '-',
                               '-c:v', 'libx264', '-crf', '22', '-pix_fmt', 'yuv420p', video + '.tmp.mp4'],
                              stdin=subprocess.PIPE)
    if shots:
        os.makedirs(shots, exist_ok=True)
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return finish(ff, video, audio_events, waves, n)
            if e.type == pygame.JOYDEVICEADDED:
                joys = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]
                note, note_t = 'controle conectado', 120
            if e.type == pygame.KEYDOWN and pygame.K_1 <= e.key <= pygame.K_5:
                level = e.key - pygame.K_0
                game = new_game()
                note, note_t = 'nivel %d' % level, 120
            ctrl = e.type == pygame.KEYDOWN and e.mod & pygame.KMOD_CTRL
            if ctrl and e.key == pygame.K_n:
                hint_set = not hint_on()
                note, note_t = 'dica: %s' % ('ligada' if hint_set else 'desligada'), 120
            if e.type == pygame.KEYDOWN and e.key == pygame.K_v:
                move = game.move = {'lenta': 'normal', 'normal': 'rapida', 'rapida': 'lenta'}[game.move]
                note, note_t = 'velocidade: %s' % move, 120
            if e.type == pygame.KEYDOWN and e.key == pygame.K_p:
                paused = not paused
        if not paused:
            if game.robo:
                keys = game.robo.keys()
            else:
                k = pygame.key.get_pressed()
                keys = {name for name, key in (('left', pygame.K_LEFT), ('right', pygame.K_RIGHT),
                                               ('up', pygame.K_UP), ('down', pygame.K_DOWN),
                                               ('space', pygame.K_SPACE)) if k[key]} | joy_keys(joys)
            game.step(keys)
            for ev in game.events:
                if ev in snd and not video:
                    snd[ev].play()
                if ev in waves:
                    audio_events.append((n, ev))
        # desenho: do fundo para a frente (computador, bola, você)
        screen.blit(bg, (0, 0))
        cx, _ = proj(game.cpu.x, M.CPU_Z)
        screen.blit(cpu_spr[game.cpu.pose], ((cx - ANCHOR) * SCALE, 0))
        b = game.ball
        if b.live or game.state in ('serve', 'toss'):
            if b.over_table():
                sx, sy = proj(b.x, b.z, 0)
                r = 3 * SCALE * (sy / 176)
                pygame.draw.ellipse(screen, (0, 0, 0), (sx * SCALE - r * 1.4, sy * SCALE - r * 0.6, r * 2.8, r * 1.2))
            bx, by = proj(b.x, b.z, b.h)
            r = max(SCALE, 3 * SCALE * (proj(b.x, b.z, 0)[1] / 176) ** 0.5)   # pela distância
            pygame.draw.circle(screen, (255, 255, 255), (bx * SCALE, by * SCALE), r)
            if hint_on() and game.hint():
                pygame.draw.circle(screen, (32, 176, 176), (bx * SCALE, by * SCALE), r + 4 * SCALE, 2 * SCALE)
                if b.h > 18 * M.U:      # alta o bastante para a cortada: o segundo anel
                    pygame.draw.circle(screen, (32, 176, 176), (bx * SCALE, by * SCALE), r + 8 * SCALE, 2 * SCALE)
        ux, _ = proj(game.you.x, M.YOU_Z)
        screen.blit(you_spr[game.you.pose], ((ux - ANCHOR) * SCALE, 0))
        pygame.draw.rect(screen, (0, 0, 0), (0, 0, 280 * SCALE, 15 * SCALE))
        txt = 'VOCE %2d     %d-%d     CPU %2d' % (game.score[0], game.sets[0], game.sets[1], game.score[1])
        s = font.render(txt, False, (255, 255, 255))
        screen.blit(s, ((280 * SCALE - s.get_width()) // 2, 3 * SCALE))
        msg = ''
        if game.state == 'serve' and game.server == 0 and not (auto or robot):
            msg = 'ESPACO: lancar a bola'
        elif game.state == 'toss' and game.server == 0 and not (auto or robot):
            msg = 'ESPACO de novo: bater'
        elif game.state == 'point':
            msg = game.reason
        elif game.state == 'over':
            msg = 'fim: %s (1 a 5: de novo)' % ('voce ganhou' if game.sets[0] > game.sets[1] else 'o computador ganhou')
        if note_t:
            note_t -= 1
            msg = note
        if paused:
            msg = 'pausa (P)'
        if msg:
            s = small.render(msg, False, (255, 255, 255))
            screen.blit(s, ((280 * SCALE - s.get_width()) // 2, 182 * SCALE))
        pygame.display.flip()
        if ff:
            ff.stdin.write(pygame.image.tobytes(screen, 'RGB'))
        n += 1
        if shots and n % 60 == 0:
            pygame.image.save(screen, '%s/q%05d.png' % (shots, n))
        if one_set and sum(game.sets) and game.state != 'point' and set_end is None:
            set_end = n + 90                # mais um segundo e meio com o placar final
        if (frames and n >= frames) or (set_end and n >= set_end) or \
                (video and game.state == 'over' and game.timer == 0 and n % 120 == 0):
            return finish(ff, video, audio_events, waves, n)
        clock.tick(0 if (frames or video) else 60)


def finish(ff, video, events, waves, n):
    """Fecha o vídeo e junta o som (os eventos de cada quadro, misturados num WAV)."""
    if not ff:
        return
    ff.stdin.close()
    ff.wait()
    track = np.zeros(int(n * 44100 / 60) + 44100, np.int32)
    for f, ev in events:
        w = waves[ev]
        i = int(f * 44100 / 60)
        track[i:i + len(w)] += w
    wav = video + '.wav'
    with wave.open(wav, 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(44100)
        out.writeframes(np.clip(track, -32768, 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', video + '.tmp.mp4', '-i', wav, '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '96k', '-shortest', '-movflags', '+faststart', video], check=True)
    os.remove(video + '.tmp.mp4')
    os.remove(wav)
    print('ok', video)


if __name__ == '__main__':
    main()
