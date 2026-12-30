// Despacho por oleadas. El temporizador lo da un Durable Object (Worker) o setTimeout (local); aquí solo está la lógica:
// ctx.programar(orderId, msEpoch, tarea) pide que a esa hora corra TAREAS[tarea] (sin tarea: 'oleada'), aparte y con su propio cupo de llamadas externas.
import { ajuste, ahoraIso, enviarA, enviarRepartidores, crearIncidente, formatear, porIds } from './base.js';
import { cargarPedido, transicionar, textoPago, gananciaRepartidor, total, VIEJO_MS } from './pedido.js';

export async function iniciarDespacho(ctx, orderId) {
  const [o] = await ctx.db.select('orders', { where: { id: orderId }, limit: 1 });
  const nuevaRonda = o.status === 'no_rider';
  if (o.status === 'confirmed' || nuevaRonda) await ctx.db.rpc('fn_transition_order', {
    p_order: orderId, p_to: 'dispatching', p_actor: 'system', p_actor_id: 'despacho', p_reason: nuevaRonda ? 'nueva ronda' : 'inicio de despacho' });
  return lanzarOla(ctx, orderId, nuevaRonda);
}

async function lanzarOla(ctx, orderId, nuevaRonda = false) {
  const o = await cargarPedido(ctx, orderId);
  if (o.status !== 'dispatching') return { estado: o.status };
  const olas = await ajuste(ctx, 'offer_wave_sizes', [2, 999]);
  const ttl = Number(await ajuste(ctx, 'offer_ttl_seconds', 45));
  const previas = await ctx.db.select('dispatch_offers', { where: { order_id: orderId }, columns: 'wave,round' });
  const rondaPrevia = previas.reduce((m, x) => Math.max(m, x.round), 0);
  const ronda = nuevaRonda ? rondaPrevia + 1 : Math.max(rondaPrevia, 1);
  const ultimaOla = previas.filter((x) => x.round === ronda).reduce((m, x) => Math.max(m, x.wave), 0);
  const ranking = await ctx.db.rpc('fn_rank_riders', { p_order: orderId, p_round: ronda });

  // Primero todas las olas de repartidores; el dueño va solo en una ola extra, si ninguno lo tomó
  const repartidores = ranking.filter((r) => !r.breakdown?.dueno), duenos = ranking.filter((r) => r.breakdown?.dueno);
  for (let ola = ultimaOla + 1; ola <= olas.length + 1; ola++) {
    const ultimoRecurso = ola === olas.length + 1, final = ola === olas.length;
    const candidatos = ultimoRecurso ? duenos : repartidores.filter((r) => final || r.status !== 'unconfirmed').slice(0, olas[ola - 1]);
    if (!candidatos.length) continue;
    const vence = new Date(Date.parse(ahoraIso(ctx)) + ttl * 1000).toISOString();
    const ofertas = await ctx.db.insert('dispatch_offers', candidatos.map((c) => ({ order_id: orderId, rider_id: c.rider_id, wave: ola, round: ronda, score: c.score,
      score_breakdown: c.breakdown, expires_at: vence })), { ignorarDuplicados: 'order_id,rider_id,round' });
    await ctx.programar(orderId, Date.parse(vence) + 500);
    const de = new Map(candidatos.map((c) => [c.rider_id, c]));
    await enviarRepartidores(ctx, ofertas.map((of) => ({ wa_id: de.get(of.rider_id).wa_id, salida: textoOferta(o, of.id, de.get(of.rider_id), ultimoRecurso) })), orderId);
    return { ola, enviados: candidatos.map((c) => c.full_name) };
  }

  // Nadie disponible. Los avisos van aparte: dueño, encargados, cliente y repartidores no caben en el mensaje de quien confirmó
  await transicionar(ctx, orderId, 'no_rider', 'system', 'despacho', 'oleadas agotadas');
  await ctx.programar(orderId, Date.parse(ahoraIso(ctx)), 'avisar');
  return { estado: 'no_rider' };
}

// Sin repartidor: aviso honesto al cliente, alarma y pregunta rápida a quien está en turno. Si ya había pasado con este pedido,
// ni se le repite al cliente ni se abre otra alarma mientras la primera siga sin cerrar
async function avisarSinRepartidor(ctx, orderId) {
  const o = await cargarPedido(ctx, orderId);
  if (o?.status !== 'no_rider') return { estado: o?.status };   // alguien lo tomó o se canceló
  const antes = await ctx.db.select('incidents', { where: { order_id: orderId, kind: 'no_rider' }, columns: 'status' });
  if (!antes.length) await enviarA(ctx, o.customer.wa_id, { texto: `Todavía no hay un repartidor libre para tu pedido ${o.code}. Sigo buscando y te aviso apenas alguien lo tome 🙏` }, orderId)
    .catch((e) => console.error('aviso al cliente', o.code, e.message));
  if (!antes.some((i) => ['open', 'acknowledged'].includes(i.status))) await crearIncidente(ctx, { severidad: 'critical', tipo: 'no_rider', orderId, resumen: `${o.code}: ningún repartidor aceptó` });
  const enTurno = await ctx.db.select('riders', { where: { is_active: true, status: ['in', ['paused', 'unconfirmed', 'busy']], ...(o.area_id ? { area_id: o.area_id } : {}) } });
  const numerosDueno = new Set((await ctx.db.select('admin_users', { where: { role: 'owner' }, columns: 'alert_wa_id' })).map((a) => a.alert_wa_id));
  const preguntar = enTurno.filter((r) => r.wa_id !== o.customer.wa_id && !numerosDueno.has(r.wa_id));   // ni a quien pidió, ni al dueño (ya tiene la alarma)
  await enviarRepartidores(ctx, preguntar.map((r) => ({ wa_id: r.wa_id, salida: { texto: '¿Puedes tomar un pedido ahora?',
    botones: [{ id: 'est:available', titulo: 'Sí, disponible' }, { id: 'est:pause', titulo: 'Ahora no' }] } })), null, { sinRepetirMs: 5 * 60e3 });
  return { estado: 'no_rider' };
}

function textoOferta(o, offerId, c, ultimoRecurso) {
  const km = c.breakdown?.km != null ? ` (estás a ~${Number(c.breakdown.km).toFixed(1)} km)` : '';
  return {
    texto: [`🛵 *Nuevo pedido ${o.code}*`, ...(ultimoRecurso ? ['⚠️ Ningún repartidor lo ha tomado. ¿Lo llevas tú?'] : []),
      `Retiro: ${o.merchant?.name ?? o.pickup_text ?? 'el cliente no dijo en qué negocio'}${km}`,
      ...(o.merchant ? [] : o.items.map((i) => `• ${Number(i.qty)} × ${i.description}`)),
      `Entrega: ${o.delivery_quote?.km ? Number(o.delivery_quote.km).toFixed(1) + ' km del retiro' : 'ver al aceptar'}`,
      `Cobrar: ${textoPago(o, total(o))}`,
      `Tu ganancia: ${formatear(gananciaRepartidor(o), o.currency)}`].join('\n'),
    botones: [{ id: `of:si:${offerId}`, titulo: 'Acepto' }, { id: `of:no:${offerId}`, titulo: 'No puedo' }],
  };
}

// Venció una oleada (o la revisa el repaso de cada minuto)
export async function alTemporizador(ctx, orderId) {
  const [o] = await ctx.db.select('orders', { where: { id: orderId }, limit: 1 });
  if (!o || o.status !== 'dispatching') return { estado: o?.status };
  await ctx.db.update('dispatch_offers', { order_id: orderId, status: 'sent', expires_at: ['lte', ahoraIso(ctx)] },
    { status: 'expired', responded_at: ahoraIso(ctx) });
  const vivas = await ctx.db.select('dispatch_offers', { where: { order_id: orderId, status: 'sent' }, order: 'expires_at.asc' });
  if (vivas.length) { await ctx.programar(orderId, Date.parse(vivas[0].expires_at) + 500); return { esperando: vivas.length }; }
  return lanzarOla(ctx, orderId);
}

// Un repartidor quedó disponible: si hay pedidos sin repartidor, se vuelven a ofrecer. Cada uno lo hace su propio temporizador, con su propio
// cupo de llamadas externas (varios a la vez no cabrían en el mensaje del repartidor), empezando por el que más ha esperado.
// Los de hace horas no: quizás el cliente ya no lo quiere; el equipo lo cancela o lo vuelve a ofrecer desde el panel
export async function reintentarSinRepartidor(ctx, wa) {
  const [r] = await ctx.db.select('riders', { where: { wa_id: wa }, limit: 1 });   // solo los de su provincia
  const pendientes = await ctx.db.select('orders', { where: { status: 'no_rider', updated_at: ['gt', new Date(Date.parse(ahoraIso(ctx)) - VIEJO_MS).toISOString()],
    ...(r?.area_id ? { area_id: r.area_id } : {}) }, order: 'created_at.asc', limit: 20 });
  const suyo = (await porIds(ctx, 'customers', pendientes.map((p) => p.customer_id))).find((c) => c.wa_id === wa)?.id;   // su propio pedido no se le ofrece a él
  let k = 0;
  for (const p of pendientes) if (p.customer_id !== suyo) await ctx.programar(p.id, Date.parse(ahoraIso(ctx)) + 3000 * k++, 'reofrecer');
  return pendientes.length;
}
async function reofrecer(ctx, orderId) {
  const [o] = await ctx.db.select('orders', { where: { id: orderId }, limit: 1 });
  return o?.status === 'no_rider' ? iniciarDespacho(ctx, orderId) : alTemporizador(ctx, orderId);   // o ya se volvió a ofrecer
}

export const TAREAS = { oleada: alTemporizador, reofrecer, avisar: avisarSinRepartidor };
