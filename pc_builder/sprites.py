"""Sprites da cena de montagem: parte é "pixel art" desenhada em código
(desenha numa Surface pequena e escala sem suavizar, visual retro) e parte
é arte pronta (board, CPU, RAM, PSU, HD) carregada de assets/."""

import math
import os
import random

import pygame

from constants import SCALE

from constants import SCALE

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def load_fit(filename, box_w, box_h):
    """Carrega um PNG de assets/ e encaixa (mantendo proporção, centralizado
    e com padding transparente) dentro de uma caixa box_w x box_h."""
    img = pygame.image.load(os.path.join(ASSETS_DIR, filename)).convert_alpha()
    iw, ih = img.get_size()
    scale = min(box_w / iw, box_h / ih)
    new_size = (max(1, round(iw * scale)), max(1, round(ih * scale)))
    scaled = pygame.transform.smoothscale(img, new_size)
    canvas = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
    canvas.blit(scaled, ((box_w - new_size[0]) // 2, (box_h - new_size[1]) // 2))
    return canvas

def px(surf, x, y, color):
    w, h = surf.get_size()
    if 0 <= x < w and 0 <= y < h:
        surf.set_at((x, y), color)


def rect(surf, x0, y0, x1, y1, color):
    pygame.draw.rect(surf, color, pygame.Rect(x0, y0, x1 - x0, y1 - y0))


def hline(surf, x0, x1, y, color):
    for x in range(x0, x1):
        px(surf, x, y, color)


def vline(surf, x, y0, y1, color):
    for y in range(y0, y1):
        px(surf, x, y, color)


def circle(surf, cx, cy, r, color):
    pygame.draw.circle(surf, color, (cx, cy), r)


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


# --- pintores de cada peça (resolução interna baixa, de propósito) ---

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


def paint_board(surf, w, h):
    board = (26, 78, 50)
    rect(surf, 0, 0, w, h, board)
    noise(surf, 0, 0, w, h, board, 5, random.Random(2))
    chip = (22, 22, 26)
    pin = (170, 170, 175)
    rnd = random.Random(9)
    for _ in range(10):
        cx = rnd.randint(6, w - 16)
        cy = rnd.randint(6, h - 16)
        cw, ch = rnd.randint(6, 12), rnd.randint(6, 12)
        rect(surf, cx, cy, cx + cw, cy + ch, chip)
        for i in range(cx, cx + cw, 2):
            px(surf, i, cy - 1, pin)
            px(surf, i, cy + ch, pin)
    edge = (14, 46, 30)
    hline(surf, 0, w, 0, edge)
    hline(surf, 0, w, h - 1, edge)
    vline(surf, 0, 0, h, edge)
    vline(surf, w - 1, 0, h, edge)
def paint_cpu_socket(surf, w, h):
    frame = (60, 60, 68)
    inner = (18, 18, 22)
    rect(surf, 0, 0, w, h, frame)
    rect(surf, 3, 3, w - 3, h - 3, inner)
    gold = (198, 168, 96)
    for gy in range(5, h - 5, 3):
        for gx in range(5, w - 5, 3):
            px(surf, gx, gy, gold)
    corner = (200, 60, 50)
    rect(surf, 3, 3, 7, 7, corner)


def paint_cpu_lever(surf, w, h):
    body = (180, 180, 190)
    rect(surf, 0, 0, w, h, body)
    hline(surf, 0, w, 0, (230, 230, 235))
    hline(surf, 0, w, h - 1, (110, 110, 118))
    circle(surf, w // 2, h // 2, 2, (60, 60, 66))


def paint_cpu_piece(surf, w, h):
    top = (40, 40, 46)
    rect(surf, 0, 0, w, h, top)
    noise(surf, 0, 0, w, h, top, 6, random.Random(15))
    rect(surf, 2, 2, w - 2, h - 2, (58, 58, 66))
    corner = (200, 60, 50)
    rect(surf, 2, 2, 6, 6, corner)
    txt = (150, 150, 158)
    hline(surf, 8, w - 8, h // 2, txt)
def paint_ram_socket(surf, w, h):
    wall = (52, 52, 60)
    inner = (16, 16, 20)
    rect(surf, 0, 0, w, h, wall)
    rect(surf, 4, 2, w - 4, h - 2, inner)
    noise(surf, 4, 2, w - 4, h - 2, inner, 3, random.Random(3))
    gold = (198, 168, 96)
    for y in range(4, 14, 3):
        hline(surf, 6, w - 6, y, gold)


def paint_latch(surf, w, h):
    body = (222, 132, 40)
    rect(surf, 0, 0, w, h, body)
    noise(surf, 0, 0, w, h, body, 6, random.Random(4))
    hline(surf, 1, w - 1, h - 1, (255, 190, 110))
    hline(surf, 1, w - 1, 0, (150, 80, 20))
    circle(surf, w // 2, h // 2, 2, (40, 24, 10))


def paint_ram_piece(surf, w, h):
    board = (40, 122, 78)
    rect(surf, 0, 0, w, h, board)
    noise(surf, 0, 0, w, h, board, 4, random.Random(5))
    vline(surf, 1, 0, h, (70, 160, 110))
    vline(surf, w - 2, 0, h, (24, 90, 58))
    rect(surf, 3, 6, w - 3, 16, (235, 235, 230))
    chip = (18, 18, 22)
    for cy in range(20, h - 12, 12):
        rect(surf, 4, cy, w - 4, cy + 8, chip)
    gold = (206, 176, 100)
    for x in range(2, w - 2, 3):
        if x < w // 2 - 2 or x > w // 2 + 1:
            rect(surf, x, 0, x + 2, 6, gold)
def paint_ssd_slot(surf, w, h):
    wall = (50, 50, 58)
    rect(surf, 0, 0, w, h, wall)
    rect(surf, 2, 2, w - 2, h - 2, (18, 18, 22))
    gold = (198, 168, 96)
    for x in range(3, 12):
        px(surf, x, h // 2, gold)


def paint_ssd_piece(surf, w, h):
    body = (60, 60, 68)
    rect(surf, 0, 0, w, h, body)
    noise(surf, 0, 0, w, h, body, 5, random.Random(21))
    chip = (18, 18, 22)
    rect(surf, 3, 2, w - 15, h - 2, chip)
    gold = (206, 176, 100)
    for x in range(0, 12):
        px(surf, x, h // 2, gold)


def paint_hdd_bay(surf, w, h):
    frame = (55, 55, 62)
    rect(surf, 0, 0, w, h, frame)
    rect(surf, 3, 3, w - 3, h - 3, (20, 20, 24))
    for x in range(6, w - 6, 6):
        vline(surf, x, 6, h - 6, (40, 40, 46))


def paint_hdd_piece(surf, w, h):
    body = (150, 150, 158)
    rect(surf, 0, 0, w, h, body)
    noise(surf, 0, 0, w, h, body, 6, random.Random(31))
    rect(surf, 0, 0, w, 4, (90, 90, 98))
    circle(surf, w // 2, h // 2, min(w, h) // 3, (70, 70, 78))
    circle(surf, w // 2, h // 2, 2, (30, 30, 34))
    label = (230, 230, 225)
    rect(surf, 4, h - 10, w - 4, h - 4, label)
def paint_psu_bay(surf, w, h):
    frame = (55, 55, 62)
    rect(surf, 0, 0, w, h, frame)
    rect(surf, 3, 3, w - 3, h - 3, (20, 20, 24))


def build_sprites(width, height):
    """Gera (uma vez) todos os sprites usados na cena de montagem: board,
    CPU, RAM, PSU e HD vêm de assets/ (arte do "GAMING MASTER"); o resto
    (mesa, soquetes, travas, SSD) é pixel art desenhada em código."""
    return {
        "desk": make_sprite(width // SCALE, height // SCALE, paint_desk),
        "board": load_fit("board.png", 380, 450),
        "cpu_socket": make_sprite(30, 30, paint_cpu_socket),
        "cpu_lever": make_sprite(20, 5, paint_cpu_lever),
        "cpu_piece": load_fit("cpu_piece.png", 92, 92),
        "ram_socket": make_sprite(16, 56, paint_ram_socket),
        "latch": make_sprite(20, 6, paint_latch),
        "ram_piece": load_fit("ram_piece.png", 62, 195),
        "ssd_slot": make_sprite(44, 7, paint_ssd_slot),
        "ssd_piece": make_sprite(42, 6, paint_ssd_piece),
        "hdd_bay": make_sprite(40, 32, paint_hdd_bay),
        "hdd_piece": load_fit("hdd_piece.png", 160, 130),
        "psu_bay": make_sprite(40, 40, paint_psu_bay),
        "psu_piece": load_fit("psu_piece.png", 160, 160),
    }
    }
