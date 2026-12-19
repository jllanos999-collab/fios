// Acceso a Supabase por PostgREST con la clave de servicio (solo desde el Worker).
// Interfaz común (la misma implementa dev/pg-db.mjs para pruebas locales):
//   rpc(fn, args)                                   → resultado de la función
//   select(tabla, {where, order, limit, columns})   → filas
//   insert(tabla, fila|filas, {ignorarDuplicados})  → filas insertadas (ignorarDuplicados = 'col1,col2' de la restricción única)
//   update(tabla, where, cambios)                   → filas actualizadas
//   borrar(tabla, where)                            → filas borradas (exige filtro)
// where: {col: valor} | {col: ['in', [..]]} | {col: ['is', null]} | {col: ['lt'|'gt'|'neq'|'lte'|'gte', v]}

const enc = encodeURIComponent;
function filtros(where = {}) {
  return Object.entries(where).map(([k, v]) => {
    if (Array.isArray(v)) {
      const [op, x] = v;
      if (op === 'in') return `${enc(k)}=in.(${x.map((y) => enc(String(y))).join(',')})`;
      if (op === 'is') return `${enc(k)}=is.${x === null ? 'null' : x}`;
      return `${enc(k)}=${op}.${enc(String(x))}`;
    }
    return `${enc(k)}=eq.${enc(String(v))}`;
  });
}

export function crearDbPostgrest({ url, key, fetchImpl = fetch }) {
  const base = new URL(/^https?:\/\//.test(url) ? url : 'https://' + url).origin + '/rest/v1/';
  async function pedir(path, { method = 'GET', body, prefer } = {}) {
    const h = { apikey: key, Authorization: 'Bearer ' + key, 'Content-Type': 'application/json' };
    if (prefer) h.Prefer = prefer;
    const r = await fetchImpl(base + path, { method, headers: h, body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(15000) });
    const t = await r.text();
    if (!r.ok) {
      let msg = t;
      try { msg = JSON.parse(t).message || t; } catch { /* texto plano */ }
      throw new Error(msg);
    }
    return t ? JSON.parse(t) : null;
  }
  return {
    rpc: (fn, args = {}) => pedir('rpc/' + fn, { method: 'POST', body: args }),
    select: (tabla, { where, order, limit, columns = '*' } = {}) => {
      const q = [`select=${enc(columns)}`, ...filtros(where)];
      if (order) q.push('order=' + enc(order));
      if (limit) q.push('limit=' + limit);
      return pedir(`${tabla}?${q.join('&')}`);
    },
    // Pedido con sus partes en UNA llamada (en vez de 4–5): los nombres de las claves foráneas evitan ambigüedades
    pedidoCompleto: async (id) => {
      const sel = '*,items:order_items!order_items_order_id_fkey(*),merchant:merchants!orders_merchant_id_fkey(*),' +
        'customer:customers!orders_customer_id_fkey(*),rider:riders!orders_rider_id_fkey(*)';
      const [o] = await pedir(`orders?select=${enc(sel)}&id=eq.${enc(String(id))}&items.order=created_at.asc&limit=1`);
      return o ?? null;
    },
    // PostgREST solo ignora duplicados de la restricción que se nombra en on_conflict (si no, usa la clave primaria)
    insert: (tabla, filas, { ignorarDuplicados } = {}) => pedir(tabla + (typeof ignorarDuplicados === 'string' ? '?on_conflict=' + enc(ignorarDuplicados) : ''),
      { method: 'POST', body: filas, prefer: 'return=representation' + (ignorarDuplicados ? ',resolution=ignore-duplicates' : '') }),
    update: (tabla, where, cambios) => pedir(`${tabla}?${filtros(where).join('&')}`, { method: 'PATCH', body: cambios,
      prefer: 'return=representation' }),
    borrar: (tabla, where) => {
      const f = filtros(where);
      if (!f.length) throw new Error('borrar sin filtro');
      return pedir(`${tabla}?${f.join('&')}`, { method: 'DELETE', prefer: 'return=representation' });
    },
  };
}
