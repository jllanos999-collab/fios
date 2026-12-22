# Video: cómo actualizar Fi.OS y qué hay de nuevo

Video vertical (1080×1920, 3:45) con Fia en 3D y la voz de Jessica, para el canal público de WhatsApp.
**El enlace de la app no sale en el video**, ni el navegador ni la página de descarga.

## Escenas

| # | Empieza | Título (y aviso en pantalla) | Fia dice |
|---|---|---|---|
| 00 | 0:00 | Fi.OS se actualizó | ¡Hola! Soy Fia, tu asistente en Fi.OS. Hay muchas cosas nuevas, y hoy te enseño a actualizar la app y a usarlas. |
| 01 | 0:09 | Mira tu versión | Primero, mira tu versión. Ve a Más, luego Configuración y busca Acerca de. Si dice simulación, es una versión vieja. Si dice Buscar actualizaciones, es reciente. |
| 02 | 0:24 | Se desinstala una vez · «Al desinstalarla se borran tus datos» | Si es vieja, hay que desinstalarla una sola vez, y eso borra lo que anotaste. |
| 03 | 0:31 | Guarda tu ID | Antes, guarda tu ID de fundador: está en Más, Misiones. No lo compartas. |
| 04 | 0:40 | Exporta tus movimientos · «Opcional · la app no puede volver a cargarlos» | ¿Quieres un registro de tus movimientos? En Configuración, toca Exportar movimientos. Es solo para consultarlo. |
| 05 | 0:49 | Instala la nueva | Ahora desinstala la app y busca el mensaje que te enviamos por privado. En Android, abre el enlace, toca Descargar y luego Instalar. Si el teléfono te pregunta, permite instalar desde esa fuente. |
| 06 | 1:04 | Entra con tu ID | Al abrir Fi.OS, escribe tu ID de fundador. Marca las tres casillas y toca Continuar. Toca Registrarme y elige Cuenta Personal. |
| 07 | 1:17 | Actualiza sin borrar · «Tus datos se quedan» | ¿Tu versión es reciente? No borres nada. Cuando salga el aviso, toca Descargar actualización y luego Actualizar. Tus datos se quedan. |
| 08 | 1:30 | Se actualiza sola | ¿Tienes iPhone? No borres nada: cierra la app y ábrela otra vez desde su ícono. |
| 09 | 1:38 | Presupuesto 50/15/25/10 | Ahora, lo nuevo. Tu presupuesto se divide en cuatro: esenciales, fondo de emergencia, crecimiento y gustos. Y puedes cambiar los porcentajes. |
| 10 | 1:50 | Salario y extras | Tu salario y tus ingresos extra van separados. Y si cobras por quincena, registras solo esa parte. |
| 11 | 1:59 | Fecha límite | En las deudas a cuotas puedes poner la fecha límite de pago. |
| 12 | 2:05 | Háblale a Fia | Ahora puedes mandarme notas de voz. Reviso tu saldo antes de proponerte algo. Y no te preocupes: nunca muevo tu dinero sin tu permiso. |
| 13 | 2:19 | Misiones cortas | Las Misiones son más cortas: una acción cada una, con su botón. |
| 14 | 2:25 | Tu cuenta en dólares · «Dinero de práctica · tasa de ejemplo» | En Inversiones, tu cuenta ahora está en dólares. Deposita en tu moneda y mira cuántos dólares recibes antes de confirmar. |
| 15 | 2:36 | Precios reales · «Precios de ejemplo para este video» | En Operar hay precios reales de cripto, divisas, oro y acciones. Recuerda que todo es de práctica: aquí no se mueve dinero real. |
| 16 | 2:47 | La gráfica nueva · «Precios de ejemplo para este video» | La gráfica tiene pantalla completa, hasta cuatro años de historial, dibujos e indicadores. |
| 17 | 2:58 | Protege tu orden · «Precios de ejemplo para este video» | Abre órdenes con Stop Loss y Take Profit, y muévelos con el dedo. También puedo prepararte la orden: tú la autorizas. |
| 18 | 3:10 | Alarmas de precio · «Revisa cada 15 minutos aproximadamente» | Crea una alarma de precio y acepta las notificaciones. En Android te avisa aunque la app esté cerrada. |
| 19 | 3:20 | Mide y aprende | En Rendimiento ves cómo te fue, y en Aprender hay seis lecciones cortas. |
| 20 | 3:27 | Reporta un bug | Y si algo falla o no se entiende, toca Reportar un bug, cuéntanos qué pasó y envíalo. ¡Eso nos ayuda muchísimo! |
| 21 | 3:38 | Nos vemos en la app | ¡Eso es todo! Nos vemos dentro de la app. |

## Qué es real y qué es de ejemplo
- **Pantallas:** son de la app. La "versión vieja" es la de verdad, sacada del historial (antes de la firma fija).
- **Datos y precios:** inventados (Ana Pérez, FND-ABC234, montos, gráficas y tasa). El video lo avisa en Inversiones.
- **Respuestas de Fia en el chat:** escritas para el video.
- **Desinstalar, instalar, "Actualizar", pantalla de inicio y notificación:** dibujos, porque cambian según el teléfono.

## Texto para acompañar el video en WhatsApp
> Fi.OS se actualizó. En este video Fia te explica cómo actualizar y qué hay de nuevo.
> ⚠️ Si tienes la versión vieja, al desinstalarla se borran tus datos: guarda antes tu ID de fundador.
> Si eres fundador y no tienes el enlace, pídelo por privado.

## Cómo se vuelve a hacer
Archivos en `tools/video/actualizacion/` (guion, voz, plan y grabador); el resto se comparte con `tools/video/tutorial/`.

```
export FIOS_VIDEO=actualizacion NODE_PATH=$(npm root -g)
cd tools/video/actualizacion && python3 voz.py --gasto   # cuántas letras faltan; sin --gasto genera la voz
node grabar.mjs                                          # graba las pantallas
cd ../tutorial && node linea.mjs && node render.mjs      # se puede partir en tramos, ver README.md
python3 montar.py audio && python3 montar.py video
```

Con el plan gratis de ElevenLabs hay que dar crédito (sale al final) y no se permite uso comercial.
