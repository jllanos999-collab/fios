# Fi.OS · demo de simulación financiera

| Archivo | Qué es |
|---|---|
| `index.html` | La app completa (web + APK vía Capacitor). |
| `beta.html` | Registro web del Programa Fundadores Beta (acuerdo + firma). |
| `privacy.html` | Política de privacidad de la demo. |
| `worker.js` + `wrangler.jsonc` | Servidor intermedio en Cloudflare: Fia (Gemini) y API del programa beta (`/beta/*`). |
| `schema.sql` | Esquema de la base D1 `fios-beta`. |
| `app/` | Configuración de Capacitor e icono; `.github/workflows/apk.yml` compila el APK. |

## Puesta en marcha del programa beta

1. Crear la base D1: `npx wrangler d1 create fios-beta` y pegar su ID en `wrangler.jsonc` (`PEGA_AQUI_EL_ID`).
2. Crear las tablas: `npx wrangler d1 execute fios-beta --remote --file=schema.sql`.
3. Secretos del Worker: `GEMINI_API_KEY` (obligatorio), `GEMINI_API_KEY_PRO` (opcional), `ADMIN_KEY` (para `/beta/report?k=...`).
4. Variables: `ALLOWED_ORIGIN` con la URL de GitHub Pages **y** `https://localhost` (origen del APK), separadas por coma; `APK_URL` con el enlace de descarga; `MAX_FOUNDERS` y `BETA_OPEN` ya vienen en `wrangler.jsonc`.
5. Desplegar: `npx wrangler deploy`.

Reporte de validación: `https://<worker>/beta/report?k=<ADMIN_KEY>` (imprimible como PDF).

## Versionado del acuerdo

Si cambias el texto del acuerdo en `beta.html`, sube `AG_V` (p. ej. `BETA-NDA-2026-12-v2`) y añádelo a `AG_OK` en `worker.js`.
