# Tênis de mesa para o TK2000
PY = .venv/bin/python -I
SHELL = /bin/bash
EMU ?= $(HOME)/code/tk2000/emulador-tk2000/src

all: build/run

# o executor sem janela (EMU = o src/ do emulador):
#   build/run FITA|DISCO [-t s] [-s tempo:arq.ppm] [-k tempo:dur:tecla]
build/run: tools/harness/run.cpp
	mkdir -p build
	c++ -std=c++17 -O2 -w -I$(EMU) $$(sdl2-config --cflags) -include $(EMU)/pch.h $< \
	  $(EMU)/{Bus,Cpu6502,Rom,Ram,Video,Audio,Keyboard,Tape,Disk}.cpp $$(sdl2-config --libs) -o $@
