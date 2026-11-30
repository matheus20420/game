"""Tela de início: título, subtítulo e os botões Novo Jogo / Sair."""

import pygame

from constants import HEIGHT, WIDTH

BG_COLOR = (18, 24, 21)
TITLE_COLOR = (205, 240, 210)
SUBTITLE_COLOR = (190, 200, 195)
BUTTON_COLOR = (217, 230, 220)
BUTTON_HOVER_COLOR = (235, 245, 238)
BUTTON_TEXT_COLOR = (25, 32, 28)
HINT_COLOR = (150, 158, 153)


class Button:
    def __init__(self, rect, label, callback):
        self.rect = rect
        self.label = label
        self.callback = callback
        self.hovered = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.callback()

    def draw(self, surface, font):
        color = BUTTON_HOVER_COLOR if self.hovered else BUTTON_COLOR
        pygame.draw.rect(surface, color, self.rect, border_radius=10)
        label_surf = font.render(self.label, True, BUTTON_TEXT_COLOR)
        surface.blit(label_surf, label_surf.get_rect(center=self.rect.center))


class MenuScene:
    def __init__(self, on_play, on_quit, on_play_business=None, on_toggle_fullscreen=None, is_fullscreen=None):
        self.on_quit = on_quit
        self.is_fullscreen = is_fullscreen or (lambda: False)
        self.title_font = pygame.font.SysFont("Arial", 64, bold=True)
        self.subtitle_font = pygame.font.SysFont("Arial", 24)
        self.button_font = pygame.font.SysFont("Arial", 28, bold=True)
        self.hint_font = pygame.font.SysFont("Arial", 16)

        # Tamanho lógico fixo (não o da tela/janela real — ver main.py):
        # o menu sempre desenha em WIDTH x HEIGHT, escalado depois pra
        # caber na tela de verdade, mesmo em tela cheia.
        w, h = WIDTH, HEIGHT
        self.size = (w, h)
        cx, cy = w // 2, h // 2
        self.buttons = [
            Button(pygame.Rect(cx - 160, cy + 10, 320, 64), "MODO CONSERTO", on_play),
            Button(pygame.Rect(cx - 160, cy + 92, 320, 64), "MODO EMPRESA", on_play_business or on_play),
        ]
        # Botão de tela cheia só aparece se o jogo (main.py) oferecer a
        # função — o rótulo muda sozinho de acordo com o estado atual.
        self.fullscreen_button = None
        if on_toggle_fullscreen is not None:
            self.fullscreen_button = Button(
                pygame.Rect(cx - 160, cy + 174, 320, 64), "TELA CHEIA", on_toggle_fullscreen,
            )
            self.buttons.append(self.fullscreen_button)
        sair_y = cy + (256 if self.fullscreen_button else 174)
        self.buttons.append(Button(pygame.Rect(cx - 160, sair_y, 320, 64), "SAIR", on_quit))
        self.hint_y = sair_y + 64 + 34

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.on_quit()
            return
        for button in self.buttons:
            button.handle_event(event)

    def update(self, dt):
        pass

    def draw(self, surface):
        surface.fill(BG_COLOR)
        w, h = self.size
        cx, cy = w // 2, h // 2

        title_surf = self.title_font.render("PC BUILDER", True, TITLE_COLOR)
        surface.blit(title_surf, title_surf.get_rect(center=(cx, cy - 140)))

        subtitle_surf = self.subtitle_font.render(
            "monte seu computador, peça por peça", True, SUBTITLE_COLOR
        )
        surface.blit(subtitle_surf, subtitle_surf.get_rect(center=(cx, cy - 80)))

        if self.fullscreen_button is not None:
            self.fullscreen_button.label = "JANELA" if self.is_fullscreen() else "TELA CHEIA"

        for button in self.buttons:
            button.draw(surface, self.button_font)

        hint_surf = self.hint_font.render("ESC = sair   |   F11 = tela cheia", True, HINT_COLOR)
        surface.blit(hint_surf, hint_surf.get_rect(center=(cx, self.hint_y)))
