# 100 días entrenando como Rock Lee (video vertical en Blender)

Estado: **gancho aprobado; cuerpo animado y en dibujo final**. Se anima a 15 dibujos por segundo.

- `GUION.md`: guion por semanas (inicio y cierre), qué es canon y qué no.
- `lee.py`: modelo, caras, poses y pesas. Reusa el motor y los huesos de `../entrenamiento-100-dias`.
- `escenarios.py`: patio, campo, muralla, crater, bosque, arena y dia100. Necesita los tres `.blend` de Lee.
- `voz.py` y `sfx.py`: narración con tiempos por palabra, música y efectos.
- `gancho.py` y `montaje.py`: los seis planos del gancho y su unión con voz, rótulos y sonido.
- `linea.py`: segundos de cada plano del cuerpo, sacados de la voz. `base.py`: motor común.
- `cuerpo_a.py` (la semana de Lee, semanas 1 y 3), `cuerpo_b.py` (5 y 7), `cuerpo_c.py` (9, 12 y día 100).
- `dosd.py`: planos dibujados (manga, fibras, radiografía, puertas, cerebro). `silueta.py` los alimenta.
- `final.py`: une todo con subtítulos, contadores, música y efectos.
- `lamina.py` y `lamina_escenarios.py`: arman las hojas para revisar.

```
python lee.py out frente guardia pulgar --res 1300 --blend entrega/lee.blend
python lee.py out --tipo vendado --blend entrega/lee_vendado.blend
python lee.py out --tipo puertas --blend entrega/lee_puertas.blend
python escenarios.py out patio campo --res 960
python voz.py entrega/voz ; python sfx.py entrega/sfx
python gancho.py DIBUJOS g1 --sigue      # g1 a g6
python montaje.py DIBUJOS entrega/gancho.mp4
python linea.py --ritmo ; python silueta.py out entrega/silueta.png
python cuerpo_a.py CUERPO s_lee --sigue    # un plano; igual con b y c
python final.py DIBUJOS CUERPO entrega/final.mp4 sonido
python final.py DIBUJOS CUERPO entrega/final.mp4
```
