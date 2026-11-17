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

    TRAY_PITCH = 30.0  # inclinação "de vitrine" enquanto não está instalada

    def __init__(self, kind, lib_name, start_pos, label, scale, tray_scale, install_yaw=0.0, install_pitch=90.0):
        self.kind = kind
        self.lib_name = lib_name
        self.label = label
        self.scale = scale  # escala "de verdade" (proporção real com a placa), usada ao segurar/instalar
        self.tray_scale = tray_scale  # escala fixa, só pro ícone na bandeja (senão GPU não cabe do lado de uma RAM)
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

    def reset(self):
        self.pos = list(self.start_pos)
        self.yaw = self.tray_yaw
        self.pitch = self.TRAY_PITCH
        self.locked = False
        self.dragging = False
        self.pop_timer = 0.0


class Cable:
    """Plugue de energia da fonte (24 pinos, 8 pinos da CPU, SATA do HD).
    Sem sprite 3D: é desenhado como um plugue + fio curvo direto no código."""

    def __init__(self, cable_id, label, origin, target_pos, color, depends_on=()):
        self.id = cable_id
        self.label = label
        self.origin = list(origin)  # onde o plugue "mora" quando solto, perto da fonte
        self.target_pos = target_pos  # ponto de encaixe (placa ou outra peça)
        self.color = color
        self.depends_on = depends_on  # kinds que precisam estar instalados antes de poder ligar
        self.pos = list(origin)
        self.connected = False
        self.dragging = False

    def reset(self):
        self.pos = list(self.origin)
        self.connected = False
        self.dragging = False
