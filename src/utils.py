"""Utilidades: rutas robustas a assets, caches de fuentes/imagenes, texto."""
import os
import sys
import pygame


def resource_path(relativo):
    """Resuelve una ruta de asset en desarrollo, dentro de un .exe (PyInstaller)
    o dentro del build web de pygbag.
    """
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller onefile: los assets se descomprimen a esta ruta temporal.
        return os.path.join(sys._MEIPASS, relativo)
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    return os.path.join(base, relativo)


_cache_fuentes = {}
_cache_imagenes = {}


def obtener_fuente(tamano, nombre='arial'):
    clave = (nombre, tamano)
    if clave not in _cache_fuentes:
        _cache_fuentes[clave] = pygame.font.SysFont(nombre, tamano)
    return _cache_fuentes[clave]


def mostrar_texto(pantalla, texto, tamano, posicion, color, centrado=True):
    fuente = obtener_fuente(tamano)
    superficie = fuente.render(texto, True, color)
    if centrado:
        rect = superficie.get_rect(center=posicion)
    else:
        rect = superficie.get_rect(topleft=posicion)
    pantalla.blit(superficie, rect)
    return rect


def cargar_imagen(nombre_archivo, tamano=None, color_fallback=(200, 0, 200)):
    """Carga una imagen desde assets/ con cache y fallback visible si no existe.

    - Es insensible a mayusculas/minusculas de la extension.
    - Devuelve siempre una Surface valida (magenta si el asset falta).
    """
    clave = (nombre_archivo, tamano)
    if clave in _cache_imagenes:
        return _cache_imagenes[clave]

    imagen = None
    for candidato in _candidatos_asset(nombre_archivo):
        if os.path.isfile(candidato):
            try:
                imagen = pygame.image.load(candidato).convert_alpha()
                break
            except pygame.error:
                imagen = None

    if imagen is None:
        ancho, alto = tamano if tamano else (32, 32)
        imagen = pygame.Surface((ancho, alto), pygame.SRCALPHA)
        imagen.fill((*color_fallback, 255))

    if tamano is not None:
        imagen = pygame.transform.smoothscale(imagen, tamano)

    _cache_imagenes[clave] = imagen
    return imagen


def _candidatos_asset(nombre_archivo):
    """Intenta variantes case-insensitive de la extension."""
    ruta = resource_path(os.path.join('assets', nombre_archivo))
    base, ext = os.path.splitext(ruta)
    yield ruta
    if ext:
        yield base + ext.upper()
        yield base + ext.lower()


def limpiar_caches():
    _cache_fuentes.clear()
    _cache_imagenes.clear()
