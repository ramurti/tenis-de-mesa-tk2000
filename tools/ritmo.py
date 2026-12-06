#!/usr/bin/env python3
"""Mede o ritmo do jogo no py65: o programa inteiro (o laço principal, src/main.s) jogado pelo
jogador de teste (tools/robo.py) pelo teclado emulado (a matriz em $C000/$C010), e conta os
ciclos por quadro do jogo (o certo: 17045, 60 por segundo) e os quadros desenhados por segundo.

    .venv/bin/python tools/ritmo.py [NÍVEL] [QUADROS]       (depois de make jogo)
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from py65.devices.mpu6502 import MPU  # noqa: E402
from py65.memory import ObservableMemory  # noqa: E402
import modelo as M  # noqa: E402
from robo import Robo  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
B = os.path.join(ROOT, 'build')
# tecla -> (linha KBOUT, coluna KBIN), como em src/main.s
MATRIX = {'left': (0x08, 0x01), 'right': (0x10, 0x01), 'up': (0x40, 0x01), 'down': (0x20, 0x01),
          'space': (0x04, 0x01)}


def main():
    level = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 1200
    syms = {}
    for line in open(B + '/tenis.lbl'):
        _, a, nm = line.split()
        syms[nm.lstrip('.')] = int(a, 16)
    mem = ObservableMemory()
    m = MPU(memory=mem)
    for i, v in enumerate(open(B + '/tenis.bin', 'rb').read()):
        mem[0x4000 + i] = v
    held = set()
    row = [0]

    def kbout(addr, value):
        row[0] = value

    def kbin(addr):
        v = 0
        for k in held:
            r, c = MATRIX[k]
            if row[0] & r:
                v |= c
        return v
    mem.subscribe_to_write([0xC000], kbout)
    mem.subscribe_to_read([0xC010], kbin)

    def call(name):
        a = syms[name]
        mem[0x300:0x306] = [0x20, a & 255, a >> 8, 0x4C, 3, 3]
        m.pc, m.sp = 0x300, 0xFF
        while m.pc != 0x303:
            m.step()

    def put(nm, v, k=1):
        for j in range(k):
            mem[syms[nm] + j] = (v >> (8 * j)) & 255

    def get(nm, k=1):
        return sum(mem[syms[nm] + j] << (8 * j) for j in range(k))
    call('MakeShifted')
    put('src', syms['Fundo'], 2)
    put('udst', 0x8000, 2)
    call('Unlz')
    put('level', level)
    put('move', 1)
    put('seed', 0xACE1, 2)
    put('hintOn', M.YOU_LEVELS[level][5])
    # o jogo e o modelo andam juntos: a cada Tick do 6502, o modelo dá um passo com as mesmas
    # teclas (o jogador de teste olha o modelo, que é igual)
    g = M.Game(level=level, seed=0xACE1)
    robo = Robo(g, seed=11, hint=M.YOU_LEVELS[level][5] == 1)
    m.pc, m.sp = syms['Play'], 0xFF
    tick_at, draw_at = syms['Tick'], syms['DrawFrame']
    keys = robo.keys()
    held.clear()
    held.update(keys)
    ticks = draws = 0
    c0 = None
    while ticks < n:
        pc = m.pc
        if pc == tick_at:
            if c0 is None:
                c0 = m.processorCycles
            ticks += 1
            g.step(keys)
            keys = robo.keys()
            held.clear()
            held.update(keys)
        elif pc == draw_at and c0 is not None:
            draws += 1
        m.step()
    secs = (m.processorCycles - c0) / 1022727
    print('nível %d: %d quadros do jogo em %.2f s do TK2000: %.1f por segundo (o certo: 60); '
          '%.1f desenhos por segundo; placar %d-%d' % (level, ticks, secs, ticks / secs, draws / secs,
                                                       get('score0'), get('score1')))


if __name__ == '__main__':
    main()
