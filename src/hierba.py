"""Coleccionable de hierba."""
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

    def dibujar(self, pantalla, camara_x=0):
        if self.comida:
            return
        pantalla.blit(self.imagen, (self.rect.x - camara_x, self.rect.y))
