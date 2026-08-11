"""Logica de nivel: entidades, colisiones, camara, efectos y dibujo."""
import math

import pygame

from src import audio, config, fx, theme
from src.cuy import Cuy
from src.decorado import Decorado
from src.hierba import Hierba
from src.perro import Perro
from src.utils import cargar_imagen


# Diseno declarativo de los niveles.
#
# Convenciones de alineacion (SUELO_Y=500, CUY_ALTO=30 -> pies del suelo en 530):
#   - hierba sobre el suelo:        y = 500   (bottom 530, apoyada en el pasto)
#   - hierba sobre plataforma top T: y = T - 30
#   - perro sobre el suelo:         y = 490   (bottom 530)
#   - perro sobre plataforma top T:  y = T - 40
#   - roca en el suelo (saltable):  y = 480   (alto 50, bottom 530)
# Las 'casas' son decorado de fondo NO colisionable (antes bloqueaban el paso
# porque eran mas altas que el salto).
DISENIOS = {
    1: {
        'nombre': 'Valle de Pasto',
        'noche': False,
        'cuy_inicio': (50, 460),
        'terrazas': [
            (260, 440, 140, 20), (470, 370, 140, 20), (720, 430, 130, 20),
            (980, 360, 150, 20), (1250, 430, 140, 20), (1520, 360, 160, 20),
            (1850, 420, 150, 20), (2180, 360, 160, 20),
        ],
        'rocas': [(620, 480, 50, 50), (1130, 480, 50, 50), (1700, 480, 50, 50), (2050, 480, 50, 50)],
        'casas': [(1150, 360, 120, 170), (2000, 360, 120, 170)],
        'perros': [
            (760, 490), (1330, 490), (1960, 490),  # suelo
            (1010, 320), (1560, 320),              # sobre terrazas
        ],
        'hierbas': [
            (150, 500), (900, 500), (1400, 500), (2350, 500),   # suelo
            (320, 410), (530, 340), (1050, 330), (1590, 330), (2250, 330),  # plataformas
        ],
        'meta': (2560, 410, 40, 120),
        'cielo': theme.CIELO_DIA,
        'acento': theme.VERDE_MENTA,
    },
    2: {
        'nombre': 'Noche del Galeras',
        'noche': True,
        'cuy_inicio': (50, 460),
        'terrazas': [
            (240, 450, 130, 20), (460, 380, 120, 20), (700, 320, 130, 20),
            (980, 400, 140, 20), (1250, 330, 130, 20), (1520, 420, 140, 20),
            (1800, 350, 150, 20), (2100, 300, 150, 20), (2400, 380, 160, 20),
        ],
        'rocas': [(600, 480, 50, 50), (1130, 480, 50, 50), (1690, 480, 50, 50), (2280, 480, 50, 50)],
        'casas': [(1050, 360, 120, 170), (1900, 360, 120, 170)],
        'perros': [
            (520, 490), (1000, 490), (1620, 490), (2200, 490),  # suelo
            (720, 280), (1280, 290), (1830, 310),               # sobre terrazas
        ],
        'hierbas': [
            (160, 500), (880, 500), (1420, 500), (2000, 500),   # suelo
            (300, 420), (520, 350), (760, 290), (1300, 300), (1860, 320), (2160, 270),  # plataformas
        ],
        'meta': (2850, 410, 40, 120),
        'cielo': theme.CIELO_NOCHE,
        'acento': theme.CIAN,
    },
}


class Nivel:
    def __init__(self, pantalla, numero):
        self.pantalla = pantalla
        self.numero = numero
        d = DISENIOS[numero]
        self.datos = d
        self.nombre = d['nombre']
        self.acento = d['acento']

        self.y_suelo = config.SUELO_Y + config.CUY_ALTO

        self.cuy_pos_inicial = d['cuy_inicio']
        self.cuy = Cuy(*self.cuy_pos_inicial)
        self.perros = [Perro(x, y) for (x, y) in d['perros']]
        self.hierbas = [Hierba(x, y) for (x, y) in d['hierbas']]
        self.terrazas = [pygame.Rect(*r) for r in d['terrazas']]
        self.rocas = [pygame.Rect(*r) for r in d['rocas']]
        # Las casas son decorado de fondo (no colisionan).
        self.casas = [pygame.Rect(*r) for r in d['casas']]
        self.meta = pygame.Rect(*d['meta'])

        # El fondo se carga mas ancho que la pantalla: eso da margen para
        # desplazarlo con parallax sin tener que repetirlo (evita costuras).
        self.fondo_ancho = int(config.ANCHO * config.FONDO_ESCALA)
        self.fondo = cargar_imagen(
            f'fondo{numero}.jpg',
            tamano=(self.fondo_ancho, config.ALTO),
            color_fallback=config.CELESTE,
        )
        self.fondo_margen = self.fondo_ancho - config.ANCHO
        self.img_roca = cargar_imagen('roca.png', tamano=(config.ROCA_TAM, config.ROCA_TAM),
                                      color_fallback=config.GRIS)
        self.img_casa = cargar_imagen('casa.png', tamano=(config.CASA_ANCHO, config.CASA_ALTO),
                                      color_fallback=config.MARRON)

        # Capas visuales pre-renderizadas
        self.cielo = fx.superficie_gradiente(config.ANCHO, config.ALTO, d['cielo'])
        self.vignette = fx.vignette(config.ANCHO, config.ALTO, intensidad=100)
        self.halo_hierba = fx.brillo_radial(52, 52, theme.VERDE_MENTA, intensidad=70)
        self.halo_meta = fx.brillo_radial(150, 190, theme.DORADO, intensidad=85)

        # Decorado ambiental generado por codigo
        self.decorado = Decorado(numero, self.meta.right + 400, d['noche'])

        # Efectos
        self.particulas = fx.SistemaParticulas()
        self.shake = fx.ScreenShake()

        self.camara_x = 0
        self.camara_objetivo = 0
        self.mensaje_temporal = None
        self.pulso_hierba = 0
        self.tiempo = 0

    # ------------------------------------------------------------- update

    def actualizar_camara(self):
        self.camara_objetivo = max(0, self.cuy.rect.x - config.CAMARA_OFFSET_X)
        # Seguimiento suave en vez de salto instantaneo
        self.camara_x += (self.camara_objetivo - self.camara_x) * 0.12

    def actualizar_fisica(self):
        plataformas = list(self.terrazas) + list(self.rocas)
        self.cuy.actualizar_salto(plataformas)
        self.cuy.tick_invulnerabilidad()
        self.cuy.actualizar_animacion()

        if self.cuy.acaba_de_aterrizar:
            self.particulas.polvo(self.cuy.rect.centerx, self.cuy.rect.bottom, cantidad=9)
            self.shake.sacudir(2.5)
        if self.cuy.acaba_de_saltar:
            self.particulas.polvo(self.cuy.rect.centerx, self.cuy.rect.bottom,
                                  color=(230, 225, 205), cantidad=5)
            self.cuy.acaba_de_saltar = False

    def actualizar_enemigos(self):
        for perro in self.perros:
            perro.mover()

    def actualizar_efectos(self):
        self.tiempo += 1
        self.decorado.actualizar()
        self.particulas.actualizar()
        self.shake.actualizar()
        for hierba in self.hierbas:
            hierba.actualizar()
        if self.pulso_hierba > 0:
            self.pulso_hierba -= 1
        if self.mensaje_temporal is not None:
            texto, restantes = self.mensaje_temporal
            self.mensaje_temporal = (texto, restantes - 1) if restantes > 1 else None

    def resolver_colisiones_solidas(self):
        # Solo las rocas son solidos con los que chocar de costado; las casas
        # son decorado de fondo. Si el cuy viene aterrizando desde arriba, el
        # aterrizaje ya lo resolvio la fisica: aca solo se empuja lateralmente.
        for roca in self.rocas:
            if not self.cuy.rect.colliderect(roca):
                continue
            if self.cuy.rect.bottom - self.cuy.vel_y <= roca.top + 1:
                continue
            if self.cuy.rect.centerx < roca.centerx:
                self.cuy.rect.right = roca.left
            else:
                self.cuy.rect.left = roca.right

    def procesar_perros(self):
        for perro in self.perros:
            if self.cuy.rect.colliderect(perro.rect):
                if self.cuy.recibir_danio():
                    self.particulas.explosion(self.cuy.rect.centerx, self.cuy.rect.centery,
                                              theme.CORAL, cantidad=22)
                    self.shake.sacudir(11)
                    if self.cuy.vida <= 0:
                        return 'game_over'
                    empuje = 60 if self.cuy.rect.centerx > perro.rect.centerx else -60
                    self.cuy.rect.x = max(0, self.cuy.rect.x + empuje)
        return None

    def procesar_hierbas(self):
        for hierba in self.hierbas:
            if not hierba.comida and self.cuy.rect.colliderect(hierba.rect):
                hierba.comida = True
                audio.reproducir('hierba')
                self.particulas.chispas(hierba.rect.centerx, hierba.rect.centery,
                                        theme.VERDE_MENTA, cantidad=16)
                self.shake.sacudir(3.5)
                self.pulso_hierba = 30
                if self.cuy.vida < config.CUY_VIDA_MAX:
                    self.cuy.vida += 1

    def intentar_completar(self):
        if not self.cuy.rect.colliderect(self.meta):
            return False
        faltantes = sum(1 for h in self.hierbas if not h.comida)
        if faltantes == 0:
            audio.reproducir('meta')
            self.particulas.explosion(self.meta.centerx, self.meta.centery, theme.DORADO, cantidad=40)
            self.shake.sacudir(7)
            return True
        total = len(self.hierbas)
        self.mensaje_temporal = (f'Te faltan {faltantes} de {total} hierbas', 90)
        self.cuy.rect.x = max(0, self.cuy.rect.x - 80)
        return False

    # ------------------------------------------------------------- dibujo

    def dibujar(self):
        sx, sy = self.shake.offset()
        cam = self.camara_x

        # Capas de fondo a primer plano
        self.pantalla.blit(self.cielo, (sx, sy))
        self._dibujar_parallax(cam, sx, sy)
        self.decorado.dibujar_cielo(self.pantalla, cam, sx, sy)     # estrellas/luna/nubes
        self.decorado.dibujar_lejano(self.pantalla, cam, sx, sy)    # colinas + arboles lejanos
        self._dibujar_casas_fondo(cam, sx, sy)                      # pueblo en el horizonte
        self._dibujar_suelo(cam, sx, sy)
        self.decorado.dibujar_pasto(self.pantalla, cam, sx, sy)
        self.decorado.dibujar_suelo_atras(self.pantalla, cam, sx, sy)  # arboles/arbustos/flores
        self._dibujar_plataformas(cam, sx, sy)
        self._dibujar_meta(cam, sx, sy)
        self._dibujar_entidades(cam, sx, sy)
        self.decorado.dibujar_luciernagas(self.pantalla, cam, sx, sy)

        self.particulas.dibujar(self.pantalla, cam - sx)
        self.pantalla.blit(self.vignette, (0, 0))
        self._dibujar_hud()

    def _dibujar_casas_fondo(self, cam, sx, sy):
        """Casas del pueblo apoyadas en el horizonte, con parallax medio."""
        py = self.y_suelo - self.img_casa.get_height() + 24
        for casa in self.casas:
            px = casa.x - cam * 0.6 + sx * 0.5
            if -self.img_casa.get_width() <= px <= config.ANCHO + 20:
                self.pantalla.blit(self.img_casa, (px, py + sy * 0.5))

    def _dibujar_parallax(self, cam, sx, sy):
        """Fondo con desplazamiento acotado: se mueve mas lento que el mundo
        pero nunca se repite, asi que no aparecen costuras verticales.
        """
        avance = max(0.0, min(1.0, cam / max(1, self._recorrido_camara())))
        offset_x = -avance * self.fondo_margen + sx * 0.3
        self.pantalla.blit(self.fondo, (offset_x, sy * 0.3))

        # Velo de color: unifica la paleta del fondo con la del nivel
        velo = pygame.Surface((config.ANCHO, config.ALTO), pygame.SRCALPHA)
        velo.fill((*self.datos['cielo'][0], 34))
        self.pantalla.blit(velo, (0, 0))

    def _recorrido_camara(self):
        """Cuanto se desplaza la camara de punta a punta del nivel."""
        return max(1, self.meta.right - config.CAMARA_OFFSET_X)

    def _dibujar_suelo(self, cam, sx, sy):
        y_suelo = self.y_suelo
        noche = self.datos['noche']
        tierra_arriba = (52, 38, 30) if noche else (86, 62, 42)
        tierra_abajo = (30, 22, 20) if noche else (58, 42, 30)
        pasto = (50, 80, 52) if noche else (86, 158, 70)

        # Banda de tierra con degradado vertical (da volumen al suelo)
        alto_suelo = config.ALTO - y_suelo + 20
        franja = pygame.Surface((config.ANCHO, alto_suelo))
        for i in range(alto_suelo):
            t = i / max(1, alto_suelo)
            col = tuple(int(tierra_arriba[k] + (tierra_abajo[k] - tierra_arriba[k]) * t)
                        for k in range(3))
            pygame.draw.line(franja, col, (0, i), (config.ANCHO, i))
        self.pantalla.blit(franja, (0, y_suelo + sy))
        # Borde de pasto
        pygame.draw.rect(self.pantalla, pasto,
                         pygame.Rect(0, y_suelo + sy, config.ANCHO, 8))

    def _dibujar_plataformas(self, cam, sx, sy):
        for terraza in self.terrazas:
            r = terraza.move(-cam + sx, sy)
            self._sombra_proyectada(r)
            pygame.draw.rect(self.pantalla, (92, 64, 44), r, border_radius=6)
            # Tapa de pasto
            tapa = pygame.Rect(r.x, r.y, r.width, 8)
            pygame.draw.rect(self.pantalla, (104, 172, 84), tapa, border_radius=6)
            # Luz superior
            pygame.draw.line(self.pantalla, (140, 205, 118), (r.x + 4, r.y + 1),
                             (r.right - 4, r.y + 1), 2)

        for roca in self.rocas:
            r = roca.move(-cam + sx, sy)
            self._sombra_proyectada(r)
            self.pantalla.blit(self.img_roca, r)

    def _sombra_proyectada(self, rect):
        """Elipse oscura bajo el objeto: lo asienta en el mundo."""
        sombra = pygame.Surface((rect.width + 16, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(sombra, (0, 0, 0, 60), sombra.get_rect())
        self.pantalla.blit(sombra, (rect.x - 8, rect.bottom - 7))

    def _dibujar_meta(self, cam, sx, sy):
        meta = self.meta.move(-cam + sx, sy)
        # Halo pulsante
        pulso = 0.85 + 0.15 * math.sin(self.tiempo * 0.06)
        halo = pygame.transform.smoothscale(
            self.halo_meta,
            (int(self.halo_meta.get_width() * pulso), int(self.halo_meta.get_height() * pulso)))
        self.pantalla.blit(halo, (meta.centerx - halo.get_width() // 2,
                                  meta.centery - halo.get_height() // 2))
        # Mastil
        pygame.draw.rect(self.pantalla, (206, 168, 96),
                         pygame.Rect(meta.x + 14, meta.y, 8, meta.height), border_radius=3)
        # Bandera ondeante
        onda = math.sin(self.tiempo * 0.11) * 5
        puntos = [
            (meta.x + 22, meta.y + 4),
            (meta.x + 66 + onda, meta.y + 20),
            (meta.x + 22, meta.y + 40),
        ]
        pygame.draw.polygon(self.pantalla, theme.DORADO, puntos)
        pygame.draw.polygon(self.pantalla, theme.DORADO_CLARO, puntos, 2)

    def _dibujar_entidades(self, cam, sx, sy):
        cam_eff = cam - sx
        for hierba in self.hierbas:
            hierba.dibujar(self.pantalla, cam_eff, halo=self.halo_hierba)
        for perro in self.perros:
            self._sombra_entidad(perro.rect, cam_eff, sy)
            perro.dibujar(self.pantalla, cam_eff)
        self._sombra_entidad(self.cuy.rect, cam_eff, sy)
        self.cuy.dibujar(self.pantalla, cam_eff)

    def _sombra_entidad(self, rect, cam, sy):
        ancho = int(rect.width * 0.9)
        sombra = pygame.Surface((ancho, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(sombra, (0, 0, 0, 70), sombra.get_rect())
        self.pantalla.blit(sombra, (rect.centerx - cam - ancho // 2, rect.bottom - 5 + sy))

    # ---------------------------------------------------------------- HUD

    def _dibujar_hud(self):
        # Panel superior con degradado hacia transparente
        hud = pygame.Surface((config.ANCHO, 68), pygame.SRCALPHA)
        for i in range(68):
            alpha = int(185 * (1 - i / 68) ** 0.65)
            pygame.draw.line(hud, (10, 12, 26, alpha), (0, i), (config.ANCHO, i))
        self.pantalla.blit(hud, (0, 0))

        # Corazones
        for i in range(config.CUY_VIDA_MAX):
            lleno = i < self.cuy.vida
            color = theme.CORAL if lleno else (70, 76, 104)
            self._dibujar_corazon(28 + i * 27, 26, 8, color)

        # Contador de hierba con pulso al recolectar
        recolectadas = sum(1 for h in self.hierbas if h.comida)
        total = len(self.hierbas)
        escala = 1.0 + 0.28 * (self.pulso_hierba / 30) if self.pulso_hierba > 0 else 1.0
        color_h = theme.VERDE_MENTA if self.pulso_hierba > 0 else theme.TEXTO
        theme.texto(self.pantalla, f'{recolectadas}/{total}', int(26 * escala),
                    (config.ANCHO // 2, 26), color_h)
        theme.texto(self.pantalla, 'HIERBA', 13, (config.ANCHO // 2, 47), theme.TEXTO_TENUE)

        # Barra de progreso del nivel
        barra = pygame.Rect(config.ANCHO // 2 - 70, 56, 140, 4)
        fx.barra_progreso(self.pantalla, barra, recolectadas / max(1, total),
                          (255, 255, 255, 40), theme.VERDE_MENTA, radio=2)

        # Nombre del nivel, alineado a la derecha (se mide para no cortarse)
        margen_der = config.ANCHO - 24
        etiqueta = f'NIVEL {self.numero}'
        ancho_etiqueta = theme.medir(etiqueta, 19)[0]
        theme.texto(self.pantalla, etiqueta, 19,
                    (margen_der - ancho_etiqueta, 14), theme.TEXTO, centrado=False)
        ancho_nombre = theme.medir(self.nombre, 14, 'regular')[0]
        theme.texto(self.pantalla, self.nombre, 14,
                    (margen_der - ancho_nombre, 38), self.acento,
                    estilo='regular', centrado=False)
        theme.texto(self.pantalla, 'ESC  PAUSA', 13, (24, 45), theme.TEXTO_TENUE,
                    estilo='regular', centrado=False)

        if self.mensaje_temporal is not None:
            self._dibujar_mensaje(self.mensaje_temporal)

    def _dibujar_mensaje(self, mensaje):
        texto, restantes = mensaje
        # Aparece/desaparece con fundido
        t = min(1.0, restantes / 20) if restantes < 20 else 1.0
        ancho_txt = theme.medir(texto, 26)[0]
        ancho_panel = ancho_txt + 60
        rect = pygame.Rect((config.ANCHO - ancho_panel) // 2, config.ALTO // 2 - 32,
                           ancho_panel, 58)
        panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(panel, (18, 20, 38, int(225 * t)), panel.get_rect(), border_radius=14)
        pygame.draw.rect(panel, (*theme.CORAL, int(200 * t)), panel.get_rect(), 2, border_radius=14)
        self.pantalla.blit(panel, rect)
        theme.texto(self.pantalla, texto, 26, rect.center, theme.TEXTO, alpha=int(255 * t))

    def _dibujar_corazon(self, cx, cy, radio, color):
        pygame.draw.circle(self.pantalla, color, (cx - radio // 2, cy), radio)
        pygame.draw.circle(self.pantalla, color, (cx + radio // 2, cy), radio)
        pygame.draw.polygon(self.pantalla, color, [
            (cx - radio - 1, cy + 2), (cx + radio + 1, cy + 2), (cx, cy + radio + 5),
        ])
