# PC Builder (Pygame)

Versão em Python/Pygame do jogo de montagem de computador (porte da
versão Unity, reaproveitando a lógica do prototype em `prototype/pc_test.py`).

## Rodar

```bash
pip install -r requirements.txt
python3 main.py
```

## Estrutura

| Arquivo | Função |
|---|---|
| `main.py` | Ponto de entrada: cria a janela e alterna entre as cenas (menu ↔ montagem). |
| `menu_scene.py` | Tela de início: título, botões "Novo Jogo" e "Sair". |
| `build_scene.py` | Cena de montagem: travas, slots, peças arrastáveis (CPU, Cooler, RAM, GPU, SSD, HD, PSU), cabos da fonte e o botão de ligar. |
| `entities.py` | Classes `Latch`, `Slot`, `Part` e `Cable` usadas pela cena de montagem. |
| `sprites.py` | "Pixel art" procedural: mesa de fundo e as baias de HD/Fonte. |
| `pc_sprites.py` | Carregador da arte 3D renderizada em `assets/frames/` (`SpriteLibrary`): devolve o quadro mais próximo pra um dado giro (yaw) e inclinação (pitch). |
| `constants.py` | Tamanho da janela, FPS, escala da pixel art procedural. |

## Assets

`assets/frames/` tem a arte 3D renderizada (marca fictícia "GAMING MASTER",
sem logos reais) de cada peça — placa-mãe, processador, cooler, memória
RAM, placa de vídeo, SSD, HD e fonte — em 112 ângulos cada (16 giros ×
7 inclinações) mais `sprites.json`, com a escala real (px por mm) de cada
peça e, na placa-mãe, os retângulos de encaixe (soquete da CPU, slots de
RAM, PCIe x16, M.2) na vista de cima. `build_scene.py` usa essas
coordenadas reais pra posicionar os encaixes, e a proporção real (mm) entre
peça e placa pra escalar cada uma — com um pequeno ajuste manual só no
cooler e na GPU (fisicamente maiores que a própria placa vista de cima, o
que cobriria os outros encaixes sem um gabinete por trás pra dar contexto).

A mesa de fundo e as baias de HD/Fonte continuam como pixel art
procedural em `sprites.py`, já que essas duas peças não ficam na
placa-mãe (vão direto no gabinete, que ainda não existe no jogo).

As travas (latch) do CPU e da RAM não têm sprite próprio: o clipe/alavanca
real já está desenhado na placa, e o jogo só sobrepõe uma luz indicando
aberta/fechada bem em cima dele — no canto do soquete pra CPU, e um clipe em
cada PONTA do slot pra RAM (as duas precisam estar abertas, igual numa placa
de verdade). Os cabos de energia (24 pinos, 8 pinos da CPU, SATA do HD)
também não vêm da arte: são desenhados na hora (plugue + fio) em
`build_scene.py`, ligando a baia da fonte aos pontos de encaixe reais do
`sprites.json` (ou, no caso do SATA, direto no HD).

## Controles

- Clique numa peça da bandeja pra pegar, arraste até o encaixe certo e
  solte.
- `Q` / `E` ou roda do mouse giram a peça (precisa estar alinhada com o
  encaixe pra aceitar — ex.: a RAM entra girada 90° em relação à bandeja).
- CPU e RAM têm trava: clique nela pra abrir antes de encaixar a peça (a
  RAM tem uma trava em cada ponta do slot — as duas precisam estar abertas).
- O Cooler só encaixa depois da CPU já instalada.
- Depois de montar tudo, arraste os 3 cabos da fonte (24 pinos, 8 pinos da
  CPU, SATA do HD) até o ponto de encaixe certo.
- Com tudo montado e os cabos ligados, clique em **LIGAR PC**: os
  componentes acendem e o cooler passa a girar. Falta algo? O botão avisa o
  que ainda precisa.
- `R` reinicia a montagem atual.
- `ESC` volta ao menu (durante o jogo) ou sai (no menu).

## Roteiro

Itens futuros do pacote de sprites já prontos pra entrar (gabinete,
ventoinha, monitor, teclado, mouse, headset).
