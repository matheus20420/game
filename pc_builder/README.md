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
| `main.py` | Ponto de entrada: cria a janela e alterna entre as cenas (menu ↔ montagem, em modo conserto ou empresa). |
| `menu_scene.py` | Tela de início: título, botões "Modo Conserto", "Modo Empresa" e "Sair". |
| `build_scene.py` | Cena de montagem: travas, slots, peças arrastáveis (CPU, Cooler, RAM, GPU, SSD, SSD M.2, HD, Fonte), o modelo de placa-mãe/soquete, o manual de bipes, a lojinha (com sistema operacional), o botão de ligar/benchmark e, no modo empresa, anunciar/vender. |
| `entities.py` | Classes `Latch`, `Slot` e `Part` usadas pela cena de montagem. |
| `sprites.py` | "Pixel art" procedural: mesa de fundo e as baias de HD/SSD/Fonte. |
| `pc_sprites.py` | Carregador da arte 3D renderizada em `assets/frames/` (`SpriteLibrary`): devolve o quadro mais próximo pra um dado giro (yaw) e inclinação (pitch). |
| `constants.py` | Tamanho da janela, FPS, escala da pixel art procedural. |

## Assets

`assets/frames/` tem a arte 3D renderizada (marca fictícia "GAMING MASTER",
sem logos reais) de cada peça — placa-mãe (3 modelos, um por soquete),
processador, cooler (comum e "box"), memória RAM (comum e "básica"), placa
de vídeo (comum e "básica"), SSD (SATA e M.2), HD e fonte (comum e
"básica") — em 112 ângulos cada
(16 giros × 7 inclinações) mais `sprites.json`, com a escala real (px por
mm) de cada peça e, na placa-mãe, os retângulos de encaixe (soquete da CPU,
slots de RAM, PCIe x16, M.2) na vista de cima. `build_scene.py` usa essas
coordenadas reais pra posicionar os encaixes, e a proporção real (mm) entre
peça e placa pra escalar cada uma — com um pequeno ajuste manual só no
cooler torre, na GPU "comum" e no SSD (fisicamente maiores/menores que a
própria placa vista de cima, o que cobriria os outros encaixes sem um
gabinete por trás pra dar contexto). As versões "básicas" de RAM/GPU/fonte
e o cooler "box" não precisaram de ajuste.

A mesa de fundo e as baias de HD/SSD/Fonte continuam como pixel art
procedural em `sprites.py` — nenhuma das três fica na placa-mãe (o SSD
comum é SATA, igual o HD; o SSD M.2, esse sim, fica direto na placa, no
slot M.2 — as outras três vão pro gabinete, que ainda não existe no jogo).

As travas (latch) do CPU e da RAM não têm sprite próprio: o clipe/alavanca
real já está desenhado na placa, e o jogo só sobrepõe uma luz indicando
aberta/fechada bem em cima dele — no canto do soquete pra CPU, e um clipe em
cada PONTA do slot pra RAM (as duas precisam estar abertas, igual numa placa
de verdade).

## Peça com defeito, história e dinheiro

O PC do cliente **já chega montado**: toda partida (incluindo ao reiniciar
com `R`) começa com as 7 peças instaladas e travadas, prontas — é um
"serviço" novo de conserto, não uma montagem do zero. O jogo sorteia uma
peça "com defeito de fábrica" (sem aviso nenhum na tela), uma historinha
curta contando o que o cliente tava fazendo quando o PC quebrou, e reseta a
carteira do jogador pro valor inicial (R$ 250,00). Essa tela aparece antes
de mexer em qualquer coisa; clique em qualquer lugar pra fechar.

Se você apertar **LIGAR PC** (o que já pode fazer de cara) e a peça com
defeito ainda estiver no lugar, o PC não liga — mostra um padrão de bipes
(curto/longo) perto do botão, só isso. O jogador precisa:

1. Abrir o **MANUAL (M)**, que lista o padrão de bipes de cada categoria
   (incluindo a placa-mãe).
2. Comparar com o padrão que apareceu e descobrir qual categoria é a culpada.
3. Abrir a **GM MARKET** (lojinha fictícia, nome e marca próprios do jogo) —
   uma aba por categoria (Placa, CPU, Cooler, RAM, GPU, SSD, SSD M.2, HD,
   Fonte) — e comprar o modelo certo. Qualquer compra desconta da carteira
   (mesmo de uma categoria que não é a culpada, que não resolve nada) — sem
   saldo, a compra é recusada. Comprar a peça certa já tira a velha do
   encaixe e entrega a nova numa pontinha vazia da mesa (a placa-mãe é a
   exceção: trocar ela é instantâneo, veja abaixo).
4. Encaixar a peça nova no lugar certo.
5. Apertar **LIGAR PC** de novo. Ligando, o cliente paga a taxa de
   manutenção (R$ 150,00), que entra na carteira.

## Placa-mãe e processadores (3 soquetes)

A placa-mãe agora também é um modelo escolhível, com uma aba própria na
loja — **GM Board C** (Soquete C), **GM Board R** (Soquete R) e **GM
Board T** (Soquete T, estilo HEDT) — cada uma com arte 3D própria (vieram
de um pacote novo com placas-mãe de verdade pra cada soquete, não é mais a
mesma imagem reaproveitada). Trocar a placa é instantâneo (ela não é uma
peça que se arrasta pra um encaixe — ela é a própria bancada): clique em
"Comprar" na aba Placa e ela já troca na hora, reposicionando CPU/RAM/
GPU/M.2 que já estavam instalados (cada placa tem o encaixe num lugar/
proporção um pouco diferente). Se a CPU atual não servir no soquete novo,
ela **sai sozinha do encaixe** (e o Cooler, em cascata).

Os processadores têm 15 modelos fictícios, divididos pelos três soquetes —
inspirados nas linhas reais (Intel Celeron→Xeon, AMD Athlon/Ryzen→
Threadripper), sem usar marca de terceiro:

- **Soquete C**: GM Lite, GM Basic, GM Duo, GM Quad, GM Core 3/5/7/9, GM Pro
  Server.
- **Soquete R**: GM Starter, GM Red 3/5/7/9.
- **Soquete T** (só na GM Board T): GM Titan HEDT, 280W — o mais forte e
  mais caro do jogo.

Uma CPU do soquete errado pra placa atual aparece em vermelho na loja e,
mesmo comprada, não encaixa (o jogo recusa e explica). Cooler, por sua vez,
continua universal — não depende do soquete.

A GM Board T tem 8 slots de RAM e 4 PCIe x16 na arte (visual real de placa
HEDT), mas o jogo só usa 1 de cada, igual nas outras placas — é só
visual, não dá pra instalar mais de uma peça por categoria ainda (veja a
nota sobre múltiplos pentes de RAM no Roteiro).

## Modelos e consumo de energia

RAM, GPU, Cooler, SSD, SSD M.2, HD e Fonte vêm em vários modelos — nomes
fictícios da "GAMING MASTER" numa escala inspirada em linhas reais
(GTX 1030→1080 Ti etc.), sem usar marca de terceiro:

- **RAM**: GM 2/4/8/16GB (2/4GB usam a arte "básica" simples; 8/16GB, a
  premium com dissipador).
- **GPU**: GM GT 30 até GM GTX 80 Ti (9 níveis; os 3 primeiros usam a placa
  de vídeo "básica" sem cooler triplo).
- **Cooler**: GM Cooler Box (básico, a ventoinha de verdade gira) ou GM
  Cooler Tower (torre, maior dissipação — a pá que gira é desenhada à
  parte, já que a torre não mostra ventoinha vista de cima).
- **SSD** (SATA, na baia) e **HD**: GM 128GB até GM 4TB (6 tamanhos cada).
- **SSD M.2**: mesmos 6 tamanhos, mas encaixa direto na placa (slot M.2) —
  é outro encaixe, independente do SSD SATA.
- **Fonte**: GM 250W até GM 1050W (9 capacidades; até 500W usa a fonte
  "básica", com cabos não-modulares à mostra; dali pra cima, a modular).

O PC aceita qualquer combinação de SSD / SSD M.2 / HD, contanto que não
fiquem todos vazios ao mesmo tempo.

Cada peça instalada consome um tanto de watts (a Fonte, ao contrário,
*fornece* — é a capacidade dela que importa). O consumo total atual, a
capacidade da fonte e a placa atual aparecem embaixo, na barra de status.
Se o consumo passar da capacidade ao ligar, **a fonte queima**: ela sai do
encaixe sozinha (quebrada de vez, não dá pra só reencaixar a mesma) e
precisa comprar uma mais forte. Os valores de consumo foram aumentados
(CPU até 350W na linha HEDT, GPU até 280W no topo de linha) pra fonte
queimada ser uma ameaça real em configurações mais fortes, não só uma
curiosidade.

## Sistema operacional e benchmark

A aba **SO** da GM MARKET vende um sistema operacional (GM OS Basic ou GM
OS Pro) — sem ele, o PC liga mas não tem como medir o desempenho. Com um
SO instalado, toda vez que o PC liga com sucesso aparece um **benchmark**:
uma pontuação calculada a partir da CPU, GPU, RAM e se tem algum
armazenamento rápido (SSD/M.2), mais uma lista do que aquele PC é "bom
pra" (uso básico, jogos leves/pesados, streaming, edição de vídeo,
estação de trabalho etc.) — útil tanto pra avaliar o conserto quanto,
no modo empresa, pra saber se vale a pena anunciar mais caro.

## Modo Empresa

Além do **Modo Conserto** (o padrão, descrito acima), o menu tem um
**Modo Empresa**: a bancada nasce vazia e você começa com uma grana
(R$ 600,00) pra comprar peça por peça na GM MARKET, montar um PC do zero,
instalar um sistema operacional e **ANUNCIAR** ele pra venda. Ao anunciar,
escolhe um dos 4 preços sugeridos (a partir de um "preço justo" = custo
das peças + margem) — quanto mais caro em relação ao justo, mais demora
pra vender (ou só aparece com uma proposta bem mais baixa); quanto mais
barato, mais rápido vende. Enquanto está anunciado, pode chegar uma
**proposta** com um valor diferente do anunciado (geralmente mais baixo),
que dá pra aceitar ou recusar — recusando, continua esperando outro
comprador (ou outra proposta) pelo preço anunciado. Ao vender, o dinheiro
cai na carteira e a bancada esvazia pro próximo PC — o progresso (grana)
fica entre uma venda e outra, só reseta com `R`.

## Controles

- Clique numa peça **já instalada** pra tirar ela do encaixe — ela fica
  largada exatamente ali (se algo depende dela, como o Cooler da CPU, sai
  junto). Clique numa peça solta (ou ainda segurando o botão) e arraste até
  um encaixe pra instalar.
- Uma peça solta **nunca volta sozinha** pro lugar de origem: se você
  largar ela fora de um encaixe válido, ela fica exatamente onde foi
  solta — mova à vontade.
- `Q` / `E` ou roda do mouse giram a peça (precisa estar alinhada com o
  encaixe pra aceitar — ex.: a RAM entra girada 90° em relação à posição
  de "vitrine").
- CPU e RAM têm trava: clique nela pra abrir antes de encaixar a peça (a
  RAM tem uma trava em cada ponta do slot — as duas precisam estar abertas).
  Tirar uma peça já reabre a trava dela sozinho.
- O Cooler só encaixa depois da CPU já instalada.
- Clique em **LIGAR PC** a qualquer momento. Se não ligar, aperte **MANUAL**
  (ou `M`) pra ver os padrões de bipe e **GM MARKET** pra comprar a peça
  certa.
- Com tudo certo, os componentes acendem e a ventoinha do cooler passa a
  girar (só a pá, desenhada à parte — a torre do cooler fica parada).
- `R` reinicia (novo serviço: PC remontado do zero, peça com defeito,
  história e carteira novos).
- `ESC` fecha a história/o manual/a loja se algum estiver aberto; senão,
  volta ao menu (durante o jogo) ou sai (no menu).

## Roteiro

Itens de pacotes de sprites já prontos pra entrar, ainda não usados:
monitor, mouse, headset, teclado (comum e branco), placa de wifi, placa de
som (essas duas últimas não têm coordenada de encaixe no `sprites.json` —
só o retângulo "PCIe x1" visual na arte, sem `encaixes_vista_topo_px`
correspondente; precisaria estimar a posição à mão), water cooler (bomba +
radiador — dois sprites separados, com offset entre eles, mais trabalho de
encaixe), gabinete (comum e branco — exigiria redesenhar a cena ao redor de
um case, não só a mesa) e os cabos de força com arte própria (`cabo_24pin`,
`cabo_8pin_cpu`, `cabo_sata` — a mecânica de cabo já existiu e foi removida
por pedido do usuário; dava pra trazer de volta com arte de verdade em vez
da linha desenhada à mão, se um dia fizer sentido).

Ideias maiores, ainda não implementadas (pedidas, mas grandes demais pra
uma passada só):

- **Tipos de serviço**: hoje todo "serviço novo" do Modo Conserto é um
  conserto (PC chega montado com uma peça defeituosa). Variar pra também
  chegar uma montagem do zero (caixa de peças, nada instalado) ou um
  pedido de upgrade específico ("troca só a GPU por uma mais forte") —
  o Modo Empresa já cobre "montagem do zero com venda", mas sem o lado
  conserto/upgrade.
- Múltiplos pentes de RAM simultâneos: os 4 slots de RAM da placa ficam
  bem colados (poucos pixels de distância um do outro); numa peça
  renderizada em escala real, dois pentes instalados ao mesmo tempo
  ficariam quase totalmente sobrepostos. Por isso, por enquanto, só 1 slot
  de RAM — a capacidade dele é que varia entre os modelos.
