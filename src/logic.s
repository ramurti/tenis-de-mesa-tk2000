; A lógica do jogo: a tradução de tools/modelo.py, comando por comando (a mesma aritmética, os
; mesmos números ao acaso na mesma ordem), para ser comparada com ele quadro a quadro
; (tools/confere.py). Unidades e nomes como no modelo: x, z, h em 8.8 com sinal (1 = 2 cm).
;
; Tick: um quadro do jogo (1/60 s), com as teclas em `keys` (K_*). Sai com os sons e marcas do
; quadro em `events` (EV_*).

U           = 256
TABLE_NEAR  = -68 * U       ; z a partir da rede: a sua linha de fundo
TABLE_FAR   = 69 * U        ; e a do computador
NET_Z       = 0
NET_H       = 8 * U
HALF_W      = 38 * U
NET_HALF_W  = 46 * U
FLOOR_H     = -38 * U
GRAVITY     = 38
SPIN_G      = 10
BOUNCE_VY   = 218
NET_BACK    = 51
HIT_L       = -5 * U        ; o ponto ideal da batida, da linha de fundo de quem bate
HIT_Z       = TABLE_NEAR + HIT_L
CPU_HIT_Z   = TABLE_FAR - HIT_L
OUT_Z       = 50 * U
HIT_WIN_NEAR = -16 * U
HIT_WIN_FAR = 6 * U
REACH       = 16 * U
RACKET_OFF  = 7 * U
RACKET_R    = 7 * U
PLAYER_MIN  = -32 * U
PLAYER_MAX  = 29 * U
CPU_MAX     = 50 * U
TOSS_VH     = 563
SWING       = 14
AIM_X       = 26 * U
SAFE_X      = 36 * U        ; as bolas do computador chegam ao seu lado até aqui (ao alcance)

; estados
ST_SERVE    = 0
ST_TOSS     = 1
ST_RALLY    = 2
ST_POINT    = 3
ST_OVER     = 4
; poses
P_PRONTO    = 0
P_PRONTO_E  = 1
P_DIREITA   = 2
P_ESQUERDA  = 3
P_SAQUE     = 4
; teclas
K_LEFT      = $01
K_RIGHT     = $02
K_UP        = $04
K_DOWN      = $08
K_SPACE     = $10
; eventos
EV_HIT      = $01
EV_BOUNCE   = $02
EV_NET      = $04
EV_POINT    = $08
EV_SET      = $10
NOBODY      = $FF

        .zeropage
; o estado (tools/confere.py lê estes nomes do mapa de símbolos)
bx:         .res 2
bz:         .res 2
bh:         .res 2
bvx:        .res 2
bvz:        .res 2
bvh:        .res 2
bspin:      .res 1          ; -1 ($FF), 0, 1
blive:      .res 1
yx:         .res 2          ; você
yvel:       .res 2
yswing:     .res 1
ypose:      .res 1
yside:      .res 1          ; 1 ou $FF
ydir:       .res 1          ; 0, 1, $FF
ycontact:   .res 1
cx:         .res 2          ; o computador
ctarget:    .res 2
cswing:     .res 1
cpose:      .res 1
ytarget:    .res 2          ; (demonstração) para onde você está indo
score0:     .res 1
score1:     .res 1
sets0:      .res 1
sets1:      .res 1
server:     .res 1
serves:     .res 1
state:      .res 1
timer:      .res 1
lasthit:    .res 1          ; 0, 1 ou NOBODY
bounces:    .res 1
serveown:   .res 1
prevspace:  .res 1
events:     .res 1
rnd:        .res 2
level:      .res 1          ; 1-5
move:       .res 1          ; 0 lenta, 1 normal, 2 rápida
keys:       .res 1
auto:       .res 1          ; 1: o computador joga por você (a demonstração; Game(auto=True))
; temporários
t0:         .res 2
t1:         .res 2
t2:         .res 2
t3:         .res 2
m0:         .res 4          ; multiplicações
m1:         .res 2
neg_:       .res 1
px_:        .res 2          ; PredictX
pz_:        .res 2
ph_:        .res 2
pvx_:       .res 2
pvz_:       .res 2
pvh_:       .res 2
pg_:        .res 1
pb_:        .res 1
pcnt_:      .res 1
who_:       .res 1
space_:     .res 1
kind_:      .res 1
aim_:       .res 2
qual_:      .res 1
shotT:      .res 1          ; Shoot: o tempo de voo T (PredictX usa pcnt_)
tries:      .res 1

        .code

; --- o começo de uma partida (Game.__init__), com level e move já escolhidos e a semente em rnd
NewMatch:
        ldx     #0
        lda     #0
:       sta     bx,x                ; zera bx ... ycontact e o resto do estado
        inx
        cpx     #(rnd - bx)
        bne     :-
        lda     #1
        sta     yside
        lda     #NOBODY
        sta     lasthit
        lda     #ST_SERVE
        sta     state
        lda     #60
        sta     timer
        rts

; --- um quadro (Game.step) ---------------------------------------------------------------------
Tick:
        lda     #0
        sta     events
        lda     timer
        beq     :+
        dec     timer
:       lda     state
        cmp     #ST_POINT
        bne     @notpoint
        lda     timer
        bne     @ret
        lda     #ST_SERVE
        sta     state
        lda     #30
        sta     timer
        lda     #P_PRONTO
        sta     ypose
        sta     cpose
        jmp     HoldBall
@notpoint:
        cmp     #ST_OVER
        beq     @ret
        lda     auto
        beq     :+
        jsr     YouAuto
        jsr     YouSide
        jmp     :++
:       jsr     YouStep
:       jsr     CpuStep
        jmp     MoveBall
@ret:   rts

; --- a bola ------------------------------------------------------------------------------------
; HoldBall: a bola na mão de quem saca
HoldBall:
        lda     #0
        sta     blive
        sta     bvx
        sta     bvx+1
        sta     bvz
        sta     bvz+1
        sta     bvh
        sta     bvh+1
        sta     bspin
        movi    bh, 10 * U
        lda     server
        bne     @cpu
        subi3   bx, yx, 6 * U
        movi    bz, HIT_Z
        rts
@cpu:   addi3   bx, cx, 6 * U
        movi    bz, CPU_HIT_Z
        rts

; Gravity: A = a gravidade da bola (GRAVITY + SPIN_G * spin)
Gravity:
        lda     bspin
        beq     @0
        bmi     @m
        lda     #GRAVITY + SPIN_G
        rts
@m:     lda     #GRAVITY - SPIN_G
        rts
@0:     lda     #GRAVITY
        rts

; OverTable: C = 1 se a bola está sobre a mesa (TABLE_NEAR <= z <= TABLE_FAR, |x| <= HALF_W)
OverTable:
        blti    bz, TABLE_NEAR, @no
        bgti    bz, TABLE_FAR, @no
        blti    bx, -HALF_W, @no
        bgti    bx, HALF_W, @no
        sec
        rts
@no:    clc
        rts

MoveBall:
        lda     blive
        bne     :+
        lda     state
        cmp     #ST_TOSS
        beq     :+
        rts
:       mov     t0, bz              ; oz
        add3    bx, bx, bvx
        add3    bz, bz, bvz
        add3    bh, bh, bvh
        jsr     Gravity
        sta     t1
        sec
        lda     bvh
        sbc     t1
        sta     bvh
        lda     bvh+1
        sbc     #0
        sta     bvh+1
        ; a rede: (oz < NET_Z) != (z < NET_Z) e h < NET_H e |x| <= NET_HALF_W
        lda     #0
        sta     t1
        blti    t0, NET_Z, :+
        jmp     :++
:       inc     t1
:       blti    bz, NET_Z, :+
        jmp     :++
:       dec     t1
:       lda     t1
        beq     @nonet
        bgei    bh, NET_H, @nonet
        mov     t1, bx
        jsr     Abs16t1
        bgti    t1, NET_HALF_W, @nonet
        mov     bz, t0
        mov     t1, bvz
        lda     #NET_BACK
        jsr     Scale               ; t1 = scale(vz, NET_BACK)
        neg     t1
        mov     bvz, t1
        lda     #0
        sta     bvx
        sta     bvx+1
        lda     events
        ora     #EV_NET
        sta     events
@nonet:
        lda     state
        cmp     #ST_TOSS
        bne     @nottoss
        blti    bh, 2 * U, :+
        rts
:       lda     #ST_SERVE           ; deixou a bola cair: saca de novo, pronto
        sta     state
        lda     #P_PRONTO
        ldx     server
        bne     :+
        sta     ypose
        jmp     HoldBall
:       sta     cpose
        jmp     HoldBall
@nottoss:
        ; pingo: h <= 0 e vh < 0
        lda     bvh+1
        bmi     :+
        jmp     @nobounce
:
        blei    bh, 0, :+
        jmp     @nobounce
:       jsr     OverTable
        bcs     :+
        jmp     @floorq
:
        blei    bh, -6 * U, @floorq
        neg     bh
        mov     t1, bvh
        lda     #BOUNCE_VY
        jsr     Scale
        neg     t1
        mov     bvh, t1
        mov     t1, bvz
        jsr     BounceK
        jsr     Scale
        mov     bvz, t1
        mov     t1, bvx
        lda     #240
        jsr     Scale
        mov     bvx, t1
        lda     events
        ora     #EV_BOUNCE
        sta     events
        ldx     #0                  ; o lado: 0 se z < NET_Z
        blti    bz, NET_Z, :+
        inx
:       jsr     Bounced
        jmp     @nobounce
@floorq:
        bgti    bh, FLOOR_H, @nobounce
        jsr     Floor
@nobounce:
        ; passou de quem devia rebater
        lda     state
        cmp     #ST_RALLY
        bne     @done
        blti    bz, TABLE_NEAR - OUT_Z, @past
        bgti    bz, TABLE_FAR + OUT_Z, @past
@done:  rts
@past:  jmp     Floor

; BounceK: A = a velocidade depois do pingo (/256) pelo efeito
BounceK:
        lda     bspin
        beq     @0
        bmi     @m
        lda     #0                  ; 256: o Scale com A = 0 deixa igual
        rts
@m:     lda     #196
        rts
@0:     lda     #240
        rts

; Bounced: um pingo no lado X (0 = você)
Bounced:
        stx     t2
        lda     serveown
        bne     @rally
        cpx     lasthit
        bne     @bad
        lda     #1
        sta     serveown
        rts
@bad:   lda     lasthit             ; saque sem pingar do seu lado: ponto de quem recebe
        eor     #1
        jmp     Point
@rally: cpx     lasthit
        bne     :+
        lda     lasthit             ; pingou do lado de quem bateu
        eor     #1
        jmp     Point
:       inc     bounces
        lda     bounces
        cmp     #2
        bcc     :+
        lda     lasthit             ; dois pingos: ponto de quem bateu
        jmp     Point
:       rts

; Floor: a bola caiu no chão (ou passou do jogador)
Floor:
        lda     bounces
        bne     :+
        lda     lasthit             ; fora
        eor     #1
        jmp     Point
:       lda     lasthit             ; não rebateu
        jmp     Point

; --- os golpes ---------------------------------------------------------------------------------
; CanHit: C = 1 se who_ (0 você, 1 computador) pode bater na bola agora
CanHit:
        lda     blive
        bne     :+
        clc
        rts
:
        lda     lasthit
        cmp     who_
        beq     @no
        lda     bounces
        cmp     #1
        bne     @no
        blti    bh, -6 * U, @no
        bgti    bh, 40 * U, @no
        lda     who_
        beq     @you
        ; o computador: z = TABLE_FAR - b.z na janela, |b.x - p.x| <= REACH
        lda     #<TABLE_FAR
        sec
        sbc     bz
        sta     t1
        lda     #>TABLE_FAR
        sbc     bz+1
        sta     t1+1
        blti    t1, HIT_WIN_NEAR, @no
        bgti    t1, HIT_WIN_FAR, @no
        sub3    t1, bx, cx
        jsr     Abs16t1
        bgti    t1, REACH, @no
        sec
        rts
@no:    clc
        rts
@you:   subi3   t3, bz, TABLE_NEAR  ; z da sua linha de fundo
        ldx     level
        lda     YouNearLo-1,x
        sta     t2
        lda     YouNearHi-1,x
        sta     t2+1
        blt     t3, t2, @no
        lda     YouFarLo-1,x
        sta     t2
        lda     YouFarHi-1,x
        sta     t2+1
        blt     t2, t3, @no
        jsr     RacketX             ; t1 = racket x
        sub3    t1, bx, t1
        jsr     Abs16t1
        ldx     level
        clc
        lda     #<RACKET_R
        adc     YouExtraLo-1,x
        sta     t2
        lda     #>RACKET_R
        adc     YouExtraHi-1,x
        sta     t2+1
        blt     t2, t1, @no
        sec
        rts

; RacketX: t1 = yx + yside * RACKET_OFF
RacketX:
        lda     yside
        bmi     :+
        addi3   t1, yx, RACKET_OFF
        rts
:       subi3   t1, yx, RACKET_OFF
        rts

; Hint: C = 1 se a dica aparece (Game.hint)
Hint:
        lda     #0
        sta     who_
        jsr     CanHit
        bcc     :+
        rts
:       lda     blive
        bne     :+
        jmp     @no
:
        lda     lasthit
        cmp     #1
        beq     :+
        jmp     @no
:
        lda     bounces
        cmp     #1
        beq     :+
        jmp     @no
:
        lda     bvz+1
        bmi     :+
        jmp     @no
:
        ldx     level
        lda     YouFarLo-1,x
        sta     t2
        lda     YouFarHi-1,x
        sta     t2+1
        subi3   t0, bz, TABLE_NEAR  ; z da sua linha de fundo
        bge     t2, t0, @no         ; z <= far
        mov     t3, bx
        lda     YouContact-1,x
        sta     pcnt_
@step:  add3    t0, t0, bvz
        add3    t3, t3, bvx
        blt     t2, t0, @next       ; ainda z > far
        jsr     RacketX
        sub3    t1, t3, t1
        jsr     Abs16t1
        ldx     level
        clc
        lda     #<RACKET_R
        adc     YouExtraLo-1,x
        sta     t2
        lda     #>RACKET_R
        adc     YouExtraHi-1,x
        sta     t2+1
        blt     t2, t1, @no
        sec
        rts
@next:  dec     pcnt_
        bne     @step
@no:    clc
        rts

; Shoot: who_ bate (kind_ 0 normal, 1 smash, 2 chop; aim_; qual_)
Shoot:
        ldx     kind_
        lda     ShotSpin,x
        sta     bspin
        ; depth = ShotDepth - quality * 4 * U; tz = NET_Z +- depth
        lda     qual_
        asl
        asl
        sta     t2
        lda     ShotDepth,x         ; (profundidade em unidades)
        sec
        sbc     t2
        sta     t2+1                ; depth em 8.8: t2+1 = unidades, t2 = 0
        lda     #0
        sta     t2
        lda     who_
        bne     @cpu
        addi3   t0, t2, NET_Z
        jmp     :+
@cpu:   lda     #<NET_Z
        sec
        sbc     t2
        sta     t0
        lda     #>NET_Z
        sbc     t2+1
        sta     t0+1
:       ldx     kind_
        lda     ShotT,x
        sta     pcnt_               ; t
        sta     shotT
        jsr     SolveFlight
        lda     who_                ; o computador não manda bola impossível: se ela chegaria ao
        beq     @go                 ; seu ponto de batida longe demais para o lado, mira mais
        lda     #3                  ; para o meio (até 3 vezes)
        sta     tries
@try:   lda     #0
        sta     who_
        jsr     PredictX
        lda     #1
        sta     who_
        bcc     @go                 ; (não chega em jogo: o erro é dele)
        jsr     Abs16t1
        blei    t1, SAFE_X, @go
        lda     aim_+1              ; aim = aim / 2 (magnitude e sinal)
        bpl     @pos
        neg     aim_
        lsr     aim_+1
        ror     aim_
        neg     aim_
        jmp     @half
@pos:   lsr     aim_+1
        ror     aim_
@half:  sub3    t1, aim_, bx
        ldx     shotT
        jsr     Div
        mov     bvx, t1
        dec     tries
        bne     @try
@go:    lda     #1
        sta     blive
        lda     who_
        sta     lasthit
        lda     #0
        sta     bounces
        lda     events
        ora     #EV_HIT
        sta     events
        jmp     CpuPlan

; SolveFlight: com t0 = tz, aim_ = x alvo, pcnt_ = T: vz, vx, vh para pingar lá em T quadros
SolveFlight:
        sub3    t1, t0, bz
        ldx     pcnt_
        jsr     Div                 ; t1 = div(t1, T)
        mov     bvz, t1
        sub3    t1, aim_, bx
        ldx     pcnt_
        jsr     Div
        mov     bvx, t1
VhFor:  ; vh = div(-h, T) + (g * (T - 1) >> 1)
        mov     t1, bh
        neg     t1
        ldx     pcnt_
        jsr     Div
        jsr     Gravity
        ldx     pcnt_
        dex
        jsr     Mul8                ; m0 = g * (T - 1)
        lsr     m0+1
        ror     m0
        clc
        lda     t1
        adc     m0
        sta     bvh
        lda     t1+1
        adc     m0+1
        sta     bvh+1
        rts

; ServeHit: o saque de who_ para aim_
ServeHit:
        lda     #0
        sta     bspin
        lda     who_
        bne     :+
        movi    t0, TABLE_NEAR + 35 * U
        jmp     :++
:       movi    t0, TABLE_FAR - 35 * U
:       sub3    t1, t0, bz
        ldx     #14
        stx     pcnt_
        jsr     Div
        mov     bvz, t1
        sub3    t1, aim_, bx        ; (aim - x) >> 2 (com sinal)
        lda     t1+1
        cmp     #$80
        ror     t1+1
        ror     t1
        lda     t1+1
        cmp     #$80
        ror     t1+1
        ror     t1
        ldx     #14
        jsr     Div
        mov     bvx, t1
        jsr     VhFor               ; (spin 0: a gravidade normal)
        lda     #1
        sta     blive
        lda     who_
        sta     lasthit
        lda     #0
        sta     bounces
        sta     serveown
        lda     #ST_RALLY
        sta     state
        lda     events
        ora     #EV_HIT
        sta     events
        jmp     CpuPlan

; PoseFor: A = a pose do golpe de who_
PoseFor:
        lda     who_
        bne     @cpu
        lda     yside
        bmi     :+
        lda     #P_DIREITA
        rts
:       lda     #P_ESQUERDA
        rts
@cpu:   bge     bx, cx, :+
        lda     #P_ESQUERDA
        rts
:       lda     #P_DIREITA
        rts

; YouSide: a raquete vai para o lado em que a bola vem
YouSide:
        lda     yswing
        bne     @r
        lda     state
        cmp     #ST_RALLY
        bne     @r
        lda     lasthit
        cmp     #1
        bne     @r
        bge     bx, yx, :+
        lda     #$FF
        sta     yside
        lda     #P_PRONTO_E
        sta     ypose
        rts
:       lda     #1
        sta     yside
        lda     #P_PRONTO
        sta     ypose
@r:     rts

; --- você --------------------------------------------------------------------------------------
YouStep:
        lda     #0
        sta     who_
        sta     space_
        lda     keys                ; space = apertou agora
        and     #K_SPACE
        beq     :+
        lda     prevspace
        bne     :+
        inc     space_
:       lda     keys
        and     #K_SPACE
        sta     prevspace
        ; d = direita - esquerda (0 fora de serve/rally)
        ldx     #0
        lda     keys
        and     #K_RIGHT
        beq     :+
        inx
:       lda     keys
        and     #K_LEFT
        beq     :+
        dex
:       lda     state
        cmp     #ST_SERVE
        beq     :+
        cmp     #ST_RALLY
        beq     :+
        ldx     #0
:       stx     t2                  ; d
        ldy     move
        txa
        bne     :+
        lda     #0                  ; parado
        sta     yvel
        sta     yvel+1
        jmp     @moved
:       cmp     ydir
        beq     :+
        lda     MoveStart,y         ; mudou de direção: começa devagar
        sta     yvel
        lda     #0
        sta     yvel+1
        jmp     @go
:       clc                         ; acelera até o máximo
        lda     yvel
        adc     MoveAcc,y
        sta     yvel
        lda     yvel+1
        adc     #0
        sta     yvel+1
        lda     MoveTopLo,y
        sta     t1
        lda     MoveTopHi,y
        sta     t1+1
        blt     yvel, t1, @go
        mov     yvel, t1
@go:    lda     t2
        bmi     :+
        add3    yx, yx, yvel
        jmp     @clamp
:       sub3    yx, yx, yvel
@clamp: blti    yx, PLAYER_MIN, @min
        bgti    yx, PLAYER_MAX, @max
        jmp     @moved
@min:   movi    yx, PLAYER_MIN
        jmp     @moved
@max:   movi    yx, PLAYER_MAX
@moved: lda     t2
        sta     ydir
        ; o golpe em andamento
        lda     yswing
        beq     :++
        dec     yswing
        bne     :++
        lda     yside
        bmi     :+
        lda     #P_PRONTO
        sta     ypose
        jmp     :++
:       lda     #P_PRONTO_E
        sta     ypose
:       jsr     YouSide
        ; o saque
        lda     server
        bne     @rally
        lda     state
        cmp     #ST_SERVE
        bne     @toss
        jsr     HoldBall
        lda     space_
        beq     @r
        lda     timer
        bne     @r
        lda     #ST_TOSS
        sta     state
        movi    bvh, TOSS_VH
        lda     #P_SAQUE
        sta     ypose
@r:     rts
@toss:  cmp     #ST_TOSS
        bne     @rally
        lda     space_
        beq     @r
        lda     bvh+1
        bpl     @r
        blti    bh, 6 * U, @r
        bgti    bh, 26 * U, @r
        jsr     AimKeys             ; aim_ = -AIM_X, AIM_X ou 0
        bcs     :+
        lda     #0
        sta     aim_
        sta     aim_+1
:       jsr     ServeHit
        lda     #1
        sta     yside
        lda     #P_DIREITA
        sta     ypose
        lda     #SWING
        sta     yswing
        rts
@rally: lda     space_
        beq     @contact
        lda     yswing
        bne     @contact
        jsr     PoseFor             ; o golpe: pega agora ou nos próximos quadros
        sta     ypose
        ldx     level
        lda     YouContact-1,x
        sta     ycontact
        clc
        adc     YouRecover-1,x
        sta     yswing
@contact:
        lda     ycontact
        beq     @r
        dec     ycontact
        jsr     CanHit
        bcc     @r
        ; o tipo: smash com ↑ e bola alta, chop com ↓
        lda     #0
        sta     kind_
        lda     keys
        and     #K_UP
        beq     :+
        bgti    bh, 18 * U, @smash
:       lda     keys
        and     #K_DOWN
        beq     @kd
        lda     #2
        sta     kind_
        jmp     @kd
@smash: lda     #1
        sta     kind_
@kd:    jsr     AimKeys
        bcs     :+
        mov     aim_, bx            ; sem seta: b.x >> 1
        lda     aim_+1
        cmp     #$80
        ror     aim_+1
        ror     aim_
:       ; qualidade: min(3, |b.z - HIT_Z| >> 10)
        subi3   t1, bz, HIT_Z
        jsr     Abs16t1
        lda     t1+1
        lsr
        lsr
        cmp     #3
        bcc     :+
        lda     #3
:       sta     qual_
        jsr     PoseFor
        sta     ypose
        jsr     Shoot
        lda     #SWING
        sta     yswing
        lda     #0
        sta     ycontact
        rts

; AimKeys: com ← aim_ = -AIM_X, com → aim_ = AIM_X (C = 1); sem seta, C = 0
AimKeys:
        lda     keys
        and     #K_LEFT
        beq     :+
        movi    aim_, -AIM_X
        sec
        rts
:       lda     keys
        and     #K_RIGHT
        beq     :+
        movi    aim_, AIM_X
        sec
        rts
:       clc
        rts

; --- o computador ------------------------------------------------------------------------------
; PredictX: onde a bola vai estar (x, em t1) quando chegar ao ponto de batida de who_ (C = 1), ou
; C = 0 se ela não chegar lá em jogo
PredictX:
        mov     px_, bx
        mov     pz_, bz
        mov     ph_, bh
        mov     pvx_, bvx
        mov     pvz_, bvz
        mov     pvh_, bvh
        jsr     Gravity
        sta     pg_
        lda     #0
        sta     pb_
        lda     #200
        sta     pcnt_
@step:  add3    px_, px_, pvx_
        add3    pz_, pz_, pvz_
        add3    ph_, ph_, pvh_
        sec
        lda     pvh_
        sbc     pg_
        sta     pvh_
        lda     pvh_+1
        sbc     #0
        sta     pvh_+1
        lda     pvh_+1              ; pingo?
        bmi     :+
        jmp     @nob
:
        blei    ph_, 0, :+
        jmp     @nob
:       blti    pz_, TABLE_NEAR, @none
        bgti    pz_, TABLE_FAR, @none
        blti    px_, -HALF_W, @none
        bgti    px_, HALF_W, @none
        neg     ph_
        mov     t1, pvh_
        lda     #BOUNCE_VY
        jsr     Scale
        neg     t1
        mov     pvh_, t1
        mov     t1, pvz_
        jsr     BounceK
        jsr     Scale
        mov     pvz_, t1
        mov     t1, pvx_
        lda     #240
        jsr     Scale
        mov     pvx_, t1
        inc     pb_
@nob:   lda     who_
        beq     @you
        bgei    pz_, CPU_HIT_Z, @there
        jmp     @next
@you:   blei    pz_, HIT_Z, @there
@next:  dec     pcnt_
        beq     @none
        jmp     @step
@there: lda     pb_
        beq     @none
        mov     t1, px_
        sec
        rts
@none:  clc
        rts

; CpuPlan: depois de cada batida, quem recebe decide para onde andar (só o computador)
CpuPlan:
        lda     who_
        beq     @cpu
        lda     auto                ; quem bateu foi o computador: você recebe (na demonstração, o
        beq     @r                  ; computador decide por você)
        lda     #0
        sta     who_
        jsr     PredictX
        bcs     :+
        lda     #0
        sta     ytarget
        sta     ytarget+1
        beq     @back1
:       subi3   ytarget, t1, 6 * U
        jsr     Rand
        ldx     level
        ldy     CpuErr-1,x
        jsr     RndTimes
        add3    ytarget, ytarget, t1
@back1: lda     #1
        sta     who_
        rts
@cpu:   lda     #1
        sta     who_
        jsr     PredictX
        bcs     :+
        lda     #0
        sta     ctarget
        sta     ctarget+1
        beq     @back
:       addi3   ctarget, t1, 6 * U
        jsr     Rand
        ldx     level
        ldy     CpuErr-1,x
        jsr     RndTimes            ; t1 = (r - 128) * erro
        add3    ctarget, ctarget, t1
@back:  lda     #0
        sta     who_
@r:     rts

CpuStep:
        lda     #1
        sta     who_
        lda     cswing
        beq     :+
        dec     cswing
        bne     :+
        lda     #P_PRONTO
        sta     cpose
:       lda     server
        cmp     #1
        bne     @notserver
        lda     state
        cmp     #ST_SERVE
        bne     :+
        jsr     HoldBall
        lda     timer
        bne     @r
        lda     #ST_TOSS
        sta     state
        movi    bvh, TOSS_VH
        lda     #P_SAQUE
        sta     cpose
@r:     rts
:       cmp     #ST_TOSS
        bne     @notserver
        lda     bvh+1
        bpl     @r
        bgti    bh, 14 * U, @r
        jsr     Rand
        ldy     #48
        jsr     RndTimes
        mov     aim_, t1
        jsr     ServeHit
        lda     #P_DIREITA
        sta     cpose
        lda     #SWING
        sta     cswing
        rts
@notserver:
        lda     state
        cmp     #ST_RALLY
        bne     @r
        ; anda até o alvo: x += clamp(target - x, -speed, speed)
        sub3    t1, ctarget, cx
        ldx     level
        lda     CpuSpeed-1,x
        sta     t2
        lda     #0
        sta     t2+1
        blt     t2, t1, @fast       ; d > speed
        neg     t2
        blt     t1, t2, @fast       ; d < -speed
        jmp     @add
@fast:  mov     t1, t2
@add:   add3    cx, cx, t1
        blti    cx, -CPU_MAX, :+
        bgti    cx, CPU_MAX, :++
        jmp     :+++
:       movi    cx, -CPU_MAX
        jmp     :++
:       movi    cx, CPU_MAX
:
        ; bate? (pode, não está golpeando, z <= HIT_Z + 2U)
        jsr     CanHit
        bcc     @r2
        lda     cswing
        bne     @r2
        lda     #<TABLE_FAR
        sec
        sbc     bz
        sta     t1
        lda     #>TABLE_FAR
        sbc     bz+1
        sta     t1+1
        bgti    t1, HIT_L + 2 * U, @r2
        jsr     Rand                ; errou?
        ldx     level
        cmp     CpuMiss-1,x
        bcs     :+
        lda     #SWING + 30
        sta     cswing
        jsr     PoseFor
        sta     cpose
@r2:    rts
:       lda     #2                  ; chop (40/256), smash numa bola alta, senão normal
        sta     kind_
        bgti    bh, 22 * U, @high
        jmp     @chop
@high:  jsr     Rand
        ldx     level
        cmp     CpuSmash-1,x
        bcs     @chop
        lda     #1
        sta     kind_
        jmp     @aim
@chop:  jsr     Rand
        cmp     #40
        bcc     @aim
        lda     #0
        sta     kind_
@aim:   lda     yx+1                ; longe de você
        bmi     :+
        ora     yx
        beq     :+
        movi    aim_, -AIM_X
        jmp     :++
:       movi    aim_, AIM_X
:       jsr     Rand
        cmp     #100
        bcs     :+
        jsr     Rand
        ldy     #AIM_X >> 7
        jsr     RndTimes
        mov     aim_, t1
:       jsr     Rand
        ldx     level
        cpx     #2
        bcs     :+
        and     #3
        jmp     :++
:       and     #1
:       sta     qual_
        jsr     PoseFor
        sta     cpose
        jsr     Shoot
        lda     #SWING
        sta     cswing
        rts

; YouAuto: o computador joga por você (a demonstração): o ai_step(0) do modelo
YouAuto:
        lda     #0
        sta     who_
        lda     yswing
        beq     :+
        dec     yswing
        bne     :+
        lda     #P_PRONTO
        sta     ypose
:       lda     server              ; (você saca: server = 0)
        bne     @notserver
        lda     state
        cmp     #ST_SERVE
        bne     :+
        jsr     HoldBall
        lda     timer
        bne     @r
        lda     #ST_TOSS
        sta     state
        movi    bvh, TOSS_VH
        lda     #P_SAQUE
        sta     ypose
@r:     rts
:       cmp     #ST_TOSS
        bne     @notserver
        lda     bvh+1
        bpl     @r
        bgti    bh, 14 * U, @r
        jsr     Rand
        ldy     #48
        jsr     RndTimes
        mov     aim_, t1
        jsr     ServeHit
        lda     #P_DIREITA
        sta     ypose
        lda     #SWING
        sta     yswing
        rts
@notserver:
        lda     state
        cmp     #ST_RALLY
        bne     @r
        ; (a demonstração) anda até o alvo: x += clamp(target - x, -speed, speed)
        sub3    t1, ytarget, yx
        ldx     level
        lda     CpuSpeed-1,x
        sta     t2
        lda     #0
        sta     t2+1
        blt     t2, t1, @fast       ; d > speed
        neg     t2
        blt     t1, t2, @fast       ; d < -speed
        jmp     @add
@fast:  mov     t1, t2
@add:   add3    yx, yx, t1
        blti    yx, PLAYER_MIN, :+
        bgti    yx, PLAYER_MAX, :++
        jmp     :+++
:       movi    yx, PLAYER_MIN
        jmp     :++
:       movi    yx, PLAYER_MAX
:
        ; bate? (pode, não está golpeando, z <= HIT_Z + 2U)
        jsr     CanHit
        bcc     @r2
        lda     yswing
        bne     @r2
        subi3   t1, bz, TABLE_NEAR
        bgti    t1, HIT_L + 2 * U, @r2
        jsr     Rand                ; errou?
        ldx     level
        cmp     CpuMiss-1,x
        bcs     :+
        lda     #SWING + 30
        sta     yswing
        jsr     PoseFor
        sta     ypose
@r2:    rts
:       lda     #2                  ; chop (40/256), smash numa bola alta, senão normal
        sta     kind_
        bgti    bh, 22 * U, @high
        jmp     @chop
@high:  jsr     Rand
        ldx     level
        cmp     CpuSmash-1,x
        bcs     @chop
        lda     #1
        sta     kind_
        jmp     @aim
@chop:  jsr     Rand
        cmp     #40
        bcc     @aim
        lda     #0
        sta     kind_
@aim:   lda     cx+1                ; longe do computador
        bmi     :+
        ora     cx
        beq     :+
        movi    aim_, -AIM_X
        jmp     :++
:       movi    aim_, AIM_X
:       jsr     Rand
        cmp     #100
        bcs     :+
        jsr     Rand
        ldy     #AIM_X >> 7
        jsr     RndTimes
        mov     aim_, t1
:       jsr     Rand
        ldx     level
        cpx     #2
        bcs     :+
        and     #3
        jmp     :++
:       and     #1
:       sta     qual_
        jsr     PoseFor
        sta     ypose
        jsr     Shoot
        lda     #SWING
        sta     yswing
        rts

; --- o placar ----------------------------------------------------------------------------------
; Point: ponto para A (0 você, 1 computador)
Point:
        tax
        lda     state
        cmp     #ST_RALLY
        beq     :+
        rts
:       inc     score0,x
        lda     #ST_POINT
        sta     state
        lda     #90
        sta     timer
        lda     events
        ora     #EV_POINT
        sta     events
        lda     #0
        sta     blive
        inc     serves
        lda     serves
        cmp     #2
        bcs     @swap
        lda     score0
        cmp     #10
        bcc     @noswap
        lda     score1
        cmp     #10
        bcc     @noswap
@swap:  lda     #0
        sta     serves
        lda     server
        eor     #1
        sta     server
@noswap:
        lda     score0              ; o set: 11 ou mais com 2 de vantagem
        cmp     #11
        bcs     :+
        lda     score1
        cmp     #11
        bcc     @r
:       lda     score0
        sec
        sbc     score1
        bcs     :+
        eor     #$FF
        adc     #1
:       cmp     #2
        bcc     @r
        ldx     #0
        lda     score0
        cmp     score1
        bcs     :+
        inx
:       inc     sets0,x
        lda     #0
        sta     score0
        sta     score1
        lda     events
        ora     #EV_SET
        sta     events
        lda     sets0,x
        cmp     #2
        bne     @r
        lda     #ST_OVER
        sta     state
@r:     rts

; --- aritmética --------------------------------------------------------------------------------
; Rand: A = o próximo número ao acaso (xorshift de 16 bits 7/9/8, o byte baixo)
Rand:
        ; s ^= s << 7
        lda     rnd+1
        lsr
        lda     rnd
        ror
        eor     rnd+1
        sta     rnd+1
        lda     rnd
        ror
        and     #$80
        eor     rnd
        sta     rnd
        ; s ^= s >> 9
        lda     rnd+1
        lsr
        eor     rnd
        sta     rnd
        ; s ^= s << 8
        eor     rnd+1
        sta     rnd+1
        lda     rnd
        rts

; Abs16t1: t1 = |t1|
Abs16t1:
        lda     t1+1
        bpl     :+
        neg     t1
:       rts

; Mul8: m0 (16 bits) = A * X
Mul8:
        sta     m1
        stx     m1+1
        lda     #0
        ldx     #8
:       lsr     m1+1
        bcc     :+
        clc
        adc     m1
:       ror
        ror     m0
        dex
        bne     :--
        sta     m0+1
        rts

; Scale: t1 = scale(t1, A): |t1| * A / 256 com o sinal de t1 (A = 0 vale 256: igual)
Scale:
        cmp     #0
        bne     :+
        rts
:       sta     m1
        lda     t1+1
        sta     neg_
        bpl     :+
        neg     t1
:       ; m0 (24 bits) = t1 * m1
        lda     #0
        sta     m0
        sta     m0+1
        sta     m0+2
        ldx     #8
@bit:   asl     m0
        rol     m0+1
        rol     m0+2
        asl     m1
        bcc     :+
        clc
        lda     m0
        adc     t1
        sta     m0
        lda     m0+1
        adc     t1+1
        sta     m0+1
        lda     m0+2
        adc     #0
        sta     m0+2
:       dex
        bne     @bit
        lda     m0+1
        sta     t1
        lda     m0+2
        sta     t1+1
        lda     neg_
        bpl     :+
        neg     t1
:       rts

; Div: t1 = div(t1, X): |t1| * RECIP[X] >> 16 com o sinal de t1
Div:
        lda     t1+1
        sta     neg_
        bpl     :+
        neg     t1
:       lda     RecipLo,x
        sta     m1
        lda     RecipHi,x
        sta     m1+1
        ; m0 (32 bits) = t1 * m1
        lda     #0
        sta     m0
        sta     m0+1
        sta     m0+2
        sta     m0+3
        ldx     #16
@bit:   asl     m0
        rol     m0+1
        rol     m0+2
        rol     m0+3
        asl     m1
        rol     m1+1
        bcc     :+
        clc
        lda     m0
        adc     t1
        sta     m0
        lda     m0+1
        adc     t1+1
        sta     m0+1
        lda     m0+2
        adc     #0
        sta     m0+2
        lda     m0+3
        adc     #0
        sta     m0+3
:       dex
        bne     @bit
        lda     m0+2
        sta     t1
        lda     m0+3
        sta     t1+1
        lda     neg_
        bpl     :+
        neg     t1
:       rts

; RndTimes: t1 = (A - 128) * Y (com sinal)
RndTimes:
        sec
        sbc     #128
        sta     neg_
        bpl     :+
        eor     #$FF
        clc
        adc     #1
:       pha
        tya
        tax
        pla
        jsr     Mul8
        lda     m0
        sta     t1
        lda     m0+1
        sta     t1+1
        lda     neg_
        bpl     :+
        neg     t1
:       rts

        .rodata

; os golpes: normal, smash, chop
ShotT:      .byte   40, 28, 52
ShotDepth:  .byte   44, 46, 34
ShotSpin:   .byte   0, 1, $FF

; você por nível (1-5): janela da batida (perto, longe), recuperação, alcance extra, contato
YouNearLo:  .byte   <(-24 * U), <(-20 * U), <(-18 * U), <(-17 * U), <(-16 * U)
YouNearHi:  .byte   >(-24 * U), >(-20 * U), >(-18 * U), >(-17 * U), >(-16 * U)
YouFarLo:   .byte   <(12 * U), <(9 * U), <(8 * U), <(7 * U), <(6 * U)
YouFarHi:   .byte   >(12 * U), >(9 * U), >(8 * U), >(7 * U), >(6 * U)
YouRecover: .byte   8, 10, 12, 13, 14
YouExtraLo: .byte   <(2 * U), <(1 * U), <(1 * U), 0, 0
YouExtraHi: .byte   >(2 * U), >(1 * U), >(1 * U), 0, 0
YouContact: .byte   12, 10, 9, 7, 6
YouHint:    .byte   1, 1, 0, 0, 0

; o computador por nível: velocidade, erro, chance de errar, chance de cortar
CpuSpeed:   .byte   130, 170, 200, 225, 250
CpuErr:     .byte   28, 18, 12, 8, 4
CpuMiss:    .byte   64, 32, 22, 14, 8
CpuSmash:   .byte   0, 0, 32, 64, 100

; o andar: lenta, normal, rápida
MoveStart:  .byte   154, 205, 250
MoveTopLo:  .byte   <358, <512, <666
MoveTopHi:  .byte   >358, >512, >666
MoveAcc:    .byte   12, 20, 28

RecipLo:
.repeat 128, I
    .if I = 0
        .byte   0
    .else
        .byte   <((65536 + I / 2) / I)
    .endif
.endrepeat
RecipHi:
.repeat 128, I
    .if I = 0
        .byte   0
    .else
        .byte   >((65536 + I / 2) / I)
    .endif
.endrepeat
