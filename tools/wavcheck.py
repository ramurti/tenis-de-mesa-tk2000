#!/usr/bin/env python3
# Confere um WAV de fita do TK2000 contra o .ct2 de onde veio: decodifica os meios-ciclos de volta
# em blocos (sincronismo curto depois da guia, pares curtos = 0, longos = 1) e compara os bytes.
#   wavcheck.py FITA.wav FITA.ct2
import sys, wave
w = wave.open(sys.argv[1]); sr = w.getframerate(); a = w.readframes(w.getnframes())
s = [x >= 128 for x in a]
halves = []; last = 0
for i in range(1, len(s)):
    if s[i] != s[i-1]:
        halves.append((i - last) * 1e6 / sr); last = i
# ct2 DA payloads
c = open(sys.argv[2], 'rb').read(); i = 4; das = []
while i < len(c):
    tag = c[i:i+2]; n = c[i+2] | c[i+3] << 8
    if tag == b'DA': das.append(c[i+4:i+4+n])
    i += 4 + n
# decode: after sync (short pair ~204/238), read bits by pairs
out = []; k = 0; cur = None
while k < len(halves) - 1:
    h = halves[k]
    if 180 < h < 225 and 215 < halves[k+1] < 260 and k > 0 and halves[k-1] > 600:
        k += 2; bits = []
        while k + 1 < len(halves):
            p = halves[k] + halves[k+1]
            if p < 700: bits.append(0)
            elif p < 1150: bits.append(1)
            else: break
            k += 2
        by = bytes(int(''.join(map(str, bits[j:j+8])), 2) for j in range(0, len(bits) - 7, 8))
        out.append(by)
    else:
        k += 1
print(len(out), 'blocos no WAV,', len(das), 'no CT2')
ok = sum(1 for x, y in zip(out, das) if x[:len(y)] == y)
print("iguais:", ok)
sys.exit(0 if ok == len(das) == len(out) else 1)
