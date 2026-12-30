// API privada del panel del dueño. Sin framework: Request → Response (Worker y Node 18+).
// Todas las rutas exigen un administrador (admin_users). Las escrituras de dinero/ajustes pasan por
// funciones SQL que vuelven a verificar el rol (el dueño) y dejan rastro.
import { cargarPedido, transicionar } from './pedido.js';
import { enviar, ahoraIso } from './base.js';
import { iniciarDespacho } from './despacho.js';
import { enviarResumenAprobado } from './cliente.js';
import { cerrarAtencion, encargados, reconocerAtencion } from './alertas.js';
import { aprobarFoto, conUrl, guardarFoto, mirarFoto, quitarFoto } from './fotos.js';
import { agregarMenu, aprobarMenu, menuConUrl, menusDe, quitarMenu } from './menus.js';
import { actualizarTasa, guardarPolitica, politicaTasa } from './tasa.js';

const json = (data, status = 200, cors = {}) => new Response(JSON.stringify(data), {
  status, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', ...cors } });

export function cabecerasCors(req, origenes) {
  const o = req.headers.get('Origin');
  if (!o || !origenes.includes(o)) return {};
  return { 'Access-Control-Allow-Origin': o, Vary: 'Origin', 'Access-Control-Allow-Headers': 'Authorization, Content-Type',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS', 'Access-Control-Max-Age': '600' };
}

// auth: async (req) => {user_id, role} | null
export async function manejarApi(ctx, req, { auth, origenes = [] }) {
  const cors = cabecerasCors(req, origenes);
  if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
  const admin = await auth(req);
  if (!admin) return json({ error: 'no_autorizado' }, 401, cors);
  const url = new URL(req.url);
  const partes = url.pathname.replace(/^\/+|\/+$/g, '').split('/');   // ['api', 'pedidos', ':id', 'transicion']
  const body = req.method === 'POST' ? await req.json().catch(() => ({})) : {};
  try {
    const r = await ruta(ctx, admin, req.method, partes, url.searchParams, body);
    return r instanceof Response ? r : json(r ?? { ok: true }, 200, cors);
  } catch (e) {
    const codigo = String(e.message).split(':')[0].trim();
    const conocido = /^[A-Z][A-Z_]+$/.test(codigo);
    if (!conocido) console.error('api', e);
    return json({ error: conocido ? codigo : 'error_interno', detalle: conocido ? e.message : undefined },
      codigo === 'NOT_FOUND' ? 404 : conocido ? 422 : 500, cors);
  }
}

const quien = (a) => `${a.role}:${a.user_id}`;
const uuid = (x) => { if (!/^[0-9a-f-]{36}$/i.test(String(x))) throw new Error('BAD_ID'); return x; };
const entero = (x, nombre) => { const n = Number(x); if (!Number.isInteger(n)) throw new Error('BAD_NUMBER: ' + nombre); return n; };
const SOLO_DUENO = /^(GET api\/(contabilidad|finanzas|reportes)|POST api\/(comercios\/:id\/pago|repartidores\/:id\/adelanto|turnos\/:id\/liquidar|ajustes\/(tarifa|zona|tasa|comision|encargados)|areas.*)|GET api\/areas)$/;
// Días en hora de RD (UTC−4, sin horario de verano)
const RD_MS = 4 * 3600e3;
const diaRD = (t = Date.now()) => new Date(t - RD_MS).toISOString().slice(0, 10);
const inicioDiaUtc = (dia) => new Date(Date.parse(dia + 'T00:00:00Z') + RD_MS).toISOString();
const sumarDias = (dia, n) => new Date(Date.parse(dia + 'T00:00:00Z') + n * 864e5).toISOString().slice(0, 10);
// 'day' viene como texto ISO de PostgREST o como Date del driver local
const diaDe = (x) => (x instanceof Date ? x.toISOString() : String(x)).slice(0, 10);
const FECHA = (x, def) => { if (x == null || x === '') return def; if (!/^\d{4}-\d{2}-\d{2}$/.test(x)) throw new Error('BAD_DATE'); return x; };
// Pedido es lo que el cliente confirmó (ahí se congela la comisión): lo que dejó a medias no cuenta ni como pedido ni como cancelado
const esPedido = (o) => o.rider_share_bps != null;
const MONEDA = (x) => { if (!['DOP', 'USD'].includes(x)) throw new Error('BAD_CURRENCY'); return x; };

// Zona tal como la manda el formulario del panel (SQL la valida)
const lista = (x) => (Array.isArray(x) ? x : String(x ?? '').split(',')).map((t) => String(t).trim()).filter(Boolean);
const zonaDe = (b) => ({ nombre: String(b.nombre ?? '').trim(), centro: { lat: Number(b.lat), lng: Number(b.lng) }, radio_km: Number(b.radio_km),
  dentro: lista(b.dentro), fuera: lista(b.fuera),
  envios_fuera: b.envios_fuera ?? 'Paquetes o productos se pueden enviar fuera de la zona por guagua o mensajería, con aprobación del encargado.' });

async function ruta(ctx, admin, metodo, p, q, b) {
  const db = ctx.db;
  // El tercer segmento es un id si parece uno (uuid o número); si no, es parte literal de la ruta (p.ej. ajustes/tasa)
  const esId = (x) => /^[0-9a-f-]{36}$/i.test(x) || /^\d+$/.test(x);
  const id = p[2] && esId(p[2]) ? p[2] : null;
  const R = `${metodo} ` + p.map((x, i) => (i === 2 && id ? ':id' : x)).join('/');
  // Dinero y ajustes: solo el dueño (los operadores ven la operación, no las finanzas)
  if (SOLO_DUENO.test(R) && admin.role !== 'owner') throw new Error('ONLY_OWNER');
  // Provincia elegida arriba en el panel (?area=…); sin ella, todas juntas
  const area = q.get('area') ? uuid(q.get('area')) : null;
  const deArea = area ? { area_id: area } : {};
  const idsDe = async (tabla) => (area ? new Set((await db.select(tabla, { where: deArea, columns: 'id' })).map((x) => x.id)) : { has: () => true });
  const areaDe = (x) => (x ? uuid(x) : null);
  switch (R) {
    case 'GET api/yo': return { ...admin, areas: await db.select('areas', { order: 'created_at.asc', columns: 'id,name,is_active' }) };

    // ---------------- provincias (áreas de trabajo): cada una con su zona, precios, comisión, repartidores y comercios
    case 'GET api/areas': return db.rpc('fn_areas');
    case 'POST api/areas':
      return { id: await db.rpc('fn_create_area', { p_actor: admin.user_id, p_name: String(b.name ?? ''), p_zona: zonaDe(b), p_copiar_de: areaDe(b.copiar_de) }) };
    case 'POST api/areas/:id': {
      if (!['renombrar', 'abrir', 'cerrar', 'borrar'].includes(b.accion)) throw new Error('BAD_ACTION');
      await db.rpc('fn_update_area', { p_actor: admin.user_id, p_id: uuid(id), p_accion: b.accion, p_name: b.name ?? null });
      return { ok: true };
    }

    // ---------------- tablero y pedidos
    case 'GET api/tablero': return db.rpc('fn_dashboard', { p_area: area });
    case 'GET api/inicio': {   // lo de hoy + los últimos 7 días (para el gráfico); el dinero solo para el dueño
      const hoy = diaRD(Date.parse(ahoraIso(ctx)));
      const desde = sumarDias(hoy, -7);
      const [ps, gs] = await Promise.all([
        db.select('orders', { where: { created_at: ['gte', inicioDiaUtc(desde)], ...deArea }, columns: 'status,created_at,delivered_at,rider_share_bps', limit: 3000 }),
        admin.role === 'owner' ? db.select('v_area_daily_revenue', { where: { day: ['gte', desde], ...deArea } }) : [],
      ]);
      const dia = (t) => diaRD(Date.parse(t));
      const serie = Array.from({ length: 7 }, (_, i) => sumarDias(hoy, i - 6)).map((d) => ({ dia: d,
        pedidos: ps.filter((o) => esPedido(o) && dia(o.created_at) === d).length,
        entregados: ps.filter((o) => o.delivered_at && dia(o.delivered_at) === d).length,
        ganancia_minor: admin.role === 'owner' ? gs.filter((g) => g.currency === 'DOP' && diaDe(g.day) === d).reduce((a, g) => a + Number(g.owner_revenue_minor ?? 0), 0) : null }));
      const deHoy = ps.filter((o) => dia(o.created_at) === hoy && esPedido(o));
      return { hoy, serie, pedidos_hoy: deHoy.length, cancelados_hoy: deHoy.filter((o) => ['cancelled', 'failed_delivery'].includes(o.status)).length,
        semana_pasada: { dia: desde, pedidos: ps.filter((o) => esPedido(o) && dia(o.created_at) === desde).length,
          ganancia_minor: admin.role === 'owner' ? gs.filter((g) => g.currency === 'DOP' && diaDe(g.day) === desde).reduce((a, g) => a + Number(g.owner_revenue_minor ?? 0), 0) : null },
        dinero: admin.role === 'owner' };
    }
    case 'GET api/pedidos': {
      const where = q.get('estado') ? { status: ['in', q.get('estado').split(',')] } : {};
      Object.assign(where, deArea);
      if (q.get('comercio')) where.merchant_id = uuid(q.get('comercio'));
      if (q.get('repartidor')) where.rider_id = uuid(q.get('repartidor'));
      if (q.get('desde')) where.created_at = ['gte', inicioDiaUtc(FECHA(q.get('desde')))];
      return db.select('orders', { where, order: 'created_at.desc', limit: Math.min(200, Number(q.get('limite') ?? 50)),
        columns: 'id,code,status,kind,category_id,currency,product_amount_estimated_minor,product_amount_final_minor,delivery_fee_minor,tip_minor,rider_id,rider_share_bps,merchant_id,area_id,pickup_text,customer_name_snapshot,created_at,delivered_at' });
    }
    case 'GET api/pedidos/:id': {
      const o = await cargarPedido(ctx, uuid(id));
      if (!o) throw new Error('NOT_FOUND');
      o.eventos = await db.select('order_status_events', { where: { order_id: o.id }, order: 'created_at.asc' });
      o.ofertas = await db.select('dispatch_offers', { where: { order_id: o.id }, order: 'sent_at.asc' });
      const ids = [...new Set(o.ofertas.map((x) => x.rider_id))];
      const nombres = ids.length ? await db.select('riders', { where: { id: ['in', ids] }, columns: 'id,full_name' }) : [];
      for (const x of o.ofertas) x.rider_name = nombres.find((r) => r.id === x.rider_id)?.full_name ?? null;
      o.pagos = await db.select('order_payments', { where: { order_id: o.id } });
      o.pagos_comercio = await db.select('merchant_payments', { where: { order_id: o.id } });
      o.ia = await db.select('ai_decisions', { where: { order_id: o.id }, order: 'created_at.desc', limit: 20 });
      return o;
    }
    case 'POST api/pedidos/:id/transicion': {
      await transicionar(ctx, uuid(id), b.a, admin.role, admin.user_id, b.motivo ?? 'panel');
      if (b.a === 'dispatching' || b.redespachar) await iniciarDespacho(ctx, id);
      return { ok: true };
    }
    case 'POST api/pedidos/:id/redespachar': return iniciarDespacho(ctx, uuid(id));
    case 'GET api/envios': {   // envíos fuera de la zona esperando al dueño
      const ps = await db.select('orders', { where: { shipping_mode: 'intercity', status: 'draft' }, order: 'created_at.desc', limit: 50,
        columns: 'id,code,status,destination_place,owner_approval,customer_name_snapshot,notes,created_at' });
      return ps.filter((o) => o.owner_approval?.status === 'pending');
    }
    case 'POST api/pedidos/:id/aprobar-envio': {   // el dueño fija el costo y a dónde se lleva; el cliente recibe el resumen
      await db.rpc('fn_approve_shipment', { p_actor: admin.user_id, p_order: uuid(id), p_fee: entero(b.costo_minor, 'costo'),
        p_drop_text: String(b.llevar_a ?? ''), p_note: b.nota ?? null });
      await enviarResumenAprobado(ctx, id);
      return { ok: true };
    }
    case 'POST api/pedidos/:id/rechazar-envio': {
      const o = await db.rpc('fn_reject_shipment', { p_actor: admin.user_id, p_order: uuid(id), p_reason: String(b.motivo ?? '') });
      const [c] = await db.select('customers', { where: { id: o.customer_id }, limit: 1 });
      const [conv] = await db.select('conversations', { where: { wa_id: c.wa_id, line: 'principal' }, limit: 1 });
      if (conv) {
        if (conv.state?.draft_order_id === o.id) await db.update('conversations', { id: conv.id }, { state: { ...conv.state, draft_order_id: null } });   // si ya arma otro, ese sigue
        await enviar(ctx, conv, { texto: `Lo sentimos 🙏 El encargado no pudo aprobar tu envío a ${o.destination_place ?? 'ese destino'}: ${b.motivo}` }, o.id);
      }
      return { ok: true };
    }
    case 'POST api/pedidos/:id/ticket': {   // el dueño fija el monto final (p.ej. tras hablar con el cliente)
      await db.update('orders', { id: uuid(id) }, { product_amount_final_minor: entero(b.monto_minor, 'monto') });
      return { ok: true };
    }

    // ---------------- incidentes y conversaciones
    case 'GET api/incidentes':
      return db.select('incidents', { where: q.get('todos') ? {} : { status: ['in', ['open', 'acknowledged']] }, order: 'created_at.desc', limit: 100 });
    case 'POST api/incidentes/:id/reconocer':
      return db.update('incidents', { id: uuid(id), status: 'open' }, { status: 'acknowledged', acked_at: ahoraIso(ctx), acked_by: admin.user_id });
    case 'POST api/incidentes/:id/resolver': {
      if (!b.resolucion) throw new Error('RESOLUTION_REQUIRED');
      const [i] = await db.update('incidents', { id: uuid(id) }, { status: b.descartar ? 'dismissed' : 'resolved', resolved_at: ahoraIso(ctx),
        resolved_by: admin.user_id, resolution: b.resolucion, blocking: false });
      if (i?.conversation_id && b.devolver_a_bot) await cerrarAtencion(ctx, i.conversation_id, { por: admin.display_name ?? 'panel', nota: b.resolucion });
      return i;
    }
    case 'GET api/conversaciones/:id': {
      const [c] = await db.select('conversations', { where: { id: uuid(id) } });
      c.mensajes = (await db.select('messages', { where: { conversation_id: c.id }, order: 'created_at.desc', limit: 60 })).reverse();
      return c;
    }
    case 'POST api/conversaciones/:id/mensaje': {   // el operador escribe en nombre del negocio
      if (!b.texto?.trim()) throw new Error('EMPTY_MESSAGE');
      const [c] = await db.select('conversations', { where: { id: uuid(id) } });
      await db.update('conversations', { id: c.id }, { mode: 'human', operator_id: admin.user_id });
      await enviar(ctx, c, { texto: b.texto.trim() });
      await reconocerAtencion(ctx, c.id, admin.display_name ?? 'panel');   // ya lo están atendiendo: la alarma deja de repetirse
      return { ok: true };
    }
    case 'POST api/conversaciones/:id/devolver':
      return [await cerrarAtencion(ctx, uuid(id), { por: admin.display_name ?? 'panel', nota: 'devuelto al bot desde el panel' })];

    // ---------------- encargados que reciben alarmas por WhatsApp (además del dueño)
    case 'GET api/ajustes/encargados':
      return encargados(db);
    case 'POST api/ajustes/encargados': {
      if (admin.role !== 'owner') throw new Error('ONLY_OWNER');
      const lista = (Array.isArray(b.encargados) ? b.encargados : []).map((x) => {
        let wa = String(x.wa_id ?? '').replace(/\D/g, '');
        if (wa.length === 10) wa = '1' + wa;
        if (wa.length < 11 || wa.length > 15) throw new Error('BAD_PHONE');
        return { wa_id: wa, nombre: String(x.nombre ?? '').trim().slice(0, 40) || 'Encargado', ...(x.area_id ? { area_id: uuid(x.area_id) } : {}) };
      }).slice(0, 10);
      const [ya] = await db.select('settings', { where: { key: 'alert_extra' }, limit: 1 });
      if (ya) await db.update('settings', { key: 'alert_extra' }, { value: lista, updated_at: ahoraIso(ctx) });
      else await db.insert('settings', { key: 'alert_extra', value: lista });
      return lista;
    }

    // ---------------- repartidores
    case 'GET api/repartidores': {
      const rs = await db.select('riders', { where: deArea, order: 'full_name.asc' });
      const saldos = await db.select('v_rider_balances');
      const stats = await db.select('v_rider_stats_30d');
      const turnos = await db.select('shifts', { where: { status: ['in', ['open', 'closing']] } });
      return rs.map((r) => ({ ...r, saldos: saldos.filter((s) => s.rider_id === r.id), stats: stats.find((s) => s.rider_id === r.id) ?? null,
        turno: turnos.find((t) => t.rider_id === r.id) ?? null }));
    }
    case 'POST api/repartidores': {
      const fila = { wa_id: String(b.wa_id).replace(/\D/g, ''), full_name: b.full_name, skills: b.skills ?? [], max_concurrent: b.max_concurrent ?? 1,
        vehicle: b.vehicle ?? null, is_active: b.is_active ?? true, ...(b.area_id ? { area_id: uuid(b.area_id) } : {}) };
      if (!/^\d{8,15}$/.test(fila.wa_id) || !fila.full_name) throw new Error('BAD_RIDER');
      return b.id ? (await db.update('riders', { id: uuid(b.id) }, fila))[0] : (await db.insert('riders', fila))[0];
    }
    case 'POST api/repartidores/:id/estado':
      return db.rpc('fn_set_rider_status', { p_rider: uuid(id), p_to: b.a, p_source: 'operator', p_note: b.nota ?? quien(admin) });
    case 'POST api/repartidores/:id/adelanto':
      return { asiento: await db.rpc('fn_cash_advance', { p_rider: uuid(id), p_amount: entero(b.monto_minor, 'monto'), p_currency: MONEDA(b.moneda),
        p_reason: b.motivo ?? 'adelanto', p_actor: quien(admin) }) };
    case 'POST api/turnos/:id/liquidar':
      return db.rpc('fn_settle_shift', { p_shift: uuid(id), p_currency: MONEDA(b.moneda), p_declared: entero(b.declarado_minor, 'declarado'),
        p_method: b.metodo === 'transfer' ? 'transfer' : 'cash', p_actor: admin.user_id });

    // ---------------- comercios y catálogo (los maneja el dueño desde el panel)
    case 'GET api/comercios': return db.select('merchants', { where: deArea, order: 'name.asc' });
    case 'POST api/comercios': {
      const fila = { name: b.name, category_id: b.category_id, phone: b.phone ?? null, address_text: b.address_text ?? null,
        lat: b.lat ?? null, lng: b.lng ?? null, is_active: b.is_active ?? true, default_payer: b.default_payer ?? 'rider', notes_for_rider: b.notes_for_rider ?? null,
        ...(b.area_id ? { area_id: uuid(b.area_id) } : {}) };
      if (!fila.name || !fila.category_id) throw new Error('BAD_MERCHANT');
      return b.id ? (await db.update('merchants', { id: uuid(b.id) }, fila))[0] : (await db.insert('merchants', fila))[0];
    }
    case 'POST api/comercios/:id/pago':   // el dueño le transfiere al comercio
      return { asiento: await db.rpc('fn_record_merchant_payment', { p_merchant: uuid(id), p_order: b.pedido_id ? uuid(b.pedido_id) : null,
        p_payer: 'owner', p_rider: null, p_method: b.metodo === 'cash' ? 'cash' : 'transfer', p_currency: MONEDA(b.moneda),
        p_amount: entero(b.monto_minor, 'monto'), p_reference: b.referencia ?? null, p_actor: quien(admin) }) };
    // Menús en foto del comercio (varios)
    case 'GET api/comercios/:id/menus': return (await menusDe(ctx, uuid(id))).map((m) => menuConUrl(ctx, m));
    case 'POST api/comercios/:id/menus': return menuConUrl(ctx, await agregarMenu(ctx, uuid(id), b.base64));
    case 'POST api/menus/:id/quitar': return quitarMenu(ctx, uuid(id));
    case 'POST api/menus/:id/aprobar': return menuConUrl(ctx, await aprobarMenu(ctx, uuid(id), quien(admin)));
    case 'GET api/catalogo':
      return (await db.select('catalog_items', { where: q.get('comercio') ? { merchant_id: uuid(q.get('comercio')) } : {}, order: 'name.asc', limit: 500,
        columns: 'id,merchant_id,sku,name,description,price_minor,currency,is_available,requires_prescription,tags,last_verified_at,image_path,image_status,image_info' })).map((i) => conUrl(ctx, i));
    case 'POST api/catalogo': {
      const fila = { merchant_id: uuid(b.merchant_id), sku: b.sku ?? null, name: b.name, description: b.description ?? null,
        price_minor: entero(b.price_minor, 'precio'), currency: MONEDA(b.currency ?? 'DOP'), is_available: b.is_available ?? true,
        requires_prescription: b.requires_prescription ?? false, tags: b.tags ?? [], last_verified_at: ahoraIso(ctx) };
      if (!fila.name) throw new Error('BAD_ITEM');
      if (!b.id) return (await db.insert('catalog_items', fila))[0];
      // Si cambia qué es el producto, la foto se vuelve a mirar: pudo dejar de corresponder
      const [antes] = await db.select('catalog_items', { where: { id: uuid(b.id) }, limit: 1 });
      if (!antes) throw new Error('NOT_FOUND');
      const otro = antes.image_path && (antes.name !== fila.name || (antes.description ?? '') !== (fila.description ?? ''));
      if (otro) Object.assign(fila, { image_status: 'pendiente', image_info: null, image_checked_at: ahoraIso(ctx) });
      let [item] = await db.update('catalog_items', { id: b.id }, fila);
      if (otro && !b.foto_nueva) item = await mirarFoto(ctx, item).catch((e) => { console.error('foto', e); return item; });
      return conUrl(ctx, item);
    }
    case 'POST api/catalogo/:id/foto': return conUrl(ctx, await guardarFoto(ctx, uuid(id), b.base64));
    case 'POST api/catalogo/:id/foto/quitar': return conUrl(ctx, await quitarFoto(ctx, uuid(id)));
    case 'POST api/catalogo/:id/foto/aprobar': return conUrl(ctx, await aprobarFoto(ctx, uuid(id), quien(admin)));

    // ---------------- socios (comercios, cadenas, proveedores, mensajerías): sus números no son clientes
    case 'GET api/socios': {
      const ps = await db.select('partners', { order: 'name.asc' });
      const cs = await db.select('partner_contacts', { order: 'created_at.asc' });
      return ps.map((p) => ({ ...p, numeros: cs.filter((c) => c.partner_id === p.id).map((c) => ({ wa_id: c.wa_id, contact_name: c.contact_name })) }));
    }
    case 'POST api/socios':
      return { id: await db.rpc('fn_save_partner', { p_id: b.id ? uuid(b.id) : null, p_name: b.name, p_kind: b.kind ?? 'comercio',
        p_merchant: b.merchant_id ? uuid(b.merchant_id) : null, p_active: b.is_active ?? true, p_notes: b.notes ?? null, p_numbers: b.numeros ?? [] }) };

    // ---------------- ajustes (solo dueño; lo revalida SQL)
    case 'GET api/ajustes': {
      const d = await db.rpc('fn_dashboard', { p_area: area });
      const tarifas = (await db.select('delivery_tariffs', { order: 'effective_from.desc', limit: 200 })).filter((t) => !area || !t.area_id || t.area_id === area).slice(0, 10);
      const ajustes = await db.select('settings');
      return { tasa: d.tasa, politica_tasa: await politicaTasa(db), comision_bps: d.comision_bps, tarifa: d.tarifa, historial_tarifas: tarifas, ajustes };
    }
    case 'POST api/ajustes/tarifa':
      return { id: await db.rpc('fn_set_delivery_tariff', { p_actor: admin.user_id, p_category: b.category_id ?? null, p_currency: MONEDA(b.currency ?? 'DOP'),
        p_base: entero(b.base_minor, 'base'), p_included_km: Number(b.included_km), p_per_km: entero(b.per_km_minor, 'por km'),
        p_min: entero(b.min_minor ?? 0, 'mínimo'), p_max_km: Number(b.max_km ?? 15), p_road_factor: Number(b.road_factor ?? 1.35),
        p_round_to: entero(b.round_to_minor ?? 2500, 'redondeo'), p_note: b.note ?? null, p_area: areaDe(b.area_id) }) };
    case 'POST api/ajustes/cotizar':   // probar la tarifa: de un comercio a un punto
      return db.rpc('fn_quote_delivery', { p_category: b.category_id ?? 'comida', p_from_lat: Number(b.from_lat), p_from_lng: Number(b.from_lng),
        p_to_lat: Number(b.to_lat), p_to_lng: Number(b.to_lng), p_area: areaDe(b.area_id) });
    case 'POST api/ajustes/zona':
      return db.rpc('fn_set_service_area', { p_actor: admin.user_id, p_area: zonaDe(b), p_id: areaDe(b.area_id) });
    case 'POST api/ajustes/zona/probar':
      return db.rpc('fn_zone_check', { p_lat: Number(b.lat), p_lng: Number(b.lng), p_area: areaDe(b.area_id) });
    case 'POST api/ajustes/tasa': {   // { modo: 'auto', descuento } o { modo: 'manual', tasa }
      if (admin.role !== 'owner') throw new Error('FX_ONLY_OWNER');
      if ((b.modo ?? 'manual') === 'auto') {
        const descuento = Number(b.descuento ?? 5);
        if (!(descuento >= 0 && descuento <= 20)) throw new Error('FX_BAD_DISCOUNT');
        await guardarPolitica(db, { modo: 'auto', descuento }, ahoraIso(ctx));
        return { politica: await politicaTasa(db), ...(await actualizarTasa(ctx, { forzar: true })) };
      }
      const id = await db.rpc('fn_set_fx_rate', { p_actor: admin.user_id, p_rate: Number(b.tasa), p_note: b.note ?? 'manual' });
      return { id, politica: await guardarPolitica(db, { modo: 'manual' }, ahoraIso(ctx)) };
    }
    case 'POST api/ajustes/comision':
      return { id: await db.rpc('fn_set_commission', { p_actor: admin.user_id, p_bps: entero(b.bps, 'bps'), p_note: b.note ?? null, p_area: areaDe(b.area_id) }) };

    // ---------------- contabilidad y auditoría
    case 'GET api/finanzas': {   // ¿quién le debe a quién? Todo sale del libro contable; aquí no se recalcula nada
      const [rs, saldos, desglose, turnos, comercios, pendientes, movs, mios] = await Promise.all([
        db.select('riders', { where: deArea, order: 'full_name.asc', columns: 'id,full_name,status,is_active' }),
        db.select('v_rider_balances'), db.select('v_rider_desglose'),
        db.select('shifts', { where: { status: ['in', ['open', 'closing']] } }),
        db.select('v_merchant_payables'), db.select('v_merchant_pending_orders', { order: 'delivered_at.asc' }),
        db.select('v_movimientos_area', { where: deArea, order: 'created_at.desc', limit: 150 }), idsDe('merchants'),
      ]);
      return {
        repartidores: rs.map((r) => ({ ...r, saldos: saldos.filter((x) => x.rider_id === r.id), desglose: desglose.filter((x) => x.rider_id === r.id),
          turno: turnos.find((t) => t.rider_id === r.id) ?? null })),
        comercios: comercios.filter((x) => Number(x.owed_minor) !== 0 && mios.has(x.merchant_id)), pendientes: pendientes.filter((x) => mios.has(x.merchant_id)),
        fondos: movs.filter((m) => m.kind === 'cash_advance'), movimientos: movs,
      };
    }
    case 'GET api/reportes': {   // ?desde=AAAA-MM-DD&hasta=AAAA-MM-DD (días de RD, ambos incluidos)
      const hasta = FECHA(q.get('hasta'), diaRD(Date.parse(ahoraIso(ctx))));
      const desde = FECHA(q.get('desde'), sumarDias(hasta, -6));
      const largo = Math.round((Date.parse(hasta) - Date.parse(desde)) / 864e5) + 1;
      if (largo < 1 || largo > 366) throw new Error('BAD_RANGE');
      const antes = sumarDias(desde, -largo);   // período anterior del mismo largo, para comparar
      const [gs, ganRep, ps, rs] = await Promise.all([
        db.select('v_area_daily_revenue', { where: { day: ['gte', antes], ...deArea } }),
        db.select('v_rider_daily_earnings', { where: { day: ['gte', desde] } }),
        db.select('orders', { where: { created_at: ['gte', inicioDiaUtc(antes)], ...deArea }, columns: 'status,category_id,created_at,delivered_at,rider_id,currency,rider_share_bps', limit: 20000 }),
        db.select('riders', { where: deArea, columns: 'id,full_name' }),
      ]);
      const enRango = (d, a, b) => d >= a && d <= b;
      const dia = diaDe;
      const suma = (a, b) => {
        const g = gs.filter((x) => enRango(dia(x.day), a, b));
        const t = (cur, k) => g.filter((x) => x.currency === cur).reduce((s, x) => s + Number(x[k] ?? 0), 0);
        return Object.fromEntries(['DOP', 'USD'].map((cur) => [cur, { casa: t(cur, 'owner_revenue_minor'), repartidores: t(cur, 'riders_earnings_minor'),
          propinas: t(cur, 'tips_minor'), productos: t(cur, 'product_passthrough_minor'), entregados: t(cur, 'orders_delivered') }]));
      };
      const pedidos = (a, b) => ps.filter((o) => esPedido(o) && enRango(diaRD(Date.parse(o.created_at)), a, b));
      const actuales = pedidos(desde, hasta);
      const cuenta = (xs, f) => xs.reduce((m, x) => { const k = f(x); m[k] = (m[k] ?? 0) + 1; return m; }, {});
      const tiempos = actuales.filter((o) => o.delivered_at).map((o) => (Date.parse(o.delivered_at) - Date.parse(o.created_at)) / 60e3);
      const dias = Array.from({ length: largo }, (_, i) => sumarDias(desde, i));
      return {
        desde, hasta, dias: largo, anterior: { desde: antes, hasta: sumarDias(desde, -1) },
        dinero: suma(desde, hasta), dinero_anterior: suma(antes, sumarDias(desde, -1)),
        pedidos: { total: actuales.length, anterior: pedidos(antes, sumarDias(desde, -1)).length, por_estado: cuenta(actuales, (o) => o.status),
          por_rubro: cuenta(actuales, (o) => o.category_id), minutos_promedio: tiempos.length ? Math.round(tiempos.reduce((a, b) => a + b, 0) / tiempos.length) : null },
        serie: dias.map((d) => ({ dia: d, pedidos: actuales.filter((o) => diaRD(Date.parse(o.created_at)) === d).length,
          casa_minor: gs.filter((x) => x.currency === 'DOP' && dia(x.day) === d).reduce((s, x) => s + Number(x.owner_revenue_minor ?? 0), 0) })),
        repartidores: rs.map((r) => {
          const g = ganRep.filter((x) => x.rider_id === r.id && enRango(dia(x.day), desde, hasta));
          const mios = actuales.filter((o) => o.rider_id === r.id && o.delivered_at);
          const min = mios.map((o) => (Date.parse(o.delivered_at) - Date.parse(o.created_at)) / 60e3);
          return { id: r.id, nombre: r.full_name, entregas: g.reduce((s, x) => s + Number(x.deliveries ?? 0), 0),
            ganancia_minor: g.filter((x) => x.currency === 'DOP').reduce((s, x) => s + Number(x.earnings_minor ?? 0), 0),
            propinas_minor: g.filter((x) => x.currency === 'DOP').reduce((s, x) => s + Number(x.tips_minor ?? 0), 0),
            minutos_promedio: min.length ? Math.round(min.reduce((a, b) => a + b, 0) / min.length) : null };
        }).filter((x) => x.entregas > 0).sort((a, b) => b.entregas - a.entregas),
      };
    }
    case 'GET api/contabilidad': return {
      saldos: await db.select('v_rider_balances'),
      comercios: await db.select('v_merchant_payables'),
      pendientes: await db.select('v_merchant_pending_orders'),
      ganancias: await db.select('v_daily_delivery_revenue', { order: 'day.desc', limit: 60 }),
    };
    case 'GET api/auditoria':
      return db.select('ai_decisions', { where: q.get('escaladas') ? { escalated: true } : {}, order: 'created_at.desc', limit: 100 });

    default: throw new Error('NOT_FOUND: ' + R);
  }
}
