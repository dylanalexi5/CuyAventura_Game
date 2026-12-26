"""Configura pygame sin ventana ni audio para correr las pruebas en CI."""
import os
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pygame  # noqa: E402
import pytest  # noqa: E402

from src import config  # noqa: E402


@pytest.fixture(scope='session')
def pantalla():
    pygame.init()
    superficie = pygame.display.set_mode((config.ANCHO, config.ALTO))
    yield superficie
    pygame.quit()
