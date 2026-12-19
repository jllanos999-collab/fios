# Fia en 3D (Blender)

Script que construye a Fia (estilo anime, sombreado toon con contorno) y tres escenarios de Fi.OS.

```
pip install bpy            # Blender 5.x como módulo de Python
python3 tools/blender/fia_build.py --scene lobby   --out fia-lobby.png
python3 tools/blender/fia_build.py --scene panel   --out fia-panel.png
python3 tools/blender/fia_build.py --scene boveda  --out fia-boveda.png
python3 tools/blender/fia_build.py --scene retrato --out fia-retrato.png
```

Opciones: `--res 1080x1920` (vertical, por defecto), `--samples 32`, `--blend archivo.blend` para guardar la escena y abrirla en Blender.

- `build_fia(expr, pose)`: expresiones `happy`, `wink`, `talk`, `closed`; poses `idle`, `cheek`, `wave`, `point`, `offer`.
- `screen-home.png` es la captura de la app que sale en el teléfono (datos ficticios). Se puede cambiar con la variable `FIA_SCREEN`.
- `font-bold.otf` es Inter Display Bold (licencia SIL Open Font License).
- En un servidor sin pantalla EEVEE necesita `libegl1 libegl-mesa0 libgl1-mesa-dri`.

## Versión 2 (estilo anime 3D tipo MMD)

`fia2.py` hace a Fia con proporciones reales, ojos pintados (textura de `face_tex.py`), cabello por mechones con brillo, sombras suaves y fondo desenfocado.

```
python3 tools/blender/face_tex.py tools/blender/tex      # genera las caras (feliz, guiño, ojos cerrados, bocas para hablar)
python3 tools/blender/fia2.py --shot selfie --expr closed --out fia.png
```

Tomas: `busto`, `selfie`, `panel`, `cuerpo`. Expresiones: `happy`, `wink`, `closed`, `neutral`, `talk_a`, `talk_o`, `talk_e`, `talk_smile`.
