// El adaptador de Supabase (PostgREST) arma bien las URLs, cabeceras y la idempotencia.
import test from 'node:test';
import assert from 'node:assert/strict';
import { crearDbPostgrest } from '../src/db/postgrest.js';

function falso(respuesta = []) {
  const llamadas = [];
  const fetchImpl = async (url, init) => { llamadas.push({ url: String(url), ...init }); return new Response(JSON.stringify(respuesta), { status: 200 }); };
  return { llamadas, db: crearDbPostgrest({ url: 'https://abc.supabase.co', key: 'k', fetchImpl }) };
}

test('select con filtros, orden y límite', async () => {
  const { llamadas, db } = falso();
  await db.select('orders', { where: { status: ['in', ['assigned', 'at_pickup']], rider_id: 'r1', expires_at: ['lte', '2026-01-01T00:00:00Z'] }, order: 'created_at.desc', limit: 5 });
  const u = new URL(llamadas[0].url);
  assert.equal(u.pathname, '/rest/v1/orders');
  assert.equal(u.searchParams.get('status'), 'in.(assigned,at_pickup)');
  assert.equal(u.searchParams.get('rider_id'), 'eq.r1');
  assert.equal(u.searchParams.get('expires_at'), 'lte.2026-01-01T00:00:00Z');
  assert.equal(u.searchParams.get('order'), 'created_at.desc');
  assert.equal(llamadas[0].headers.Authorization, 'Bearer k');
});

test('insert idempotente nombra la restricción única (on_conflict)', async () => {
  const { llamadas, db } = falso();
  await db.insert('webhook_events', { source: 'whatsapp', external_id: 'wamid.1', kind: 'message', payload: {} }, { ignorarDuplicados: 'source,external_id,kind' });
  const u = new URL(llamadas[0].url);
  assert.equal(u.searchParams.get('on_conflict'), 'source,external_id,kind');
  assert.match(llamadas[0].headers.Prefer, /resolution=ignore-duplicates/);
});

test('rpc y borrar exige filtro', async () => {
  const { llamadas, db } = falso({ ok: true });
  assert.deepEqual(await db.rpc('fn_dashboard'), { ok: true });
  assert.equal(new URL(llamadas[0].url).pathname, '/rest/v1/rpc/fn_dashboard');
  assert.throws(() => db.borrar('order_items', {}), /sin filtro/);
});

test('errores de Postgres llegan con su código legible', async () => {
  const db = crearDbPostgrest({ url: 'abc.supabase.co', key: 'k',
    fetchImpl: async () => new Response(JSON.stringify({ message: 'TARIFF_ONLY_OWNER: solo el dueño' }), { status: 400 }) });
  await assert.rejects(db.rpc('fn_set_delivery_tariff', {}), /^Error: TARIFF_ONLY_OWNER/);
});

test('pedidoCompleto: una sola llamada con las partes embebidas y las claves foráneas por nombre', async () => {
  const urls = [];
  const db = crearDbPostgrest({ url: 'https://x.supabase.co', key: 'k', fetchImpl: async (u) => { urls.push(u); return new Response(JSON.stringify([{ id: 'o1', items: [] }])); } });
  const o = await db.pedidoCompleto('o1');
  assert.equal(o.id, 'o1');
  assert.equal(urls.length, 1);
  const u = decodeURIComponent(urls[0]);
  assert.match(u, /orders\?select=\*,items:order_items!order_items_order_id_fkey\(\*\),merchant:merchants!orders_merchant_id_fkey/);
  assert.match(u, /id=eq\.o1/);
  assert.match(u, /items\.order=created_at\.asc/);
});
