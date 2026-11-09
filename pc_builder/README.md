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
| `build_scene.py` | Cena de montagem: travas, slots e peças arrastáveis (CPU, RAM, SSD, HD, PSU). |
| `entities.py` | Classes `Latch`, `Slot` e `Part` usadas pela cena de montagem. |
| `menu_scene.py` | Tela de início: título, botões "Novo Jogo" e "Sair". |
| `build_scene.py` | Cena de montagem: travas, slots e peças arrastáveis (CPU, RAM, SSD, HD, PSU). |
| `entities.py` | Classes `Latch`, `Slot` e `Part` usadas pela cena de montagem. |
| `sprites.py` | Geração da "pixel art" (mesa, soquetes, travas, SSD) + carregamento da arte pronta em `assets/`. |
| `constants.py` | Tamanho da janela, FPS, escala dos sprites. |

## Assets

`assets/board.png`, `cpu_piece.png`, `ram_piece.png`, `hdd_piece.png` e
`psu_piece.png` vêm de imagens de referência "GAMING MASTER" fornecidas
pelo usuário (fundo removido, recortado e redimensionado). **O board.png
tem o logotipo real da ASUS impresso na própria arte** — mantido a pedido
do usuário; vale reavaliar se o jogo for publicado/distribuído algum dia.
SSD e os encaixes (soquetes/bays) continuam como pixel art procedural em
`sprites.py`, já que não havia referência equivalente pra eles.
## Controles

- Arraste as peças da bandeja até o encaixe certo.
- CPU e RAM têm trava: clique nela pra abrir antes de encaixar a peça.
- `R` reinicia a montagem atual.
- `ESC` volta ao menu (durante o jogo) ou sai (no menu).
