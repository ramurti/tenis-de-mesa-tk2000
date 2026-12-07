; Tênis de mesa para o TK2000: o programa (carregado em $4000 e iniciado lá).
;
; Ao ligar: a tela de abertura na página 1, as imagens pré-deslocadas (src/shift.s, ~5 s), a mesa
; na cópia em $8000. Uns 15 s no título sem tecla: a demonstração (o computador joga pelos dois,
; no nível 3, até uma tecla ou uns 45 s). Título: 1-5 o nível, D a dica, V a velocidade do andar, ESPAÇO joga. No jogo:
; ← → andar, ESPAÇO golpe (↑ cortada, ↓ bola cortada para trás), D a dica, P pausa, RETURN volta
; ao título.
;
; O ritmo: sem timer, o programa conta o tempo que gasta (`debt`, em unidades de 8 ciclos): cada
; quadro do jogo (src/logic.s, Tick: 1/60 s) tira TICK8; a lógica, o desenho, o som e a espera
; somam o que custam. Adiantado (debt < 0): desenha e espera; atrasado: só a lógica, até alcançar.

        .setcpu "6502"
        .include "macros.inc"

KBOUT       = $C000
KBIN        = $C010
SPEAKER     = $C030
VCOLOR      = $C050
ROMSEL      = $C05A
RAMSEL      = $C05B

; teclas extras (bits de `xkeys`)
X_RETURN    = $01
X_D         = $02
X_V         = $04
X_P         = $08
X_1         = $10           ; 1-5: o nível (o número em `xnum`)

; o ritmo, em unidades de 8 ciclos
TICK8       = 18300 / 8     ; um quadro do jogo: 1/60 s a 1,0227 MHz são 17045 ciclos, mas a CPU do
                            ; emulador não soma os ciclos de cruzamento de página que o py65 (e os
                            ; custos abaixo) contam: com 17045 o jogo rodava a 65,7 quadros/s no
                            ; emulador; com 18300: 59 em jogo, 61 parado (o dono joga no emulador;
                            ; num TK2000 de verdade, ~7% lento)
LOGIC8      = 1000 / 8      ; um Tick comum, com as teclas e o resto do laço (medido: ~900-1100)
PREDICT8    = 9000 / 8      ; a previsão do computador depois da sua batida (PredictX)
FRAME8      = 5300 / 8      ; um quadro desenhado, fora as imagens (o custo de desenhar e
                            ; apagar cada cópia vem de tools/mkgfx.py); medido com tools/ritmo.py
WAIT8       = 40 / 8        ; uma volta da espera (contada nas instruções: 40 ciclos)
ABERTURA    = $F700         ; a tela de abertura compactada: um segundo arquivo da fita e do disco,
                            ; na RAM sob a ROM; vai para a tela antes de as imagens pré-deslocadas
                            ; serem montadas, que então ocupam o lugar dela (até $FFEF)
IDLE_DEMO   = 34000         ; voltas do título (~440 ciclos cada): ~15 s
DEMO_TICKS  = 45 * 60       ; a demonstração dura ~45 s
DEMO_LEVEL  = 3
HINT8       = 80 / 8        ; a conta da dica (Hint: ~50, até ~700 com a bola chegando)
DIGIT8      = 900 / 8       ; um dígito do placar

        .segment "STARTUP"
        jmp     Start

        .zeropage
src:        .res 2          ; Unlz
udst:       .res 2
flags:      .res 1
count:      .res 1
mptr:       .res 2
debt:       .res 2
xkeys:      .res 1          ; as teclas extras apertadas agora
xprev:      .res 1          ; e no quadro anterior (para pegar só o aperto)
xnum:       .res 1
hintOn:     .res 1
paused:     .res 1
seed:       .res 2
overShown:  .res 1
prevGame:   .res 1          ; ESPAÇO no fim da partida: só o aperto
ticks:      .res 2          ; quadros do jogo (para medir a velocidade)
idle:       .res 2          ; voltas do título sem tecla (a demonstração começa em IDLE_DEMO)
demoT:      .res 2          ; quadros da demonstração
saveLevel:  .res 1
demo:       .res 1          ; 1: a demonstração do título (o texto, e uma tecla volta ao título)
saveHint:   .res 1

        .code

        .include "logic.s"
        .include "draw.s"
        .include "shift.s"

        .code

Start:
        sei
        cld
        ldx     #$FF
        txs
        sta     VCOLOR
        sta     RAMSEL              ; a RAM sob a ROM (as imagens): o jogo não usa a ROM
        lda     #0                  ; a página zero do programa zerada: o carregador (da fita ou do
        ldx     #$02                ; disco) deixa lixo nela, e uma variável sem valor inicial (o
:       sta     $00,x               ; `auto` da demonstração) fazia o jogo começar errado
        inx
        bne     :-
        lda     #<NoIrq              ; (sem interrupções, mas por garantia)
        sta     $FFFA
        sta     $FFFE
        lda     #>NoIrq
        sta     $FFFB
        sta     $FFFF
        jsr     ShowSplash
        jsr     MakeShifted
        lda     #<Fundo             ; a mesa na cópia ($8000)
        sta     src
        lda     #>Fundo
        sta     src+1
        lda     #$00
        sta     udst
        lda     #$80
        sta     udst+1
        jsr     Unlz
        lda     #1
        sta     level
        sta     move                ; normal
        lda     YouHint
        sta     hintOn
        jmp     Title

NoIrq:  rti

; --- a abertura e o título --------------------------------------------------------------------
ShowSplash:
        sta     PAGE1
        lda     #<ABERTURA
        sta     src
        lda     #>ABERTURA
        sta     src+1
        lda     #$00
        sta     udst
        lda     #$20
        sta     udst+1
        jmp     Unlz

ShowTitle:
        sta     PAGE1
        lda     #<Titulo
        sta     src
        lda     #>Titulo
        sta     src+1
        lda     #$00
        sta     udst
        lda     #$20
        sta     udst+1
        jmp     Unlz

Title:
        ldx     #$FF
        txs
        jsr     ShowTitle
        lda     #0
        sta     pageHi
        jsr     TitleFields
        lda     #0
        sta     idle
        sta     idle+1
@wait:  inc     seed                ; a semente: o tempo que a pessoa leva no título
        bne     :+
        inc     seed+1
:       jsr     ReadKeys
        lda     keys                ; sem tecla por ~15 s: a demonstração
        ora     xkeys
        beq     :+
        lda     #0
        sta     idle
        sta     idle+1
        beq     :++
:       inc     idle
        bne     :+
        inc     idle+1
:       lda     idle+1
        cmp     #>IDLE_DEMO
        bcc     :+
        jmp     Demo
:
        lda     xkeys
        eor     xprev
        and     xkeys               ; só o que acabou de ser apertado
        sta     t0
        lda     xkeys
        sta     xprev
        lda     t0
        and     #X_1
        beq     :+
        lda     xnum
        sta     level
        tax
        lda     YouHint-1,x
        sta     hintOn
        jsr     TitleFields
:       lda     t0
        and     #X_D
        beq     :+
        lda     hintOn
        eor     #1
        sta     hintOn
        jsr     TitleFields
:       lda     t0
        and     #X_V
        beq     :+
        ldx     move
        inx
        cpx     #3
        bcc     @mv
        ldx     #0
@mv:    stx     move
        jsr     TitleFields
:       lda     keys                ; ESPAÇO: joga (quando soltar)
        and     #K_SPACE
        beq     @wait
:       jsr     ReadKeys
        lda     keys
        and     #K_SPACE
        bne     :-
        jmp     Play

; os campos do título: o nível, a dica, a velocidade
TitleFields:
        lda     #TITLE_LEVEL
        sta     drow
        lda     #TITLE_COL
        sta     dcol
        lda     level
        jsr     DigitAt
        lda     #TITLE_HINT
        sta     drow
        ldx     hintOn
        lda     HintTxtLo,x
        sta     sp
        lda     HintTxtHi,x
        sta     sp+1
        lda     HintTxtW,x
        sta     dn
        jsr     BlitText
        lda     #TITLE_MOVE
        sta     drow
        ldx     move
        lda     MoveTxtLo,x
        sta     sp
        lda     MoveTxtHi,x
        sta     sp+1
        lda     MoveTxtW,x
        sta     dn
        lda     #TITLE_COL
        sta     dcol
        jmp     BlitText

; DigitAt: o dígito A na coluna dcol, linhas drow a drow + 9
DigitAt:
        asl     a
        sta     t2
        asl     a
        asl     a
        clc
        adc     t2
        tay
        ldx     #DIGIT_ROWS
:       lda     dcol
        sty     t2
        stx     t2+1
        jsr     LineAt
        ldy     t2
        lda     Digits,y
        ldy     #0
        sta     (dst),y
        ldy     t2
        iny
        inc     drow
        ldx     t2+1
        dex
        bne     :-
        rts

; --- a partida ---------------------------------------------------------------------------------
Play:
        jsr     Setup
.ifdef VIDEO
        lda     #1                  ; (só na versão para gravar vídeos, make video: o computador joga
        sta     auto                ; por você uma partida comum, sem o texto da demonstração)
.endif
        jmp     GameLoop

; Demo: a demonstração (o computador joga pelos dois, no nível DEMO_LEVEL, sem a dica), com
; "DEMONSTRACAO" escrito na mesa (na cópia também: apagar os objetos não apaga o texto)
Demo:
        lda     level
        sta     saveLevel
        lda     hintOn
        sta     saveHint
        lda     #DEMO_LEVEL
        sta     level
        lda     #0
        sta     hintOn
        sta     demoT
        sta     demoT+1
        lda     #1
        sta     auto
        sta     demo
        jsr     Setup
        ldx     #2
@txt:   lda     DemoPage,x
        sta     pageHi
        lda     #18
        sta     drow
        lda     #(40 - TXT_DEMO_W) / 2 & $FE
        sta     dcol
        lda     #<Txt_DEMO
        sta     sp
        lda     #>Txt_DEMO
        sta     sp+1
        lda     #TXT_DEMO_W
        sta     dn
        txa
        pha
        jsr     BlitText
        pla
        tax
        dex
        bpl     @txt
        jmp     GameLoop

; EndDemo: volta ao título (a mesa sem o texto)
EndDemo:
        lda     #0
        sta     auto
        sta     demo
        lda     saveLevel
        sta     level
        lda     saveHint
        sta     hintOn
        lda     #<Fundo
        sta     src
        lda     #>Fundo
        sta     src+1
        lda     #$00
        sta     udst
        lda     #$80
        sta     udst+1
        jsr     Unlz
        jmp     Title

; Setup: a mesa nas duas páginas, nada desenhado, a partida do começo
Setup:
        lda     #$80                ; a mesa nas duas páginas
        ldx     #$20
        jsr     CopyPage
        lda     #$80
        ldx     #$A0
        jsr     CopyPage
        ldx     #SLOTS * 2 - 1      ; nada desenhado, placar não mostrado
        lda     #0
:       sta     objOn,x
        dex
        bpl     :-
        ldx     #7
        lda     #$FF
:       sta     shownScore,x
        dex
        bpl     :-
        lda     seed
        ora     seed+1
        bne     :+
        inc     seed
:       lda     seed
        sta     rnd
        lda     seed+1
        sta     rnd+1
        jsr     NewMatch
        lda     #0
        sta     debt
        sta     debt+1
        sta     paused
        sta     overShown
        sta     backPage
        lda     #K_SPACE
        sta     prevGame
        sta     PAGE1
        rts

GameLoop:
        jsr     ReadKeys
        lda     demo                ; a demonstração: qualquer tecla, o fim do tempo ou da partida
        beq     @play               ; voltam ao título
        lda     keys
        ora     xkeys
        bne     @end
        lda     state
        cmp     #ST_OVER
        beq     @end
        inc     demoT
        bne     :+
        inc     demoT+1
:       lda     demoT+1
        cmp     #>DEMO_TICKS
        bcc     @tick
@end:   jmp     EndDemo
@play:
        lda     xkeys
        eor     xprev
        and     xkeys
        sta     t0+1                ; (t0+1: as extras recém-apertadas; Tick não usa t0+1 antes)
        lda     xkeys
        sta     xprev
        lda     t0+1
        and     #X_RETURN
        beq     :+
        jmp     Title
:       lda     t0+1
        and     #X_D
        beq     :+
        lda     hintOn
        eor     #1
        sta     hintOn
:       lda     t0+1
        and     #X_P
        beq     :+
        lda     paused
        eor     #1
        sta     paused
:       lda     paused
        bne     GameLoop
        lda     state
        cmp     #ST_OVER
        bne     @tick
        jsr     ShowOver            ; o fim: a mensagem, e ESPAÇO (um aperto novo) volta ao título
        lda     keys
        and     #K_SPACE
        beq     @nospace
        lda     prevGame
        bne     @held
        jmp     Title
@nospace:
        lda     #0
        sta     prevGame
@held:  jmp     GameLoop
@tick:  jsr     Tick
        inc     ticks
        bne     :+
        inc     ticks+1
:
        ; o custo deste quadro do jogo
        lda     #<(LOGIC8 - TICK8)
        ldx     #>(LOGIC8 - TICK8)
        jsr     AddDebt
        lda     events
        and     #EV_HIT
        beq     :+
        lda     #<PREDICT8          ; uma batida: uma previsão (você bateu: o computador prevê para
        ldx     #>PREDICT8          ; onde ir; ele bateu: confere se a bola está ao seu alcance)
        jsr     AddDebt
:       jsr     Sounds
        lda     debt+1              ; atrasado: sem desenho neste quadro
        bmi     :+
        jmp     GameLoop
:       jsr     DrawFrame
        lda     #<FRAME8            ; (as imagens somaram o custo delas)
        ldx     #>FRAME8
        jsr     AddDebt
@wait:  lda     debt+1              ; adiantado: espera
        bpl     :+
        lda     #<WAIT8
        ldx     #0
        jsr     AddDebt
        jmp     @wait
:       jmp     GameLoop

; AddDebt: debt += X:A
AddDebt:
        clc
        adc     debt
        sta     debt
        txa
        adc     debt+1
        sta     debt+1
        rts

; ShowOver: a mensagem do fim nas duas páginas (uma vez)
ShowOver:
        lda     overShown
        bne     @r
        inc     overShown
        lda     #0
        sta     pageHi
        jsr     @one
        lda     #$80
        sta     pageHi
@one:   lda     #22
        sta     drow
        lda     #12
        sta     dcol
        lda     sets0
        cmp     sets1
        bcc     :+
        lda     #<Txt_WIN
        sta     sp
        lda     #>Txt_WIN
        sta     sp+1
        lda     #TXT_WIN_W
        bne     :++
:       lda     #<Txt_LOSE
        sta     sp
        lda     #>Txt_LOSE
        sta     sp+1
        lda     #TXT_LOSE_W
:       sta     dn
        jsr     BlitText
        lda     #36
        sta     drow
        lda     #12
        sta     dcol
        lda     #<Txt_AGAIN
        sta     sp
        lda     #>Txt_AGAIN
        sta     sp+1
        lda     #TXT_AGAIN_W
        sta     dn
        jmp     BlitText
@r:     rts

; --- o som: cliques no alto-falante (o custo vai para debt) -------------------------------------
Sounds:
        lda     events
        and     #EV_POINT
        beq     :+
        ldy     #90                 ; ponto: um bipe
        ldx     #60
        jmp     Sound
:       lda     events
        and     #EV_HIT
        beq     :+
        ldy     #80                 ; a raquete: grave
        ldx     #6
        jmp     Sound
:       lda     events
        and     #EV_BOUNCE
        beq     :+
        ldy     #30                 ; o pingo: agudo e curto
        ldx     #3
        jmp     Sound
:       lda     events
        and     #EV_NET
        beq     :+
        ldy     #160
        ldx     #8
        jmp     Sound
:       rts

; Sound: X meios-períodos de Y voltas da espera (5 ciclos cada); o custo vai para debt
Sound:
        stx     t3
        sty     t3+1
        txa                         ; custo: X * (Y * 5 + 20) / 8 (A * X com Mul8)
        pha
        tya
        ldx     #5
        jsr     Mul8
        clc
        lda     m0
        adc     #20
        sta     t2
        lda     m0+1
        adc     #0
        sta     t2+1
        pla
        tax
@half:  sta     SPEAKER
        ldy     t3+1
:       dey
        bne     :-
        dec     t3
        bne     @half
        txa                         ; debt += X * t2 / 8 (X meios-períodos)
        sta     t3
@add:   lda     t2+1
        lsr     a
        sta     t1+1
        lda     t2
        ror     a
        lsr     t1+1
        ror     a
        lsr     t1+1
        ror     a
        ldx     t1+1
        jsr     AddDebt
        dec     t3
        bne     @add
        rts

; --- teclado -----------------------------------------------------------------------------------
; ReadKeys: keys (do jogo: K_*), xkeys (X_*) e xnum (1-5)
ReadKeys:
        lda     #0
        sta     keys
        sta     xkeys
        ldx     #KEYS - 1
@k:     lda     KeyRow,x
        sta     KBOUT
        lda     KBIN
        and     KeyCol,x
        beq     @next
        lda     KeyGame,x
        ora     keys
        sta     keys
        lda     KeyExtra,x
        beq     @next
        cmp     #X_1
        bne     :+
        lda     KeyNum,x
        sta     xnum
        lda     #X_1
:       ora     xkeys
        sta     xkeys
@next:  dex
        bpl     @k
        lda     #0
        sta     KBOUT
        rts

; --- auxiliares --------------------------------------------------------------------------------
; CopyPage: as 32 páginas de memória a partir do byte alto A para as a partir de X
CopyPage:
        sta     src+1
        stx     udst+1
        lda     #0
        sta     src
        sta     udst
        ldx     #32
        ldy     #0
:       lda     (src),y
        sta     (udst),y
        iny
        bne     :-
        inc     src+1
        inc     udst+1
        dex
        bne     :-
        rts

; Unlz: descompacta (src) para (udst) (tools/lz.py; o Unlz do porte do Kung Fu Master)
Unlz:   ldy     #0
@group: lda     (src),y
        sta     flags
        jsr     @next
        lda     #8
        sta     count
@item:  lsr     flags
        bcs     @match
        lda     (src),y             ; um literal
        sta     (udst),y
        jsr     @next
        jsr     @out
        jmp     @done
@match: lda     (src),y             ; distância, parte baixa
        sta     mptr
        jsr     @next
        lda     (src),y             ; distância alta << 4 | tamanho - 3
        jsr     @next
        pha
        lsr
        lsr
        lsr
        lsr
        sta     mptr+1
        ora     mptr
        bne     :+
        pla                         ; distância 0: o fim
        rts
:       sec                         ; mptr = udst - distância
        lda     udst
        sbc     mptr
        sta     mptr
        lda     udst+1
        sbc     mptr+1
        sta     mptr+1
        pla
        and     #$0F
        clc
        adc     #3
        tax
@copy:  lda     (mptr),y
        sta     (udst),y
        inc     mptr
        bne     :+
        inc     mptr+1
:       jsr     @out
        dex
        bne     @copy
@done:  dec     count
        bne     @item
        beq     @group
@next:  inc     src
        bne     :+
        inc     src+1
:       rts
@out:   inc     udst
        bne     :+
        inc     udst+1
:       rts

        .rodata
; as teclas: linha (KBOUT), coluna (KBIN), bit do jogo, bit extra, número
KEYS = 14
;                   esq  dir  cima baixo esp  RET  D    V    1    2    3    4    5    P
KeyRow:     .byte   $08, $10, $40, $20, $04, $80, $02, $01, $08, $08, $08, $08, $08, $20
KeyCol:     .byte   $01, $01, $01, $01, $01, $01, $08, $04, $20, $10, $08, $04, $02, $20
KeyGame:    .byte   K_LEFT, K_RIGHT, K_UP, K_DOWN, K_SPACE, 0, 0, 0, 0, 0, 0, 0, 0, 0
KeyExtra:   .byte   0, 0, 0, 0, 0, X_RETURN, X_D, X_V, X_1, X_1, X_1, X_1, X_1, X_P
KeyNum:     .byte   0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 0

DemoPage:   .byte   $00, $80, $60       ; as páginas 1 e 2 e a cópia da mesa (somado ao byte alto)
HintTxtLo:  .byte   <Txt_NAO, <Txt_SIM
HintTxtHi:  .byte   >Txt_NAO, >Txt_SIM
HintTxtW:   .byte   TXT_NAO_W, TXT_SIM_W
MoveTxtLo:  .byte   <Txt_LENTA, <Txt_NORMAL, <Txt_RAPIDA
MoveTxtHi:  .byte   >Txt_LENTA, >Txt_NORMAL, >Txt_RAPIDA
MoveTxtW:   .byte   TXT_LENTA_W, TXT_NORMAL_W, TXT_RAPIDA_W

        .include "gfx.inc"

Fundo:      .incbin "../build/fundo.lz"
Titulo:     .incbin "../build/titulo.lz"
