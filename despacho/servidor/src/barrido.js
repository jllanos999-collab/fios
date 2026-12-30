// Red de seguridad que corre cada minuto (cron del Worker / intervalo local):
// si un temporizador se perdió, el pedido no se queda trabado; las alarmas críticas sin atender se repiten.
import { ahoraIso, crearIncidente, porIds, SILENCIO_MS } from './base.js';
import { SIN_CONFIRMAR, VIEJO_MS } from './pedido.js';
import { mirarPendientes } from './fotos.js';
import { actualizarTasa } from './tasa.js';

const CUPO = 20;   // Cloudflare corta en 50 llamadas externas y cada alarma gasta unas 12: lo que no quepa, en el próximo minuto
// Cuánto espera lo que el cliente no ha confirmado. Un envío fuera de la zona no vence mientras lo revisa el encargado y, ya aprobado, dura un día
const vale = (o) => ({ pending: Infinity, approved: 24 * 3600e3 })[o.owner_approval?.status] ?? VIEJO_MS;

export async function barrido(ctx) {
  const ahora = ahoraIso(ctx), cabe = () => (ctx.usadas?.() ?? 0) <= CUPO;
  const enDespacho = await ctx.db.select('orders', { where: { status: 'dispatching' }, limit: 50 });
  for (const o of enDespacho) await ctx.programar(o.id, Date.parse(ahora)).catch((e) => console.error('temporizador', o.code, e.message));   // cada uno se revisa en el suyo

  await ctx.db.update('pending_actions', { status: 'open', expires_at: ['lt', ahora] }, { status: 'expired', resolved_at: ahora });

  const sla = Number((await ctx.db.select('settings', { where: { key: 'critical_ack_sla_seconds' } }))[0]?.value ?? 180);
  const limite = new Date(Date.parse(ahora) - sla * 1000).toISOString();
  const maxRep = Number((await ctx.db.select('settings', { where: { key: 'max_realertas' } }))[0]?.value ?? 3);
  const sinAtender = await ctx.db.select('incidents', { where: { severity: 'critical', status: 'open', created_at: ['lt', limite] }, order: 'created_at.desc', limit: 20 });
  // "Sin repartidor" que ya no lo está (alguien lo tomó, lo asignaron o se canceló): la alarma se cierra sola
  const deDespacho = sinAtender.filter((i) => i.order_id && ['no_rider', 'despacho_trabado'].includes(i.kind));
  const siguen = (await porIds(ctx, 'orders', deDespacho.map((i) => i.order_id))).filter((o) => ['no_rider', 'dispatching'].includes(o.status)).map((o) => o.id);
  const listas = new Set(deDespacho.filter((i) => !siguen.includes(i.order_id)).map((i) => i.id));
  if (listas.size) await ctx.db.update('incidents', { id: ['in', [...listas]], status: 'open' }, { status: 'resolved', resolved_at: ahora, resolution: 'El pedido ya no está sin repartidor' });
  for (const i of sinAtender) {
    if (listas.has(i.id)) continue;
    const ultimo = i.context?.realertado_at;
    const n = Number(i.context?.realertas ?? 0);
    if (n >= maxRep) continue;   // ya se repitió lo suficiente: queda en el panel
    if (ultimo && Date.parse(ultimo) > Date.parse(limite)) continue;
    if (!cabe()) break;
    const context = { ...i.context, realertado_at: ahora, realertas: n + 1, max_realertas: maxRep };
    await ctx.db.update('incidents', { id: i.id }, { context });
    if (ctx.alAlertar) await ctx.alAlertar({ ...i, context, repetida: true });
  }

  // Pedidos que el cliente dejó sin confirmar: al rato se cancelan solos, sin mandarle nada, salvo el que se está armando ahora mismo
  const hace = (ms) => new Date(Date.parse(ahora) - ms).toISOString();
  const viejos = !cabe() ? [] : (await ctx.db.select('orders', { where: { status: ['in', SIN_CONFIRMAR], updated_at: ['lt', hace(VIEJO_MS)] }, order: 'updated_at.desc', limit: 40,
    columns: 'id,code,updated_at,owner_approval' })).filter((o) => new Date(ahora) - new Date(o.updated_at) > vale(o));
  const hablando = viejos.length ? await ctx.db.select('conversations', { where: { last_inbound_at: ['gt', hace(SILENCIO_MS)] }, columns: 'state' }) : [];
  for (const o of viejos.filter((x) => !hablando.some((c) => c.state?.draft_order_id === x.id))) {
    if (!cabe()) break;
    await ctx.db.rpc('fn_transition_order', { p_order: o.id, p_to: 'cancelled', p_actor: 'system', p_actor_id: null, p_reason: 'nadie lo confirmó' }).catch((e) => console.error('sin confirmar', o.code, e.message));
  }

  // Pedido "dispatching" sin ofertas vivas por más de 10 min = algo raro → alarma
  const viejo = new Date(Date.parse(ahora) - 10 * 60e3).toISOString();
  for (const o of enDespacho.filter((x) => new Date(x.updated_at) < new Date(viejo))) {
    if (!cabe()) break;
    const abiertos = await ctx.db.select('incidents', { where: { order_id: o.id, kind: 'despacho_trabado', status: ['in', ['open', 'acknowledged']] } });
    if (!abiertos.length) await crearIncidente(ctx, { tipo: 'despacho_trabado', orderId: o.id, resumen: `${o.code} lleva más de 10 min en despacho` });
  }
  // Tasa del dólar automática (mercado − descuento), cada 6 h; si falla, se queda la anterior
  const tasa = await actualizarTasa(ctx).catch((e) => ({ error: e.message }));
  const fotos = await mirarPendientes(ctx).catch((e) => { console.error('fotos', e); return 0; });
  return { fotos, revisados: enDespacho.length, realertas: sinAtender.length, tasa };
}

export { crearAlertador } from './alertas.js';
