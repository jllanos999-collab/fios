# Puesta en marcha (paso a paso)

Todo se hace desde el navegador (también desde el teléfono). **Las claves nunca se pegan en el chat ni en archivos**: van solo en *GitHub → Settings → Secrets and variables → Actions*.

## 1. Supabase (base de datos y acceso del dueño)
1. Crea un proyecto gratis en supabase.com (región **East US** es la más cercana a RD).
2. En **Project Settings → API** copia:
   - *Project URL* → variable `DESPACHO_SUPABASE_URL`
   - *anon public* → variable `DESPACHO_SUPABASE_ANON_KEY` (es pública por diseño)
   - *service_role* → **secreto** `DESPACHO_SUPABASE_SERVICE_KEY` (¡nunca en el panel ni en el APK!)
3. En **Project Settings → Database → Connection string (URI)** copia la cadena con tu contraseña → **secreto** `DESPACHO_DB_URL`.
   (Opcional: si no lo pones, pega `db/001_schema.sql` y luego `db/002_orquestador.sql` en el **SQL Editor** y dale Run.)

## 2. Cloudflare (servidor)
Los secretos `CLOUDFLARE_API_TOKEN` y `CLOUDFLARE_ACCOUNT_ID` del Fi.OS sirven si el token tiene permiso de **Workers Scripts: Edit**. Los Durable Objects que usa el despacho funcionan en el plan gratuito.

`GEMINI_API_KEY` ya está como secreto (es el mismo de la evaluación).

## 3. Publicar
**Actions → Despacho · publicar → Run workflow** (deja marcado “Aplicar db/001 y 002”). Al terminar, el panel queda en
`https://despacho.<tu-subdominio>.workers.dev`.

## 4. Crear tu usuario de dueño
1. Supabase → **Authentication → Users → Add user** → correo y contraseña (marca *Auto confirm*).
2. Copia el **UID** del usuario y en el **SQL Editor** ejecuta (con tus datos):
```sql
insert into admin_users(user_id, role, display_name, alert_wa_id)
values ('PEGA-AQUI-EL-UID', 'owner', 'Tu nombre', '1809XXXXXXX');
```
`alert_wa_id` es el WhatsApp donde te llegan las alarmas críticas (con el simulador, aparecen en ese “teléfono”). Para un operador de confianza usa `'operator'`: puede atender pedidos y alarmas pero **no** cambiar tarifa, tasa ni comisión.

## 5. Primer uso del panel
1. Entra con tu correo → **Ajustes**: tasa del día, tarifa por distancia (prueba con “Cotizar”) y comisión (60%).
2. **Catálogo**: crea los comercios **con latitud y longitud** (en Google Maps, mantén presionado el lugar y copia las coordenadas) y sus productos.
3. **Repartidores**: agrega a los muchachos con su WhatsApp y los rubros que aceptan.
4. **Activar alarma** (arriba): el navegador pide un toque para poder sonar.

## 6. Probar con el simulador
**Simulador** → elige un teléfono. Como repartidor toca “Disponible”; como cliente (agrega un número nuevo) escribe “Hola, quiero…”, manda el 📍 y di cómo pagas. Verás el resumen con botones, las ofertas a los repartidores, la carrera, el cobro y la liquidación. Todo queda en **Pedidos**, **Cuentas** y **Auditoría IA**.

## 7. APK del panel
Crea la variable `DESPACHO_API_URL` = la dirección del paso 3 y corre **Actions → Despacho · APK del panel**. El APK se descarga en *Artifacts* (`Despacho-Panel-apk`).

## 8. WhatsApp real (Meta) — fase 4
1. En Meta for Developers crea la app de WhatsApp Business y obtén el **Phone number ID** y un **token permanente**.
2. Secretos `DESPACHO_WA_TOKEN`, `DESPACHO_WA_VERIFY_TOKEN` (una frase que inventes), `DESPACHO_WA_APP_SECRET`; variables `DESPACHO_WA_PHONE_ID` y `DESPACHO_CANAL` = `whatsapp`. Publica otra vez.
3. En Meta, webhook: `https://despacho.<tu-subdominio>.workers.dev/webhook/whatsapp` con el mismo verify token; suscribe **messages**.
4. Pendiente para el piloto: plantillas aprobadas por Meta para escribir fuera de la ventana de 24 h (avisos al dueño y a repartidores que no han escrito hoy).

## Qué está probado y qué no
| Parte | Estado |
|---|---|
| Esquema, contabilidad, carrera de aceptaciones | Probado en Postgres real (CI) |
| Orquestador completo: pedido con herramientas, resumen, pago en US$ con vuelto en RD$, carrera, retiro, pago al comercio, cobro, asientos, NLU, audio, quejas, anti-alucinación, sin repartidor + rondas, cierre y liquidación | Probado de punta a punta con IA simulada (CI) |
| API del panel y permisos (dueño vs operador) | Probado (CI) |
| Prompts contra Gemini real con cascada de modelos | Evaluación 12/12 (CI con tu clave) |
| Panel y simulador | Revisado en navegador (escritorio y móvil) |
| Worker en Cloudflare + Supabase | Empaqueta bien y el adaptador está probado con respuestas simuladas; **la primera corrida real es el paso 3** |
| WhatsApp de Meta | Firma y lectura del webhook probadas; el envío real se prueba en la fase 4 |
| Fotos de tickets | Se guardan en el pedido; no se leen automáticamente (el monto se confirma con botones) |
