"""Cuyaventura Pastusa - escenas y loop principal.

El loop es asincronico: el mismo codigo corre como app de escritorio
(python main.py) y como build web con pygbag (pygbag .).
"""
import asyncio
import math
import os
import sys

if __package__ in (None, ''):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

from src import audio, config, fx, theme, ui
from src.nivel import DISENIOS, Nivel
from src.utils import cargar_imagen


class Juego:
    """Estado compartido entre escenas."""

    def __init__(self, pantalla=None):
        self.pantalla = pantalla if pantalla is not None else pygame.display.set_mode(
            (config.ANCHO, config.ALTO))
        pygame.display.set_caption(config.TITULO)
        pygame.display.set_icon(cargar_imagen('cuy.png', tamano=(32, 32),
                                              color_fallback=config.MARRON))
        self.reloj = pygame.time.Clock()
        self.musica_on = True
        self.escena = None
        self.corriendo = True
        self.nivel_actual = 1
        self.transicion = fx.Transicion(duracion=16)
        self.fondo_menu = ui.FondoAnimado(config.ANCHO, config.ALTO)

    def ir_a(self, escena, con_transicion=True):
        if con_transicion:
            self.transicion.iniciar(lambda: setattr(self, 'escena', escena))
        else:
            self.escena = escena

    def salir(self):
        self.corriendo = False


# ------------------------------------------------------------------ escenas

class EscenaMenu:
    """Menu principal y menu de pausa (misma clase, distinto contenido)."""

    def __init__(self, juego, es_pausa=False, escena_pausada=None):
        self.juego = juego
        self.es_pausa = es_pausa
        self.escena_pausada = escena_pausada
        self.popup = None
        self.tiempo = 0
        self._construir()

    def _construir(self):
        estado = 'ON' if self.juego.musica_on else 'OFF'
        if self.es_pausa:
            defs = [
                ('Continuar', 'continuar', True, '>'),
                ('Como jugar', 'objetivo', False, '?'),
                (f'Musica: {estado}', 'musica', False, '~'),
                ('Menu principal', 'menu_principal', False, '<'),
            ]
            inicio_y = 210
        else:
            defs = [
                ('Jugar', 'jugar', True, '>'),
                ('Como jugar', 'objetivo', False, '?'),
                ('Controles', 'controles', False, '#'),
                ('Acerca de', 'acerca', False, 'i'),
                (f'Musica: {estado}', 'musica', False, '~'),
                ('Salir', 'salir', False, 'x'),
            ]
            inicio_y = 232
        self.lista = ui.ListaBotones(defs, config.ANCHO // 2, inicio_y, separacion=58)

    # -- eventos

    def manejar_evento(self, evento):
        if evento.type == pygame.QUIT:
            self.juego.salir()
            return
        if self.juego.transicion.bloquea_input:
            return

        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                if self.popup:
                    self.popup = None
                elif self.es_pausa:
                    self._reanudar()
                return
            if self.popup:
                if evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.popup = None
                return
            if evento.key in (pygame.K_UP, pygame.K_w):
                self.lista.mover(-1)
                audio.reproducir('menu')
            elif evento.key in (pygame.K_DOWN, pygame.K_s):
                self.lista.mover(1)
                audio.reproducir('menu')
            elif evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._ejecutar(self.lista.activar_actual())

        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            if self.popup:
                self.popup = None
                audio.reproducir('menu')
                return
            accion = self.lista.click(pygame.mouse.get_pos())
            if accion:
                self._ejecutar(accion)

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
            indice = self.lista.indice
            self._construir()
            self.lista.indice = indice
            self.lista._sincronizar_foco()
        elif accion == 'salir':
            self.juego.salir()
        else:
            self.popup = accion

    def _reanudar(self):
        if self.escena_pausada is not None:
            self.juego.ir_a(self.escena_pausada)
        else:
            self.juego.ir_a(EscenaMenu(self.juego, es_pausa=False))

    # -- update / dibujo

    def actualizar(self):
        self.tiempo += 1
        self.juego.fondo_menu.actualizar()
        self.lista.apuntar_a_mouse(pygame.mouse.get_pos())
        self.lista.actualizar(pygame.mouse.get_pos())

    def dibujar(self):
        p = self.juego.pantalla
        if self.es_pausa and self.escena_pausada is not None:
            self.escena_pausada.dibujar()
            ui.oscurecer(p, 190)
        else:
            self.juego.fondo_menu.dibujar(p)

        self._dibujar_titulo(p)
        self.lista.dibujar(p)

        if not self.es_pausa:
            theme.texto(p, 'Flechas para navegar  ·  ENTER para elegir', 14,
                        (config.ANCHO // 2, config.ALTO - 26), theme.TEXTO_TENUE,
                        estilo='regular')

        if self.popup:
            self._dibujar_popup(p)

    def _dibujar_titulo(self, p):
        if self.es_pausa:
            theme.texto(p, 'PAUSA', 62, (config.ANCHO // 2, 140), theme.TEXTO, estilo='display')
            return

        # Titulo con leve flotacion
        flot = math.sin(self.tiempo * 0.03) * 4
        cx, cy = config.ANCHO // 2, 118 + flot

        # Resplandor detras del titulo
        halo = fx.brillo_radial(560, 190, theme.NARANJA, intensidad=52)
        p.blit(halo, (cx - halo.get_width() // 2, cy - halo.get_height() // 2))

        theme.texto(p, 'CUYAVENTURA', 78, (cx, cy - 16), theme.DORADO,
                    estilo='display', desplazamiento_sombra=4)
        theme.texto(p, 'PASTUSA', 46, (cx, cy + 40), theme.TEXTO,
                    estilo='display', desplazamiento_sombra=3)
        theme.texto(p, 'UN CUY  ·  DOS VALLES  ·  MUCHOS PERROS', 13,
                    (cx, cy + 76), theme.VERDE_MENTA, estilo='regular')

    def _dibujar_popup(self, p):
        contenidos = {
            'objetivo': ('COMO JUGAR', [
                'Guia al cuy hasta la bandera dorada.',
                'Come TODA la hierba antes de llegar.',
                'Esquiva a los perros: cada golpe cuesta vida.',
                'Usa el doble salto para las terrazas altas.',
            ]),
            'controles': ('CONTROLES', [
                ('Flechas  o  A / D', 'Moverse'),
                ('Espacio  o  W', 'Saltar'),
                ('Espacio  x2', 'Doble salto'),
                ('ESC', 'Pausa'),
            ]),
            'acerca': ('ACERCA DE', [
                'Cuyaventura Pastusa',
                'Plataformas 2D con Python y Pygame.',
                '',
                'Desarrollado por Dylan Rivera',
            ]),
        }
        titulo, lineas = contenidos[self.popup]

        ui.oscurecer(p, 165)
        ancho, alto = 540, 290
        rect = pygame.Rect((config.ANCHO - ancho) // 2, (config.ALTO - alto) // 2, ancho, alto)
        ui.panel(p, rect, alpha=245, color_borde=theme.PANEL_CLARO)

        theme.texto(p, titulo, 34, (rect.centerx, rect.y + 46), theme.DORADO, estilo='display')
        pygame.draw.line(p, theme.PANEL_CLARO, (rect.x + 50, rect.y + 72),
                         (rect.right - 50, rect.y + 72), 2)

        if self.popup == 'controles':
            # Dos columnas: tecla a la derecha de su columna, accion a la izquierda
            col_tecla = rect.centerx - 18
            col_accion = rect.centerx + 18
            for i, (tecla, accion) in enumerate(lineas):
                y = rect.y + 112 + i * 34
                ancho_tecla = theme.medir(tecla, 19)[0]
                theme.texto(p, tecla, 19, (col_tecla - ancho_tecla, y - 11),
                            theme.DORADO_CLARO, centrado=False, sombra=False)
                theme.texto(p, accion, 19, (col_accion, y - 11), theme.TEXTO_SUAVE,
                            estilo='regular', centrado=False, sombra=False)
        else:
            for i, linea in enumerate(lineas):
                theme.texto(p, linea, 20, (rect.centerx, rect.y + 112 + i * 34),
                            theme.TEXTO_SUAVE, estilo='regular', sombra=False)

        theme.texto(p, 'Click o ENTER para cerrar', 13,
                    (rect.centerx, rect.bottom - 26), theme.TEXTO_TENUE, estilo='regular')


class EscenaJugar:
    def __init__(self, juego):
        self.juego = juego
        self.nivel = Nivel(juego.pantalla, juego.nivel_actual)
        self.completado = False
        self.frames_completado = 0
        self.intro = 60  # frames de cartel de inicio de nivel

    def manejar_evento(self, evento):
        if evento.type == pygame.QUIT:
            self.juego.salir()
            return
        if self.juego.transicion.bloquea_input:
            return
        if evento.type == pygame.KEYDOWN:
            if evento.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                if not self.completado and self.intro <= 0:
                    self.nivel.cuy.saltar()
            elif evento.key == pygame.K_ESCAPE:
                self.juego.ir_a(EscenaMenu(self.juego, es_pausa=True, escena_pausada=self),
                                con_transicion=False)
            elif evento.key == pygame.K_RETURN and self.completado:
                self._avanzar()

    def _avanzar(self):
        siguiente = self.juego.nivel_actual + 1
        if siguiente in DISENIOS:
            self.juego.nivel_actual = siguiente
            self.juego.ir_a(EscenaJugar(self.juego))
        else:
            self.juego.ir_a(EscenaFinal(self.juego, victoria=True))

    def actualizar(self):
        self.nivel.actualizar_efectos()

        if self.intro > 0:
            self.intro -= 1
            return
        if self.completado:
            self.frames_completado += 1
            return

        teclas = pygame.key.get_pressed()
        self.nivel.cuy.mover(teclas)
        self.nivel.actualizar_fisica()
        self.nivel.resolver_colisiones_solidas()
        self.nivel.actualizar_enemigos()

        if self.nivel.procesar_perros() == 'game_over':
            self.juego.ir_a(EscenaFinal(self.juego, victoria=False,
                                        nivel=self.juego.nivel_actual))
            return
        self.nivel.procesar_hierbas()
        if self.nivel.intentar_completar():
            self.completado = True
        self.nivel.actualizar_camara()

    def dibujar(self):
        self.nivel.dibujar()
        if self.intro > 0:
            self._dibujar_intro()
        elif self.completado:
            self._dibujar_completado()

    def _dibujar_intro(self):
        p = self.juego.pantalla
        # Entra y sale con fundido
        t = min(1.0, (60 - self.intro) / 12) if self.intro > 12 else self.intro / 12
        alpha = int(255 * t)
        ui.oscurecer(p, int(120 * t))
        theme.texto(p, f'NIVEL {self.nivel.numero}', 58, (config.ANCHO // 2, config.ALTO // 2 - 16),
                    theme.DORADO, estilo='display', alpha=alpha)
        theme.texto(p, self.nivel.nombre, 24, (config.ANCHO // 2, config.ALTO // 2 + 30),
                    theme.TEXTO, alpha=alpha)

    def _dibujar_completado(self):
        p = self.juego.pantalla
        ui.oscurecer(p, 170)
        t = min(1.0, self.frames_completado / 22)
        escala = fx.ease_out_back(t)

        cx, cy = config.ANCHO // 2, config.ALTO // 2
        halo = fx.brillo_radial(460, 240, theme.DORADO, intensidad=70)
        p.blit(halo, (cx - halo.get_width() // 2, cy - halo.get_height() // 2))

        theme.texto(p, 'NIVEL COMPLETADO', int(52 * escala), (cx, cy - 30),
                    theme.DORADO, estilo='display')
        total = len(self.nivel.hierbas)
        theme.texto(p, f'Hierba recolectada: {total}/{total}', 22, (cx, cy + 22), theme.TEXTO)

        if self.frames_completado > 24:
            parpadeo = 0.6 + 0.4 * math.sin(self.frames_completado * 0.12)
            theme.texto(p, 'Presiona ENTER para continuar', 19, (cx, cy + 74),
                        theme.VERDE_MENTA, alpha=int(255 * parpadeo))


class EscenaFinal:
    def __init__(self, juego, victoria, nivel=None):
        self.juego = juego
        self.victoria = victoria
        self.nivel = nivel
        self.tiempo = 0
        self.particulas = fx.SistemaParticulas()

        defs = ([('Menu principal', 'menu', True, '<'), ('Salir', 'salir', False, 'x')]
                if victoria else
                [('Reintentar', 'reintentar', True, '>'),
                 ('Menu principal', 'menu', False, '<'),
                 ('Salir', 'salir', False, 'x')])
        self.lista = ui.ListaBotones(defs, config.ANCHO // 2, 350, separacion=60)

    def manejar_evento(self, evento):
        if evento.type == pygame.QUIT:
            self.juego.salir()
            return
        if self.juego.transicion.bloquea_input:
            return
        if evento.type == pygame.KEYDOWN:
            if evento.key in (pygame.K_UP, pygame.K_w):
                self.lista.mover(-1)
                audio.reproducir('menu')
            elif evento.key in (pygame.K_DOWN, pygame.K_s):
                self.lista.mover(1)
                audio.reproducir('menu')
            elif evento.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._ejecutar(self.lista.activar_actual())
            elif evento.key == pygame.K_ESCAPE:
                self._ejecutar('menu')
        elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            accion = self.lista.click(pygame.mouse.get_pos())
            if accion:
                self._ejecutar(accion)

    def _ejecutar(self, accion):
        audio.reproducir('menu')
        if accion == 'reintentar':
            self.juego.ir_a(EscenaJugar(self.juego))
        elif accion == 'menu':
            self.juego.ir_a(EscenaMenu(self.juego, es_pausa=False))
        elif accion == 'salir':
            self.juego.salir()

    def actualizar(self):
        self.tiempo += 1
        self.juego.fondo_menu.actualizar()
        self.lista.apuntar_a_mouse(pygame.mouse.get_pos())
        self.lista.actualizar(pygame.mouse.get_pos())
        self.particulas.actualizar()

        # Confeti continuo en la victoria
        if self.victoria and self.tiempo % 5 == 0:
            import random
            for color in (theme.DORADO, theme.VERDE_MENTA, theme.CIAN, theme.CORAL):
                self.particulas.emitir(random.uniform(0, config.ANCHO), -10, 1,
                                       color, velocidad=1.2, vida=150, radio=5,
                                       gravedad=0.06, direccion=math.pi / 2,
                                       apertura=0.8)

    def dibujar(self):
        p = self.juego.pantalla
        self.juego.fondo_menu.dibujar(p)
        ui.oscurecer(p, 120 if self.victoria else 165)

        t = min(1.0, self.tiempo / 20)
        escala = fx.ease_out_back(t)
        cx = config.ANCHO // 2

        if self.victoria:
            halo = fx.brillo_radial(620, 300, theme.DORADO, intensidad=64)
            p.blit(halo, (cx - halo.get_width() // 2, 190 - halo.get_height() // 2))
            theme.texto(p, 'FELICITACIONES', int(66 * escala), (cx, 175),
                        theme.DORADO, estilo='display')
            theme.texto(p, 'Guiaste al cuy hasta el final de la aventura', 21,
                        (cx, 236), theme.TEXTO)
            theme.texto(p, f'{len(DISENIOS)} niveles completados', 16, (cx, 274),
                        theme.VERDE_MENTA, estilo='regular')
        else:
            theme.texto(p, 'GAME OVER', int(66 * escala), (cx, 180),
                        theme.CORAL, estilo='display')
            if self.nivel:
                nombre = DISENIOS[self.nivel]['nombre']
                theme.texto(p, f'Caiste en el nivel {self.nivel}  ·  {nombre}', 20,
                            (cx, 240), theme.TEXTO_SUAVE)
            theme.texto(p, 'Los perros ganaron esta vez', 16, (cx, 274),
                        theme.TEXTO_TENUE, estilo='regular')

        self.particulas.dibujar(p)
        self.lista.dibujar(p)


# ------------------------------------------------------------ loop principal

async def _paso_carga(pantalla, mensaje):
    """Dibuja un frame de progreso durante el arranque.

    Usa pygame.font.Font(None, ...) -- la fuente bitmap embebida en SDL_ttf --
    en vez de SysFont, que depende de enumerar fuentes del sistema operativo.
    Esa enumeracion no existe (o no es confiable) dentro del sandbox WASM del
    navegador, asi que SysFont puede fallar o colgarse ahi. Con esto cada
    etapa del arranque queda visible: si algo se traba, se ve exactamente en
    que paso se quedo en vez de una pantalla en blanco sin ninguna pista.
    """
    fuente = pygame.font.Font(None, 30)
    pantalla.fill((18, 20, 38))
    sup = fuente.render(mensaje, True, (225, 225, 235))
    pantalla.blit(sup, (pantalla.get_width() // 2 - sup.get_width() // 2,
                        pantalla.get_height() // 2))
    pygame.display.flip()
    for _ in range(2):
        await asyncio.sleep(0)


async def bucle_principal():
    pygame.init()
    pantalla = pygame.display.set_mode((config.ANCHO, config.ALTO))
    await _paso_carga(pantalla, 'Cargando...')

    audio.inicializar()
    await _paso_carga(pantalla, 'Cargando audio...')

    juego = Juego(pantalla)
    await _paso_carga(pantalla, 'Cargando menu...')

    juego.escena = EscenaMenu(juego, es_pausa=False)
    juego.transicion.entrar()
    audio.musica_reproducir()

    while juego.corriendo:
        for evento in pygame.event.get():
            juego.escena.manejar_evento(evento)
            if not juego.corriendo:
                break

        if juego.corriendo:
            juego.transicion.actualizar()
            juego.escena.actualizar()
            juego.escena.dibujar()
            juego.transicion.dibujar(juego.pantalla)
            pygame.display.flip()

        juego.reloj.tick(config.FPS)
        # Cesion cooperativa: obligatoria en pygbag, inofensiva en escritorio.
        await asyncio.sleep(0)

    pygame.quit()


def main():
    try:
        asyncio.run(bucle_principal())
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
