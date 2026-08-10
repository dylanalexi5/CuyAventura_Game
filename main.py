"""Punto de entrada del juego (raiz del proyecto).

Este archivo existe en la raiz a proposito: pygbag empaqueta en el sistema de
archivos virtual (VFS) la carpeta que CONTIENE el main.py que se le pasa.
Teniendolo aca, `pygbag .` incluye tanto `src/` como `assets/`.

Escritorio:  python main.py
Web (dev):   pygbag .
Web (build): pygbag --build .
"""
import asyncio
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


async def _pantalla_error(exc):
    """Muestra el traceback directo en el canvas.

    Sin esto, un error durante el arranque en el navegador (import, asset
    faltante, API no soportada en WASM) se ve igual que un bug de red: una
    pantalla en blanco/gris sin ninguna pista, y la unica forma de diagnosticarlo
    es abrir la consola de DevTools. Con esto el error es visible para
    cualquiera que abra el link, sin herramientas extra.
    """
    import pygame

    if not pygame.get_init():
        pygame.init()
    if pygame.display.get_surface() is None:
        pantalla = pygame.display.set_mode((800, 600))
    else:
        pantalla = pygame.display.get_surface()

    # IMPORTANTE: pygame.font.Font(None, tamano) -- NO SysFont. SysFont
    # depende de enumerar fuentes instaladas en el sistema operativo, algo
    # que el sandbox WASM del navegador no soporta de forma confiable: puede
    # lanzar una excepcion o colgarse. Font(None, ...) usa la fuente bitmap
    # que trae embebida SDL_ttf, sin tocar el sistema operativo.
    fuente_titulo = pygame.font.Font(None, 32)
    fuente_texto = pygame.font.Font(None, 20)
    lineas = ''.join(traceback.format_exception(type(exc), exc, exc.__traceback__)).splitlines()

    reloj = pygame.time.Clock()
    while True:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                return
        pantalla.fill((32, 12, 14))
        pantalla.blit(fuente_titulo.render('Error al iniciar Cuyaventura Pastusa', True,
                                           (255, 130, 130)), (20, 18))
        pantalla.blit(fuente_texto.render('(reportar este texto ayuda a arreglarlo)', True,
                                          (200, 160, 160)), (20, 50))
        for i, linea in enumerate(lineas[-26:]):
            sup = fuente_texto.render(linea[:110], True, (230, 225, 225))
            pantalla.blit(sup, (20, 82 + i * 18))
        pygame.display.flip()
        reloj.tick(30)
        await asyncio.sleep(0)


async def _entrypoint():
    try:
        from src.main import bucle_principal
        await bucle_principal()
    except Exception as exc:
        traceback.print_exc()
        await _pantalla_error(exc)


# pygbag requiere que el modulo principal termine con asyncio.run(...) a nivel
# de modulo, no dentro de un `if __name__ == '__main__'`.
asyncio.run(_entrypoint())
