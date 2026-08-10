"""Enemigo perro con patrullaje oscilante."""
import math

import pygame

from src import config
from src.utils import cargar_imagen


class Perro:
    def __init__(self, x, y, rango=None, velocidad=None):
        self.imagen = cargar_imagen(
            'perro.png',
            tamano=(config.PERRO_ANCHO, config.PERRO_ALTO),
            color_fallback=(90, 60, 40),
        )
        self.rect = self.imagen.get_rect(topleft=(x, y))
        self.posicion_inicial = x
        self.rango_movimiento = rango if rango is not None else config.PERRO_RANGO
        self.velocidad = velocidad if velocidad is not None else config.PERRO_VELOCIDAD
        self.direccion = 1
        self.movimiento_oscilante = True
        self.tiempo = 0

    def mover(self):
        self.tiempo += 1
        self.rect.x += self.direccion * self.velocidad
        limite_der = self.posicion_inicial + self.rango_movimiento
        limite_izq = self.posicion_inicial - self.rango_movimiento
        if self.rect.x > limite_der or self.rect.x < limite_izq:
            self.direccion *= -1

    def dibujar(self, pantalla, camara_x=0):
        # Trote: pequeno rebote vertical
        bob = int(abs(math.sin(self.tiempo * 0.18)) * 3)
        imagen = self.imagen if self.direccion > 0 else pygame.transform.flip(self.imagen, True, False)
        pantalla.blit(imagen, (self.rect.x - camara_x, self.rect.y - bob))
