# 100 días de entrenamiento de Jonathan Joestar (video vertical en Blender)

Estado: **protagonista aprobado; Jonathan y guion en revisión**. Después: escenarios, gancho y retención, pulido.

- `personaje.py`: modelo 3D (mono de tiburón), cel-shading con contorno, esqueleto y función `pose()`.
- `cara.py`: expresiones dibujadas (`chill`, `decidido`, `dolor`, `susto`, `feliz`, `cansado`).
- `jonathan.py`: Jonathan (el maestro): cuerpo, ropa, poses y tomas, con los mismos nombres de huesos.
- `jonathan_cabeza.py`: su rostro (`serio`, `sonrie`, `grito`, `calma`), orejas y peinado.
- `arte.py`: mallas a partir de volúmenes, sombreado anime de tres tonos y tinta pintada.
- `hoja.py`: renders de validación. `lamina.py`: arma las hojas de personaje.

```
pip install bpy numpy scipy pillow scikit-image     # Python 3.13, Blender 5.3
python hoja.py out frente tres lado atras --res 1500 --blend out/protagonista.blend
python jonathan.py out j_frente j_tres j_lado j_atras --res 1500 --blend out/jonathan.blend
```

Render en Cycles por CPU, ~2 s por imagen de 700 px. `out/` y `entrega/` no se suben.
