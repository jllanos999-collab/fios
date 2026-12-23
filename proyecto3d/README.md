# Proyecto 3D: canal de finanzas personales

Videos verticales (9:16) en 3D low-poly con tu personaje y escenarios propios, hechos 100 % con herramientas gratis (Blender 5.3 por código).

## Archivos

| Archivo | Qué es |
|---|---|
| `personaje.py` | Construye tu personaje low-poly (audífonos, chaqueta roja, guantes, pelo plateado) **con esqueleto** listo para animar |
| `personaje.blend` | El personaje ya construido, para abrirlo en Blender |
| `personaje_frente.png`, `personaje_tres_cuartos.png` | Renders de referencia del personaje |
| `diseno_lowpoly_referencia.png` | Tu diseño low-poly, que es la guía visual |
| `escenario_depa.py` / `.blend` | El depa: ventana con ciudad, sofá, escritorio con laptop, planta, lámpara, librero |
| `escena_cafe_animacion.py` | Escena de prueba: el personaje gira la cabeza, toma café y baja la taza (5 s) |

## Escenarios (`escenarios/`)

| Lugar | Ambiente | Ideal para |
|---|---|---|
| `colmado` | Barrio, día soleado | Gastos hormiga, compras diarias, negocio propio |
| `azotea` | Noche con luces y ciudad | Metas, reflexión, mentalidad |
| `banco` | Bóveda y mostrador | Ahorro, deudas, tarjetas, inversiones |
| `supermercado` | Pasillo con carteles NECESIDADES y DESEOS | Presupuesto, compras por impulso |
| `guagua` | Ventanas con la ciudad en movimiento (bucle de 6 s) | Paciencia, el camino, compararse con otros |
| `playa` | Atardecer | Libertad financiera, retiro, cierre del video |
| `barberia` | Espejos con luces y poste giratorio (bucle de 6 s) | Negocio propio, precios, ingresos extra |
| `oficina` | De día, con calendario de quincena y pizarra | Sueldo, día de pago, metas del mes, inflación del estilo de vida |

Cada `.blend` trae a Luo, tres cámaras (`CAM_luo`, `CAM_mesa`, `CAM_general`) y un punto `MESA`, donde van los objetos.

- `kit.py`: herramientas comunes (materiales, luces, poses de Luo, cámaras).
- `escenarios.py`: construye los lugares. `python escenarios.py playa` regenera `playa.blend`.
- `utileria.py`: mini Luo, fichas, monedas, casa, flecha y etiquetas para las tomas de mesa.
- `vista.py`: imágenes de prueba.

Regla para los videos: cambiar de lugar cada 8–15 s y abrir siempre con Luo en primer plano, nunca con una pared vacía.

## Videos largos (16:9)

`motor/` dibuja los videos largos mucho más rápido que Cycles (unos 0,3 s por cuadro de 1080p en vez de 5,5 s): la luz de cada lugar se calcula una sola vez y queda guardada.

- `motor/lugares.py`: escenarios horizontales: `estudio` (mesa de Luo), `datos` (escenario oscuro para gráficos en 3D), `calle`, `campus`, `guru` (la mansión de cartón), `taller`, `terreno`, `casino`, `sala` y `sala_bruno`.
- `motor/exporta.py`: `python exporta.py <lugar> <carpeta> 1536 56` calcula la luz de un lugar. También sirve para los escenarios verticales de la tabla.
- `motor/motor.py` y `motor/piezas.py`: el dibujante, los personajes (Luo, Bruno, Leo, gurú, Ana, papá, mamá…), los objetos y los textos.
- `video_verdades/`: el video «Todo lo que tienes que saber si quieres ser rico».
  - `guion.txt` → `voz.py` → `audio.py`: guion, narración y tiempos por palabra.
  - `direccion.py`, `tomas_1.py`, `tomas_2.py`, `tomas_3.py`: las 107 tomas, cada una atada a una palabra de la narración.
  - `valida.py` revisa todas las tomas en segundos; `hoja.py` saca una hoja de contactos.
  - `render.py` (se pueden lanzar varios a la vez), `eventos.py` + `sonido.py` + `mezcla.sh`, `subs.py` y `montar.sh`: video final.

## Esqueleto del personaje (huesos)

`hips` → `spine` → `chest` → `neck` → `head`
`chest` → `upperarm.L/R` → `forearm.L/R` → `hand.L/R`
`hips` → `thigh.L/R` → `shin.L/R` → `foot.L/R`

- Frente del personaje: eje **-Y**.
- `forearm` girando en **X negativo** sube la mano hacia adelante.
- `head` girando en **Y** voltea la cara a los lados.

## Flujo de cada video

1. **Guion**, con etiquetas de concepto en MAYÚSCULAS.
2. **Tu voz**: grabas y yo limpio el audio (ruido, ecualización, compresión).
3. **Escenas en Blender**: se reutilizan el personaje y los escenarios; solo cambian poses, cámara y utilería.
4. **Render** con Cycles en 1080×1920.
5. **Edición**: subtítulos palabra por palabra sincronizados con tu voz, etiquetas de colores y efectos de sonido.

## Pendiente

- Boca que se mueva con tu voz (lip sync).
- Más animaciones: sentado en el sofá, escribiendo en la laptop, gestos al explicar.
