# Video: se buscan fundadores

Video vertical (1080×1920, 0:58) para gente que todavía no conoce Fi.OS. Fia en 3D explica el Programa de
Fundadores Beta y termina pidiendo que escriban la palabra **FUNDADOR**.
**No salen el enlace de la app, el de la solicitud, ningún teléfono ni correo.**

## Escenas

| # | Empieza | En pantalla | Fia dice |
|---|---|---|---|
| 01 | 0:00 | Playa, monedas RD$, "Tu quincena" baja de RD$ 20,000 a 0 y la ola lo tapa todo | ¿La quincena se te va como una ola? |
| 02 | 0:03 | "OLA?" se convierte en "¡HOLA!" · Soy Fia, tu asistente en Fi.OS | ¡Hola! Soy Fia, tu asistente en Fi.OS. |
| 03 | 0:07 | Fia de pie sobre el mapa de RD con sus ciudades · Prueba de 14 a 21 días | Busco fundadores en toda República Dominicana: gente que pruebe la app antes que nadie. |
| 04 | 0:13 | **1** Envía tu solicitud · Llenas tus datos y firmas el acuerdo | Todo empieza con tu solicitud. |
| 05 | 0:16 | **2** Te llega tu ID y tu enlace · Revisamos cada solicitud, una por una | Cuando te aprobemos, te llega un mensaje con tu ID y el enlace de la app. |
| 06 | 0:21 | **3** Cumple tus misiones · 6 retos cortos la primera semana | En Misiones están tus retos de la semana. Tú pruebas, me dices qué falla y lo mejoramos juntos. |
| 07 | 0:28 | 1 año de Plan Pro, cuando lancemos la app · Tu tarjeta de Miembro Fundador | ¿Y qué ganas al terminar? Un año de Plan Pro cuando lancemos, y tu tarjeta de Miembro Fundador. |
| 08 | 0:35 | ¡Ojo! · No es una inversión · No pagas ni un chele · Cero claves del banco · Todo es de práctica | Y ojo: no es una inversión. No pagas ni un chele, ni te pido claves del banco. Recuerda que todo es de práctica: aquí no se mueve dinero real. |
| 09 | 0:46 | Busco gente que cumpla · ¿Eres tú? · FUNDADOR ✓✓ · Cupos limitados | No busco a mucha gente: busco gente que cumpla. ¿Eres tú? Escríbeme la palabra: fundador. |

## De dónde sale cada dato
- **14 a 21 días, solicitud, acuerdo, ID, misiones y premio:** de `beta.html` (acuerdo `BETA-NDA-2026-12-v1`, cláusula 8).
  Si cambia el acuerdo, hay que revisar este video.
- **El premio** lleva su aviso en pantalla: al completar la prueba y las misiones mínimas, y sujeto al lanzamiento del servicio.
- **Pantallas:** son las de la app y la solicitud, con datos inventados (Ana Pérez, FND-ABC234). El mensaje de aprobación
  es un ejemplo dibujado para el video. La quincena de RD$ 20,000 también es un ejemplo.
- **Mapa:** contorno de Natural Earth (dominio público). **Letra:** Barlow Condensed (licencia OFL, en `fuentes/`).
- **Música y efectos:** hechos en `musica.py`, sin derechos de nadie.

## Texto para publicarlo
Con el plan gratis de ElevenLabs hay que poner "elevenlabs.io" en el título o en el texto, y no se permite uso comercial
(por ejemplo, pagar para promocionar el video).

> Busco fundadores en toda RD para probar Fi.OS, una app para organizar tu dinero 🇩🇴
> La usas de 14 a 21 días, me dices qué falla y la mejoramos juntos.
> No es una inversión, no pagas nada y no te pido claves del banco: todo es con datos de práctica.
> ¿Te interesa? Escríbeme la palabra FUNDADOR. Cupos limitados.
> Voz: elevenlabs.io

## Respuesta para quien escriba FUNDADOR
> ¡Gracias por escribir! Antes de mandarte la solicitud, contéstame tres cosas:
> 1. ¿En qué provincia vives?
> 2. ¿Qué teléfono usas? (marca y modelo)
> 3. ¿Puedes usar la app unos minutos al día durante 14 días y decirme qué no se entiende?

A quien conteste se le manda la solicitud (`beta.html`). El enlace de la app solo se manda después de aprobar.

## Cómo se vuelve a hacer
Archivos en `tools/video/fundadores/`. Este video tiene su propia escena (`escena.html` y `escena.js`), sus pantallas
(`pantallas.mjs`) y su música (`musica.py`); la línea de tiempo, el render y el montaje son los de `tools/video/tutorial/`.

```
export FIOS_VIDEO=fundadores NODE_PATH=$(npm root -g)
cd tools/video
python3 actualizacion/voz.py --gasto                    # cuántas letras faltan; sin --gasto genera la voz
node fundadores/pantallas.mjs                           # captura las pantallas de la app
node tutorial/linea.mjs                                 # línea de tiempo
node tutorial/render.mjs --solo=03 --escala=1 --cada=10 # prueba rápida de una escena
node tutorial/render.mjs 0 630 & node tutorial/render.mjs 630 1224 --puerto=1 & node tutorial/render.mjs 1224 1728 --puerto=2 & wait
python3 tutorial/montar.py audio && python3 tutorial/montar.py video
```

Los cortes caen en el pulso de la música (100 por minuto = 0.6 s): si cambias la duración de una escena en `plan.mjs`,
usa múltiplos de 0.6 s y revisa los compases de `musica.py`.
