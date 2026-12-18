// Socios (comercios, cadenas, proveedores, mensajerías): NO son clientes. No pasan por la IA:
// tienen un menú fijo y todo lo demás se le pasa al encargado.
//   so:menu | so:listo | so:lst:<orderId> | so:rep | so:enc
import { ahoraIso, crearIncidente, enviar, enviarA, escalar, guardarEstado, historial, primerNombre } from './base.js';
import { cargarPedido } from './pedido.js';

const MENU = [{ id: 'so:listo', titulo: 'Pedido listo' }, { id: 'so:rep', titulo: 'Pedir repartidor' }, { id: 'so:enc', titulo: 'Hablar con encargado' }];
const EN_CURSO = ['confirmed', 'dispatching', 'no_rider', 'assigned', 'at_pickup'];

export async function turnoSocio(ctx, conv, m, socio) {
  if (m.tipo === 'button') return botonSocio(ctx, conv, socio, m.boton_id);
  if (conv.mode === 'human') return;   // el encargado está hablando con el socio
  const texto = String(m.texto ?? '').trim();

  // "El P-1023 está listo" → aviso directo al repartidor
  const codigo = texto.match(/\bP\s?-?\s?(\d{3,7})\b/i);
  if (codigo && /\blist[oa]s?\b|preparad|ya est[aá]/i.test(texto)) return pedidoListoPorCodigo(ctx, conv, socio, 'P-' + codigo[1]);

  // Cualquier otro mensaje: se le pasa al encargado (una alarma cada 30 min) y se ofrece el menú
  const ultima = conv.state?.socio_aviso_at ? Date.parse(conv.state.socio_aviso_at) : 0;
  const ahora = Date.parse(ahoraIso(ctx));
  if (ahora - ultima > 30 * 60e3) {
    await guardarEstado(ctx, conv, { socio_aviso_at: ahoraIso(ctx) });
    await crearIncidente(ctx, { severidad: 'warning', tipo: 'mensaje_socio', conv,
      resumen: `Socio ${socio.name} (${conv.wa_id}) escribió: ${(texto || '[' + m.tipo + ']').slice(0, 140)}`,
      contexto: { socio, ultimos_mensajes: (await historial(ctx, conv)).slice(-6) } });
    return enviar(ctx, conv, { texto: `Hola${socio.contact_name ? ' ' + primerNombre(socio.contact_name) : ''}, equipo de *${socio.name}* 👋 ` +
      'Ya le pasé tu mensaje al encargado. Si es sobre un pedido, usa los botones:', botones: MENU });
  }
  return enviar(ctx, conv, { texto: 'Recibido 👍 Se lo paso al encargado.' });
}

async function botonSocio(ctx, conv, socio, id) {
  const [, accion, arg] = String(id).split(':');
  switch (accion) {
    case 'menu': return enviar(ctx, conv, { texto: '¿Qué necesitas?', botones: MENU });
    case 'listo': {
      if (!socio.merchant_id) return enviar(ctx, conv, { texto: 'Tu cuenta de socio no está ligada a un comercio. Dime el código del pedido (ej. "P-1023 listo").' });
      const ps = await ctx.db.select('orders', { where: { merchant_id: socio.merchant_id, status: ['in', EN_CURSO] }, order: 'created_at.asc', limit: 10 });
      if (!ps.length) return enviar(ctx, conv, { texto: 'No veo pedidos tuyos en curso ahora mismo.' });
      if (ps.length === 1) return pedidoListo(ctx, conv, socio, ps[0].id);
      return enviar(ctx, conv, { texto: '¿Cuál pedido está listo?', botones: ps.map((p) => ({ id: `so:lst:${p.id}`, titulo: p.code })) });
    }
    case 'lst': return pedidoListo(ctx, conv, socio, arg);
    case 'rep':
      await crearIncidente(ctx, { severidad: 'critical', tipo: 'socio_pide_repartidor', conv,
        resumen: `${socio.name} (${conv.wa_id}) pide un repartidor. Escríbele desde el chat.`,
        contexto: { socio, ultimos_mensajes: (await historial(ctx, conv)).slice(-6) } });
      await ctx.db.update('conversations', { id: conv.id }, { mode: 'human' });
      return enviar(ctx, conv, { texto: 'Recibido ✅ El encargado coordina el repartidor y te confirma por aquí. ' +
        'Si puedes, escribe a dónde va y qué hay que cobrar.' });
    case 'enc':
      return escalar(ctx, conv, { motivo: `${socio.name} pide hablar con el encargado`, severidad: 'warning',
        aviso: 'Listo, el encargado te escribe por aquí 🙏' });
    default: return enviar(ctx, conv, { texto: 'Ese botón ya no es válido.', botones: MENU });
  }
}

async function pedidoListoPorCodigo(ctx, conv, socio, code) {
  const [o] = await ctx.db.select('orders', { where: { code }, limit: 1 });
  if (!o) return enviar(ctx, conv, { texto: `No encuentro el pedido ${code}. ¿Me revisas el código?` });
  return pedidoListo(ctx, conv, socio, o.id);
}

async function pedidoListo(ctx, conv, socio, orderId) {
  const o = await cargarPedido(ctx, orderId);
  // Solo el comercio del pedido puede avisar que está listo
  if (!o || !socio.merchant_id || o.merchant_id !== socio.merchant_id) return enviar(ctx, conv, { texto: 'Ese pedido no es de tu comercio.' });
  if (!EN_CURSO.includes(o.status)) return enviar(ctx, conv, { texto: `El ${o.code} ya no está pendiente de retiro.` });
  const nota = `Listo en ${socio.name} (${new Date(ahoraIso(ctx)).toISOString().slice(11, 16)} UTC)`;
  await ctx.db.update('orders', { id: o.id }, { notes: o.notes ? `${o.notes} · ${nota}` : nota });
  if (o.rider) {
    await enviarA(ctx, o.rider.wa_id, { texto: `✅ ${socio.name} avisa: el *${o.code}* está listo para retirar.` }, o.id);
    return enviar(ctx, conv, { texto: `Gracias 🙌 Le avisé a ${primerNombre(o.rider.full_name)} que el ${o.code} está listo.` }, o.id);
  }
  return enviar(ctx, conv, { texto: `Anotado ✅ Todavía estamos asignando repartidor para el ${o.code}; sabrá que ya está listo.` }, o.id);
}
