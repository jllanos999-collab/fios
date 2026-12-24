# 100 días en Minecraft: Steve contra un humano (video vertical en Blender)

Estado: **guion v1 y siete escenarios en revisión**. Después: voz, gancho animado, animación y pulido.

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
