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
| `build_scene.py` | Cena de montagem: travas, slots e peças arrastáveis (CPU, Cooler, RAM, GPU, SSD, HD, PSU). |
| `entities.py` | Classes `Latch`, `Slot` e `Part` usadas pela cena de montagem. |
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

A trava (latch) do CPU e da RAM não tem sprite próprio: o clipe/alavanca
real já está desenhado na placa, e o jogo só sobrepõe uma luz indicando
aberta/fechada perto dele.

## Controles

- Clique numa peça da bandeja pra pegar, arraste até o encaixe certo e
  solte.
- `Q` / `E` ou roda do mouse giram a peça (precisa estar alinhada com o
  encaixe pra aceitar — ex.: a RAM entra girada 90° em relação à bandeja).
- CPU e RAM têm trava: clique nela pra abrir antes de encaixar a peça.
- O Cooler só encaixa depois da CPU já instalada.
- `R` reinicia a montagem atual.
- `ESC` volta ao menu (durante o jogo) ou sai (no menu).

## Roteiro

Itens futuros do pacote de sprites já prontos pra entrar (gabinete,
ventoinha, monitor, teclado, mouse, headset) e organização dos cabos.
