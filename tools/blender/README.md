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

## Versión 4 (base anime profesional + diseño de Fia)

`fia4.py` arma a Fia sobre una base anime hecha con VRoid y le pone todo su diseño:
pelo corto azul tipo bob, ojos azules, rubor, top negro sin mangas con cuello y ribetes
azules, corbata azul con "Fi", "Fi.OS" en el pecho, mangas sueltas acampanadas,
audífonos hexagonales con micrófono, pose de selfie con guiño y el fondo de la app.

```
python3 fia4.py --out fia4.png --res 1080x1080 --samples 64 --cam selfie
python3 fia4.py --out cara.png --cam cara          # primer plano de la cara
python3 fia4.py --out mano.png --cam b:J_Bip_L_Hand:1.2   # revisar un detalle (hueso)
```

Opciones: `--expr wink|happy|talk`, `--nopose` (pose en T), `--nobg`, `--blend archivo.blend`.

**Modelo base.** `VRM1_Constraint_Twist_Sample` de pixiv (repositorio three-vrm). Sus
metadatos VRM 1.0 permiten: uso para todos, uso comercial, modificar y redistribuir, sin
obligación de dar crédito (licencia VRM 1.0, https://vrm.dev/licenses/1.0/). El script lo
descarga solo la primera vez en `tools/blender/base/` (esa carpeta no se sube a git).
La base trae caras listas (guiño, sonrisa, vocales A/I/U/E/O), útiles para mover la boca
cuando haya voz.

**Pulido de cara y pelo (v4.2).** El pelo largo de la base se corta en un bob que cae recto
desde las sienes, con volumen a media altura y las puntas hacia dentro (ya no se abre a los
lados como coletas). Se agregan mechones de flequillo que tapan la frente, un degradado
(coronilla clara, puntas más oscuras) y la cabeza un poco más grande. En la cara: ojos más
grandes, pestañas más oscuras, nariz más pequeña, barbilla corta y guiño con sonrisa abierta.
La manga del brazo levantado es más corta, para que se vea el antebrazo.

**Mechones gruesos y traje (v4.3).** Encima del bob se pone una capa de mechones gruesos
hechos a mano por código (`hair_locks`): cada mechón es una tira curva, más gruesa al
centro, fina en la raíz y con punta afilada, siguiendo la forma de la cabeza. Hay dos capas
alrededor de la nuca y los lados, mechones que enmarcan las mejillas hasta la barbilla y un
flequillo del mismo estilo. Los audífonos quedan apoyados por encima del pelo.
En el traje: cuello de camisa con solapas en punta y borde azul, corbata lisa con nudo de
verdad, bordes de las sisas sin dientes, "Fi.OS" y las tres marcas más grandes, banda azul y
parche "Fi" más grande en las mangas, short con la misma tela que el top y ribete azul en
las piernas y la cintura.

**Referencia de cuerpo entero (v5).** Siguiendo la segunda imagen de referencia: sin short,
con falda negra plisada (pliegues marcados, banda azul abajo, línea azul más arriba, marcas
azules delante y una segunda capa debajo), medias negras hasta el muslo con banda azul y
logo "Fi", y botines negros con suela azul brillante, collar acolchado, cordones y placa
"Fi" en el tobillo. Los audífonos se rediseñaron: copa redonda en la oreja con aro azul,
módulo vertical al lado de la cabeza y bloque arriba, todos con "Fi". La vista `--cam cuerpo`
ahora es vertical (usar `--res 1080x1620`), con una pierna en pose y el piso con anillos de
luz.

**Muslos y pulido general (v6).** Muslos y caderas más gruesos como en la referencia: cada
pierna se ensancha alrededor de su hueso (sobre todo hacia fuera), la cintura y las manos no
cambian, y la ropa (falda, medias y botines) se adapta sola. Falda con más vuelo y pretina sin
brillo gris; bandas azules de las medias dentro de la misma malla (no se separan al doblar la
pierna); botines más altos y gruesos, con suela negra y franja azul brillante, cordones
cruzados y placa "Fi" delante. Pose de cuerpo entero con la rodilla derecha hacia dentro y el
pie hacia fuera, de puntillas. Pelo con más contraste entre mechones (sombras más marcadas),
ribete azul de las sisas pegado a la propia camiseta (sin ondas al levantar los brazos) y el
"Fi" del brazo extendido se lee de frente.

**Cuerpo, falda y traje a la medida (v7).** Pecho más grande como en la referencia: la piel y la
camiseta de la base crecen juntas, solo por delante y sin juntarse en el centro, y caen un poco
por su peso. La blusa queda entallada: acaba en la cintura y sigue con un faldón que baja sobre la
falda y termina en punta delante, con costuras azules que bajan por el lado del pecho hasta el
borde y tres botones bajo la corbata. La falda se rehizo: 22 pliegues anchos tipo cuchillo (panel
liso y doblez marcado), pegada a la cadera bajo el faldón y abierta en campana desde ahí (abajo
cae casi recta por el peso), un poco levantada donde empuja la rodilla, con la capa de abajo
siempre por dentro de los pliegues. Las marcas azules de la falda y del pecho son más grandes.

**Animación de prueba (fia_anim.py).** 30 segundos sin audio, vertical. Fia saluda con la mano,
explica con las palmas abiertas, se lleva la mano al pecho, señala arriba a la derecha, se queda
pensando con el dedo en la barbilla, se sorprende, celebra con los puños, vuelve a explicar, se
despide con la mano y termina guiñando el ojo con la V. Cada pose se pasa a la siguiente de forma
suave y encima va el movimiento "vivo": respiración, balanceo, cabeza que asiente al hablar,
parpadeos al azar, mirada que se mueve y boca que forma sílabas (A, I, U, E, O) en los tramos en
que habla. La cámara se acerca poco a poco y se mueve un poco a la derecha cuando ella señala.

```
FIA_BASE=base.glb python3 fia_anim.py --out cuadros --res 540x960 --samples 3 --fast --step 2
ffmpeg -framerate 12 -pattern_type glob -i 'cuadros/f*.png' -r 24 -c:v libx264 -pix_fmt yuv420p fia_anim.mp4
```

`--step 2` hace un cuadro de cada dos (12 por segundo, como en el anime) y el video sale a 24.
`--fast` apaga el trazado de rayos. `--frames 13,49,121` hace solo esos cuadros para revisar
poses, y `--start`/`--end` permiten hacer el trabajo por tandas. Los cuadros que ya existen se
saltan, así que se puede seguir donde se quedó.

Ojo con la memoria: cada cuadro deja unos 250 MB ocupados dentro de Blender (se ve en `RSS_MB`
de cada línea `FRAME`). Con 16 GB conviene un solo proceso a la vez y tandas de unos 12 cuadros
(por ejemplo `--start 1 --end 23 --step 2`, luego `--start 25 --end 47 --step 2`...), lanzando un
proceso nuevo por tanda. A 540x960 con 3 muestras cada cuadro tarda unos 20 segundos.

## Fia en tiempo real (fia_rt.py, vrm_pack.py, fia_poses.py)

Versión de Fia para la web y la app, con el mismo diseño que los renders pero ligera. El
resultado vive en `fia3d/` (ver `fia3d/README.md`).

1. `fia_rt.py` arma a Fia con fia4 en pose de reposo y la deja lista para tiempo real:
   - **Proporciones de la referencia de cuerpo entero:**
     - caderas y muslos más finos que en v7;
     - mangas separadas del hombro que pasan la muñeca y abren en campana grande;
     - "Fi.OS" del pecho más grande y con las letras separadas, para que no se lea "FLOS";
     - pinza "Fi" en el mechón del lado izquierdo de ella.
   - **Mallas limpias:** sin subdivisión y con menos polígonos en las piezas que no se notan (ribetes,
     cordones, luces). Los mechones finos van en una sola capa.
   - **Piezas separadas por lógica y pegadas al esqueleto con pesos** (nada rígido). Se juntan por
     material en 4 mallas: cuerpo, cara, pelo y ropa. Toda la ropa va en un solo material con atlas:
     una paleta de colores con su mapa de emisión aparte para neones y logos, y su mapa de sombra toon.
   - **Física nueva:**
     - falda: 12 cadenas de 3 huesos, que chocan con las piernas y la cadera;
     - mangas (y chaqueta de playa): sin huesos; el modelo lleva la rejilla de la tela en sus extras
       (`fiaCloth`) y el visor la mueve (`fia3d/src/drape.js`);
     - corbata: 3 huesos que chocan con el pecho.
   - **Busto firme y alto** (`BUST`): el volumen sube hacia el pecho superior y se proyecta un poco
     hacia delante y arriba. Crece hacia arriba, casi nada hacia abajo y sin caída por peso: el vértice
     pasa de 1.17 a 1.19 m y el pliegue inferior de 1.08 a 1.115 m. El "Fi.OS", las marcas y el "Fi"
     de la corbata siguen al pecho nuevo.
   - **Física del pecho** (`BUST_SPRING`): un resorte por lado, rígido, amortiguado y sin gravedad,
     con un cono de límite inclinado hacia arriba (baja como mucho 2°).
   - **Corbata** (`TIE_SPRING`): casi sin gravedad, con un cono de 18° por hueso. Se apoya en esferas
     que van en los huesos del pecho y no hereda su rebote.
   - Los huesos de giro de la base (antebrazos, brazos, hombros y muslos) conservan sus pesos.
   - Exporta `fia_rt.glb`, `fia_rt_springs.json` (huesos y colisionadores) y la textura de sombra del atlas.
2. `vrm_pack.py` lo convierte en VRM 1.0 sobre el esqueleto ORIGINAL de la base, así siguen
   funcionando sus restricciones de giro. Escribe los límites de los resortes como
   `VRMC_springBone_limit` (cono), que three-vrm aplica solo. Le pone materiales MToon:
   - piel cálida con sombra suave;
   - pelo con borde azul;
   - ropa con luz de borde azul eléctrico y emisión.

   Además agrega la física nueva y las caras propias de Fia (`fiaWink`, `think`, `concern`, `smileSoft`).
3. `fia_poses.py` pasa las poses de `fia_anim.py` (saludo, explicar, señalar, pensar, V…) a
   cuaterniones del humanoide VRM, en `fia3d/poses.json`.

**Detalles por archivo**

- `fia_hair.py`: el pelo por mechones con puntas en capas y flequillo de lado.
- `fia_look.py`: ojos, boca, color de piel, sombras suaves pintadas (flequillo y cuello), audífonos hexagonales y los logos (`fi_logo`: "Fi" con su
  punto celeste a la altura de la F).
- `fia_boots.py`: medias y botines del uniforme (puntera, empeine, cordones, correa, tobillera con placa
  Fi y suela azul). La punta sigue al hueso de los dedos, así la suela se dobla al caminar. El brillo
  pintado de los paneles son casillas con degradado en el atlas (`GRAD`, atributo `GL`).
- `fia_beach.py`: traje de playa (`--playa`): bañador deportivo de dos piezas, chaqueta transparente,
  muslera, coletero, tobillera y chanclas con los dedos del pie modelados.

```
FIA_BASE=base.glb python3 fia_rt.py --out rt/fia_rt.glb --blend rt/fia_rt.blend
python3 vrm_pack.py --base sample.vrm --rt rt/fia_rt.glb --out ../../fia3d/fia.vrm
FIA_BASE=base.glb python3 fia_rt.py --playa --out rt/fia-playa.glb
python3 vrm_pack.py --base sample.vrm --rt rt/fia-playa.glb --out ../../fia3d/fia-playa.vrm
FIA_BASE=base.glb python3 fia_poses.py --vrm ../../fia3d/fia.vrm --out ../../fia3d/poses.json
```

Resultado: uniforme de 96 mil triángulos (9.9 MB) y traje de playa de 87 mil (10.2 MB).
