// Autenticación del panel. Producción: sesión de Supabase Auth (el dueño inicia sesión en el panel);
// el Worker valida el token con Supabase y exige que el usuario esté en admin_users.
const bearer = (req) => (req.headers.get('Authorization') ?? '').replace(/^Bearer\s+/i, '').trim();

export function crearAuthSupabase({ url, anonKey, db, fetchImpl = fetch }) {
  const base = new URL(/^https?:\/\//.test(url) ? url : 'https://' + url).origin;
  const cache = new Map();   // token → {admin, hasta}
  return async (req) => {
    const t = bearer(req);
    if (!t || t.length > 4096) return null;
    const c = cache.get(t);
    if (c && c.hasta > Date.now()) return c.admin;
    const r = await fetchImpl(base + '/auth/v1/user', { headers: { apikey: anonKey, Authorization: 'Bearer ' + t }, signal: AbortSignal.timeout(8000) });
    if (!r.ok) return null;
    const u = await r.json();
    const [a] = await db.select('admin_users', { where: { user_id: u.id }, limit: 1 });
    const admin = a ? { user_id: a.user_id, role: a.role, nombre: a.display_name } : null;
    if (cache.size > 200) cache.clear();
    cache.set(t, { admin, hasta: Date.now() + 60_000 });
    return admin;
  };
}

// Solo para el servidor local (127.0.0.1): un token fijo que representa al dueño de la semilla demo.
export function crearAuthDev({ token, user_id, role = 'owner' }) {
  return async (req) => {
    const t = bearer(req);
    if (!t || t.length !== token.length) return null;
    let d = 0;
    for (let i = 0; i < t.length; i++) d |= t.charCodeAt(i) ^ token.charCodeAt(i);
    return d === 0 ? { user_id, role, nombre: 'Dueño (local)' } : null;
  };
}
