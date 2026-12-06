# Tênis de mesa para o TK2000

Um jogo de tênis de mesa original para o TK2000 (64K), feito do zero: o desenho, os jogadores, os
sons e a tela de título são criados aqui, escolhidos pelo dono do projeto entre opções A/B/C.
Projeto pessoal, repositório privado.

**Referências** (fora deste repositório):
- `~/code/tk2000/ref-pingpong-py`: uma versão em Python de um tênis de mesa de MSX. Serve só para
  entender a mecânica geral do gênero: a bola tem profundidade, lado e altura e é projetada na
  tela; a raquete acompanha a bola; saque, troca de bola, cortada. Nada dela (imagens, sons,
  tabelas, desenho da tela, código) entra neste jogo.
- `~/code/tk2000/tennis-tk2000`: o porte do Tennis, do mesmo dono. Dele reaproveitamos a parte de
  máquina (ver abaixo); a lógica do jogo dele é da Activision e fica de fora.

## O que se reaproveita do porte do Tennis

| Peça | De onde | Para quê |
|---|---|---|
| Desenho em duas páginas | `src/main.s` | apaga a página de trás com uma cópia da mesa, desenha bola, sombra e jogadores, troca de página: sem tremer |
| Imagens pré-deslocadas | `src/shift.s` | os jogadores em cada uma das 7 posições do byte, geradas ao ligar (fita mais curta) |
| Placar | `src/score.s` | dígitos redesenhados só quando mudam |
| Ritmo | `src/main.s` | conta o tempo de lógica e de desenho contra 60 tiques por segundo: adiantado espera, atrasado pula quadros |
| Som | `src/sound.s` | batidas (pingo na mesa, raquete) dentro do quadro e bipes de ponto |
| Tela de início | `src/start.s`, `tools/mkstart.py` | escolha de nível e de jogadores |
| Entrega | `tools/mkct2.py`, `tools/mkdsk.py`, `src/boot.s`, `tools/ct2wav.py` | fita, disco e WAV |
| Teste sem janela | `tools/harness/run.cpp` | roda o jogo no emulador, aperta teclas, tira capturas |

## Plano

Cada etapa é construída, testada no emulador sem janela e mostrada (capturas, WAVs, fitas) antes
da próxima. As escolhas de aparência e som são sempre apresentadas como opções A/B/C.

- [x] **0. Projeto**: pastas, ferramentas (cc65, py65, Pillow, o executor sem janela), git.
- [x] **1. A vista**: **C**, escolhida em 05/12/2026. (a escolha mais importante, define o resto). Maquetes no tamanho e nas cores
  reais do TK2000 (280×192, 6 cores, limite a cada 7 pixels), `tools/maquete.py` ->
  `build/vistas.png` (o jogo de MSX usa uma vista do tipo C):
  - A: **de lado**: a mesa vista de lado, um jogador em cada ponta; a bola só tem distância e
    altura. A mais simples e a mais legível; sem o efeito de profundidade.
  - B: **de cima, inclinada** (como o Tennis do TK2000): mesa em pé na tela, um jogador em cima e
    outro embaixo, a bola com sombra mostrando a altura. Reaproveita mais do Tennis.
  - C: **por trás do jogador, em perspectiva**: a mesa afunila para o fundo, o adversário menor
    lá atrás. A mais bonita e a mais cara (contas de perspectiva por tabela).
- [ ] **2. A aparência**. Jogadores: **A** (corpo inteiro, cheio), escolhido em 06/12/2026;
  quantos quadros de animação e o placar ficam para depois da etapa 4 (dependem da memória e do
  tempo de desenho medidos). Cores: **B** (mesa azul, chão preto; você de branco com raquete verde,
  o computador de vermelho com raquete ciano), escolhida em 06/12/2026. Jogadores:
  `tools/jogadores.py` -> `build/jogadores.png`. (`tools/cores.py` -> `build/cores.png`; regra do
  TK2000: linha branca sobre cor só com 2 pixels, alinhada aos pares, senão some ou franja): cores da mesa, da rede, do chão e dos jogadores; o desenho dos jogadores
  (e quantos quadros de animação: parado, golpe de direita, de esquerda, saque); o placar. Opções
  A/B/C para cada uma.
- [ ] **3. A física em Python** (`tools/modelo.py`; jogável: `tools/prototipo.py`; um jogador de
  teste que joga como uma pessoa, só com as teclas, com reação e erro: `tools/robo.py`, que mede
  quantos pontos ele ganha em cada nível). Decidido com o dono (06/12/2026): a batida é pela
  raquete (que troca de lado sozinha); 5 níveis; a dica (anel na bola, Ctrl+N) ligada nos níveis
  1 e 2 e aparecendo um pouco antes da hora; apertar um pouco antes vale (o golpe ainda pega a
  bola por alguns quadros); o andar acelera; joystick no protótipo. Sem o modo só-raquete. um modelo do jogo com a mesma aritmética inteira que o 6502 vai
  usar (8 e 16 bits): gravidade, pingo na mesa, rede, golpe (o momento da batida decide o ângulo;
  cortada e bola com efeito), fora. Jogável no PC para acertar a sensação antes de ir para o
  TK2000. É a referência da etapa 5.
- [ ] **4. O motor de desenho no TK2000**: mesa de fundo, bola, sombra e dois jogadores andando,
  com troca de página, a 30 ou 60 quadros por segundo. Medido em ciclos por quadro.
- [ ] **5. A lógica no TK2000**: a física e as regras traduzidas para 6502 e comparadas quadro a
  quadro com o modelo em Python, no py65, com as mesmas teclas (0 diferenças).
- [ ] **6. O adversário do computador** (o único adversário): prevê onde a bola vai, anda até lá e escolhe o golpe;
  níveis pelo tempo de reação e pelo erro.
- [ ] **7. Regras e placar**: 11 pontos com 2 de vantagem, saque trocando a cada 2 pontos (a cada
  1 no 10-10), melhor de 3 ou de 5 sets (escolha), troca de lado.
- [ ] **8. Som**: pingo na mesa, raquete, rede, ponto, fim de set; talvez uma música curta no
  título. Cada som como WAV de opções A/B/C.
- [ ] **9. Título e menus**: nível, demonstração quando ninguém joga.
- [ ] **10. Entrega**: fita que se inicia sozinha, WAV para o TK2000 de verdade, disco com boot
  próprio, `dist/` com instruções.

## Controles (proposta, a confirmar na etapa 2)

Um jogador contra o computador (decidido em 05/12/2026: sem modo de dois jogadores).

| Ação | Tecla |
|---|---|
| Andar | ← → |
| Golpe | ESPAÇO |
| Cortada / efeito | ↑ / ↓ junto com o golpe |

## Riscos

- **Teclas fantasma no TK2000 de verdade**: numa matriz sem diodos, três teclas apertadas podem
  fazer aparecer uma quarta. Com um jogador são no máximo três (seta, seta, espaço), em linhas
  diferentes da mesma coluna, o que não forma retângulo; ainda assim, testar no aparelho.
- **Velocidade**: a vista C precisa de perspectiva (multiplicações por tabela) e de jogadores de
  tamanhos diferentes; o Tennis gasta cerca de 15.300 ciclos por quadro, e um tênis de mesa tem a
  bola mais rápida, então 60 quadros por segundo podem não caber em C.
- **Cores**: no TK2000 cada grupo de 7 pixels só tem as cores de uma paleta; a bola branca sobre a
  mesa verde ou azul funciona, mas a bola cruzando a rede ou um jogador de outra paleta pode borrar
  a cor. As maquetes da etapa 1 usam as regras de cor do emulador para mostrar isso antes.
- **Memória**: não é problema (o jogo deve caber em menos de 16 KB).

## Escolhas que o dono do projeto vai fazer

A vista (etapa 1); cores da mesa, chão, rede e jogadores; o desenho dos jogadores; as teclas; as
regras (sets de 3 ou 5); o som de cada evento; a tela de título; os níveis.
