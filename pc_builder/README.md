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
| `build_scene.py` | Cena de montagem: travas, slots, peças arrastáveis (CPU, Cooler, RAM, GPU, SSD, HD, PSU), o manual de bipes, a lojinha e o botão de ligar. |
| `entities.py` | Classes `Latch`, `Slot` e `Part` usadas pela cena de montagem. |
| `sprites.py` | "Pixel art" procedural: mesa de fundo e as baias de HD/SSD/Fonte. |
| `pc_sprites.py` | Carregador da arte 3D renderizada em `assets/frames/` (`SpriteLibrary`): devolve o quadro mais próximo pra um dado giro (yaw) e inclinação (pitch). |
| `constants.py` | Tamanho da janela, FPS, escala da pixel art procedural. |

## Assets

`assets/frames/` tem a arte 3D renderizada (marca fictícia "GAMING MASTER",
sem logos reais) de cada peça — placa-mãe, processador, cooler, memória
RAM, placa de vídeo, SSD, HD e fonte — em 112 ângulos cada (16 giros ×
7 inclinações) mais `sprites.json`, com a escala real (px por mm) de cada
peça e, na placa-mãe, os retângulos de encaixe (soquete da CPU, slots de
RAM, PCIe x16) na vista de cima. `build_scene.py` usa essas coordenadas
reais pra posicionar os encaixes, e a proporção real (mm) entre peça e
placa pra escalar cada uma — com um pequeno ajuste manual só no cooler e na
GPU (fisicamente maiores que a própria placa vista de cima, o que cobriria
os outros encaixes sem um gabinete por trás pra dar contexto).

A mesa de fundo e as baias de HD/SSD/Fonte continuam como pixel art
procedural em `sprites.py` — nenhuma das três fica na placa-mãe (o SSD é
SATA, igual o HD, não M.2; as três vão direto no gabinete, que ainda não
existe no jogo).

As travas (latch) do CPU e da RAM não têm sprite próprio: o clipe/alavanca
real já está desenhado na placa, e o jogo só sobrepõe uma luz indicando
aberta/fechada bem em cima dele — no canto do soquete pra CPU, e um clipe em
cada PONTA do slot pra RAM (as duas precisam estar abertas, igual numa placa
de verdade).

## Peça com defeito

Toda partida (incluindo ao reiniciar com `R`) sorteia uma peça "com defeito
de fábrica", sem aviso nenhum na tela. Se você apertar **LIGAR PC** com tudo
montado mas essa peça ainda não foi trocada, o PC não liga — mostra um
padrão de bipes (curto/longo) perto do botão, só isso. O jogador precisa:

1. Abrir o **MANUAL (M)**, que lista o padrão de bipes de cada peça.
2. Comparar com o padrão que apareceu e descobrir qual peça é a culpada.
3. Abrir a **GM MARKET** (lojinha fictícia, nome e marca próprios do jogo)
   e comprar a peça certa — comprar a errada não faz mal, só não resolve.
4. Apertar **LIGAR PC** de novo.

## Controles

- Clique numa peça da bandeja pra pegar, arraste até o encaixe certo e
  solte.
- `Q` / `E` ou roda do mouse giram a peça (precisa estar alinhada com o
  encaixe pra aceitar — ex.: a RAM entra girada 90° em relação à bandeja).
- CPU e RAM têm trava: clique nela pra abrir antes de encaixar a peça (a
  RAM tem uma trava em cada ponta do slot — as duas precisam estar abertas).
- O Cooler só encaixa depois da CPU já instalada.
- Com tudo montado, clique em **LIGAR PC**. Se não ligar, aperte **MANUAL**
  (ou `M`) pra ver os padrões de bipe e **GM MARKET** pra comprar a peça
  certa.
- Com tudo certo, os componentes acendem e o cooler passa a girar.
- `R` reinicia a montagem atual (sorteia uma nova peça com defeito).
- `ESC` fecha o manual/a loja se algum estiver aberto; senão, volta ao menu
  (durante o jogo) ou sai (no menu).

## Roteiro

Itens futuros do pacote de sprites já prontos pra entrar (gabinete,
ventoinha, monitor, teclado, mouse, headset).
