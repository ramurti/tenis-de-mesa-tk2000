#!/usr/bin/env python3
"""Confere a lógica do TK2000 (src/logic.s) com o modelo (tools/modelo.py): os dois jogam a mesma
partida, com as mesmas teclas (do jogador de teste, tools/robo.py, que olha o modelo), e o estado
inteiro é comparado depois de cada quadro. A lógica roda no py65 (src/teste_logica.s: só ela).

    .venv/bin/python tools/confere.py [QUADROS] [NÍVEL...]   (padrão: 20000 quadros, níveis 1-5)
"""
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from py65.devices.mpu6502 import MPU  # noqa: E402
import modelo as M  # noqa: E402
from robo import Robo  # noqa: E402

B = os.path.join(ROOT, 'build')
STATES = {'serve': 0, 'toss': 1, 'rally': 2, 'point': 3, 'over': 4}
POSES = {'pronto': 0, 'pronto_e': 1, 'direita': 2, 'esquerda': 3, 'saque': 4}
KEYS = {'left': 1, 'right': 2, 'up': 4, 'down': 8, 'space': 16}
EVENTS = {'hit': 1, 'bounce': 2, 'net': 4, 'point': 8, 'set': 16}


def build():
    os.makedirs(B, exist_ok=True)
    subprocess.run(['ca65', '-g', '-I', os.path.join(ROOT, 'src'), '-o', B + '/teste_logica.o',
                    os.path.join(ROOT, 'src/teste_logica.s')], check=True)
    subprocess.run(['ld65', '-C', os.path.join(ROOT, 'cfg/teste.cfg'), '-Ln', B + '/teste_logica.lbl',
                    '-o', B + '/teste_logica.bin', B + '/teste_logica.o'], check=True)
    syms = {}
    for line in open(B + '/teste_logica.lbl'):
        _, addr, name = line.split()
        syms[name.lstrip('.')] = int(addr, 16)
    return open(B + '/teste_logica.bin', 'rb').read(), syms


class Tk:
    def __init__(self, code, syms):
        self.m = MPU()
        self.s = syms
        mem = self.m.memory
        for i, v in enumerate(code):
            mem[0x4000 + i] = v
        # $0300: jsr X ; $0303: jmp $0303
        mem[0x0303:0x0306] = [0x4C, 0x03, 0x03]

    def call(self, name, limit=2_000_000):
        mem = self.m.memory
        a = self.s[name]
        mem[0x0300:0x0303] = [0x20, a & 0xFF, a >> 8]
        self.m.pc = 0x0300
        self.m.sp = 0xFF
        start = self.m.processorCycles
        while self.m.pc != 0x0303:
            self.m.step()
            if self.m.processorCycles - start > limit:
                raise RuntimeError('%s não voltou' % name)
        return self.m.processorCycles - start

    def b(self, name):
        return self.m.memory[self.s[name]]

    def w(self, name):
        v = self.m.memory[self.s[name]] | self.m.memory[self.s[name] + 1] << 8
        return v - 0x10000 if v & 0x8000 else v

    def put(self, name, v):
        self.m.memory[self.s[name]] = v & 0xFF


def signed8(v):
    return v - 256 if v & 0x80 else v


def compare(tk, g):
    """As diferenças entre o estado do TK2000 e o do modelo (lista vazia = iguais)."""
    b, y, c = g.ball, g.you, g.cpu
    pairs = [
        ('bx', tk.w('bx'), b.x), ('bz', tk.w('bz'), b.z), ('bh', tk.w('bh'), b.h),
        ('bvx', tk.w('bvx'), b.vx), ('bvz', tk.w('bvz'), b.vz), ('bvh', tk.w('bvh'), b.vh),
        ('bspin', signed8(tk.b('bspin')), b.spin), ('blive', tk.b('blive') != 0, b.live),
        ('yx', tk.w('yx'), y.x), ('yvel', tk.w('yvel'), y.vel), ('yswing', tk.b('yswing'), y.swing),
        ('ypose', tk.b('ypose'), POSES[y.pose]), ('yside', signed8(tk.b('yside')), y.side),
        ('ydir', signed8(tk.b('ydir')), y.dir), ('ycontact', tk.b('ycontact'), y.contact),
        ('cx', tk.w('cx'), c.x), ('ctarget', tk.w('ctarget'), c.target),
        ('cswing', tk.b('cswing'), c.swing), ('cpose', tk.b('cpose'), POSES[c.pose]),
        ('score0', tk.b('score0'), g.score[0]), ('score1', tk.b('score1'), g.score[1]),
        ('sets0', tk.b('sets0'), g.sets[0]), ('sets1', tk.b('sets1'), g.sets[1]),
        ('server', tk.b('server'), g.server), ('serves', tk.b('serves'), g.serves),
        ('state', tk.b('state'), STATES[g.state]), ('timer', tk.b('timer'), g.timer),
        ('lasthit', tk.b('lasthit'), 0xFF if g.last_hit is None else g.last_hit),
        ('bounces', tk.b('bounces'), g.bounces), ('serveown', tk.b('serveown') != 0, g.serve_own),
        ('events', tk.b('events'), sum(EVENTS[e] for e in set(g.events))),
        ('rnd', tk.w('rnd') & 0xFFFF, g.rnd.s),
    ]
    if g.auto:
        pairs.append(('ytarget', tk.w('ytarget'), y.target))
    return [(n, a, m) for n, a, m in pairs if a != m]


def run(level, frames, seed=0xACE1, move='normal', auto=False):
    code, syms = build()
    tk = Tk(code, syms)
    g = M.Game(level=level, seed=seed, move=move, auto=auto)
    robo = Robo(g, seed=seed * 3 + level, hint=M.YOU_LEVELS[level][5])
    tk.put('level', level)
    tk.put('auto', 1 if auto else 0)
    tk.put('move', ['lenta', 'normal', 'rapida'].index(move))
    tk.m.memory[syms['rnd']] = seed & 0xFF
    tk.m.memory[syms['rnd'] + 1] = seed >> 8
    tk.call('NewMatch')
    diff = compare(tk, g)
    if diff:
        print('nível %d: diferente no começo: %s' % (level, diff))
        return False
    worst, hits, points = 0, 0, 0
    for f in range(frames):
        keys = set() if auto else robo.keys()
        tk.put('keys', sum(KEYS[k] for k in keys))
        cycles = tk.call('Tick')
        worst = max(worst, cycles)
        g.step(keys)
        hits += 'hit' in g.events
        points += 'point' in g.events
        diff = compare(tk, g)
        if diff:
            print('nível %d, quadro %d (teclas %s, estado %s): %s' % (level, f, sorted(keys), g.state, diff))
            return False
        if g.state == 'over':
            break
    print('%snível %d: %d quadros iguais (%d batidas, %d pontos, placar %d-%d em sets); pior quadro %d ciclos'
          % ('demonstração, ' if auto else '', level, f + 1, hits, points, g.sets[0], g.sets[1], worst))
    return True


def main():
    frames = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    levels = [int(a) for a in sys.argv[2:]] or [1, 2, 3, 4, 5]
    ok = all([run(lv, frames) for lv in levels] + [run(lv, frames, auto=True) for lv in (1, 3, 5)])
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
