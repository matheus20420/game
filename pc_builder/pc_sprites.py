"""Carregador dos sprites de pecas de PC para Pygame.

Uso basico:
    import pygame
    from pc_sprites import SpriteLibrary
    lib = SpriteLibrary("frames")              # pasta com sprites.json
    ram = lib.get("memoria_ram")
    img = ram.frame(yaw=45, pitch=30)           # Surface do angulo mais proximo
    tela.blit(img, img.get_rect(center=(x, y))) # o pivo e sempre o centro do quadro

Angulos disponiveis: yaw 0..337.5 (passo 22.5) e pitch 90, 60, 30, 0, -30, -60, -90.
  yaw   = giro em volta do eixo vertical (0 = frente da peca virada para a camera)
  pitch = inclinacao da camera (90 = vista de cima, -90 = vista de baixo)
"""
import json
import os
import pygame


class ComponentSprite:
    def __init__(self, root, name, meta):
        self.root, self.name, self.meta = root, name, meta
        self.yaws = meta["yaws"]
        self.pitches = meta["pitches"]
        self.px_per_mm = meta["px_por_mm"]
        self.size = meta["tamanho_quadro_px"]
        self.anchors = meta.get("encaixes_vista_topo_px", {})
        self._cache = {}
        self._scaled = {}

    @staticmethod
    def _wrap(a):
        return a % 360.0

    def nearest(self, yaw, pitch):
        yaw = self._wrap(yaw)
        y = min(self.yaws, key=lambda v: min(abs(v - yaw), 360 - abs(v - yaw)))
        p = min(self.pitches, key=lambda v: abs(v - pitch))
        return y, p

    def frame(self, yaw=0, pitch=0, scale=1.0):
        y, p = self.nearest(yaw, pitch)
        key = (y, p)
        if key not in self._cache:
            fn = self.meta["arquivo"].format(pitch=p, yaw=y)
            path = os.path.join(self.root, self.meta["pasta"], fn)
            self._cache[key] = pygame.image.load(path).convert_alpha()
        img = self._cache[key]
        if abs(scale - 1.0) < 1e-3:
            return img
        skey = (y, p, round(scale, 3))
        if skey not in self._scaled:
            s = max(1, int(self.size * scale))
            self._scaled[skey] = pygame.transform.smoothscale(img, (s, s))
        return self._scaled[skey]

    def preload(self):
        for p in self.pitches:
            for y in self.yaws:
                self.frame(y, p)


class SpriteLibrary:
    def __init__(self, root="frames"):
        self.root = root
        with open(os.path.join(root, "sprites.json"), encoding="utf-8") as f:
            self.meta = json.load(f)
        self._items = {}

    def names(self):
        return list(self.meta)

    def get(self, name):
        if name not in self._items:
            self._items[name] = ComponentSprite(self.root, name, self.meta[name])
        return self._items[name]
