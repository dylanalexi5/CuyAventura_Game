# Cuyaventura Pastusa

Un juego de plataformas 2D con temática andina, hecho en Python + Pygame. Guía a un cuy a través de dos niveles esquivando perros, saltando terrazas y recolectando toda la hierba para llegar a la meta.

![Menú principal](docs/screenshots/01_menu.png)

## Gameplay

| Nivel 1 (día) | Nivel 2 (noche) |
|---|---|
| ![Nivel 1](docs/screenshots/02_nivel1_gameplay.png) | ![Nivel 2](docs/screenshots/03_nivel2_gameplay.png) |

| Game Over | Victoria |
|---|---|
| ![Game Over](docs/screenshots/04_game_over.png) | ![Victoria](docs/screenshots/05_victoria.png) |

## Características

- **Dos niveles** con diseños y ambientaciones diferentes (día / noche).
- **Doble salto** con física de gravedad tuneada.
- **Cámara con scroll horizontal** y fondo con efecto parallax.
- **HUD** con corazones de vida, contador de hierba y nivel actual.
- **Máquina de estados de escenas**: menú → juego → pausa → game over / victoria, con transiciones limpias.
- **Pantalla de Game Over** con opción de reintentar sin salir del juego.
- **Efectos de sonido sintéticos** generados en código (saltar, daño, recolectar, meta) — no depende de assets externos.
- **Invulnerabilidad temporal + parpadeo** tras recibir daño (evita perder todas las vidas en un solo choque).
- **Manejo robusto de assets faltantes**: si un archivo de imagen o audio no existe, el juego sigue funcionando con un fallback visible.
- **Ejecutable listo** para escritorio (PyInstaller) o para navegador (pygbag / WebAssembly).

## Estructura

```
├── src/
│   ├── main.py       # Loop async, escenas y estado del juego
│   ├── config.py     # Constantes (física, tamaños, colores)
│   ├── nivel.py      # Nivel, colisiones, dibujo y HUD
│   ├── cuy.py        # Personaje jugable
│   ├── perro.py      # Enemigo
│   ├── hierba.py     # Coleccionable
│   ├── audio.py      # SFX sintéticos + música de fondo
│   └── utils.py      # resource_path, cache de imágenes/fuentes
├── assets/           # Imágenes y música
├── docs/screenshots/ # Capturas usadas en este README
├── requirements.txt
├── requirements-build.txt
└── Cuyaventura.spec  # Configuración de PyInstaller
```

## Instalación (escritorio)

Requiere Python 3.9+.

```bash
pip install -r requirements.txt
python src/main.py
```

## Controles

| Tecla | Acción |
|---|---|
| ← → o A / D | Moverse |
| Espacio / ↑ / W | Saltar (2 veces = doble salto) |
| ESC | Pausa / menú en juego |
| Enter | Confirmar / avanzar de nivel |
| Mouse | Navegar los menús |

## Correrlo en el navegador (pygbag)

```bash
pip install -r requirements-build.txt
pygbag src/main.py
```

Abre `http://localhost:8000` en tu navegador. El loop principal ya está construido como `async`, así que no requiere adaptaciones adicionales.

Para publicar la build web (una carpeta estática):

```bash
pygbag --build src/main.py
# resultado en build/web/
```

## Generar un ejecutable de escritorio

```bash
pip install -r requirements-build.txt
pyinstaller Cuyaventura.spec
# resultado en dist/Cuyaventura(.exe)
```

El `.spec` empaqueta la carpeta `assets/` dentro del ejecutable; el juego resuelve las rutas con `resource_path()` (`src/utils.py`), compatible con el modo `onefile` de PyInstaller (`sys._MEIPASS`).

## Detalles técnicos

- **Loop asincrónico** (`asyncio.run` + `await asyncio.sleep(0)` por frame): el mismo código corre en escritorio y en WebAssembly, sin ramas.
- **Escenas como clases** (`EscenaMenu`, `EscenaJugar`, `EscenaFinal`) con la misma interfaz `manejar_evento` / `actualizar` / `dibujar`. Agregar una escena nueva no toca el loop principal.
- **Diseño de niveles declarativo** (`DISENIOS` en `src/nivel.py`) — agregar un nivel 3 es solo agregar una entrada al diccionario.
- **Colisiones**: separación entre plataformas donde se puede aterrizar (terrazas, rocas, casas) y empuje horizontal contra sólidos altos.
- **Sin `pygame.time.wait()` bloqueantes**: los mensajes temporales (nivel completado, hierbas faltantes) usan contadores de frames para no congelar el loop de eventos.
- **SFX generados en memoria** con `pygame.mixer.Sound(buffer=...)` a partir de curvas matemáticas — nada de archivos WAV en el repo.

## Origen

Proyecto personal desarrollado por Dylan Rivera como ejemplo de diseño de un juego 2D con Python y Pygame: programación orientada a objetos, máquina de estados, física básica y empaquetado multiplataforma.

## Licencia

GPL-3.0 — ver [LICENSE](LICENSE).
