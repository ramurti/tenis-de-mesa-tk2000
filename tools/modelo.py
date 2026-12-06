#!/usr/bin/env python3
"""O modelo do jogo (etapa 3): a física da bola, os golpes, o adversário do computador e as regras,
com a mesma aritmética inteira que o 6502 vai usar. É a referência da etapa 5: o programa do
TK2000 será comparado com este, quadro a quadro, com as mesmas teclas.

Unidades: 1 = 2 cm. Valores em ponto fixo 8.8 (inteiros em 1/256 de unidade), com sinal.
  x: lado (-38 a 38 é a largura da mesa; positivo = direita da tela)
  z: profundidade (0 = a sua linha de fundo, 137 = a do computador; a rede em 68)
  h: altura acima do tampo (o chão em -38)
Um quadro = 1/60 s. A cada quadro: posição += velocidade; velocidade.h -= gravidade.

Divisões só por um tempo de voo T (quadros), feitas como no 6502: multiplicar pelo inverso
RECIP[T] = 65536/T (tabela) e descartar 16 bits.

    .venv/bin/python tools/modelo.py [QUADROS]   -> roda o computador contra o computador sem
                                                    janela e mostra as estatísticas (teste)
"""

U = 256                           # 1 unidade em 8.8

TABLE_Z = 137 * U
NET_Z = 68 * U
NET_H = 8 * U
HALF_W = 38 * U
NET_HALF_W = 46 * U
FLOOR_H = -38 * U

GRAVITY = 38                      # por quadro², 8.8 (~0,15 unidade)
SPIN_G = 10                       # efeito: topspin cai mais, backspin cai menos
BOUNCE_VY = 218                   # /256: a altura do pingo (0,85)
BOUNCE_VZ = {0: 240, 1: 256, -1: 196}   # /256: a velocidade depois do pingo, por efeito
NET_BACK = 51                     # /256: a bola que bate na rede volta devagar

YOU_Z = -12 * U                   # onde fica o seu corpo
CPU_Z = 150 * U                   # e o do computador
HIT_Z = -5 * U                    # o ponto ideal da batida (você); o do computador é espelhado
HIT_WIN_NEAR, HIT_WIN_FAR = -16 * U, 6 * U   # a janela da batida em z (o computador)
REACH = 16 * U                    # alcance para o lado (o computador, a partir do corpo)
# você: a batida é pela raquete. A raquete fica RACKET_OFF ao lado do corpo, do lado em que a
# bola vem (troca sozinha), e acerta a bola até RACKET_R do centro dela
RACKET_OFF = 7 * U
RACKET_R = 7 * U
# você por nível: janela da batida em z (perto, longe), quadros de recuperação de um golpe no
# vazio, alcance extra, quadros em que o golpe ainda pega a bola (apertar um pouco antes vale; é
# também quanto a dica aparece antes), dica ligada no começo
YOU_LEVELS = {
    1: (-24 * U, 12 * U, 8, 2 * U, 12, True),
    2: (-20 * U, 9 * U, 10, 1 * U, 10, True),
    3: (-18 * U, 8 * U, 12, 1 * U, 9, False),
    4: (-17 * U, 7 * U, 13, 0, 7, False),
    5: (-16 * U, 6 * U, 14, 0, 6, False),
}
# o andar: começa devagar e acelera enquanto a seta fica apertada (início, máximo, aceleração por
# quadro, 8.8); três ajustes
MOVES = {'lenta': (154, 358, 12), 'normal': (205, 512, 20), 'rapida': (256, 666, 28)}
PLAYER_SPEED = 230                # o computador quando joga por você (teste)
PLAYER_MIN, PLAYER_MAX = -52 * U, 52 * U
TOSS_VH = 563                     # o lançamento do saque (~16 unidades para cima)
SWING = 14                        # quadros de um golpe (animação)

RECIP = [0] + [(65536 + t // 2) // t for t in range(1, 128)]

# golpes: tempo de voo até o pingo do outro lado, profundidade do pingo (do lado do adversário,
# medida da rede), efeito
SHOTS = {
    'normal': (40, 44 * U, 0),
    'smash': (28, 46 * U, 1),
    'chop': (52, 34 * U, -1),
}
AIM_X = 26 * U                    # para onde vai a bola com ← ou →

# o computador por nível: velocidade, erro na previsão, chance de errar (/256), chance de cortar
# uma bola alta (/256)
LEVELS = {
    1: (130, 14 * U, 64, 0),
    2: (170, 9 * U, 32, 0),
    3: (200, 6 * U, 22, 32),
    4: (225, 4 * U, 14, 64),
    5: (250, 2 * U, 8, 100),
}


def div(a, t):
    """a / t como no 6502: a * RECIP[t] >> 16 (com o sinal de a)."""
    q = (abs(a) * RECIP[t]) >> 16
    return -q if a < 0 else q


class Rand:
    """Gerador de 16 bits (xorshift 7/9/8), o mesmo que o 6502 vai usar."""
    def __init__(self, seed=0xACE1):
        self.s = seed

    def next(self):
        s = self.s
        s ^= (s << 7) & 0xFFFF
        s ^= s >> 9
        s ^= (s << 8) & 0xFFFF
        self.s = s
        return s & 0xFF


class Ball:
    def __init__(self):
        self.x = self.z = self.h = 0
        self.vx = self.vz = self.vh = 0
        self.spin = 0
        self.live = False

    def gravity(self):
        return GRAVITY + SPIN_G * self.spin

    def over_table(self):
        return 0 <= self.z <= TABLE_Z and -HALF_W <= self.x <= HALF_W


class Player:
    def __init__(self, z):
        self.x = 0
        self.z = z
        self.swing = 0            # quadros restantes do golpe (0 = parado)
        self.pose = 'pronto'
        self.side = 1             # a raquete à direita (1) ou à esquerda (-1) do corpo
        self.vel = 0              # a velocidade do andar (acelera)
        self.contact = 0          # quadros em que o golpe ainda pega a bola
        self.dir = 0
        self.target = 0           # (computador) para onde está indo


class Game:
    """O estado do jogo. step(keys) avança um quadro; keys: conjunto de 'left', 'right', 'up',
    'down', 'space' apertadas neste quadro."""

    def __init__(self, level=2, seed=0xACE1, auto=False, move='normal'):
        self.level = level
        self.move = move
        self.rnd = Rand(seed)
        self.auto = auto          # você também jogado pelo computador (teste)
        self.ball = Ball()
        self.you = Player(YOU_Z)
        self.cpu = Player(CPU_Z)
        self.score = [0, 0]       # pontos no set: você, computador
        self.sets = [0, 0]
        self.server = 0           # 0 = você, 1 = computador
        self.serves = 0           # saques seguidos do mesmo sacador
        self.state = 'serve'      # serve, toss, rally, point, over
        self.timer = 60
        self.last_hit = None      # quem bateu por último (0, 1)
        self.bounces = 0          # pingos do lado de quem recebe desde a batida
        self.serve_own = False    # o saque já pingou do lado de quem sacou?
        self.prev_space = False
        self.reason = ''
        self.events = []          # sons e marcas deste quadro: 'hit', 'bounce', 'net', 'point'
        self.stats = {}
        self.points = [0, 0]      # pontos ganhos na partida inteira (estatística)

    # --- a bola ---------------------------------------------------------------------------------
    def side_of(self, z):
        return 0 if z < NET_Z else 1

    def hold_ball(self):
        """A bola na mão de quem saca."""
        b, p = self.ball, (self.you if self.server == 0 else self.cpu)
        b.live = False
        b.x = p.x - 6 * U if self.server == 0 else p.x + 6 * U
        b.z = HIT_Z if self.server == 0 else TABLE_Z - HIT_Z
        b.h = 10 * U
        b.vx = b.vz = b.vh = 0
        b.spin = 0

    def move_ball(self):
        b = self.ball
        if not b.live and self.state != 'toss':
            return
        oz = b.z
        b.x += b.vx
        b.z += b.vz
        b.h += b.vh
        b.vh -= b.gravity()
        # a rede: cruzou o plano da rede abaixo da fita
        if (oz < NET_Z) != (b.z < NET_Z) and b.h < NET_H and abs(b.x) <= NET_HALF_W:
            b.z = oz
            b.vz = -((b.vz * NET_BACK) >> 8)
            b.vx = 0
            self.events.append('net')
        if self.state == 'toss':
            if b.h < 2 * U:                   # deixou a bola cair: saca de novo
                self.state = 'serve'
                self.hold_ball()
            return
        if b.h <= 0 and b.vh < 0:
            if b.over_table() and b.h > -6 * U:
                b.h = -b.h
                b.vh = -((b.vh * BOUNCE_VY) >> 8)
                k = BOUNCE_VZ[b.spin]
                b.vz = (b.vz * k) >> 8 if b.vz >= 0 else -((-b.vz * k) >> 8)
                b.vx = (b.vx * 240) >> 8 if b.vx >= 0 else -((-b.vx * 240) >> 8)
                self.events.append('bounce')
                self.bounced(self.side_of(b.z))
            elif b.h <= FLOOR_H:
                self.floor()
        # passou de quem devia rebater
        if self.state == 'rally' and (b.z < -60 * U or b.z > TABLE_Z + 60 * U):
            self.floor()

    def bounced(self, side):
        """Um pingo no lado side (0 = você). As regras do pingo."""
        hitter = self.last_hit
        recv = 1 - hitter
        if not self.serve_own:                # saque: primeiro no lado de quem sacou
            if side == hitter:
                self.serve_own = True
                return
            return self.point(recv, 'saque sem pingar do seu lado')
        if side == hitter:
            return self.point(recv, 'pingou do lado de quem bateu')
        self.bounces += 1
        if self.bounces >= 2:
            return self.point(hitter, 'dois pingos')

    def floor(self):
        """A bola caiu no chão (ou passou do jogador)."""
        hitter = self.last_hit
        if self.bounces == 0:
            self.point(1 - hitter, 'fora')
        else:
            self.point(hitter, 'não rebateu')

    # --- os golpes ------------------------------------------------------------------------------
    def can_hit(self, who):
        b, p = self.ball, (self.you if who == 0 else self.cpu)
        if not b.live or self.last_hit == who or self.bounces != 1:
            return False
        if not -6 * U <= b.h <= 40 * U:
            return False
        if who == 1:
            z = TABLE_Z - b.z
            return HIT_WIN_NEAR <= z <= HIT_WIN_FAR and abs(b.x - p.x) <= REACH
        near, far, _, extra = YOU_LEVELS[self.level][:4]
        return near <= b.z <= far and abs(b.x - self.racket_x()) <= RACKET_R + extra

    def racket_x(self):
        """O centro da sua raquete (x)."""
        p = self.you
        return p.x + p.side * RACKET_OFF

    def hint(self):
        """A dica: a bola pode ser rebatida agora, ou vai poder dentro de poucos quadros (os
        mesmos em que um golpe adiantado ainda pega) e a raquete está alinhada com ela."""
        if self.can_hit(0):
            return True
        b = self.ball
        if not b.live or self.last_hit != 1 or self.bounces != 1 or b.vz >= 0:
            return False
        near, far, _, extra, lead, _ = YOU_LEVELS[self.level]
        if b.z <= far:
            return False
        t = (b.z - far + (-b.vz) - 1) // (-b.vz)          # quadros até entrar na janela
        if t > lead:
            return False
        return abs(b.x + b.vx * t - self.racket_x()) <= RACKET_R + extra

    def shoot(self, who, kind, aim_x, quality):
        """Bate na bola: calcula a velocidade para ela pingar no ponto escolhido do outro lado em
        T quadros. quality 0 (perfeita) a 3 (atrasada/adiantada): pinga mais perto da rede."""
        b = self.ball
        t, depth, spin = SHOTS[kind]
        depth -= quality * 4 * U
        tz = NET_Z + depth if who == 0 else NET_Z - depth
        b.spin = spin
        g = b.gravity()
        b.vz = div(tz - b.z, t)
        b.vx = div(aim_x - b.x, t)
        b.vh = div(-b.h, t) + (g * (t - 1) >> 1)
        b.live = True
        self.last_hit = who
        self.bounces = 0
        self.events.append('hit')
        self.cpu_plan(who)

    def serve_hit(self, who, aim_x):
        """O saque: pinga do lado de quem saca (z 35, em 14 quadros) e segue para o outro lado
        (pinga lá entre 95 e 120 para qualquer altura de batida do lançamento)."""
        b = self.ball
        t = 14
        tz = 35 * U if who == 0 else TABLE_Z - 35 * U
        b.spin = 0
        b.vz = div(tz - b.z, t)
        b.vx = div(((aim_x - b.x) * 3) >> 3, t)
        b.vh = div(-b.h, t) + (GRAVITY * (t - 1) >> 1)
        b.live = True
        self.last_hit = who
        self.bounces = 0
        self.serve_own = False
        self.state = 'rally'
        self.events.append('hit')
        self.cpu_plan(who)

    def pose_for(self, p):
        if p is self.you:
            return 'direita' if p.side > 0 else 'esquerda'
        return 'direita' if self.ball.x >= p.x else 'esquerda'

    def you_side(self):
        """A raquete vai para o lado em que a bola vem (só com o jogador)."""
        p, b = self.you, self.ball
        if p.swing or self.state != 'rally' or self.last_hit != 1:
            return
        p.side = 1 if b.x >= p.x else -1
        p.pose = 'pronto' if p.side > 0 else 'pronto_e'

    # --- você -----------------------------------------------------------------------------------
    def you_step(self, keys):
        p, b = self.you, self.ball
        space = 'space' in keys and not self.prev_space
        self.prev_space = 'space' in keys
        d = ('right' in keys) - ('left' in keys)
        if self.state not in ('serve', 'rally'):
            d = 0
        start, top, acc = MOVES[self.move]
        if d == 0:
            p.vel = 0
        elif d != p.dir:
            p.vel = start
        else:
            p.vel = min(top, p.vel + acc)
        p.dir = d
        p.x = max(PLAYER_MIN, min(PLAYER_MAX, p.x + d * p.vel))
        if p.swing:
            p.swing -= 1
            if not p.swing:
                p.pose = 'pronto' if p.side > 0 else 'pronto_e'
        self.you_side()
        if self.state == 'serve' and self.server == 0:
            self.hold_ball()
            if space and self.timer == 0:     # lança a bola
                self.state = 'toss'
                b.vh = TOSS_VH
                p.pose = 'saque'
            return
        if self.state == 'toss' and self.server == 0:
            if space and b.vh < 0 and 6 * U <= b.h <= 26 * U:
                aim = -AIM_X if 'left' in keys else AIM_X if 'right' in keys else 0
                self.serve_hit(0, aim)
                p.side = 1
                p.pose, p.swing = 'direita', SWING
            return
        if space and not p.swing:
            # o golpe: pega a bola agora ou nos próximos quadros (apertar um pouco antes vale)
            _, _, recover, _, contact, _ = YOU_LEVELS[self.level]
            p.pose = self.pose_for(p)
            p.contact = contact
            p.swing = contact + recover
        if p.contact:
            p.contact -= 1
            if self.can_hit(0):
                kind = 'smash' if 'up' in keys and b.h > 18 * U else 'chop' if 'down' in keys else 'normal'
                aim = -AIM_X if 'left' in keys else AIM_X if 'right' in keys else (b.x >> 1)
                quality = min(3, abs(b.z - HIT_Z) >> 10)       # 4 unidades por degrau
                p.pose = self.pose_for(p)
                self.shoot(0, kind, aim, quality)
                p.swing, p.contact = SWING, 0

    # --- o computador ---------------------------------------------------------------------------
    def predict_x(self, who):
        """Onde a bola vai estar (x) quando chegar ao ponto de batida de who, simulando o voo
        (como o 6502 vai fazer, uma vez por batida). None se ela não chegar lá em jogo."""
        b = self.ball
        x, z, h, vx, vz, vh, spin = b.x, b.z, b.h, b.vx, b.vz, b.vh, b.spin
        g = GRAVITY + SPIN_G * spin
        target = HIT_Z if who == 0 else TABLE_Z - HIT_Z
        bounces = 0
        for _ in range(200):
            x += vx; z += vz; h += vh; vh -= g
            if h <= 0 and vh < 0:
                if not (0 <= z <= TABLE_Z and -HALF_W <= x <= HALF_W):
                    return None
                h = -h
                vh = -((vh * BOUNCE_VY) >> 8)
                k = BOUNCE_VZ[spin]
                vz = (vz * k) >> 8 if vz >= 0 else -((-vz * k) >> 8)
                vx = (vx * 240) >> 8 if vx >= 0 else -((-vx * 240) >> 8)
                bounces += 1
            if (who == 1 and z >= target) or (who == 0 and z <= target):
                return x if bounces else None
        return None

    def cpu_plan(self, hitter):
        """Depois de cada batida: quem vai receber decide para onde andar."""
        recv = 1 - hitter
        p = self.cpu if recv == 1 else self.you
        if recv == 0 and not self.auto:
            return
        speed, err, _, _ = LEVELS[self.level]
        x = self.predict_x(recv)
        if x is None:
            p.target = 0
            return
        e = ((self.rnd.next() - 128) * err) >> 7
        # o corpo fica de lado para a bola cair na raquete (direita do corpo)
        p.target = x - 6 * U + e if recv == 0 else x + 6 * U + e

    def ai_step(self, who):
        p, b = (self.cpu, self.ball) if who == 1 else (self.you, self.ball)
        speed, err, miss, smash = LEVELS[self.level]
        if p.swing:
            p.swing -= 1
            if not p.swing:
                p.pose = 'pronto'
        if self.state == 'serve' and self.server == who:
            self.hold_ball()
            if self.timer == 0:
                self.state = 'toss'
                b.vh = TOSS_VH
                p.pose = 'saque'
            return
        if self.state == 'toss' and self.server == who:
            if b.vh < 0 and b.h <= 14 * U:
                aim = ((self.rnd.next() - 128) * 24 * U) >> 7
                self.serve_hit(who, aim)
                p.pose, p.swing = 'direita', SWING
            return
        if self.state != 'rally':
            return
        d = p.target - p.x
        p.x += max(-speed, min(speed, d))
        z = b.z if who == 0 else TABLE_Z - b.z
        if self.can_hit(who) and not p.swing and z <= HIT_Z + 2 * U:
            if self.rnd.next() < miss:
                p.swing = SWING + 30          # errou: perde a vez
                p.pose = self.pose_for(p)
                return
            kind = 'smash' if b.h > 22 * U and self.rnd.next() < smash else \
                'chop' if self.rnd.next() < 40 else 'normal'
            # mira longe do adversário
            opp = self.you if who == 1 else self.cpu
            aim = -AIM_X if opp.x > 0 else AIM_X
            if self.rnd.next() < 100:
                aim = ((self.rnd.next() - 128) * AIM_X) >> 7
            quality = self.rnd.next() & 1 if self.level > 1 else self.rnd.next() & 3
            p.pose = self.pose_for(p)
            self.shoot(who, kind, aim, quality)
            p.swing = SWING

    # --- o placar -------------------------------------------------------------------------------
    def point(self, winner, why):
        if self.state != 'rally':
            return
        self.score[winner] += 1
        self.points[winner] += 1
        self.reason = why
        self.stats[why] = self.stats.get(why, 0) + 1
        self.state = 'point'
        self.timer = 90
        self.events.append('point')
        self.ball.live = False
        a, c = self.score
        self.serves += 1
        if self.serves >= 2 or (a >= 10 and c >= 10):
            self.serves = 0
            self.server ^= 1
        if (a >= 11 or c >= 11) and abs(a - c) >= 2:
            w = 0 if a > c else 1
            self.sets[w] += 1
            self.score = [0, 0]
            self.events.append('set')
            if self.sets[w] == 2:
                self.state = 'over'

    def step(self, keys=frozenset()):
        self.events = []
        if self.timer:
            self.timer -= 1
        if self.state == 'point':
            if self.timer == 0:
                self.state = 'serve'
                self.timer = 30
                self.you.pose = self.cpu.pose = 'pronto'
                self.hold_ball()
            return
        if self.state == 'over':
            return
        if self.auto:
            self.ai_step(0)
            self.you_side()
        else:
            self.you_step(keys)
        self.ai_step(1)
        self.move_ball()


def main():
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60 * 60 * 10
    for level in range(1, 6):
        g = Game(level=level, auto=True)
        rallies, hits = [], 0
        for _ in range(n):
            g.step()
            if 'hit' in g.events:
                hits += 1
            if 'point' in g.events:
                rallies.append(hits)
                hits = 0
            if g.state == 'over':
                g.__init__(level=level, auto=True, seed=g.rnd.s)
        print('nível %d: %d pontos, %.1f batidas por ponto, maior %d' % (
            level, len(rallies), sum(rallies) / max(1, len(rallies)), max(rallies or [0])))
        print('   ', ', '.join('%s %d' % kv for kv in sorted(g.stats.items(), key=lambda kv: -kv[1])))


if __name__ == '__main__':
    main()
