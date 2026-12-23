# Puesta en marcha (paso a paso)

Todo se hace desde el navegador (también desde el teléfono). **Las claves nunca se pegan en el chat ni en archivos**: van solo en *GitHub → Settings → Secrets and variables → Actions*.

## 1. Supabase (base de datos y acceso del dueño)
✅ **Ya preparado** en el proyecto *Despacho* (`etjlxjtifsghdfhxznii`, us-east-2): esquema `001`, `002` y `003_endurecer` aplicados y verificados (33 tablas, todas con RLS; la clave pública no puede leer ni cambiar nada). La URL y la clave *anon* (públicas por diseño) ya están en `servidor/wrangler.jsonc`.

Solo falta **un secreto**: en Supabase → **Project Settings → API Keys → service_role** (o *secret key*) cópiala y guárdala en GitHub como **secreto** `DESPACHO_SUPABASE_SERVICE_KEY` (¡nunca en el panel, en el APK ni en el chat!). `DESPACHO_DB_URL` ya no hace falta.

## 2. Cloudflare (servidor)
Los secretos `CLOUDFLARE_API_TOKEN` y `CLOUDFLARE_ACCOUNT_ID` del Fi.OS sirven si el token tiene permiso de **Workers Scripts: Edit**. Los Durable Objects que usa el despacho funcionan en el plan gratuito.

`GEMINI_API_KEY` ya está como secreto (es el mismo de la evaluación).

## 3. Publicar
**Actions → Despacho · publicar → Run workflow** (deja **desmarcado** “Aplicar esquema”: ya está aplicado). Al terminar, el panel queda en
`https://despacho.<tu-subdominio>.workers.dev`.

## 4. Crear tu usuario de dueño
1. Supabase → **Authentication → Users → Add user** → correo y contraseña (marca *Auto confirm*).
2. Copia el **UID** del usuario y en el **SQL Editor** ejecuta (con tus datos):
```sql
insert into admin_users(user_id, role, display_name, alert_wa_id)
values ('PEGA-AQUI-EL-UID', 'owner', 'Tu nombre', '1809XXXXXXX');
```
`alert_wa_id` es el WhatsApp donde te llegan las alarmas críticas. Para un operador de confianza usa `'operator'`: puede atender pedidos y alarmas pero **no** cambiar tarifa, tasa ni comisión.

## 5. Primer uso del panel
1. Entra con tu correo → **Ajustes**: tasa del día, tarifa por distancia (prueba con “Cotizar”) y comisión (60%).
2. **Catálogo**: crea los comercios **con latitud y longitud** (en Google Maps, mantén presionado el lugar y copia las coordenadas) y sus productos.
3. **Repartidores**: agrega a los muchachos con su WhatsApp y los rubros que aceptan.
4. **Activar alarma** (arriba): el navegador pide un toque para poder sonar.
5. **Ajustes → Zona de reparto**: viene lista con *Higüey hasta La Otra Banda* (centro de Higüey, 8 km). Cambia el radio o las listas si hace falta y usa **Probar**.
6. **Socios**: agrega los comercios, cadenas, proveedores y mensajerías con los que trabajas y sus números de WhatsApp. Esos números no se atienden como clientes.

### Fuera de la zona y envíos por guagua
- Si un cliente está fuera (p.ej. Santo Domingo), el bot le explica que solo repartimos en la zona y te llega una **alarma** con lo que respondió, para que revises si respondió bien.
- Si es un **paquete o producto para enviar por guagua o mensajería**, el bot toma los datos (qué va, dónde se recoge, quién recibe y su teléfono, cómo paga) y te llega la alarma *aprobación de envío*. Abre el pedido → **Aprobar y poner costo** (lo que se cobra y a dónde lo lleva el repartidor) o **Rechazar** (el motivo le llega al cliente). Solo después de tu aprobación el cliente ve el resumen y confirma.

### Socios
Al escribir, un socio recibe su menú: **Pedido listo** (avisa al repartidor asignado), **Pedir repartidor** (te llega una alarma y le respondes desde el chat) y **Hablar con encargado**. También pueden escribir “P-1023 listo”. Todo lo demás te llega como aviso. El teléfono de un comercio del catálogo también se reconoce como socio.

## 6. Probar
Desde WhatsApp, con el número del negocio: un repartidor escribe y toca “Disponible”; otro teléfono escribe como cliente “Hola, quiero…”, manda el 📍 y dice cómo paga. Todo queda en **Pedidos**, **Finanzas** y **Auditoría IA**.

## 7. App de Android
- **El panel se actualiza solo.** La app solo es el marco: abre el panel publicado en `https://despacho.manueljllanos999.workers.dev`. Al publicar (subir el número de `despacho/PUBLICAR`), la app abierta carga la versión nueva en cuanto se toca una pestaña. La versión se ve al final de **Más**.
- **Instalador:** `https://etjlxjtifsghdfhxznii.supabase.co/storage/v1/object/public/app/Despacho.apk`. Solo se hace otro cuando cambia `despacho/apk` (ícono, permisos, arranque). El flujo **Despacho · APK del panel** lo firma, lo instala encima del anterior en un teléfono virtual, comprueba que abre y lo publica. La app instalada avisa y se actualiza encima, sin desinstalar.
- **La firma es siempre la misma.** La llave está en el almacén privado `firma` de Supabase (la crea el flujo la primera vez; nadie la ve ni está en el repositorio). `despacho/apk/huella.txt` es su huella pública: si no coincide, el flujo se detiene. **No borrar ese almacén:** sin esa llave habría que desinstalar la app en cada teléfono.

## 8. WhatsApp real (Meta) — fase 4
1. En Meta for Developers crea la app de WhatsApp Business y obtén el **Phone number ID** y un **token permanente**.
2. Secretos `DESPACHO_WA_TOKEN`, `DESPACHO_WA_VERIFY_TOKEN` (una frase que inventes), `DESPACHO_WA_APP_SECRET`; variables `DESPACHO_WA_PHONE_ID` y `DESPACHO_CANAL` = `whatsapp`. Publica otra vez.
3. En Meta, webhook: `https://despacho.<tu-subdominio>.workers.dev/webhook/whatsapp` con el mismo verify token; suscribe **messages**.
4. Pendiente para el piloto: plantillas aprobadas por Meta para escribir fuera de la ventana de 24 h (avisos al dueño y a repartidores que no han escrito hoy).

### Alarmas fuera de las 24 horas (plantilla)
WhatsApp solo deja mandar mensajes libres a quien escribió en las últimas 24 h. Para que las alarmas lleguen siempre, el sistema usa la plantilla **`alerta_encargado`** (definida en `despacho/whatsapp/plantillas.json`):
- Se crea en Meta con el flujo **"Despacho · plantillas de WhatsApp"** (se corre al cambiar `despacho/whatsapp/CREAR_PLANTILLAS`); el resumen del flujo dice si quedó `PENDING`, `APPROVED` o `REJECTED`.
- Con la ventana abierta la alarma va como mensaje normal (gratis); si no, va con la plantilla (Meta cobra unos centavos por mensaje de utilidad). Los botones "Ya se atendió" y "Respondo yo" funcionan igual en las dos.
- Encargados extra que reciben alarmas: panel → Ajustes → "Quién recibe las alarmas".

## Qué está probado y qué no
| Parte | Estado |
|---|---|
| Esquema, contabilidad, carrera de aceptaciones | Probado en Postgres real (CI) |
| Orquestador completo: pedido con herramientas, resumen, pago en US$ con vuelto en RD$, carrera, retiro, pago al comercio, cobro, asientos, NLU, audio, quejas, anti-alucinación, sin repartidor + rondas, cierre y liquidación | Probado de punta a punta con IA simulada (CI) |
| API del panel y permisos (dueño vs operador) | Probado (CI) |
| Prompts contra Gemini real con cascada de modelos | Evaluación 12/12 (CI con tu clave) |
| Zona de reparto, envíos fuera de zona con aprobación del dueño, socios | Probado de punta a punta y en la API (CI); 2 casos nuevos en la evaluación con Gemini |
| Panel | Revisado en navegador (escritorio y móvil) |
| App de Android | Cada instalador se prueba en un teléfono virtual: instalado encima del anterior y abriendo el panel |
| Worker en Cloudflare + Supabase | Empaqueta bien y el adaptador está probado con respuestas simuladas; **la primera corrida real es el paso 3** |
| WhatsApp de Meta | Firma y lectura del webhook probadas; el envío real se prueba en la fase 4 |
| Fotos de tickets | Se guardan en el pedido; no se leen automáticamente (el monto se confirma con botones) |
