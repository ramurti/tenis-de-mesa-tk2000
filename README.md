# Tênis de mesa para o TK2000

Um jogo de tênis de mesa original para o TK2000 (64K), feito do zero: o desenho, os jogadores, os
sons e a tela de título são criados aqui, escolhidos pelo dono do projeto entre opções A/B/C.
Repositório público (todo o código e as imagens são deste projeto).

**Referências** (não estão neste repositório):
- Uma versão em Python de um tênis de mesa de MSX serviu só para entender a mecânica geral do
  gênero: a bola tem profundidade, lado e altura e é projetada na tela; a raquete acompanha a bola;
  saque, troca de bola, cortada. Nada dela (imagens, sons, tabelas, desenho da tela, código) entra
  neste jogo.
- O porte do Tennis para o TK2000, do mesmo autor (privado): dele vem a parte de máquina (ver
  abaixo); a lógica do jogo dele é da Activision e fica de fora.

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

## Como jogar (a primeira versão, 06/12/2026)

`dist/tenis.dsk` (disco: no emulador, Insert disk e `CALL 49408`), `dist/tenis.ct2` (fita: `LOADT`
e Play) ou `dist/tenis.wav` (a fita em áudio para um TK2000 de verdade, 1 min 41 s). Instruções
completas para quem joga: `dist/INSTRUCOES.txt`. Ao ligar, o título aparece e o programa monta as imagens
(~5 s). No título: **1-5** o nível, **D** liga/desliga a dica (o anel na bola; ligada nos níveis 1
e 2), **V** a velocidade do andar (lenta, normal, rápida), **ESPAÇO** joga.

| No jogo | Tecla |
|---|---|
| Andar | ← → (acelera enquanto a seta fica apertada) |
| Golpe | ESPAÇO (apertar um pouco antes vale); no saque: lança, e de novo para bater |
| Mirar | ← ou → junto com o golpe |
| Cortada / bola cortada para trás | ↑ / ↓ junto com o golpe |
| Dica | D |
| Pausa | P |
| Voltar ao título | RETURN |

Com o controle (gamepad) no emulador: a cruz anda e mira, A/B/X/Y são o ESPAÇO.

Regras: sets de 11 com 2 de vantagem, melhor de 3; o saque troca a cada 2 pontos (a cada ponto no
10-10) e precisa pingar primeiro do seu lado.

`make jogo` monta tudo (`build/tenis.dsk`, `build/tenis.ct2`); `make confere` compara a lógica do
TK2000 com o modelo.

## Como o programa funciona

- **A lógica** (`src/logic.s`) é a tradução de `tools/modelo.py`, comando por comando: o mesmo
  estado, a mesma aritmética de 8 e 16 bits, os mesmos números ao acaso. `tools/confere.py` roda os
  dois lado a lado no py65, com as teclas do jogador de teste (`tools/robo.py`), e compara o estado
  inteiro a cada quadro: partidas inteiras nos 5 níveis, 0 diferenças. A profundidade z conta a
  partir da rede (-68 a 69 é a mesa) para caber em 8.8 com sinal.
- **As imagens** (`tools/mkgfx.py`): os jogadores das maquetes (`tools/jogadores.py`) em pares de
  pixels; ao ligar, `src/shift.s` monta 7 cópias de cada uma (uma por posição dentro de 2 bytes),
  com máscara: as suas e as da bola sob a ROM ($C200-$FD09), as do computador em $0400-$1C89.
  `tools/confere_shift.py`: as 98 cópias iguais às do Python. A pose "pronto à esquerda" usa a de
  esquerda (não coube na memória).
- **O desenho** (`src/draw.s`): duas páginas; a cada quadro, decide onde fica cada objeto e só
  apaga (copiando a mesa de $8000) e redesenha os que mudaram nesta página e os que encostam neles.
  Um quadro custa de ~3.000 ciclos (nada se mexe) a ~40.000 (os dois jogadores e a bola mudando).
- **O ritmo** (`src/main.s`): sem timer, o programa soma o custo de tudo o que faz (as tabelas de
  custo de cada cópia vêm de `tools/mkgfx.py`, contadas nas instruções) contra 1/60 s por quadro
  do jogo; adiantado espera, atrasado não desenha. `tools/ritmo.py` mede no py65, com o jogador de
  teste no teclado emulado: 46 a 54 desenhos por segundo. No emulador (que não soma os ciclos de
  cruzamento de página), 59 quadros do jogo por segundo em jogo e 61 parado; num TK2000 de verdade
  o jogo deve rodar ~7% mais lento (a conferir no aparelho).
- **Limites**: o seu jogador anda de -32 a +29 unidades (inteiro na tela), o computador de -50 a 50.

## Plano

Cada etapa é construída, testada no emulador sem janela e mostrada (capturas, WAVs, fitas) antes
da próxima. As escolhas de aparência e som são sempre apresentadas como opções A/B/C.

- [x] **0. Projeto**: pastas, ferramentas (cc65, py65, Pillow, o executor sem janela), git.
- [x] **1. A vista**: **C** (por trás do jogador, em perspectiva), escolhida em 05/12/2026
  (`tools/maquete.py` -> `build/vistas.png`).
- [x] **2. A aparência**: cores **B** (mesa azul, chão preto; você de branco com raquete verde, o
  computador de vermelho com raquete ciano) e jogadores **A** (corpo inteiro, cheio), escolhidos em
  06/12/2026 (`tools/cores.py`, `tools/jogadores.py`). Regra do TK2000: branco sobre cor só em
  pares de pixels alinhados. O desenho final dos jogadores: estilo **A**
  (`tools/arte.py`: formas com 4x mais detalhe reduzidas aos pares, cotovelo, orelhas, gola, aro e
  cabo da raquete, contornos pretos em pares; escolhido em 06/12/2026 entre A limpo, B com contorno
  e C com uniforme colorido, `build/arte.png`). Para caber, as suas imagens e as da bola ocupam
  também o lugar da abertura compactada ($F700, já mostrada quando elas são montadas).
- [x] **3. A física em Python** (`tools/modelo.py`, jogável em `tools/prototipo.py`, com controle;
  `tools/robo.py` mede quantos pontos uma pessoa ganha em cada nível: ~90%, 70%, 55%, 33%, 20%).
  Decidido com o dono (06/12/2026): a batida é pela raquete (que troca de lado sozinha); 5 níveis;
  a dica ligada nos níveis 1 e 2, aparecendo um pouco antes da hora; apertar um pouco antes vale;
  o andar acelera; sem o modo só-raquete.
- [x] **4. O motor de desenho no TK2000**.
- [x] **5. A lógica no TK2000**: 0 diferenças contra o modelo.
- [x] **6. O adversário do computador**: prevê onde a bola vai, anda até lá com erro, às vezes erra
  ou corta; 5 níveis. Não manda bola impossível: se a bola chegaria ao seu ponto de batida
  longe demais para o lado (as curtas e anguladas, sobretudo a cortada para trás), mira mais para o
  meio (antes, 1-4% das bolas boas dele eram impossíveis de alcançar; agora nenhuma em 3780 testes).
- [x] **7. Regras e placar**.
- **A cortada** (08/12/2026): a bola muda de tamanho pela distância (antes era pela linha da
  tela, e uma bola alta perto de você parecia menor); com a dica ligada, um segundo anel mostra que
  a bola está alta o bastante para a cortada (`b.h > 18` unidades); as instruções explicam a
  cortada, e a ↓ passou a ser "bola com efeito para trás". Só o desenho e o texto mudaram: a lógica
  é a mesma.
- **O jogo é justo?** (`tools/justo.py`, 06/12/2026): o jogador de teste jogou 6 partidas por nível;
  para cada bola boa do computador, conferiu se dava para alcançá-la a partir de onde você estava
  quando ele bateu, reagindo em 10 quadros (o tempo de uma pessoa): 100% em todos os níveis (2.937
  bolas). As suas bolas nunca saem sem culpa sua. As que você não rebate: golpe fora de hora ou a
  raquete a 1-3 unidades da bola. O tempo para apertar ESPAÇO (com o golpe adiantado que ainda
  vale): de 11 quadros (183 ms, a cortada no nível 5) a 38 (a bola cortada para trás no nível 1).
  Os pontos que você ganha vêm tanto de bolas que o computador não alcança (a mira conta) quanto
  dos erros sorteados dele.
- [x] **8. Som**: cliques na raquete, no pingo e na rede, bipe a cada ponto; aprovados pelo dono
  como estão (06/12/2026).
- [x] **9. Título e menus**: a tela de abertura (enquanto o jogo prepara as imagens; com "by
  Claude & Ramurti" embaixo à direita, na fonte 5x8 do X11 em `reference/`), o título com nível,
  dica e velocidade, e a demonstração: ~15 s no título sem tecla e o computador joga pelos dois no
  nível 3 (o `auto` do modelo, conferido quadro a quadro), até uma tecla ou ~45 s. A abertura
  compactada vai num segundo arquivo da fita e do disco, na RAM sob a ROM ($F700).
- [ ] **10. Entrega**: disco, fita, WAV (conferido de volta contra a fita: 62 blocos iguais) e
  instruções em `dist/` (`make dist`). Falta: o teste no aparelho.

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
- **Memória**: o programa tem 14K; as imagens pré-deslocadas, 22K (montadas ao ligar).

## Escolhas que o dono do projeto vai fazer

A vista (etapa 1); cores da mesa, chão, rede e jogadores; o desenho dos jogadores; as teclas; as
regras (sets de 3 ou 5); o som de cada evento; a tela de título; os níveis.
