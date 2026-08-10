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

    def actualizar_salto(self, terrazas):
        estaba_en_aire = not self.en_suelo
        self.rect.y += self.vel_y
        self.vel_y += config.GRAVEDAD
        self.acaba_de_aterrizar = False

        aterrizo = False
        if self.rect.y >= config.SUELO_Y:
            self.rect.y = config.SUELO_Y
            self.vel_y = 0
            aterrizo = True
        else:
            self.en_suelo = False
            for terraza in terrazas:
                if self.rect.colliderect(terraza) and self.vel_y > 0:
                    self.rect.bottom = terraza.top
                    self.vel_y = 0
                    aterrizo = True
                    break

        if aterrizo:
            self.en_suelo = True
            self.saltos_restantes = config.SALTOS_MAX
            if estaba_en_aire:
                self.acaba_de_aterrizar = True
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
