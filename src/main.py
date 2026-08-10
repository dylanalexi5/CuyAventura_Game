"""Cuyaventura Pastusa - punto de entrada.

Loop principal asincronico: funciona igual como aplicacion de escritorio
(python src/main.py) y como build web (pygbag src/main.py).
"""
import asyncio
import sys
import os

# Permitir ejecucion directa (`python src/main.py`) y como modulo (`python -m src.main`).
if __package__ in (None, ''):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

from src import audio, config
from src.nivel import Nivel
from src.utils import cargar_imagen, mostrar_texto


# Estado global compartido entre escenas
class Juego:
    def __init__(self):
        self.pantalla = pygame.display.set_mode((config.ANCHO, config.ALTO))
        pygame.display.set_caption(config.TITULO)
        icono = cargar_imagen('cuy.png', tamano=(32, 32), color_fallback=config.MARRON)
        pygame.display.set_icon(icono)
        self.reloj = pygame.time.Clock()
        self.musica_on = True
        self.escena = None
        self.corriendo = True
        self.nivel_actual = 1

    def ir_a(self, escena):
        self.escena = escena

    def salir(self):
        self.corriendo = False


# ---------- utilidades UI ----------

def dibujar_boton(pantalla, rect, texto, mouse_pos, activo=True):
    hover = rect.collidepoint(mouse_pos) and activo
    color_fondo = config.VERDE if hover else (60, 60, 60)
    color_texto = config.BLANCO
    pygame.draw.rect(pantalla, color_fondo, rect, border_radius=8)
    pygame.draw.rect(pantalla, config.BLANCO, rect, 2, border_radius=8)
    mostrar_texto(pantalla, texto, 26, rect.center, color_texto)
    return hover


def dibujar_popup(pantalla, titulo, lineas):
    ancho, alto = 520, 260
    x, y = (config.ANCHO - ancho) // 2, (config.ALTO - alto) // 2
    overlay = pygame.Surface((config.ANCHO, config.ALTO), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 140))
    pantalla.blit(overlay, (0, 0))
    rect = pygame.Rect(x, y, ancho, alto)
    pygame.draw.rect(pantalla, config.BLANCO, rect, border_radius=16)
    pygame.draw.rect(pantalla, config.MARRON, rect, 4, border_radius=16)
    mostrar_texto(pantalla, titulo, 34, (x + ancho // 2, y + 40), config.MARRON)
    for i, linea in enumerate(lineas):
        mostrar_texto(pantalla, linea, 24, (x + ancho // 2, y + 100 + i * 34), config.NEGRO)
    btn_cerrar = pygame.Rect(x + ancho - 40, y + 10, 30, 30)
    pygame.draw.rect(pantalla, config.ROJO, btn_cerrar, border_radius=8)
    mostrar_texto(pantalla, 'X', 24, btn_cerrar.center, config.BLANCO)
    return btn_cerrar


# ---------- escenas ----------

class EscenaMenu:
    """Menu principal o menu en pausa (se comparten con el flag es_pausa)."""

    def __init__(self, juego, es_pausa=False):
        self.juego = juego
        self.es_pausa = es_pausa
        self.popup_activo = None  # 'objetivo' | 'controles' | 'acerca' | None
        self._escena_pausada = None
        self._construir_opciones()

    def _construir_opciones(self):
        estado_musica = 'On' if self.juego.musica_on else 'Off'
        if self.es_pausa:
            self.opciones = [
                ('Continuar', 'continuar'),
                ('Como jugar', 'objetivo'),
                ('Controles', 'controles'),
                (f'Musica: {estado_musica}', 'musica'),
                ('Menu principal', 'menu_principal'),
            ]
        else:
            self.opciones = [
                ('Jugar', 'jugar'),
                ('Como jugar', 'objetivo'),
                ('Controles', 'controles'),
                ('Acerca de', 'acerca'),
                (f'Musica: {estado_musica}', 'musica'),
                ('Salir', 'salir'),
            ]

    def manejar_evento(self, evento):
        if evento.type == pygame.QUIT:
            self.juego.salir()
            return
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
            if self.popup_activo:
                self.popup_activo = None
            elif self.es_pausa:
                self._reanudar()
            return
        mouse_click = (
            (evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1)
            or (evento.type == pygame.KEYDOWN and evento.key in (pygame.K_RETURN, pygame.K_SPACE))
        )
        if not mouse_click:
            return

        mouse = pygame.mouse.get_pos()

        if self.popup_activo:
            if self._btn_cerrar_popup and self._btn_cerrar_popup.collidepoint(mouse):
                self.popup_activo = None
                audio.reproducir('menu')
            return

        for rect, (_, accion) in zip(self._rects_opciones, self.opciones):
            if rect.collidepoint(mouse):
                self._ejecutar(accion)
                return

    def _ejecutar(self, accion):
        audio.reproducir('menu')
        if accion == 'jugar':
            self.juego.nivel_actual = 1
            self.juego.ir_a(EscenaJugar(self.juego))
        elif accion == 'continuar':
            self._reanudar()
        elif accion == 'menu_principal':
            self.juego.ir_a(EscenaMenu(self.juego, es_pausa=False))
        elif accion == 'musica':
            self.juego.musica_on = not self.juego.musica_on
            audio.musica_toggle(self.juego.musica_on)
            self._construir_opciones()
        elif accion == 'salir':
            self.juego.salir()
        elif accion in ('objetivo', 'controles', 'acerca'):
            self.popup_activo = accion

    def _reanudar(self):
        self.juego.ir_a(self._escena_pausada)

    def actualizar(self):
        pass

    def dibujar(self):
        pantalla = self.juego.pantalla
        pantalla.fill(config.CELESTE)
        # Nubes decorativas
        for i, cx in enumerate([120, 500, 700, 300, 650]):
            cy = 80 + (i * 30) % 90
            pygame.draw.ellipse(pantalla, config.BLANCO, (cx, cy, 90, 34))
            pygame.draw.ellipse(pantalla, config.BLANCO, (cx + 20, cy - 10, 70, 30))

        titulo = 'CUYAVENTURA PASTUSA' if not self.es_pausa else 'PAUSA'
        mostrar_texto(pantalla, titulo, 54, (config.ANCHO // 2, 100), config.MARRON)
        if not self.es_pausa:
            mostrar_texto(pantalla, 'Plataformas 2D andinas', 22, (config.ANCHO // 2, 140), config.MARRON_OSCURO)

        mouse = pygame.mouse.get_pos()
        self._rects_opciones = []
        n = len(self.opciones)
        base_y = 200
        for i, (etiqueta, _) in enumerate(self.opciones):
            rect = pygame.Rect(config.ANCHO // 2 - 160, base_y + i * 55, 320, 44)
            self._rects_opciones.append(rect)
            dibujar_boton(pantalla, rect, etiqueta, mouse)

        self._btn_cerrar_popup = None
        if self.popup_activo == 'objetivo':
            self._btn_cerrar_popup = dibujar_popup(pantalla, 'OBJETIVO', [
                'Guia al cuy hasta la meta dorada.',
                'Come toda la hierba del nivel.',
                'Esquiva perros, rocas y casas.',
                'Aprovecha el DOBLE SALTO.',
            ])
        elif self.popup_activo == 'controles':
            self._btn_cerrar_popup = dibujar_popup(pantalla, 'CONTROLES', [
                'Flechas / A / D : Moverse',
                'Espacio / Flecha arriba : Saltar',
                '(pulsa dos veces = doble salto)',
                'ESC : Pausa / Menu',
            ])
        elif self.popup_activo == 'acerca':
            self._btn_cerrar_popup = dibujar_popup(pantalla, 'ACERCA DE', [
                'Cuyaventura Pastusa',
                'Un cuy andino en aventura.',
                'Autor: Dylan Rivera',
            ])


class EscenaJugar:
    def __init__(self, juego):
        self.juego = juego
        self.nivel = Nivel(juego.pantalla, juego.nivel_actual)
        self.completado = False
        self.frames_espera_completado = 0

    def manejar_evento(self, evento):
        if evento.type == pygame.QUIT:
            self.juego.salir()
            return
        if evento.type == pygame.KEYDOWN:
            if evento.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                if not self.completado:
                    self.nivel.cuy.saltar()
            elif evento.key == pygame.K_ESCAPE:
                menu_pausa = EscenaMenu(self.juego, es_pausa=True)
                menu_pausa._escena_pausada = self
                self.juego.ir_a(menu_pausa)
            elif evento.key == pygame.K_RETURN and self.completado:
                self._avanzar()

    def _avanzar(self):
        from src.nivel import DISENIOS
        siguiente = self.juego.nivel_actual + 1
        if siguiente in DISENIOS:
            self.juego.nivel_actual = siguiente
            self.juego.ir_a(EscenaJugar(self.juego))
        else:
            self.juego.ir_a(EscenaFinal(self.juego, victoria=True))

    def actualizar(self):
        if self.completado:
            return
        teclas = pygame.key.get_pressed()
        self.nivel.cuy.mover(teclas)
        self.nivel.actualizar_fisica()
        self.nivel.resolver_colisiones_solidas()
        self.nivel.actualizar_enemigos()
        resultado = self.nivel.procesar_perros()
        if resultado == 'game_over':
            self.juego.ir_a(EscenaFinal(self.juego, victoria=False, nivel=self.juego.nivel_actual))
            return
        self.nivel.procesar_hierbas()
        if self.nivel.intentar_completar():
            self.completado = True
        self.nivel.actualizar_camara()

    def dibujar(self):
        self.nivel.dibujar()
        if self.completado:
            overlay = pygame.Surface((config.ANCHO, config.ALTO), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 140))
            self.juego.pantalla.blit(overlay, (0, 0))
            mostrar_texto(self.juego.pantalla, 'Nivel completado!', 56,
                          (config.ANCHO // 2, config.ALTO // 2 - 30), config.DORADO)
            mostrar_texto(self.juego.pantalla, 'Presiona ENTER para continuar', 26,
                          (config.ANCHO // 2, config.ALTO // 2 + 30), config.BLANCO)


class EscenaFinal:
    """Pantalla de Game Over o Victoria con opciones."""

    def __init__(self, juego, victoria, nivel=None):
        self.juego = juego
        self.victoria = victoria
        self.nivel = nivel
        self.opciones = [
            ('Reintentar', 'reintentar'),
            ('Menu principal', 'menu'),
            ('Salir', 'salir'),
        ]
        if victoria:
            self.opciones = self.opciones[1:]  # sin reintentar
        self._rects = []

    def manejar_evento(self, evento):
        if evento.type == pygame.QUIT:
            self.juego.salir()
            return
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE:
            self.juego.ir_a(EscenaMenu(self.juego, es_pausa=False))
            return
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            mouse = pygame.mouse.get_pos()
            for rect, (_, accion) in zip(self._rects, self.opciones):
                if rect.collidepoint(mouse):
                    self._ejecutar(accion)
                    return

    def _ejecutar(self, accion):
        audio.reproducir('menu')
        if accion == 'reintentar':
            self.juego.ir_a(EscenaJugar(self.juego))
        elif accion == 'menu':
            self.juego.ir_a(EscenaMenu(self.juego, es_pausa=False))
        elif accion == 'salir':
            self.juego.salir()

    def actualizar(self):
        pass

    def dibujar(self):
        pantalla = self.juego.pantalla
        if self.victoria:
            pantalla.fill(config.VERDE_OSCURO)
            titulo = 'FELICITACIONES!'
            subtitulo = 'Guiaste al cuy hasta el final'
        else:
            pantalla.fill(config.AZUL_NOCHE)
            titulo = 'GAME OVER'
            subtitulo = f'Nivel {self.nivel}' if self.nivel else ''

        mostrar_texto(pantalla, titulo, 64, (config.ANCHO // 2, 160), config.BLANCO)
        if subtitulo:
            mostrar_texto(pantalla, subtitulo, 30, (config.ANCHO // 2, 220), config.BLANCO)

        mouse = pygame.mouse.get_pos()
        self._rects = []
        for i, (etiqueta, _) in enumerate(self.opciones):
            rect = pygame.Rect(config.ANCHO // 2 - 140, 320 + i * 60, 280, 46)
            self._rects.append(rect)
            dibujar_boton(pantalla, rect, etiqueta, mouse)


# ---------- loop principal ----------

async def bucle_principal():
    pygame.init()
    audio.inicializar()

    juego = Juego()
    juego.ir_a(EscenaMenu(juego, es_pausa=False))
    audio.musica_reproducir()

    while juego.corriendo:
        for evento in pygame.event.get():
            juego.escena.manejar_evento(evento)
            if not juego.corriendo:
                break
        if juego.corriendo:
            juego.escena.actualizar()
            juego.escena.dibujar()
            pygame.display.flip()
        juego.reloj.tick(config.FPS)
        # Punto de cesion cooperativa: obligatorio en pygbag, inofensivo en escritorio.
        await asyncio.sleep(0)

    pygame.quit()


def main():
    try:
        asyncio.run(bucle_principal())
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
