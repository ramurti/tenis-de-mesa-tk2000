#!/usr/bin/env python3
"""Um jogador de teste que joga como uma pessoa: só aperta teclas (as mesmas do jogo), reage com
atraso e erra a estimativa de onde a bola vai chegar. Serve para ver se dá para ganhar do
computador em cada nível e para gravar o vídeo de demonstração.

Como ele decide:
- depois que o computador bate, espera REACAO quadros (o tempo de perceber a bola) e então estima
  onde ela vai chegar, com um erro de até ERRO unidades (como uma pessoa olhando a sombra);
- anda com as setas até a raquete ficar alinhada com esse ponto;
- aperta ESPAÇO um tempo de reação depois do primeiro sinal: a dica (se ligada) ou a bola chegando
  perto da borda da mesa (visto com erro);
- mira um lado ao acaso, às vezes corta uma bola alta.

    .venv/bin/python tools/robo.py [PARTIDAS]   -> quantas partidas ele ganha em cada nível
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelo as M  # noqa: E402

U = M.U


class Robo:
    def __init__(self, game, seed=1234, reaction=(8, 16), error=4, hint=True):
        self.g = game
        self.rnd = M.Rand(seed)
        self.reaction = reaction        # quadros de reação (mínimo, máximo)
        self.error = error * U
        self.hint = hint
        self.reset()

    def rand(self, lo, hi):
        return lo + self.rnd.next() * (hi - lo + 1) // 256

    def reset(self):
        self.seen_hit = None            # o quadro em que viu o computador bater
        self.target = None
        self.press_at = None
        self.frame = 0
        self.last_hitter = None
        self.space_down = False

    def keys(self):
        g, b, p = self.g, self.g.ball, self.g.you
        self.frame += 1
        keys = set()
        if self.space_down:              # solta o espaço depois de um quadro
            self.space_down = False
            return keys
        if g.state == 'serve' and g.server == 0 and g.timer == 0:
            if self.rnd.next() < 16:
                keys.add('space')
                self.space_down = True
            return keys
        if g.state == 'toss' and g.server == 0:
            if b.vh < 0 and b.h <= self.rand(10, 18) * U:
                keys.add('space')
                self.space_down = True
                k = self.rnd.next()
                if k < 80:
                    keys.add('left')
                elif k < 160:
                    keys.add('right')
            return keys
        if g.state != 'rally':
            self.reset()
            return keys
        if g.last_hit != self.last_hitter:
            self.last_hitter = g.last_hit
            if g.last_hit == 1:
                self.seen_hit = self.frame + self.rand(*self.reaction)
                self.target = None
                self.press_at = None
        if g.last_hit != 1:
            # voltando para o meio enquanto o computador joga
            if p.x > 4 * U:
                keys.add('left')
            elif p.x < -4 * U:
                keys.add('right')
            return keys
        if self.frame >= self.seen_hit and self.target is None:
            x = g.predict_x(0)
            if x is not None:
                e = ((self.rnd.next() - 128) * self.error) >> 7
                self.target = x + e
        if self.target is not None and not p.swing:
            # a raquete do lado da bola: o corpo fica RACKET_OFF ao lado
            side = 1 if self.target >= p.x else -1
            want = self.target - side * M.RACKET_OFF
            if p.x < want - U:
                keys.add('right')
            elif p.x > want + U:
                keys.add('left')
        # o golpe
        # dois sinais, o que vier primeiro: a dica (se ligada) e a bola chegando à borda da mesa
        # (visto com atraso e erro); a reação vem depois do sinal
        if self.press_at is None:
            if self.hint and g.hint():
                self.press_at = self.frame + self.rand(*self.reaction)
            elif g.bounces == 1 and b.vz < 0 and b.z - M.TABLE_NEAR < (20 + self.rand(0, 10)) * U:
                self.press_at = self.frame + self.rand(2, 8)
        if self.press_at is not None and self.frame >= self.press_at and not p.swing:
            keys.add('space')
            self.space_down = True
            self.press_at = -1
            k = self.rnd.next()
            if k < 90:
                keys.add('left')
            elif k < 180:
                keys.add('right')
            if b.h > 20 * U and self.rnd.next() < 100:
                keys.add('up')
        return keys


def match(level, seed, hint=None):
    g = M.Game(level=level, seed=seed)
    h = M.YOU_LEVELS[level][5] if hint is None else hint
    r = Robo(g, seed=seed * 7 + 1, hint=h)
    for _ in range(60 * 60 * 20):
        g.step(r.keys())
        if g.state == 'over':
            break
    return g


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    for level in range(1, 6):
        for hint in (True, False):
            won, pts = 0, [0, 0]
            for i in range(n):
                g = match(level, 0x1000 + i * 77, hint)
                won += g.sets[0] > g.sets[1]
                pts[0] += g.points[0]
                pts[1] += g.points[1]
            print('nível %d, dica %s: ganhou %d de %d partidas, %d%% dos pontos' % (
                level, 'sim' if hint else 'não', won, n, 100 * pts[0] // max(1, sum(pts))))


if __name__ == '__main__':
    main()
