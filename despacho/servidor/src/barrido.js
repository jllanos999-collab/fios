// Red de seguridad que corre cada minuto (cron del Worker / intervalo local):
// si un temporizador se perdió, el pedido no se queda trabado; las alarmas críticas sin atender se repiten.
import { ahoraIso, crearIncidente } from './base.js';
import { alTemporizador } from './despacho.js';
import { mirarPendientes } from './fotos.js';
import { actualizarTasa } from './tasa.js';

export async function barrido(ctx) {
  const ahora = ahoraIso(ctx);
  const enDespacho = await ctx.db.select('orders', { where: { status: 'dispatching' }, limit: 50 });
  for (const o of enDespacho) await alTemporizador(ctx, o.id);

  await ctx.db.update('pending_actions', { status: 'open', expires_at: ['lt', ahora] }, { status: 'expired', resolved_at: ahora });

  const sla = Number((await ctx.db.select('settings', { where: { key: 'critical_ack_sla_seconds' } }))[0]?.value ?? 180);
  const limite = new Date(Date.parse(ahora) - sla * 1000).toISOString();
  const maxRep = Number((await ctx.db.select('settings', { where: { key: 'max_realertas' } }))[0]?.value ?? 3);
  const sinAtender = await ctx.db.select('incidents', { where: { severity: 'critical', status: 'open', created_at: ['lt', limite] }, limit: 20 });
  for (const i of sinAtender) {
    const ultimo = i.context?.realertado_at;
    const n = Number(i.context?.realertas ?? 0);
    if (n >= maxRep) continue;   // ya se repitió lo suficiente: queda en el panel
    if (ultimo && Date.parse(ultimo) > Date.parse(limite)) continue;
    const context = { ...i.context, realertado_at: ahora, realertas: n + 1, max_realertas: maxRep };
    await ctx.db.update('incidents', { id: i.id }, { context });
    if (ctx.alAlertar) await ctx.alAlertar({ ...i, context, repetida: true });
  }

  // Pedido "dispatching" sin ofertas vivas por más de 10 min = algo raro → alarma
  const viejo = new Date(Date.parse(ahora) - 10 * 60e3).toISOString();
  for (const o of enDespacho.filter((x) => x.updated_at < viejo)) {
    const abiertos = await ctx.db.select('incidents', { where: { order_id: o.id, kind: 'despacho_trabado', status: ['in', ['open', 'acknowledged']] } });
    if (!abiertos.length) await crearIncidente(ctx, { tipo: 'despacho_trabado', orderId: o.id, resumen: `${o.code} lleva más de 10 min en despacho` });
  }
  // Tasa del dólar automática (mercado − descuento), cada 6 h; si falla, se queda la anterior
  const tasa = await actualizarTasa(ctx).catch((e) => ({ error: e.message }));
  const fotos = await mirarPendientes(ctx).catch((e) => { console.error('fotos', e); return 0; });
  return { fotos, revisados: enDespacho.length, realertas: sinAtender.length, tasa };
}

export { crearAlertador } from './alertas.js';
