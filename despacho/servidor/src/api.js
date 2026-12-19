// API privada del panel del dueño + simulador. Sin framework: Request → Response (Worker y Node 18+).
// Todas las rutas exigen un administrador (admin_users). Las escrituras de dinero/ajustes pasan por
// funciones SQL que vuelven a verificar el rol (el dueño) y dejan rastro.
import { procesarEntrada } from './orquestador.js';
import { cargarPedido, transicionar } from './pedido.js';
import { enviar, ahoraIso } from './base.js';
import { iniciarDespacho } from './despacho.js';
import { enviarResumenAprobado } from './cliente.js';
import { cerrarAtencion, encargados, reconocerAtencion } from './alertas.js';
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
const MONEDA = (x) => { if (!['DOP', 'USD'].includes(x)) throw new Error('BAD_CURRENCY'); return x; };

async function ruta(ctx, admin, metodo, p, q, b) {
  const db = ctx.db;
  // El tercer segmento es un id si parece uno (uuid o número); si no, es parte literal de la ruta (p.ej. ajustes/tasa)
  const esId = (x) => /^[0-9a-f-]{36}$/i.test(x) || /^\d+$/.test(x);
  const id = p[2] && esId(p[2]) ? p[2] : null;
  const R = `${metodo} ` + p.map((x, i) => (i === 2 && id ? ':id' : x)).join('/');
  switch (R) {
    case 'GET api/yo': return admin;

    // ---------------- simulador (un "WhatsApp" de prueba dentro del panel)
    case 'POST sim/entrada': {
      if (!b.wa_id || !/^\d{8,15}$/.test(b.wa_id)) throw new Error('BAD_WA_ID');
      const m = { canal: 'sim', id_externo: b.id_externo ?? crypto.randomUUID(), wa_id: b.wa_id, nombre: b.nombre, tipo: b.tipo ?? 'text',
        texto: b.texto, boton_id: b.boton_id, boton_titulo: b.boton_titulo, lat: b.lat, lng: b.lng, media: b.media };
      return ctx.entrada ? ctx.entrada(m) : procesarEntrada(ctx, m);
    }
    case 'GET sim/bandeja':
      return db.select('sim_outbox', { where: { id: ['gt', entero(q.get('desde') ?? 0, 'desde')] }, order: 'id.asc', limit: 200 });
    case 'GET sim/historial': {   // la conversación completa de un número (entrantes y salientes), como en el teléfono
      const [c] = await db.select('conversations', { where: { wa_id: String(q.get('wa_id') ?? ''), line: 'principal' }, limit: 1 });
      if (!c) return { mensajes: [] };
      const ms = await db.select('messages', { where: { conversation_id: c.id }, order: 'created_at.desc', limit: 80,
        columns: 'id,direction,type,body,payload,created_at' });
      return { rol: c.role, modo: c.mode, mensajes: ms.reverse() };
    }
    case 'GET sim/telefonos': {
      const riders = await db.select('riders', { where: { is_active: true }, columns: 'wa_id,full_name,status' });
      const clientes = await db.select('customers', { order: 'created_at.desc', limit: 10, columns: 'wa_id,name' });
      const socios = await db.select('partner_contacts', { limit: 20, columns: 'wa_id,contact_name,partner_id' });
      const ps = socios.length ? await db.select('partners', { where: { id: ['in', [...new Set(socios.map((x) => x.partner_id))]] }, columns: 'id,name' }) : [];
      return { riders, clientes, socios: socios.map((x) => ({ wa_id: x.wa_id, name: ps.find((p) => p.id === x.partner_id)?.name ?? x.contact_name })) };
    }

    // ---------------- tablero y pedidos
    case 'GET api/tablero': return db.rpc('fn_dashboard');
    case 'GET api/pedidos': {
      const where = q.get('estado') ? { status: ['in', q.get('estado').split(',')] } : {};
      return db.select('orders', { where, order: 'created_at.desc', limit: Math.min(200, Number(q.get('limite') ?? 50)),
        columns: 'id,code,status,kind,category_id,currency,product_amount_estimated_minor,product_amount_final_minor,delivery_fee_minor,tip_minor,rider_id,customer_name_snapshot,created_at,delivered_at' });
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
        await db.update('conversations', { id: conv.id }, { state: { ...(conv.state ?? {}), draft_order_id: null } });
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
        return { wa_id: wa, nombre: String(x.nombre ?? '').trim().slice(0, 40) || 'Encargado' };
      }).slice(0, 10);
      const [ya] = await db.select('settings', { where: { key: 'alert_extra' }, limit: 1 });
      if (ya) await db.update('settings', { key: 'alert_extra' }, { value: lista, updated_at: ahoraIso(ctx) });
      else await db.insert('settings', { key: 'alert_extra', value: lista });
      return lista;
    }

    // ---------------- repartidores
    case 'GET api/repartidores': {
      const rs = await db.select('riders', { order: 'full_name.asc' });
      const saldos = await db.select('v_rider_balances');
      const stats = await db.select('v_rider_stats_30d');
      const turnos = await db.select('shifts', { where: { status: ['in', ['open', 'closing']] } });
      return rs.map((r) => ({ ...r, saldos: saldos.filter((s) => s.rider_id === r.id), stats: stats.find((s) => s.rider_id === r.id) ?? null,
        turno: turnos.find((t) => t.rider_id === r.id) ?? null }));
    }
    case 'POST api/repartidores': {
      const fila = { wa_id: String(b.wa_id).replace(/\D/g, ''), full_name: b.full_name, skills: b.skills ?? [], max_concurrent: b.max_concurrent ?? 1,
        vehicle: b.vehicle ?? null, is_active: b.is_active ?? true };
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
    case 'GET api/comercios': return db.select('merchants', { order: 'name.asc' });
    case 'POST api/comercios': {
      const fila = { name: b.name, category_id: b.category_id, phone: b.phone ?? null, address_text: b.address_text ?? null,
        lat: b.lat ?? null, lng: b.lng ?? null, is_active: b.is_active ?? true, default_payer: b.default_payer ?? 'rider', notes_for_rider: b.notes_for_rider ?? null };
      if (!fila.name || !fila.category_id) throw new Error('BAD_MERCHANT');
      return b.id ? (await db.update('merchants', { id: uuid(b.id) }, fila))[0] : (await db.insert('merchants', fila))[0];
    }
    case 'POST api/comercios/:id/pago':   // el dueño le transfiere al comercio
      return { asiento: await db.rpc('fn_record_merchant_payment', { p_merchant: uuid(id), p_order: b.pedido_id ? uuid(b.pedido_id) : null,
        p_payer: 'owner', p_rider: null, p_method: b.metodo === 'cash' ? 'cash' : 'transfer', p_currency: MONEDA(b.moneda),
        p_amount: entero(b.monto_minor, 'monto'), p_reference: b.referencia ?? null, p_actor: quien(admin) }) };
    case 'GET api/catalogo':
      return db.select('catalog_items', { where: q.get('comercio') ? { merchant_id: uuid(q.get('comercio')) } : {}, order: 'name.asc', limit: 500,
        columns: 'id,merchant_id,sku,name,description,price_minor,currency,is_available,requires_prescription,tags,last_verified_at' });
    case 'POST api/catalogo': {
      const fila = { merchant_id: uuid(b.merchant_id), sku: b.sku ?? null, name: b.name, description: b.description ?? null,
        price_minor: entero(b.price_minor, 'precio'), currency: MONEDA(b.currency ?? 'DOP'), is_available: b.is_available ?? true,
        requires_prescription: b.requires_prescription ?? false, tags: b.tags ?? [], last_verified_at: ahoraIso(ctx) };
      if (!fila.name) throw new Error('BAD_ITEM');
      return b.id ? (await db.update('catalog_items', { id: uuid(b.id) }, fila))[0] : (await db.insert('catalog_items', fila))[0];
    }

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
      const d = await db.rpc('fn_dashboard');
      const tarifas = await db.select('delivery_tariffs', { order: 'effective_from.desc', limit: 10 });
      const ajustes = await db.select('settings');
      return { tasa: d.tasa, politica_tasa: await politicaTasa(db), comision_bps: d.comision_bps, tarifa: d.tarifa, historial_tarifas: tarifas, ajustes };
    }
    case 'POST api/ajustes/tarifa':
      return { id: await db.rpc('fn_set_delivery_tariff', { p_actor: admin.user_id, p_category: b.category_id ?? null, p_currency: MONEDA(b.currency ?? 'DOP'),
        p_base: entero(b.base_minor, 'base'), p_included_km: Number(b.included_km), p_per_km: entero(b.per_km_minor, 'por km'),
        p_min: entero(b.min_minor ?? 0, 'mínimo'), p_max_km: Number(b.max_km ?? 15), p_road_factor: Number(b.road_factor ?? 1.35),
        p_round_to: entero(b.round_to_minor ?? 2500, 'redondeo'), p_note: b.note ?? null }) };
    case 'POST api/ajustes/cotizar':   // probar la tarifa: de un comercio a un punto
      return db.rpc('fn_quote_delivery', { p_category: b.category_id ?? 'comida', p_from_lat: Number(b.from_lat), p_from_lng: Number(b.from_lng),
        p_to_lat: Number(b.to_lat), p_to_lng: Number(b.to_lng) });
    case 'POST api/ajustes/zona': {
      const lista = (x) => (Array.isArray(x) ? x : String(x ?? '').split(',')).map((t) => String(t).trim()).filter(Boolean);
      return db.rpc('fn_set_service_area', { p_actor: admin.user_id, p_area: { nombre: String(b.nombre ?? '').trim(),
        centro: { lat: Number(b.lat), lng: Number(b.lng) }, radio_km: Number(b.radio_km), dentro: lista(b.dentro), fuera: lista(b.fuera),
        envios_fuera: b.envios_fuera ?? 'Paquetes o productos se pueden enviar fuera de la zona por guagua o mensajería, con aprobación del encargado.' } });
    }
    case 'POST api/ajustes/zona/probar':
      return db.rpc('fn_zone_check', { p_lat: Number(b.lat), p_lng: Number(b.lng) });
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
      return { id: await db.rpc('fn_set_commission', { p_actor: admin.user_id, p_bps: entero(b.bps, 'bps'), p_note: b.note ?? null }) };

    // ---------------- contabilidad y auditoría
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
