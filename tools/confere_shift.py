#!/usr/bin/env python3
"""Confere o pré-deslocamento do 6502 (src/shift.s, MakeShifted) com o de tools/mkgfx.py
(build/sprites.bin): roda o programa no py65 e compara cada cópia, byte a byte.

    .venv/bin/python tools/confere_shift.py      (depois de make jogo)
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from py65.devices.mpu6502 import MPU  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
B = os.path.join(ROOT, 'build')


def main():
    syms = {}
    for line in open(B + '/tenis.lbl'):
        _, addr, name = line.split()
        syms[name.lstrip('.')] = int(addr, 16)
    code = open(B + '/tenis.bin', 'rb').read()
    m = MPU()
    for i, v in enumerate(code):
        m.memory[0x4000 + i] = v
    a = syms['MakeShifted']
    m.memory[0x0300:0x0306] = [0x20, a & 0xFF, a >> 8, 0x4C, 0x03, 0x03]
    m.pc, m.sp = 0x0300, 0xFF
    while m.pc != 0x0303:
        m.step()
    cycles = m.processorCycles
    blob = open(B + '/sprites.bin', 'rb').read()
    i, n, bad = 0, 0, 0
    while i < len(blob):
        addr = blob[i] | blob[i + 1] << 8
        ln = blob[i + 2] | blob[i + 3] << 8
        want = blob[i + 4:i + 4 + ln]
        got = bytes(m.memory[addr:addr + ln])
        if got != want:
            bad += 1
            k = next(j for j in range(ln) if got[j] != want[j])
            if bad <= 5:
                print('cópia em $%04X: diferente no byte %d: %s / %s' % (addr, k, got[k:k + 8].hex(), want[k:k + 8].hex()))
        n += 1
        i += 4 + ln
    print('%d cópias, %d diferentes; %d ciclos (%.1f s no TK2000)' % (n, bad, cycles, cycles / 1022727))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
