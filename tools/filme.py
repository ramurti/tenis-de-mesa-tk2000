#!/usr/bin/env python3
"""Um vídeo curto do jogo: os quadros gravados pelo executor sem janela (-V, 280x192 RGB, 31,25
por segundo) dentro do monitor da foto do TK2000 (a mesma conta do emulador com a moldura,
WindowSDL.cpp; de tools/filme/compor.py do porte do VisiCalc), com o som (-a), em trechos.

    make video     (build/tenis-video.dsk: numa partida comum o computador joga por você)
    build/run build/tenis-video.dsk -t 95 -k 11:0.2:3 -k 12.7:0.2:space \
        -V build/video/raw.rgb -a 0:95:build/video/som.wav
    .venv/bin/python tools/filme.py build/video/raw.rgb build/video/som.wav SAIDA.mp4 T0-T1 [T0-T1...]

Cada trecho (em segundos) entra com meio segundo de escurecer no começo e no fim.
"""
import os
import subprocess
import sys
from PIL import Image, ImageChops, ImageDraw

FRAME = os.path.expanduser('~/code/tk2000/emulador-tk2000/res/tk2000-frame.png')
W, H = 280, 192
FPS = 1000 / 32.0                   # MS_TO_RUN do executor

frame = Image.open(FRAME).convert('RGBA')
FW, FH = frame.size
alpha = frame.getchannel('A')
gx0, gy0, gx1, gy1 = alpha.point(lambda a: 255 if a < 128 else 0).getbbox()
gw, gh = gx1 - gx0, gy1 - gy0
pic = (gx0 + gw * 6 // 100, gy0 + gh * 7 // 100, gw * 88 // 100, gh * 86 // 100)
OUTH = FH - FH % 2
bg = Image.new('RGBA', (FW, FH), (0, 0, 0, 255))
ImageDraw.Draw(bg).rectangle((gx0, gy0, gx1 - 1, gy1 - 1), fill=(16, 20, 18, 255))
base = Image.alpha_composite(bg, frame).convert('RGB')
glass = (gx0, gy0, gx1, gy1)
glass_bg = bg.crop(glass)
glass_fr = frame.crop(glass)
BLACK = Image.new('RGB', (FW, OUTH))


def compose(raw):
    scr = Image.frombytes('RGB', (W, H), raw).resize((W * 2, H * 2), Image.NEAREST)
    scr = scr.resize(pic[2:], Image.BILINEAR)
    g = glass_bg.copy().convert('RGB')
    px, py = pic[0] - gx0, pic[1] - gy0
    region = g.crop((px, py, px + pic[2], py + pic[3]))
    g.paste(ImageChops.add(region, scr), (px, py))
    g = Image.alpha_composite(g.convert('RGBA'), glass_fr).convert('RGB')
    out = base.copy()
    out.paste(g, glass[:2])
    return out.crop((0, 0, FW, OUTH))


def main():
    raw_path, wav, out = sys.argv[1:4]
    parts = [tuple(float(v) for v in p.split('-')) for p in sys.argv[4:]]
    # o som: os mesmos trechos, com o fim de cada um suavizado
    flt = ''.join('[0:a]atrim=%g:%g,asetpts=PTS-STARTPTS,afade=in:st=0:d=0.3,afade=out:st=%g:d=0.5[a%d];'
                  % (t0, t1, t1 - t0 - 0.5, i) for i, (t0, t1) in enumerate(parts))
    flt += ''.join('[a%d]' % i for i in range(len(parts))) + 'concat=n=%d:v=0:a=1[a]' % len(parts)
    audio = out + '.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-filter_complex', flt, '-map', '[a]', audio],
                   check=True)
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', '%dx%d' % (FW, OUTH), '-framerate', '125/4', '-i', '-', '-i', audio,
                           '-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-pix_fmt', 'yuv420p',
                           '-r', '30', '-c:a', 'aac', '-b:a', '96k', '-shortest', '-movflags', '+faststart',
                           out], stdin=subprocess.PIPE)
    f = open(raw_path, 'rb')
    size = W * H * 3
    for t0, t1 in parts:
        i0, i1 = int(t0 * FPS), int(t1 * FPS)
        f.seek(i0 * size)
        for i in range(i0, i1):
            img = compose(f.read(size))
            k = min(i - i0, i1 - 1 - i) / (FPS * 0.5)     # escurece no começo e no fim do trecho
            if k < 1:
                img = Image.blend(BLACK, img, max(0.0, k))
            ff.stdin.write(img.tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(audio)
    print('ok', out)


if __name__ == '__main__':
    main()
