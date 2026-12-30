// Botones: la vía determinística. Nunca pasan por la IA y funcionan aunque la conversación esté en modo humano.
//   ped:conf|camb|canc|ticket_ok|ticket_no:<orderId>        (cliente)
//   of:si|no:<offerId>                                       (repartidor)
//   est:available|pause|off_shift|cerrar                     (repartidor)
//   rp:llegue|retire_ok|retire_dif|pague|pago_luego|cobro_ok|cobro_dif|problema:<orderId>   (repartidor)
//   pa:<pendingId>:si|no|DOP|USD                             (respuesta a una pregunta del sistema)
import { ahoraIso, crearIncidente, enviar, escalar, guardarEstado } from './base.js';
import { cargarPedido, SIN_CONFIRMAR, transicionar } from './pedido.js';
import { iniciarDespacho } from './despacho.js';
import { aplicarCliente, asegurarCliente, elOtro } from './cliente.js';
import { ejecutar, resolverPendienteRepartidor, riderDe } from './repartidor.js';

export async function procesarBoton(ctx, conv, id) {
  const [pref, accion, arg] = String(id).split(':');
  switch (pref) {
    case 'ped': return botonPedido(ctx, conv, accion, arg);
    case 'pa': return resolverPendiente(ctx, conv, accion, arg);
    case 'of': case 'est': case 'rp': {
      const rider = await riderDe(ctx, conv);
      if (!rider || conv.role !== 'rider') return enviar(ctx, conv, { texto: 'Ese botón es solo para repartidores.' });
      if (conv.state?.modo_cliente_hasta) await guardarEstado(ctx, conv, { modo_cliente_hasta: null });   // volvió a trabajar
      if (pref === 'of') return ejecutar(ctx, conv, rider, { tipo: accion === 'si' ? 'aceptar' : 'rechazar', offerId: arg });
      if (pref === 'est') {
        if (accion === 'cerrar') return ejecutar(ctx, conv, rider, { tipo: 'cerrar_turno' });
        return ejecutar(ctx, conv, rider, { tipo: 'estado', a: accion === 'pause' ? 'paused' : accion, fuente: 'button' });
      }
      return botonRepartidor(ctx, conv, rider, accion, arg);
    }
    default: return enviar(ctx, conv, { texto: 'Ese botón ya no es válido.' });
  }
}

async function botonPedido(ctx, conv, accion, orderId) {
  const o = await cargarPedido(ctx, orderId);
  const cliente = await asegurarCliente(ctx, conv);
  if (!o || o.customer_id !== cliente.id) return enviar(ctx, conv, { texto: 'Ese pedido no es tuyo.' });
  // Botones de un resumen de hace rato: ese pedido ya venció, se canceló o se entregó
  if (['conf', 'camb', 'canc'].includes(accion)) {
    if (o.status === 'cancelled') return enviar(ctx, conv, { texto: accion === 'canc' ? `El pedido *${o.code}* ya está cancelado 👍` : `El pedido *${o.code}* ya no está activo 🙏 Dime qué quieres y te lo armo de nuevo.` }, o.id);
    if (['delivered', 'closed'].includes(o.status)) return enviar(ctx, conv, { texto: `El pedido *${o.code}* ya fue entregado 👍 Si hubo algún problema, cuéntame.` }, o.id);
  }
  const actual = conv.state?.draft_order_id === o.id;   // el que se está armando; si no, es de antes y no toca lo de ahora
  switch (accion) {
    case 'conf': {
      if (o.status !== 'awaiting_customer_confirmation') return enviar(ctx, conv, { texto: `El pedido ${o.code} ya no está esperando confirmación.` }, o.id);
      if (o.shipping_mode === 'intercity' && o.owner_approval?.status !== 'approved') return enviar(ctx, conv, { texto: 'Tu envío todavía está con el encargado; te aviso apenas lo apruebe 🙏' }, o.id);
      await ctx.db.rpc('fn_transition_order', { p_order: o.id, p_to: 'confirmed', p_actor: 'customer', p_actor_id: conv.wa_id, p_reason: 'botón' });
      const aparte = actual && conv.state.aparte;   // había pedido algo de otro negocio: sigue ese
      if (actual) await guardarEstado(ctx, conv, { draft_order_id: null, vistos: null, aparte: null });
      await ctx.db.update('conversations', { id: conv.id }, { active_order_id: o.id });
      await enviar(ctx, conv, { texto: `✅ ¡Confirmado! Tu pedido es el *${o.code}*. Ya estamos buscando repartidor.` + (aparte ? `\n\n¿Te armo ahora ${elOtro(aparte)}?` : '') }, o.id);
      return iniciarDespacho(ctx, o.id);
    }
    case 'camb':
      if (o.status === 'awaiting_customer_confirmation') {
        await ctx.db.rpc('fn_transition_order', { p_order: o.id, p_to: 'draft', p_actor: 'customer', p_actor_id: conv.wa_id, p_reason: 'quiere cambiar' });
      }
      if (!actual && SIN_CONFIRMAR.includes(o.status)) await guardarEstado(ctx, conv, { draft_order_id: o.id });   // vuelve a ser el que se arma
      return enviar(ctx, conv, { texto: 'Dale, ¿qué cambiamos?' }, o.id);
    case 'canc':
      if (!['draft', 'awaiting_customer_confirmation', 'confirmed', 'dispatching'].includes(o.status)) {
        return escalar(ctx, conv, { motivo: `cliente quiere cancelar ${o.code} en estado ${o.status}`, orderId: o.id, severidad: 'warning',
          aviso: 'Tu pedido ya está en camino; te comunico con una persona para ver la cancelación 🙏' });
      }
      await transicionar(ctx, o.id, 'cancelled', 'customer', conv.wa_id, 'cliente canceló');
      if (actual) await guardarEstado(ctx, conv, { draft_order_id: null, aparte: null });
      return;
    case 'ticket_ok': case 'ticket_no': {
      const abiertos = await ctx.db.select('pending_actions', { where: { conversation_id: conv.id, kind: 'ticket_approval', status: 'open' } });
      const p = abiertos.find((x) => x.payload.order_id === o.id);
      if (!p || o.status !== 'at_pickup') return enviar(ctx, conv, { texto: 'Esa pregunta ya fue respondida.' }, o.id);
      await ctx.db.update('pending_actions', { id: p.id }, { status: accion === 'ticket_ok' ? 'accepted' : 'rejected', resolved_at: ahoraIso(ctx) });
      if (accion === 'ticket_no') {
        await crearIncidente(ctx, { severidad: 'critical', tipo: 'ticket_rechazado', orderId: o.id, riderId: o.rider_id, conv, bloqueante: true,
          resumen: `${o.code}: el cliente no acepta el ticket; cancelar o ajustar desde el panel` });
        await enviar(ctx, conv, { texto: 'Entendido. Una persona del equipo te escribe para resolverlo 🙏' }, o.id);
        const [rc] = await ctx.db.select('conversations', { where: { wa_id: o.rider.wa_id, line: 'principal' }, limit: 1 });
        return enviar(ctx, rc, { texto: `⛔ No pagues el ${o.code}: el cliente no aceptó el monto. Espera instrucciones.` }, o.id);
      }
      await ctx.db.update('orders', { id: o.id }, { product_amount_final_minor: p.payload.minor });
      await enviar(ctx, conv, { texto: 'Perfecto, seguimos 👍' }, o.id);
      return transicionar(ctx, o.id, 'picked_up', 'rider', o.rider_id, 'cliente aprobó ticket');
    }
    default: return enviar(ctx, conv, { texto: 'Ese botón ya no es válido.' });
  }
}

async function botonRepartidor(ctx, conv, rider, accion, orderId) {
  const o = await cargarPedido(ctx, orderId);
  if (!o || o.rider_id !== rider.id) return enviar(ctx, conv, { texto: 'Ese pedido no está a tu nombre.' });
  switch (accion) {
    case 'llegue': return ejecutar(ctx, conv, rider, { tipo: 'llegue', orderId });
    case 'retire_ok': return ejecutar(ctx, conv, rider, { tipo: 'retire', orderId });
    case 'retire_dif':
      await guardarEstado(ctx, conv, { esperando: { tipo: 'ticket', orderId } });
      return enviar(ctx, conv, { texto: '¿En cuánto salió el ticket? Escríbelo en números (ej. 1250).' }, orderId);
    case 'pague': return ejecutar(ctx, conv, rider, { tipo: 'pague_comercio', orderId });
    case 'pago_luego': return ejecutar(ctx, conv, rider, { tipo: 'pago_luego', orderId });
    case 'cobro_ok': return ejecutar(ctx, conv, rider, { tipo: 'cobro', orderId });
    case 'cobro_dif':
      await guardarEstado(ctx, conv, { esperando: { tipo: 'cobro', orderId } });
      return enviar(ctx, conv, { texto: 'Dime cuánto cobraste y en qué moneda, y si diste vuelto (ej. "cobré 20 dólares y di 300 pesos de vuelto").' }, orderId);
    case 'problema': return ejecutar(ctx, conv, rider, { tipo: 'problema', orderId });
    default: return enviar(ctx, conv, { texto: 'Ese botón ya no es válido.' });
  }
}

export async function resolverPendiente(ctx, conv, pendingId, resp) {
  const [p] = await ctx.db.select('pending_actions', { where: { id: pendingId }, limit: 1 });
  if (!p || p.conversation_id !== conv.id || p.status !== 'open') return enviar(ctx, conv, { texto: 'Esa pregunta ya fue respondida.' });
  if (Date.parse(p.expires_at) < Date.parse(ahoraIso(ctx))) {
    await ctx.db.update('pending_actions', { id: p.id }, { status: 'expired', resolved_at: ahoraIso(ctx) });
    return enviar(ctx, conv, { texto: 'Esa pregunta venció. ¿Me lo repites?' });
  }
  await ctx.db.update('pending_actions', { id: p.id }, { status: resp === 'no' ? 'rejected' : 'accepted', resolved_at: ahoraIso(ctx) });
  if (p.kind === 'confirm_commands') return resolverPendienteRepartidor(ctx, conv, p, resp);
  const cliente = await asegurarCliente(ctx, conv);
  if (resp === 'no') return enviar(ctx, conv, { texto: 'Ok, no lo anoté. ¿Me lo dices de nuevo?' });
  const moneda = resp === 'DOP' || resp === 'USD' ? resp : null;
  return aplicarCliente(ctx, conv, cliente, p.payload.salida, { montos: p.payload.montos ?? [] }, moneda);
}

// "sí", "no", "pesos", "dólares" escritos cuando hay una pregunta abierta
export function respuestaCorta(texto) {
  const t = String(texto).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z ]/g, '').trim();
  if (/^(si|sii|sip|claro|correcto|dale|ok|okay|esta bien|exacto)$/.test(t)) return 'si';
  if (/^(no|nop|nope|negativo)$/.test(t)) return 'no';
  if (/^(en )?(pesos|peso|rd|dop)$/.test(t)) return 'DOP';
  if (/^(en )?(dolares|dolar|usd|verdes)$/.test(t)) return 'USD';
  return null;
}
