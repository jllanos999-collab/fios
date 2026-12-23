# Fia 3D en tiempo real (Three.js + VRM)

Fia como personaje 3D que se mueve, habla y cambia de cara en el navegador, pensado para celulares.
Página de prueba: `fia3d/index.html` (en GitHub Pages: `/fios/fia3d/`).

## Qué hay en la carpeta

| Archivo | Para qué |
|---|---|
| `fia.vrm` | Fia con el uniforme (VRM 1.0): mallas, esqueleto, física, expresiones y materiales toon. |
| `fia-playa.vrm` | Fia con el traje de playa. Mismo esqueleto y mismas caras; se descarga solo al ponérselo. |
| `poses.json` | Las poses de los gestos, sacadas de la animación de Blender (`tools/blender/fia_poses.py`). |
| `fia3d-lib.js` | El componente ya empaquetado (three.js + three-vrm + `src/`). Es lo que importa la app. |
| `fia3d.js` | La página de prueba (ropa y fondo, gestos, caras, poses, movimiento, vista y "Decir"). |
| `src/` | Código fuente del componente (ver abajo). |
| `build.mjs`, `package.json` | Cómo se vuelven a generar `fia3d-lib.js` y `fia3d.js`. |

## Cómo está hecho (módulos de `src/`)

- **`stage.js` · escenario.** Render WebGL, cámara que encuadra sola a Fia en el espacio que dejan
  libre los botones (cuerpo entero o medio cuerpo, `setShot('full'|'bust')`, `setInsets({top,bottom})`),
  luces (principal, relleno y contraluz azul), fondo Fi.OS (logo, menú, burbuja, anillos y polvo de luz),
  bloom suave y un control automático de calidad: si el teléfono no llega a 60 FPS baja la resolución
  interna y, en último caso, apaga el bloom. La cámara sigue a Fia cuando camina o corre y nunca baja de
  la altura que marca la ropa (`minCamY`: 0.80 m con falda, 0.40 m con el traje de playa).
- **`beach.js` · playa.** Segundo escenario: mar con olas y espuma, arena con sombras de palmera, nubes,
  kiosco Fi.OS, tabla de surf, sombrilla, tumbona y pelota. Se dibuja todo por código, sin imágenes que
  descargar, y solo se crea al abrirlo. Fia rodea los objetos al caminar y su sombra cae en la arena.
- **`materials.js` · acabado.** Sobre los materiales MToon (toon de VRM):
  - Brillo anisotrópico del pelo (Kajiya-Kay): una banda de luz que corre a lo largo de los mechones.
  - Luz de borde azul eléctrico en todo el cuerpo, que se puede subir o bajar con `fia.look = { rim }`.
  - Emisión aparte para los neones y logos, con su propio mapa en el atlas de la ropa (`fia.look = { neon }`).
  - Antes de sumar la emisión, todo lo demás se limita a 1.0, así el bloom solo hace brillar neones y
    logos, no el pelo ni la piel.
  - Piel con sombra cálida y suave (falso SSS) desde el material.
- **`animator.js` · controlador de animación.**
  - Gestos como secuencias de poses con transiciones suaves.
  - Encima va una capa "viva": respiración, balanceo, cabeza que asiente al hablar, parpadeo al azar
    y mirada que sigue a la cámara con pequeños saltos de ojos.
  - Expresiones con fundido; cada gesto trae su cara si no se pide otra.
- **`lipsync.js` · boca.** Sin audio, la boca sigue las vocales del texto (A, I, U, E, O). Con audio
  (por ejemplo la voz de ElevenLabs), la boca sigue el volumen y el timbre de la voz en vivo. Con los
  tiempos por letra de ElevenLabs (`with-timestamps`), cada vocal cae en su milisegundo (`sayAligned`).
- **`cloth.js` · falda.** Un tubo de partículas cosidas entre sí que cae por gravedad, se pliega y choca
  con el cuerpo, el asiento y el suelo. Los huesos `J_Sec_Skirt*` siguen a esas partículas (`CLOTH`).
- **`drape.js` · mangas y chaqueta.** Rejillas finas de partículas que cuelgan por su peso: al señalar, la
  tela cae por debajo del brazo. La malla las sigue con curvas suaves (B-spline) que calcula la tarjeta
  gráfica, sin huesos. Los ajustes están en `DRAPE`.
  Cada punto de la manga recuerda de qué lado del brazo está, para que un gesto rápido no la atraviese; si aun así
  pasa, `pierced()` lo detecta y la tela vuelve a rodear el brazo en unas décimas de segundo.
- **`body.js` · piernas y movimiento.** Cinemática inversa: cada pie se queda clavado en el suelo mientras
  apoya. Posturas (`STANCES`), ciclo de caminar y correr (`GAIT`), girar, saltar, dar una vuelta y pasitos.
- **`avatar.js` · API pública** (`createFia`, `FiaAvatar`) y cambio de ropa (`OUTFITS`): conserva la pose, el
  gesto y la voz.
- La física secundaria (busto, corbata, mechones) y los huesos de giro (antebrazos, brazos,
  hombros, muslos) vienen dentro del VRM y los mueve three-vrm (`VRMC_springBone`, `VRMC_node_constraint`).

## Usarlo dentro de la app

```html
<canvas id="fia" style="width:100%;height:60vh"></canvas>
<script type="module">
  import { createFia } from './fia3d/fia3d-lib.js';
  const fia = await createFia(document.getElementById('fia'), { stage: { background: false } });
  // respuesta del worker de Fia: { reply, expression }
  fia.react({ reply: '¡Listo! Ya guardé tu gasto.', expression: 'happy' });
</script>
```

| Llamada | Qué hace |
|---|---|
| `fia.react({reply, expression})` | Cara + gesto que combina + boca hablando el texto. |
| `fia.setOutfit(ropa)` | `uniform` o `beach`. La primera vez descarga ese modelo. |
| `fia.setScene(fondo)` | `studio` o `beach`. |
| `fia.focus(plano)` | Plano rápido: `face`, `bust`, `legs`, `shoes`. Sin nombre vuelve al cuerpo entero. |
| `fia.play(gesto, {hold})` | `wave`, `explain`, `point`, `think`, `surprise`, `cheer`, `heart`, `peace`, `summer` (la V junto a la cara), `selfie`, `present` (mano abierta hacia la derecha de la pantalla) y `pointSide` (señala de lado). `hold`: segundos que mantiene la pose final. Devuelve una promesa que termina con el gesto. |
| `fia.stance(postura)` | `base`, `relax`, `relaxR`, `crossed`, `tiptoe`, `kickback`, `lean`, `crouch`, `sit`. |
| `fia.move({x, z, run, inPlace, strafe})` | Camina hacia esa dirección (`z: 1` = hacia la cámara, `x: 1` = derecha de la pantalla). `run`: corre. `inPlace`: sin avanzar. `strafe`: sin girar el cuerpo. Se para sola en el borde del escenario. |
| `fia.stop()` · `fia.home()` | Se detiene · vuelve caminando al centro. |
| `fia.turnTo(grados)` · `fia.spin(vueltas)` | Gira hasta un ángulo (0 = de frente, 180 = de espaldas) · da vueltas. |
| `fia.jump()` · `fia.dance(tiempos)` | Salta · pasitos de baile. |
| `fia.stage.enableOrbit(centro)` | Un dedo gira la cámara, dos dedos acercan y desplazan. `viewFrom(grados)` y `resetCamera()` la colocan. |
| `fia.setExpression(cara)` | `neutral`, `happy`, `wink`, `think`, `concern`, `surprise` (las mismas que manda `worker.js`). |
| `fia.say(texto)` | Mueve la boca sin audio. |
| `fia.attachAudio(audio)` | Mueve la boca con un `<audio>` que está sonando. |
| `fia.sayAligned(alignment, {delay})` | Mueve la boca con los tiempos por letra de ElevenLabs (`characters`, `character_start_times_seconds`, `character_end_times_seconds`). |
| `fia.stage.setShot('bust')` | Plano de medio cuerpo (por ejemplo en la pantalla del chat). |
| `fia.look = { neon, rim, hairSpec }` | Ajuste del acabado en vivo. |
| `fia.stats()` | FPS, draw calls, triángulos, resolución y si el bloom está activo. |

**Video cuadro a cuadro.** `createFia(canvas, { manual: true })` no arranca su propio bucle: cada
`fia.step(1 / 30)` avanza exactamente un cuadro y lo dibuja (`{ draw: false }` solo avanza).
`fia.stage.setCamera(pos, target, fov)` fija la cámara. `THREE` (exportado por la librería) trae las
clases básicas de three.js para añadir objetos a la escena sin cargar otra copia. Así se hizo el
video tutorial (`tools/video/tutorial/`).

Parámetros de la página de prueba: `?demo` (guion automático), `?fijo` (sin ajuste automático de
calidad), `?plano=busto`, `?ropa=playa` (empieza en la playa).

`createFia(canvas, { outfit: 'beach', scene: 'beach' })` empieza con esa ropa y ese fondo, y
`models: { uniform, beach }` permite cargar los modelos desde otras direcciones.

## Números del modelo

- Uniforme: 96 mil triángulos, 4 mallas, 11 materiales, 10 MB. Playa: 87 mil triángulos, 5 mallas,
  12 materiales (uno transparente para la chaqueta), 10.2 MB. La ropa va en un solo material con atlas.
- 37 draw calls en el estudio y 36 en la playa, contando fondo y bloom.
- Movimiento y tela: entre 1.1 y 1.8 ms de cálculo por cuadro en un computador (sin medir en un teléfono real).
- Esqueleto humanoide completo:
  - 5 dedos por mano.
  - Huesos de giro en antebrazos, brazos, hombros y muslos.
  - Huesos de física: 12 cadenas de falda, la corbata y los mechones del pelo.
  - Pecho: un resorte firme por lado (rigidez 0.8, amortiguación 0.6, sin gravedad), con un cono
    de límite de 5° inclinado 3° hacia arriba (`VRMC_springBone_limit`): rebota corto con los gestos,
    nunca baja más de 2° y en reposo queda donde se modeló.
  - Corbata: casi sin gravedad (0.02), con un cono de 18° por hueso y esferas en los huesos del
    pecho, así descansa plana sobre el contorno sin hundirse.
  - 20 colisionadores: piernas, cadera, brazos y pecho.
- Expresiones: las de VRM (felicidad, sorpresa, enojo, tristeza, parpadeo, vocales A-I-U-E-O,
  mirada) y las propias de Fia: `fiaWink` (guiño asimétrico con sonrisa abierta), `think`, `concern`
  y `smileSoft`.

## Volver a generar

```
# 1) modelo (Blender 5 como módulo de Python, ver tools/blender/README.md)
FIA_BASE=base.glb python3 tools/blender/fia_rt.py --out rt/fia_rt.glb
python3 tools/blender/vrm_pack.py --base sample.vrm --rt rt/fia_rt.glb --out fia3d/fia.vrm
FIA_BASE=base.glb python3 tools/blender/fia_rt.py --playa --out rt/fia-playa.glb
python3 tools/blender/vrm_pack.py --base sample.vrm --rt rt/fia-playa.glb --out fia3d/fia-playa.vrm
FIA_BASE=base.glb python3 tools/blender/fia_poses.py --vrm fia3d/fia.vrm --out fia3d/poses.json
# 2) código
cd fia3d && npm install && npm run build
```
