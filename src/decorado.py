"""Decorado ambiental generado por codigo (sin assets).

Da vida y profundidad al mundo con primitivas de pygame en varias capas de
parallax: nubes que derivan, colinas, arboles y arbustos, flores, piedras y
-de noche- estrellas, luna y luciernagas. Todo sprite estatico se
pre-renderiza una sola vez; solo el pasto, las nubes y las luciernagas se
animan en vivo con operaciones baratas para no castigar el rendimiento en el
navegador (WASM).
"""
import math
import random

import pygame

from src import config


class Decorado:
    def __init__(self, numero, ancho_mundo, es_noche):
        self.es_noche = es_noche
        self.ancho_mundo = ancho_mundo
        self.tiempo = 0
        self.y_suelo = config.SUELO_Y + config.CUY_ALTO
        rng = random.Random(numero * 7919 + 13)

        # --- sprites pre-renderizados ---
        self._sprites_arbol = [self._crear_arbol(rng, es_noche, escala=s)
                               for s in (1.0, 1.2, 0.85)]
        self._sprites_arbol_lejano = [self._crear_arbol(rng, es_noche, escala=0.7, lejano=True)
                                      for _ in range(2)]
        self._sprites_arbusto = [self._crear_arbusto(rng, es_noche) for _ in range(2)]
        self._sprite_piedra = self._crear_piedra()
        self._sprites_nube = [self._crear_nube(rng, es_noche) for _ in range(3)]
        self._colina = self._crear_colinas(rng, es_noche)
        if es_noche:
            self._luna = self._crear_luna()
            # Sprites pre-renderizados reutilizables (evitan crear una Surface
            # por estrella/luciernaga en cada frame -> clave para WASM).
            self._spr_estrella = {}
            for r in (1, 2):
                sp = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(sp, (255, 255, 235), (r + 1, r + 1), r)
                self._spr_estrella[r] = sp
            self._spr_luciernaga = pygame.Surface((12, 12), pygame.SRCALPHA)
            pygame.draw.circle(self._spr_luciernaga, (200, 255, 150, 220), (6, 6), 5)
            pygame.draw.circle(self._spr_luciernaga, (255, 255, 210), (6, 6), 2)

        # --- instancias distribuidas por el mundo ---
        self.arboles = []
        self.arbustos = []
        self.flores = []
        self.piedras = []
        x = 80
        while x < ancho_mundo:
            if rng.random() < 0.55:
                self.arboles.append((x, rng.choice(self._sprites_arbol)))
            if rng.random() < 0.7:
                self.arbustos.append((x + rng.randint(-30, 30), rng.choice(self._sprites_arbustos)))
            if rng.random() < 0.6:
                self.flores.append((x + rng.randint(-45, 45), self._color_flor(rng, es_noche)))
            if rng.random() < 0.4:
                self.piedras.append(x + rng.randint(-25, 45))
            x += rng.randint(95, 200)

        self.arboles_lejanos = []
        x = 0
        while x < ancho_mundo:
            self.arboles_lejanos.append((x, rng.choice(self._sprites_arbol_lejano)))
            x += rng.randint(75, 150)

        self.nubes = []
        x = -200
        while x < ancho_mundo + 400:
            self.nubes.append([float(x), rng.randint(24, 180),
                               rng.choice(self._sprites_nube), rng.uniform(0.06, 0.16)])
            x += rng.randint(240, 480)

        self.estrellas = []
        self.luciernagas = []
        if es_noche:
            for _ in range(110):
                self.estrellas.append((rng.randint(0, config.ANCHO), rng.randint(0, 340),
                                       rng.uniform(0, 6.28), rng.choice([1, 1, 2])))
            for _ in range(max(6, int(ancho_mundo / 240))):
                self.luciernagas.append([rng.uniform(0, ancho_mundo),
                                         rng.uniform(self.y_suelo - 190, self.y_suelo - 20),
                                         rng.uniform(0, 6.28)])

    # ------------------------------------------------------------- update

    def actualizar(self):
        self.tiempo += 1
        for nube in self.nubes:
            nube[0] += nube[3]
            if nube[0] > self.ancho_mundo + 300:
                nube[0] = -260

    # ------------------------------------------------------------- capas

    def dibujar_cielo(self, pantalla, cam, sx, sy):
        """Estrellas, luna y nubes. Parallax lento (fondo lejano)."""
        if self.es_noche:
            ox, oy = sx * 0.1, sy * 0.1
            for ex, ey, fase, r in self.estrellas:
                brillo = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(self.tiempo * 0.05 + fase))
                spr = self._spr_estrella[r]
                spr.set_alpha(int(210 * brillo))
                pantalla.blit(spr, (ex + ox, ey + oy))
            pantalla.blit(self._luna, (600 - cam * 0.08 + ox, 20 + oy))

        for x, y, sprite, _vel in self.nubes:
            px = x - cam * 0.28 + sx * 0.2
            if -260 <= px <= config.ANCHO + 40:
                pantalla.blit(sprite, (px, y + sy * 0.2))

    def dibujar_lejano(self, pantalla, cam, sx, sy):
        """Colinas y arboles lejanos en silueta. Parallax medio."""
        cx = -cam * 0.45 + sx * 0.4
        ancho_col = self._colina.get_width()
        inicio = int(cx % ancho_col) - ancho_col
        for i in range(inicio, config.ANCHO + ancho_col, ancho_col):
            pantalla.blit(self._colina, (i, self.y_suelo - self._colina.get_height() + 30 + sy * 0.4))

        for x, sprite in self.arboles_lejanos:
            px = x - cam * 0.62 + sx * 0.55
            if -80 <= px <= config.ANCHO + 20:
                pantalla.blit(sprite, (px, self.y_suelo - sprite.get_height() + 8))

    def dibujar_suelo_atras(self, pantalla, cam, sx, sy):
        """Arboles, arbustos, piedras y flores del primer plano del suelo.
        Parallax = mundo. Va DETRAS de plataformas y entidades."""
        despl = -cam + sx
        for x in self.piedras:
            px = x + despl
            if -40 <= px <= config.ANCHO + 40:
                pantalla.blit(self._sprite_piedra, (px, self.y_suelo - 8))
        for x, sprite in self.arboles:
            px = x + despl
            if -90 <= px <= config.ANCHO + 30:
                pantalla.blit(sprite, (px, self.y_suelo - sprite.get_height() + 6))
        for x, sprite in self.arbustos:
            px = x + despl
            if -60 <= px <= config.ANCHO + 30:
                pantalla.blit(sprite, (px, self.y_suelo - sprite.get_height() + 6))
        self._dibujar_flores(pantalla, despl)

    def dibujar_pasto(self, pantalla, cam, sx, sy):
        """Briznas de pasto meciendose sobre la franja de suelo."""
        base_y = self.y_suelo + sy
        col = (60, 96, 58) if self.es_noche else (104, 176, 84)
        col2 = (44, 74, 46) if self.es_noche else (78, 148, 66)
        despl = int(-cam + sx)
        paso = 15
        inicio = despl % paso
        for sx_i in range(-inicio, config.ANCHO + paso, paso):
            mundo_x = sx_i - despl
            fase = mundo_x * 0.05
            viento = math.sin(self.tiempo * 0.045 + fase) * 3
            altura = 8 + (mundo_x // paso % 3) * 3
            color = col if (mundo_x // paso) % 2 == 0 else col2
            pygame.draw.line(pantalla, color, (sx_i, base_y),
                             (sx_i + viento, base_y - altura), 2)

    def dibujar_luciernagas(self, pantalla, cam, sx, sy):
        if not self.es_noche:
            return
        despl = -cam + sx
        for lg in self.luciernagas:
            lg[2] += 0.03
            px = lg[0] + math.sin(lg[2]) * 18 + despl
            py = lg[1] + math.cos(lg[2] * 0.7) * 12
            if -20 <= px <= config.ANCHO + 20:
                brillo = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(lg[2] * 2.3))
                self._spr_luciernaga.set_alpha(int(235 * brillo))
                pantalla.blit(self._spr_luciernaga, (px - 6, py - 6))

    def _dibujar_flores(self, pantalla, despl):
        for x, color in self.flores:
            px = int(x + despl)
            if not (-10 <= px <= config.ANCHO + 10):
                continue
            base = self.y_suelo - 2
            tallo = math.sin(self.tiempo * 0.05 + x * 0.02) * 2
            pygame.draw.line(pantalla, (60, 120, 60), (px, base), (px + tallo, base - 12), 2)
            cx, cy = int(px + tallo), base - 14
            for ang in range(0, 360, 72):
                dx = math.cos(math.radians(ang)) * 3
                dy = math.sin(math.radians(ang)) * 3
                pygame.draw.circle(pantalla, color, (int(cx + dx), int(cy + dy)), 3)
            pygame.draw.circle(pantalla, (255, 220, 90), (cx, cy), 2)

    # --------------------------------------------------- creacion de sprites

    def _crear_arbol(self, rng, es_noche, escala=1.0, lejano=False):
        w, h = int(84 * escala), int(128 * escala)
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        tronco_col = (58, 42, 30) if es_noche else (96, 66, 42)
        tw = max(4, int(12 * escala))
        pygame.draw.rect(s, tronco_col, (w // 2 - tw // 2, h - int(42 * escala), tw, int(44 * escala)),
                         border_radius=3)
        if es_noche:
            base, medio, luz = (30, 58, 48), (40, 74, 58), (52, 92, 70)
        elif lejano:
            base, medio, luz = (52, 104, 74), (60, 120, 84), (70, 138, 96)
        else:
            base, medio, luz = (46, 110, 60), (66, 146, 82), (96, 186, 108)
        cx, cy = w // 2, int(44 * escala)
        for dx, dy, r in [(0, 4, 32), (-20, 12, 24), (20, 12, 24), (-4, 22, 26), (10, 20, 22)]:
            pygame.draw.circle(s, base, (cx + int(dx * escala), cy + int(dy * escala)),
                               int(r * escala))
        for dx, dy, r in [(-8, -2, 20), (12, 4, 18), (0, 12, 20)]:
            pygame.draw.circle(s, medio, (cx + int(dx * escala), cy + int(dy * escala)),
                               int(r * escala))
        for dx, dy, r in [(-10, -8, 12), (6, -4, 10)]:
            pygame.draw.circle(s, luz, (cx + int(dx * escala), cy + int(dy * escala)),
                               int(r * escala))
        return s

    def _crear_arbusto(self, rng, es_noche):
        w, h = 70, 42
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        if es_noche:
            base, luz = (34, 62, 46), (48, 84, 60)
        else:
            base, luz = (58, 128, 66), (86, 168, 92)
        for dx, r in [(18, 18), (36, 22), (54, 17)]:
            pygame.draw.circle(s, base, (dx, h - 14), r)
        for dx, r in [(28, 12), (46, 12)]:
            pygame.draw.circle(s, luz, (dx, h - 20), r)
        return s

    @property
    def _sprites_arbustos(self):
        return self._sprites_arbusto

    def _crear_piedra(self):
        s = pygame.Surface((44, 30), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (0, 0, 0, 50), (2, 20, 40, 10))
        pygame.draw.ellipse(s, (112, 116, 124), (2, 4, 40, 22))
        pygame.draw.ellipse(s, (142, 146, 154), (8, 7, 22, 11))
        return s

    def _crear_nube(self, rng, es_noche):
        w, h = rng.randint(120, 190), 70
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        col = (210, 220, 240, 70) if es_noche else (255, 255, 255, 180)
        col2 = (225, 232, 248, 90) if es_noche else (255, 255, 255, 230)
        for dx, dy, r in [(0.28, 0.65, 0.28), (0.5, 0.5, 0.36), (0.72, 0.62, 0.3), (0.5, 0.75, 0.24)]:
            pygame.draw.circle(s, col, (int(w * dx), int(h * dy)), int(h * r))
        for dx, dy, r in [(0.44, 0.5, 0.24), (0.62, 0.52, 0.22)]:
            pygame.draw.circle(s, col2, (int(w * dx), int(h * dy)), int(h * r))
        return s

    def _crear_colinas(self, rng, es_noche):
        w = config.ANCHO + 200
        h = 210
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        col = (34, 52, 70) if es_noche else (120, 176, 130)
        puntos = [(0, h)]
        x = 0
        while x <= w:
            puntos.append((x, h - 40 - rng.randint(0, 90) - 50 * math.sin(x * 0.006)))
            x += rng.randint(80, 150)
        puntos.append((w, h))
        pygame.draw.polygon(s, col, puntos)
        return s

    def _crear_luna(self):
        # Superficie amplia para que el resplandor se desvanezca del todo
        # antes del borde (si no, se ve un halo cuadrado).
        d = 200
        c = d // 2
        s = pygame.Surface((d, d), pygame.SRCALPHA)
        for i in range(48, 0, -1):
            p = i / 48
            a = int(46 * (1 - p) ** 2.2)
            if a > 0:
                pygame.draw.circle(s, (210, 220, 255, a), (c, c), 28 + int(p * 68))
        pygame.draw.circle(s, (245, 246, 235), (c, c), 28)
        pygame.draw.circle(s, (226, 229, 214), (c - 8, c - 6), 6)
        pygame.draw.circle(s, (226, 229, 214), (c + 8, c + 6), 4)
        pygame.draw.circle(s, (232, 234, 222), (c + 2, c - 10), 3)
        return s

    def _color_flor(self, rng, es_noche):
        if es_noche:
            return rng.choice([(180, 150, 230), (150, 180, 240), (230, 180, 210)])
        return rng.choice([(240, 120, 130), (250, 200, 90), (200, 130, 230), (250, 250, 250)])
