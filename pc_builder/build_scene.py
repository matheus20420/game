"""Cena de montagem: arrastar CPU, Cooler, RAM, GPU, SSD, HD e Fonte até os
encaixes da placa-mãe (ou as baias do gabinete), abrindo as travas (CPU e
RAM) antes de encaixar. Cada peça pode ser girada (Q/E ou roda do mouse)
enquanto está sendo arrastada, e só encaixa alinhada com o encaixe."""

import os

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
        self.drag_offset = (0, 0)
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
        cpu_latch = Latch(pygame.Rect(cpu_rect.right - 16, cpu_rect.bottom - 12, 36, 28))
        cpu_slot = Slot("CPU", cpu_rect, needs_latch=True, latch=cpu_latch, label="CPU")
        cooler_slot = Slot("COOLER", cpu_rect.inflate(24, 24), depends_on="CPU", label="Cooler")

        ram_rect = self.anchor_rect("slot_ram_1")
        ram_latch = Latch(pygame.Rect(ram_rect.x - 26, ram_rect.centery - 14, 22, 28))
        ram_slot = Slot("RAM", ram_rect, needs_latch=True, latch=ram_latch, label="RAM")

        gpu_slot = Slot("GPU", self.anchor_rect("pcie_x16_1"), label="GPU")
        ssd_slot = Slot("SSD", self.anchor_rect("m2_1"), label="SSD")

        s = self.bg_sprites
        hdd_bay_rect = s["hdd_bay"].get_rect(topleft=BAY_POS)
        hdd_slot = Slot("HDD", hdd_bay_rect, label="HD", bg_sprite=s["hdd_bay"])

        psu_bay_rect = s["psu_bay"].get_rect(topleft=(BAY_POS[0], BAY_POS[1] + BAY_GAP))
        psu_slot = Slot("PSU", psu_bay_rect, label="Fonte", bg_sprite=s["psu_bay"])

        self.slots = [cpu_slot, cooler_slot, ram_slot, gpu_slot, ssd_slot, hdd_slot, psu_slot]
        self.latches = [cpu_latch, ram_latch]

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

    def reset(self):
        for part in self.parts:
            part.reset()
        for slot in self.slots:
            slot.filled = False
        for latch in self.latches:
            latch.open = False
        self.held = None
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
            mx, my = event.pos
            clicked_latch = False
            for latch in self.latches:
                if latch.rect.collidepoint(mx, my):
                    latch.toggle()
                    self.message = "Trava aberta." if latch.open else "Trava fechada."
                    clicked_latch = True
                    break
            if not clicked_latch:
                for part in reversed(self.parts):
                    if not part.locked and self.part_hit(part, (mx, my)):
                        self.held = part
                        part.dragging = True
                        self.drag_offset = (part.pos[0] - mx, part.pos[1] - my)
                        break
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.held:
            part = self.held
            part.dragging = False
            self.held = None
            self._drop(part)
        elif event.type == pygame.MOUSEMOTION and self.held:
            mx, my = event.pos
            self.held.pos = [mx + self.drag_offset[0], my + self.drag_offset[1]]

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
            if slot.needs_latch and slot.latch:
                slot.latch.open = False
            self.message = f"{part.label} instalado!"
            if all(s.filled for s in self.slots):
                self.message = "PC montado! Todas as peças instaladas."
            return
        part.reset()

    def update(self, dt):
        for part in self.parts:
            if part.pop_timer > 0:
                part.pop_timer = max(0.0, part.pop_timer - dt)

    # --- desenho ---------------------------------------------------------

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

            if slot.kind != "COOLER":  # mesmo lugar do slot de CPU, dispensa rótulo próprio
                label_surf = self.font_small.render(slot.label, True, (220, 220, 220))
                surface.blit(label_surf, (slot.rect.centerx - label_surf.get_width() // 2, slot.rect.top - 18))

        for latch in self.latches:
            latch.draw(surface)

        order = sorted(self.parts, key=lambda p: (p is self.held, p.kind == "COOLER"))
        for part in order:
            if part is self.held:
                continue
            img = self.part_image(part)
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

        height = surface.get_height()
        installed = sum(1 for s in self.slots if s.filled)
        status = f"Instalado: {installed}/{len(self.slots)}"
        surface.blit(self.font.render(status, True, TEXT_COLOR), (20, height - 60))
        surface.blit(self.font.render(self.message, True, MSG_COLOR), (20, height - 34))
        surface.blit(
            self.font_small.render("Q/E ou roda do mouse = girar | R = reiniciar | ESC = voltar ao menu", True, HINT_COLOR),
            (20, 20),
        )
