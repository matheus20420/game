"""Ponto de entrada: abre a tela de início e troca para a cena de
montagem quando o jogador clica em Novo Jogo."""

import sys

import pygame

from build_scene import BuildScene
from constants import FPS, HEIGHT, WIDTH
from menu_scene import MenuScene


class Game:
    def __init__(self):
        pygame.init()
        self.fullscreen = False
        # Canvas lógico: o jogo (menu e cenas) SEMPRE desenha aqui, em
        # WIDTH x HEIGHT, não importa o tamanho real da janela/tela — pra
        # tela cheia, esse canvas é escalado pra caber na tela de verdade
        # (ver `_update_render_rect`/`_blit_canvas`), com barra preta se a
        # proporção não bater exatamente.
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("PC Builder")
        self.clock = pygame.time.Clock()
        self.running = True
        self.scene = None
        self._update_render_rect()
        self.show_menu()

    def show_menu(self):
        self.scene = MenuScene(
            on_play=self.start_game,
            on_quit=self.quit,
            on_play_business=self.start_business,
            on_toggle_fullscreen=self.toggle_fullscreen,
            is_fullscreen=lambda: self.fullscreen,
        )

    def start_game(self):
        self.scene = BuildScene(on_back_to_menu=self.show_menu)

    def start_business(self):
        self.scene = BuildScene(on_back_to_menu=self.show_menu, mode="business")

    def quit(self):
        self.running = False

    def toggle_fullscreen(self):
        """F11 (ou o botão no menu) alterna cheia/janela.

        Importante: NÃO usa o flag `pygame.SCALED` — ele depende de um
        "renderer" de SDL que falha ("failed to create renderer") em
        algumas máquinas/drivers. Em vez disso, a tela cheia pede a
        resolução nativa do monitor (0, 0) e a gente mesmo escala o
        canvas lógico pra caber nela, em `_blit_canvas` — e traduz a
        posição do mouse de volta pra essa escala, em `_translate_event`.
        """
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self._update_render_rect()

    def _update_render_rect(self):
        """Onde o canvas WIDTH x HEIGHT cabe dentro da janela/tela atual,
        preservando a proporção — recalculado sempre que a janela muda de
        tamanho (tela cheia liga/desliga, ou redimensiona)."""
        sw, sh = self.screen.get_size()
        scale = min(sw / WIDTH, sh / HEIGHT)
        rw, rh = max(1, round(WIDTH * scale)), max(1, round(HEIGHT * scale))
        self.render_rect = pygame.Rect((sw - rw) // 2, (sh - rh) // 2, rw, rh)
        self.render_scale = scale

    def _translate_event(self, event):
        """Eventos de mouse chegam na escala da tela real — converte pra
        coordenada do canvas lógico 1400x820, que é o que as cenas
        entendem (elas nunca ficam sabendo que a janela mudou de escala)."""
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            sx, sy = event.pos
            event.pos = (
                (sx - self.render_rect.x) / self.render_scale,
                (sy - self.render_rect.y) / self.render_scale,
            )
        return event

    def _blit_canvas(self):
        if self.render_scale == 1.0 and self.render_rect.topleft == (0, 0):
            self.screen.blit(self.canvas, (0, 0))
        else:
            self.screen.fill((0, 0, 0))
            scaled = pygame.transform.smoothscale(self.canvas, self.render_rect.size)
            self.screen.blit(scaled, self.render_rect.topleft)

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                else:
                    self.scene.handle_event(self._translate_event(event))
            self.scene.update(dt)
            self.scene.draw(self.canvas)
            self._blit_canvas()
            pygame.display.flip()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
