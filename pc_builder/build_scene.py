"""Cena de montagem: arrastar CPU, Cooler, RAM, GPU, SSD, HD e Fonte até os
encaixes da placa-mãe (ou as baias do gabinete), abrindo as travas (CPU e
RAM) antes de encaixar. Cada peça pode ser girada (Q/E ou roda do mouse)
enquanto está sendo arrastada, e só encaixa alinhada com o encaixe. Depois
de tudo montado, ainda dá pra ligar os cabos da fonte (24 pinos, 8 pinos da
CPU e SATA do HD) e apertar o botão de ligar."""

import math
import os

import pygame

from entities import Cable, Latch, Part, Slot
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
TRAY_ICON_PX = 110  # tamanho fixo do ícone na bandeja (a escala real varia muito: GPU é quase do tamanho da placa)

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
BAY_POS = (900, 110)
BAY_GAP = 190
TRAY_POS = (1080, 90)
TRAY_COLS = 2
TRAY_DX = 150
TRAY_DY = 155

CABLE_TRAY_POS = (980, 500)  # empilhados na coluna das baias, abaixo da fonte
CABLE_TRAY_DY = 58
CABLE_PLUG_SIZE = 18
CABLE_SNAP_RADIUS = 24
POWER_BUTTON_RECT = pygame.Rect(890, 690, 180, 44)
SPIN_SPEED = 220.0  # graus/segundo do cooler e da fonte quando ligado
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
TRAY_ORDER = ["CPU", "COOLER", "RAM", "GPU", "SSD", "HDD", "PSU"]

# Peças que giram (visualmente) enquanto o PC está ligado. Só o cooler: a
# fonte não tem um "miolo" de ventoinha separado na arte, então girar a caixa
# toda parece a peça se soltando, não uma ventoinha girando.
SPINNING_KINDS = ("COOLER",)
# Peças que ganham um brilho por trás quando o PC está ligado, com um raio
# fixo por tipo (não pelo tamanho do quadro — a GPU tem um quadro enorme
# cheio de margem transparente, um brilho proporcional a ele ficaria gigante).
GLOW_RADIUS = {"CPU": 46, "RAM": 40, "COOLER": 50, "GPU": 70}


def angle_diff(a, b):
    d = abs((a - b) % 360.0)
    return min(d, 360.0 - d)


class BuildScene:
    def __init__(self, on_back_to_menu):
        self.on_back_to_menu = on_back_to_menu
        self.font = pygame.font.SysFont("Arial", 20)
        self.font_small = pygame.font.SysFont("Arial", 15)

        width, height = pygame.display.get_surface().get_size()
        self.bg_sprites = build_sprites(width, height)
        self.lib = SpriteLibrary(FRAMES_DIR)
        self.board_sprite = self.lib.get("placa_mae")

        self.world_scale = BOARD_DISPLAY / self.board_sprite.size
        self.board_center = (
            BOARD_POS[0] + BOARD_DISPLAY / 2,
            BOARD_POS[1] + BOARD_DISPLAY / 2,
        )

        self.held = None
        self.held_cable = None
        self.drag_offset = (0, 0)
        self.powered_on = False
        self.spin_time = 0.0
        self.power_button_rect = POWER_BUTTON_RECT
        self._build_layout()

        self.message = (
            "Abra as travas (CPU e RAM) antes de encaixar. Arraste, gire com "
            "Q/E (ou roda do mouse) pra alinhar, e solte no encaixe certo."
        )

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
        scale = part.scale if (part.dragging or part.locked) else part.tray_scale
        return self.lib.get(part.lib_name).frame(part.yaw, part.pitch, scale)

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
        ssd_slot = Slot("SSD", self.anchor_rect("m2_1"), label="SSD")

        s = self.bg_sprites
        hdd_bay_rect = s["hdd_bay"].get_rect(topleft=BAY_POS)
        hdd_slot = Slot("HDD", hdd_bay_rect, label="HD", bg_sprite=s["hdd_bay"])

        psu_bay_rect = s["psu_bay"].get_rect(topleft=(BAY_POS[0], BAY_POS[1] + BAY_GAP))
        psu_slot = Slot("PSU", psu_bay_rect, label="Fonte", bg_sprite=s["psu_bay"])

        self.slots = [cpu_slot, cooler_slot, ram_slot, gpu_slot, ssd_slot, hdd_slot, psu_slot]
        self.latches = [cpu_latch, ram_latch_top, ram_latch_bottom]

        self.parts = []
        for i, kind in enumerate(TRAY_ORDER):
            d = PART_DEFS[kind]
            pos = (
                TRAY_POS[0] + (i % TRAY_COLS) * TRAY_DX,
                TRAY_POS[1] + (i // TRAY_COLS) * TRAY_DY,
            )
            tray_scale = TRAY_ICON_PX / self.lib.get(d["lib"]).size
            self.parts.append(Part(
                kind, d["lib"], pos, d["label"], self.scale_for(d["lib"]), tray_scale,
                install_yaw=d["install_yaw"],
            ))

        # Cabos de energia da fonte: nascem perto da baia da fonte e se
        # conectam na placa (24 pinos, 8 pinos da CPU) ou direto no HD (SATA).
        cx, cy = CABLE_TRAY_POS
        self.cables = [
            Cable("24pin", "24 pinos", (cx, cy), self.anchor_rect("conector_24pin").center,
                  (235, 200, 70), depends_on=("PSU",)),
            Cable("8pin", "8 pinos CPU", (cx, cy + CABLE_TRAY_DY), self.anchor_rect("conector_8pin_cpu").center,
                  (235, 200, 70), depends_on=("PSU", "CPU")),
            Cable("sata_hdd", "SATA do HD", (cx, cy + 2 * CABLE_TRAY_DY), hdd_slot.rect.center,
                  (210, 70, 70), depends_on=("PSU", "HDD")),
        ]

    def reset(self):
        for part in self.parts:
            part.reset()
        for slot in self.slots:
            slot.filled = False
        for latch in self.latches:
            latch.open = False
        for cable in self.cables:
            cable.reset()
        self.held = None
        self.held_cable = None
        self.powered_on = False
        self.message = "Reiniciado."

    # --- eventos -------------------------------------------------------

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.reset()
            elif event.key == pygame.K_ESCAPE:
                self.on_back_to_menu()
            elif self.held and event.key == pygame.K_q:
                self.held.yaw -= ROTATE_STEP
            elif self.held and event.key == pygame.K_e:
                self.held.yaw += ROTATE_STEP
        elif event.type == pygame.MOUSEWHEEL and self.held:
            self.held.yaw += ROTATE_STEP * event.y
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_mouse_down(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.held:
                part = self.held
                part.dragging = False
                self.held = None
                self._drop(part)
            elif self.held_cable:
                cable = self.held_cable
                cable.dragging = False
                self.held_cable = None
                self._drop_cable(cable)
        elif event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            if self.held:
                self.held.pos = [mx + self.drag_offset[0], my + self.drag_offset[1]]
            elif self.held_cable:
                self.held_cable.pos = [mx + self.drag_offset[0], my + self.drag_offset[1]]

    def _handle_mouse_down(self, pos):
        mx, my = pos
        if self.power_button_rect.collidepoint(mx, my):
            self._toggle_power()
            return
        for latch in self.latches:
            if latch.rect.collidepoint(mx, my):
                latch.toggle()
                self.message = "Trava aberta." if latch.open else "Trava fechada."
                return
        for part in reversed(self.parts):
            if not part.locked and self.part_hit(part, (mx, my)):
                self.held = part
                part.dragging = True
                self.drag_offset = (part.pos[0] - mx, part.pos[1] - my)
                return
        for cable in self.cables:
            if cable.connected:
                continue
            r = pygame.Rect(0, 0, CABLE_PLUG_SIZE * 2, CABLE_PLUG_SIZE * 2)
            r.center = cable.pos
            if r.collidepoint(mx, my):
                self.held_cable = cable
                cable.dragging = True
                self.drag_offset = (cable.pos[0] - mx, cable.pos[1] - my)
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
                part.reset()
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
                self.message = "PC montado! Agora liga os cabos da fonte e aperta o botão."
            return
        part.reset()

    def _drop_cable(self, cable):
        installed = self._installed_kinds()
        dx = cable.pos[0] - cable.target_pos[0]
        dy = cable.pos[1] - cable.target_pos[1]
        if (dx * dx + dy * dy) ** 0.5 > CABLE_SNAP_RADIUS:
            cable.reset()
            return
        missing = [k for k in cable.depends_on if k not in installed]
        if missing:
            self.message = f"Cabo {cable.label}: instala {PART_DEFS[missing[0]]['label']} antes."
            cable.reset()
            return
        cable.pos = list(cable.target_pos)
        cable.connected = True
        self.message = f"Cabo {cable.label} ligado!"

    def _missing_requirement(self):
        for kind in TRAY_ORDER:
            slot = next(s for s in self.slots if s.kind == kind)
            if not slot.filled:
                return f"a peça {PART_DEFS[kind]['label']}"
        for cable in self.cables:
            if not cable.connected:
                return f"o cabo {cable.label}"
        return None

    def _toggle_power(self):
        if self.powered_on:
            self.powered_on = False
            self.message = "PC desligado."
            return
        missing = self._missing_requirement()
        if missing:
            self.message = f"Pra ligar, falta {missing}."
            return
        self.powered_on = True
        self.message = "PC ligado! Tudo funcionando."

    def update(self, dt):
        for part in self.parts:
            if part.pop_timer > 0:
                part.pop_timer = max(0.0, part.pop_timer - dt)
        if self.powered_on:
            self.spin_time += dt

    # --- desenho ---------------------------------------------------------

    def _draw_cable_wire(self, surface, origin, end, color):
        mx = (origin[0] + end[0]) / 2
        my = (origin[1] + end[1]) / 2 + 26
        pygame.draw.lines(surface, (30, 30, 34), False, [origin, (mx, my), end], 6)
        pygame.draw.lines(surface, color, False, [origin, (mx, my), end], 3)

    def _draw_cable_plug(self, surface, pos, color):
        r = pygame.Rect(0, 0, CABLE_PLUG_SIZE, CABLE_PLUG_SIZE)
        r.center = pos
        pygame.draw.rect(surface, (24, 24, 28), r, border_radius=3)
        pygame.draw.rect(surface, color, r.inflate(-6, -6), border_radius=2)

    def _draw_glow(self, surface, center, radius):
        pulse = 0.6 + 0.4 * math.sin(self.spin_time * 4.0)
        glow = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for i in range(3):
            r = radius * (1.0 - i * 0.28)
            alpha = int(50 * pulse * (1.0 - i * 0.25))
            pygame.draw.circle(glow, (*GLOW_COLOR, alpha), (radius, radius), max(1, int(r)))
        surface.blit(glow, (center[0] - radius, center[1] - radius), special_flags=pygame.BLEND_RGBA_ADD)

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
            draw_yaw = part.yaw
            if self.powered_on and part.locked and part.kind in SPINNING_KINDS:
                draw_yaw = (part.yaw + self.spin_time * SPIN_SPEED) % 360.0
            scale = part.scale if (part.dragging or part.locked) else part.tray_scale
            img = self.lib.get(part.lib_name).frame(draw_yaw, part.pitch, scale)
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

        if self.held:
            img = self.part_image(self.held)
            rect = img.get_rect(center=self.held.pos)
            surface.blit(img, rect.topleft)

        for cable in self.cables:
            if cable.connected:
                self._draw_cable_wire(surface, cable.origin, cable.target_pos, cable.color)
                self._draw_cable_plug(surface, cable.target_pos, cable.color)
            else:
                if cable is self.held_cable:
                    self._draw_cable_wire(surface, cable.origin, cable.pos, cable.color)
                self._draw_cable_plug(surface, cable.pos, cable.color)
                label_surf = self.font_small.render(cable.label, True, (200, 200, 200))
                surface.blit(label_surf, (cable.pos[0] - label_surf.get_width() // 2, cable.pos[1] + 14))

        btn_color = (80, 200, 110) if self.powered_on else (70, 70, 78)
        pygame.draw.rect(surface, btn_color, self.power_button_rect, border_radius=10)
        btn_label = "DESLIGAR" if self.powered_on else "LIGAR PC"
        label_surf = self.font.render(btn_label, True, (20, 20, 24))
        surface.blit(label_surf, label_surf.get_rect(center=self.power_button_rect.center))

        height = surface.get_height()
        installed = sum(1 for s in self.slots if s.filled)
        connected = sum(1 for c in self.cables if c.connected)
        status = f"Instalado: {installed}/{len(self.slots)} | Cabos: {connected}/{len(self.cables)}"
        surface.blit(self.font.render(status, True, TEXT_COLOR), (20, height - 60))
        surface.blit(self.font.render(self.message, True, MSG_COLOR), (20, height - 34))
        surface.blit(
            self.font_small.render("Q/E ou roda do mouse = girar | R = reiniciar | ESC = voltar ao menu", True, HINT_COLOR),
            (20, 20),
        )
