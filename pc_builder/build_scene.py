"""Cena de montagem: arrastar CPU, RAM, SSD, HDD e PSU até os encaixes da
placa-mãe, abrindo as travas (CPU e RAM) antes de encaixar."""

import pygame

from entities import Latch, Part, Slot
from sprites import build_sprites

TEXT_COLOR = (230, 230, 230)
MSG_COLOR = (255, 255, 150)
HINT_COLOR = (200, 200, 200)
ACCEPT_TINT = (60, 200, 90, 90)
REJECT_TINT = (200, 60, 60, 90)

POP_DURATION = 0.14
BOARD_POS = (60, 50)
BOARD_SIZE = (380, 450)
BAY_POS = (520, 60)
TRAY_Y = 600


class BuildScene:
    def __init__(self, on_back_to_menu):
        self.on_back_to_menu = on_back_to_menu
        self.font = pygame.font.SysFont("Arial", 20)
        self.font_small = pygame.font.SysFont("Arial", 15)

        width, height = pygame.display.get_surface().get_size()
        self.sprites = build_sprites(width, height)
        self._build_layout()

        self.dragging_part = None
        self.message = (
            "Abra as travas (CPU e RAM) antes de encaixar. Arraste cada peça "
            "até o slot certo. R = reiniciar."
        )

    def _build_layout(self):
        s = self.sprites
        bx, by = BOARD_POS
        board_rect = pygame.Rect(bx, by, *BOARD_SIZE)

        # Posições relativas à arte da placa (board.png): ali já aparecem
        # desenhados o soquete da CPU, os slots de RAM e o M.2 (SSD), então
        # esses três "encaixes" não têm sprite próprio — só a área de
        # colisão, com destaque verde/vermelho ao arrastar uma peça por cima.
        cpu_socket_rect = pygame.Rect(bx + 166, by + 90, 78, 81)
        cpu_lever = Latch(
            pygame.Rect(cpu_socket_rect.right + 4, cpu_socket_rect.centery - 9, 60, 18),
            s["cpu_lever"],
        )
        cpu_slot = Slot(
            "CPU", cpu_socket_rect, s["cpu_socket"], needs_latch=True, latch=cpu_lever,
            label="CPU", draw_base=False,
        )

        ram_socket_rect = pygame.Rect(bx + 279, by + 29, 55, 215)
        ram_latch = Latch(
            pygame.Rect(ram_socket_rect.x - 6, ram_socket_rect.bottom + 4, ram_socket_rect.width + 12, 18),
            s["latch"],
        )
        ram_slot = Slot(
            "RAM", ram_socket_rect, s["ram_socket"], needs_latch=True, latch=ram_latch,
            label="RAM", draw_base=False,
        )

        ssd_slot_rect = pygame.Rect(bx + 68, by + 230, 176, 29)
        ssd_slot = Slot("SSD", ssd_slot_rect, s["ssd_slot"], needs_latch=False, label="SSD", draw_base=False)

        hdd_bay_rect = s["hdd_bay"].get_rect(topleft=BAY_POS)
        hdd_slot = Slot("HDD", hdd_bay_rect, s["hdd_bay"], needs_latch=False, label="HD")

        hdd_bay_rect = s["hdd_bay"].get_rect(topleft=BAY_POS)
        hdd_slot = Slot("HDD", hdd_bay_rect, s["hdd_bay"], needs_latch=False, label="HD")

        psu_bay_rect = s["psu_bay"].get_rect(topleft=(BAY_POS[0], BAY_POS[1] + 200))
        psu_slot = Slot("PSU", psu_bay_rect, s["psu_bay"], needs_latch=False, label="Fonte")

        self.board_rect = board_rect
        self.slots = [cpu_slot, ram_slot, ssd_slot, hdd_slot, psu_slot]
        self.latches = [cpu_lever, ram_latch]
        self.parts = [
            Part("CPU", s["cpu_piece"], (80, TRAY_Y), "CPU"),
            Part("RAM", s["ram_piece"], (220, TRAY_Y - 20), "RAM"),
            Part("SSD", s["ssd_piece"], (360, TRAY_Y + 40), "SSD"),
            Part("HDD", s["hdd_piece"], (580, TRAY_Y), "HD"),
            Part("PSU", s["psu_piece"], (800, TRAY_Y), "Fonte"),
        ]

    def reset(self):
        for part in self.parts:
            part.reset()
        for slot in self.slots:
            slot.filled = False
        for latch in self.latches:
            latch.open = False
        self.dragging_part = None
        self.message = "Reiniciado."

    def _find_slot_under(self, part):
        for slot in self.slots:
            if slot.kind == part.kind and part.rect.colliderect(slot.rect):
                return slot
        return None

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.reset()
            elif event.key == pygame.K_ESCAPE:
                self.on_back_to_menu()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos
            clicked_latch = False
            for latch in self.latches:
                if latch.rect.collidepoint(mx, my):
                    latch.toggle()
                    self.message = "Trava/alavanca aberta." if latch.open else "Trava/alavanca fechada."
                    clicked_latch = True
                    break
            if not clicked_latch:
                for part in reversed(self.parts):
                    if not part.locked and part.rect.collidepoint(mx, my):
                        self.dragging_part = part
                        part.dragging = True
                        part.drag_offset = (part.rect.x - mx, part.rect.y - my)
                        break
        elif event.type == pygame.MOUSEBUTTONUP:
            if self.dragging_part:
                part = self.dragging_part
                part.dragging = False
                slot = self._find_slot_under(part)
                if slot and slot.can_accept(part):
                    part.rect.center = slot.rect.center
                    part.locked = True
                    part.pop_timer = POP_DURATION
                    slot.filled = True
                    if slot.needs_latch and slot.latch:
                        slot.latch.open = False
                    self.message = f"{part.label} instalado!"
                    if all(s.filled for s in self.slots):
                        self.message = "PC montado! Todas as peças instaladas."
                else:
                    part.rect.topleft = part.start_pos
                self.dragging_part = None
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging_part:
                mx, my = event.pos
                self.dragging_part.rect.x = mx + self.dragging_part.drag_offset[0]
                self.dragging_part.rect.y = my + self.dragging_part.drag_offset[1]

    def update(self, dt):
        for part in self.parts:
            if part.pop_timer > 0:
                part.pop_timer = max(0.0, part.pop_timer - dt)

    def draw(self, surface):
        surface.blit(self.sprites["desk"], (0, 0))
        surface.blit(self.sprites["board"], self.board_rect.topleft)

        for slot in self.slots:
            dragging = self.dragging_part
            over = dragging is not None and dragging.kind == slot.kind and dragging.rect.colliderect(slot.rect)
            would_accept = over and slot.can_accept(dragging)
            would_reject = over and not would_accept

            if slot.draw_base:
                img = slot.sprite.copy()
                if would_accept:
                    tint = pygame.Surface(img.get_size(), pygame.SRCALPHA)
                    tint.fill(ACCEPT_TINT)
                    img.blit(tint, (0, 0))
                elif would_reject:
                    tint = pygame.Surface(img.get_size(), pygame.SRCALPHA)
                    tint.fill(REJECT_TINT)
                    img.blit(tint, (0, 0))
                surface.blit(img, slot.rect.topleft)
            elif would_accept or would_reject:
                tint = pygame.Surface(slot.rect.size, pygame.SRCALPHA)
                tint.fill(ACCEPT_TINT if would_accept else REJECT_TINT)
                surface.blit(tint, slot.rect.topleft)

            label_surf = self.font_small.render(slot.label, True, (220, 220, 220))
            surface.blit(label_surf, (slot.rect.centerx - label_surf.get_width() // 2, slot.rect.top - 18))

        for latch in self.latches:
            latch.draw(surface)

        for part in self.parts:
            if part is self.dragging_part:
                continue
            img = part.sprite
            r = part.rect
            if part.pop_timer > 0:
                t = part.pop_timer / POP_DURATION
                scale = 1.0 + 0.18 * (1.0 - abs(t - 0.5) * 2)
                img = pygame.transform.scale(part.sprite, (int(part.rect.width * scale), int(part.rect.height * scale)))
                r = img.get_rect(center=part.rect.center)
            surface.blit(img, r.topleft)
            if not part.locked:
                label_surf = self.font_small.render(part.label, True, (200, 200, 200))
                surface.blit(label_surf, (part.rect.centerx - label_surf.get_width() // 2, part.rect.bottom + 2))

        if self.dragging_part:
            surface.blit(self.dragging_part.sprite, self.dragging_part.rect.topleft)

        height = surface.get_height()
        installed = sum(1 for s in self.slots if s.filled)
        status = f"Instalado: {installed}/{len(self.slots)}"
        surface.blit(self.font.render(status, True, TEXT_COLOR), (20, height - 60))
        surface.blit(self.font.render(self.message, True, MSG_COLOR), (20, height - 34))
        surface.blit(
            self.font_small.render("R = reiniciar | ESC = voltar ao menu", True, HINT_COLOR), (20, 20)
        )
