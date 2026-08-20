import sys
import pygame

pygame.init()
WIDTH, HEIGHT = 900, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("PC Builder - Teste RAM (Python)")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 20)

DESK = (92, 60, 38)
BOARD = (26, 78, 50)
SOCKET = (40, 40, 46)
SOCKET_VALID = (60, 160, 80)
SOCKET_INVALID = (170, 60, 60)
LATCH_CLOSED = (200, 120, 40)
LATCH_OPEN = (240, 170, 90)
RAM_COLOR = (48, 130, 84)
GOLD = (198, 168, 96)
WHITE = (235, 235, 230)
TEXT_COLOR = (230, 230, 230)
MSG_COLOR = (255, 255, 150)

board_rect = pygame.Rect(150, 100, 400, 280)
socket_rect = pygame.Rect(board_rect.x + 260, board_rect.y + 40, 50, 200)
latch_rect = pygame.Rect(socket_rect.x - 5, socket_rect.bottom + 2, socket_rect.width + 10, 18)

ram_size = (42, 150)
ram_start_pos = (650, 200)
ram_rect = pygame.Rect(*ram_start_pos, *ram_size)

latch_open = False
ram_locked = False
dragging = False
drag_offset = (0, 0)
message = "Clique na trava (laranja) para abrir, depois arraste a RAM (azul) ate o slot. R = reiniciar."

pop_timer = 0.0
POP_DURATION = 0.14


def reset():
    global latch_open, ram_locked, dragging, message, pop_timer
    ram_rect.topleft = ram_start_pos
    latch_open = False
    ram_locked = False
    dragging = False
    pop_timer = 0.0
    message = "Reiniciado."


running = True
while running:
    dt = clock.tick(60) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                reset()
            elif event.key == pygame.K_ESCAPE:
                running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos
            if latch_rect.collidepoint(mx, my) and not ram_locked:
                latch_open = not latch_open
                message = "Trava aberta." if latch_open else "Trava fechada."
            elif ram_rect.collidepoint(mx, my) and not ram_locked:
                dragging = True
                drag_offset = (ram_rect.x - mx, ram_rect.y - my)
        elif event.type == pygame.MOUSEBUTTONUP:
            if dragging:
                dragging = False
                if ram_rect.colliderect(socket_rect) and latch_open and not ram_locked:
                    ram_rect.center = socket_rect.center
                    ram_locked = True
                    latch_open = False
                    pop_timer = POP_DURATION
                    message = "RAM encaixada! Trava fechou sozinha."
                else:
                    if ram_rect.colliderect(socket_rect):
                        message = "Nao encaixou (trava fechada) - voltou pra bandeja."
                    ram_rect.topleft = ram_start_pos
        elif event.type == pygame.MOUSEMOTION:
            if dragging:
                mx, my = event.pos
                ram_rect.x = mx + drag_offset[0]
                ram_rect.y = my + drag_offset[1]

    if pop_timer > 0:
        pop_timer = max(0.0, pop_timer - dt)

    screen.fill(DESK)
    pygame.draw.rect(screen, BOARD, board_rect, border_radius=6)

    would_accept = dragging and ram_rect.colliderect(socket_rect) and latch_open and not ram_locked
    would_reject = dragging and ram_rect.colliderect(socket_rect) and not would_accept
    socket_color = SOCKET_VALID if would_accept else (SOCKET_INVALID if would_reject else SOCKET)
    pygame.draw.rect(screen, socket_color, socket_rect)
    for gy in range(socket_rect.bottom - 16, socket_rect.bottom - 4, 4):
        pygame.draw.line(screen, GOLD, (socket_rect.x + 4, gy), (socket_rect.right - 4, gy), 2)

    latch_color = LATCH_OPEN if latch_open else LATCH_CLOSED
    pygame.draw.rect(screen, latch_color, latch_rect, border_radius=4)

    draw_ram = ram_rect.copy()
    if pop_timer > 0:
        t = pop_timer / POP_DURATION
        scale = 1.0 + 0.18 * (1.0 - abs(t - 0.5) * 2)
        cx, cy = ram_rect.center
        draw_ram = pygame.Rect(0, 0, int(ram_rect.width * scale), int(ram_rect.height * scale))
        draw_ram.center = (cx, cy)

    pygame.draw.rect(screen, RAM_COLOR, draw_ram)
    pygame.draw.rect(screen, WHITE, (draw_ram.x + 4, draw_ram.y + 8, draw_ram.width - 8, 18))
    pygame.draw.rect(screen, GOLD, (draw_ram.x + 3, draw_ram.bottom - 10, draw_ram.width - 6, 8))

    status = f"Trava: {'ABERTA' if latch_open else 'fechada'}   |   RAM: {'ENCAIXADA' if ram_locked else 'solta'}"
    screen.blit(font.render(status, True, TEXT_COLOR), (20, HEIGHT - 60))
    screen.blit(font.render(message, True, MSG_COLOR), (20, HEIGHT - 34))
    hint = "Clique na trava (laranja) para abrir | arraste a RAM (azul) ate o slot | R = reiniciar | ESC = sair"
    screen.blit(font.render(hint, True, TEXT_COLOR), (20, 20))

    pygame.display.flip()

pygame.quit()
sys.exit()
