// Red de seguridad que corre cada minuto (cron del Worker / intervalo local):
// si un temporizador se perdió, el pedido no se queda trabado; las alarmas críticas sin atender se repiten.
import { ahoraIso, crearIncidente } from './base.js';
import { alTemporizador } from './despacho.js';

export async function barrido(ctx) {
  const ahora = ahoraIso(ctx);
  const enDespacho = await ctx.db.select('orders', { where: { status: 'dispatching' }, limit: 50 });
  for (const o of enDespacho) await alTemporizador(ctx, o.id);

  await ctx.db.update('pending_actions', { status: 'open', expires_at: ['lt', ahora] }, { status: 'expired', resolved_at: ahora });

  const sla = Number((await ctx.db.select('settings', { where: { key: 'critical_ack_sla_seconds' } }))[0]?.value ?? 180);
  const limite = new Date(Date.parse(ahora) - sla * 1000).toISOString();
  const sinAtender = await ctx.db.select('incidents', { where: { severity: 'critical', status: 'open', created_at: ['lt', limite] }, limit: 20 });
  for (const i of sinAtender) {
    const ultimo = i.context?.realertado_at;
    if (ultimo && Date.parse(ultimo) > Date.parse(limite)) continue;
    await ctx.db.update('incidents', { id: i.id }, { context: { ...i.context, realertado_at: ahora } });
    if (ctx.alAlertar) await ctx.alAlertar({ ...i, repetida: true });
  }

  // Pedido "dispatching" sin ofertas vivas por más de 10 min = algo raro → alarma
  const viejo = new Date(Date.parse(ahora) - 10 * 60e3).toISOString();
  for (const o of enDespacho.filter((x) => x.updated_at < viejo)) {
    const abiertos = await ctx.db.select('incidents', { where: { order_id: o.id, kind: 'despacho_trabado', status: ['in', ['open', 'acknowledged']] } });
    if (!abiertos.length) await crearIncidente(ctx, { tipo: 'despacho_trabado', orderId: o.id, resumen: `${o.code} lleva más de 10 min en despacho` });
  }
  return { revisados: enDespacho.length, realertas: sinAtender.length };
}

// Gancho de alarma: avisa por WhatsApp a los administradores que tengan número de alertas
export function crearAlertador(db, canal) {
  return async (i) => {
    if (i.severity !== 'critical') return;
    const admins = await db.select('admin_users');
    for (const a of admins.filter((x) => x.alert_wa_id)) {
      await canal.enviar(a.alert_wa_id, { texto: `🚨 ${i.repetida ? '(SIN ATENDER) ' : ''}${i.summary}` }).catch(() => {});
    }
  };
}
