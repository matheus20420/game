"""Modelo de jogo da cena de montagem: travas, slots da placa e peças
arrastáveis."""

import pygame


class Latch:
    def __init__(self, rect, sprite):
        self.rect = rect
        self.sprite = sprite
        self.open = False

    def toggle(self):
        self.open = not self.open

    def draw(self, surf):
        img = self.sprite
        if self.open:
            img = pygame.transform.rotate(self.sprite, -35)
        r = img.get_rect(center=self.rect.center)
        surf.blit(img, r.topleft)


class Slot:
    def __init__(self, kind, rect, sprite, needs_latch=False, latch=None, label="", draw_base=True):
        self.kind = kind
        self.rect = rect
        self.sprite = sprite
        self.needs_latch = needs_latch
        self.latch = latch
        self.filled = False
        self.label = label
        self.latch = latch
        self.filled = False
        self.label = label
        # Falso quando o encaixe já aparece desenhado na arte da placa (CPU,
        # RAM, SSD) — nesse caso não desenhamos um sprite de slot por cima,
        # só o destaque verde/vermelho ao arrastar uma peça por cima.
        self.draw_base = draw_base

    def can_accept(self, part):
        if self.filled or part.kind != self.kind:
            return False
        if self.needs_latch and not (self.latch and self.latch.open):
            return False
        return True


class Part:
    def __init__(self, kind, sprite, start_pos, label):
        self.kind = kind
        self.sprite = sprite
        self.rect = sprite.get_rect(topleft=start_pos)
        self.start_pos = start_pos
        self.locked = False
        self.dragging = False
        self.drag_offset = (0, 0)
        self.pop_timer = 0.0
        self.label = label

    def reset(self):
        self.rect.topleft = self.start_pos
        self.locked = False
        self.dragging = False
        self.pop_timer = 0.0
