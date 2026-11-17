"""Sprites "pixel art" desenhados em código (resolução interna baixa,
escalada sem suavizar, visual retro): a mesa de fundo e as baias de HD/Fonte
(que não têm arte própria na placa-mãe). As peças e a placa-mãe em si usam
a arte 3D renderizada de assets/frames/, carregada por pc_sprites.py."""

import random

import pygame

from constants import SCALE


def px(surf, x, y, color):
    w, h = surf.get_size()
    if 0 <= x < w and 0 <= y < h:
        surf.set_at((x, y), color)


def hline(surf, x0, x1, y, color):
    for x in range(x0, x1):
        px(surf, x, y, color)


def vline(surf, x, y0, y1, color):
    for y in range(y0, y1):
        px(surf, x, y, color)


def circle(surf, cx, cy, r, color):
    pygame.draw.circle(surf, color, (cx, cy), r)


def rect(surf, x0, y0, x1, y1, color):
    pygame.draw.rect(surf, color, pygame.Rect(x0, y0, x1 - x0, y1 - y0))


def noise(surf, x0, y0, x1, y1, base, amount, rnd):
    for y in range(y0, y1):
        for x in range(x0, x1):
            d = rnd.randint(-amount, amount)
            c = tuple(max(0, min(255, ch + d)) for ch in base)
            px(surf, x, y, c)


def make_sprite(w, h, paint_fn, scale=SCALE, alpha=False):
    flags = pygame.SRCALPHA if alpha else 0
    surf = pygame.Surface((w, h), flags)
    if not alpha:
        surf.fill((0, 0, 0))
    paint_fn(surf, w, h)
    return pygame.transform.scale(surf, (w * scale, h * scale))


def paint_desk(surf, w, h):
    wood = (92, 60, 38)
    rnd = random.Random(7)
    for y in range(h):
        for x in range(w):
            shade = rnd.randint(-4, 4)
            c = (max(0, wood[0] + shade), max(0, wood[1] + shade), max(0, wood[2] + int(shade * 0.6)))
            px(surf, x, y, c)
    for sx in range(0, w, 40):
        vline(surf, sx, 0, h, (66, 42, 25))


def paint_bay_panel(surf, w, h, rnd_seed):
    frame = (48, 48, 54)
    rect(surf, 0, 0, w, h, frame)
    inner = (24, 24, 28)
    rect(surf, 4, 4, w - 4, h - 4, inner)
    noise(surf, 4, 4, w - 4, h - 4, inner, 4, random.Random(rnd_seed))
    bevel_light = (72, 72, 80)
    bevel_dark = (14, 14, 17)
    hline(surf, 4, w - 4, 4, bevel_light)
    vline(surf, 4, 4, h - 4, bevel_light)
    hline(surf, 4, w - 4, h - 5, bevel_dark)
    vline(surf, w - 5, 4, h - 4, bevel_dark)
    screw = (90, 90, 98)
    screw_dark = (20, 20, 24)
    for cx, cy in ((9, 9), (w - 9, 9), (9, h - 9), (w - 9, h - 9)):
        circle(surf, cx, cy, 3, screw)
        circle(surf, cx, cy, 1, screw_dark)


def paint_hdd_bay(surf, w, h):
    paint_bay_panel(surf, w, h, rnd_seed=51)


def paint_ssd_bay(surf, w, h):
    paint_bay_panel(surf, w, h, rnd_seed=53)


def paint_psu_bay(surf, w, h):
    paint_bay_panel(surf, w, h, rnd_seed=52)


def build_sprites(width, height):
    """Gera (uma vez) os sprites pixel art que não vêm de assets/frames/:
    a mesa de fundo e as baias de HD/SSD/Fonte (SSD aqui é SATA, igual o HD —
    entra numa baia, não num slot M.2 da placa)."""
    return {
        "desk": make_sprite(width // SCALE, height // SCALE, paint_desk),
        "hdd_bay": make_sprite(40, 32, paint_hdd_bay),
        "ssd_bay": make_sprite(34, 24, paint_ssd_bay),
        "psu_bay": make_sprite(40, 40, paint_psu_bay),
    }
