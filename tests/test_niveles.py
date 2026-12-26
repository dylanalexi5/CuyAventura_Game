"""Reglas del diseno declarativo de niveles (ver comentario en src/nivel.py)."""
import pygame
import pytest

from src import config
from src.nivel import DISENIOS, Nivel

ALTURA_SALTO = sum(range(1, -config.FUERZA_SALTO + 1))  # un salto, con GRAVEDAD=1


@pytest.mark.parametrize('numero', sorted(DISENIOS))
def test_hierbas_apoyadas_en_suelo_o_terraza(numero):
    d = DISENIOS[numero]
    topes = {t[1] for t in d['terrazas']}
    for x, y in d['hierbas']:
        assert y == config.SUELO_Y or (y + config.HIERBA_ALTO) in topes, (x, y)


@pytest.mark.parametrize('numero', sorted(DISENIOS))
def test_perros_apoyados_en_suelo_o_terraza(numero):
    d = DISENIOS[numero]
    topes = {t[1] for t in d['terrazas']}
    suelo = config.SUELO_Y + config.CUY_ALTO
    for x, y in d['perros']:
        pie = y + config.PERRO_ALTO
        assert pie == suelo or pie in topes, (x, y)


@pytest.mark.parametrize('numero', sorted(DISENIOS))
def test_meta_queda_despues_de_todo_lo_coleccionable(numero):
    d = DISENIOS[numero]
    meta_x = d['meta'][0]
    assert all(x < meta_x for x, _ in d['hierbas'])
    assert all(t[0] + t[2] < meta_x for t in d['terrazas'])


@pytest.mark.parametrize('numero', sorted(DISENIOS))
def test_cada_terraza_se_alcanza_con_doble_salto(numero):
    """Ninguna terraza puede estar mas alta que dos saltos desde el suelo."""
    suelo = config.SUELO_Y + config.CUY_ALTO
    for x, y, _, _ in DISENIOS[numero]['terrazas']:
        assert suelo - y <= 2 * ALTURA_SALTO, (x, y)


@pytest.mark.parametrize('numero', sorted(DISENIOS))
def test_nivel_corre_y_se_dibuja_sin_errores(pantalla, numero):
    nivel = Nivel(pantalla, numero)
    for _ in range(120):
        nivel.actualizar_camara()
        nivel.actualizar_fisica()
        nivel.actualizar_enemigos()
        nivel.actualizar_efectos()
        nivel.resolver_colisiones_solidas()
        nivel.procesar_perros()
        nivel.procesar_hierbas()
        nivel.dibujar()
    assert nivel.cuy.en_suelo


def test_no_se_completa_sin_todas_las_hierbas(pantalla):
    nivel = Nivel(pantalla, 1)
    nivel.cuy.rect.center = nivel.meta.center
    assert nivel.intentar_completar() is False
    assert nivel.mensaje_temporal is not None

    for hierba in nivel.hierbas:
        hierba.comida = True
    nivel.cuy.rect.center = nivel.meta.center
    assert nivel.intentar_completar() is True


def test_comer_hierba_suma_vida_sin_pasar_el_maximo(pantalla):
    nivel = Nivel(pantalla, 1)
    hierba = nivel.hierbas[0]
    nivel.cuy.rect.center = hierba.rect.center
    vida_antes = nivel.cuy.vida
    nivel.procesar_hierbas()
    assert hierba.comida
    assert nivel.cuy.vida == min(vida_antes + 1, config.CUY_VIDA_MAX)
    assert isinstance(nivel.meta, pygame.Rect)
