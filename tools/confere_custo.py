#!/usr/bin/env python3
"""Mede no py65 o custo real de desenhar um quadro (DrawFrame) e compara com o que o programa
conta (as tabelas de custo de tools/mkgfx.py, somadas em debt), numa partida jogada pelo jogador
de teste. Mostra também o custo dos Ticks.

    .venv/bin/python tools/confere_custo.py [QUADROS]      (depois de make jogo)
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from py65.devices.mpu6502 import MPU  # noqa: E402
import modelo as M  # noqa: E402
from robo import Robo  # noqa: E402
from confere import KEYS  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
B = os.path.join(ROOT, 'build')


def main():
    frames = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    syms = {}
    for line in open(B + '/tenis.lbl'):
        _, a, n = line.split()
        syms[n.lstrip('.')] = int(a, 16)
    m = MPU()
    for i, v in enumerate(open(B + '/tenis.bin', 'rb').read()):
        m.memory[0x4000 + i] = v

    def call(name):
        a = syms[name]
        m.memory[0x300:0x306] = [0x20, a & 255, a >> 8, 0x4C, 3, 3]
        m.pc, m.sp = 0x300, 0xFF
        c = m.processorCycles
        while m.pc != 0x303:
            m.step()
        return m.processorCycles - c

    def put(n, v, k=1):
        for j in range(k):
            m.memory[syms[n] + j] = (v >> (8 * j)) & 255

    def w(n):
        v = m.memory[syms[n]] | m.memory[syms[n] + 1] << 8
        return v - 65536 if v & 0x8000 else v

    call('MakeShifted')
    put('src', syms['Fundo'], 2)
    put('udst', 0x8000, 2)
    call('Unlz')
    for hi in (0x20, 0xA0):
        m.memory[hi << 8:(hi + 0x20) << 8] = m.memory[0x8000:0xA000]
    level = 3
    put('level', level)
    put('move', 1)
    put('rnd', 0xACE1, 2)
    put('hintOn', 1)
    call('NewMatch')
    for k in range(10):
        m.memory[syms['objOn'] + k] = 0
    for k in range(8):
        m.memory[syms['shownScore'] + k] = 0xFF
    g = M.Game(level=level, seed=0xACE1)
    robo = Robo(g, seed=7, hint=True)
    frame8 = (3000 // 8)
    worst, errs, ticks, reals = 0, [], [], []
    for f in range(frames):
        keys = robo.keys()
        put('keys', sum(KEYS[k] for k in keys))
        ticks.append(call('Tick'))
        g.step(keys)
        if f % 2:
            continue
        put('debt', 0, 2)
        real = call('DrawFrame')
        est = w('debt') * 8 + frame8 * 8
        worst = max(worst, real)
        errs.append(est - real)
        reals.append(real)
    reals.sort(); print('DrawFrame: 10%%, 50%%, 90%%: %d %d %d' % (reals[len(reals)//10], reals[len(reals)//2], reals[len(reals)*9//10]))
    errs.sort()
    print('DrawFrame: pior %d ciclos; estimativa - real: mínimo %d, mediana %d, máximo %d'
          % (worst, errs[0], errs[len(errs) // 2], errs[-1]))
    ticks.sort()
    print('Tick: mediana %d, pior %d ciclos' % (ticks[len(ticks) // 2], ticks[-1]))


if __name__ == '__main__':
    main()
