"""Constantes de configuracion del juego."""

# Ventana
ANCHO = 800
ALTO = 600
FPS = 60
TITULO = 'Cuyaventura Pastusa'

# Fisica
GRAVEDAD = 1
FUERZA_SALTO = -15
SALTOS_MAX = 2
VELOCIDAD_CUY = 5
SUELO_Y = 500
VEL_Y_MAX = 18  # velocidad terminal de caida (evita atravesar plataformas)
APOYO_MARGEN = 3  # tolerancia (px) para considerar al cuy "apoyado" sin vibrar

# Cuy
CUY_ANCHO = 40
CUY_ALTO = 30
CUY_VIDA_INICIAL = 3
CUY_VIDA_MAX = 5
INVULNERABILIDAD_FRAMES = 60

# Perro
PERRO_ANCHO = 50
PERRO_ALTO = 40
PERRO_VELOCIDAD = 2
PERRO_RANGO = 50

# Hierba
HIERBA_ANCHO = 30
HIERBA_ALTO = 30

# Obstaculos
ROCA_TAM = 50
CASA_ANCHO = 120
CASA_ALTO = 170

# Meta
META_ANCHO = 40
META_ALTO = 120

# Camara
CAMARA_OFFSET_X = 400

# Fondo: cuanto mas ancho que la pantalla se carga, para poder desplazarlo
# con parallax sin repetirlo.
FONDO_ESCALA = 1.35

# Colores (RGB)
CELESTE = (135, 206, 250)
MARRON = (139, 69, 19)
MARRON_OSCURO = (101, 67, 33)
GRIS = (105, 105, 105)
BLANCO = (255, 255, 255)
NEGRO = (0, 0, 0)
ROJO = (200, 0, 0)
ROJO_VIVO = (255, 0, 0)
VERDE = (0, 150, 0)
VERDE_OSCURO = (0, 100, 0)
DORADO = (255, 215, 0)
AZUL_NOCHE = (44, 62, 80)
AMARILLO_SUAVE = (250, 220, 120)
