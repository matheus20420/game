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
        )

    def start_game(self):
        self.scene = BuildScene(on_back_to_menu=self.show_menu)

    def start_business(self):
        self.scene = BuildScene(on_back_to_menu=self.show_menu, mode="business")

    def quit(self):
        self.running = False

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self.scene.handle_event(event)
            self.scene.update(dt)
            self.scene.draw(self.screen)
            pygame.display.flip()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
