"""Carga de assets: rutas y fallback cuando falta una imagen."""
import os

from src.utils import cargar_imagen, resource_path


def test_resource_path_encuentra_los_assets():
    for nombre in ('cuy.png', 'perro.png', 'hierba.png', 'Music.ogg'):
        assert os.path.isfile(resource_path(os.path.join('assets', nombre))), nombre


def test_imagen_faltante_devuelve_superficie_de_respaldo(pantalla):
    imagen = cargar_imagen('no_existe.png', tamano=(20, 10), color_fallback=(1, 2, 3))
    assert imagen.get_size() == (20, 10)
