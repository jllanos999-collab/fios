# 100 días de entrenamiento de Jonathan Joestar (video vertical en Blender)

Estado: **fase 1, validación del protagonista**. Después: guion, escenarios, gancho y retención, pulido.

- `personaje.py`: modelo 3D (mono de tiburón), cel-shading con contorno, esqueleto y función `pose()`.
- `cara.py`: expresiones dibujadas (`chill`, `decidido`, `dolor`, `susto`, `feliz`, `cansado`).
- `hoja.py`: renders de validación. `lamina.py`: arma la hoja de personaje.

```
pip install bpy numpy scipy pillow scikit-image     # Python 3.13, Blender 5.3
python hoja.py out frente tres lado atras --res 1500 --blend out/protagonista.blend
```

Render en Cycles por CPU, ~2 s por imagen de 700 px. `out/` y `entrega/` no se suben.
