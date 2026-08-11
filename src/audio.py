"""Sistema de audio: musica opcional + SFX sinteticos generados en memoria.

No depende de archivos de audio para los efectos (asi no tenemos problemas de licencia
ni de assets faltantes). La musica de fondo viene de assets/Music.ogg.
"""
import math
import struct
import pygame

from src.utils import resource_path

_SAMPLE_RATE = 22050
_sfx = {}
_musica_disponible = None
_musica_ruta = None


def inicializar():
    """Prepara el mixer y precomputa los SFX. Silencioso si el audio no esta disponible."""
    global _musica_disponible, _musica_ruta
    try:
        # Buffer grande (2048) a proposito: en el navegador (WASM) un buffer
        # chico se queda sin datos entre frames y la musica/SFX se entrecorta
        # (underrun). 2048 muestras da margen suficiente para un audio estable
        # a costa de una latencia imperceptible para un juego de plataformas.
        pygame.mixer.pre_init(_SAMPLE_RATE, -16, 1, 2048)
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        # Reservar canales para que varios SFX simultaneos no se pisen.
        pygame.mixer.set_num_channels(8)
    except pygame.error:
        _musica_disponible = False
        return

    _sfx['saltar'] = _construir_sonido(_curva_saltar)
    _sfx['danio'] = _construir_sonido(_curva_danio)
    _sfx['hierba'] = _construir_sonido(_curva_hierba)
    _sfx['meta'] = _construir_sonido(_curva_meta)
    _sfx['menu'] = _construir_sonido(_curva_menu)

    # OGG en vez de MP3: es el unico formato de musica que pygbag admite en web.
    _musica_ruta = resource_path('assets/Music.ogg')
    try:
        pygame.mixer.music.load(_musica_ruta)
        _musica_disponible = True
    except pygame.error:
        _musica_disponible = False


def reproducir(nombre):
    sonido = _sfx.get(nombre)
    if sonido is not None:
        try:
            sonido.play()
        except pygame.error:
            pass


def musica_reproducir():
    if not _musica_disponible:
        return
    try:
        pygame.mixer.music.play(-1)
        pygame.mixer.music.set_volume(0.4)
    except pygame.error:
        pass


def musica_detener():
    try:
        pygame.mixer.music.stop()
    except pygame.error:
        pass


def musica_toggle(activada):
    if activada:
        musica_reproducir()
    else:
        musica_detener()


# ---- generacion de SFX ----

def _construir_sonido(curva_fn, duracion=0.15):
    total = int(_SAMPLE_RATE * duracion)
    amplitud = 24000
    muestras = bytearray()
    for i in range(total):
        t = i / _SAMPLE_RATE
        # envoltura: ataque rapido + decaimiento suave
        env = min(1.0, i / (_SAMPLE_RATE * 0.01)) * max(0.0, 1.0 - i / total)
        valor = int(curva_fn(t, duracion) * amplitud * env)
        valor = max(-32767, min(32767, valor))
        muestras.extend(struct.pack('<h', valor))
    try:
        return pygame.mixer.Sound(buffer=bytes(muestras))
    except (pygame.error, TypeError):
        return None


def _curva_saltar(t, dur):
    # barrido de frecuencia hacia arriba, tipo "boop"
    f = 320 + (720 - 320) * (t / dur)
    return math.sin(2 * math.pi * f * t)


def _curva_danio(t, dur):
    # onda cuadrada grave, con ruido leve
    f = 140 - 60 * (t / dur)
    onda = 1.0 if math.sin(2 * math.pi * f * t) > 0 else -1.0
    return onda * 0.85


def _curva_hierba(t, dur):
    # dos tonos alegres, tipo pickup
    f1 = 660
    f2 = 990
    return 0.5 * math.sin(2 * math.pi * f1 * t) + 0.5 * math.sin(2 * math.pi * f2 * t)


def _curva_meta(t, dur):
    # fanfarria breve subiendo
    if t < dur / 3:
        f = 523  # do
    elif t < 2 * dur / 3:
        f = 659  # mi
    else:
        f = 784  # sol
    return math.sin(2 * math.pi * f * t)


def _curva_menu(t, dur):
    f = 440
    return 0.6 * math.sin(2 * math.pi * f * t)
