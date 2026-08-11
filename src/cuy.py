"""Personaje jugable: el cuy."""
import math

import pygame

from src import audio, config
from src.utils import cargar_imagen


class Cuy:
    def __init__(self, x, y):
        self.imagen = cargar_imagen(
            'cuy.png',
            tamano=(config.CUY_ANCHO, config.CUY_ALTO),
            color_fallback=config.MARRON,
        )
        self.rect = self.imagen.get_rect(topleft=(x, y))
        self.velocidad = config.VELOCIDAD_CUY
        self.vida = config.CUY_VIDA_INICIAL
        self.vel_y = 0
        self.en_suelo = False
        self.saltos_restantes = config.SALTOS_MAX
        self.invulnerable = 0
        self.mirando_derecha = True

        # Estado de animacion
        self.tiempo = 0
        self.escala_x = 1.0
        self.escala_y = 1.0
        self.en_movimiento = False
        self.acaba_de_aterrizar = False
        self.acaba_de_saltar = False

    def mover(self, teclas):
        self.en_movimiento = False
        if teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
            self.rect.x += self.velocidad
            self.mirando_derecha = True
            self.en_movimiento = True
        if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
            self.rect.x -= self.velocidad
            self.mirando_derecha = False
            self.en_movimiento = True
        if self.rect.x < 0:
            self.rect.x = 0

    def saltar(self):
        if self.saltos_restantes > 0:
            self.vel_y = config.FUERZA_SALTO
            self.en_suelo = False
            self.saltos_restantes -= 1
            self.acaba_de_saltar = True
            # Squash/stretch: se estira al despegar
            self.escala_x, self.escala_y = 0.78, 1.28
            audio.reproducir('saltar')

    def actualizar_salto(self, plataformas):
        """Fisica con deteccion de apoyo estable.

        El bug de "vibrar sobre una plataforma" venia de acumular gravedad
        cada frame y detectar el suelo solo cuando habia solapamiento: al
        apoyar con bottom == top quedaban adyacentes (sin solape), el frame
        siguiente caia 1px, re-detectaba y subia -> oscilacion perpetua.

        Ahora: si el cuy esta apoyado (probe corto hacia abajo) y no va
        subiendo, se lo fija al suelo SIN aplicar gravedad -> queda quieto.
        Solo cuando esta en el aire se aplica gravedad y se resuelve el
        aterrizaje por cruce (bottom paso de estar arriba a estar debajo del
        tope de una plataforma).
        """
        estaba_en_suelo = self.en_suelo
        bottom_previo = self.rect.bottom
        subiendo = self.vel_y < 0

        if not subiendo:
            apoyo = self._apoyo_estable(plataformas)
            if apoyo is not None:
                self.rect.bottom = apoyo
                self.vel_y = 0
                self._aterrizar(estaba_en_suelo)
                return

        # En el aire: gravedad (con velocidad terminal) + movimiento
        self.acaba_de_aterrizar = False
        self.en_suelo = False
        self.vel_y = min(self.vel_y + config.GRAVEDAD, config.VEL_Y_MAX)
        self.rect.y += self.vel_y

        if self.vel_y > 0:
            superficie = self._superficie_cruzada(plataformas, bottom_previo)
            if superficie is not None:
                self.rect.bottom = superficie
                self.vel_y = 0
                self._aterrizar(estaba_en_suelo)

    def _apoyo_estable(self, plataformas):
        """Y (tope) de la superficie justo debajo de los pies, o None.

        Usa un margen chico para que 'apoyado' sea estable: mientras el cuy
        este a <= APOYO_MARGEN px de una superficie sobre la que esta parado,
        se lo considera apoyado y no se le aplica gravedad.
        """
        margen = config.APOYO_MARGEN
        pies = self.rect.bottom
        cx = self.rect.centerx
        candidatos = []

        suelo = config.SUELO_Y + config.CUY_ALTO
        if abs(pies - suelo) <= margen:
            candidatos.append(suelo)
        for plat in plataformas:
            if plat.left + 2 <= cx <= plat.right - 2 and abs(pies - plat.top) <= margen:
                candidatos.append(plat.top)
        return min(candidatos, default=None)

    def _superficie_cruzada(self, plataformas, bottom_previo):
        """Al caer, Y de la primera superficie que el cuy atraveso este frame."""
        pies = self.rect.bottom
        cx = self.rect.centerx
        mejor = None

        suelo = config.SUELO_Y + config.CUY_ALTO
        if pies >= suelo:
            mejor = suelo
        for plat in plataformas:
            if plat.left + 2 <= cx <= plat.right - 2:
                if bottom_previo <= plat.top and pies >= plat.top:
                    if mejor is None or plat.top < mejor:
                        mejor = plat.top
        return mejor

    def _aterrizar(self, estaba_en_suelo):
        self.en_suelo = True
        self.saltos_restantes = config.SALTOS_MAX
        self.acaba_de_aterrizar = not estaba_en_suelo
        if self.acaba_de_aterrizar:
            # Squash al aterrizar
            self.escala_x, self.escala_y = 1.3, 0.72

    def actualizar_animacion(self):
        self.tiempo += 1
        # Las escalas vuelven suavemente a 1.0
        self.escala_x += (1.0 - self.escala_x) * 0.2
        self.escala_y += (1.0 - self.escala_y) * 0.2

    def recibir_danio(self):
        if self.invulnerable > 0:
            return False
        self.vida -= 1
        self.invulnerable = config.INVULNERABILIDAD_FRAMES
        self.escala_x, self.escala_y = 1.35, 0.7
        audio.reproducir('danio')
        return True

    def tick_invulnerabilidad(self):
        if self.invulnerable > 0:
            self.invulnerable -= 1

    def dibujar(self, pantalla, camara_x=0):
        if self.invulnerable > 0 and (self.invulnerable // 4) % 2 == 0:
            return

        # Bobbing al caminar
        bob = 0
        if self.en_movimiento and self.en_suelo:
            bob = int(math.sin(self.tiempo * 0.35) * 2)

        ancho = max(4, int(config.CUY_ANCHO * self.escala_x))
        alto = max(4, int(config.CUY_ALTO * self.escala_y))
        imagen = pygame.transform.smoothscale(self.imagen, (ancho, alto))
        if not self.mirando_derecha:
            imagen = pygame.transform.flip(imagen, True, False)

        # Anclado al centro-abajo para que el squash no lo hunda en el piso
        x = self.rect.centerx - camara_x - ancho // 2
        y = self.rect.bottom - alto + bob
        pantalla.blit(imagen, (x, y))
