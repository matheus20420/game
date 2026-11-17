"""Modelo de jogo da cena de montagem: travas, slots da placa/gabinete e
peças arrastáveis com sprite 3D (giram com Q/E enquanto são arrastadas)."""

import pygame


class Latch:
    """Trava de um encaixe (CPU/RAM). Sem sprite próprio: o clipe já está
    desenhado na arte da placa, então isso só guarda o estado (aberta/
    fechada) e desenha uma luz indicadora sobre o clipe real."""

    def __init__(self, rect):
        self.rect = rect
        self.open = False

    def toggle(self):
        self.open = not self.open

    def draw(self, surf):
        color = (90, 230, 120) if self.open else (230, 150, 60)
        pygame.draw.circle(surf, (18, 18, 22), self.rect.center, 9)
        pygame.draw.circle(surf, color, self.rect.center, 6)


class Slot:
    def __init__(self, kind, rect, latches=None, label="", depends_on=None, bg_sprite=None):
        self.kind = kind
        self.rect = rect
        # Travas que precisam estar TODAS abertas antes de aceitar a peça
        # (a RAM tem uma em cada ponta do slot, não só uma).
        self.latches = latches or []
        self.filled = False
        self.label = label
        # Kind que precisa estar instalado antes deste (ex.: Cooler exige CPU).
        self.depends_on = depends_on
        # Painel de fundo (pixel art) pra encaixes que não têm arte própria
        # na placa, como as baias de HD/Fonte. None quando o encaixe já
        # aparece desenhado na arte da placa (CPU, RAM, GPU, SSD).
        self.bg_sprite = bg_sprite

    def can_accept(self, part, installed_kinds):
        if self.filled or part.kind != self.kind:
            return False
        if self.latches and not all(latch.open for latch in self.latches):
            return False
        if self.depends_on and self.depends_on not in installed_kinds:
            return False
        return True


class Part:
    """Peça arrastável carregada da biblioteca de sprites 3D (pc_sprites).
    `pos` é sempre o centro da peça, pra girar sem "pular" na tela."""

    TRAY_PITCH = 30.0  # inclinação "de vitrine" de uma peça recém-chegada, ainda não instalada

    def __init__(self, kind, lib_name, start_pos, label, scale, install_yaw=0.0, install_pitch=90.0):
        self.kind = kind
        self.lib_name = lib_name
        self.label = label
        self.scale = scale  # escala real (proporção com a placa) — sempre usada, instalada ou não
        self.install_yaw = install_yaw
        self.install_pitch = install_pitch
        self.tray_yaw = 45.0
        self.yaw = self.tray_yaw
        self.pitch = self.TRAY_PITCH
        self.pos = list(start_pos)
        self.start_pos = list(start_pos)
        self.locked = False
        self.dragging = False
        self.pop_timer = 0.0

        # Qual "modelo" dessa categoria está instalado aqui agora (ex.: qual
        # das 9 GPUs, qual wattagem de fonte) — pode trocar com uma compra,
        # sem precisar criar um Part novo; o sprite 3D é sempre o mesmo.
        self.variant_id = None
        self.detail = ""  # linha curta pra loja/manual (ex.: "consumo 90W")
        self.power_w = 0.0  # consumo (W) — pra Fonte, é a capacidade fornecida
        self.price = 0.0
        # Falso quando o jogador nunca comprou essa peça (ex.: o PC do
        # cliente chega só com SSD — o HD nem existe até ser comprado).
        self.owned = True

    def deliver(self):
        """Uma peça nova comprada chega na bancada (não instalada), num
        ângulo de "vitrine" — diferente de só tirar uma peça do encaixe, que
        não move ela (fica largada onde estava)."""
        self.pos = list(self.start_pos)
        self.yaw = self.tray_yaw
        self.pitch = self.TRAY_PITCH
        self.locked = False
        self.dragging = False
        self.pop_timer = 0.0
