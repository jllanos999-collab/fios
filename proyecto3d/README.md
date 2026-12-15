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
- Segundo escenario: la alcancía en corte con monedas que se escapan por "fugas".
- Más animaciones: sentado en el sofá, escribiendo en la laptop, gestos al explicar.
