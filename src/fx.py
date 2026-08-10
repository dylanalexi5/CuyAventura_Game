"""Motor de efectos visuales: easing, particulas, screen shake, gradientes y filtros.

Todo esta hecho con pygame puro (sin dependencias extra) para que funcione igual
en escritorio y en WebAssembly.
"""
import math
import random

import pygame


# ------------------------------------------------------------------ easing

def ease_out_cubic(t):
    return 1 - pow(1 - t, 3)


def ease_out_back(t):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * pow(t - 1, 3) + c1 * pow(t - 1, 2)


def ease_in_out_cubic(t):
    return 4 * t * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 3) / 2


def ease_out_elastic(t):
    if t in (0, 1):
        return t
    c4 = (2 * math.pi) / 3
    return pow(2, -10 * t) * math.sin((t * 10 - 0.75) * c4) + 1


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


# --------------------------------------------------------------- gradientes

_cache_gradientes = {}


def superficie_gradiente(ancho, alto, colores, vertical=True):
    """Crea (y cachea) una superficie con un degradado de N paradas."""
    clave = (ancho, alto, tuple(map(tuple, colores)), vertical)
    if clave in _cache_gradientes:
        return _cache_gradientes[clave]

    sup = pygame.Surface((ancho, alto))
    largo = alto if vertical else ancho
    tramos = len(colores) - 1
    for i in range(largo):
        p = i / max(1, largo - 1)
        idx = min(int(p * tramos), tramos - 1)
        t_local = (p * tramos) - idx
        color = lerp_color(colores[idx], colores[idx + 1], t_local)
        if vertical:
            pygame.draw.line(sup, color, (0, i), (ancho, i))
        else:
            pygame.draw.line(sup, color, (i, 0), (i, alto))

    _cache_gradientes[clave] = sup
    return sup


# ---------------------------------------------------------------- vignette

_cache_vignette = {}


def vignette(ancho, alto, intensidad=110):
    """Oscurecimiento en los bordes: da profundidad y foco al centro."""
    clave = (ancho, alto, intensidad)
    if clave in _cache_vignette:
        return _cache_vignette[clave]

    sup = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    max_r = math.hypot(ancho / 2, alto / 2)
    paso = 4
    for i in range(0, int(max_r), paso):
        p = i / max_r
        alpha = int(intensidad * pow(p, 2.5))
        pygame.draw.circle(sup, (0, 0, 0, 0), (ancho // 2, alto // 2), int(max_r - i), paso + 1)
        if alpha > 0:
            pygame.draw.circle(sup, (5, 5, 15, alpha), (ancho // 2, alto // 2),
                               int(max_r - i), paso + 1)
    _cache_vignette[clave] = sup
    return sup


# --------------------------------------------------------------- particulas

class Particula:
    __slots__ = ('x', 'y', 'vx', 'vy', 'vida', 'vida_max', 'color', 'radio', 'gravedad', 'forma')

    def __init__(self, x, y, vx, vy, vida, color, radio, gravedad=0.25, forma='circulo'):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.vida = self.vida_max = vida
        self.color = color
        self.radio = radio
        self.gravedad = gravedad
        self.forma = forma

    def actualizar(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravedad
        self.vx *= 0.98
        self.vida -= 1
        return self.vida > 0


class SistemaParticulas:
    def __init__(self, maximo=260):
        self.particulas = []
        self.maximo = maximo

    def emitir(self, x, y, cantidad, color, velocidad=3.5, vida=30, radio=4,
               gravedad=0.25, direccion=None, apertura=math.pi * 2, forma='circulo'):
        for _ in range(cantidad):
            if len(self.particulas) >= self.maximo:
                break
            ang = (random.uniform(0, math.pi * 2) if direccion is None
                   else direccion + random.uniform(-apertura / 2, apertura / 2))
            vel = velocidad * random.uniform(0.45, 1.0)
            self.particulas.append(Particula(
                x, y,
                math.cos(ang) * vel, math.sin(ang) * vel,
                int(vida * random.uniform(0.6, 1.15)),
                color, radio * random.uniform(0.6, 1.2), gravedad, forma,
            ))

    def explosion(self, x, y, color, cantidad=18):
        self.emitir(x, y, cantidad, color, velocidad=5.0, vida=34, radio=5, gravedad=0.22)

    def polvo(self, x, y, color=(210, 200, 180), cantidad=10):
        self.emitir(x, y, cantidad, color, velocidad=2.2, vida=22, radio=4,
                    gravedad=-0.02, direccion=-math.pi / 2, apertura=math.pi * 1.1)

    def chispas(self, x, y, color, cantidad=14):
        self.emitir(x, y, cantidad, color, velocidad=4.5, vida=28, radio=3,
                    gravedad=0.18, forma='chispa')

    def actualizar(self):
        self.particulas = [p for p in self.particulas if p.actualizar()]

    def dibujar(self, pantalla, camara_x=0):
        for p in self.particulas:
            t = p.vida / p.vida_max
            alpha = int(255 * min(1.0, t * 1.6))
            radio = max(1, int(p.radio * (0.35 + 0.65 * t)))
            px, py = int(p.x - camara_x), int(p.y)
            if px < -20 or px > pantalla.get_width() + 20:
                continue
            if p.forma == 'chispa':
                largo = max(2, int(radio * 1.8))
                sup = pygame.Surface((largo * 2, radio * 2), pygame.SRCALPHA)
                pygame.draw.line(sup, (*p.color, alpha), (0, radio), (largo * 2, radio), radio)
                pantalla.blit(sup, (px - largo, py - radio))
            else:
                sup = pygame.Surface((radio * 2, radio * 2), pygame.SRCALPHA)
                pygame.draw.circle(sup, (*p.color, alpha), (radio, radio), radio)
                pantalla.blit(sup, (px - radio, py - radio))

    def limpiar(self):
        self.particulas.clear()


# -------------------------------------------------------------- screen shake

class ScreenShake:
    def __init__(self):
        self.intensidad = 0.0
        self.decaimiento = 0.88

    def sacudir(self, intensidad=8.0):
        self.intensidad = max(self.intensidad, intensidad)

    def actualizar(self):
        self.intensidad *= self.decaimiento
        if self.intensidad < 0.15:
            self.intensidad = 0.0

    def offset(self):
        if self.intensidad <= 0:
            return (0, 0)
        return (random.uniform(-self.intensidad, self.intensidad),
                random.uniform(-self.intensidad, self.intensidad))


# -------------------------------------------------------------- transiciones

class Transicion:
    """Fundido a color entre escenas: fase 'sale' -> callback -> fase 'entra'."""

    def __init__(self, duracion=18, color=(12, 13, 26)):
        self.duracion = duracion
        self.color = color
        self.frame = 0
        self.activa = False
        self.fase = 'entra'
        self._al_terminar = None

    def iniciar(self, al_terminar):
        if self.activa:
            return
        self.activa = True
        self.fase = 'sale'
        self.frame = 0
        self._al_terminar = al_terminar

    def entrar(self):
        """Arranca solo el fundido de entrada (sin salida previa)."""
        self.activa = True
        self.fase = 'entra'
        self.frame = 0
        self._al_terminar = None

    def actualizar(self):
        if not self.activa:
            return
        self.frame += 1
        if self.frame < self.duracion:
            return
        if self.fase == 'sale':
            if self._al_terminar:
                self._al_terminar()
                self._al_terminar = None
            self.fase = 'entra'
            self.frame = 0
        else:
            self.activa = False

    def dibujar(self, pantalla):
        if not self.activa:
            return
        t = min(1.0, self.frame / self.duracion)
        alpha = int(255 * (t if self.fase == 'sale' else 1 - t))
        if alpha <= 0:
            return
        capa = pygame.Surface(pantalla.get_size(), pygame.SRCALPHA)
        capa.fill((*self.color, alpha))
        pantalla.blit(capa, (0, 0))

    @property
    def bloquea_input(self):
        return self.activa and self.fase == 'sale'


# ------------------------------------------------------------------ helpers

def rect_redondeado_sombra(pantalla, rect, color, radio=12, sombra_offset=4,
                           color_sombra=(0, 0, 0, 90)):
    """Rectangulo redondeado con sombra suave debajo."""
    sombra = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(sombra, color_sombra, sombra.get_rect(), border_radius=radio)
    pantalla.blit(sombra, (rect.x, rect.y + sombra_offset))
    pygame.draw.rect(pantalla, color, rect, border_radius=radio)


def brillo_radial(ancho, alto, color, intensidad=90):
    """Halo suave, util para resaltar la meta o los coleccionables."""
    sup = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    cx, cy = ancho // 2, alto // 2
    pasos = 14
    for i in range(pasos, 0, -1):
        p = i / pasos
        alpha = int(intensidad * (1 - p) ** 1.6)
        radio = int(min(cx, cy) * p)
        if radio > 0 and alpha > 0:
            pygame.draw.circle(sup, (*color, alpha), (cx, cy), radio)
    return sup


def barra_progreso(pantalla, rect, progreso, color_fondo, color_relleno, radio=8):
    pygame.draw.rect(pantalla, color_fondo, rect, border_radius=radio)
    if progreso > 0:
        relleno = pygame.Rect(rect.x, rect.y, int(rect.width * min(1.0, progreso)), rect.height)
        pygame.draw.rect(pantalla, color_relleno, relleno, border_radius=radio)
