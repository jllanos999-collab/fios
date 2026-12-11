# Guía: publicar la actualización de la beta

Haz los pasos en este orden. Primero preparas Cloudflare y GitHub; después pasas los cambios a `main` y todo se publica solo.

## Paso 1 · Crear el permiso para que GitHub publique el Worker

1. Entra a **dash.cloudflare.com** → icono de tu perfil (arriba a la derecha) → **My Profile** → **API Tokens** → **Create Token**.
2. Junto a **Edit Cloudflare Workers** pulsa **Use template**.
3. En **Account Resources** deja **Include** y elige tu cuenta. Lo demás déjalo como está.
4. Pulsa **Continue to summary** → **Create Token** → **Copy**. Guárdalo: Cloudflare solo lo muestra una vez. **No lo pegues en el chat.**
5. Copia también tu **Account ID**: en **Workers & Pages** aparece a la derecha (o en la barra de direcciones: `dash.cloudflare.com/ESTE-CODIGO/...`).

## Paso 2 · Guardar esos dos datos en GitHub

1. En GitHub abre el repositorio **fios** → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.
2. Crea `CLOUDFLARE_API_TOKEN` con el token del paso 1.
3. Crea `CLOUDFLARE_ACCOUNT_ID` con tu Account ID.

## Paso 3 · Revisar las variables del Worker en Cloudflare

En **Workers & Pages → fios → Settings → Variables and Secrets** deben existir:

| Nombre | Tipo | Valor |
|---|---|---|
| `GEMINI_API_KEY` | Secret | (ya existía) |
| `GEMINI_API_KEY_ADMIN` | Secret | tu clave de AI Studio para el panel |
| `SUPABASE_URL` | Secret | `https://bjjobvogxlnjurcvznpp.supabase.co` |
| `SUPABASE_SECRET_KEY` | Secret | tu `sb_secret_...` |
| `ALLOWED_ORIGIN` | Text o Secret | `https://jllanos999-collab.github.io,https://localhost` |

`ALLOWED_ORIGIN` va exactamente así: sin espacios, sin `/fios` y sin barra al final.

## Paso 4 · Pasar los cambios a `main`

Abre el *pull request* que te preparé y pulsa **Merge pull request** → **Confirm merge**.
Al hacerlo, GitHub Actions publica el Worker, actualiza la web y compila el APK de testers.

## Paso 5 · Comprobar el Worker

Abre en el navegador: `https://fios.manueljllanos999.workers.dev/models`

Debe mostrar `"supabase": true`, `"admin_key": true` y la lista de modelos de Fia con `"found": true`. Mándame una captura.

## Paso 6 · Prueba completa

1. Abre `https://jllanos999-collab.github.io/fios/beta.html` y envía una solicitud de prueba con tus datos.
2. Abre el panel admin: `https://jllanos999-collab.github.io/fios/admin/` → entra con el correo y la contraseña que creaste en Supabase (Parte C).
3. Aprueba tu solicitud: verás el ID `FND-…` y los botones para enviarlo por WhatsApp o correo.

## Paso 7 · Instalar el APK de analíticas (solo para ti)

1. GitHub → **Actions** → **Build APK (Admin Analytics)** → la última ejecución con ✓ verde.
2. Abajo, en **Artifacts**, pulsa **FiOS-Admin-apk**: se descarga un `.zip`.
3. En el teléfono abre **Mis archivos** → **Descargas** → toca el `.zip` → **Extraer** → toca `FiOS-Admin.apk` → **Instalar**.
4. Abre **Fi.OS Admin**, escribe tu contraseña de Supabase y pulsa **Analizar con Gemini**.
