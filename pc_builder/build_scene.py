"""Cena de montagem: o PC do cliente já chega montado (CPU, Cooler, RAM,
GPU, SSD, HD e Fonte, cada um no seu encaixe da placa-mãe ou baia do
gabinete). Clique numa peça instalada pra tirar ela (quem depende dela sai
junto, tipo o Cooler da CPU); arraste uma peça solta até um encaixe pra
encaixar — ela só entra alinhada (gire com Q/E ou roda do mouse) e com as
travas certas abertas (CPU e RAM). Uma peça largada fora de um encaixe fica
exatamente onde foi solta, sem voltar sozinha pra lugar nenhum.

Toda partida sorteia uma peça "com defeito de fábrica": quando aperta
LIGAR PC com tudo montado, se a peça com defeito ainda não foi trocada, o PC
não liga — mostra um padrão de bipes (curto/longo) em vez de ligar. O
jogador confere o manual (livro de bipes) pra descobrir qual peça é, compra
uma nova na lojinha e tenta ligar de novo."""

import math
import os
import random

import pygame

from entities import Latch, Part, Slot
from pc_sprites import SpriteLibrary
from sprites import build_sprites

FRAMES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "frames")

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
}

BOARD_POS = (50, 40)
BOARD_DISPLAY = 560  # tamanho (px) do quadro da placa-mãe na tela
BAY_POS = (900, 80)
BAY_GAP = 22
# Onde uma peça comprada chega (e onde cada Part "nasce" antes do layout
# instalar tudo): um cantinho vazio da mesa. Só um ponto — as peças agora
# sempre desenham em escala real (não tem mais ícone pequeno de bandeja), e
# uma GPU ou Fonte em escala real não cabe numa grade apertada sem invadir
# o vizinho.
DELIVERY_POS = (700, 690)

FAN_SPIN_SPEED = 480.0  # graus/segundo do desenho da ventoinha (giro suave, não travado em 22.5°)
GLOW_COLOR = (130, 225, 255)

# kind -> nome na biblioteca de sprites, yaw ao encaixar certo, rótulo.
# Trava e dependência de cada encaixe são bem específicas (onde fica, com
# que outro encaixe se parece) e continuam montadas à mão em _build_layout.
PART_DEFS = {
    "CPU": dict(lib="processador", install_yaw=0.0, label="CPU"),
    "COOLER": dict(lib="cooler", install_yaw=0.0, label="Cooler"),
    "RAM": dict(lib="memoria_ram", install_yaw=90.0, label="RAM"),
    "GPU": dict(lib="placa_de_video", install_yaw=0.0, label="GPU"),
    "SSD": dict(lib="ssd", install_yaw=0.0, label="SSD"),
    "HDD": dict(lib="hd", install_yaw=0.0, label="HD"),
    "PSU": dict(lib="fonte", install_yaw=0.0, label="Fonte"),
}
PART_ORDER = ["CPU", "COOLER", "RAM", "GPU", "SSD", "HDD", "PSU"]

# Peças que ganham um brilho por trás quando o PC está ligado, com um raio
# fixo por tipo (não pelo tamanho do quadro — a GPU tem um quadro enorme
# cheio de margem transparente, um brilho proporcional a ele ficaria gigante).
GLOW_RADIUS = {"CPU": 46, "RAM": 40, "COOLER": 50, "GPU": 70}

# Padrão de bipes (curto/longo) de cada peça quando ela é a "com defeito".
# Fictício (a placa é "GAMING MASTER", não uma BIOS real) mas cada peça tem
# um padrão único, igual uma tabela de bipes de verdade.
BEEP_CODES = {
    "CPU": ("L",),
    "RAM": ("S", "S"),
    "GPU": ("S", "S", "S"),
    "PSU": ("L", "S"),
    "HDD": ("L", "L"),
    "SSD": ("S", "L"),
    "COOLER": ("L", "L", "L"),
}
BEEP_SHORT_DUR = 0.3
BEEP_LONG_DUR = 0.65
BEEP_GAP_DUR = 0.22
BEEP_PAUSE_DUR = 1.4

MARKET_NAME = "GM Market"
MARKET_PRICES = {
    "CPU": 180.0, "COOLER": 60.0, "RAM": 90.0,
    "GPU": 220.0, "SSD": 95.0, "HDD": 70.0, "PSU": 110.0,
}

START_MONEY = 250.0  # quanto o jogador tem pra comprar peça(s) no início do serviço
REPAIR_FEE = 150.0  # quanto o cliente paga quando o PC volta a ligar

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
    def __init__(self, on_back_to_menu):
        self.on_back_to_menu = on_back_to_menu
        self.font = pygame.font.SysFont("Arial", 20)
        self.font_small = pygame.font.SysFont("Arial", 15)
        self.font_big = pygame.font.SysFont("Arial", 26, bold=True)

        width, height = pygame.display.get_surface().get_size()
        self.screen_size = (width, height)
        self.bg_sprites = build_sprites(width, height)
        self.lib = SpriteLibrary(FRAMES_DIR)
        self.board_sprite = self.lib.get("placa_mae")

        self.world_scale = BOARD_DISPLAY / self.board_sprite.size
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
        self.broken_kind = None
        self.money = 0.0
        self.story_text = ""
        self.fee_awarded = False
        self._build_layout()
        self._start_new_case()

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
        cpu_rect = self.anchor_rect("soquete_cpu")
        # Trava única (a alavanca do soquete), no canto onde ficaria na vida
        # real — a arte só desenha os 4 pinos de canto, sem alavanca própria.
        cpu_latch = Latch(pygame.Rect(cpu_rect.right - 6, cpu_rect.top - 6, 26, 26))
        cpu_slot = Slot("CPU", cpu_rect, latches=[cpu_latch], label="CPU")
        cooler_slot = Slot("COOLER", cpu_rect.inflate(24, 24), depends_on="CPU", label="Cooler")

        ram_rect = self.anchor_rect("slot_ram_1")
        # A arte da placa já desenha um clipe em cada PONTA do slot — as
        # travas ficam exatamente em cima desses dois clipes, não só de um
        # lado, e as duas precisam estar abertas pra RAM entrar.
        ram_latch_top = Latch(pygame.Rect(ram_rect.centerx - 10, ram_rect.top - 10, 20, 20))
        ram_latch_bottom = Latch(pygame.Rect(ram_rect.centerx - 10, ram_rect.bottom - 10, 20, 20))
        ram_slot = Slot("RAM", ram_rect, latches=[ram_latch_top, ram_latch_bottom], label="RAM")

        gpu_slot = Slot("GPU", self.anchor_rect("pcie_x16_1"), label="GPU")

        self.slots = [cpu_slot, cooler_slot, ram_slot, gpu_slot]
        self.latches = [cpu_latch, ram_latch_top, ram_latch_bottom]

        # HD, SSD (SATA, igual o HD — não é M.2) e Fonte não ficam na placa:
        # cada um tem sua baia (pixel art) empilhada nessa coluna.
        s = self.bg_sprites
        bx, by = BAY_POS
        hdd_bay_rect = s["hdd_bay"].get_rect(topleft=(bx, by))
        by += hdd_bay_rect.height + BAY_GAP
        ssd_bay_rect = s["ssd_bay"].get_rect(topleft=(bx, by))
        by += ssd_bay_rect.height + BAY_GAP
        psu_bay_rect = s["psu_bay"].get_rect(topleft=(bx, by))
        by += psu_bay_rect.height + BAY_GAP

        self.slots += [
            Slot("HDD", hdd_bay_rect, label="HD", bg_sprite=s["hdd_bay"]),
            Slot("SSD", ssd_bay_rect, label="SSD", bg_sprite=s["ssd_bay"]),
            Slot("PSU", psu_bay_rect, label="Fonte", bg_sprite=s["psu_bay"]),
        ]

        # Largura 160 de propósito: a coluna 1 da bandeja fica em x=1080, e
        # esses botões não podem alcançar lá (senão roubam o clique da peça).
        self.manual_button_rect = pygame.Rect(bx, by, 160, 40)
        self.market_button_rect = pygame.Rect(bx, by + 48, 160, 40)
        self.power_button_rect = pygame.Rect(bx, by + 96, 160, 44)

        self.parts = []
        for kind in PART_ORDER:
            d = PART_DEFS[kind]
            self.parts.append(Part(
                kind, d["lib"], DELIVERY_POS, d["label"], self.scale_for(d["lib"]),
                install_yaw=d["install_yaw"],
            ))
        self._install_all_parts()

    def _install_all_parts(self):
        """O PC do cliente chega com tudo já montado: cada peça nasce direto
        no seu encaixe, travada."""
        for part in self.parts:
            slot = next(s for s in self.slots if s.kind == part.kind)
            part.pos = list(slot.rect.center)
            part.yaw = part.install_yaw
            part.pitch = part.install_pitch
            part.locked = True
            part.dragging = False
            part.pop_timer = 0.0
            slot.filled = True

    def _roll_broken_part(self):
        self.broken_kind = random.choice(PART_ORDER)

    def _start_new_case(self):
        """Sorteia a peça com defeito e a historinha de um novo serviço, e
        reseta a carteira pro valor inicial."""
        self._roll_broken_part()
        self.story_text = random.choice(STORY_SCENARIOS)
        self.money = START_MONEY
        self.fee_awarded = False
        self.show_story = True

    def reset(self):
        for slot in self.slots:
            slot.filled = False
        for latch in self.latches:
            latch.open = False
        self._install_all_parts()
        self.held = None
        self.powered_on = False
        self.diagnosing = False
        self.show_manual = False
        self.show_market = False
        self._start_new_case()
        self.message = "Reiniciado."

    # --- eventos -------------------------------------------------------

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.reset()
            elif event.key == pygame.K_ESCAPE:
                if self.show_story or self.show_manual or self.show_market:
                    self.show_story = False
                    self.show_manual = False
                    self.show_market = False
                else:
                    self.on_back_to_menu()
            elif event.key == pygame.K_m:
                self.show_manual = not self.show_manual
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
        if self.show_market:
            self._handle_market_click(pos)
            return
        if self.show_manual:
            self.show_manual = False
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
        for latch in self.latches:
            if latch.rect.collidepoint(mx, my):
                latch.toggle()
                self.message = "Trava aberta." if latch.open else "Trava fechada."
                return
        for part in reversed(self.parts):
            if not self.part_hit(part, (mx, my)):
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
            if all(s.filled for s in self.slots):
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

    def _missing_requirement(self):
        for kind in PART_ORDER:
            slot = next(s for s in self.slots if s.kind == kind)
            if not slot.filled:
                return PART_DEFS[kind]["label"]
        return None

    def _toggle_power(self):
        if self.powered_on:
            self.powered_on = False
            self.message = "PC desligado."
            return
        missing = self._missing_requirement()
        if missing:
            self.message = f"Pra ligar, falta instalar: {missing}."
            return
        if self.broken_kind is not None:
            self.diagnosing = True
            self.beep_time = 0.0
            self.message = "O PC apita e não liga! Confira o padrão e o manual (botão Manual ou M)."
            return
        self.diagnosing = False
        self.powered_on = True
        if self.fee_awarded:
            self.message = "PC ligado! Tudo funcionando."
        else:
            self.fee_awarded = True
            self.money += REPAIR_FEE
            self.message = f"PC ligado! Cliente satisfeito — você ganhou {format_money(REPAIR_FEE)}."

    def _market_items(self):
        y = 170
        items = []
        for kind in PART_ORDER:
            rect = pygame.Rect(self.screen_size[0] // 2 - 260, y, 520, 64)
            items.append((kind, rect))
            y += 74
        return items

    def _handle_market_click(self, pos):
        close_rect = pygame.Rect(self.screen_size[0] // 2 + 220, 100, 40, 40)
        if close_rect.collidepoint(pos):
            self.show_market = False
            return
        for kind, rect in self._market_items():
            buy_rect = pygame.Rect(rect.right - 120, rect.y + 12, 100, 40)
            if buy_rect.collidepoint(pos):
                self._buy_part(kind)
                return

    def _buy_part(self, kind):
        price = MARKET_PRICES[kind]
        if price > self.money:
            self.message = f"Sem saldo pra comprar {PART_DEFS[kind]['label']} ({format_money(price)})."
            return
        self.money -= price
        part = next(p for p in self.parts if p.kind == kind)
        if kind == self.broken_kind:
            self.broken_kind = None
            self.diagnosing = False
            if part.locked:
                self._remove_part(part)
            # A peça nova chega ali na bancada (canto direito), pronta pra
            # ser encaixada — não onde a quebrada ficou largada.
            part.deliver()
            part.pop_timer = POP_DURATION
            self.message = f"{PART_DEFS[kind]['label']} novo chegou! Encaixa ele no lugar certo."
        else:
            self.message = f"Comprou {PART_DEFS[kind]['label']} ({format_money(price)}), mas essa aqui já tava boa."
        self.show_market = False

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
        if self.diagnosing:
            self.beep_time += dt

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
            parts_by_kind = {p.kind: p for p in self.parts}
            for kind, radius in GLOW_RADIUS.items():
                part = parts_by_kind.get(kind)
                if part and part.locked:
                    self._draw_glow(surface, part.pos, radius)

        for latch in self.latches:
            latch.draw(surface)

        order = sorted(self.parts, key=lambda p: (p is self.held, p.kind == "COOLER"))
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

        if self.diagnosing and self.broken_kind is not None:
            pattern = BEEP_CODES[self.broken_kind]
            active = self._active_beep_index(pattern, self.beep_time)
            self._draw_beep_pattern(surface, pattern, (self.power_button_rect.x, self.power_button_rect.bottom + 14), active)

        height = surface.get_height()
        installed = sum(1 for s in self.slots if s.filled)
        status = f"Instalado: {installed}/{len(self.slots)}   |   Carteira: {format_money(self.money)}"
        surface.blit(self.font.render(status, True, TEXT_COLOR), (20, height - 60))
        surface.blit(self.font.render(self.message, True, MSG_COLOR), (20, height - 34))
        surface.blit(
            self.font_small.render(
                "Clique numa peça instalada pra tirar | Q/E ou roda do mouse = girar | "
                "R = reiniciar | ESC = voltar ao menu",
                True, HINT_COLOR,
            ),
            (20, 20),
        )

        if self.show_manual:
            self._draw_manual(surface)
        if self.show_market:
            self._draw_market(surface)
        if self.show_story:
            self._draw_story(surface)

    def _draw_manual(self, surface):
        w, h = self.screen_size
        panel = pygame.Rect(w // 2 - 260, 80, 520, 560)
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 160))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (32, 30, 36), panel, border_radius=14)
        pygame.draw.rect(surface, (90, 90, 100), panel, 2, border_radius=14)

        title = self.font_big.render("Manual de bipes", True, (235, 235, 240))
        surface.blit(title, (panel.x + 24, panel.y + 18))
        hint = self.font_small.render("curto = quadrado fino | longo = quadrado largo", True, (180, 180, 185))
        surface.blit(hint, (panel.x + 24, panel.y + 54))

        y = panel.y + 90
        for kind in PART_ORDER:
            label_surf = self.font.render(PART_DEFS[kind]["label"], True, (220, 220, 225))
            surface.blit(label_surf, (panel.x + 24, y))
            self._draw_beep_pattern(surface, BEEP_CODES[kind], (panel.x + 220, y + 2))
            y += 60

        close_hint = self.font_small.render("Clique em qualquer lugar (ou ESC/M) pra fechar", True, (170, 170, 175))
        surface.blit(close_hint, (panel.x + 24, panel.bottom - 34))

    def _draw_market(self, surface):
        w, h = self.screen_size
        panel = pygame.Rect(w // 2 - 300, 80, 600, 620)
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 160))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (26, 30, 34), panel, border_radius=14)
        pygame.draw.rect(surface, (255, 200, 40), panel, 3, border_radius=14)

        title = self.font_big.render(MARKET_NAME, True, (255, 200, 40))
        surface.blit(title, (panel.x + 24, panel.y + 16))
        close_rect = pygame.Rect(panel.right - 60, panel.y + 20, 40, 40)
        pygame.draw.rect(surface, (60, 60, 66), close_rect, border_radius=8)
        x_surf = self.font.render("X", True, (230, 230, 230))
        surface.blit(x_surf, x_surf.get_rect(center=close_rect.center))

        for kind, rect in self._market_items():
            pygame.draw.rect(surface, (38, 42, 48), rect, border_radius=10)
            spr = self.lib.get(PART_DEFS[kind]["lib"])
            icon_scale = 48 / spr.size
            icon = spr.frame(45, 30, icon_scale)
            surface.blit(icon, icon.get_rect(midleft=(rect.x + 36, rect.centery)))

            label_surf = self.font.render(PART_DEFS[kind]["label"], True, (230, 230, 230))
            surface.blit(label_surf, (rect.x + 80, rect.y + 10))
            price_surf = self.font_small.render(format_money(MARKET_PRICES[kind]), True, (150, 220, 160))
            surface.blit(price_surf, (rect.x + 80, rect.y + 36))

            buy_rect = pygame.Rect(rect.right - 120, rect.y + 12, 100, 40)
            pygame.draw.rect(surface, (255, 200, 40), buy_rect, border_radius=8)
            buy_label = self.font_small.render("Comprar", True, (30, 26, 10))
            surface.blit(buy_label, buy_label.get_rect(center=buy_rect.center))

    def _draw_story(self, surface):
        w, h = self.screen_size
        panel = pygame.Rect(w // 2 - 280, 150, 560, 380)
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        surface.blit(shade, (0, 0))
        pygame.draw.rect(surface, (32, 30, 36), panel, border_radius=14)
        pygame.draw.rect(surface, (90, 90, 100), panel, 2, border_radius=14)

        title = self.font_big.render("Novo serviço chegou", True, (235, 235, 240))
        surface.blit(title, (panel.x + 24, panel.y + 20))

        # quebra a historinha em linhas que cabem na largura do painel
        words = self.story_text.split(" ")
        lines, current = [], ""
        for word in words:
            trial = (current + " " + word).strip()
            if self.font.size(trial)[0] > panel.width - 48:
                lines.append(current)
                current = word
            else:
                current = trial
        if current:
            lines.append(current)

        y = panel.y + 74
        for line in lines:
            line_surf = self.font.render(line, True, (220, 220, 225))
            surface.blit(line_surf, (panel.x + 24, y))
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
