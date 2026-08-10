"""Personaje jugable: el cuy."""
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
        self.invulnerable = 0  # frames restantes de invulnerabilidad
        self.mirando_derecha = True

    def mover(self, teclas):
        if teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
            self.rect.x += self.velocidad
            self.mirando_derecha = True
        if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
            self.rect.x -= self.velocidad
            self.mirando_derecha = False
        if self.rect.x < 0:
            self.rect.x = 0

    def saltar(self):
        if self.saltos_restantes > 0:
            self.vel_y = config.FUERZA_SALTO
            self.en_suelo = False
            self.saltos_restantes -= 1
            audio.reproducir('saltar')

    def actualizar_salto(self, terrazas):
        self.rect.y += self.vel_y
        self.vel_y += config.GRAVEDAD

        if self.rect.y >= config.SUELO_Y:
            self.rect.y = config.SUELO_Y
            self.vel_y = 0
            self.en_suelo = True
            self.saltos_restantes = config.SALTOS_MAX
            return

        self.en_suelo = False
        for terraza in terrazas:
            if self.rect.colliderect(terraza) and self.vel_y > 0:
                self.rect.bottom = terraza.top
                self.vel_y = 0
                self.en_suelo = True
                self.saltos_restantes = config.SALTOS_MAX
                break

    def recibir_danio(self):
        """Devuelve True si efectivamente recibio danio."""
        if self.invulnerable > 0:
            return False
        self.vida -= 1
        self.invulnerable = config.INVULNERABILIDAD_FRAMES
        audio.reproducir('danio')
        return True

    def tick_invulnerabilidad(self):
        if self.invulnerable > 0:
            self.invulnerable -= 1

    def dibujar(self, pantalla, camara_x=0):
        # Parpadeo durante invulnerabilidad
        if self.invulnerable > 0 and (self.invulnerable // 4) % 2 == 0:
            return
        imagen = self.imagen if self.mirando_derecha else pygame.transform.flip(self.imagen, True, False)
        pantalla.blit(imagen, (self.rect.x - camara_x, self.rect.y))
