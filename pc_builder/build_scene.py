"""Cena de montagem: o PC do cliente já chega montado (CPU, Cooler, RAM,
GPU, SSD e/ou HD, Fonte, cada um no seu encaixe da placa-mãe ou baia do
gabinete — o HD é opcional, o cliente pode ter vindo só com SSD). Clique
numa peça instalada pra tirar ela (quem depende dela sai junto, tipo o
Cooler da CPU); arraste uma peça solta até um encaixe pra encaixar — ela só
entra alinhada (gire com Q/E ou roda do mouse) e com as travas certas
abertas (CPU e RAM). Uma peça largada fora de um encaixe fica exatamente
onde foi solta, sem voltar sozinha pra lugar nenhum.

Toda partida sorteia uma peça "com defeito de fábrica": quando aperta
LIGAR PC com tudo montado, se a peça com defeito ainda não foi trocada, o PC
não liga — mostra um padrão de bipes (curto/longo) em vez de ligar. O
jogador confere o manual (livro de bipes) pra descobrir qual peça é, compra
uma nova na lojinha e tenta ligar de novo.

RAM, GPU, SSD, HD e Fonte vêm em vários modelos (a lojinha agora tem uma
aba por categoria) — cada um com um consumo (ou, no caso da Fonte, uma
capacidade) diferente. Se o consumo total passar da capacidade da fonte
instalada, ela queima: precisa comprar uma mais forte."""

import datetime
import json
import math
import os
import random

import pygame

from constants import HEIGHT, WIDTH
from entities import Latch, Part, Slot
from pc_sprites import SpriteLibrary
from sprites import build_sprites

FRAMES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "frames")
# Ranking de benchmark: fica salvo em disco (fora do git — ver .gitignore),
# sobrevive entre partidas e até entre os dois modos (conserto e empresa).
HIGHSCORES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscores.json")
MAX_HIGHSCORES = 10

TEXT_COLOR = (230, 230, 230)
MSG_COLOR = (255, 255, 150)
HINT_COLOR = (200, 200, 200)
ACCEPT_TINT = (60, 200, 90, 90)
REJECT_TINT = (200, 60, 60, 90)

POP_DURATION = 0.14
ORIENTATION_TOLERANCE = 5.0  # graus de folga pra aceitar o encaixe
ROTATE_STEP = 22.5  # mesmo passo dos quadros renderizados (16 giros)

# Ajuste artístico sobre a escala "real" (px_por_mm): o cooler e a GPU do
# pacote são peças de verdade enormes perto da placa (um cooler torre cobre
# RAM, uma GPU passa da borda) — sem um gabinete por trás pra dar contexto,
# isso cobre os outros encaixes. Encolhe só o suficiente pra caber na cena.
ART_SCALE_FIX = {
    "cooler": 0.46,
    "placa_de_video": 0.76,
    "ssd": 0.8,
    "ssd_m2": 0.8,
}

BOARD_POS = (50, 40)
BOARD_DISPLAY = 560  # tamanho (px) do quadro da placa-mãe na tela
BAY_POS = (900, 80)
BAY_GAP = 22
# Onde uma peça comprada chega (e onde cada Part "nasce" antes do layout
# instalar tudo): um cantinho vazio da mesa. Só um ponto — as peças sempre
# desenham em escala real (não tem ícone pequeno de bandeja), e uma GPU ou
# Fonte em escala real não cabe numa grade apertada sem invadir o vizinho.
DELIVERY_POS = (700, 690)

FAN_SPIN_SPEED = 480.0  # graus/segundo do desenho da ventoinha (giro suave, não travado em 22.5°)
GLOW_COLOR = (130, 225, 255)

# Cada categoria tem um sprite "padrão", mas algumas (RAM, GPU, Cooler,
# Fonte) agora têm também uma versão "básica" com arte própria — o modelo
# escolhido (CATEGORY_VARIANTS) pode trazer um "lib" próprio que troca o
# sprite usado; sem isso, cai no padrão da categoria (CATEGORY_LIB). Todas
# encaixam no mesmo ângulo dentro da categoria.
CATEGORY_LIB = {
    "PLACA": "placa_mae", "CPU": "processador", "COOLER": "cooler", "RAM": "memoria_ram",
    "GPU": "placa_de_video", "SSD": "ssd", "SSD_M2": "ssd_m2", "HDD": "hd", "PSU": "fonte",
}
CATEGORY_INSTALL_YAW = {
    "CPU": 0.0, "COOLER": 0.0, "RAM": 90.0, "GPU": 0.0,
    "SSD": 0.0, "SSD_M2": 0.0, "HDD": 0.0, "PSU": 0.0,
}
CATEGORY_LABEL = {
    "PLACA": "Placa-mãe", "CPU": "CPU", "COOLER": "Cooler", "RAM": "RAM", "GPU": "GPU",
    "SSD": "SSD", "SSD_M2": "SSD M.2", "HDD": "HD", "PSU": "Fonte", "OS": "Sistema",
}
# Categorias com encaixe físico na bancada (arrastáveis). "PLACA" e "OS" não
# são peças soltas: a placa É a bancada de fundo, e o SO é só software — os
# dois trocam/instalam na hora, sem precisar arrastar nada.
PART_ORDER = ["CPU", "COOLER", "RAM", "GPU", "SSD", "SSD_M2", "HDD", "PSU"]
# Ordem das abas da lojinha (inclui placa-mãe e sistema operacional).
MARKET_TABS = ["PLACA", "CPU", "COOLER", "RAM", "GPU", "SSD", "SSD_M2", "HDD", "PSU", "OS"]
MANUAL_ORDER = [k for k in MARKET_TABS if k != "OS"]  # SO não quebra, não tem bipe
# Rótulos mais curtos só pra caber nas abas (10 abas, pouco espaço cada).
MARKET_TAB_LABEL = {"PLACA": "Placa", "SSD_M2": "M.2", "OS": "SO"}
# Encaixes sempre obrigatórios pra ligar. Armazenamento é à parte: o PC
# aceita qualquer combinação de SSD/SSD M.2/HD, contanto que não sejam
# todos vazios ao mesmo tempo.
REQUIRED_KINDS = ("CPU", "COOLER", "RAM", "GPU", "PSU")
STORAGE_KINDS = ("SSD", "SSD_M2", "HDD")
# RAM e GPU aceitam mais de uma peça — quantas, depende da placa-mãe atual
# (cada modelo tem um número de slots/PCIe x16 diferente — ver
# `_count_board_anchors`). As outras categorias continuam sendo só uma.
MULTI_SLOT_KINDS = ("RAM", "GPU")
# Maior placa (a "T", estilo HEDT) tem 8 slots de RAM e 4 PCIe x16 — esse é
# o teto de peças de cada categoria que a bancada pré-cria; o quanto delas
# está realmente "disponível" pra instalar depende da placa escolhida.
MAX_RAM_SLOTS = 8
MAX_GPU_SLOTS = 4

# Soquetes da placa-mãe: cada um aceita só os processadores da sua família.
SOCKET_LABEL = {"C": "Soquete C", "R": "Soquete R", "T": "Soquete T"}

# Modelos de placa-mãe — agora cada um com arte 3D própria (vieram num
# pacote novo: a mesma placa "C" de sempre, uma "R" com visual de soquete
# quadrado e 2 PCIe x1 a mais, e uma "T" (estilo HEDT) com 8 slots de RAM e
# 4 PCIe x16 — mesmo só usando 1 de cada aqui, igual as outras placas.
PLACA_VARIANTS = [
    dict(id="board_c", label="GM Board C", lib="placa_mae", socket="C", price=250.0, detail="Soquete C"),
    dict(id="board_r", label="GM Board R", lib="placa_mae_amd_am4", socket="R", price=280.0, detail="Soquete R"),
    dict(id="board_t", label="GM Board T", lib="placa_mae_amd_trx40", socket="T", price=520.0, detail="Soquete T (HEDT)"),
]

# Modelos de cada categoria. "power_w" é o consumo (W) — menos pra Fonte, que
# é a capacidade que ela FORNECE. Nomes fictícios (GAMING MASTER), mas a
# escala de cada categoria é inspirada numa linha real (Celeron→Xeon,
# Athlon/Ryzen→Threadripper, GTX 1030→1080 Ti etc.) sem usar marca de
# terceiro. Os dois soquetes de CPU (C e R) não têm arte 3D própria — é o
# mesmo processador renderizado, só muda rótulo/consumo/soquete.
CPU_VARIANTS = [
    # Soquete C (linha inspirada em Celeron→Xeon)
    dict(id="cpu_lite", label="GM Lite", socket="C", power_w=46, score=8, price=70.0, detail="Soquete C · 46W"),
    dict(id="cpu_basic", label="GM Basic", socket="C", power_w=58, score=12, price=90.0, detail="Soquete C · 58W"),
    dict(id="cpu_duo", label="GM Duo", socket="C", power_w=65, score=16, price=110.0, detail="Soquete C · 65W"),
    dict(id="cpu_quad", label="GM Quad", socket="C", power_w=95, score=24, price=140.0, detail="Soquete C · 95W"),
    dict(id="cpu_core3", label="GM Core 3", socket="C", power_w=65, score=30, price=180.0, detail="Soquete C · 65W"),
    dict(id="cpu_core5", label="GM Core 5", socket="C", power_w=105, score=48, price=250.0, detail="Soquete C · 105W"),
    dict(id="cpu_core7", label="GM Core 7", socket="C", power_w=125, score=65, price=380.0, detail="Soquete C · 125W"),
    dict(id="cpu_core9", label="GM Core 9", socket="C", power_w=165, score=80, price=560.0, detail="Soquete C · 165W"),
    dict(id="cpu_proserver", label="GM Pro Server", socket="C", power_w=205, score=85, price=720.0, detail="Soquete C · 205W"),
    # Soquete R (linha inspirada em Athlon/Ryzen→Threadripper)
    dict(id="cpu_starter", label="GM Starter", socket="R", power_w=65, score=18, price=100.0, detail="Soquete R · 65W"),
    dict(id="cpu_red3", label="GM Red 3", socket="R", power_w=65, score=28, price=170.0, detail="Soquete R · 65W"),
    dict(id="cpu_red5", label="GM Red 5", socket="R", power_w=105, score=46, price=260.0, detail="Soquete R · 105W"),
    dict(id="cpu_red7", label="GM Red 7", socket="R", power_w=142, score=62, price=400.0, detail="Soquete R · 142W"),
    dict(id="cpu_red9", label="GM Red 9", socket="R", power_w=170, score=78, price=580.0, detail="Soquete R · 170W"),
    # Soquete T (HEDT — só encaixa na GM Board T)
    dict(id="cpu_titan_hedt", label="GM Titan HEDT", socket="T", power_w=350, score=98, price=1400.0, detail="Soquete T · 350W"),
]
COOLER_VARIANTS = [
    dict(id="cooler_box", label="GM Cooler Box", lib="cooler_box", power_w=6, price=35.0, detail="básico · 6W"),
    dict(id="cooler_tower", label="GM Cooler Tower", lib="cooler", power_w=12, price=70.0, detail="torre · 12W"),
]
RAM_VARIANTS = [
    dict(id="ram2", label="GM 2GB", lib="memoria_ram_basica", gb=2, power_w=4, price=40.0, detail="consumo 4W"),
    dict(id="ram4", label="GM 4GB", lib="memoria_ram_basica", gb=4, power_w=6, price=60.0, detail="consumo 6W"),
    dict(id="ram8", label="GM 8GB", lib="memoria_ram", gb=8, power_w=8, price=95.0, detail="consumo 8W"),
    dict(id="ram16", label="GM 16GB", lib="memoria_ram", gb=16, power_w=12, price=160.0, detail="consumo 12W"),
]
GPU_VARIANTS = [
    dict(id="gt30", label="GM GT 30", lib="placa_de_video_basica", power_w=50, score=10, price=150.0, detail="entrada · 50W"),
    dict(id="gts50", label="GM GTS 50", lib="placa_de_video_basica", power_w=75, score=20, price=210.0, detail="básica · 75W"),
    dict(id="gts50ti", label="GM GTS 50 Ti", lib="placa_de_video_basica", power_w=90, score=25, price=250.0, detail="básica+ · 90W"),
    dict(id="gtx60", label="GM GTX 60", lib="placa_de_video", power_w=120, score=35, price=320.0, detail="intermediária · 120W"),
    dict(id="gtx60ti", label="GM GTX 60 Ti", lib="placa_de_video", power_w=140, score=42, price=370.0, detail="intermediária+ · 140W"),
    dict(id="gtx70", label="GM GTX 70", lib="placa_de_video", power_w=170, score=55, price=460.0, detail="avançada · 170W"),
    dict(id="gtx70ti", label="GM GTX 70 Ti", lib="placa_de_video", power_w=200, score=63, price=540.0, detail="avançada+ · 200W"),
    dict(id="gtx80", label="GM GTX 80", lib="placa_de_video", power_w=230, score=75, price=650.0, detail="topo de linha · 230W"),
    dict(id="gtx80ti", label="GM GTX 80 Ti", lib="placa_de_video", power_w=280, score=90, price=820.0, detail="topo de linha+ · 280W"),
]
SSD_VARIANTS = [
    dict(id="ssd128", label="GM SSD 128GB", gb=128, power_w=3, price=90.0, detail="consumo 3W"),
    dict(id="ssd256", label="GM SSD 256GB", gb=256, power_w=3, price=120.0, detail="consumo 3W"),
    dict(id="ssd512", label="GM SSD 512GB", gb=512, power_w=4, price=160.0, detail="consumo 4W"),
    dict(id="ssd1tb", label="GM SSD 1TB", gb=1024, power_w=5, price=230.0, detail="consumo 5W"),
    dict(id="ssd2tb", label="GM SSD 2TB", gb=2048, power_w=6, price=340.0, detail="consumo 6W"),
    dict(id="ssd4tb", label="GM SSD 4TB", gb=4096, power_w=7, price=520.0, detail="consumo 7W"),
]
# SSD M.2: mesmos tamanhos, mas encaixa direto na placa (slot M.2), não na
# baia — e tem um preço um pouco maior, igual na vida real.
SSD_M2_VARIANTS = [
    dict(id="m2_128", label="GM NVMe 128GB", gb=128, power_w=4, price=110.0, detail="consumo 4W"),
    dict(id="m2_256", label="GM NVMe 256GB", gb=256, power_w=4, price=145.0, detail="consumo 4W"),
    dict(id="m2_512", label="GM NVMe 512GB", gb=512, power_w=5, price=195.0, detail="consumo 5W"),
    dict(id="m2_1tb", label="GM NVMe 1TB", gb=1024, power_w=6, price=280.0, detail="consumo 6W"),
    dict(id="m2_2tb", label="GM NVMe 2TB", gb=2048, power_w=7, price=410.0, detail="consumo 7W"),
    dict(id="m2_4tb", label="GM NVMe 4TB", gb=4096, power_w=8, price=630.0, detail="consumo 8W"),
]
HDD_VARIANTS = [
    dict(id="hdd128", label="GM HD 128GB", gb=128, power_w=8, price=70.0, detail="consumo 8W"),
    dict(id="hdd256", label="GM HD 256GB", gb=256, power_w=8, price=90.0, detail="consumo 8W"),
    dict(id="hdd512", label="GM HD 512GB", gb=512, power_w=9, price=110.0, detail="consumo 9W"),
    dict(id="hdd1tb", label="GM HD 1TB", gb=1024, power_w=9, price=140.0, detail="consumo 9W"),
    dict(id="hdd2tb", label="GM HD 2TB", gb=2048, power_w=10, price=190.0, detail="consumo 10W"),
    dict(id="hdd4tb", label="GM HD 4TB", gb=4096, power_w=11, price=260.0, detail="consumo 11W"),
]
PSU_VARIANTS = [
    dict(id="psu250", label="GM Fonte 250W", lib="fonte_basica", power_w=250, price=120.0, detail="fornece 250W"),
    dict(id="psu300", label="GM Fonte 300W", lib="fonte_basica", power_w=300, price=140.0, detail="fornece 300W"),
    dict(id="psu450", label="GM Fonte 450W", lib="fonte_basica", power_w=450, price=170.0, detail="fornece 450W"),
    dict(id="psu500", label="GM Fonte 500W", lib="fonte_basica", power_w=500, price=190.0, detail="fornece 500W"),
    dict(id="psu650", label="GM Fonte 650W", lib="fonte", power_w=650, price=230.0, detail="fornece 650W"),
    dict(id="psu750", label="GM Fonte 750W", lib="fonte", power_w=750, price=270.0, detail="fornece 750W"),
    dict(id="psu800", label="GM Fonte 800W", lib="fonte", power_w=800, price=300.0, detail="fornece 800W"),
    dict(id="psu950", label="GM Fonte 950W", lib="fonte", power_w=950, price=350.0, detail="fornece 950W"),
    dict(id="psu1050", label="GM Fonte 1050W", lib="fonte", power_w=1050, price=400.0, detail="fornece 1050W"),
]
# Sistema operacional: não é peça física (sem sprite/encaixe) — só precisa
# estar "instalado" (comprado) pra rodar o benchmark depois de ligar. Sem
# nenhum, o PC ainda liga normalmente (só não mostra o benchmark).
OS_VARIANTS = [
    # Linux livre: gratuito (sem marca de terceiro — só "Linux", o nome
    # genérico do kernel open-source), roda o benchmark igual os pagos, só
    # sem o acabamento "Pro". Boa opção pra baratear um PC no modo empresa.
    dict(id="os_linux", label="GM Linux Livre", price=0.0, detail="gratuito · roda o benchmark"),
    dict(id="os_basic", label="GM OS Basic", price=90.0, detail="roda o benchmark"),
    dict(id="os_pro", label="GM OS Pro", price=160.0, detail="roda o benchmark, com mais detalhe"),
]
CATEGORY_VARIANTS = {
    "PLACA": PLACA_VARIANTS, "CPU": CPU_VARIANTS, "COOLER": COOLER_VARIANTS, "RAM": RAM_VARIANTS,
    "GPU": GPU_VARIANTS, "SSD": SSD_VARIANTS, "SSD_M2": SSD_M2_VARIANTS, "HDD": HDD_VARIANTS,
    "PSU": PSU_VARIANTS, "OS": OS_VARIANTS,
}

# O PC do cliente chega com esse modelo em cada categoria — menos o HD e o
# SSD M.2, que não vêm (owned=False): o cliente usava só o SSD comum. O SO
# básico já vem instalado (o cliente já usava o PC); no modo empresa, o PC
# nasce vazio e sem SO — veja _start_new_case.
BASELINE_VARIANT = {
    "CPU": "cpu_core5", "COOLER": "cooler_tower", "RAM": "ram8",
    "GPU": "gtx60", "SSD": "ssd256", "PSU": "psu500",
}
BASELINE_PLACA = "board_c"
BASELINE_OS = "os_basic"

# --- Modo Empresa: montar e vender PCs ---------------------------------
BUSINESS_START_MONEY = 600.0
BUSINESS_PRICE_MULTIPLIERS = [0.85, 1.0, 1.2, 1.5]  # opções de preço ao anunciar
BUSINESS_FAIR_MARKUP = 1.25  # "preço justo" = custo das peças × isso
BUSINESS_BASE_WAIT = 14.0  # segundos pra vender no preço justo (ratio=1.0)
BUSINESS_OFFER_CHANCE_PER_SEC = 0.05  # chance de chegar uma proposta por segundo anunciado
BUSINESS_OFFER_RATIO_RANGE = (0.55, 0.9)  # proposta = esse % do preço anunciado
# Pedido do cliente: ele quer o PC pra uma finalidade específica (sorteada
# entre PERFORMANCE_TIERS, abaixo) e exige um benchmark mínimo pra isso. Se
# o PC vendido não bater o mínimo, ele fica insatisfeito — reclama e só
# paga essa fração do valor combinado, em vez do valor cheio.
CLIENT_REQUEST_PENALTY_RATIO = 0.4

# Faixas de pontuação pro "indicado para" do benchmark (score -> usos).
PERFORMANCE_TIERS = [
    (0, "Uso básico (escritório, navegação)"),
    (35, "Estudos e streaming de vídeo"),
    (70, "Jogos leves / 1080p"),
    (110, "Jogos pesados / 1440p"),
    (160, "Jogos no talo + transmitir ao vivo"),
    (220, "Edição de vídeo e produção de conteúdo"),
    (280, "Estação de trabalho / renderização pesada"),
]

# Peças que ganham um brilho por trás quando o PC está ligado, com um raio
# fixo por tipo (não pelo tamanho do quadro — a GPU tem um quadro enorme
# cheio de margem transparente, um brilho proporcional a ele ficaria gigante).
GLOW_RADIUS = {"CPU": 46, "RAM": 40, "COOLER": 50, "GPU": 70}

# Padrão de bipes (curto/longo) de cada categoria quando ela é a "com
# defeito". Fictício (a placa é "GAMING MASTER", não uma BIOS real) mas cada
# categoria tem um padrão único, igual uma tabela de bipes de verdade.
BEEP_CODES = {
    "PLACA": ("L", "S", "L"),
    "CPU": ("L",),
    "RAM": ("S", "S"),
    "GPU": ("S", "S", "S"),
    "PSU": ("L", "S"),
    "HDD": ("L", "L"),
    "SSD": ("S", "L"),
    "SSD_M2": ("S", "L", "S"),
    "COOLER": ("L", "L", "L"),
}
BEEP_SHORT_DUR = 0.3
BEEP_LONG_DUR = 0.65
BEEP_GAP_DUR = 0.22
BEEP_PAUSE_DUR = 1.4

MARKET_NAME = "GM Market"

START_MONEY = 250.0  # quanto o jogador tem pra comprar peça(s) no início do serviço
REPAIR_FEE = 150.0  # quanto o cliente paga quando o PC volta a ligar
SELL_PRICE_RATIO = 0.85  # vende peça comprada de volta por 85% do preço — pequena desvalorização de 15%

# Historinha sorteada a cada serviço novo: o que o cliente tava fazendo
# quando o PC quebrou. Só ambientação, não muda a mecânica.
STORY_SCENARIOS = [
    "O cliente estava jogando até tarde quando a tela travou e o PC desligou "
    "sozinho, sem aviso nenhum.",
    "No meio de uma videochamada de trabalho, o PC apagou do nada e não quis "
    "mais ligar.",
    "Mal o cliente tirou o PC novo da caixa e ligou na tomada — nem uma luz "
    "acendeu.",
    "Durante uma atualização do sistema de madrugada, o PC reiniciou sozinho "
    "e não voltou mais.",
    "O cliente estava renderizando um vídeo quando sentiu um cheiro estranho "
    "e o PC desligou na hora.",
]


def angle_diff(a, b):
    d = abs((a - b) % 360.0)
    return min(d, 360.0 - d)


def format_money(value):
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


class BuildScene:
    def __init__(self, on_back_to_menu, mode="repair"):
        self.on_back_to_menu = on_back_to_menu
        self.mode = mode  # "repair" (conserto, com defeito sorteado) ou "business" (monta e vende)
        self.font = pygame.font.SysFont("Arial", 20)
        self.font_small = pygame.font.SysFont("Arial", 15)
        self.font_big = pygame.font.SysFont("Arial", 26, bold=True)

        # Tamanho lógico fixo do canvas (não o da tela/janela real — em
        # tela cheia elas podem ter outra resolução e proporção; o jogo
        # desenha sempre em WIDTH x HEIGHT e o main.py escala isso pra
        # caber na tela de verdade).
        width, height = WIDTH, HEIGHT
        self.screen_size = (width, height)
        self.bg_sprites = build_sprites(width, height)
        self.lib = SpriteLibrary(FRAMES_DIR)
        self.board_center = (
            BOARD_POS[0] + BOARD_DISPLAY / 2,
            BOARD_POS[1] + BOARD_DISPLAY / 2,
        )

        self.held = None
        self.drag_offset = (0, 0)
        self.powered_on = False
        self.spin_time = 0.0
        self.diagnosing = False
        self.beep_time = 0.0
        self.show_manual = False
        self.show_market = False
        self.show_story = False
        self.show_benchmark = False
        self.show_config = False
        self.show_ranking = False
        self.market_tab = "CPU"
        self.broken_kind = None
        # Modo empresa: categoria que falta pra ligar quando se tenta ligar
        # incompleto — mostra o código de erro (padrão de bipes) dela, igual
        # o manual. None quando não há nada faltando (ou no modo conserto,
        # que não usa esse aviso).
        self.missing_error_kind = None
        self.board_variant_id = BASELINE_PLACA
        self.os_installed = None
        self.benchmark_score = 0
        self._last_benchmark_is_record = False
        # Ranking: os melhores benchmarks já feitos (persistem em disco,
        # entre partidas e reinícios — ver HIGHSCORES_PATH).
        self.highscores = self._load_highscores()
        self.money = 0.0
        self.story_text = ""
        self.fee_awarded = False
        # --- só pro modo empresa ---
        self._business_started = False
        self._business_intro_shown = False
        self.for_sale = False
        self.listing_price = 0.0
        self.sale_elapsed = 0.0
        self.next_offer_check = 0.0
        self.pending_offer = None
        self.show_pricing = False
        # Pedido do cliente (só modo empresa): {"min_score", "label"} —
        # sorteado a cada PC novo em `_roll_client_request`.
        self.client_request = None
        self._build_layout()
        self._start_new_case()

        if self.mode == "business":
            self.message = "Monte um PC do zero (compra as peças na loja) e anuncia ele pra vender."
        else:
            self.message = "O PC do cliente já chega montado. Aperta LIGAR PC pra ver o que tá rolando."

    # --- geometria da placa, em coordenadas de tela -----------------------

    def scale_for(self, lib_name):
        scale = self.world_scale * (self.board_sprite.px_per_mm / self.lib.get(lib_name).px_per_mm)
        return scale * ART_SCALE_FIX.get(lib_name, 1.0)

    def anchor_rect(self, key):
        a = self.board_sprite.anchors[key]
        x = BOARD_POS[0] + a["x"] * self.world_scale
        y = BOARD_POS[1] + a["y"] * self.world_scale
        w = a["w"] * self.world_scale
        h = a["h"] * self.world_scale
        return pygame.Rect(round(x), round(y), round(w), round(h))

    def _slot(self, kind):
        return next(s for s in self.slots if s.kind == kind)

    def _part(self, kind):
        return next(p for p in self.parts if p.kind == kind)

    def _any_installed(self, kind):
        """Se ao menos uma peça dessa categoria está encaixada — pra RAM/GPU
        pode ter várias ao mesmo tempo; pras outras, no máximo uma."""
        return any(p.locked for p in self.parts if p.kind == kind)

    def _slot_capacity(self, kind):
        """Quantas peças dessa categoria cabem na placa-mãe atual agora."""
        if kind == "RAM":
            return self.ram_slot_count
        if kind == "GPU":
            return self.gpu_slot_count
        return 1

    def _owned_count(self, kind, variant_id):
        """Quantas peças dessa variante exata o jogador possui agora nessa
        categoria (instaladas ou só largadas na bancada) — pra RAM/GPU pode
        ser mais de uma; pras outras, só 0 ou 1."""
        return sum(1 for p in self.parts if p.kind == kind and p.owned and p.variant_id == variant_id)

    def _variant(self, kind, variant_id):
        return next(v for v in CATEGORY_VARIANTS[kind] if v["id"] == variant_id)

    def part_image(self, part):
        return self.lib.get(part.lib_name).frame(part.yaw, part.pitch, part.scale)

    def part_rect(self, part):
        return self.part_image(part).get_rect(center=part.pos)

    def part_hit(self, part, pos):
        """Teste de clique por pixel (não só a caixa): os quadros têm bastante
        margem transparente ao redor da peça, principalmente nas giradas."""
        img = self.part_image(part)
        rect = img.get_rect(center=part.pos)
        if not rect.collidepoint(pos):
            return False
        lx, ly = int(pos[0] - rect.x), int(pos[1] - rect.y)
        return img.get_at((lx, ly)).a > 40

    # --- layout -------------------------------------------------------

    def _build_layout(self):
        # HD, SSD (SATA, igual o HD — não é M.2) e Fonte não ficam na placa:
        # cada um tem sua baia (pixel art) empilhada nessa coluna, fixa na
        # tela — não depende de qual placa-mãe está instalada.
        s = self.bg_sprites
        bx, by = BAY_POS
        hdd_bay_rect = s["hdd_bay"].get_rect(topleft=(bx, by))
        by += hdd_bay_rect.height + BAY_GAP
        ssd_bay_rect = s["ssd_bay"].get_rect(topleft=(bx, by))
        by += ssd_bay_rect.height + BAY_GAP
        psu_bay_rect = s["psu_bay"].get_rect(topleft=(bx, by))
        by += psu_bay_rect.height + BAY_GAP

        self.bay_slots = [
            Slot("HDD", hdd_bay_rect, label="HD", bg_sprite=s["hdd_bay"]),
            Slot("SSD", ssd_bay_rect, label="SSD", bg_sprite=s["ssd_bay"]),
            Slot("PSU", psu_bay_rect, label="Fonte", bg_sprite=s["psu_bay"]),
        ]

        # Largura 160 de propósito: a coluna 1 da bandeja fica em x=1080, e
        # esses botões não podem alcançar lá (senão roubam o clique da peça).
        self.manual_button_rect = pygame.Rect(bx, by, 160, 40)
        self.market_button_rect = pygame.Rect(bx, by + 48, 160, 40)
        self.power_button_rect = pygame.Rect(bx, by + 96, 160, 44)
        self.sell_button_rect = pygame.Rect(bx, by + 148, 160, 44)  # só aparece no modo empresa

        # Config/Ranking ficam no canto superior direito — longe da coluna
        # de botões (que não pode passar de x=1080) e longe de onde peças
        # costumam ser arrastadas/largadas.
        sw, _sh = self.screen_size
        self.config_button_rect = pygame.Rect(sw - 190, 16, 170, 38)
        self.ranking_button_rect = pygame.Rect(sw - 190, 60, 170, 38)

        self.parts = []
        for kind in PART_ORDER:
            # RAM e GPU têm um "pool" de peças pré-criadas (o máximo que
            # qualquer placa suporta) — quantas delas cabem de verdade
            # depende da placa atual (`ram_slot_count`/`gpu_slot_count`,
            # calculados em `_apply_board`). As outras categorias continuam
            # com uma peça só, como sempre.
            count = MAX_RAM_SLOTS if kind == "RAM" else MAX_GPU_SLOTS if kind == "GPU" else 1
            for _ in range(count):
                self.parts.append(Part(
                    kind, CATEGORY_LIB[kind], DELIVERY_POS, CATEGORY_LABEL[kind],
                    1.0, install_yaw=CATEGORY_INSTALL_YAW[kind],
                ))
        self._reset_parts_to_baseline()

    def _count_board_anchors(self, prefix):
        """Conta quantos encaixes numerados (ex.: "slot_ram_1", "slot_ram_2",
        ...) a arte da placa atual tem — é isso que decide quantas RAMs ou
        GPUs cabem nela (cada modelo de placa tem um número diferente)."""
        n = 0
        while f"{prefix}{n + 1}" in self.board_sprite.anchors:
            n += 1
        return n

    def _apply_board(self, variant_id):
        """Troca a placa-mãe: cada modelo tem arte 3D própria (soquete C, R
        ou T, com um número de slots de RAM e PCIe x16 diferente), então o
        encaixe da CPU/RAM/GPU/M.2 pode mudar de posição, quantidade e de
        proporção (px por mm) — refaz os encaixes e reposiciona quem já
        estava instalado neles. Uma RAM/GPU que não couber mais (placa nova
        com menos slots) sai do encaixe mas continua na bancada, do
        jogador."""
        self.board_variant_id = variant_id
        variant = self._variant("PLACA", variant_id)
        self.board_sprite = self.lib.get(variant["lib"])
        self.world_scale = BOARD_DISPLAY / self.board_sprite.size

        cpu_rect = self.anchor_rect("soquete_cpu")
        # Trava única (a alavanca do soquete), no canto onde ficaria na vida
        # real — a arte só desenha os 4 pinos de canto, sem alavanca própria.
        cpu_latch = Latch(pygame.Rect(cpu_rect.right - 6, cpu_rect.top - 6, 26, 26))
        cpu_slot = Slot("CPU", cpu_rect, latches=[cpu_latch], label="CPU")
        cooler_slot = Slot("COOLER", cpu_rect.inflate(24, 24), depends_on="CPU", label="Cooler")
        self.latches = [cpu_latch]

        # Um slot de RAM por encaixe "slot_ram_N" que a arte da placa tiver
        # (4 nas placas comuns, 8 na HEDT). A arte já desenha um clipe em
        # cada PONTA do slot — as travas ficam exatamente em cima desses
        # dois clipes, e as duas precisam estar abertas pra RAM entrar.
        self.ram_slot_count = self._count_board_anchors("slot_ram_")
        ram_slots = []
        for i in range(1, self.ram_slot_count + 1):
            rect = self.anchor_rect(f"slot_ram_{i}")
            latch_top = Latch(pygame.Rect(rect.centerx - 10, rect.top - 10, 20, 20))
            latch_bottom = Latch(pygame.Rect(rect.centerx - 10, rect.bottom - 10, 20, 20))
            ram_slots.append(Slot("RAM", rect, latches=[latch_top, latch_bottom], label=f"RAM {i}"))
            self.latches += [latch_top, latch_bottom]

        # Um slot de GPU por PCIe x16 que a placa tiver (3 nas comuns, 4 na
        # HEDT) — sem trava, igual antes.
        self.gpu_slot_count = self._count_board_anchors("pcie_x16_")
        gpu_slots = [
            Slot("GPU", self.anchor_rect(f"pcie_x16_{i}"), label=f"GPU {i}" if self.gpu_slot_count > 1 else "GPU")
            for i in range(1, self.gpu_slot_count + 1)
        ]

        ssd_m2_slot = Slot("SSD_M2", self.anchor_rect("m2_1"), label="M.2")

        self.board_slots = [cpu_slot, cooler_slot] + ram_slots + gpu_slots + [ssd_m2_slot]
        self.slots = self.board_slots + self.bay_slots

        for part in self.parts:
            part.scale = self.scale_for(part.lib_name)
            if not part.locked:
                continue
            slot = next((sl for sl in self.board_slots if sl.kind == part.kind and not sl.filled), None)
            if slot is not None:
                slot.filled = True
                part.pos = list(slot.rect.center)
            else:
                # Essa placa nova tem menos slots dessa categoria do que a
                # anterior — a peça sai do encaixe (continua na bancada).
                part.locked = False

    def _reset_parts_to_baseline(self):
        """Modo conserto: volta cada peça (e a placa-mãe) pro modelo "de
        fábrica" do cliente e reinstala tudo. Modo empresa: a bancada nasce
        vazia (nada comprado ainda) — o jogador monta do zero. Usado ao
        nascer a cena e a cada `R` (novo serviço/encomenda)."""
        self.missing_error_kind = None
        self._apply_board(BASELINE_PLACA)
        business = self.mode == "business"
        for kind in PART_ORDER:
            kind_parts = [p for p in self.parts if p.kind == kind]
            for i, part in enumerate(kind_parts):
                # Só a PRIMEIRA peça de cada categoria pode nascer já
                # possuída (o PC de fábrica do cliente) — RAM/GPU extras
                # (2º slot em diante) ainda não foram compradas, igual o
                # HD/SSD M.2 sempre foram.
                if not business and i == 0:
                    variant_id = BASELINE_VARIANT.get(kind, CATEGORY_VARIANTS[kind][0]["id"])
                    owned = kind not in ("HDD", "SSD_M2")
                else:
                    variant_id = CATEGORY_VARIANTS[kind][0]["id"]
                    owned = False
                self._apply_variant(part, kind, self._variant(kind, variant_id))
                part.owned = owned
        self.os_installed = None if business else BASELINE_OS
        self._install_all_parts()

    def board_socket(self):
        return self._variant("PLACA", self.board_variant_id)["socket"]

    def _apply_variant(self, part, kind, variant):
        part.variant_id = variant["id"]
        part.label = variant["label"]
        part.detail = variant["detail"]
        part.power_w = variant["power_w"]
        part.price = variant["price"]
        part.socket = variant.get("socket")
        part.score = variant.get("score", 0)
        part.gb = variant.get("gb", 0)
        lib_name = variant.get("lib", CATEGORY_LIB[kind])
        part.lib_name = lib_name
        part.scale = self.scale_for(lib_name)

    def _install_all_parts(self):
        """O PC do cliente chega com tudo que ele tem já montado: cada peça
        possuída nasce direto no seu encaixe, travada; o que não foi
        comprado ainda (o HD, de início) nem aparece."""
        for slot in self.slots:
            slot.filled = False
        for part in self.parts:
            if not part.owned:
                part.locked = False
                part.dragging = False
                continue
            # Primeiro encaixe LIVRE dessa categoria (não necessariamente o
            # primeiro da placa) — importante pra RAM/GPU, que têm vários.
            slot = next((s for s in self.slots if s.kind == part.kind and not s.filled), None)
            if slot is None:
                part.locked = False
                part.dragging = False
                continue
            part.pos = list(slot.rect.center)
            part.yaw = part.install_yaw
            part.pitch = part.install_pitch
            part.locked = True
            part.dragging = False
            part.pop_timer = 0.0
            slot.filled = True

    def _roll_broken_part(self):
        candidates = [kind for kind in PART_ORDER if self._any_installed(kind)] + ["PLACA"]
        self.broken_kind = random.choice(candidates)

    def _roll_client_request(self):
        """Modo empresa: sorteia pra quê o próximo cliente quer o PC e o
        benchmark mínimo que essa finalidade exige (reaproveita
        PERFORMANCE_TIERS — o mesmo "indicado para" do benchmark). Ignora o
        primeiro degrau (uso básico), que é fácil demais pra valer de
        pedido."""
        min_score, label = random.choice(PERFORMANCE_TIERS[1:])
        self.client_request = {"min_score": min_score, "label": label}

    def _start_new_case(self):
        """Modo conserto: sorteia a peça com defeito e a historinha do
        cliente, reseta a carteira. Modo empresa: reseta o "pedido" (nenhuma
        peça quebrada, bancada vazia) e, na primeira vez, a carteira
        inicial — depois disso o dinheiro ganho na venda anterior continua."""
        if self.mode == "business":
            self.broken_kind = None
            self.story_text = ""
            if not self._business_started:
                self.money = BUSINESS_START_MONEY
                self._business_started = True
            self.fee_awarded = True
            self.for_sale = False
            self.listing_price = 0.0
            self.sale_elapsed = 0.0
            self.pending_offer = None
            self.show_pricing = False
            self._roll_client_request()
            self.show_story = not self._business_intro_shown
            self._business_intro_shown = True
        else:
            self._roll_broken_part()
            self.story_text = random.choice(STORY_SCENARIOS)
            self.money = START_MONEY
            self.fee_awarded = False
            self.show_story = True

    def reset(self):
        """`R`: recomeça de vez — no modo empresa, isso inclui zerar a
        carteira pro valor inicial de novo (diferente de vender um PC, que
        limpa a bancada mas mantém o dinheiro ganho)."""
        if self.mode == "business":
            self._business_started = False
            self._business_intro_shown = False
        for latch in self.latches:
            latch.open = False
        self._reset_parts_to_baseline()
        self.held = None
        self.powered_on = False
        self.diagnosing = False
        self.show_manual = False
        self.show_market = False
        self.show_benchmark = False
        self.show_pricing = False
        self.show_config = False
        self.show_ranking = False
        self._start_new_case()
        self.message = "Reiniciado." if self.mode == "repair" else "Bancada limpa — monte o próximo PC."

    def _clear_bench_for_next_build(self):
        """Depois de vender um PC no modo empresa: some com as peças
        instaladas (foram vendidas junto) e libera a bancada, mas mantém o
        dinheiro ganho."""
        for latch in self.latches:
            latch.open = False
        self._reset_parts_to_baseline()
        self.held = None
        self.powered_on = False
        self.os_installed = None
        self.for_sale = False
        self.listing_price = 0.0
        self.sale_elapsed = 0.0
        self.pending_offer = None
        self.show_pricing = False
        self._roll_client_request()

    # --- eventos -------------------------------------------------------

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.reset()
            elif event.key == pygame.K_ESCAPE:
                if self.show_story or self.show_manual or self.show_market or self.show_config or self.show_ranking:
                    self.show_story = False
                    self.show_manual = False
                    self.show_market = False
                    self.show_config = False
                    self.show_ranking = False
                else:
                    self.on_back_to_menu()
            elif event.key == pygame.K_m:
                self.show_manual = not self.show_manual
            elif event.key == pygame.K_c:
                self.show_config = not self.show_config
            elif event.key == pygame.K_v:
                self.show_ranking = not self.show_ranking
            elif self.held and event.key == pygame.K_q:
                self.held.yaw -= ROTATE_STEP
            elif self.held and event.key == pygame.K_e:
                self.held.yaw += ROTATE_STEP
        elif event.type == pygame.MOUSEWHEEL and self.held:
            self.held.yaw += ROTATE_STEP * event.y
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_mouse_down(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.held:
            part = self.held
            part.dragging = False
            self.held = None
            self._drop(part)
        elif event.type == pygame.MOUSEMOTION and self.held:
            mx, my = event.pos
            self.held.pos = [mx + self.drag_offset[0], my + self.drag_offset[1]]

    def _handle_mouse_down(self, pos):
        if self.show_story:
            self.show_story = False
            return
        if self.show_benchmark:
            self.show_benchmark = False
            return
        if self.pending_offer is not None:
            self._handle_offer_click(pos)
            return
        if self.show_pricing:
            self._handle_pricing_click(pos)
            return
        if self.show_market:
            self._handle_market_click(pos)
            return
        if self.show_manual:
            self.show_manual = False
            return
        if self.show_config:
            self.show_config = False
            return
        if self.show_ranking:
            self.show_ranking = False
            return
        mx, my = pos
        if self.manual_button_rect.collidepoint(mx, my):
            self.show_manual = True
            return
        if self.market_button_rect.collidepoint(mx, my):
            self.show_market = True
            return
        if self.power_button_rect.collidepoint(mx, my):
            self._toggle_power()
            return
        if self.config_button_rect.collidepoint(mx, my):
            self.show_config = True
            return
        if self.ranking_button_rect.collidepoint(mx, my):
            self.show_ranking = True
            return
        if self.mode == "business" and self.sell_button_rect.collidepoint(mx, my):
            self._handle_sell_button()
            return
        for latch in self.latches:
            if latch.rect.collidepoint(mx, my):
                latch.toggle()
                self.message = "Trava aberta." if latch.open else "Trava fechada."
                return
        for part in reversed(self.parts):
            if not part.owned or not self.part_hit(part, (mx, my)):
                continue
            if part.locked:
                self._remove_part(part)
            else:
                self.held = part
                part.dragging = True
                self.drag_offset = (part.pos[0] - mx, part.pos[1] - my)
            return

    def _installed_kinds(self):
        return {p.kind for p in self.parts if p.locked}

    def _drop(self, part):
        part_rect = self.part_rect(part)
        for slot in self.slots:
            if slot.kind != part.kind or slot.filled:
                continue
            if not part_rect.colliderect(slot.rect):
                continue
            if not slot.can_accept(part, self._installed_kinds()):
                continue
            if part.kind == "CPU" and part.socket != self.board_socket():
                self.message = (
                    f"{part.label} usa {SOCKET_LABEL[part.socket]} — sua placa atual é "
                    f"{SOCKET_LABEL[self.board_socket()]}. Não encaixa."
                )
                return
            if angle_diff(part.yaw, part.install_yaw) > ORIENTATION_TOLERANCE:
                self.message = f"{part.label}: gire com Q/E pra alinhar antes de encaixar."
                return
            part.pos = list(slot.rect.center)
            part.yaw = part.install_yaw
            part.pitch = part.install_pitch
            part.locked = True
            part.pop_timer = POP_DURATION
            slot.filled = True
            for latch in slot.latches:
                latch.open = False
            self.message = f"{part.label} instalado!"
            if self._missing_requirement() is None:
                self.message = "PC montado! Aperta LIGAR PC pra testar."
            return
        # Não encaixou em nada: fica largada exatamente onde foi solta, sem
        # voltar sozinha pra lugar nenhum.

    def _remove_part(self, part):
        """Clique esquerdo numa peça já instalada tira ela do encaixe. Ela
        fica solta bem ali (não volta pra nenhum lugar "base") — quem
        dependia dela sai em cascata (ex.: Cooler na CPU)."""
        slot = next((s for s in self.slots if s.kind == part.kind and s.filled), None)
        if slot is None:
            return
        slot.filled = False
        for latch in slot.latches:
            latch.open = True
        part.locked = False
        part.dragging = False
        part.pop_timer = POP_DURATION
        self.message = f"{part.label} removido."
        if self.powered_on:
            self.powered_on = False
            self.message = f"{part.label} removido — o PC desligou."
        for dependent_slot in self.slots:
            if dependent_slot.depends_on == part.kind and dependent_slot.filled:
                dep_part = next(p for p in self.parts if p.kind == dependent_slot.kind and p.locked)
                self._remove_part(dep_part)

    # --- manual / mercado / ligar --------------------------------------

    def _missing_requirement_kind(self):
        """Devolve o `kind` (ou "STORAGE", pro grupo SSD/SSD M.2/HD) que
        ainda falta pra ligar, ou None se já dá. Separado de
        `_missing_requirement` (que devolve o texto já traduzido) pra poder
        achar o código de erro (BEEP_CODES) da peça que falta, no modo
        empresa."""
        for kind in REQUIRED_KINDS:
            if not self._any_installed(kind):
                return kind
        if not any(self._any_installed(kind) for kind in STORAGE_KINDS):
            return "STORAGE"
        return None

    def _missing_requirement(self):
        kind = self._missing_requirement_kind()
        if kind is None:
            return None
        return "um SSD, SSD M.2 ou HD" if kind == "STORAGE" else CATEGORY_LABEL[kind]

    def _total_draw(self):
        return sum(p.power_w for p in self.parts if p.kind != "PSU" and p.locked)

    def _psu_capacity(self):
        psu = self._part("PSU")
        return psu.power_w if psu.locked else 0.0

    def _toggle_power(self):
        if self.powered_on:
            self.powered_on = False
            self.message = "PC desligado."
            return
        missing_kind = self._missing_requirement_kind()
        if missing_kind:
            missing_label = (
                "um SSD, SSD M.2 ou HD" if missing_kind == "STORAGE" else CATEGORY_LABEL[missing_kind]
            )
            if self.mode == "business" and missing_kind in BEEP_CODES:
                # No modo empresa, mostra o código de erro (padrão de bipes)
                # da peça que falta — igual o manual, mas na hora, sem
                # precisar abrir ele pra procurar na mão.
                self.missing_error_kind = missing_kind
                self.beep_time = 0.0
                code = "-".join(BEEP_CODES[missing_kind])
                self.message = (
                    f"Pra ligar, falta instalar: {missing_label}. "
                    f"Código de erro: {code} (confira o manual)."
                )
            else:
                self.message = f"Pra ligar, falta instalar: {missing_label}."
            return
        self.missing_error_kind = None
        draw, capacity = self._total_draw(), self._psu_capacity()
        if draw > capacity:
            psu = self._part("PSU")
            self._remove_part(psu)
            psu.owned = False
            self.message = (
                f"A fonte queimou! O PC pedia {draw:.0f}W e ela só aguentava "
                f"{capacity:.0f}W. Compra uma mais forte na {MARKET_NAME}."
            )
            return
        if self.broken_kind is not None:
            self.diagnosing = True
            self.beep_time = 0.0
            self.message = "O PC apita e não liga! Confira o padrão e o manual (botão Manual ou M)."
            return
        self.diagnosing = False
        self.powered_on = True
        if self.mode == "business":
            self.message = "PC ligado! Tudo funcionando."
        elif self.fee_awarded:
            self.message = "PC ligado! Tudo funcionando."
        else:
            self.fee_awarded = True
            self.money += REPAIR_FEE
            self.message = f"PC ligado! Cliente satisfeito — você ganhou {format_money(REPAIR_FEE)}."
        if self.os_installed:
            self.benchmark_score = self.performance_score()
            self._last_benchmark_is_record = self._record_benchmark(self.benchmark_score)
            self.show_benchmark = True
            self.message += " Confira o benchmark."
            if self._last_benchmark_is_record:
                self.message += " NOVO RECORDE no ranking!"

    # --- benchmark / "indicado para" ------------------------------------

    def performance_score(self):
        cpu = self._part("CPU")
        # RAM e GPU somam todas as peças instaladas (pode ter várias, se a
        # placa tiver mais de um slot de cada).
        total_gpu_score = sum(p.score for p in self.parts if p.kind == "GPU" and p.locked)
        total_ram_gb = sum(p.gb for p in self.parts if p.kind == "RAM" and p.locked)
        score = cpu.score * 1.6 + total_gpu_score * 2.2 + total_ram_gb * 1.0
        if any(self._any_installed(k) for k in ("SSD", "SSD_M2")):
            score += 18  # SSD deixa tudo mais responsivo
        return round(score)

    def performance_uses(self, score):
        uses = [label for threshold, label in PERFORMANCE_TIERS if score >= threshold]
        return uses[-3:] if len(uses) > 3 else uses

    # --- ranking de benchmark (persistido em disco) ---------------------

    def _load_highscores(self):
        try:
            with open(HIGHSCORES_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
        except (OSError, ValueError):
            pass  # arquivo não existe ainda (primeira vez) ou tá corrompido
        return []

    def _save_highscores(self):
        try:
            with open(HIGHSCORES_PATH, "w", encoding="utf-8") as f:
                json.dump(self.highscores, f, ensure_ascii=False, indent=2)
        except OSError:
            pass  # sem permissão de escrita — o ranking só não persiste pra próxima vez

    def _record_benchmark(self, score):
        """Guarda esse resultado no ranking dos MAX_HIGHSCORES maiores já
        feitos (qualquer modo) e salva em disco. Devolve True se esse
        resultado é o novo maior de todos os tempos."""
        cpu = self._part("CPU")
        gpu_labels = [p.label for p in self.parts if p.kind == "GPU" and p.locked]
        gpu_desc = " + ".join(gpu_labels) if gpu_labels else "sem GPU"
        entry = {
            "score": score,
            "config": f"{cpu.label} + {gpu_desc}",
            "mode": "Empresa" if self.mode == "business" else "Conserto",
            "when": datetime.datetime.now().strftime("%d/%m %H:%M"),
        }
        self.highscores.append(entry)
        self.highscores.sort(key=lambda e: e["score"], reverse=True)
        self.highscores = self.highscores[:MAX_HIGHSCORES]
        self._save_highscores()
        return bool(self.highscores) and self.highscores[0] is entry

    def _market_panel_rect(self):
        w, h = self.screen_size
        return pygame.Rect(w // 2 - 300, 50, 600, 700)

    def _market_tab_rects(self, panel):
        tab_w = panel.width // len(MARKET_TABS)
        return [
            (kind, pygame.Rect(panel.x + i * tab_w, panel.y + 56, tab_w, 30))
            for i, kind in enumerate(MARKET_TABS)
        ]

    def _market_row_rects(self, panel):
        """Altura da linha se ajusta à quantidade de modelos da aba (a aba
        de CPU sozinha tem 15 — não cabe em linhas do tamanho da de Fonte)."""
        variants = CATEGORY_VARIANTS[self.market_tab]
        top = panel.y + 128
        available = panel.bottom - 16 - top
        step = min(58.0, max(34.0, available / max(1, len(variants))))
        rows = []
        y = top
        for variant in variants:
            rows.append((variant, pygame.Rect(panel.x + 20, round(y), panel.width - 40, round(step - 4))))
            y += step
        return rows

    def _handle_market_click(self, pos):
        panel = self._market_panel_rect()
        close_rect = pygame.Rect(panel.right - 50, panel.y + 14, 36, 36)
        if close_rect.collidepoint(pos):
            self.show_market = False
            return
        for kind, rect in self._market_tab_rects(panel):
            if rect.collidepoint(pos):
                self.market_tab = kind
                return
        multi_tab = self.market_tab in MULTI_SLOT_KINDS
        for variant, rect in self._market_row_rects(panel):
            if multi_tab:
                # RAM/GPU têm dois botõezinhos (+/-) em vez de um só
                # Comprar/Vender: pode ter mais de uma variante instalada
                # ao mesmo tempo, então não existe "a linha atual" só.
                btn_h = min(32, rect.height - 6)
                plus_rect = pygame.Rect(rect.right - 46, rect.centery - btn_h // 2, 36, btn_h)
                minus_rect = pygame.Rect(rect.right - 90, rect.centery - btn_h // 2, 36, btn_h)
                if plus_rect.collidepoint(pos):
                    self._buy(self.market_tab, variant)
                    return
                if minus_rect.collidepoint(pos):
                    self._sell(self.market_tab, variant["id"])
                    return
                continue
            buy_h = min(36, rect.height - 6)
            buy_rect = pygame.Rect(rect.right - 110, rect.centery - buy_h // 2, 94, buy_h)
            if buy_rect.collidepoint(pos):
                if self.market_tab == "PLACA":
                    self._buy_board(variant)
                elif self.market_tab == "OS":
                    self._buy_os(variant)
                elif self._owned_count(self.market_tab, variant["id"]) > 0:
                    self._sell(self.market_tab)
                else:
                    self._buy(self.market_tab, variant)
                return

    def _buy_os(self, variant):
        """Sistema operacional não é peça física — instala na hora, igual
        trocar a placa."""
        if variant["price"] > self.money:
            self.message = f"Sem saldo pra comprar {variant['label']} ({format_money(variant['price'])})."
            return
        self.money -= variant["price"]
        self.os_installed = variant["id"]
        self.message = f"{variant['label']} instalado! Liga o PC pra ver o benchmark."
        self.show_market = False

    def _buy_board(self, variant):
        """Trocar a placa-mãe é instantâneo (não é uma peça que se arrasta
        pra um encaixe — ela É a bancada). Se o soquete mudar e a CPU atual
        não servir mais nele, ela sai sozinha (e o Cooler, em cascata)."""
        if variant["price"] > self.money:
            self.message = f"Sem saldo pra comprar {variant['label']} ({format_money(variant['price'])})."
            return
        self.money -= variant["price"]
        fixing_mystery = self.broken_kind == "PLACA"
        self._apply_board(variant["id"])
        cpu = self._part("CPU")
        if cpu.locked and cpu.socket != variant["socket"]:
            self._remove_part(cpu)
            self.message = (
                f"{variant['label']} instalada ({SOCKET_LABEL[variant['socket']]})! A CPU antiga não "
                "servia nesse soquete e saiu do encaixe."
            )
        else:
            self.message = f"{variant['label']} instalada ({SOCKET_LABEL[variant['socket']]})!"
        if fixing_mystery:
            self.broken_kind = None
            self.diagnosing = False
        self.show_market = False

    def _buy(self, kind, variant):
        if kind == "CPU" and variant["socket"] != self.board_socket():
            self.message = (
                f"{variant['label']} usa {SOCKET_LABEL[variant['socket']]} — sua placa atual é "
                f"{SOCKET_LABEL[self.board_socket()]}. Troca a placa primeiro."
            )
            return
        multi = kind in MULTI_SLOT_KINDS
        if multi:
            capacity = self._slot_capacity(kind)
            owned_count = sum(1 for p in self.parts if p.kind == kind and p.owned)
            if owned_count >= capacity:
                self.message = (
                    f"Sua placa só tem {capacity} slot(s) de {CATEGORY_LABEL[kind]} — "
                    "vende um antes de comprar outro, ou troca de placa."
                )
                return
        if variant["price"] > self.money:
            self.message = f"Sem saldo pra comprar {variant['label']} ({format_money(variant['price'])})."
            return
        self.money -= variant["price"]
        fixing_mystery = kind == self.broken_kind
        if multi:
            # Pega a próxima peça livre do "pool" dessa categoria — não
            # substitui nenhuma das já instaladas, só adiciona mais uma.
            part = next(p for p in self.parts if p.kind == kind and not p.owned)
        else:
            part = self._part(kind)
            if part.locked:
                self._remove_part(part)
        self._apply_variant(part, kind, variant)
        part.owned = True
        part.deliver()
        part.pop_timer = POP_DURATION
        if fixing_mystery:
            self.broken_kind = None
            self.diagnosing = False
            self.message = f"{variant['label']} chegou! Era essa a peça com defeito — encaixa ela no lugar certo."
        else:
            self.message = f"{variant['label']} chegou! Encaixa ela no lugar certo."
        self.show_market = False

    def _sell(self, kind, variant_id=None):
        """Vende de volta pra loja uma peça que o jogador tem nessa
        categoria (instalada ou só largada na bancada), por um valor menor
        que o preço de compra (SELL_PRICE_RATIO) — uma pequena
        desvalorização, igual uma peça usada. Pra RAM/GPU (que podem ter
        várias ao mesmo tempo), `variant_id` escolhe qual delas vender."""
        if kind in MULTI_SLOT_KINDS:
            part = next(
                (p for p in self.parts if p.kind == kind and p.owned and p.variant_id == variant_id), None,
            )
        else:
            part = self._part(kind)
            if not part.owned:
                part = None
        if part is None:
            return
        refund = round(part.price * SELL_PRICE_RATIO, 2)
        if part.locked:
            self._remove_part(part)
        part.owned = False
        self.money += refund
        self.message = f"{part.label} vendida de volta por {format_money(refund)}."
        self.show_market = False

    # --- modo empresa: anunciar, propostas, venda -----------------------

    def fair_price(self):
        """Soma o preço de cada peça instalada (+ o SO) com uma margem —
        é o preço "justo" que a loja indicaria pra esse PC."""
        total = sum(p.price for p in self.parts if p.locked)
        if self.os_installed:
            total += self._variant("OS", self.os_installed)["price"]
        return round(total * BUSINESS_FAIR_MARKUP, 2)

    def _handle_sell_button(self):
        if self.for_sale:
            self.message = f"Já tá anunciado por {format_money(self.listing_price)}. Aguarde o comprador."
            return
        missing = self._missing_requirement()
        if missing:
            self.message = f"Pra anunciar, falta instalar: {missing}."
            return
        if not self.os_installed:
            self.message = "Pra anunciar, instala um sistema operacional primeiro (aba SO na loja)."
            return
        self.show_pricing = True

    def _pricing_panel_rect(self):
        w, h = self.screen_size
        return pygame.Rect(w // 2 - 240, h // 2 - 190, 480, 380)

    def _pricing_option_rects(self, panel):
        fair = self.fair_price()
        rows = []
        y = panel.y + 110
        for mult in BUSINESS_PRICE_MULTIPLIERS:
            price = round(fair * mult, 2)
            rows.append((mult, price, pygame.Rect(panel.x + 30, round(y), panel.width - 60, 50)))
            y += 60
        return rows

    def _handle_pricing_click(self, pos):
        panel = self._pricing_panel_rect()
        cancel_rect = pygame.Rect(panel.right - 50, panel.y + 14, 36, 36)
        if cancel_rect.collidepoint(pos):
            self.show_pricing = False
            return
        for _mult, price, rect in self._pricing_option_rects(panel):
            if rect.collidepoint(pos):
                self._list_for_sale(price)
                return

    def _list_for_sale(self, price):
        self.listing_price = price
        self.for_sale = True
        self.sale_elapsed = 0.0
        self.next_offer_check = random.uniform(6.0, 12.0)
        self.pending_offer = None
        self.show_pricing = False
        self.message = f"Anunciado por {format_money(price)}. Aguardando comprador..."

    def _update_sale(self, dt):
        self.sale_elapsed += dt
        fair = self.fair_price()
        ratio = self.listing_price / fair if fair > 0 else 1.0
        # Preço no "justo" (ratio=1) demora BUSINESS_BASE_WAIT segundos em
        # média; mais caro demora (bem) mais, mais barato vende quase na hora.
        expected_wait = BUSINESS_BASE_WAIT * max(0.25, ratio) ** 3
        chance = dt / max(0.5, expected_wait)
        if random.random() < chance:
            self._complete_sale(self.listing_price)
            return
        if self.sale_elapsed >= self.next_offer_check:
            self.next_offer_check = self.sale_elapsed + random.uniform(7.0, 14.0)
            frac = random.uniform(*BUSINESS_OFFER_RATIO_RANGE)
            self.pending_offer = round(self.listing_price * frac, 2)
            self.message = f"Chegou uma proposta de {format_money(self.pending_offer)}!"

    def _offer_panel_rect(self):
        w, h = self.screen_size
        return pygame.Rect(w // 2 - 240, h // 2 - 120, 480, 240)

    def _handle_offer_click(self, pos):
        panel = self._offer_panel_rect()
        accept_rect = pygame.Rect(panel.x + 40, panel.bottom - 64, 180, 44)
        decline_rect = pygame.Rect(panel.right - 220, panel.bottom - 64, 180, 44)
        if accept_rect.collidepoint(pos):
            price = self.pending_offer
            self.pending_offer = None
            self._complete_sale(price)
        elif decline_rect.collidepoint(pos):
            self.pending_offer = None
            self.message = f"Proposta recusada — continua anunciado por {format_money(self.listing_price)}."

    def _complete_sale(self, price):
        """Fecha a venda. Se o cliente tinha pedido o PC pra uma
        finalidade específica (ver `_roll_client_request`) e o benchmark
        final não bateu o mínimo que ela exige, ele entrega putasso — paga
        só uma fração (CLIENT_REQUEST_PENALTY_RATIO) do valor combinado em
        vez do valor cheio."""
        request = self.client_request
        final_score = self.performance_score()
        if request and final_score < request["min_score"]:
            paid = round(price * CLIENT_REQUEST_PENALTY_RATIO, 2)
            self.money += paid
            self.message = (
                f"O cliente queria um PC pra \"{request['label']}\" (mínimo "
                f"{request['min_score']} pontos) e esse só fez {final_score}. Ele saiu "
                f"reclamando e xingando — pagou só {format_money(paid)} dos "
                f"{format_money(price)} combinados!"
            )
        else:
            self.money += price
            self.message = f"Vendido por {format_money(price)}! Monte o próximo PC."
        self._clear_bench_for_next_build()
        if self.client_request:
            self.message += (
                f" Próximo pedido: {self.client_request['label']} "
                f"(mín. {self.client_request['min_score']} pts)."
            )

    def _beep_schedule(self, pattern):
        segments = []
        t = 0.0
        for sym in pattern:
            dur = BEEP_SHORT_DUR if sym == "S" else BEEP_LONG_DUR
            segments.append((t, t + dur, sym))
            t += dur + BEEP_GAP_DUR
        total = t + BEEP_PAUSE_DUR
        return segments, total

    def _active_beep_index(self, pattern, t):
        segments, total = self._beep_schedule(pattern)
        t = t % total
        for i, (start, end, _sym) in enumerate(segments):
            if start <= t < end:
                return i
        return -1

    def update(self, dt):
        for part in self.parts:
            if part.pop_timer > 0:
                part.pop_timer = max(0.0, part.pop_timer - dt)
        if self.powered_on:
            self.spin_time += dt
        if self.diagnosing or self.missing_error_kind is not None:
            self.beep_time += dt
        if self.missing_error_kind is not None and self._missing_requirement_kind() != self.missing_error_kind:
            # A peça que faltava foi instalada (ou outra coisa foi
            # desmontada no meio do caminho) — o código de erro não vale
            # mais, some sozinho até a próxima tentativa de ligar.
            self.missing_error_kind = None
        if self.mode == "business" and self.for_sale and self.pending_offer is None:
            self._update_sale(dt)

    # --- desenho ---------------------------------------------------------

    def _draw_glow(self, surface, center, radius):
        pulse = 0.6 + 0.4 * math.sin(self.spin_time * 4.0)
        glow = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for i in range(3):
            r = radius * (1.0 - i * 0.28)
            alpha = int(50 * pulse * (1.0 - i * 0.25))
            pygame.draw.circle(glow, (*GLOW_COLOR, alpha), (radius, radius), max(1, int(r)))
        surface.blit(glow, (center[0] - radius, center[1] - radius), special_flags=pygame.BLEND_RGBA_ADD)

    def _draw_fan_spinner(self, surface, center, radius):
        """Pá de ventoinha desenhada à parte (gira livre, sem travar nos 16
        quadros do sprite 3D) por cima do cooler, que fica parado."""
        angle0 = math.radians(self.spin_time * FAN_SPIN_SPEED)
        blades = 7
        for i in range(blades):
            a = angle0 + i * (2 * math.pi / blades)
            x2 = center[0] + radius * 0.88 * math.cos(a)
            y2 = center[1] + radius * 0.88 * math.sin(a)
            pygame.draw.line(surface, (205, 210, 215), center, (x2, y2), 3)
        pygame.draw.circle(surface, (40, 40, 46), center, max(2, int(radius * 0.22)))
        pygame.draw.circle(surface, (205, 210, 215), center, max(2, int(radius * 0.22)), 2)

    def _draw_button(self, surface, rect, label, color=(70, 70, 78)):
        pygame.draw.rect(surface, color, rect, border_radius=10)
        label_surf = self.font.render(label, True, (20, 20, 24))
        surface.blit(label_surf, label_surf.get_rect(center=rect.center))

    def _draw_beep_pattern(self, surface, pattern, pos, active_index=None):
        x, y = pos
        for i, sym in enumerate(pattern):
            w = 18 if sym == "S" else 40
            r = pygame.Rect(x, y, w, 22)
            on = active_index == i
            color = (255, 120, 60) if on else (90, 70, 60)
            pygame.draw.rect(surface, color, r, border_radius=4)
            x += w + 8

    def draw(self, surface):
        surface.blit(self.bg_sprites["desk"], (0, 0))

        board_img = self.board_sprite.frame(0, 90, self.world_scale)
        surface.blit(board_img, board_img.get_rect(center=self.board_center))

        installed_kinds = self._installed_kinds()
        for slot in self.slots:
            over = (
                self.held is not None
                and self.held.kind == slot.kind
                and self.part_rect(self.held).colliderect(slot.rect)
            )
            would_accept = over and slot.can_accept(self.held, installed_kinds)
            would_reject = over and not would_accept

            if slot.bg_sprite is not None:
                img = slot.bg_sprite.copy()
                if would_accept or would_reject:
                    tint = pygame.Surface(img.get_size(), pygame.SRCALPHA)
                    tint.fill(ACCEPT_TINT if would_accept else REJECT_TINT)
                    img.blit(tint, (0, 0))
                surface.blit(img, slot.rect.topleft)
            elif would_accept or would_reject:
                tint = pygame.Surface(slot.rect.size, pygame.SRCALPHA)
                tint.fill(ACCEPT_TINT if would_accept else REJECT_TINT)
                surface.blit(tint, slot.rect.topleft)

            if slot.kind == "COOLER":
                pass  # mesmo lugar do slot de CPU, dispensa rótulo próprio
            elif slot.kind == "RAM":
                # Acima do slot bate com as travas (uma em cada ponta) e à
                # esquerda bate com a CPU/Cooler vizinhos, então o rótulo da
                # RAM vai pro lado direito, que fica livre.
                label_surf = self.font_small.render(slot.label, True, (220, 220, 220))
                surface.blit(label_surf, (slot.rect.right + 8, slot.rect.centery - 8))
            else:
                label_surf = self.font_small.render(slot.label, True, (220, 220, 220))
                surface.blit(label_surf, (slot.rect.centerx - label_surf.get_width() // 2, slot.rect.top - 18))

        if self.powered_on:
            for part in self.parts:
                radius = GLOW_RADIUS.get(part.kind)
                if radius and part.locked:
                    self._draw_glow(surface, part.pos, radius)

        for latch in self.latches:
            latch.draw(surface)

        visible_parts = [p for p in self.parts if p.owned]
        order = sorted(visible_parts, key=lambda p: (p is self.held, p.kind == "COOLER"))
        for part in order:
            if part is self.held:
                continue
            img = self.lib.get(part.lib_name).frame(part.yaw, part.pitch, part.scale)
            rect = img.get_rect(center=part.pos)
            if part.pop_timer > 0:
                t = part.pop_timer / POP_DURATION
                bump = 1.0 + 0.18 * (1.0 - abs(t - 0.5) * 2)
                size = (max(1, int(rect.width * bump)), max(1, int(rect.height * bump)))
                img = pygame.transform.smoothscale(img, size)
                rect = img.get_rect(center=part.pos)
            surface.blit(img, rect.topleft)
            if not part.locked:
                label_surf = self.font_small.render(part.label, True, (200, 200, 200))
                surface.blit(label_surf, (rect.centerx - label_surf.get_width() // 2, rect.bottom + 2))
            if self.powered_on and part.locked and part.kind == "COOLER":
                # Só a ventoinha gira (desenho à parte) — a torre do cooler
                # fica parada, senão parece a peça se soltando do lugar.
                self._draw_fan_spinner(surface, part.pos, rect.width * 0.36)

        if self.held:
            img = self.part_image(self.held)
            rect = img.get_rect(center=self.held.pos)
            surface.blit(img, rect.topleft)

        self._draw_button(surface, self.manual_button_rect, "MANUAL (M)")
        self._draw_button(surface, self.market_button_rect, MARKET_NAME.upper())
        self._draw_button(
            surface, self.power_button_rect,
            "DESLIGAR" if self.powered_on else "LIGAR PC",
            (80, 200, 110) if self.powered_on else (70, 70, 78),
        )
        if self.mode == "business":
            sell_label = f"ANUNCIADO" if self.for_sale else "ANUNCIAR"
            self._draw_button(
                surface, self.sell_button_rect, sell_label,
                (255, 200, 40) if not self.for_sale else (90, 90, 60),
            )
        self._draw_button(surface, self.config_button_rect, "CONFIG (C)", (70, 90, 110))
        self._draw_button(surface, self.ranking_button_rect, "RANKING (V)", (70, 90, 110))

        if self.diagnosing and self.broken_kind is not None:
            pattern = BEEP_CODES[self.broken_kind]
            active = self._active_beep_index(pattern, self.beep_time)
            self._draw_beep_pattern(surface, pattern, (self.power_button_rect.x, self.power_button_rect.bottom + 14), active)
        elif self.missing_error_kind is not None:
            pattern = BEEP_CODES[self.missing_error_kind]
            active = self._active_beep_index(pattern, self.beep_time)
            label_surf = self.font_small.render(
                f"Falta: {CATEGORY_LABEL[self.missing_error_kind]}", True, (255, 150, 90),
            )
            surface.blit(label_surf, (self.power_button_rect.x, self.power_button_rect.bottom + 10))
            self._draw_beep_pattern(
                surface, pattern, (self.power_button_rect.x, self.power_button_rect.bottom + 32), active,
            )

        height = surface.get_height()
        draw_w, cap_w = self._total_draw(), self._psu_capacity()
        board = self._variant("PLACA", self.board_variant_id)
        os_label = self._variant("OS", self.os_installed)["label"] if self.os_installed else "nenhum"
        status = (
            f"Carteira: {format_money(self.money)}   |   "
            f"Consumo: {draw_w:.0f}W / {cap_w:.0f}W   |   "
            f"Placa: {board['label']} ({SOCKET_LABEL[board['socket']]})   |   "
            f"SO: {os_label}"
        )
        if self.mode == "business" and self.client_request:
            status += f"   |   Pedido: {self.client_request['label']} (mín. {self.client_request['min_score']} pts)"
        if self.mode == "business" and self.for_sale:
            status += f"   |   Anunciado: {format_money(self.listing_price)}"
        surface.blit(self.font.render(status, True, TEXT_COLOR), (20, height - 60))
        surface.blit(self.font.render(self.message, True, MSG_COLOR), (20, height - 34))
        hint = "Clique numa peça instalada pra tirar | Q/E ou roda do mouse = girar | R = reiniciar | ESC = voltar ao menu"
        surface.blit(self.font_small.render(hint, True, HINT_COLOR), (20, 20))

        if self.show_manual:
            self._draw_manual(surface)
        if self.show_market:
            self._draw_market(surface)
        if self.show_story:
            self._draw_story(surface)
        if self.show_pricing:
            self._draw_pricing(surface)
        if self.pending_offer is not None:
            self._draw_offer(surface)
        if self.show_benchmark:
            self._draw_benchmark(surface)
        if self.show_config:
            self._draw_config(surface)
        if self.show_ranking:
            self._draw_ranking(surface)

    def _draw_manual(self, surface):
        w, h = self.screen_size
        panel = pygame.Rect(w // 2 - 260, 60, 520, 680)
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 160))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (32, 30, 36), panel, border_radius=14)
        pygame.draw.rect(surface, (90, 90, 100), panel, 2, border_radius=14)

        title = self.font_big.render("Manual de bipes", True, (235, 235, 240))
        surface.blit(title, (panel.x + 24, panel.y + 18))
        hint = self.font_small.render("curto = quadrado fino | longo = quadrado largo", True, (180, 180, 185))
        surface.blit(hint, (panel.x + 24, panel.y + 54))

        top = panel.y + 90
        step = (panel.bottom - 40 - top) / len(MANUAL_ORDER)
        y = top
        for kind in MANUAL_ORDER:
            label_surf = self.font.render(CATEGORY_LABEL[kind], True, (220, 220, 225))
            surface.blit(label_surf, (panel.x + 24, y))
            self._draw_beep_pattern(surface, BEEP_CODES[kind], (panel.x + 220, y + 2))
            y += step

        close_hint = self.font_small.render("Clique em qualquer lugar (ou ESC/M) pra fechar", True, (170, 170, 175))
        surface.blit(close_hint, (panel.x + 24, panel.bottom - 34))

    def _draw_config(self, surface):
        """Painel só de leitura com a configuração atual do PC — cada
        categoria (ou "— não instalado —") e o consumo total, pra não
        precisar ficar lendo a barra de status apertada lá embaixo."""
        w, h = self.screen_size
        panel = pygame.Rect(w // 2 - 260, 60, 520, 680)
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 160))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (32, 30, 36), panel, border_radius=14)
        pygame.draw.rect(surface, (90, 90, 100), panel, 2, border_radius=14)

        title = self.font_big.render("Configuração atual", True, (235, 235, 240))
        surface.blit(title, (panel.x + 24, panel.y + 18))

        board = self._variant("PLACA", self.board_variant_id)
        rows = [("Placa-mãe", f"{board['label']} ({SOCKET_LABEL[board['socket']]})")]
        for kind in PART_ORDER:
            if kind in MULTI_SLOT_KINDS:
                capacity = self._slot_capacity(kind)
                owned_parts = [p for p in self.parts if p.kind == kind and p.owned]
                header = f"{CATEGORY_LABEL[kind]} ({len(owned_parts)}/{capacity} slots)"
                if not owned_parts:
                    rows.append((header, "— não instalado —"))
                else:
                    for i, part in enumerate(owned_parts, start=1):
                        status = "" if part.locked else " (fora do encaixe)"
                        label = header if i == 1 else ""
                        rows.append((label, f"{part.label} — {part.detail}{status}"))
            else:
                part = self._part(kind)
                if part.owned:
                    status = "" if part.locked else " (fora do encaixe)"
                    rows.append((CATEGORY_LABEL[kind], f"{part.label} — {part.detail}{status}"))
                else:
                    rows.append((CATEGORY_LABEL[kind], "— não instalado —"))
        os_label = self._variant("OS", self.os_installed)["label"] if self.os_installed else "nenhum (sem benchmark)"
        rows.append(("Sistema", os_label))
        if self.mode == "business" and self.client_request:
            rows.append((
                "Pedido do cliente",
                f"{self.client_request['label']} (mín. {self.client_request['min_score']} pontos)",
            ))

        top = panel.y + 66
        step = (panel.bottom - 94 - top) / len(rows)
        y = top
        for label, value in rows:
            label_surf = self.font_small.render(label, True, (170, 200, 220))
            surface.blit(label_surf, (panel.x + 24, y))
            value_surf = self.font.render(value, True, (225, 225, 230))
            surface.blit(value_surf, (panel.x + 170, y - 3))
            y += step

        draw_w, cap_w = self._total_draw(), self._psu_capacity()
        power_surf = self.font_small.render(
            f"Consumo: {draw_w:.0f}W / {cap_w:.0f}W fornecidos pela fonte", True, (200, 200, 205),
        )
        surface.blit(power_surf, (panel.x + 24, panel.bottom - 64))

        close_hint = self.font_small.render("Clique em qualquer lugar (ou ESC/C) pra fechar", True, (170, 170, 175))
        surface.blit(close_hint, (panel.x + 24, panel.bottom - 34))

    def _draw_ranking(self, surface):
        """Painel com os MAX_HIGHSCORES maiores benchmarks já feitos
        (persistidos em disco — ver HIGHSCORES_PATH), do melhor pro pior."""
        w, h = self.screen_size
        panel = pygame.Rect(w // 2 - 280, 80, 560, 620)
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 170))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (30, 28, 34), panel, border_radius=14)
        pygame.draw.rect(surface, GLOW_COLOR, panel, 2, border_radius=14)

        title = self.font_big.render("Ranking de benchmark", True, GLOW_COLOR)
        surface.blit(title, (panel.x + 24, panel.y + 18))

        if not self.highscores:
            empty_surf = self.font.render(
                "Nenhum benchmark registrado ainda.", True, (190, 190, 195),
            )
            surface.blit(empty_surf, (panel.x + 24, panel.y + 80))
            hint_surf = self.font_small.render(
                "Instala um sistema operacional e liga um PC pra entrar no ranking.",
                True, (170, 170, 175),
            )
            surface.blit(hint_surf, (panel.x + 24, panel.y + 112))
        else:
            top = panel.y + 76
            step = min(54.0, max(34.0, (panel.bottom - 60 - top) / len(self.highscores)))
            y = top
            for i, entry in enumerate(self.highscores, start=1):
                rank_color = (255, 210, 60) if i == 1 else (200, 200, 205)
                rank_surf = self.font.render(f"#{i}", True, rank_color)
                surface.blit(rank_surf, (panel.x + 24, y))
                score_surf = self.font.render(str(entry.get("score", 0)), True, (235, 235, 240))
                surface.blit(score_surf, (panel.x + 84, y))
                detail_surf = self.font_small.render(
                    f"{entry.get('config', '')} · {entry.get('mode', '')} · {entry.get('when', '')}",
                    True, (170, 200, 220),
                )
                surface.blit(detail_surf, (panel.x + 170, y + 4))
                y += step

        close_hint = self.font_small.render("Clique em qualquer lugar (ou ESC/V) pra fechar", True, (170, 170, 175))
        surface.blit(close_hint, (panel.x + 24, panel.bottom - 34))

    def _draw_market(self, surface):
        w, h = self.screen_size
        panel = self._market_panel_rect()
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 160))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (26, 30, 34), panel, border_radius=14)
        pygame.draw.rect(surface, (255, 200, 40), panel, 3, border_radius=14)

        title = self.font_big.render(MARKET_NAME, True, (255, 200, 40))
        surface.blit(title, (panel.x + 20, panel.y + 14))
        board = self._variant("PLACA", self.board_variant_id)
        board_surf = self.font_small.render(
            f"Placa atual: {board['label']} ({SOCKET_LABEL[board['socket']]})", True, (200, 200, 205),
        )
        surface.blit(board_surf, (panel.x + 220, panel.y + 24))
        close_rect = pygame.Rect(panel.right - 50, panel.y + 14, 36, 36)
        pygame.draw.rect(surface, (60, 60, 66), close_rect, border_radius=8)
        x_surf = self.font.render("X", True, (230, 230, 230))
        surface.blit(x_surf, x_surf.get_rect(center=close_rect.center))

        for kind, rect in self._market_tab_rects(panel):
            active = kind == self.market_tab
            pygame.draw.rect(surface, (255, 200, 40) if active else (48, 52, 58), rect, border_radius=6)
            label_surf = self.font_small.render(MARKET_TAB_LABEL.get(kind, CATEGORY_LABEL[kind]), True, (30, 26, 10) if active else (200, 200, 205))
            surface.blit(label_surf, label_surf.get_rect(center=rect.center))

        if self.market_tab == "PLACA":
            current_id = self.board_variant_id
        elif self.market_tab == "OS":
            current_id = self.os_installed
        else:
            current_id = None
        # Placa e SO não "vendem" aqui (a placa é a bancada, o SO é só
        # software instalado na hora) — só peças físicas (CPU, RAM, GPU...).
        sellable_tab = self.market_tab not in ("PLACA", "OS")
        # RAM/GPU podem ter mais de uma instalada (às vezes de variantes
        # diferentes) — usam +/- em vez de um botão Comprar/Vender só.
        multi_tab = self.market_tab in MULTI_SLOT_KINDS
        if multi_tab:
            capacity = self._slot_capacity(self.market_tab)
            total_owned = sum(1 for p in self.parts if p.kind == self.market_tab and p.owned)
            slots_surf = self.font_small.render(
                f"Slots: {total_owned}/{capacity} usados nessa placa", True, (200, 200, 205),
            )
            surface.blit(slots_surf, (panel.x + 220, panel.y + 24))

        for variant, rect in self._market_row_rects(panel):
            owned_qty = self._owned_count(self.market_tab, variant["id"]) if sellable_tab else 0
            is_current = (owned_qty > 0) if multi_tab else (variant["id"] == current_id)
            is_sell_row = is_current and sellable_tab and not multi_tab
            incompatible = self.market_tab == "CPU" and variant["socket"] != self.board_socket()
            if is_current:
                bg = (52, 62, 50)
            elif incompatible:
                bg = (56, 38, 38)
            else:
                bg = (38, 42, 48)
            pygame.draw.rect(surface, bg, rect, border_radius=10)
            detail_color = (210, 140, 140) if incompatible else (160, 210, 170)
            two_lines = rect.height >= 46
            if two_lines:
                label_surf = self.font.render(variant["label"], True, (230, 230, 230))
                surface.blit(label_surf, (rect.x + 14, rect.y + 5))
                detail_surf = self.font_small.render(variant["detail"], True, detail_color)
                surface.blit(detail_surf, (rect.x + 14, rect.y + rect.height - 22))
            else:
                line_surf = self.font_small.render(
                    f"{variant['label']} · {variant['detail']}", True,
                    (225, 190, 190) if incompatible else (225, 225, 230),
                )
                surface.blit(line_surf, (rect.x + 12, rect.centery - line_surf.get_height() // 2))

            if multi_tab:
                price_surf = self.font_small.render(format_money(variant["price"]), True, (150, 220, 160))
                surface.blit(price_surf, (rect.right - 210, rect.centery - price_surf.get_height() // 2 - 9))
                if owned_qty > 0:
                    qty_surf = self.font_small.render(f"você tem: {owned_qty}", True, (160, 210, 170))
                    surface.blit(qty_surf, (rect.right - 210, rect.centery - price_surf.get_height() // 2 + 9))
                btn_h = min(32, rect.height - 6)
                plus_rect = pygame.Rect(rect.right - 46, rect.centery - btn_h // 2, 36, btn_h)
                minus_rect = pygame.Rect(rect.right - 90, rect.centery - btn_h // 2, 36, btn_h)
                can_buy = total_owned < capacity
                pygame.draw.rect(surface, (255, 200, 40) if can_buy else (70, 70, 74), plus_rect, border_radius=6)
                plus_surf = self.font.render("+", True, (30, 26, 10) if can_buy else (140, 140, 144))
                surface.blit(plus_surf, plus_surf.get_rect(center=plus_rect.center))
                pygame.draw.rect(surface, (225, 110, 90) if owned_qty > 0 else (70, 70, 74), minus_rect, border_radius=6)
                minus_surf = self.font.render("–", True, (30, 10, 10) if owned_qty > 0 else (140, 140, 144))
                surface.blit(minus_surf, minus_surf.get_rect(center=minus_rect.center))
                continue

            if is_sell_row:
                refund = round(variant["price"] * SELL_PRICE_RATIO, 2)
                price_surf = self.font_small.render(f"Vende: {format_money(refund)}", True, (235, 170, 120))
            else:
                price_surf = self.font_small.render(format_money(variant["price"]), True, (150, 220, 160))
            surface.blit(price_surf, (rect.right - 210, rect.centery - price_surf.get_height() // 2))

            buy_h = min(36, rect.height - 6)
            buy_rect = pygame.Rect(rect.right - 110, rect.centery - buy_h // 2, 94, buy_h)
            if is_sell_row:
                pygame.draw.rect(surface, (225, 110, 90), buy_rect, border_radius=8)
                buy_label = self.font_small.render("Vender", True, (30, 10, 10))
            else:
                pygame.draw.rect(surface, (255, 200, 40), buy_rect, border_radius=8)
                buy_label = self.font_small.render("Comprar", True, (30, 26, 10))
            surface.blit(buy_label, buy_label.get_rect(center=buy_rect.center))

    def _wrap_text(self, font, text, max_width):
        words = text.split(" ")
        lines, current = [], ""
        for word in words:
            trial = (current + " " + word).strip()
            if font.size(trial)[0] > max_width:
                lines.append(current)
                current = word
            else:
                current = trial
        if current:
            lines.append(current)
        return lines

    def _draw_story(self, surface):
        w, h = self.screen_size
        panel = pygame.Rect(w // 2 - 280, 150, 560, 380)
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (32, 30, 36), panel, border_radius=14)
        pygame.draw.rect(surface, (90, 90, 100), panel, 2, border_radius=14)

        if self.mode == "business":
            title = self.font_big.render("Monte e venda PCs", True, (235, 235, 240))
            surface.blit(title, (panel.x + 24, panel.y + 20))
            body = (
                "Você abriu uma lojinha de montagem. Compra as peças na "
                f"{MARKET_NAME}, monta um PC que ligue, instala um sistema "
                "operacional e anuncia pra vender. Quanto mais caro em cima "
                "do preço justo, mais demora (ou chega uma proposta mais "
                "baixa) — barato demais vende quase na hora. Cada cliente "
                "pede o PC pra uma finalidade específica, com um benchmark "
                "mínimo — se o PC não bater isso, ele entrega mal-humorado "
                "e paga bem menos do que o combinado."
            )
            lines = self._wrap_text(self.font, body, panel.width - 48)
            y = panel.y + 74
            for line in lines:
                surface.blit(self.font.render(line, True, (220, 220, 225)), (panel.x + 24, y))
                y += 30
            y += 10
            if self.client_request:
                request_surf = self.font_small.render(
                    f"Esse cliente quer: {self.client_request['label']} "
                    f"(benchmark mínimo: {self.client_request['min_score']} pontos).",
                    True, (160, 210, 220),
                )
                surface.blit(request_surf, (panel.x + 24, y))
                y += 24
            money_surf = self.font_small.render(
                f"Você começa com {format_money(self.money)}.", True, (255, 200, 40),
            )
            surface.blit(money_surf, (panel.x + 24, y))
        else:
            title = self.font_big.render("Novo serviço chegou", True, (235, 235, 240))
            surface.blit(title, (panel.x + 24, panel.y + 20))
            lines = self._wrap_text(self.font, self.story_text, panel.width - 48)
            y = panel.y + 74
            for line in lines:
                surface.blit(self.font.render(line, True, (220, 220, 225)), (panel.x + 24, y))
                y += 30
            y += 14
            fee_surf = self.font_small.render(
                f"O cliente paga {format_money(REPAIR_FEE)} quando o PC ligar de novo.",
                True, (150, 220, 160),
            )
            surface.blit(fee_surf, (panel.x + 24, y))
            y += 26
            money_surf = self.font_small.render(
                f"Você começa com {format_money(self.money)} pra comprar a peça certa na {MARKET_NAME}.",
                True, (255, 200, 40),
            )
            surface.blit(money_surf, (panel.x + 24, y))

        hint = self.font_small.render("Clique em qualquer lugar pra começar", True, (170, 170, 175))
        surface.blit(hint, (panel.x + 24, panel.bottom - 34))

    def _draw_pricing(self, surface):
        w, h = self.screen_size
        panel = self._pricing_panel_rect()
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (32, 30, 36), panel, border_radius=14)
        pygame.draw.rect(surface, (255, 200, 40), panel, 2, border_radius=14)

        title = self.font_big.render("Por quanto anunciar?", True, (235, 235, 240))
        surface.blit(title, (panel.x + 24, panel.y + 16))
        fair_surf = self.font_small.render(
            f"Preço justo (custo das peças + margem): {format_money(self.fair_price())}",
            True, (180, 180, 185),
        )
        surface.blit(fair_surf, (panel.x + 24, panel.y + 52))

        if self.client_request:
            score_now = self.performance_score()
            meets = score_now >= self.client_request["min_score"]
            warn_text = (
                f"Benchmark atual: {score_now} pontos — pedido: "
                f"{self.client_request['label']} (mín. {self.client_request['min_score']})."
            )
            if not meets:
                warn_text += " Abaixo do mínimo — o cliente vai reclamar e pagar bem menos!"
            warn_surf = self.font_small.render(warn_text, True, (150, 220, 160) if meets else (255, 140, 100))
            surface.blit(warn_surf, (panel.x + 24, panel.y + 76))

        close_rect = pygame.Rect(panel.right - 50, panel.y + 14, 36, 36)
        pygame.draw.rect(surface, (60, 60, 66), close_rect, border_radius=8)
        surface.blit(self.font.render("X", True, (230, 230, 230)), self.font.render("X", True, (230, 230, 230)).get_rect(center=close_rect.center))

        labels = {0.85: "Baratinho (vende rápido)", 1.0: "Preço justo", 1.2: "Com lucro", 1.5: "Caríssimo (demora)"}
        for mult, price, rect in self._pricing_option_rects(panel):
            pygame.draw.rect(surface, (44, 48, 54), rect, border_radius=10)
            label_surf = self.font.render(f"{format_money(price)}", True, (230, 230, 230))
            surface.blit(label_surf, (rect.x + 16, rect.y + 6))
            detail_surf = self.font_small.render(labels.get(mult, ""), True, (160, 210, 170))
            surface.blit(detail_surf, (rect.x + 16, rect.y + 28))

    def _draw_offer(self, surface):
        w, h = self.screen_size
        panel = self._offer_panel_rect()
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (32, 30, 36), panel, border_radius=14)
        pygame.draw.rect(surface, (255, 200, 40), panel, 2, border_radius=14)

        title = self.font_big.render("Proposta de compra!", True, (235, 235, 240))
        surface.blit(title, (panel.x + 24, panel.y + 16))
        msg = self.font.render(
            f"Alguém ofereceu {format_money(self.pending_offer)} (anunciado por {format_money(self.listing_price)}).",
            True, (220, 220, 225),
        )
        surface.blit(msg, (panel.x + 24, panel.y + 70))

        accept_rect = pygame.Rect(panel.x + 40, panel.bottom - 64, 180, 44)
        decline_rect = pygame.Rect(panel.right - 220, panel.bottom - 64, 180, 44)
        pygame.draw.rect(surface, (90, 200, 110), accept_rect, border_radius=8)
        pygame.draw.rect(surface, (90, 90, 96), decline_rect, border_radius=8)
        a_label = self.font.render("Aceitar", True, (20, 24, 20))
        surface.blit(a_label, a_label.get_rect(center=accept_rect.center))
        d_label = self.font.render("Recusar", True, (230, 230, 230))
        surface.blit(d_label, d_label.get_rect(center=decline_rect.center))

    def _draw_benchmark(self, surface):
        w, h = self.screen_size
        panel = pygame.Rect(w // 2 - 260, 110, 520, 460)
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (26, 32, 36), panel, border_radius=14)
        pygame.draw.rect(surface, GLOW_COLOR, panel, 2, border_radius=14)

        title = self.font_big.render("Benchmark GM OS", True, GLOW_COLOR)
        surface.blit(title, (panel.x + 24, panel.y + 20))
        if self._last_benchmark_is_record:
            badge = self.font.render("NOVO RECORDE!", True, (255, 210, 60))
            surface.blit(badge, (panel.right - badge.get_width() - 20, panel.y + 26))
        score_surf = pygame.font.SysFont("Arial", 48, bold=True).render(str(self.benchmark_score), True, (255, 255, 255))
        surface.blit(score_surf, (panel.x + 24, panel.y + 64))
        pts_surf = self.font_small.render("pontos", True, (180, 180, 185))
        surface.blit(pts_surf, (panel.x + 28 + score_surf.get_width(), panel.y + 98))

        best_score = self.highscores[0]["score"] if self.highscores else self.benchmark_score
        best_surf = self.font_small.render(f"Maior já feito no ranking: {best_score} pontos", True, (180, 200, 215))
        surface.blit(best_surf, (panel.x + 24, panel.y + 122))

        y = panel.y + 164
        surface.blit(self.font.render("Indicado para:", True, (220, 220, 225)), (panel.x + 24, y))
        y += 34
        for use in self.performance_uses(self.benchmark_score):
            surface.blit(self.font_small.render(f"- {use}", True, (160, 210, 220)), (panel.x + 32, y))
            y += 26

        hint = self.font_small.render("Clique em qualquer lugar pra fechar", True, (170, 170, 175))
        surface.blit(hint, (panel.x + 24, panel.bottom - 34))
