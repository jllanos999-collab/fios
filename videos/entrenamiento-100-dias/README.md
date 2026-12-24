# 100 días de entrenamiento de Jonathan Joestar (video vertical en Blender)

Estado: **personajes, guion v3, escenarios, voz y gancho aprobados; video completo (2:16) en render final**.

- `personaje.py`: modelo 3D (mono de tiburón), cel-shading con contorno, esqueleto y función `pose()`.
- `cara.py`: expresiones dibujadas (`chill`, `decidido`, `dolor`, `susto`, `feliz`, `cansado`).
- `jonathan.py`: Jonathan (el maestro): cuerpo, ropa, poses y tomas, con los mismos nombres de huesos.
- `jonathan_cabeza.py`: su rostro (`serio`, `sonrie`, `grito`, `calma`), orejas y peinado.
- `arte.py`: mallas a partir de volúmenes, sombreado anime de tres tonos y tinta pintada.
- `escenarios.py`: los diez escenarios con los personajes a escala. `decorado.py`: materiales, rocas, agua, cielos y utilería.
- `animacion.py`: planos animados (15 dibujos por segundo). `montaje.py`: voz, subtítulos, impacto y sonido a 30 fps.
- `voz.py`: frases de la narración. `tiempo.py`: duración de cada plano a partir de la voz.
- `planos.py`: los 28 planos 3D del cuerpo. `final.py`: monta el video completo (planos, subtítulos, rótulos, música y efectos).
- `hoja.py`: renders de validación. `lamina.py`: arma las hojas de personaje.

```
pip install bpy numpy scipy pillow scikit-image     # Python 3.13, Blender 5.3
python hoja.py out frente tres lado atras --res 1500 --blend out/protagonista.blend
python jonathan.py out j_frente j_tres j_lado j_atras --res 1500 --blend out/jonathan.blend
python escenarios.py out rio castillo          # sin nombres: todos; --vacio: sin personajes; --blend: guarda la escena
python planos.py dibujos desmayo ring      # --sigue: solo los dibujos que faltan
python final.py dibujos_gancho dibujos entrega/video-final.mp4
```

`escenarios.py` lee `entrega/protagonista.blend` y `entrega/jonathan.blend`.

Render en Cycles por CPU, ~2 s por imagen de 700 px. `out/` y `entrega/` no se suben.
