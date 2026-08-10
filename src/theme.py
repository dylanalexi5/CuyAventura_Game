"""Sistema de diseno: paleta, tipografia y helpers de render de texto.

La paleta busca un look moderno y calido (atardecer andino) en vez de los
colores primarios planos tipicos de un proyecto de pygame.
"""
import pygame

from src.utils import resource_path

# ---------------------------------------------------------------- paleta

# Superficies / fondos
NOCHE_PROFUNDA = (18, 20, 38)
NOCHE = (28, 32, 56)
PANEL = (36, 41, 68)
PANEL_CLARO = (52, 58, 92)

# Acentos
DORADO = (255, 199, 89)
DORADO_CLARO = (255, 226, 160)
NARANJA = (247, 138, 74)
CORAL = (240, 94, 100)
VERDE_MENTA = (86, 219, 168)
VERDE_HIERBA = (120, 208, 110)
CIAN = (98, 202, 240)
LILA = (154, 132, 226)

# Texto
TEXTO = (245, 246, 255)
TEXTO_SUAVE = (176, 184, 214)
TEXTO_TENUE = (120, 130, 165)
SOMBRA = (12, 13, 26)

# Cielo (degradados)
CIELO_DIA = [(96, 196, 234), (150, 219, 232), (214, 240, 226)]
CIELO_NOCHE = [(18, 20, 48), (44, 42, 86), (92, 66, 110)]

# ------------------------------------------------------------ tipografia

_FUENTES = {
    'display': 'assets/fonts/BigShoulders-Bold.ttf',
    'bold': 'assets/fonts/Outfit-Bold.ttf',
    'regular': 'assets/fonts/Outfit-Regular.ttf',
}

_cache = {}


def fuente(estilo, tamano):
    """Devuelve una fuente bundleada. Si falta el .ttf, cae a la fuente
    bitmap embebida de SDL_ttf (pygame.font.Font(None, ...)) -- NUNCA a
    SysFont, que depende de enumerar fuentes del sistema operativo y no es
    confiable dentro del sandbox WASM del navegador (puede fallar o colgarse).
    """
    clave = (estilo, tamano)
    if clave in _cache:
        return _cache[clave]
    ruta = resource_path(_FUENTES.get(estilo, _FUENTES['regular']))
    try:
        f = pygame.font.Font(ruta, tamano)
    except (FileNotFoundError, OSError, pygame.error):
        f = pygame.font.Font(None, tamano)
    _cache[clave] = f
    return f


def texto(pantalla, cadena, tamano, pos, color=TEXTO, estilo='bold',
          centrado=True, sombra=True, desplazamiento_sombra=2, alpha=255):
    """Dibuja texto con sombra sutil. Devuelve el rect resultante."""
    f = fuente(estilo, tamano)
    if sombra:
        sup_sombra = f.render(cadena, True, SOMBRA)
        if alpha < 255:
            sup_sombra.set_alpha(int(alpha * 0.5))
        r = (sup_sombra.get_rect(center=(pos[0] + desplazamiento_sombra, pos[1] + desplazamiento_sombra))
             if centrado else
             sup_sombra.get_rect(topleft=(pos[0] + desplazamiento_sombra, pos[1] + desplazamiento_sombra)))
        pantalla.blit(sup_sombra, r)

    sup = f.render(cadena, True, color)
    if alpha < 255:
        sup.set_alpha(alpha)
    rect = sup.get_rect(center=pos) if centrado else sup.get_rect(topleft=pos)
    pantalla.blit(sup, rect)
    return rect


def medir(cadena, tamano, estilo='bold'):
    return fuente(estilo, tamano).size(cadena)


def limpiar_cache():
    _cache.clear()
