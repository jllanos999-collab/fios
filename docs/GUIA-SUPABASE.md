# Guía: configurar Supabase para la beta de Fi.OS

Tiempo estimado: 20–30 minutos. No necesitas instalar nada: todo se hace en el navegador.

> **Regla de oro:** hay dos datos que **nunca** debes pegar en un chat, correo ni en GitHub:
> la **contraseña de la base de datos** y la **clave secreta** (`sb_secret_...`).
> Solo van en tu gestor de contraseñas y en Cloudflare.

---

## Parte A · Crear la cuenta y el proyecto

1. Entra a **supabase.com** y pulsa **Start your project**.
2. Elige **Continue with GitHub** (usa la misma cuenta de GitHub del proyecto) o regístrate con correo.
3. Si te pide crear una **organización**: nombre `Fi.OS`, tipo **Personal**, plan **Free ($0)**. Pulsa **Create organization**.
4. En **Create a new project** completa:
   - **Project name:** `fios-beta`
   - **Database password:** pulsa **Generate a password** y **guárdala en tu gestor de contraseñas** (no la volverás a ver).
   - **Region:** **East US (North Virginia)**, la más cercana a República Dominicana.
   - Si ves la opción **Enable Data API**, déjala **activada**.
5. Pulsa **Create new project** y espera 1–2 minutos hasta que desaparezca el aviso de “Setting up project”.

## Parte B · Crear las tablas (copiar y pegar)

1. En el menú de la izquierda abre **SQL Editor** (icono `>_`).
2. Pulsa **+ New query** (o “New SQL snippet”).
3. Abre el archivo `supabase/schema.sql` del repositorio en GitHub, pulsa el botón **Copy raw file** (icono de dos hojas, arriba a la derecha del archivo) y pégalo completo en el editor.
4. Pulsa **Run** (o `Ctrl + Enter`).
   - Si aparece un aviso de “destructive operation” o “queries with destructive operations”, pulsa **Run this query**. Es normal: el archivo borra y vuelve a crear las reglas de seguridad para poder ejecutarse más de una vez.
5. Debe decir **Success. No rows returned**.
6. Comprueba: en **Table Editor** (menú izquierdo) deben aparecer 6 tablas: `admins`, `config`, `encuestas`, `eventos`, `reportes`, `solicitudes`. Cada una con la etiqueta de seguridad (RLS) **activada**.

## Parte C · Crear tu usuario administrador

1. Menú izquierdo → **Authentication** → **Users** → botón **Add user** → **Create new user**.
2. **Email:** `financer.fios@gmail.com` · **Password:** una contraseña fuerte (guárdala).
   Marca **Auto Confirm User**. Pulsa **Create user**.
3. Vuelve a **SQL Editor** → **+ New query**, pega esta línea y pulsa **Run**:

   ```sql
   insert into public.admins (email) values ('financer.fios@gmail.com');
   ```

   Debe decir **Success**. Esto le da permiso de administrador a ese correo y a ningún otro.
4. Cierra la puerta a desconocidos: **Authentication** → **Sign In / Providers** (en algunas versiones: **Settings**) →
   desactiva **Allow new users to sign up** → **Save**.
   Así nadie más puede crearse una cuenta en tu proyecto.

## Parte D · Copiar las claves del proyecto

1. Menú izquierdo → **Project Settings** (engranaje) → **API Keys**.
2. Anota estos tres datos:

   | Dato | Cómo se ve | ¿Es secreto? |
   |---|---|---|
   | **Project URL** (en **Data API** o arriba en **API Keys**) | `https://abcdxyz.supabase.co` | No |
   | **Publishable key** | empieza por `sb_publishable_...` | No (está hecha para ir en la web) |
   | **Secret key** (pulsa el ojo o **Reveal**; si no hay ninguna, **+ New secret key**, nombre `worker`) | empieza por `sb_secret_...` | **SÍ, muy secreta** |

   Si tu panel muestra las claves “legacy”: la **anon** equivale a la publishable y la **service_role** a la secreta.

## Parte E · Guardar la clave secreta en Cloudflare (no en GitHub)

1. Entra a **dash.cloudflare.com** → **Workers & Pages** → abre el Worker **fios**.
2. **Settings** → **Variables and Secrets** → **+ Add**.
3. Crea estos dos, ambos con **Type: Secret**:
   - Nombre `SUPABASE_URL` → valor: tu Project URL.
   - Nombre `SUPABASE_SECRET_KEY` → valor: tu clave `sb_secret_...`.
4. Pulsa **Deploy** (o **Save and deploy**).
5. En la misma pantalla revisa que **ALLOWED_ORIGIN** contenga tu web de GitHub Pages **y** `https://localhost` (separados por coma).

> No borres nada de la base D1 todavía. El Worker actual la sigue usando hasta que publiquemos el código nuevo.

## Parte F · Clave de Gemini para el panel de analíticas

1. Entra a **aistudio.google.com** con tu cuenta de Google → **Get API key** → **Create API key**.
2. Guárdala en Cloudflare igual que en la Parte E: **Type: Secret**, nombre `GEMINI_API_KEY_ADMIN`.
   Usar una clave separada evita que los análisis del panel gasten el cupo gratuito de Fia para los testers.

¿Por qué en Cloudflare y no dentro del APK de admin? Cualquiera que obtenga un APK puede extraer las claves que lleva dentro. En el Worker la clave nunca sale del servidor, y el Worker solo la usa si quien pregunta inició sesión como administrador en Supabase.

## Parte G · Qué enviarme para seguir con el código

- Tu **Project URL** y tu **publishable key** (pueden ir en el chat; son públicas por diseño).
- Cómo publicas el Worker: ¿pegas el código en el editor de Cloudflare o usas `wrangler deploy`?
- Si ya hay registros reales en la base D1 actual (para migrarlos) o si podemos empezar de cero.

## Bueno saber (plan gratuito)

- Supabase **pausa** los proyectos gratuitos tras **7 días sin actividad**. Mientras los testers usen la app no pasará;
  si ocurre, entra a supabase.com y pulsa **Restore project** (los datos no se pierden).
- Límite gratuito: 500 MB de base de datos, de sobra para 30 testers.
