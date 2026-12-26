"""Fisica del personaje: gravedad, aterrizaje y doble salto."""
import pygame

from src import config
from src.cuy import Cuy

SUELO = config.SUELO_Y + config.CUY_ALTO


def _caer_hasta_apoyarse(cuy, plataformas, max_frames=200):
    for _ in range(max_frames):
        cuy.actualizar_salto(plataformas)
        if cuy.en_suelo:
            return
    raise AssertionError('el cuy nunca aterrizo')


def test_cae_y_queda_quieto_sobre_el_suelo(pantalla):
    cuy = Cuy(100, 300)
    _caer_hasta_apoyarse(cuy, [])
    assert cuy.rect.bottom == SUELO
    # Apoyado no debe vibrar: varios frames despues sigue en el mismo lugar.
    for _ in range(30):
        cuy.actualizar_salto([])
    assert cuy.rect.bottom == SUELO
    assert cuy.vel_y == 0


def test_aterriza_sobre_una_plataforma(pantalla):
    plataforma = pygame.Rect(80, 400, 140, 20)
    cuy = Cuy(110, 300)
    _caer_hasta_apoyarse(cuy, [plataforma])
    assert cuy.rect.bottom == plataforma.top


def test_solo_permite_dos_saltos_en_el_aire(pantalla):
    cuy = Cuy(100, 300)
    _caer_hasta_apoyarse(cuy, [])
    cuy.saltar()
    cuy.saltar()
    vel_tras_dos = cuy.vel_y
    cuy.actualizar_salto([])
    cuy.saltar()  # tercer intento: no debe reiniciar la velocidad
    assert cuy.saltos_restantes == 0
    assert cuy.vel_y == vel_tras_dos + config.GRAVEDAD


def test_aterrizar_recupera_los_saltos(pantalla):
    cuy = Cuy(100, 300)
    _caer_hasta_apoyarse(cuy, [])
    cuy.saltar()
    cuy.saltar()
    _caer_hasta_apoyarse(cuy, [])
    assert cuy.saltos_restantes == config.SALTOS_MAX


def test_invulnerabilidad_evita_danio_repetido(pantalla):
    cuy = Cuy(100, 300)
    assert cuy.recibir_danio() is True
    assert cuy.recibir_danio() is False
    assert cuy.vida == config.CUY_VIDA_INICIAL - 1
    for _ in range(config.INVULNERABILIDAD_FRAMES):
        cuy.tick_invulnerabilidad()
    assert cuy.recibir_danio() is True
