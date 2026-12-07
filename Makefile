# Tênis de mesa para o TK2000
PY = .venv/bin/python -I
SHELL = /bin/bash
EMU ?= $(HOME)/code/tk2000/emulador-tk2000/src

all: build/run jogo

# o executor sem janela (EMU = o src/ do emulador):
#   build/run FITA|DISCO [-t s] [-s tempo:arq.ppm] [-k tempo:dur:tecla]
build/run: tools/harness/run.cpp
	mkdir -p build
	c++ -std=c++17 -O2 -w -I$(EMU) $$(sdl2-config --cflags) -include $(EMU)/pch.h $< \
	  $(EMU)/{Bus,Cpu6502,Rom,Ram,Video,Audio,Keyboard,Tape,Disk}.cpp $$(sdl2-config --libs) -o $@

# o jogo: o programa a partir de $4000 (iniciado em $4000), na fita e no disco
GFX = src/gfx.inc build/fundo.lz build/titulo.lz build/abertura.lz
build/tenis.bin: src/*.s src/macros.inc $(GFX) cfg/tk2000.cfg
	ca65 -g -I src -o build/main.o -l build/main.lst src/main.s
	ld65 -C cfg/tk2000.cfg -m build/tenis.map -Ln build/tenis.lbl -o $@ build/main.o

$(GFX): tools/mkgfx.py tools/jogadores.py tools/cores.py tools/maquete.py tools/modelo.py tools/lz.py
	$(PY) tools/mkgfx.py

# (a tela de abertura vai num segundo arquivo, na RAM sob a ROM em $F700)
build/tenis.ct2: build/tenis.bin build/abertura.lz tools/mkct2.py
	python3 tools/mkct2.py build/tenis.bin 0x4000 0x4000 TENIS $@ build/abertura.lz@0xF700

build/tenis.dsk: build/tenis.bin build/abertura.lz src/boot.s tools/mkdsk.py cfg/raw.cfg
	python3 tools/mkdsk.py $@ build/tenis.bin@4000 4000 build/abertura.lz@F700

jogo: build/tenis.ct2 build/tenis.dsk

# a lógica do TK2000 contra o modelo, quadro a quadro (py65)
confere:
	$(PY) tools/confere.py

# a entrega: disco, fita e o WAV da fita (conferido de volta contra a fita)
dist: build/tenis.ct2 build/tenis.dsk
	cp build/tenis.ct2 build/tenis.dsk dist/
	python3 tools/ct2wav.py dist/tenis.ct2 dist/tenis.wav
	python3 tools/wavcheck.py dist/tenis.wav dist/tenis.ct2

# a versão para gravar vídeos (não é entregue): numa partida comum o computador joga por você
build/tenis-video.dsk: src/*.s src/macros.inc $(GFX) cfg/tk2000.cfg src/boot.s tools/mkdsk.py
	ca65 -g -D VIDEO -I src -o build/video.o src/main.s
	ld65 -C cfg/tk2000.cfg -o build/tenis-video.bin build/video.o
	python3 tools/mkdsk.py $@ build/tenis-video.bin@4000 4000 build/abertura.lz@F700

video: build/tenis-video.dsk
