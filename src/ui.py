"""Componentes de interfaz: botones animados, paneles y fondo decorativo."""
import math
import random

import pygame

from src import fx, theme


class Boton:
    """Boton con animacion de hover, foco de teclado y feedback de pulsacion."""

    def __init__(self, texto, accion, primario=False, icono=None):
        self.texto = texto
        self.accion = accion
        self.primario = primario
        self.icono = icono
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.hover = 0.0      # 0..1 interpolado
        self.pulso = 0.0      # feedback al hacer click
        self.enfocado = False

    def actualizar(self, mouse_pos):
        objetivo = 1.0 if (self.rect.collidepoint(mouse_pos) or self.enfocado) else 0.0
        self.hover += (objetivo - self.hover) * 0.25
        if self.pulso > 0:
            self.pulso *= 0.82
            if self.pulso < 0.02:
                self.pulso = 0.0

    def presionar(self):
        self.pulso = 1.0

    def dibujar(self, pantalla):
        h = fx.ease_out_cubic(max(0.0, min(1.0, self.hover)))

        # Se agranda levemente en hover y se hunde al presionar
        crecer = int(6 * h - 4 * self.pulso)
        rect = self.rect.inflate(crecer, crecer // 2)
        desplazamiento_y = int(2 * self.pulso)
        rect = rect.move(0, desplazamiento_y)

        if self.primario:
            base = fx.lerp_color(theme.NARANJA, theme.DORADO, h)
            color_texto = (32, 24, 16)
        else:
            base = fx.lerp_color(theme.PANEL, theme.PANEL_CLARO, h)
            color_texto = fx.lerp_color(theme.TEXTO_SUAVE, theme.TEXTO, h)

        # Sombra proyectada (se acorta al presionar)
        sombra_off = int(6 * (1 - self.pulso * 0.7))
        sombra = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(sombra, (8, 9, 20, 120), sombra.get_rect(), border_radius=14)
        pantalla.blit(sombra, (rect.x, rect.y + sombra_off))

        pygame.draw.rect(pantalla, base, rect, border_radius=14)

        # Brillo superior (efecto de material)
        brillo = pygame.Surface((rect.width - 8, rect.height // 2), pygame.SRCALPHA)
        pygame.draw.rect(brillo, (255, 255, 255, int(30 + 30 * h)), brillo.get_rect(),
                         border_radius=12)
        pantalla.blit(brillo, (rect.x + 4, rect.y + 3))

        # Borde de acento cuando esta activo
        if h > 0.05:
            borde = theme.DORADO_CLARO if self.primario else theme.VERDE_MENTA
            pygame.draw.rect(pantalla, (*borde, int(220 * h)), rect, 2, border_radius=14)

        etiqueta = f'{self.icono}  {self.texto}' if self.icono else self.texto
        theme.texto(pantalla, etiqueta, 25, rect.center, color_texto,
                    desplazamiento_sombra=1)


class ListaBotones:
    """Agrupa botones con navegacion por teclado y layout vertical centrado."""

    def __init__(self, definiciones, centro_x, inicio_y, separacion=64, ancho=320, alto=52):
        self.botones = [Boton(t, a, primario=p, icono=i)
                        for (t, a, p, i) in definiciones]
        self.indice = 0
        for i, b in enumerate(self.botones):
            b.rect = pygame.Rect(centro_x - ancho // 2, inicio_y + i * separacion, ancho, alto)
        self._sincronizar_foco()

    def _sincronizar_foco(self):
        for i, b in enumerate(self.botones):
            b.enfocado = (i == self.indice)

    def mover(self, delta):
        self.indice = (self.indice + delta) % len(self.botones)
        self._sincronizar_foco()

    def apuntar_a_mouse(self, mouse_pos):
        for i, b in enumerate(self.botones):
            if b.rect.collidepoint(mouse_pos):
                if self.indice != i:
                    self.indice = i
                    self._sincronizar_foco()
                return

    def activar_actual(self):
        boton = self.botones[self.indice]
        boton.presionar()
        return boton.accion

    def click(self, mouse_pos):
        for b in self.botones:
            if b.rect.collidepoint(mouse_pos):
                b.presionar()
                return b.accion
        return None

    def actualizar(self, mouse_pos):
        for b in self.botones:
            b.actualizar(mouse_pos)

    def dibujar(self, pantalla):
        for b in self.botones:
            b.dibujar(pantalla)


class FondoAnimado:
    """Cielo con degradado, montanas en capas y particulas flotantes."""

    def __init__(self, ancho, alto, colores_cielo=None):
        self.ancho, self.alto = ancho, alto
        colores = colores_cielo or [(38, 44, 92), (92, 78, 148), (226, 138, 122)]
        self.cielo = fx.superficie_gradiente(ancho, alto, colores)
        self.vignette = fx.vignette(ancho, alto, intensidad=120)
        self.tiempo = 0

        self.motas = [
            {'x': random.uniform(0, ancho), 'y': random.uniform(0, alto),
             'r': random.uniform(1.0, 2.8), 'v': random.uniform(0.12, 0.45),
             'fase': random.uniform(0, math.pi * 2)}
            for _ in range(46)
        ]
        self.montanas = self._crear_montanas()

    def _crear_montanas(self):
        capas = []
        specs = [
            (self.alto * 0.62, (44, 52, 96), 150, 0.18),
            (self.alto * 0.72, (34, 40, 76), 110, 0.32),
            (self.alto * 0.82, (24, 28, 56), 80, 0.5),
        ]
        for base_y, color, altura, vel in specs:
            sup = pygame.Surface((self.ancho * 2, self.alto), pygame.SRCALPHA)
            puntos = [(0, self.alto)]
            x = 0
            random.seed(int(base_y))
            while x <= self.ancho * 2:
                puntos.append((x, base_y - random.uniform(0, altura)))
                x += random.randint(60, 130)
            puntos.append((self.ancho * 2, self.alto))
            pygame.draw.polygon(sup, color, puntos)
            capas.append({'sup': sup, 'vel': vel})
        random.seed()
        return capas

    def actualizar(self):
        self.tiempo += 1
        for m in self.motas:
            m['y'] -= m['v']
            m['x'] += math.sin(self.tiempo * 0.01 + m['fase']) * 0.25
            if m['y'] < -5:
                m['y'] = self.alto + 5
                m['x'] = random.uniform(0, self.ancho)

    def dibujar(self, pantalla):
        pantalla.blit(self.cielo, (0, 0))

        # Montanas con desplazamiento lento continuo
        for capa in self.montanas:
            offset = -(self.tiempo * capa['vel'] * 0.25) % self.ancho
            pantalla.blit(capa['sup'], (offset - self.ancho, 0))

        # Motas de luz
        for m in self.motas:
            brillo = 0.55 + 0.45 * math.sin(self.tiempo * 0.04 + m['fase'])
            radio = max(1, int(m['r']))
            sup = pygame.Surface((radio * 2, radio * 2), pygame.SRCALPHA)
            pygame.draw.circle(sup, (255, 236, 190, int(190 * brillo)), (radio, radio), radio)
            pantalla.blit(sup, (int(m['x']), int(m['y'])))

        pantalla.blit(self.vignette, (0, 0))


def panel(pantalla, rect, alpha=235, color_borde=None, radio=18):
    """Panel oscuro translucido con borde de acento."""
    sup = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(sup, (*theme.NOCHE, alpha), sup.get_rect(), border_radius=radio)
    pantalla.blit(sup, rect)
    if color_borde:
        pygame.draw.rect(pantalla, color_borde, rect, 2, border_radius=radio)


def oscurecer(pantalla, alpha=150):
    capa = pygame.Surface(pantalla.get_size(), pygame.SRCALPHA)
    capa.fill((8, 9, 20, alpha))
    pantalla.blit(capa, (0, 0))
