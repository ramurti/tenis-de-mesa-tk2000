; O pré-deslocamento (ao ligar): monta as 7 cópias de cada imagem no formato de desenho, a partir
; das fontes em pares de pixels (tools/mkgfx.py explica os formatos; tools/confere_shift.py compara
; o resultado com o do Python). Cópia k = imagem * 7 + deslocamento, em SprPtr[k].

        .zeropage
shSrc:      .res 2          ; a fonte (avança linha a linha)
shOut:      .res 2          ; onde vai a cópia
shK:        .res 1          ; a cópia (imagem * 7 + deslocamento)
shId:       .res 1
shS:        .res 1          ; o deslocamento (pares)
shRows:     .res 1
shStart:    .res 1
shCnt:      .res 1
shI:        .res 1
shP:        .res 1          ; o par (deslocamento + início + i)
shWord:     .res 1
shB0:       .res 1          ; o primeiro e o último byte tocados na linha
shB1:       .res 1
shPal:      .res 1

        .bss
ShData:     .res 48
ShMask:     .res 48
ShTouch:    .res 48

        .code

MakeShifted:
        lda     #0
        sta     shK
        sta     shId
        ldx     #47                 ; as linhas de trabalho vazias
:       lda     #0
        sta     ShData,x
        sta     ShTouch,x
        lda     #$FF
        sta     ShMask,x
        dex
        bpl     :-
@sprite:
        lda     #0
        sta     shS
@copy:  ldx     shK
        lda     SprPtrLo,x
        sta     shOut
        lda     SprPtrHi,x
        sta     shOut+1
        ldx     shId
        lda     SprSrcLo,x
        sta     shSrc
        lda     SprSrcHi,x
        sta     shSrc+1
        lda     SprPal,x
        sta     shPal
        jsr     ShiftOne
        inc     shK
        inc     shS
        lda     shS
        cmp     #7
        bne     @copy
        inc     shId
        lda     shId
        cmp     #SPRITES
        bne     @sprite
        rts

; uma cópia: shSrc (a fonte), shS (o deslocamento), shOut (o destino)
ShiftOne:
        ldy     #0
        lda     (shSrc),y
        sta     shRows
        jsr     @put
        jsr     @src1
@row:   ldy     #0
        lda     (shSrc),y
        sta     shStart
        iny
        lda     (shSrc),y
        sta     shCnt
        lda     #2
        jsr     @srcN
        lda     #$FF
        sta     shB0
        lda     #0
        sta     shB1
        sta     shI
        clc
        lda     shS
        adc     shStart
        sta     shP
@pair:  lda     shI
        cmp     shCnt
        bcs     @emit
        lsr                         ; a palavra do par i: byte i/2, nibble baixo primeiro
        tay
        lda     (shSrc),y
        bcc     :+
        lsr
        lsr
        lsr
        lsr
:       and     #$0F
        beq     @next               ; transparente
        sta     shWord
        lda     shP                 ; pixel esquerdo: x = 2P
        asl
        tax
        lda     shWord
        and     #2
        jsr     @pixel
        lda     shP                 ; pixel direito: x = 2P + 1
        asl
        tax
        inx
        lda     shWord
        and     #1
        jsr     @pixel
@next:  inc     shI
        inc     shP
        jmp     @pair
@emit:  lda     shCnt               ; a fonte passa para a próxima linha
        clc
        adc     #1
        lsr
        jsr     @srcN
        lda     shB0
        cmp     #$FF
        bne     :+
        lda     #0                  ; linha vazia
        jsr     @put
        lda     #0
        jsr     @put
        jmp     @rowend
:       jsr     @put                ; dx
        lda     shB1
        sec
        sbc     shB0
        clc
        adc     #1
        jsr     @put                ; n
        ldx     shB0                ; as máscaras
@mask:  lda     ShMask,x
        ldy     shPal
        beq     @m1
        ldy     ShTouch,x
        beq     @m1
        and     #$7F
@m1:    jsr     @put
        inx
        cpx     shB1
        beq     @mask
        bcc     @mask
        ldx     shB0                ; os dados
@data:  lda     ShData,x
        ldy     shPal
        beq     @d1
        ldy     ShTouch,x
        beq     @d1
        ora     #$80
@d1:    jsr     @put
        inx
        cpx     shB1
        beq     @data
        bcc     @data
        ldx     shB0                ; limpa o que foi usado
@clr:   lda     #0
        sta     ShData,x
        sta     ShTouch,x
        lda     #$FF
        sta     ShMask,x
        inx
        cpx     shB1
        beq     @clr
        bcc     @clr
@rowend:
        dec     shRows
        beq     :+
        jmp     @row
:       rts

; o pixel X: A = 0 (bit desligado) ou não (ligado); tira o bit da máscara, marca o byte
@pixel: pha
        ldy     Div7,x
        lda     Mod7,x
        tax
        lda     Bit7,x
        eor     #$FF
        and     ShMask,y
        sta     ShMask,y
        pla
        beq     :+
        lda     Bit7,x
        ora     ShData,y
        sta     ShData,y
:       lda     #1
        sta     ShTouch,y
        cpy     shB0
        bcs     :+
        sty     shB0
:       cpy     shB1
        bcc     :+
        sty     shB1
:       rts

@put:   ldy     #0
        sta     (shOut),y
        inc     shOut
        bne     :+
        inc     shOut+1
:       rts
@src1:  lda     #1
@srcN:  clc
        adc     shSrc
        sta     shSrc
        bcc     :+
        inc     shSrc+1
:       rts

        .rodata
Div7:
.repeat 256, I
        .byte   I / 7
.endrepeat
Mod7:
.repeat 256, I
        .byte   I .mod 7
.endrepeat
Bit7:       .byte   1, 2, 4, 8, 16, 32, 64
