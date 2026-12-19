// Misma interfaz que src/db/postgrest.js pero contra Postgres directo (pruebas y servidor local).
import pg from 'pg';

const ident = (s) => { if (!/^[a-z_][a-z0-9_]*$/.test(s)) throw new Error('identificador inválido: ' + s); return '"' + s + '"'; };

export function crearDbPg(config) {
  const pool = new pg.Pool(config);
  const infoFn = new Map();
  async function info(fn) {
    if (!infoFn.has(fn)) {
      const r = await pool.query('select proretset from pg_proc where proname = $1 limit 1', [fn]);
      if (!r.rows.length) throw new Error('función no existe: ' + fn);
      infoFn.set(fn, r.rows[0]);
    }
    return infoFn.get(fn);
  }
  function where(w = {}, vals) {
    const c = Object.entries(w).map(([k, v]) => {
      if (Array.isArray(v)) {
        const [op, x] = v;
        if (op === 'in') { vals.push(x.map(String)); return `${ident(k)}::text = any($${vals.length}::text[])`; }
        if (op === 'is') return `${ident(k)} is ${x === null ? 'null' : x ? 'true' : 'false'}`;
        const sym = { lt: '<', gt: '>', neq: '<>', lte: '<=', gte: '>=' }[op];
        vals.push(x); return `${ident(k)} ${sym} $${vals.length}`;
      }
      vals.push(v); return `${ident(k)} = $${vals.length}`;
    });
    return c.length ? ' where ' + c.join(' and ') : '';
  }
  // Arreglos: a columnas text[]/uuid[] van nativos; a jsonb van como JSON (igual que hace PostgREST)
  const tiposArreglo = new Map();
  async function columnasArreglo(tabla) {
    if (!tiposArreglo.has(tabla)) {
      const r = await pool.query(`select column_name from information_schema.columns where table_name = $1 and data_type = 'ARRAY'`, [tabla]);
      tiposArreglo.set(tabla, new Set(r.rows.map((x) => x.column_name)));
    }
    return tiposArreglo.get(tabla);
  }
  const norm = (v, nativo = false) => (v !== null && typeof v === 'object' && !(v instanceof Date) && !(nativo && Array.isArray(v)) ? JSON.stringify(v) : v);
  const fail = (e) => { throw new Error(e.message); };
  return {
    pool,
    async rpc(fn, args = {}) {
      const { proretset } = await info(fn);
      const keys = Object.keys(args);
      const sql = `select * from ${ident(fn)}(${keys.map((k, i) => `${ident(k)} => $${i + 1}`).join(', ')})`;
      const r = await pool.query(sql, keys.map((k) => norm(args[k]))).catch(fail);
      if (proretset) return r.rows;
      if (r.fields.length === 1 && r.fields[0].name === fn) return r.rows[0]?.[fn] ?? null;
      return r.rows[0] ?? null;
    },
    async select(tabla, { where: w, order, limit, columns = '*' } = {}) {
      const vals = [];
      let sql = `select ${columns === '*' ? '*' : columns.split(',').map((c) => ident(c.trim())).join(',')} from ${ident(tabla)}${where(w, vals)}`;
      if (order) sql += ' order by ' + order.split(',').map((o) => { const [c, d] = o.split('.'); return ident(c) + (d === 'desc' ? ' desc' : ' asc'); }).join(',');
      if (limit) sql += ' limit ' + Number(limit);
      return (await pool.query(sql, vals).catch(fail)).rows;
    },
    async insert(tabla, filas, { ignorarDuplicados } = {}) {
      const lista = Array.isArray(filas) ? filas : [filas];
      const arr = await columnasArreglo(tabla);
      const out = [];
      for (const f of lista) {
        const ks = Object.keys(f);
        const sql = `insert into ${ident(tabla)} (${ks.map(ident).join(',')}) values (${ks.map((_, i) => '$' + (i + 1)).join(',')})` +
          (ignorarDuplicados ? ' on conflict do nothing' : '') + ' returning *';
        out.push(...(await pool.query(sql, ks.map((k) => norm(f[k], arr.has(k)))).catch(fail)).rows);
      }
      return out;
    },
    async update(tabla, w, cambios) {
      const arr = await columnasArreglo(tabla);
      const ks = Object.keys(cambios), vals = ks.map((k) => norm(cambios[k], arr.has(k)));
      const sql = `update ${ident(tabla)} set ${ks.map((k, i) => `${ident(k)} = $${i + 1}`).join(', ')}${where(w, vals)} returning *`;
      return (await pool.query(sql, vals).catch(fail)).rows;
    },
    async borrar(tabla, w) {
      const vals = [];
      const wh = where(w, vals);
      if (!wh) throw new Error('borrar sin filtro');
      return (await pool.query(`delete from ${ident(tabla)}${wh} returning *`, vals).catch(fail)).rows;
    },
    // Igual que PostgREST con recursos embebidos: el pedido con sus partes (una "llamada")
    async pedidoCompleto(id) {
      const o = (await pool.query('select * from orders where id = $1', [id])).rows[0];
      if (!o) return null;
      o.items = (await pool.query('select * from order_items where order_id = $1 order by created_at asc', [id])).rows;
      const uno = async (t, v) => (v == null ? null : (await pool.query(`select * from ${t} where id = $1`, [v])).rows[0] ?? null);
      o.merchant = await uno('merchants', o.merchant_id); o.customer = await uno('customers', o.customer_id); o.rider = await uno('riders', o.rider_id);
      return o;
    },
    cerrar: () => pool.end(),
  };
}
