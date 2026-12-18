// Despacho por oleadas. El temporizador lo da un Durable Object (Worker) o setTimeout (local);
// aquí solo está la lógica: ctx.programar(orderId, msEpoch) pide que se llame alTemporizador.
import { ajuste, ahoraIso, enviarA, crearIncidente, formatear } from './base.js';
import { cargarPedido, transicionar, textoPago, gananciaRepartidor, total } from './pedido.js';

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

  for (let ola = ultimaOla + 1; ola <= olas.length; ola++) {
    const final = ola === olas.length;
    const candidatos = ranking.filter((r) => final || r.status !== 'unconfirmed').slice(0, olas[ola - 1]);
    if (!candidatos.length) continue;
    const vence = new Date(Date.parse(ahoraIso(ctx)) + ttl * 1000).toISOString();
    for (const c of candidatos) {
      const [of] = await ctx.db.insert('dispatch_offers', { order_id: orderId, rider_id: c.rider_id, wave: ola, round: ronda, score: c.score,
        score_breakdown: c.breakdown, expires_at: vence }, { ignorarDuplicados: 'order_id,rider_id,round' });
      if (of) await enviarA(ctx, c.wa_id, textoOferta(o, of.id, c), orderId);
    }
    await ctx.programar(orderId, Date.parse(vence) + 500);
    return { ola, enviados: candidatos.map((c) => c.full_name) };
  }

  // Nadie disponible: alarma, aviso honesto al cliente y chequeo rápido a quien está en turno
  await transicionar(ctx, orderId, 'no_rider', 'system', 'despacho', 'oleadas agotadas');
  await crearIncidente(ctx, { severidad: 'critical', tipo: 'no_rider', orderId, resumen: `${o.code}: ningún repartidor aceptó` });
  await enviarA(ctx, o.customer.wa_id, { texto: `Estamos buscando repartidor para tu pedido ${o.code}. Te aviso apenas alguien lo tome 🙏` }, orderId);
  const enTurno = await ctx.db.select('riders', { where: { is_active: true, status: ['in', ['paused', 'unconfirmed', 'busy']] } });
  for (const r of enTurno) {
    await enviarA(ctx, r.wa_id, { texto: '¿Puedes tomar un pedido ahora?',
      botones: [{ id: 'est:available', titulo: 'Sí, disponible' }, { id: 'est:pause', titulo: 'Ahora no' }] });
  }
  return { estado: 'no_rider' };
}

function textoOferta(o, offerId, c) {
  const km = c.breakdown?.km != null ? ` (estás a ~${Number(c.breakdown.km).toFixed(1)} km)` : '';
  return {
    texto: [`🛵 *Nuevo pedido ${o.code}*`,
      `Retiro: ${o.merchant?.name ?? o.pickup_text ?? '-'}${km}`,
      `Entrega: ${o.delivery_quote?.km ? Number(o.delivery_quote.km).toFixed(1) + ' km del retiro' : 'ver al aceptar'}`,
      `Cobrar: ${textoPago(o, total(o))}`,
      `Tu ganancia: ${formatear(gananciaRepartidor(o), o.currency)}`].join('\n'),
    botones: [{ id: `of:si:${offerId}`, titulo: 'Acepto' }, { id: `of:no:${offerId}`, titulo: 'No puedo' }],
  };
}

export async function alTemporizador(ctx, orderId) {
  const [o] = await ctx.db.select('orders', { where: { id: orderId }, limit: 1 });
  if (!o || o.status !== 'dispatching') return { estado: o?.status };
  await ctx.db.update('dispatch_offers', { order_id: orderId, status: 'sent', expires_at: ['lte', ahoraIso(ctx)] },
    { status: 'expired', responded_at: ahoraIso(ctx) });
  const vivas = await ctx.db.select('dispatch_offers', { where: { order_id: orderId, status: 'sent' }, order: 'expires_at.asc' });
  if (vivas.length) { await ctx.programar(orderId, Date.parse(vivas[0].expires_at) + 500); return { esperando: vivas.length }; }
  return lanzarOla(ctx, orderId);
}

// Un repartidor quedó disponible: si hay pedidos sin repartidor, se vuelven a ofrecer
export async function reintentarSinRepartidor(ctx) {
  const pendientes = await ctx.db.select('orders', { where: { status: 'no_rider' }, order: 'created_at.asc', limit: 5 });
  for (const p of pendientes) await iniciarDespacho(ctx, p.id);
  return pendientes.length;
}
