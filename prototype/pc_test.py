import sys
import random
import pygame

pygame.init()
SCALE = 4
WIDTH, HEIGHT = 1400, 820
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("PC Builder - Teste Completo (Python)")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 20)
font_small = pygame.font.SysFont("Arial", 15)

# ------------------------------------------------------------------
# utilitarios de "pixel art": desenha numa Surface pequena e escala
# sem suavizar, pra dar o visual retro/pixelado.
# ------------------------------------------------------------------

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


# ------------------------------------------------------------------
# pintores de cada peca (resolucao interna baixa, de proposito)
# ------------------------------------------------------------------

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


def paint_psu_piece(surf, w, h):
    body = (45, 45, 52)
    rect(surf, 0, 0, w, h, body)
    noise(surf, 0, 0, w, h, body, 5, random.Random(41))
    circle(surf, w // 2, h // 2, min(w, h) // 3, (25, 25, 30))
    for a in range(0, 360, 30):
        import math
        x = int(w / 2 + math.cos(math.radians(a)) * (min(w, h) // 3 - 2))
        y = int(h / 2 + math.sin(math.radians(a)) * (min(w, h) // 3 - 2))
        px(surf, x, y, (60, 60, 68))
    rect(surf, 0, 0, w, 3, (90, 90, 98))


# ------------------------------------------------------------------
# geracao dos sprites
# ------------------------------------------------------------------

desk_sprite = make_sprite(WIDTH // SCALE, HEIGHT // SCALE, paint_desk)
board_sprite = make_sprite(160, 110, paint_board)
cpu_socket_sprite = make_sprite(30, 30, paint_cpu_socket)
cpu_lever_sprite = make_sprite(20, 5, paint_cpu_lever)
cpu_piece_sprite = make_sprite(30, 30, paint_cpu_piece)
ram_socket_sprite = make_sprite(16, 56, paint_ram_socket)
latch_sprite = make_sprite(20, 6, paint_latch)
ram_piece_sprite = make_sprite(13, 52, paint_ram_piece)
ssd_slot_sprite = make_sprite(40, 10, paint_ssd_slot)
ssd_piece_sprite = make_sprite(38, 8, paint_ssd_piece)
hdd_bay_sprite = make_sprite(40, 32, paint_hdd_bay)
hdd_piece_sprite = make_sprite(38, 30, paint_hdd_piece)
psu_bay_sprite = make_sprite(40, 40, paint_psu_bay)
psu_piece_sprite = make_sprite(38, 38, paint_psu_piece)


# ------------------------------------------------------------------
# modelo de jogo
# ------------------------------------------------------------------

class Latch:
    def __init__(self, rect_, sprite):
        self.rect = rect_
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
    def __init__(self, kind, rect_, sprite, needs_latch=False, latch=None, label=""):
        self.kind = kind
        self.rect = rect_
        self.sprite = sprite
        self.needs_latch = needs_latch
        self.latch = latch
        self.filled = False
        self.label = label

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


BOARD_POS = (60, 60)
board_rect = board_sprite.get_rect(topleft=BOARD_POS)

cpu_socket_rect = cpu_socket_sprite.get_rect(topleft=(BOARD_POS[0] + 60, BOARD_POS[1] + 40))
cpu_lever = Latch(pygame.Rect(cpu_socket_rect.right + 4, cpu_socket_rect.centery - 10, 80, 20), cpu_lever_sprite)
cpu_slot = Slot("CPU", cpu_socket_rect, cpu_socket_sprite, needs_latch=True, latch=cpu_lever, label="CPU")

ram_socket_rect = ram_socket_sprite.get_rect(topleft=(BOARD_POS[0] + 420, BOARD_POS[1] + 40))
ram_latch = Latch(pygame.Rect(ram_socket_rect.x - 8, ram_socket_rect.bottom + 4, ram_socket_rect.width + 16, 24), latch_sprite)
ram_slot = Slot("RAM", ram_socket_rect, ram_socket_sprite, needs_latch=True, latch=ram_latch, label="RAM")

ssd_slot_rect = ssd_slot_sprite.get_rect(topleft=(BOARD_POS[0] + 60, BOARD_POS[1] + 320))
ssd_slot = Slot("SSD", ssd_slot_rect, ssd_slot_sprite, needs_latch=False, label="SSD")

BAY_POS = (860, 60)
hdd_bay_rect = hdd_bay_sprite.get_rect(topleft=(BAY_POS[0], BAY_POS[1]))
hdd_slot = Slot("HDD", hdd_bay_rect, hdd_bay_sprite, needs_latch=False, label="HD")

psu_bay_rect = psu_bay_sprite.get_rect(topleft=(BAY_POS[0], BAY_POS[1] + 200))
psu_slot = Slot("PSU", psu_bay_rect, psu_bay_sprite, needs_latch=False, label="Fonte")

slots = [cpu_slot, ram_slot, ssd_slot, hdd_slot, psu_slot]
latches = [cpu_lever, ram_latch]

TRAY_Y = 620
parts = [
    Part("CPU", cpu_piece_sprite, (80, TRAY_Y), "CPU"),
    Part("RAM", ram_piece_sprite, (240, TRAY_Y - 20), "RAM"),
    Part("SSD", ssd_piece_sprite, (400, TRAY_Y + 30), "SSD"),
    Part("HDD", hdd_piece_sprite, (560, TRAY_Y), "HD"),
    Part("PSU", psu_piece_sprite, (760, TRAY_Y), "Fonte"),
]

message = "Abra as travas (CPU e RAM) antes de encaixar. Arraste cada peca ate o slot certo. R = reiniciar."
dragging_part = None
POP_DURATION = 0.14


def reset_all():
    global message
    for p in parts:
        p.reset()
    for s in slots:
        s.filled = False
    for l in latches:
        l.open = False
    message = "Reiniciado."


def find_slot_under(part):
    for s in slots:
        if s.kind == part.kind and part.rect.colliderect(s.rect):
            return s
    return None


running = True
while running:
    dt = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                reset_all()
            elif event.key == pygame.K_ESCAPE:
                running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos
            clicked_latch = False
            for l in latches:
                if l.rect.collidepoint(mx, my):
                    l.toggle()
                    message = ("Trava/alavanca aberta." if l.open else "Trava/alavanca fechada.")
                    clicked_latch = True
                    break
            if not clicked_latch:
                for p in reversed(parts):
                    if not p.locked and p.rect.collidepoint(mx, my):
                        dragging_part = p
                        p.dragging = True
                        p.drag_offset = (p.rect.x - mx, p.rect.y - my)
                        break
        elif event.type == pygame.MOUSEBUTTONUP:
            if dragging_part:
                p = dragging_part
                p.dragging = False
                slot = find_slot_under(p)
                if slot and slot.can_accept(p):
                    p.rect.center = slot.rect.center
                    p.locked = True
                    p.pop_timer = POP_DURATION
                    slot.filled = True
                    if slot.needs_latch and slot.latch:
                        slot.latch.open = False
                    message = f"{p.label} instalado!"
                    if all(s.filled for s in slots):
                        message = "PC montado! Todas as pecas instaladas."
                else:
                    p.rect.topleft = p.start_pos
                dragging_part = None
        elif event.type == pygame.MOUSEMOTION:
            if dragging_part:
                mx, my = event.pos
                dragging_part.rect.x = mx + dragging_part.drag_offset[0]
                dragging_part.rect.y = my + dragging_part.drag_offset[1]

    for p in parts:
        if p.pop_timer > 0:
            p.pop_timer = max(0.0, p.pop_timer - dt)

    screen.blit(desk_sprite, (0, 0))
    screen.blit(board_sprite, board_rect.topleft)

    for s in slots:
        would_accept = dragging_part is not None and dragging_part.kind == s.kind and dragging_part.rect.colliderect(s.rect) and s.can_accept(dragging_part)
        would_reject = dragging_part is not None and dragging_part.kind == s.kind and dragging_part.rect.colliderect(s.rect) and not would_accept
        img = s.sprite.copy()
        if would_accept:
            tint = pygame.Surface(img.get_size(), pygame.SRCALPHA)
            tint.fill((60, 200, 90, 90))
            img.blit(tint, (0, 0))
        elif would_reject:
            tint = pygame.Surface(img.get_size(), pygame.SRCALPHA)
            tint.fill((200, 60, 60, 90))
            img.blit(tint, (0, 0))
        screen.blit(img, s.rect.topleft)
        lbl = font_small.render(s.label, True, (220, 220, 220))
        screen.blit(lbl, (s.rect.centerx - lbl.get_width() // 2, s.rect.top - 18))

    for l in latches:
        l.draw(screen)

    for p in parts:
        if p == dragging_part:
            continue
        img = p.sprite
        r = p.rect
        if p.pop_timer > 0:
            t = p.pop_timer / POP_DURATION
            scale = 1.0 + 0.18 * (1.0 - abs(t - 0.5) * 2)
            img = pygame.transform.scale(p.sprite, (int(p.rect.width * scale), int(p.rect.height * scale)))
            r = img.get_rect(center=p.rect.center)
        screen.blit(img, r.topleft)
        if not p.locked:
            lbl = font_small.render(p.label, True, (200, 200, 200))
            screen.blit(lbl, (p.rect.centerx - lbl.get_width() // 2, p.rect.bottom + 2))

    if dragging_part:
        screen.blit(dragging_part.sprite, dragging_part.rect.topleft)

    installed = sum(1 for s in slots if s.filled)
    status = f"Instalado: {installed}/{len(slots)}"
    screen.blit(font.render(status, True, (230, 230, 230)), (20, HEIGHT - 60))
    screen.blit(font.render(message, True, (255, 255, 150)), (20, HEIGHT - 34))
    screen.blit(font_small.render("R = reiniciar | ESC = sair", True, (200, 200, 200)), (20, 20))

    pygame.display.flip()

pygame.quit()
sys.exit()
