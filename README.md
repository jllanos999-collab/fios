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

## Flujo de la beta

1. La persona envía su solicitud en `beta.html` → queda **pendiente** en Supabase.
2. El admin entra a `admin/` y la **aprueba**: se genera el ID `FND-XXXXXX` y un mensaje listo para WhatsApp o correo con el enlace del APK.
3. El tester instala el APK, escribe su ID y la app envía su uso al Worker → Supabase.
4. El APK de analíticas muestra las métricas; el botón *Analizar con Gemini* pide conclusiones al Worker, que verifica que quien pregunta es admin.

## Publicación automática (GitHub Actions)

- `apk.yml`: APK de testers → GitHub Releases (`FiOS-demo.apk`).
- `apk-admin.yml`: APK de analíticas → solo como *artifact* privado de la ejecución.
- `deploy-worker.yml`: publica `worker.js` en Cloudflare al cambiar en `main` (requiere los secretos `CLOUDFLARE_API_TOKEN` y `CLOUDFLARE_ACCOUNT_ID`).

## Actualizar la APK sin desinstalar

- **Firma fija:** todas las APK se firman con la misma llave (`.github/scripts/firma-apk.sh`). Android solo instala una APK encima de otra si la firma es igual; si no, obliga a desinstalar y se borran los datos.
- La llave está **cifrada** en `app/firma/apk-firma.enc` (se crea sola en la primera compilación de `main`). La frase que la abre es el secreto **`FIRMA_APK`** de GitHub (Settings → Secrets and variables → Actions). **No borres ni cambies ese secreto**: sin la misma frase no se pueden publicar actualizaciones. Si falta, la APK de `main` no se publica (a propósito).
- **Versión:** cada APK lleva su número (`APK_BUILD` en `index.html` y `versionCode` de Android = número de ejecución del workflow). En la web queda en 0.
- **Aviso en la app:** al abrir (máximo cada 6 h) la APK consulta GitHub Releases; si hay una `apk-N` más nueva, muestra un aviso **opcional** (*Descargar actualización* / *Ahora no*; “Ahora no” lo calla 3 días para esa versión). También en Configuración → Acerca de Fi.OS → *Buscar actualizaciones*.
- **Novedades del aviso:** salen de `app/novedades.md` (las líneas que empiezan con `- `). Actualízalo en cada versión.
- Solo las compilaciones de `main` se publican en Releases; las de otras ramas quedan como *artifact*.
- Los datos viven en el teléfono (`localStorage`): se conservan al actualizar encima y se **borran si se desinstala** la app.

## Inversiones 2.0

- `invest.js`: pantallas de Inversiones (`V='inv'`) con barra propia: Cuentas, Operar, Aprender, Rendimiento y Perfil. Pestaña activa en `IT`.
- Precios de las listas en `MDS.q` (guardados en `localStorage.fios_q`): cripto desde Binance; el resto desde `GET /market/quotes` del Worker (1 crédito de Twelve Data por activo, máximo 5 por minuto; los que faltan vuelven en `pend`).
- `invMigrate()` pasa las posiciones simuladas antiguas (`S.pos`) a `S.pt` con el mismo valor y costo; la copia original queda en `S.posOld`.
- La cuenta de inversiones (`S.inv`, `S.pt`) está siempre en USD (`um()`/`uM()`); el resto de Fi.OS, en `S.cur` (`m()`/`M()`). `invUsd()` convierte una sola vez las cuentas antiguas (`S.pt.usd`).
- Tasas de cambio: Worker `GET /market/fx` (currency-api, gratis, sin llave) → `S.tasa`. Si nunca se ha recibido una tasa real se usa una fija de referencia y la pantalla lo dice; `fxFix()` corrige el saldo al llegar la real.
- Ingresos: solo cuenta como salario lo marcado con `tx.inc=1` (o una nota que lo diga en registros antiguos). Ver `isSal`, `incGot`, `incLeft`.

## Trading en vivo (práctica)

- `trading.js`: **MarketDataService** (Binance público por REST + WebSocket con reconexión; Twelve Data vía el Worker), motor de **paper trading** (Mercado/Límite/Stop, SL/TP, PnL flotante, puesta al día con velas al volver) y la pantalla `V='trade'` (Inversiones → *Trading en vivo*).
- Pantalla completa (`tradeScr`/`tPaint` en `trading.js`): barra, gráfica, ticket (mercado/pendiente, monto/lotes, basado en riesgo, riesgo/beneficio) y vista horizontal. SL, TP y órdenes pendientes se arrastran en la gráfica (`drag`); en órdenes existentes el cambio se confirma antes de guardarse.
- Alarmas (`S.pt.al`): suenan con el precio en vivo y `alCatch()` revisa con velas reales lo ocurrido sin conexión. En la APK también suenan con la app cerrada: `app/nativo/` (JobScheduler de Android, cada 15 min aprox.; lo que no es cripto, cada 25-30) y el puente `alSync()`/`alDrain()`. En la web solo suenan con la app abierta. El trabajo `alarmas` de `apk.yml` lo prueba en un emulador (no corre en main).
- Rendimiento: `ptStats()`. Fia recibe `ptCtx()` y puede proponer la acción `pt` con SL y TP en %; `ptPrep()` pide el precio real, exige Stop Loss y limita el riesgo al 2% del capital. El usuario siempre autoriza con el código.
- Dibujos e indicadores: se pintan dentro de `chart.html` (canvas `#dr` y series). La app guarda los dibujos por activo en `S.pt.dr` (hora y precio, máximo 40) y los indicadores en `S.pt.ind`. La regla es temporal y no se guarda.
- Historial antiguo: `MDS.older()` pide tramos anteriores (Binance 4×1000 velas; Twelve Data hasta 5000 por crédito con `end`) cuando la gráfica avisa con `more`. Tope: 4 años o 40.000 velas.
- `chart.html`: **TradingChart** en un iframe con TradingView Lightweight Charts (`lib/lightweight-charts/`, Apache-2.0). Se controla con `postMessage`: `init`, `type`, `setData`, `update`, `lines` (entrada, SL, TP), `auto` y `status`; responde `ready`, `drag` (línea arrastrada), `tapLine` y `x`.
- Velas normalizadas: `{time, open, high, low, close}` (`time` en segundos UTC).
- Twelve Data: el Worker expone `GET /market/candles` y `GET /market/price` (solo fundadores aprobados), con caché y un freno de ~7 consultas por minuto (plan gratis: 8/min y 800/día). Sin el secreto `TWELVE_DATA_API_KEY` solo funciona cripto.
- La APK copia `trading.js`, `chart.html` y `lib/` (ver `apk.yml`).

## Secretos del Worker (Cloudflare → Settings → Variables and Secrets)

`GEMINI_API_KEY`, `GEMINI_API_KEY_PRO` (opcional), `GEMINI_API_KEY_ADMIN`, `TWELVE_DATA_API_KEY` (opcional, trading de divisas/acciones), `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `ALLOWED_ORIGIN` (`https://jllanos999-collab.github.io,https://localhost`).

Diagnóstico: `https://fios.manueljllanos999.workers.dev/models` muestra qué modelo real usa cada nombre y si Supabase está conectado.

## Versionado del acuerdo

Cada firma guarda la versión (`agree_v`) y la huella SHA-256 (`agree_hash`) del texto firmado. El texto exacto de cada versión está en `docs/acuerdos/`: la huella de ese archivo es la misma que guardó la firma, así se demuestra qué se firmó. Esos archivos no se cambian nunca.

Para cambiar el acuerdo: edita `CL` en `beta.html`, sube `AG_V` (p. ej. `BETA-NDA-2026-12-v3`), guarda el texto nuevo en `docs/acuerdos/<versión>.txt` (sin salto de línea al final) y pon la versión en `AG_OK` de `worker.js`. Quien ya firmó conserva la versión que firmó.

- **v2** (diciembre de 2026): dice quién hace Fi.OS, la meta, y que el incentivo se entrega cuando la app esté validada y financiada.

## iPhone (app web instalable)
Los fundadores con iPhone no usan APK: abren https://jllanos999-collab.github.io/fios/ en **Safari** → **Compartir** → **Agregar a pantalla de inicio**. La app les muestra esa guía sola al abrir el enlace. En el panel de admin, al aprobar, elige “iPhone” en *Tipo de teléfono* (se detecta solo si escribió “iPhone” en su modelo) y el mensaje lleva el enlace web en lugar del APK.
