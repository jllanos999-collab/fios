// Pedidos: totales, resumen (armado por el SISTEMA, nunca por la IA), transiciones con avisos
// y los botones de avance del repartidor.
import { equivalente } from '../../ia/lib/numeros.js';
import { formatear, enviarA, primerNombre, crearIncidente } from './base.js';

let sinEmbebido = false;
export async function cargarPedido(ctx, id) {
  if (ctx.db.pedidoCompleto && !sinEmbebido) {
    try {
      const o = await ctx.db.pedidoCompleto(id);
      if (!o) return null;
      o.merchant ??= undefined; o.rider ??= undefined;   // misma forma que la versión por partes
      return o;
    } catch (e) { if (!/relationship|PGRST/i.test(e.message)) throw e; sinEmbebido = true; }   // sin relación: por partes
  }
  const [o] = await ctx.db.select('orders', { where: { id }, limit: 1 });
  if (!o) return null;
  o.items = await ctx.db.select('order_items', { where: { order_id: id }, order: 'created_at.asc' });
  if (o.merchant_id) [o.merchant] = await ctx.db.select('merchants', { where: { id: o.merchant_id }, limit: 1 });
  [o.customer] = await ctx.db.select('customers', { where: { id: o.customer_id }, limit: 1 });
  if (o.rider_id) [o.rider] = await ctx.db.select('riders', { where: { id: o.rider_id }, limit: 1 });
  return o;
}

export const SIN_CONFIRMAR = ['draft', 'awaiting_customer_confirmation'];
// Un pedido que lleva esto sin moverse ya es viejo: sin confirmar, se cancela solo; sin repartidor, no se vuelve a ofrecer solo
export const VIEJO_MS = 6 * 3600e3;
// Envío fuera de la zona que el encargado está revisando o ya aprobó: sigue su camino aunque el cliente hable de otra cosa
export const conEncargado = (o) => ['pending', 'approved'].includes(o?.owner_approval?.status);

const n = (x) => (x == null ? null : Number(x));
export function producto(o) {
  if (o.kind === 'parcel') return 0;
  return n(o.product_amount_final_minor) ?? n(o.product_amount_estimated_minor) ?? 0;
}
// Mandado o compra sin precio dicho: el monto de los productos se sabe en caja (no se exige un tope)
export const sinPrecio = (o) => o.kind !== 'parcel' && o.product_amount_final_minor == null && o.product_amount_estimated_minor == null;
export const total = (o) => producto(o) + n(o.delivery_fee_minor) + n(o.tip_minor);
export const gananciaRepartidor = (o) => Math.round(n(o.delivery_fee_minor) * n(o.rider_share_bps ?? 6000) / 10000);

// Texto del plan de pago: "Efectivo con US$20.00 (= RD$1,190.00 a 59.50) → vuelto RD$240.00"
export function textoPago(o, tot = total(o)) {
  const p = o.payment_plan || {};
  if (sinPrecio(o)) return p.method === 'transfer' ? 'Transferencia (el total se confirma en caja)'
    : `Efectivo${p.tender_minor ? ` (con ${formatear(p.tender_minor, p.currency ?? o.currency)})` : ''}: delivery + lo que salga en caja`;
  if (p.method === 'transfer') return `Transferencia por ${formatear(tot, o.currency)}`;
  if (p.tender_minor && p.currency && p.currency !== o.currency && p.rate) {
    const eq = equivalente(p.tender_minor, p.currency, o.currency, p.rate);
    const vuelto = eq - tot;
    return `Efectivo con ${formatear(p.tender_minor, p.currency)} (= ${formatear(eq, o.currency)} a ${p.rate})` +
      (vuelto > 0 ? ` → vuelto ${formatear(vuelto, o.currency)}` : vuelto < 0 ? ` → FALTAN ${formatear(-vuelto, o.currency)}` : '');
  }
  if (p.tender_minor && (p.currency ?? o.currency) === o.currency) {
    const vuelto = p.tender_minor - tot;
    return `Efectivo con ${formatear(p.tender_minor, o.currency)}` + (vuelto > 0 ? ` → vuelto ${formatear(vuelto, o.currency)}` : '');
  }
  return `Efectivo ${formatear(tot, o.currency)}`;
}

export function textoResumen(o) {
  const l = [`🧾 *Resumen de tu pedido ${o.code}*`];
  if (o.merchant) l.push(o.merchant.name);
  else if (o.pickup_text) l.push(`${o.kind === 'parcel' ? '📦 Lo recogemos en' : '🛒 Lo compramos en'}: ${o.pickup_text}`);
  let referencial = false;
  for (const it of o.items) {
    const precio = it.line_total_minor != null ? ` — ${formatear(Number(it.line_total_minor), o.currency)}` : '';
    l.push(`• ${Number(it.qty)} × ${it.description}${precio}`);
  }
  if (o.delivery_quote?.precio_referencial) referencial = true;
  if (o.kind !== 'parcel') {
    const est = o.items.some((i) => i.unit_price_minor == null);
    if (sinPrecio(o)) l.push('Productos: lo que salga en caja (te avisamos el monto)');
    else l.push(`Productos: ${formatear(producto(o), o.currency)}${est ? ' (aprox.; se confirma en caja)' : ''}${referencial ? ' *' : ''}`);
  }
  const km = o.delivery_quote?.km;
  if (o.shipping_mode === 'intercity') l.push(`Envío a ${o.destination_place ?? 'fuera de la zona'} (guagua/mensajería): ${formatear(Number(o.delivery_fee_minor), o.currency)}`);
  else l.push(`Delivery${km ? ` (${o.delivery_quote?.origen_aprox ? 'aprox. ' : ''}${Number(km).toFixed(1)} km)` : ''}: ${formatear(Number(o.delivery_fee_minor), o.currency)}`);
  if (Number(o.tip_minor)) l.push(`Propina: ${formatear(Number(o.tip_minor), o.currency)}`);
  l.push(sinPrecio(o) ? `*Total: ${formatear(total(o), o.currency)} + los productos*` : `*Total: ${formatear(total(o), o.currency)}*`);
  l.push(`Pago: ${textoPago(o)}`);
  if (o.dropoff_reference) l.push(`📍 ${o.dropoff_reference}`);
  if (o.shipping_mode === 'intercity' && o.notes) l.push(`📦 ${o.notes}`);
  if (referencial) l.push('* Precio referencial: el repartidor lo confirma en caja.');
  return l.join('\n');
}

// Cobros exactos según el plan acordado (con la tasa congelada en el resumen)
export function pagosExactos(o) {
  const t = total(o), p = o.payment_plan || {};
  if (p.method === 'transfer') return [{ method: 'transfer', received_by: 'house', currency: o.currency, amount_minor: t }];
  if (p.tender_minor && p.currency && p.currency !== o.currency && p.rate) {
    const eq = equivalente(p.tender_minor, p.currency, o.currency, p.rate);
    if (eq < t) return null;   // no alcanza: hay que preguntar
    const pagos = [{ method: 'cash', received_by: 'rider', currency: p.currency, amount_minor: p.tender_minor, rate_usd_to_dop: p.rate }];
    if (eq > t) pagos.push({ method: 'cash', received_by: 'rider', currency: o.currency, amount_minor: -(eq - t) });
    return pagos;
  }
  return [{ method: 'cash', received_by: 'rider', currency: o.currency, amount_minor: t }];
}

export async function registrarPagos(ctx, o, pagos, quien) {
  for (const p of pagos) {
    await ctx.db.insert('order_payments', { order_id: o.id, method: p.method, received_by: p.received_by, currency: p.currency,
      amount_minor: p.amount_minor, rate_usd_to_dop: p.rate_usd_to_dop ?? (o.payment_plan?.rate && p.currency !== o.currency ? o.payment_plan.rate : null),
      recorded_by: quien });
  }
}

// ---------------------------------------------------------------- transiciones + avisos
export async function transicionar(ctx, orderId, a, actor, actorId = null, motivo = null) {
  await ctx.db.rpc('fn_transition_order', { p_order: orderId, p_to: a, p_actor: actor, p_actor_id: actorId, p_reason: motivo });
  const o = await cargarPedido(ctx, orderId);
  await avisar(ctx, o, a);
  return o;
}

// Para transiciones hechas dentro de SQL (p.ej. fn_claim_offer → assigned)
export async function notificar(ctx, orderId, a) {
  const o = await cargarPedido(ctx, orderId);
  await avisar(ctx, o, a);
  return o;
}

const cliente = (o) => o.customer?.wa_id;
async function avisar(ctx, o, a) {
  const r = o.rider ? primerNombre(o.rider.full_name) : '';
  switch (a) {
    case 'assigned':
      await enviarA(ctx, cliente(o), { texto: `🛵 ${r} tomó tu pedido ${o.code} y va a retirarlo.` }, o.id);
      await enviarA(ctx, o.rider.wa_id, detalleRepartidor(o), o.id);
      if (o.shipping_mode === 'intercity' && o.pickup_lat != null) await enviarA(ctx, o.rider.wa_id, { ubicacion: { lat: o.pickup_lat, lng: o.pickup_lng, nombre: `Retiro ${o.code}` } }, o.id);
      if (o.dropoff_lat != null) await enviarA(ctx, o.rider.wa_id, { ubicacion: { lat: o.dropoff_lat, lng: o.dropoff_lng, nombre: `Entrega ${o.code}` } }, o.id);
      break;
    case 'at_pickup': await enviarA(ctx, o.rider.wa_id, botonesRetiro(o), o.id); break;
    case 'picked_up':
      await enviarA(ctx, cliente(o), { texto: `Tu pedido ${o.code} va en camino 🛵` }, o.id);
      await enviarA(ctx, o.rider.wa_id, o.merchant ? botonesPagoComercio(o) : botonesEntrega(o), o.id);
      break;
    case 'delivered':
      await enviarA(ctx, cliente(o), { texto: `✅ ¡Pedido ${o.code} entregado! Gracias por preferirnos 🙌` }, o.id);
      await enviarA(ctx, o.rider.wa_id, { texto: `✅ ${o.code} cerrado. Tu ganancia: ${formatear(gananciaRepartidor(o), o.currency)}` +
        (Number(o.tip_minor) ? ` + propina ${formatear(Number(o.tip_minor), o.currency)}` : '') + '.',
        botones: [{ id: 'est:available', titulo: 'Sigo disponible' }, { id: 'est:pause', titulo: 'Pausa' }, { id: 'est:off_shift', titulo: 'Terminé turno' }] }, o.id);
      break;
    case 'cancelled':
      await enviarA(ctx, cliente(o), { texto: `Pedido ${o.code} cancelado.` }, o.id);
      if (o.rider) await enviarA(ctx, o.rider.wa_id, { texto: `⚠️ El pedido ${o.code} fue cancelado. No lo retires.` }, o.id);
      break;
    default:
  }
}

export function detalleRepartidor(o) {
  const l = [`✅ *${o.code} es tuyo*`];
  if (o.merchant) l.push(`Retiro: ${o.merchant.name}${o.merchant.address_text ? ' · ' + o.merchant.address_text : ''}`);
  else if (o.pickup_text) l.push(`Retiro: ${o.pickup_text}`);
  else if (o.kind !== 'parcel') l.push('Retiro: el cliente no dijo en qué negocio');
  for (const it of o.items) l.push(`• ${Number(it.qty)} × ${it.description}`);
  l.push(`Cliente: ${o.customer_name_snapshot || o.customer?.name || 'cliente'}`);
  if (o.dropoff_reference) l.push(`Referencia: ${o.dropoff_reference}`);
  if (o.shipping_mode === 'intercity') {
    l.push(`🚌 Llevar a: ${o.dropoff_text ?? 'ver con el encargado'} (envío a ${o.destination_place ?? 'fuera de la zona'})`);
  }
  if (o.notes) l.push(`Notas: ${o.notes}`);
  l.push(`Cobrar: ${textoPago(o)}`);
  if (o.merchant?.notes_for_rider) l.push(`Nota: ${o.merchant.notes_for_rider}`);
  return { texto: l.join('\n'), botones: [{ id: `rp:llegue:${o.id}`, titulo: 'Llegué al comercio' }, { id: `rp:problema:${o.id}`, titulo: 'Tengo un problema' }] };
}

export function botonesRetiro(o) {
  if (o.kind === 'parcel') return { texto: 'Avísame cuando tengas el paquete.', botones: [{ id: `rp:retire_ok:${o.id}`, titulo: 'Ya lo tengo' }] };
  if (sinPrecio(o)) return { texto: 'Cuando pagues, toca el botón y escríbeme cuánto salió el ticket.', botones: [{ id: `rp:retire_dif:${o.id}`, titulo: 'Escribir monto' }] };
  const est = producto(o);
  return { texto: `Cuando pagues/retires: ¿el ticket salió en ${formatear(est, o.currency)}?`,
    botones: [{ id: `rp:retire_ok:${o.id}`, titulo: `Sí, ${formatear(est, o.currency)}`.slice(0, 20) }, { id: `rp:retire_dif:${o.id}`, titulo: 'Salió distinto' }] };
}
export const botonesPagoComercio = (o) => ({ texto: `¿Ya le pagaste a ${o.merchant.name}?`,
  botones: [{ id: `rp:pague:${o.id}`, titulo: 'Ya le pagué' }, { id: `rp:pago_luego:${o.id}`, titulo: 'Le pago después' }] });
export const botonesEntrega = (o) => ({ texto: `Al entregar: cobrar ${textoPago(o)}`,
  botones: [{ id: `rp:cobro_ok:${o.id}`, titulo: 'Entregado y cobrado' }, { id: `rp:cobro_dif:${o.id}`, titulo: 'Cobré distinto' },
            { id: `rp:problema:${o.id}`, titulo: 'Tengo un problema' }] });

// El ticket salió muy distinto: el cliente decide antes de seguir
export async function pedirAprobacionTicket(ctx, o, minor) {
  await enviarA(ctx, cliente(o), { texto: `El total en caja de tu pedido ${o.code} salió en ${formatear(minor, o.currency)} ` +
    `(estimado ${formatear(n(o.product_amount_estimated_minor), o.currency)}). ¿Seguimos?`,
    botones: [{ id: `ped:ticket_ok:${o.id}`, titulo: 'Sí, sigue' }, { id: `ped:ticket_no:${o.id}`, titulo: 'No, cancelar' }] }, o.id);
  await crearIncidente(ctx, { severidad: 'info', tipo: 'ticket_fuera_de_rango', orderId: o.id, riderId: o.rider_id,
    resumen: `${o.code}: ticket ${formatear(minor, o.currency)} vs estimado ${formatear(n(o.product_amount_estimated_minor), o.currency)}` });
}
