; Macros de 16 bits (valores com sinal, little endian). Os nomes seguem o 6502: mov, add, sub,
; e desvios com sinal (blt = menor, bge = maior ou igual). Os que terminam em "i" levam uma
; constante. Todos usam A; nenhum usa X ou Y.

.macro  movi    dst, val
        lda     #<(val)
        sta     dst
        lda     #>(val)
        sta     dst+1
.endmacro

.macro  mov     dst, src
        lda     src
        sta     dst
        lda     src+1
        sta     dst+1
.endmacro

; dst = a + b
.macro  add3    dst, va, vb
        clc
        lda     va
        adc     vb
        sta     dst
        lda     va+1
        adc     vb+1
        sta     dst+1
.endmacro

; dst = a - b
.macro  sub3    dst, va, vb
        sec
        lda     va
        sbc     vb
        sta     dst
        lda     va+1
        sbc     vb+1
        sta     dst+1
.endmacro

; dst = a + constante
.macro  addi3   dst, va, val
        clc
        lda     va
        adc     #<(val)
        sta     dst
        lda     va+1
        adc     #>(val)
        sta     dst+1
.endmacro

; dst = a - constante
.macro  subi3   dst, va, val
        sec
        lda     va
        sbc     #<(val)
        sta     dst
        lda     va+1
        sbc     #>(val)
        sta     dst+1
.endmacro

; dst = -dst
.macro  neg     dst
        sec
        lda     #0
        sbc     dst
        sta     dst
        lda     #0
        sbc     dst+1
        sta     dst+1
.endmacro

; desvia se a < b (com sinal)
.macro  blt     va, vb, label
        lda     va
        cmp     vb
        lda     va+1
        sbc     vb+1
        bvc     *+4
        eor     #$80
        bpl     *+5
        jmp     label
.endmacro

; desvia se a >= b (com sinal)
.macro  bge     va, vb, label
        lda     va
        cmp     vb
        lda     va+1
        sbc     vb+1
        bvc     *+4
        eor     #$80
        bmi     *+5
        jmp     label
.endmacro

; desvia se a < constante (com sinal)
.macro  blti    va, val, label
        lda     va
        cmp     #<(val)
        lda     va+1
        sbc     #>(val)
        bvc     *+4
        eor     #$80
        bpl     *+5
        jmp     label
.endmacro

; desvia se a >= constante (com sinal)
.macro  bgei    va, val, label
        lda     va
        cmp     #<(val)
        lda     va+1
        sbc     #>(val)
        bvc     *+4
        eor     #$80
        bmi     *+5
        jmp     label
.endmacro

; desvia se a > constante (com sinal): a >= constante + 1
.macro  bgti    va, val, label
        bgei    va, (val) + 1, label
.endmacro

; desvia se a <= constante (com sinal): a < constante + 1
.macro  blei    va, val, label
        blti    va, (val) + 1, label
.endmacro
