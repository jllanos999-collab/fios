# Tutorial de Fi.OS con Fia 3D

Video vertical (1080×1920, 30 cuadros por segundo) en el que Fia en 3D explica la app con la voz de
Jessica (ElevenLabs) mientras un teléfono holográfico muestra la app real. Cada toque en la app,
cada gesto de Fia y cada palabra del subtítulo caen en el momento exacto en que ella lo dice.

## Archivos

| Archivo | Para qué |
|---|---|
| `guion.json` | Texto de cada escena (lo que dice Fia), título y voz. `*así*` resalta un botón en el subtítulo. |
| `voz.py` | Pide la voz a ElevenLabs con tiempos por letra y la guarda en `voz/`. No repite lo que ya existe. |
| `voz/` | La voz ya generada (mp3 + tiempos). Está en el repositorio para no gastar caracteres otra vez. |
| `plan.mjs` | Por escena: cámara (`host` = Fia sola, `demo` = Fia + teléfono), pausas y gestos ligados a palabras. |
| `linea.mjs` | Une guion, voz y plan en una sola línea de tiempo (la usan todos los pasos). |
| `grabar.mjs` | Maneja la app en un teléfono simulado y la graba escena por escena, tocando en la palabra justa. |
| `telefono.html` | Marco de la grabación: la app y el círculo de toque, el resaltado y el dedo al deslizar. |
| `pasos.html` | Pantalla de apoyo con los pasos de Android (las pantallas del sistema cambian según la marca). |
| `escena.html` | La escena 3D: Fia, el teléfono con la grabación, títulos y subtítulos. Sin reloj real. |
| `render.mjs` | Dibuja la escena cuadro a cuadro. Se puede partir en tramos que corren a la vez. |
| `montar.py` | Voz en su lugar + música compuesta aquí + efectos suaves, y une todo en el MP4 y los clips. |

## Cómo se vuelve a hacer (si cambia la app)

```
cd tools/video/tutorial
python3 voz.py                                   # solo si cambió el guion (gasta caracteres de ElevenLabs)
node linea.mjs                                   # línea de tiempo (muestra cuánto dura cada escena)
NODE_PATH=$(npm root -g) node grabar.mjs         # graba la app (~3 min). Avisa si un toque llega tarde
NODE_PATH=$(npm root -g) node render.mjs 0 3100 &                 # render en dos tramos a la vez (~20 min)
NODE_PATH=$(npm root -g) node render.mjs 3100 99999 --puerto=1 &
python3 montar.py audio && python3 montar.py video
```

Si `grabar.mjs` dice que un toque llegó tarde, sube la pausa de esa frase en `plan.mjs` (`holds`).
Salidas en `tools/video/out/tutorial/` (no se suben al repositorio): `FiOS-tutorial-Fia3D.mp4` y `clips/`.

Necesita Playwright con Chromium, ffmpeg, Python con numpy, y el visor `fia3d/` ya construido.
La llave de ElevenLabs la pone el entorno como secreto de red; nunca va en el código.

## Otros videos

`FIOS_VIDEO` elige el video: `tutorial` (este), `actualizacion` o `fundadores`. Cada carpeta trae su guion, su voz y su plan.
Si la carpeta tiene `escena.html` y `escena.js` propios, `render.mjs` usa esa escena; si tiene `musica.py`, `montar.py` usa
esa música. Ver `docs/GUION-ACTUALIZACION.md` y `docs/GUION-FUNDADORES.md`.

## Datos del video

Todos los datos son inventados ("Ana Pérez", ID FND-ABC234, montos). La respuesta de Fia en el chat es
un ejemplo escrito para el video. Con el plan gratis de ElevenLabs el video debe dar crédito a
ElevenLabs (sale al final: "Voz de Fia: ElevenLabs").
