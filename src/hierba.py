"""Coleccionable de hierba."""
import math

import pygame

from src import config
from src.utils import cargar_imagen


class Hierba:
    def __init__(self, x, y):
        self.imagen = cargar_imagen(
            'hierba.png',
            tamano=(config.HIERBA_ANCHO, config.HIERBA_ALTO),
            color_fallback=(60, 160, 60),
        )
        self.rect = self.imagen.get_rect(topleft=(x, y))
        self.comida = False
        # Desfase por posicion para que no floten todas al unisono
        self.fase = (x * 0.07) % (math.pi * 2)
        self.tiempo = 0

    def actualizar(self):
        self.tiempo += 1

    def dibujar(self, pantalla, camara_x=0, halo=None):
        if self.comida:
            return
        # Flota SOLO hacia arriba desde su base (0..-3 px): asi nunca se hunde
        # bajo la superficie sobre la que esta apoyada.
        flotar = -(0.5 + 0.5 * math.sin(self.tiempo * 0.06 + self.fase)) * 3
        x = self.rect.x - camara_x
        y = self.rect.y + flotar

        if halo is not None:
            pantalla.blit(halo, (x + self.rect.width // 2 - halo.get_width() // 2,
                                 y + self.rect.height // 2 - halo.get_height() // 2))
        pantalla.blit(self.imagen, (x, y))
