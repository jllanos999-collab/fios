# Fi.OS · demo de simulación financiera

| Ruta | Qué es |
|---|---|
| `index.html` | La app (web + APK de testers vía Capacitor). |
| `beta.html` | Solicitud de acceso al Programa Fundadores Beta (acuerdo + firma). |
| `privacy.html` | Política de privacidad de la demo. |
| `admin/index.html` | Panel admin web: revisar solicitudes, aprobar, generar IDs y enviarlos. |
| `admin-apk/` | APK privado de analíticas (métricas de testers + análisis con Gemini). |
| `worker.js` + `wrangler.jsonc` | Servidor en Cloudflare: Fia (Gemini con respaldo de modelos), API de la beta y análisis del panel. |
| `supabase/schema.sql` | Base de datos en Supabase (tablas, seguridad y funciones). |
| `app/` | Configuración de Capacitor e icono del APK de testers. |
| `docs/` | Guías paso a paso (Supabase y publicación). |
| `despacho/` | **Proyecto nuevo:** plataforma de despacho multirubro por WhatsApp (arquitectura, SQL probado). Independiente de Fi.OS. |

## Flujo de la beta

1. La persona envía su solicitud en `beta.html` → queda **pendiente** en Supabase.
2. El admin entra a `admin/` y la **aprueba**: se genera el ID `FND-XXXXXX` y un mensaje listo para WhatsApp o correo con el enlace del APK.
3. El tester instala el APK, escribe su ID y la app envía su uso al Worker → Supabase.
4. El APK de analíticas muestra las métricas; el botón *Analizar con Gemini* pide conclusiones al Worker, que verifica que quien pregunta es admin.

## Publicación automática (GitHub Actions)

- `apk.yml`: APK de testers → GitHub Releases (`FiOS-demo.apk`).
- `apk-admin.yml`: APK de analíticas → solo como *artifact* privado de la ejecución.
- `deploy-worker.yml`: publica `worker.js` en Cloudflare al cambiar en `main` (requiere los secretos `CLOUDFLARE_API_TOKEN` y `CLOUDFLARE_ACCOUNT_ID`).

## Secretos del Worker (Cloudflare → Settings → Variables and Secrets)

`GEMINI_API_KEY`, `GEMINI_API_KEY_PRO` (opcional), `GEMINI_API_KEY_ADMIN`, `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `ALLOWED_ORIGIN` (`https://jllanos999-collab.github.io,https://localhost`).

Diagnóstico: `https://fios.manueljllanos999.workers.dev/models` muestra qué modelo real usa cada nombre y si Supabase está conectado.

## Versionado del acuerdo

Si cambias el texto del acuerdo en `beta.html`, sube `AG_V` (p. ej. `BETA-NDA-2026-12-v2`) y añádelo a `AG_OK` en `worker.js`.

## iPhone (app web instalable)
Los fundadores con iPhone no usan APK: abren https://jllanos999-collab.github.io/fios/ en **Safari** → **Compartir** → **Agregar a pantalla de inicio**. La app les muestra esa guía sola al abrir el enlace. En el panel de admin, al aprobar, elige “iPhone” en *Tipo de teléfono* (se detecta solo si escribió “iPhone” en su modelo) y el mensaje lleva el enlace web en lugar del APK.
