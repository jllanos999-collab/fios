// API del panel contra Postgres local: autorización, ajustes del dueño, errores legibles.
import test from 'node:test';
import assert from 'node:assert/strict';
import { prepararDb, configPg } from '../dev/preparar-db.mjs';
import { crearDbPg } from '../dev/pg-db.mjs';
import { crearCanalSim } from '../dev/canal-prueba.mjs';
import { manejarApi } from '../src/api.js';
import { procesarEntrada } from '../src/orquestador.js';
import { crearAuthDev } from '../src/auth.js';
import { leerWebhook, firmaValida } from '../src/canal/whatsapp.js';

let db, ctx, disponible = true;
const TOKEN = 'token-de-prueba-123';
const auth = crearAuthDev({ token: TOKEN, user_id: '00000000-0000-0000-0000-00000000f001' });
const authOperador = crearAuthDev({ token: TOKEN, user_id: '00000000-0000-0000-0000-00000000f002', role: 'operator' });

test.before(async () => {
  try { await prepararDb('despacho_api'); } catch { disponible = false; return; }
  db = crearDbPg(configPg('despacho_api'));
  ctx = { db, canal: crearCanalSim(db), llm: { json: async () => ({ error: 'sin_clave', version: '-' }) }, programar: async () => {} };
});
test.after(async () => { if (db) await db.cerrar(); });

async function api(metodo, ruta, body, { token = TOKEN, a = auth, origen } = {}) {
  const h = { 'Content-Type': 'application/json' };
  if (token) h.Authorization = 'Bearer ' + token;
  if (origen) h.Origin = origen;
  const r = await manejarApi(ctx, new Request('http://x' + ruta, { method: metodo, headers: h, body: body ? JSON.stringify(body) : undefined }),
    { auth: a, origenes: ['https://localhost'] });
  return { status: r.status, cuerpo: r.status === 204 ? null : await r.json(), h: r.headers };
}
const t = (n, fn) => test(n, async (tt) => (disponible ? fn() : tt.skip('sin Postgres')));

t('sin token o con token equivocado → 401', async () => {
  assert.equal((await api('GET', '/api/tablero', null, { token: null })).status, 401);
  assert.equal((await api('GET', '/api/tablero', null, { token: 'token-de-prueba-124' })).status, 401);
});

t('CORS solo para orígenes del panel', async () => {
  const ok = await api('GET', '/api/yo', null, { origen: 'https://localhost' });
  assert.equal(ok.h.get('Access-Control-Allow-Origin'), 'https://localhost');
  const malo = await api('GET', '/api/yo', null, { origen: 'https://evil.example' });
  assert.equal(malo.h.get('Access-Control-Allow-Origin'), null);
});

t('tablero con repartidores, tasa, tarifa y comisión', async () => {
  const { status, cuerpo } = await api('GET', '/api/tablero');
  assert.equal(status, 200);
  assert.equal(cuerpo.riders.length, 3);
  assert.equal(Number(cuerpo.tasa), 59.5);
  assert.equal(cuerpo.comision_bps, 6000);
  assert.equal(Number(cuerpo.tarifa.per_km_minor), 3000);
});

t('el simulador ya no existe en la API: ni siquiera con sesión de dueño', async () => {
  for (const [m, r] of [['POST', '/sim/entrada'], ['GET', '/sim/bandeja'], ['GET', '/sim/historial'], ['GET', '/sim/telefonos']])
    assert.equal((await api(m, r, m === 'POST' ? { wa_id: '18095550001', texto: 'hola' } : null)).cuerpo.error, 'NOT_FOUND');
});

t('sin IA: el texto de un cliente se escala con alarma (nunca se inventa respuesta)', async () => {
  await procesarEntrada(ctx, { canal: 'sim', id_externo: 'api-1', wa_id: '18097779999', tipo: 'text', texto: 'hola, quiero pollo' });
  const inc = await api('GET', '/api/incidentes');
  assert.ok(inc.cuerpo.some((i) => i.severity === 'critical' && /18097779999/.test(i.summary)));
});

t('ajustes del dueño: tasa, tarifa, comisión y cotización', async () => {
  assert.equal((await api('POST', '/api/ajustes/tasa', { tasa: 60.1 })).status, 200);
  assert.equal((await api('POST', '/api/ajustes/tasa', { tasa: 6010 })).cuerpo.error, 'FX_RATE_OUT_OF_RANGE');
  const tar = await api('POST', '/api/ajustes/tarifa', { base_minor: 12000, included_km: 2, per_km_minor: 3500, min_minor: 12000, max_km: 15 });
  assert.equal(tar.status, 200);
  const q = await api('POST', '/api/ajustes/cotizar', { from_lat: 18.6135, from_lng: -68.7040, to_lat: 18.6140, to_lng: -68.7490 });
  assert.equal(q.cuerpo.ok, true);
  assert.equal(q.cuerpo.fee_minor, 27500, 'RD$120 + 4.41 km × RD$35 = RD$274.35 → redondeo a RD$275');
  assert.equal((await api('POST', '/api/ajustes/comision', { bps: 6500 })).status, 200);
  const aj = await api('GET', '/api/ajustes');
  assert.equal(Number(aj.cuerpo.tasa), 60.1);
  assert.equal(aj.cuerpo.comision_bps, 6500);
});

t('un operador no puede cambiar la tarifa (lo bloquea SQL)', async () => {
  await db.insert('admin_users', { user_id: '00000000-0000-0000-0000-00000000f002', role: 'operator', display_name: 'Operador' });
  const r = await api('POST', '/api/ajustes/tarifa', { base_minor: 1, included_km: 0, per_km_minor: 1 }, { a: authOperador });
  assert.match(r.cuerpo.error, /ONLY_OWNER/);   // lo frena el servidor; SQL lo vuelve a frenar
});

t('catálogo: el dueño crea un plato y la búsqueda lo encuentra', async () => {
  const it = await api('POST', '/api/catalogo', { merchant_id: '00000000-0000-0000-0000-00000000aa01', name: 'Mofongo de chicharrón', price_minor: 52500 });
  assert.equal(it.status, 200);
  const busc = await db.rpc('fn_search_catalog', { p_query: 'mofongo' });
  assert.equal(busc[0].id, it.cuerpo.id);
});

t('zona de reparto: el dueño la cambia y la prueba; un operador no puede', async () => {
  const otra = await api('POST', '/api/ajustes/zona/probar', { lat: 18.6502, lng: -68.6628 });
  assert.equal(otra.cuerpo.ok, true, 'La Otra Banda dentro');
  assert.equal((await api('POST', '/api/ajustes/zona/probar', { lat: 18.4861, lng: -69.9312 })).cuerpo.ok, false, 'Santo Domingo fuera');
  const r = await api('POST', '/api/ajustes/zona', { nombre: 'Higüey', lat: 18.616, lng: -68.708, radio_km: 4, dentro: 'Higüey', fuera: 'Santo Domingo, Bávaro' });
  assert.equal(r.status, 200);
  assert.deepEqual(r.cuerpo.fuera, ['Santo Domingo', 'Bávaro']);
  assert.equal((await api('POST', '/api/ajustes/zona/probar', { lat: 18.6502, lng: -68.6628 })).cuerpo.ok, false, 'con radio 4 km queda fuera');
  assert.equal((await api('POST', '/api/ajustes/zona', { nombre: 'x', lat: 18.6, lng: -68.7, radio_km: 8 }, { a: authOperador })).cuerpo.error, 'ONLY_OWNER');
  assert.equal((await api('POST', '/api/ajustes/zona', { nombre: 'x', lat: 40, lng: -3, radio_km: 8 })).cuerpo.error, 'ZONE_BAD_CENTER');
  await api('POST', '/api/ajustes/zona', { nombre: 'Higüey hasta La Otra Banda', lat: 18.616, lng: -68.708, radio_km: 8, dentro: 'Higüey, La Otra Banda', fuera: 'Santo Domingo' });
});

t('socios: se guardan con sus números normalizados; un número de repartidor se rechaza', async () => {
  const r = await api('POST', '/api/socios', { name: 'Expreso Higüey', kind: 'mensajeria', numeros: [{ wa_id: '809-555-7777', contact_name: 'Taquilla' }] });
  assert.equal(r.status, 200);
  const ls = (await api('GET', '/api/socios')).cuerpo;
  assert.deepEqual(ls.find((x) => x.id === r.cuerpo.id).numeros, [{ wa_id: '18095557777', contact_name: 'Taquilla' }]);
  assert.equal((await db.rpc('fn_identify_contact', { p_wa_id: '18095557777' })).role, 'partner');
  assert.equal((await api('POST', '/api/socios', { name: 'X', numeros: [{ wa_id: '18095550001' }] })).cuerpo.error, 'WA_ID_IS_RIDER');
});

t('envío fuera de zona: solo el dueño aprueba; sin aprobación pendiente → error claro', async () => {
  const [c] = await db.insert('customers', { wa_id: '18097778888', name: 'Prueba' });
  const [o] = await db.insert('orders', { kind: 'parcel', category_id: 'paqueteria', customer_id: c.id, shipping_mode: 'intercity',
    destination_place: 'Santiago', owner_approval: { status: 'pending' }, notes: 'Recibe: Juan 809-000-0000', payment_plan: { method: 'cash' } });
  const op = await api('POST', `/api/pedidos/${o.id}/aprobar-envio`, { costo_minor: 60000, llevar_a: 'Parada' }, { a: authOperador });
  assert.equal(op.cuerpo.error, 'APPROVAL_ONLY_OWNER');
  assert.equal((await api('POST', `/api/pedidos/${o.id}/aprobar-envio`, { costo_minor: 60000, llevar_a: '' })).cuerpo.error, 'APPROVAL_NEEDS_DESTINATION');
  const ok = await api('POST', `/api/pedidos/${o.id}/aprobar-envio`, { costo_minor: 60000, llevar_a: 'Parada de Caribe Tours' });
  assert.equal(ok.status, 200);
  const d = await api('GET', `/api/pedidos/${o.id}`);
  assert.equal(d.cuerpo.status, 'awaiting_customer_confirmation');
  assert.equal(Number(d.cuerpo.delivery_fee_minor), 60000);
  assert.equal((await api('POST', `/api/pedidos/${o.id}/aprobar-envio`, { costo_minor: 1, llevar_a: 'x' })).cuerpo.error, 'APPROVAL_NOT_PENDING');
  const rej = await api('POST', `/api/pedidos/${o.id}/rechazar-envio`, { motivo: 'no sale guagua hoy' });
  assert.equal(rej.status, 200);
  assert.equal((await api('GET', `/api/pedidos/${o.id}`)).cuerpo.status, 'cancelled');
  const out = (await db.select('sim_outbox', { where: { wa_id: '18097778888' }, order: 'id.asc' })).map((x) => x.payload.texto).join('\n');
  assert.match(out, /aprobó tu envío a \*Santiago\*/);
  assert.match(out, /no pudo aprobar tu envío a Santiago: no sale guagua hoy/);
});

t('rutas desconocidas → 404; ids inválidos → 422', async () => {
  assert.equal((await api('GET', '/api/nada')).status, 404);
  assert.equal((await api('GET', '/api/pedidos/123')).cuerpo.error, 'BAD_ID');
});

test('webhook de Meta: firma y traducción de mensajes', async () => {
  const cuerpo = JSON.stringify({ entry: [{ changes: [{ value: {
    contacts: [{ wa_id: '18091234567', profile: { name: 'Carla' } }],
    messages: [
      { id: 'wamid.1', from: '18091234567', type: 'text', text: { body: 'hola' } },
      { id: 'wamid.2', from: '18091234567', type: 'interactive', interactive: { type: 'button_reply', button_reply: { id: 'ped:conf:x', title: 'Confirmar' } } },
      { id: 'wamid.3', from: '18091234567', type: 'audio', audio: { id: 'MEDIA1' } }],
    statuses: [{ id: 'wamid.out', status: 'read', recipient_id: '18091234567' }] } }] }] });
  const k = await crypto.subtle.importKey('raw', new TextEncoder().encode('secreto'), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const firma = 'sha256=' + [...new Uint8Array(await crypto.subtle.sign('HMAC', k, new TextEncoder().encode(cuerpo)))].map((x) => x.toString(16).padStart(2, '0')).join('');
  assert.equal(await firmaValida(cuerpo, firma, 'secreto'), true);
  assert.equal(await firmaValida(cuerpo + ' ', firma, 'secreto'), false);
  const { mensajes, estados } = leerWebhook(JSON.parse(cuerpo));
  assert.equal(mensajes[0].m.texto, 'hola');
  assert.equal(mensajes[0].m.nombre, 'Carla');
  assert.equal(mensajes[1].m.boton_id, 'ped:conf:x');
  assert.equal(mensajes[2].mediaId, 'MEDIA1');
  assert.equal(estados[0].estado, 'read');
});

t('Inicio, Finanzas y Reportes: lo lee el dueño; el operador no ve el dinero', async () => {
  const ini = await api('GET', '/api/inicio');
  assert.equal(ini.status, 200, JSON.stringify(ini.cuerpo));
  assert.equal(ini.cuerpo.serie.length, 7);
  assert.equal(ini.cuerpo.dinero, true);
  const iniOp = await api('GET', '/api/inicio', null, { a: authOperador });
  assert.equal(iniOp.cuerpo.dinero, false);
  assert.equal(iniOp.cuerpo.serie[0].ganancia_minor, null, 'al operador no le llegan cifras de ganancia');

  const rs = (await api('GET', '/api/repartidores')).cuerpo;
  const r = rs[0];
  assert.equal((await api('POST', `/api/repartidores/${r.id}/adelanto`, { monto_minor: 200000, moneda: 'DOP', motivo: 'fondo del día' }, { a: authOperador })).cuerpo.error, 'ONLY_OWNER');
  assert.equal((await api('POST', `/api/repartidores/${r.id}/adelanto`, { monto_minor: 200000, moneda: 'DOP', motivo: 'fondo del día' })).status, 200);

  const f = await api('GET', '/api/finanzas');
  assert.equal(f.status, 200, JSON.stringify(f.cuerpo));
  const fondo = f.cuerpo.fondos.find((m) => m.rider_id === r.id);
  assert.ok(fondo, 'el fondo aparece en Fondos');
  assert.equal(Number(fondo.amount_minor), 200000);
  const yo = f.cuerpo.repartidores.find((x) => x.id === r.id);
  assert.equal(Number(yo.desglose.find((x) => x.component === 'advance' && x.currency === 'DOP').amount_minor), 200000, 'el fondo está en el desglose de su saldo');
  assert.equal((await api('GET', '/api/finanzas', null, { a: authOperador })).cuerpo.error, 'ONLY_OWNER');

  const rep = await api('GET', '/api/reportes?desde=2026-12-01&hasta=2026-12-07');
  assert.equal(rep.status, 200, JSON.stringify(rep.cuerpo));
  assert.equal(rep.cuerpo.serie.length, 7);
  assert.equal(rep.cuerpo.anterior.desde, '2026-11-24');
  assert.equal((await api('GET', '/api/reportes?desde=ayer')).cuerpo.error, 'BAD_DATE');
  assert.equal((await api('GET', '/api/reportes', null, { a: authOperador })).cuerpo.error, 'ONLY_OWNER');
});

t('lo que el cliente dejó sin confirmar no cuenta como pedido ni como cancelado', async () => {
  const cuentas = async () => { const { cuerpo: i } = await api('GET', '/api/inicio'), { cuerpo: r } = await api('GET', '/api/reportes'); return [i.pedidos_hoy, i.cancelados_hoy, i.serie.at(-1).pedidos, r.pedidos.total, r.pedidos.por_estado.cancelled ?? 0]; };
  const antes = await cuentas();
  const [c] = await db.insert('customers', { wa_id: '18097778899', name: 'Prueba' });
  const nuevo = async (...pasos) => {
    const [o] = await db.insert('orders', { kind: 'errand', category_id: 'mandados', customer_id: c.id, dropoff_lat: 18.616, dropoff_lng: -68.708, delivery_fee_minor: 15000 });
    for (const [p_to, p_actor] of pasos) await db.rpc('fn_transition_order', { p_order: o.id, p_to, p_actor, p_actor_id: null, p_reason: 'prueba' });
    return o.id;
  };
  await nuevo();
  await nuevo(['awaiting_customer_confirmation', 'system']);
  const dejado = await nuevo(['awaiting_customer_confirmation', 'system'], ['cancelled', 'system']);
  assert.deepEqual(await cuentas(), antes);
  const cancelado = await nuevo(['awaiting_customer_confirmation', 'system'], ['confirmed', 'customer'], ['cancelled', 'owner']);
  assert.deepEqual(await cuentas(), antes.map((x) => x + 1), 'el que sí confirmó cuenta');
  const lista = (await api('GET', '/api/pedidos?estado=cancelled')).cuerpo, comision = (id) => lista.find((o) => o.id === id).rider_share_bps;
  assert.deepEqual([comision(dejado), comision(cancelado) > 0], [null, true], 'el panel los distingue');
});

t('foto del catálogo: subir, cambiar el nombre la vuelve a mirar, aprobar y quitar', async () => {
  const { crearFotosMemoria } = await import('../src/fotos.js');
  ctx.fotos = crearFotosMemoria();
  const vista = (matches) => ({ salida: { description: 'Refresco en vaso', matches, shows_price: false, quality: 'good', inappropriate: false }, modelo: 'sim', version: 'sim' });
  const antes = ctx.llm; let matches = 'yes', veces = 0;
  ctx.llm = { json: async () => { veces++; return vista(matches); } };
  const id = '00000000-0000-0000-0000-00000000ab03', base64 = Buffer.from([0x89, 0x50, 0x4e, 0x47, 1]).toString('base64');
  assert.equal((await api('POST', `/api/catalogo/${id}/foto`, { base64: 'aGVsbG8=' })).cuerpo.error, 'PHOTO_BAD_FORMAT');
  let r = (await api('POST', `/api/catalogo/${id}/foto`, { base64 })).cuerpo;
  assert.equal(r.image_status, 'lista'); assert.match(r.image_url, /^\/fotos\/.*\.png$/);
  const base = { id, merchant_id: r.merchant_id, name: r.name, description: r.description, price_minor: 8000 };
  await api('POST', '/api/catalogo', base);
  assert.equal(veces, 1, 'cambiar solo el precio no la vuelve a mirar');
  matches = 'unsure';
  r = (await api('POST', '/api/catalogo', { ...base, name: 'Jugo de chinola' })).cuerpo;
  assert.equal(r.image_status, 'revisar'); assert.equal(veces, 2);
  assert.equal((await api('POST', `/api/catalogo/${id}/foto/aprobar`)).cuerpo.image_status, 'lista');
  r = (await api('POST', `/api/catalogo/${id}/foto/quitar`)).cuerpo;
  assert.equal(r.image_status, null); assert.equal(r.image_url, null);
  ctx.llm = antes;
});

t('provincias: el dueño agrega una, con sus precios, repartidores y comercios; un operador no', async () => {
  const datos = { name: 'La Romana', nombre: 'La Romana', lat: 18.42332, lng: -68.96635, radio_km: 8, dentro: 'La Romana, Romana', fuera: '' };
  assert.equal((await api('POST', '/api/areas', datos, { a: authOperador })).cuerpo.error, 'ONLY_OWNER');
  const principal = (await api('GET', '/api/yo')).cuerpo.areas[0];
  const antes = (await api('GET', '/api/ajustes')).cuerpo;
  const id = (await api('POST', '/api/areas', datos)).cuerpo.id;
  assert.equal((await api('POST', '/api/areas', datos)).cuerpo.error, 'AREA_DUPLICATE');
  const de = async (x) => (await api('GET', '/api/areas')).cuerpo.find((a) => a.id === x);
  assert.equal((await de(id)).is_active, false, 'nace cerrada');
  assert.equal(Number((await de(id)).tarifa.base_minor), Number(antes.tarifa.base_minor), 'empieza con los precios vigentes');
  assert.equal((await api('POST', '/api/ajustes/tarifa', { base_minor: 90000, included_km: 1, per_km_minor: 5000, min_minor: 90000, max_km: 10, area_id: id })).status, 200);
  assert.equal((await api('POST', '/api/ajustes/comision', { bps: 7000, area_id: id })).status, 200);
  assert.equal(Number((await de(id)).tarifa.base_minor), 90000);
  assert.equal((await de(principal.id)).comision_bps, antes.comision_bps, 'la otra provincia no cambió');
  assert.equal(Number((await api('GET', '/api/ajustes')).cuerpo.tarifa.base_minor), Number(antes.tarifa.base_minor));
  const r = await api('POST', '/api/repartidores', { full_name: 'Rosa Romana', wa_id: '18095559901', area_id: id });
  assert.equal(r.cuerpo.area_id, id);
  assert.equal((await api('POST', '/api/repartidores', { full_name: 'Sin Decir', wa_id: '18095559902' })).cuerpo.area_id, principal.id);
  assert.deepEqual((await api('GET', '/api/repartidores?area=' + id)).cuerpo.map((x) => x.full_name), ['Rosa Romana']);
  assert.equal((await api('GET', '/api/comercios?area=' + id)).cuerpo.length, 0);
  for (const x of ['tablero', 'inicio', 'pedidos', 'finanzas', 'reportes', 'ajustes']) assert.equal((await api('GET', `/api/${x}?area=${id}`)).status, 200, x);
  assert.equal((await api('POST', '/api/areas/' + principal.id, { accion: 'cerrar' })).cuerpo.error, 'AREA_LAST_ACTIVE');
  assert.equal((await api('POST', '/api/areas/' + id, { accion: 'borrar' })).cuerpo.error, 'AREA_NOT_EMPTY');
  assert.equal((await api('POST', '/api/areas/' + id, { accion: 'abrir' })).status, 200);
  assert.equal((await api('POST', '/api/ajustes/zona/probar', { lat: 18.42, lng: -68.97 })).cuerpo.area, 'La Romana');
  assert.equal((await api('POST', '/api/areas/' + id, { accion: 'cerrar' })).status, 200);
});

t('encargados por provincia: la alarma llega a los suyos y a los de todas', async () => {
  const { encargados } = await import('../src/alertas.js');
  const [a, b] = (await api('GET', '/api/yo')).cuerpo.areas;
  await api('POST', '/api/ajustes/encargados', { encargados: [{ wa_id: '8095550101', nombre: 'Todas' }, { wa_id: '8095550102', nombre: 'A', area_id: a.id }, { wa_id: '8095550103', nombre: 'B', area_id: b.id }] });
  const n = async (x) => (await encargados(db, x)).map((e) => e.nombre).filter((e) => ['Todas', 'A', 'B'].includes(e));
  assert.deepEqual(await n(b.id), ['Todas', 'B']);
  assert.deepEqual(await n(null), ['Todas', 'A', 'B']);
});
