# 100 días en Minecraft: Steve contra un humano (video vertical en Blender)

Estado: **video completo armado** (1080×1920, 30 fps, 2:10). Los renders y el video no se suben al repositorio.

- `GUION.md`: guion por semanas, con las fuentes.
- `bloques.py`: mundo de bloques con texturas pixeladas propias, Steve, dragona, fauna y objetos.
- `escenarios.py`: los siete escenarios con los personajes.

Reusa el motor y al protagonista de `../entrenamiento-100-dias` (necesita su `entrega/protagonista.blend`).

```
python escenarios.py out bosque cama --res 960      # sin nombres: todos
```

## Gancho (10 s)

- `voz.py`: narración y efectos (ElevenLabs). `python voz.py entrega/voz` y `python voz.py entrega/sfx --sfx`.
- `gancho.py`: los cinco planos animados a 30 dibujos por segundo. `python gancho.py CARPETA g1 --sigue` (g1 a g5).
- `montaje.py`: subtítulos, rótulos, golpes de cámara y mezcla. `python montaje.py CARPETA entrega/gancho.mp4`.

## Video completo (2:10)

- `linea.py`: línea de tiempo: cuándo empieza cada frase y cada plano.
- `base_mc.py`: piezas comunes (decorados, Steve, partículas) y el render por tramos.
- `cuerpo_a.py`, `cuerpo_b.py`, `cuerpo_c.py`: semanas 1 a 5, semanas 7 y 9, semana 12 y día 100.
- `final.py`: une gancho y cuerpo, pone subtítulos, marcador, rótulos y mezcla todo el sonido.

```
python cuerpo_b.py CUERPO d_torres --muestras 4 --sigue          # un plano; --sigue reanuda
python final.py GANCHO CUERPO SALIDA.mp4 sonido                  # mezcla (hace falta antes del video)
python final.py GANCHO CUERPO SALIDA.mp4                         # video final
```

De espaldas, la cola del tiburón se ve de canto: los planos de `COLA` (en `gancho.py`) la giran hacia un lado.
