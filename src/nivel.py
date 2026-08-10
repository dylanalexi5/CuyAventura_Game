"""Logica de nivel: entidades, colisiones, camara y dibujo."""
import pygame

from src import audio, config
from src.cuy import Cuy
from src.hierba import Hierba
from src.perro import Perro
from src.utils import cargar_imagen, mostrar_texto


# Diseno declarativo de los niveles. Cada uno define entidades y decorado.
DISENIOS = {
    1: {
        'cuy_inicio': (50, 450),
        'perros': [(400, 400), (750, 350)],
        'hierbas': [(150, 520), (400, 520), (700, 520), (280, 400), (600, 300)],
        'terrazas': [(200, 450, 150, 20), (550, 350, 180, 20)],
        'rocas': [(950, 500, 50, 50), (1350, 500, 50, 50)],
        'casas': [(1100, 350, 120, 170), (1650, 350, 120, 170)],
        'meta': (1900, 400, 40, 120),
    },
    2: {
        'cuy_inicio': (50, 450),
        'perros': [(350, 500), (900, 400), (1450, 330)],
        'hierbas': [(180, 520), (430, 450), (850, 370), (1230, 520), (1500, 300)],
        'terrazas': [(250, 480, 180, 20), (800, 400, 200, 20), (1400, 330, 180, 20)],
        'rocas': [(600, 540, 50, 50), (1200, 540, 50, 50), (1750, 500, 50, 50)],
        'casas': [(1050, 370, 120, 170), (1900, 350, 120, 170)],
        'meta': (2100, 400, 40, 120),
    },
}


class Nivel:
    def __init__(self, pantalla, numero):
        self.pantalla = pantalla
        self.numero = numero
        d = DISENIOS[numero]

        self.cuy_pos_inicial = d['cuy_inicio']
        self.cuy = Cuy(*self.cuy_pos_inicial)
        self.perros = [Perro(x, y) for (x, y) in d['perros']]
        self.hierbas = [Hierba(x, y) for (x, y) in d['hierbas']]
        self.terrazas = [pygame.Rect(*r) for r in d['terrazas']]
        self.rocas = [pygame.Rect(*r) for r in d['rocas']]
        self.casas = [pygame.Rect(*r) for r in d['casas']]
        self.meta = pygame.Rect(*d['meta'])

        self.fondo = cargar_imagen(
            f'fondo{numero}.jpg',
            tamano=(config.ANCHO, config.ALTO),
            color_fallback=config.CELESTE,
        )
        self.img_roca = cargar_imagen('roca.png', tamano=(config.ROCA_TAM, config.ROCA_TAM), color_fallback=config.GRIS)
        self.img_casa = cargar_imagen('casa.png', tamano=(config.CASA_ANCHO, config.CASA_ALTO), color_fallback=config.MARRON)

        self.camara_x = 0
        self.mensaje_temporal = None  # (texto, frames_restantes)
        self.hierba_recolectada_frames = 0

    # --- update ---

    def actualizar_camara(self):
        self.camara_x = max(0, self.cuy.rect.x - config.CAMARA_OFFSET_X)

    def actualizar_fisica(self):
        # Las terrazas + rocas + casas son plataformas donde tambien se puede aterrizar
        plataformas = list(self.terrazas) + list(self.rocas) + list(self.casas)
        self.cuy.actualizar_salto(plataformas)
        self.cuy.tick_invulnerabilidad()

    def actualizar_enemigos(self):
        for perro in self.perros:
            perro.mover()

    def resolver_colisiones_solidas(self):
        """Colision horizontal con rocas/casas (empuja al costado)."""
        for solido in self.rocas + self.casas:
            if not self.cuy.rect.colliderect(solido):
                continue
            # Si viene aterrizando desde arriba, el aterrizaje ya se resolvio en
            # actualizar_salto(). Aca solo empujamos horizontalmente.
            if self.cuy.rect.bottom - self.cuy.vel_y <= solido.top + 1:
                continue
            if self.cuy.rect.centerx < solido.centerx:
                self.cuy.rect.right = solido.left
            else:
                self.cuy.rect.left = solido.right

    def procesar_perros(self):
        for perro in self.perros:
            if self.cuy.rect.colliderect(perro.rect):
                if self.cuy.recibir_danio():
                    if self.cuy.vida <= 0:
                        return 'game_over'
                    # Empujar al cuy hacia atras en vez de teletransportarlo
                    empuje = 60 if self.cuy.rect.centerx > perro.rect.centerx else -60
                    self.cuy.rect.x = max(0, self.cuy.rect.x + empuje)
        return None

    def procesar_hierbas(self):
        for hierba in self.hierbas:
            if not hierba.comida and self.cuy.rect.colliderect(hierba.rect):
                hierba.comida = True
                audio.reproducir('hierba')
                if self.cuy.vida < config.CUY_VIDA_MAX:
                    self.cuy.vida += 1
                self.hierba_recolectada_frames = 30

    def intentar_completar(self):
        if not self.cuy.rect.colliderect(self.meta):
            return False
        faltantes = sum(1 for h in self.hierbas if not h.comida)
        if faltantes == 0:
            audio.reproducir('meta')
            return True
        total = len(self.hierbas)
        self.mensaje_temporal = (
            f'Te faltan {faltantes}/{total} hierbas para llegar a la meta',
            90,
        )
        self.cuy.rect.x = max(0, self.cuy.rect.x - 80)
        return False

    # --- dibujo ---

    def dibujar(self):
        # Fondo parallax simple: se repite horizontalmente y se desplaza mas lento
        ancho_fondo = self.fondo.get_width()
        offset = int(-self.camara_x * 0.5) % ancho_fondo
        for i in range(-1, 4):
            self.pantalla.blit(self.fondo, (offset + i * ancho_fondo - ancho_fondo, 0))

        # Suelo visual: banda marron abajo
        pygame.draw.rect(
            self.pantalla,
            config.MARRON,
            pygame.Rect(0, config.SUELO_Y + config.CUY_ALTO, config.ANCHO, config.ALTO),
        )

        for terraza in self.terrazas:
            r = terraza.move(-self.camara_x, 0)
            pygame.draw.rect(self.pantalla, config.MARRON, r, border_radius=4)
            pygame.draw.rect(self.pantalla, config.MARRON_OSCURO, r, 2, border_radius=4)
        for roca in self.rocas:
            self.pantalla.blit(self.img_roca, roca.move(-self.camara_x, 0))
        for casa in self.casas:
            self.pantalla.blit(self.img_casa, casa.move(-self.camara_x, 0))

        # Meta con bandera
        meta = self.meta.move(-self.camara_x, 0)
        pygame.draw.rect(self.pantalla, config.DORADO, meta)
        pygame.draw.polygon(
            self.pantalla,
            config.ROJO_VIVO,
            [(meta.x + 20, meta.y), (meta.x + 60, meta.y + 20), (meta.x + 20, meta.y + 40)],
        )

        for hierba in self.hierbas:
            hierba.dibujar(self.pantalla, self.camara_x)
        for perro in self.perros:
            perro.dibujar(self.pantalla, self.camara_x)
        self.cuy.dibujar(self.pantalla, self.camara_x)

        self._dibujar_hud()

    def _dibujar_hud(self):
        # Barra superior semitransparente
        hud = pygame.Surface((config.ANCHO, 50), pygame.SRCALPHA)
        hud.fill((0, 0, 0, 90))
        self.pantalla.blit(hud, (0, 0))

        # Corazones
        for i in range(self.cuy.vida):
            self._dibujar_corazon(20 + i * 26, 25, 8, config.ROJO_VIVO)
        for i in range(config.CUY_VIDA_MAX - self.cuy.vida):
            self._dibujar_corazon(20 + (self.cuy.vida + i) * 26, 25, 8, (80, 80, 80))

        # Hierba recolectada
        recolectadas = sum(1 for h in self.hierbas if h.comida)
        color_texto = config.VERDE if self.hierba_recolectada_frames > 0 else config.BLANCO
        if self.hierba_recolectada_frames > 0:
            self.hierba_recolectada_frames -= 1
        mostrar_texto(
            self.pantalla,
            f'Hierba: {recolectadas}/{len(self.hierbas)}',
            22, (config.ANCHO // 2, 25), color_texto,
        )
        mostrar_texto(self.pantalla, f'Nivel {self.numero}', 22, (config.ANCHO - 80, 15), config.BLANCO)
        mostrar_texto(self.pantalla, 'ESC: Menu', 18, (config.ANCHO - 80, 35), config.BLANCO)

        # Mensaje temporal (ej. hierbas faltantes)
        if self.mensaje_temporal is not None:
            texto, restantes = self.mensaje_temporal
            fondo_msg = pygame.Surface((config.ANCHO, 60), pygame.SRCALPHA)
            fondo_msg.fill((0, 0, 0, 160))
            self.pantalla.blit(fondo_msg, (0, config.ALTO // 2 - 30))
            mostrar_texto(self.pantalla, texto, 28, (config.ANCHO // 2, config.ALTO // 2), config.AMARILLO_SUAVE)
            self.mensaje_temporal = (texto, restantes - 1) if restantes > 1 else None

    def _dibujar_corazon(self, cx, cy, radio, color):
        pygame.draw.circle(self.pantalla, color, (cx - radio // 2, cy), radio)
        pygame.draw.circle(self.pantalla, color, (cx + radio // 2, cy), radio)
        puntos = [
            (cx - radio, cy + 2),
            (cx + radio, cy + 2),
            (cx, cy + radio + 4),
        ]
        pygame.draw.polygon(self.pantalla, color, puntos)
