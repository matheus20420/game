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
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("PC Builder")
        self.clock = pygame.time.Clock()
        self.running = True
        self.scene = None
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
        """F11 (ou o botão no menu) alterna cheia/janela. Usa o flag SCALED
        do pygame: a tela cheia usa a resolução real do monitor, mas o
        jogo continua desenhando sempre em WIDTH x HEIGHT — o SDL escala
        pra caber (com barra preta se a proporção não bater) e já devolve
        a posição do mouse na escala certa, então nenhuma cena precisa
        saber que isso aconteceu."""
        self.fullscreen = not self.fullscreen
        flags = (pygame.FULLSCREEN | pygame.SCALED) if self.fullscreen else 0
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                else:
                    self.scene.handle_event(event)
            self.scene.update(dt)
            self.scene.draw(self.screen)
            pygame.display.flip()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
