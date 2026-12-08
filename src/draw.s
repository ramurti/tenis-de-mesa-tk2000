; O desenho: os objetos (os jogadores, a bola, a sombra, o anel da dica) nas imagens
; pré-deslocadas (src/shift.s), na página de trás; apagar = copiar de volta a mesa da cópia em
; $8000. O estado de cada página (o que está desenhado onde) fica guardado por página.

PAGE1       = $C054
PAGE2       = $C055
COPY_OFF    = $60           ; byte alto da linha na página 1 + $60 = a mesma linha na cópia ($8000)
SLOTS       = 6             ; os objetos: o computador, a sombra, a bola, o anel, o segundo anel, você
SL_CPU      = 0
SL_SHADOW   = 1
SL_BALL     = 2
SL_RING     = 3
SL_RING2    = 4             ; com a dica: a bola alta o bastante para a cortada
SL_YOU      = 5

        .zeropage
dst:        .res 2
ref:        .res 2
sp:         .res 2          ; as linhas da imagem (avança)
pm:         .res 2          ; as máscaras da linha
pd:         .res 2          ; os dados da linha
drow:       .res 1
dcol:       .res 1
dcnt:       .res 1
dn:         .res 1
pageHi:     .res 1          ; $00 página 1, $80 página 2 (somado ao byte alto da linha)
backPage:   .res 1          ; a página desenhada agora (0, 1)
slot:       .res 1
oid:        .res 1          ; DrawObj: a imagem
oleft:      .res 2          ; DrawObj: o primeiro par (com sinal)
otop:       .res 2          ; DrawObj: a primeira linha (com sinal)
scrX:       .res 2          ; Project: o par
scrY:       .res 2          ; Project: a linha
prZ:        .res 1          ; Project: o índice da profundidade
hintNow:    .res 1

        .zeropage
pbase:      .res 1          ; o primeiro objeto desta página (0 ou SLOTS)
changed:    .res 1
sa:         .res 1
sb:         .res 1
bRow0:      .res 1
bRow1:      .res 1
bCol0:      .res 1
bCol1:      .res 1

        .bss
nOn:        .res SLOTS      ; os objetos deste quadro (onde vão ficar)
nK:         .res SLOTS
nCol:       .res SLOTS
nRow:       .res SLOTS
redraw:     .res SLOTS
objOn:      .res SLOTS * 2  ; por página: desenhado?
objPtrLo:   .res SLOTS * 2  ; a cópia pré-deslocada usada
objPtrHi:   .res SLOTS * 2
objCol:     .res SLOTS * 2
objRow:     .res SLOTS * 2
objK:       .res SLOTS * 2  ; a cópia (imagem * 7 + deslocamento): o custo de apagar
shownScore: .res 8          ; por página: placar mostrado (você, computador, sets você, sets computador)

        .code

; Uma linha: dst = a linha drow da página de trás + coluna A; ref = a mesma na cópia
LineAt:
        ldx     drow
        clc
        adc     LineLo,x
        sta     dst
        sta     ref
        lda     LineHi,x
        clc
        adc     #COPY_OFF
        sta     ref+1
        lda     LineHi,x
        clc
        adc     pageHi              ; ($00, $80 as páginas; $60 a cópia em $8000)
        sta     dst+1
        rts

; Draw: a cópia em sp na coluna dcol, a partir da linha drow (já conferido: toda dentro de
; BAND-191). Por linha: dx, n, n máscaras, n dados; com dst = a linha + coluna + dx - 2, a máscara
; do byte i é (sp),i+2 e o dado (pd),i+2 com pd = sp + n.
Draw:
        ldy     #0
        lda     (sp),y
        sta     dcnt
        inc     sp
        bne     @row
        inc     sp+1
@row:   ldy     #1
        lda     (sp),y              ; n
        beq     @empty
        sta     dn
        dey
        lda     (sp),y              ; dx
        clc
        adc     dcol
        ldx     drow
        adc     LineLo,x
        sec
        sbc     #2
        sta     dst
        lda     LineHi,x
        sbc     #0
        ora     pageHi
        sta     dst+1
        clc                         ; pd = sp + n
        lda     sp
        adc     dn
        sta     pd
        lda     sp+1
        adc     #0
        sta     pd+1
        ldy     dn
        iny
@byte:  lda     (dst),y
        and     (sp),y
        ora     (pd),y
        sta     (dst),y
        dey
        cpy     #2
        bcs     @byte
        clc                         ; sp = pd + n + 2
        lda     pd
        adc     dn
        sta     sp
        lda     pd+1
        adc     #0
        sta     sp+1
        lda     sp
        adc     #2
        sta     sp
        bcc     :+
        inc     sp+1
:       inc     drow
        dec     dcnt
        bne     @row
        rts
@empty: clc                         ; linha vazia: sp += 2
        lda     sp
        adc     #2
        sta     sp
        bcc     :+
        inc     sp+1
:       inc     drow
        dec     dcnt
        bne     @row
        rts

; Erase: como Draw, mas copia a mesa de volta (ref = a mesma linha na cópia em $8000)
Erase:
        ldy     #0
        lda     (sp),y
        sta     dcnt
        inc     sp
        bne     @row
        inc     sp+1
@row:   ldy     #1
        lda     (sp),y
        beq     @empty
        sta     dn
        dey
        lda     (sp),y
        clc
        adc     dcol
        ldx     drow
        adc     LineLo,x
        sec
        sbc     #2
        sta     dst
        sta     ref
        lda     LineHi,x
        sbc     #0
        tax
        ora     pageHi
        sta     dst+1
        txa
        clc
        adc     #COPY_OFF
        sta     ref+1
        ldy     dn
        iny
@byte:  lda     (ref),y
        sta     (dst),y
        dey
        cpy     #2
        bcs     @byte
        lda     dn                  ; sp += 2n + 2
        asl     a
        adc     #2                  ; (C = 0 depois do asl: n < 128)
        adc     sp
        sta     sp
        bcc     :+
        inc     sp+1
:       inc     drow
        dec     dcnt
        bne     @row
        rts
@empty: clc
        lda     sp
        adc     #2
        sta     sp
        bcc     :+
        inc     sp+1
:       inc     drow
        dec     dcnt
        bne     @row
        rts

; PlaceObj: onde fica a imagem oid com o primeiro par em oleft e a primeira linha em otop, no
; objeto slot (nOn, nK, nCol, nRow); fora da tela (par < 0 ou > 132, linhas fora de BAND-191):
; não aparece
PlaceObj:
        ldx     slot
        lda     #0
        sta     nOn,x
        lda     oleft+1
        bne     @out
        lda     oleft
        cmp     #133
        bcs     @out
        lda     otop+1
        bne     @out
        lda     otop
        cmp     #BAND
        bcc     @out
        ldy     oid                 ; a imagem inteira acima da linha 192
        clc
        adc     SprRows,y
        bcs     @out
        cmp     #193
        bcs     @out
        lda     otop
        sta     nRow,x
        ldy     oleft
        lda     Div7,y
        asl
        sta     nCol,x
        lda     oid                 ; a cópia: imagem * 7 + par mod 7
        asl
        asl
        asl
        sec
        sbc     oid
        clc
        adc     Mod7,y
        sta     nK,x
        lda     #1
        sta     nOn,x
@out:   rts

; SetObj: oleft = A (par, sem sinal, do corpo) + SprLeft[oid]; otop = SprTop[oid] + X
; (com os sinais: SprLeft e SprTop são bytes com sinal; A e X sem sinal)
SetObjAbs:
        ldy     oid
        clc
        adc     SprLeft,y
        sta     oleft
        lda     #0
        adc     #0
        sta     oleft+1
        lda     SprLeft,y
        bpl     :+
        dec     oleft+1
:       lda     SprTop,y
        sta     otop
        lda     #0
        sta     otop+1
        rts

; Project: scrX (par) e scrY (linha), com sinal, do ponto (A: x, X: z, Y: h; os bytes altos, com
; sinal, das coordenadas 8.8): como screen() de tools/mkgfx.py
Project:
        sta     t2
        sty     t2+1
        txa
        eor     #$80
        sta     prZ
        tax
        lda     ProjY0,x
        sta     scrY
        lda     #0
        sta     scrY+1
        lda     #70
        sta     scrX
        lda     #0
        sta     scrX+1
        lda     t2                  ; x
        ldy     prZ
        ldx     ProjKX,y
        jsr     MulK                ; t1 = |x| * KX >> 6 com o sinal de x
        clc
        lda     scrX
        adc     t1
        sta     scrX
        lda     scrX+1
        adc     t1+1
        sta     scrX+1
        lda     t2+1                ; h
        ldy     prZ
        ldx     ProjKH,y
        jsr     MulK
        sec
        lda     scrY
        sbc     t1
        sta     scrY
        lda     scrY+1
        sbc     t1+1
        sta     scrY+1
        rts

; MulK: t1 = |A| * X >> 6, com o sinal de A (A com sinal)
MulK:
        sta     neg_
        cmp     #$80
        bcc     :+
        eor     #$FF
        clc
        adc     #1
:       jsr     Mul8
        lda     m0
        sta     t1
        lda     m0+1
        ldx     #6
:       lsr     a
        ror     t1
        dex
        bne     :-
        sta     t1+1
        lda     neg_
        bpl     :+
        neg     t1
:       rts

; DrawFrame: tudo na página de trás, e mostra ela. Primeiro decide onde fica cada objeto; depois
; apaga e redesenha só os que mudaram nesta página, e os que encostam em algum desses (o apagar
; de um levaria pedaços do outro).
DrawFrame:
        ldx     backPage
        lda     PageHiTab,x
        sta     pageHi
        ; o computador
        lda     #SL_CPU
        sta     slot
        ldx     cpose
        lda     CpuSprite,x
        sta     oid
        lda     cx+1
        ldx     #<(ZI_CPU - 128)
        ldy     #0
        jsr     Project
        lda     scrX
        jsr     SetObjAbs
        jsr     PlaceObj
        ; a bola e a sombra: em jogo, ou na mão de quem saca
        lda     #0
        sta     nOn + SL_SHADOW
        sta     nOn + SL_BALL
        sta     nOn + SL_RING
        sta     nOn + SL_RING2
        lda     blive
        bne     @ball
        lda     state
        cmp     #ST_POINT
        bcc     @ball
        jmp     @you
@ball:  jsr     OverTable
        bcc     @noshadow
        lda     bx+1
        ldx     bz+1
        ldy     #0
        jsr     Project
        lda     #SL_SHADOW
        sta     slot
        ldx     #SPR_SHADOW_BIG     ; o tamanho pela distância: grande até Z_SHADOW_BIG
        lda     bz+1
        sec
        sbc     #<(Z_SHADOW_BIG + 1)
        bvc     *+4
        eor     #$80
        bmi     :+
        ldx     #SPR_SHADOW_SMALL
:       stx     oid
        jsr     SmallObj
@noshadow:
        lda     bx+1
        ldx     bz+1
        ldy     bh+1
        jsr     Project
        lda     #SL_BALL
        sta     slot
        lda     scrY+1
        bne     @ring
        ldx     #SPR_BALL_BIG       ; o tamanho pela distância, não pela linha da tela (uma bola
        lda     bz+1                ; alta perto de você não fica menor)
        sec
        sbc     #<(Z_BALL_BIG + 1)
        bvc     *+4
        eor     #$80
        bmi     :+
        ldx     #SPR_BALL_MID
        lda     bz+1
        sec
        sbc     #<(Z_BALL_MID + 1)
        bvc     *+4
        eor     #$80
        bmi     :+
        ldx     #SPR_BALL_SMALL
:       stx     oid
        jsr     SmallObj
@ring:  lda     hintOn              ; o anel da dica
        beq     @you
        lda     #<HINT8
        ldx     #>HINT8
        jsr     AddDebt
        jsr     Hint
        bcc     @you
        lda     #SL_RING
        sta     slot
        lda     #SPR_RING
        sta     oid
        jsr     SmallObj
        blei    bh, 18 * U, @you    ; alta o bastante para a cortada (↑ + ESPAÇO): o segundo anel
        lda     #SL_RING2
        sta     slot
        lda     #SPR_RING2
        sta     oid
        jsr     SmallObj
@you:   lda     #SL_YOU
        sta     slot
        ldx     ypose
        lda     YouSprite,x
        sta     oid
        lda     yx+1
        ldx     #<(ZI_YOU - 128)
        ldy     #0
        jsr     Project
        lda     scrX
        jsr     SetObjAbs
        jsr     PlaceObj
        jsr     Refresh
        jsr     DrawScore
        ldx     backPage            ; mostra a página desenhada
        lda     PAGE1,x
        txa
        eor     #1
        sta     backPage
        rts

; Refresh: compara os objetos novos (nOn, nK, nCol, nRow) com os desenhados nesta página; apaga e
; redesenha os que mudaram e os que encostam neles
Refresh:
        ldx     #SLOTS - 1
        ldy     backPage
        lda     PageSlot,y
        sta     pbase
@same:  txa                         ; redraw = desenhado agora != novo
        clc
        adc     pbase
        tay
        lda     #1
        sta     redraw,x
        lda     objOn,y
        cmp     nOn,x
        bne     @next
        beq     :+
:       lda     objOn,y
        beq     @keep               ; (nenhum dos dois aparece)
        lda     objK,y
        cmp     nK,x
        bne     @next
        lda     objCol,y
        cmp     nCol,x
        bne     @next
        lda     objRow,y
        cmp     nRow,x
        bne     @next
@keep:  lda     #0
        sta     redraw,x
@next:  dex
        bpl     @same
        ; os que ficam mas encostam em algum que muda (antes ou depois) também mudam
@pass:  lda     #0
        sta     changed
        ldx     #SLOTS - 1
@a:     lda     redraw,x
        bne     @anext
        lda     nOn,x
        beq     @anext
        stx     sa
        ldy     #SLOTS - 1
@b:     lda     redraw,y
        beq     @bnext
        sty     sb
        lda     nOn,y               ; o novo de b
        beq     :+
        jsr     NewBox
        jsr     OverlapA
        bcs     @hit
:       ldy     sb                  ; o desenhado de b nesta página
        tya
        clc
        adc     pbase
        tay
        lda     objOn,y
        beq     @bnext2
        jsr     OldBox
        jsr     OverlapA
        bcs     @hit
@bnext2:
        ldy     sb
@bnext: dey
        bpl     @b
        ldx     sa
        jmp     @anext
@hit:   ldx     sa
        lda     #1
        sta     redraw,x
        sta     changed
@anext: dex
        bpl     @a
        lda     changed
        bne     @pass
        ; apaga os que mudam (o desenhado nesta página)
        ldx     #SLOTS - 1
@erase: lda     redraw,x
        beq     @enext
        stx     sa
        txa
        clc
        adc     pbase
        tay
        lda     objOn,y
        beq     @enext0
        lda     #0
        sta     objOn,y
        lda     objPtrLo,y
        sta     sp
        lda     objPtrHi,y
        sta     sp+1
        lda     objCol,y
        sta     dcol
        lda     objRow,y
        sta     drow
        ldx     objK,y
        lda     SprECostLo,x        ; o custo de apagar (unidades de 8 ciclos)
        clc
        adc     debt
        sta     debt
        lda     SprECostHi,x
        adc     debt+1
        sta     debt+1
        jsr     Erase
@enext0:
        ldx     sa
@enext: dex
        bpl     @erase
        ; desenha os que mudam, de trás para a frente (o computador, a sombra, a bola, o anel, você)
        ldx     #0
@draw:  lda     redraw,x
        beq     @dnext
        lda     nOn,x
        beq     @dnext
        stx     sa
        txa
        clc
        adc     pbase
        tay
        lda     #1
        sta     objOn,y
        lda     nCol,x
        sta     objCol,y
        sta     dcol
        lda     nRow,x
        sta     objRow,y
        sta     drow
        lda     nK,x
        sta     objK,y
        tax
        lda     SprPtrLo,x
        sta     sp
        sta     objPtrLo,y
        lda     SprPtrHi,x
        sta     sp+1
        sta     objPtrHi,y
        lda     SprDCostLo,x        ; o custo de desenhar
        clc
        adc     debt
        sta     debt
        lda     SprDCostHi,x
        adc     debt+1
        sta     debt+1
        jsr     Draw
        ldx     sa
@dnext: inx
        cpx     #SLOTS
        bne     @draw
        rts

; NewBox / OldBox: a caixa (linhas bRow0-bRow1, bytes bCol0-bCol1, fins exclusivos) do objeto
; novo Y (0-4) ou do desenhado Y (índice da página)
NewBox:
        lda     nRow,y
        sta     bRow0
        lda     nCol,y
        sta     bCol0
        lda     nK,y
        jmp     Box
OldBox:
        lda     objRow,y
        sta     bRow0
        lda     objCol,y
        sta     bCol0
        lda     objK,y
Box:    tay
        clc
        lda     bRow0
        adc     SprKRows,y
        sta     bRow1
        clc
        lda     bCol0
        adc     SprX1,y
        sta     bCol1
        clc
        lda     bCol0
        adc     SprX0,y
        sta     bCol0
        rts

; OverlapA: C = 1 se a caixa b encosta no objeto novo sa
OverlapA:
        ldx     sa
        ldy     nK,x
        lda     nRow,x              ; linhas: a0 < b1 e b0 < a1
        cmp     bRow1
        bcs     @no
        clc
        adc     SprKRows,y
        cmp     bRow0
        beq     @no
        bcc     @no
        lda     nCol,x              ; bytes: a0 < b1 e b0 < a1
        clc
        adc     SprX0,y
        cmp     bCol1
        bcs     @no
        lda     nCol,x
        clc
        adc     SprX1,y
        cmp     bCol0
        beq     @no
        bcc     @no
        sec
        rts
@no:    clc
        rts

; SmallObj: a imagem oid centrada em (scrX, scrY)
SmallObj:
        ldy     oid
        lda     SprLeft,y
        ldx     #0
        cmp     #$80
        bcc     :+
        dex
:       clc
        adc     scrX
        sta     oleft
        txa
        adc     scrX+1
        sta     oleft+1
        lda     SprTop,y
        ldx     #0
        cmp     #$80
        bcc     :+
        dex
:       clc
        adc     scrY
        sta     otop
        txa
        adc     scrY+1
        sta     otop+1
        jmp     PlaceObj

; --- o placar ----------------------------------------------------------------------------------
; DrawScore: os números que mudaram, nesta página
DrawScore:
        ldx     backPage
        lda     PageScore,x         ; 0 ou 4
        sta     slot
        ldy     #0
@one:   lda     score0,y
        cpy     #2
        bcc     :+
        lda     sets0-2,y
:       ldx     slot
        cmp     shownScore,x
        beq     @next
        sta     shownScore,x
        sty     t3
        jsr     DrawNumber
        ldy     t3
@next:  inc     slot
        iny
        cpy     #4
        bne     @one
        rts

; DrawNumber: o número A (0-99) no lugar Y do placar (0 você, 1 computador, 2 e 3 os sets)
DrawNumber:
        ldx     #0                  ; dezenas
:       cmp     #10
        bcc     :+
        sbc     #10
        inx
        bne     :-
:       sta     t3+1                ; unidades
        lda     ScoreColB,y
        sta     dcol
        lda     t3+1
        jsr     DrawDigit
        ldy     t3
        lda     ScoreColA,y
        beq     @r                  ; (os sets têm um dígito só)
        sta     dcol
        txa
        bne     :+
        lda     #10                 ; zero à esquerda: em branco
:       jmp     DrawDigit
@r:     rts

; DrawDigit: o dígito A (10 = em branco) na coluna dcol, linhas 3-12, na página de trás
DrawDigit:
        pha
        txa
        pha
        lda     #<DIGIT8
        ldx     #>DIGIT8
        jsr     AddDebt
        pla
        tax
        pla
        stx     t2+1
        sta     t2
        asl     a                   ; * 10
        asl     a
        adc     t2
        asl     a
        tay
        lda     #3
        sta     drow
:       lda     dcol
        sty     t2
        jsr     LineAt
        ldy     t2
        lda     Digits,y
        ldy     #0
        sta     (dst),y
        ldy     t2
        iny
        inc     drow
        lda     drow
        cmp     #3 + DIGIT_ROWS
        bne     :-
        ldx     t2+1
        rts

; BlitText: um texto (ponteiro em sp, largura dn bytes, 10 linhas) na coluna dcol a partir da
; linha drow, na página pageHi
BlitText:
        lda     #10
        sta     dcnt
@row:   lda     dcol
        jsr     LineAt
        ldy     #0
:       lda     (sp),y
        sta     (dst),y
        iny
        cpy     dn
        bne     :-
        clc
        lda     sp
        adc     dn
        sta     sp
        bcc     :+
        inc     sp+1
:       inc     drow
        dec     dcnt
        bne     @row
        rts

        .rodata
PageHiTab:  .byte   $00, $80
PageSlot:   .byte   0, SLOTS
PageScore:  .byte   0, 4
ScoreColA:  .byte   SCORE_YOU_A, SCORE_CPU_A, 0, 0
ScoreColB:  .byte   SCORE_YOU_B, SCORE_CPU_B, SCORE_SETS_A, SCORE_SETS_B
; a imagem de cada pose: pronto, pronto à esquerda (a de esquerda), direita, esquerda, saque
YouSprite:  .byte   SPR_YOU_PRONTO, SPR_YOU_ESQUERDA, SPR_YOU_DIREITA, SPR_YOU_ESQUERDA, SPR_YOU_SAQUE
CpuSprite:  .byte   SPR_CPU_PRONTO, SPR_CPU_PRONTO, SPR_CPU_DIREITA, SPR_CPU_ESQUERDA, SPR_CPU_SAQUE

LineLo:
.repeat 192, I
        .byte   <($2000 + (I .mod 8) * $400 + ((I / 8) .mod 8) * $80 + (I / 64) * $28)
.endrepeat
LineHi:
.repeat 192, I
        .byte   >($2000 + (I .mod 8) * $400 + ((I / 8) .mod 8) * $80 + (I / 64) * $28)
.endrepeat
