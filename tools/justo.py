#!/usr/bin/env python3
"""O jogo é justo? O jogador de teste (tools/robo.py) joga muitas partidas contra o computador e,
a cada bola do computador que pinga do seu lado, confere se dava para alcançá-la a partir de onde
você estava quando ele bateu: com o andar do jogo (começa devagar e acelera), a raquete do lado
que precisar, e o tempo até a bola sair da sua janela de batida.

  impossível    nem reagindo na hora
  muito difícil só reagindo em menos de REACAO quadros (mais rápido que uma pessoa)
  justa         dá tempo reagindo em REACAO quadros

Também conta por que cada ponto foi perdido, dos dois lados.

    .venv/bin/python tools/justo.py [PARTIDAS POR NÍVEL]
"""
import copy
import os
import sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import modelo as M  # noqa: E402
from robo import Robo  # noqa: E402

U = M.U
REACAO = 10                        # quadros: o tempo de uma pessoa perceber e começar a andar


def reach(frames, move='normal'):
    """Até onde se anda em n quadros, partindo parado (8.8)."""
    start, top, acc = M.MOVES[move]
    d, v = 0, 0
    for i in range(frames):
        v = start if i == 0 else min(top, v + acc)
        d += v
    return d


def judge(g):
    """Logo depois de o computador bater: 'impossível', 'muito difícil', 'justa' ou None (a bola
    não pinga do seu lado: fora, rede)."""
    s = copy.deepcopy(g)
    x0 = s.you.x
    near, far, _, extra, _, _ = M.YOU_LEVELS[s.level]
    best = None
    for f in range(1, 200):
        s.events = []
        s.move_ball()
        if s.state != 'rally':
            return None if best is None else best
        b = s.ball
        if s.bounces == 1 and near <= b.z - M.TABLE_NEAR <= far and -6 * U <= b.h <= 40 * U:
            # a melhor posição do corpo: a raquete (de um lado ou do outro) na bola
            need = min(abs(b.x - side * M.RACKET_OFF - x0) for side in (1, -1)
                       if M.PLAYER_MIN <= b.x - side * M.RACKET_OFF <= M.PLAYER_MAX) \
                if any(M.PLAYER_MIN <= b.x - side * M.RACKET_OFF <= M.PLAYER_MAX for side in (1, -1)) else None
            if need is None:
                # fora dos limites do andar: a raquete no limite alcança?
                edge = M.PLAYER_MIN if b.x < 0 else M.PLAYER_MAX
                side = -1 if b.x < 0 else 1
                if abs(b.x - (edge + side * M.RACKET_OFF)) > M.RACKET_R + extra:
                    continue
                need = abs(edge - x0)
            need = max(0, need - (M.RACKET_R + extra))
            if need <= reach(max(0, f - REACAO)):
                return 'justa'
            if need <= reach(f):
                best = 'muito difícil'
            elif best is None:
                best = 'impossível'
        if s.bounces >= 2:
            break
    return best


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    for level in range(1, 6):
        verdict, kinds, lost, won, miss = Counter(), Counter(), Counter(), Counter(), Counter()
        for i in range(n):
            g = M.Game(level=level, seed=0x2000 + 97 * i)
            r = Robo(g, seed=31 * i + level, hint=M.YOU_LEVELS[level][5])
            closest, swung = None, False
            for _ in range(60 * 60 * 20):
                k = r.keys()
                p0 = g.points[0]
                g.step(k)
                b = g.ball
                near, far, _, extra, _, _ = M.YOU_LEVELS[level]
                if g.state == 'rally' and g.last_hit == 1 and g.bounces == 1 and \
                        near <= b.z - M.TABLE_NEAR <= far:
                    d = abs(b.x - g.racket_x()) - (M.RACKET_R + extra)
                    closest = d if closest is None else min(closest, d)
                    swung = swung or 'space' in k
                if 'hit' in g.events:
                    closest, swung = None, False
                if 'hit' in g.events and g.last_hit == 1:
                    v = judge(g)
                    if v:
                        verdict[v] += 1
                        if v != 'justa':
                            kinds[(v, g.ball.spin)] += 1
                if 'point' in g.events:
                    (won if g.points[0] > p0 else lost)[g.reason] += 1
                    if g.points[0] == p0 and g.reason == 'não rebateu':
                        if closest is None:
                            miss['a bola não passou pela janela (pingou duas vezes?)'] += 1
                        elif closest > 0:
                            miss['longe: a raquete a %d unidades' % min(8, (closest + U - 1) // U)] += 1
                        else:
                            miss['no lugar, %s' % ('golpe fora de hora' if swung else 'sem golpe')] += 1
                    closest, swung = None, False
                if g.state == 'over':
                    break
        tot = sum(verdict.values())
        print('nível %d: %d bolas boas do computador: %s' % (
            level, tot, ', '.join('%s %.1f%%' % (k, 100 * v / tot) for k, v in sorted(verdict.items()))))
        print('   pontos perdidos por você: %s' % dict(lost.most_common()))
        print('   pontos ganhos por você:   %s' % dict(won.most_common()))
        print('   as que você não rebateu: %s' % dict(miss.most_common()))
        if kinds:
            print('   as difíceis/impossíveis (efeito: 1 cortada, -1 para trás): %s' % dict(kinds))


if __name__ == '__main__':
    main()
