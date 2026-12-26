# Cuyaventura Pastusa

[![pruebas](https://github.com/dylanalexi5/CuyAventura_Game/actions/workflows/tests.yml/badge.svg)](https://github.com/dylanalexi5/CuyAventura_Game/actions/workflows/tests.yml)
[![versión web](https://github.com/dylanalexi5/CuyAventura_Game/actions/workflows/deploy-web.yml/badge.svg)](https://github.com/dylanalexi5/CuyAventura_Game/actions/workflows/deploy-web.yml)

**▶ [Jugar en el navegador](https://dylanalexi5.github.io/CuyAventura_Game/)** · [Descargar el ejecutable para Windows](https://1drv.ms/f/c/842fd9ae97c158ab/EtEnmLsBP1dBgeWhCPz03s4BIx60pvkV2QRP-PSIjeE-KQ?e=lG4vIu)

Juego de plataformas 2D con temática andina, hecho en Python + Pygame. Guía a un cuy a través de dos niveles esquivando perros, saltando terrazas y recolectando toda la hierba para llegar a la meta.

Corre como aplicación de escritorio y también compila a WebAssembly para jugarse directo en el navegador.

![Menú principal](docs/screenshots/01_menu.png)

## Gameplay

| Nivel 1 — Valle de Pasto | Nivel 2 — Noche del Galeras |
|---|---|
| ![Nivel 1](docs/screenshots/02_nivel1_gameplay.png) | ![Nivel 2](docs/screenshots/03_nivel2_gameplay.png) |

| Game Over | Victoria |
|---|---|
| ![Game Over](docs/screenshots/04_game_over.png) | ![Victoria](docs/screenshots/05_victoria.png) |

<p align="center">
  <img src="docs/screenshots/06_controles.png" width="70%" alt="Pantalla de controles">
</p>

## Características

**Jugabilidad**
- Dos niveles con diseño y ambientación propia (día / noche).
- Doble salto con gravedad y `squash & stretch` en despegue y aterrizaje.
- Cámara con seguimiento suave (interpolado, no a saltos).
- Invulnerabilidad temporal con parpadeo tras recibir daño.
- Hierba coleccionable obligatoria para poder completar el nivel.

**Presentación**
- Tipografía propia bundleada (Big Shoulders + Outfit, licencia OFL) — se ve igual en todos los sistemas.
- Sistema de partículas: polvo al aterrizar, chispas al recolectar, explosión al recibir daño, confeti en la victoria.
- Screen shake, viñeta, halos radiales, degradados y sombras proyectadas.
- Menú con fondo animado: montañas en capas con parallax y partículas flotantes.
- Botones con animación de hover, foco de teclado y feedback de pulsación.
- Transiciones con fundido entre escenas y cartel de entrada por nivel.
- Efectos de sonido sintetizados en código (saltar, daño, recolectar, meta, menú).

**Ingeniería**
- Loop asincrónico: el mismo código corre en escritorio y en WebAssembly, sin ramas.
- Máquina de estados de escenas con interfaz uniforme.
- Diseño de niveles declarativo — agregar un nivel es agregar una entrada a un diccionario.
- Manejo robusto de assets faltantes: si falta una imagen, el juego sigue con un fallback visible en vez de crashear.
- Empaquetado listo para escritorio (PyInstaller) y web (pygbag).
- Cada push a `main` compila la versión WebAssembly y la publica en GitHub Pages.

## Instalación (escritorio)

Requiere Python 3.9+.

```bash
pip install -r requirements.txt
python main.py
```

## Pruebas

```bash
pip install -r requirements.txt pytest
python -m pytest
```

Las pruebas corren sin ventana ni audio (drivers `dummy` de SDL) y revisan la física del cuy (aterrizaje sin vibrar, doble salto, invulnerabilidad), las reglas del diseño de niveles (cada hierba y cada perro apoyados en el suelo o en una terraza, la meta al final) y que cada nivel corra y se dibuje 120 cuadros sin errores. GitHub Actions las corre en cada push y pull request.

## Controles

| Tecla | Acción |
|---|---|
| ← → o A / D | Moverse |
| Espacio / ↑ / W | Saltar |
| Espacio ×2 | Doble salto |
| ESC | Pausa |
| Enter | Confirmar / avanzar |
| Mouse | Navegar los menús |

## Jugar en el navegador (pygbag)

```bash
pip install -r requirements-build.txt
pygbag .
```

Abre `http://localhost:8000`.

> **Importante:** el comando se corre sobre la **raíz del proyecto** (`pygbag .`), no sobre `src/main.py`. pygbag empaqueta en el sistema de archivos virtual la carpeta que contiene el `main.py` que se le pasa; apuntándole a `src/` la carpeta `assets/` quedaría afuera y el juego arrancaría en una pantalla gris congelada.

Para generar la build estática (publicable en GitHub Pages, itch.io, etc.):

```bash
pygbag --build .
# resultado en build/web/
```

## Generar ejecutable de escritorio

```bash
pip install -r requirements-build.txt
pyinstaller Cuyaventura.spec
# resultado en dist/Cuyaventura(.exe)
```

El `.spec` embebe `assets/` dentro del ejecutable; las rutas se resuelven con `resource_path()` (`src/utils.py`), compatible con el modo `onefile` de PyInstaller (`sys._MEIPASS`).

## Estructura

```
├── main.py            # Entrypoint (raíz, requerido por pygbag)
├── pygbag.ini         # Config del build web
├── Cuyaventura.spec   # Config de PyInstaller
├── src/
│   ├── main.py        # Escenas y loop principal async
│   ├── config.py      # Constantes de física, tamaños y colores
│   ├── theme.py       # Paleta y tipografía
│   ├── ui.py          # Botones, paneles, fondo animado
│   ├── fx.py          # Partículas, easing, transiciones, gradientes
│   ├── nivel.py       # Nivel, colisiones, cámara, HUD
│   ├── cuy.py         # Personaje jugable
│   ├── perro.py       # Enemigo
│   ├── hierba.py      # Coleccionable
│   ├── audio.py       # SFX sintéticos + música
│   └── utils.py       # resource_path, caches de imágenes/fuentes
├── assets/
│   ├── fonts/         # Big Shoulders + Outfit (OFL)
│   └── *.png/.jpg/.ogg
├── tests/             # pytest, sin ventana
└── docs/screenshots/
```

## Notas técnicas

- **Audio en formato OGG.** pygbag rechaza MP3 en el build web (`ERROR: MP3 audio format is not allowed on web`). La música se convirtió a OGG Vorbis mono 22 kHz: de 9.5 MB a 2.5 MB, misma duración.
- **Los SFX no son archivos.** Se generan en memoria con `pygame.mixer.Sound(buffer=...)` a partir de curvas matemáticas, así que no hay WAVs en el repo ni dependencias de licencias.
- **Fondos con parallax acotado.** En vez de repetir la imagen (que dejaba costuras verticales visibles), se carga a 1.35× el ancho de pantalla y se desplaza dentro de ese margen proporcionalmente al avance del nivel.
- **Sin `pygame.time.wait()`.** Todos los mensajes temporales usan contadores de frames, así el loop de eventos nunca se congela y la ventana siempre responde.

## Créditos

Desarrollado por **Dylan Rivera**.

Tipografías [Big Shoulders](https://fonts.google.com/specimen/Big+Shoulders+Display) y [Outfit](https://fonts.google.com/specimen/Outfit) bajo licencia SIL Open Font License (copias en `assets/fonts/`).

## Licencia

GPL-3.0 — ver [LICENSE](LICENSE).
