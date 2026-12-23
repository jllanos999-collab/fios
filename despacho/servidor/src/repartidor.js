// Repartidores: botones y lenguaje natural terminan en los MISMOS comandos. Cada comando revalida
// el dinero por su cuenta (aunque la persona haya confirmado), y lo que no cuadra va a un humano.
import { verificarTurnoRepartidor } from '../../ia/lib/guardas.js';
import { parsearMonto, equivalente } from '../../ia/lib/numeros.js';
import { esquemaDe } from './llm.js';
import { ACTIVOS, ajuste, ahoraIso, crearIncidente, enviar, enviarA, escalar, formatear, guardarEstado, historial,
         primerNombre, registrarIA, tasaActual } from './base.js';
import { botonesEntrega, botonesRetiro, cargarPedido, notificar, pagosExactos, pedirAprobacionTicket, producto,
         registrarPagos, total, transicionar } from './pedido.js';
import { alTemporizador, reintentarSinRepartidor } from './despacho.js';

export async function riderDe(ctx, conv) {
  const [r] = await ctx.db.select('riders', { where: { wa_id: conv.wa_id }, limit: 1 });
  return r ?? null;
}
export async function pedidoActivo(ctx, rider) {
  const [o] = await ctx.db.select('orders', { where: { rider_id: rider.id, status: ['in', ACTIVOS] }, order: 'assigned_at.asc', limit: 1 });
  return o ? cargarPedido(ctx, o.id) : null;
}
async function ofertaPendiente(ctx, rider) {
  const [of] = await ctx.db.select('dispatch_offers', { where: { rider_id: rider.id, status: 'sent' }, order: 'sent_at.desc', limit: 1 });
  return of ?? null;
}
const BOTONES_ESTADO = [{ id: 'est:available', titulo: 'Disponible' }, { id: 'est:pause', titulo: 'Pausa' }, { id: 'est:off_shift', titulo: 'Terminé turno' }];

// ---------------------------------------------------------------- comandos
// {tipo:'estado', a, fuente, confianza} | {tipo:'cerrar_turno'} | {tipo:'aceptar', offerId} | {tipo:'rechazar', offerId}
// {tipo:'llegue', orderId} | {tipo:'ticket', orderId, minor, currency} | {tipo:'retire', orderId}
// {tipo:'pague_comercio', orderId, minor?, currency?} | {tipo:'en_destino', orderId}
// {tipo:'cobro', orderId, pagos?: [{minor, currency, kind:'collected'|'change_given'}]} | {tipo:'problema', orderId, motivo}
export async function ejecutar(ctx, conv, rider, cmd) {
  const o = cmd.orderId ? await cargarPedido(ctx, cmd.orderId) : null;
  if (o && o.rider_id !== rider.id) return enviar(ctx, conv, { texto: 'Ese pedido no está a tu nombre.' });
  try {
    switch (cmd.tipo) {
      case 'estado': return await cambiarEstado(ctx, conv, rider, cmd);
      case 'pedir_cierre': {
        const act = await pedidoActivo(ctx, rider);
        if (act) return enviar(ctx, conv, { texto: `Todavía tienes el ${act.code} activo. Ciérralo primero y luego cierras turno.` });
        if (rider.status === 'off_shift') return enviar(ctx, conv, { texto: 'Ya estás fuera de turno ✅. Si quieres pedir algo, escríbeme tu pedido.' });
        return enviar(ctx, conv, { texto: '¿Cierras tu turno ahora? Te mando tu liquidación.',
          botones: [{ id: 'est:cerrar', titulo: 'Sí, cierro' }, { id: 'est:available', titulo: 'No, sigo' }] });
      }
      case 'cerrar_turno':
        if (rider.status === 'off_shift') return enviar(ctx, conv, { texto: 'Ya cerraste tu turno ✅. Si quieres pedir algo, escríbeme tu pedido.' });
        return await cerrarTurno(ctx, conv, rider);
      case 'aceptar': return await aceptarOferta(ctx, conv, rider, cmd.offerId);
      case 'rechazar': {
        const [of] = await ctx.db.update('dispatch_offers', { id: cmd.offerId, rider_id: rider.id, status: 'sent' },
          { status: 'rejected', responded_at: ahoraIso(ctx) });
        await enviar(ctx, conv, { texto: 'Ok, no hay problema 👍' });
        if (of) await alTemporizador(ctx, of.order_id);   // si ya nadie de la oleada tiene la oferta viva, sigue la próxima
        return;
      }
      case 'llegue': return await transicionar(ctx, o.id, 'at_pickup', 'rider', rider.id);
      case 'retire': {
        if (o.kind !== 'parcel' && o.product_amount_final_minor == null) {
          if (o.product_amount_estimated_minor == null) return enviar(ctx, conv, { texto: '¿En cuánto salió el ticket? Escríbelo en números.' });
          await ctx.db.update('orders', { id: o.id }, { product_amount_final_minor: Number(o.product_amount_estimated_minor) });
        }
        return await transicionar(ctx, o.id, 'picked_up', 'rider', rider.id);
      }
      case 'ticket': return await ticket(ctx, conv, rider, o, cmd);
      case 'pague_comercio': {
        if (!o.merchant) return enviar(ctx, conv, botonesEntrega(o), o.id);
        const monto = cmd.minor ?? producto(o);
        const moneda = cmd.currency ?? o.currency;
        if (moneda !== o.currency || monto > producto(o)) {
          return escalar(ctx, conv, { motivo: `pago a comercio ${formatear(monto, moneda)} no cuadra con ${formatear(producto(o), o.currency)}`,
            orderId: o.id, riderId: rider.id, severidad: 'warning' });
        }
        await ctx.db.rpc('fn_record_merchant_payment', { p_merchant: o.merchant_id, p_order: o.id, p_payer: 'rider', p_rider: rider.id,
          p_method: 'cash', p_currency: moneda, p_amount: monto, p_reference: null, p_actor: 'rider:' + rider.id });
        await enviar(ctx, conv, { texto: `💵 Anotado: le pagaste ${formatear(monto, moneda)} a ${o.merchant.name}.` }, o.id);
        return enviar(ctx, conv, botonesEntrega(o), o.id);
      }
      case 'pago_luego':
        await enviar(ctx, conv, { texto: `Ok. Queda pendiente el pago a ${o.merchant?.name ?? 'el comercio'}; aparece en tu liquidación.` }, o.id);
        return enviar(ctx, conv, botonesEntrega(o), o.id);
      case 'en_destino': return await transicionar(ctx, o.id, 'at_dropoff', 'rider', rider.id);
      case 'cobro': return await cobro(ctx, conv, rider, o, cmd);
      case 'problema': return escalar(ctx, conv, { motivo: cmd.motivo ?? 'el repartidor reporta un problema', orderId: o?.id, riderId: rider.id });
      default: throw new Error('comando desconocido ' + cmd.tipo);
    }
  } catch (e) {
    const codigo = String(e.message).split(':')[0];
    const amable = {
      RIDER_HAS_ACTIVE_ORDERS: 'Tienes pedidos activos; ciérralos antes de cambiar de estado.',
      GUARD_NO_FINAL_AMOUNT: 'Primero confirma el monto del ticket.',
      ORDER_BLOCKED_BY_INCIDENT: 'Ese pedido está detenido; el equipo lo está revisando.',
      ORDER_BAD_TRANSITION: 'Ese paso no corresponde ahora mismo.',
    }[codigo];
    if (amable) return enviar(ctx, conv, { texto: amable }, o?.id);
    throw e;
  }
}

async function cambiarEstado(ctx, conv, rider, { a, fuente = 'button', confianza = null }) {
  if (a === 'off_shift') return ejecutar(ctx, conv, rider, { tipo: 'pedir_cierre' });
  const r = await ctx.db.rpc('fn_set_rider_status', { p_rider: rider.id, p_to: a, p_source: fuente, p_confidence: confianza });
  const txt = { available: '🟢 Quedaste *disponible*. Te aviso cuando haya un pedido.', paused: '⏸️ En *pausa*. Avísame cuando vuelvas.' }[r.status]
    ?? `Estado: ${r.status}`;
  await enviar(ctx, conv, { texto: txt, botones: r.status === 'paused' ? [{ id: 'est:available', titulo: 'Volví, disponible' }] : undefined });
  if (r.status === 'available') await reintentarSinRepartidor(ctx, rider.wa_id);
}

async function cerrarTurno(ctx, conv, rider) {
  const act = await pedidoActivo(ctx, rider);
  if (act) return enviar(ctx, conv, { texto: `Todavía tienes el ${act.code} activo.` });
  await ctx.db.rpc('fn_set_rider_status', { p_rider: rider.id, p_to: 'off_shift', p_source: 'button' });
  const saldos = await ctx.db.select('v_rider_balances', { where: { rider_id: rider.id } });
  const pend = (await ctx.db.select('v_merchant_pending_orders', { where: { rider_id: rider.id } })).filter((p) => Number(p.pending_minor) > 0);
  const l = [`🧾 *Liquidación de ${primerNombre(rider.full_name)}*`];
  for (const s of saldos) {
    const b = Number(s.balance_minor);
    if (b > 0) l.push(`• Entregas a la casa: ${formatear(b, s.currency)}`);
    else if (b < 0) l.push(`• La casa te paga: ${formatear(-b, s.currency)}`);
  }
  if (l.length === 1) l.push('• Todo en cero ✅');
  for (const p of pend) l.push(`⚠️ Falta pagarle ${formatear(Number(p.pending_minor), p.currency)} a ${p.merchant} (${p.code})`);
  l.push('El dueño confirma el cierre cuando le entregues. ¡Gracias por hoy! 🙌');
  await enviar(ctx, conv, { texto: l.join('\n') });
  await crearIncidente(ctx, { severidad: 'info', tipo: 'cierre_turno', riderId: rider.id, conv,
    resumen: `${rider.full_name} cerró turno: liquidar en el panel`, contexto: { saldos } });
}

async function aceptarOferta(ctx, conv, rider, offerId) {
  const r = await ctx.db.rpc('fn_claim_offer', { p_offer: offerId, p_rider_wa: rider.wa_id });
  switch (r.result) {
    case 'won':
      for (const l of r.losers) await enviarA(ctx, l.wa_id, { texto: `El pedido ${r.order_code} ya fue tomado por un compañero 🙌` }, r.order_id);
      return notificar(ctx, r.order_id, 'assigned');
    case 'already_taken': return enviar(ctx, conv, { texto: `El pedido ${r.order_code} ya fue tomado por un compañero 🙌` });
    case 'expired': return enviar(ctx, conv, { texto: `La oferta del ${r.order_code} ya venció.` });
    case 'own_order': return enviar(ctx, conv, { texto: `El ${r.order_code} es tu propio pedido: lo lleva otra persona 🙌` });
    case 'not_eligible': return enviar(ctx, conv, { texto: 'Ahora no puedes tomarlo (tienes un pedido activo o estás en pausa).' });
    default: return enviar(ctx, conv, { texto: 'Esa oferta no es válida.' });
  }
}

async function ticket(ctx, conv, rider, o, { minor, currency }) {
  if (currency && currency !== o.currency) {
    return escalar(ctx, conv, { motivo: `ticket en ${currency} para pedido en ${o.currency}`, orderId: o.id, riderId: rider.id, severidad: 'warning' });
  }
  await guardarEstado(ctx, conv, { esperando: null });
  const est = o.product_amount_estimated_minor == null ? null : Number(o.product_amount_estimated_minor);
  const tol = Number(await ajuste(ctx, 'ticket_tolerance_pct', 15)) / 100;
  if (est != null && Math.abs(minor - est) / est > tol) {
    const [cc] = await ctx.db.select('conversations', { where: { wa_id: o.customer.wa_id, line: 'principal' }, limit: 1 });
    await ctx.db.insert('pending_actions', { conversation_id: cc.id, kind: 'ticket_approval', payload: { order_id: o.id, minor },
      question: 'aprobar ticket', expires_at: new Date(Date.parse(ahoraIso(ctx)) + 30 * 60e3).toISOString() });
    await pedirAprobacionTicket(ctx, o, minor);
    return enviar(ctx, conv, { texto: `Le pregunto al cliente por la diferencia (${formatear(minor, o.currency)}). Espera un momento antes de pagar.` }, o.id);
  }
  await ctx.db.update('orders', { id: o.id }, { product_amount_final_minor: minor });
  if (est == null && o.customer?.wa_id) {   // no se sabía el precio: el cliente se entera del total antes de que llegue
    const o2 = { ...o, product_amount_final_minor: minor };
    await enviarA(ctx, o.customer.wa_id, { texto: `🧾 Tus productos salieron en ${formatear(minor, o.currency)}. Total a pagar: *${formatear(total(o2), o.currency)}*.` }, o.id);
  }
  return transicionar(ctx, o.id, 'picked_up', 'rider', rider.id, 'ticket ' + minor);
}

async function cobro(ctx, conv, rider, o, { pagos }) {
  await guardarEstado(ctx, conv, { esperando: null });
  let lista;
  if (!pagos?.length) {
    lista = pagosExactos(o);
    if (!lista) return escalar(ctx, conv, { motivo: `el billete del cliente no alcanza para ${formatear(total(o), o.currency)}`, orderId: o.id, riderId: rider.id });
  } else {
    // Revalida: neto cobrado (con la tasa del resumen) = total del pedido
    const tasa = o.payment_plan?.rate ?? await tasaActual(ctx);
    let neto = 0;
    lista = pagos.map((p) => {
      const signo = p.kind === 'change_given' ? -1 : 1;
      neto += signo * equivalente(p.minor, p.currency, o.currency, tasa);
      return { method: 'cash', received_by: 'rider', currency: p.currency, amount_minor: signo * p.minor,
        rate_usd_to_dop: p.currency !== o.currency ? tasa : undefined };
    });
    const extranjeros = lista.filter((p) => p.currency !== o.currency).length;
    if (Math.abs(neto - total(o)) > Math.max(1, extranjeros)) {
      return escalar(ctx, conv, { motivo: `cobro ${formatear(neto, o.currency)} distinto al total ${formatear(total(o), o.currency)}`,
        orderId: o.id, riderId: rider.id, contexto: { pagos } });
    }
  }
  await registrarPagos(ctx, o, lista, 'rider:' + rider.id);
  return transicionar(ctx, o.id, 'delivered', 'rider', rider.id);
}

// ---------------------------------------------------------------- lenguaje natural
export async function turnoRepartidor(ctx, conv, texto, { origen = 'text', verificacion = null, transcripcion = null } = {}) {
  const rider = await riderDe(ctx, conv);
  if (!rider) return escalar(ctx, conv, { motivo: 'conversación de repartidor sin ficha' });
  await ctx.db.update('riders', { id: rider.id }, { last_signal_at: ahoraIso(ctx) });
  const o = await pedidoActivo(ctx, rider);
  const oferta = await ofertaPendiente(ctx, rider);

  // Respuesta escrita a una pregunta de monto (ticket) sin pasar por la IA: el número lo lee el parser
  if (conv.state?.esperando?.tipo === 'ticket' && o && origen === 'text') {
    const m = parsearMonto(texto);
    if (m) {
      const moneda = m.currency === 'unspecified' ? o.currency : m.currency;
      return preguntar(ctx, conv, [{ tipo: 'ticket', orderId: o.id, minor: m.minor, currency: moneda }],
        `Ticket de ${o.code}: ${formatear(m.minor, moneda)}. ¿Correcto?`, o.id);
    }
  }

  const ctxModelo = {
    repartidor: { nombre: primerNombre(rider.full_name), estado: rider.status },
    pedido_activo: o ? { code: o.code, estado: o.status, moneda: o.currency, total: formatear(total(o), o.currency), comercio: o.merchant?.name } : null,
    oferta_pendiente: oferta ? true : false,
    esperando: conv.state?.esperando?.tipo ?? null,
    mensajes: await historial(ctx, conv), origen, texto,
  };
  const tasa = o?.payment_plan?.rate ?? await tasaActual(ctx);
  const ctxGuarda = { texto, origen, tasa, verificacion, transcripcion,
    pedido: o ? { code: o.code, currency: o.currency, total_minor: total(o), product_estimated_minor: o.product_amount_estimated_minor == null ? null : Number(o.product_amount_estimated_minor) } : null };

  let r, v, nota = null;
  for (let intento = 0; intento < 2; intento++) {
    r = await ctx.llm.json({ agente: 'repartidor', user: JSON.stringify(nota ? { ...ctxModelo, nota_sistema: nota } : ctxModelo) });
    if (r.error) {
      await registrarIA(ctx, { conv, orderId: o?.id, agente: 'repartidor', r, valida: false, escalada: true });
      await enviar(ctx, conv, { texto: 'Ahora mismo no pude leer tu mensaje 🙏 Si es tu estado, usa los botones; si no, escríbeme otra vez en un momento.', botones: BOTONES_ESTADO });
      return crearIncidente(ctx, { severidad: 'warning', tipo: 'ia_no_disponible', riderId: rider.id, conv, resumen: 'IA no disponible: ' + r.error });
    }
    v = verificarTurnoRepartidor(r.salida, esquemaDe('repartidor'), ctxGuarda);
    await registrarIA(ctx, { conv, orderId: o?.id, agente: 'repartidor', r, motivos: v.motivos, valida: v.decision !== 'retry', escalada: v.decision === 'escalate' });
    if (v.decision !== 'retry') break;
    nota = 'Salida rechazada: ' + v.motivos.join('; ');
  }
  if (v.revision) await crearIncidente(ctx, { severidad: 'warning', tipo: 'audio_revision', riderId: rider.id, orderId: o?.id, conv,
    resumen: 'La segunda escucha del audio no coincide', contexto: { motivos: v.motivos, transcripcion, verificacion } });
  if (v.decision === 'retry') return escalar(ctx, conv, { motivo: 'salida de IA inválida dos veces', orderId: o?.id, riderId: rider.id });
  if (v.decision === 'escalate') return escalar(ctx, conv, { motivo: v.motivos.join('; '), orderId: o?.id, riderId: rider.id, contexto: { salida: r.salida } });

  const s = r.salida;
  // Quiere pedir algo para él: se atiende como cliente (30 min, o hasta que vuelva a escribir como repartidor)
  if (s.intent === 'personal_order' && !o) {
    await guardarEstado(ctx, conv, { modo_cliente_hasta: new Date(Date.parse(ahoraIso(ctx)) + 30 * 60e3).toISOString() });
    const { turnoCliente } = await import('./cliente.js');
    return turnoCliente(ctx, { ...conv, role: 'customer' }, texto, { origen });
  }
  if (s.intent === 'personal_order') return enviar(ctx, conv, { texto: `Claro 👍 Apenas termines el ${o.code} me escribes tu pedido.` }, o.id);
  const cmds = comandosDe(s, v, o, oferta);
  if (v.decision === 'confirm' || (origen === 'audio' && cmds.length)) {
    if (v.motivos.includes('estado_dudoso')) return enviar(ctx, conv, { texto: '¿Cómo estás ahora?', botones: BOTONES_ESTADO });
    if (s.intent === 'status_off_shift') return ejecutar(ctx, conv, rider, { tipo: 'pedir_cierre' });
    if (v.motivos.includes('cobro_no_coincide')) {
      return escalar(ctx, conv, { motivo: 'cobro informado no coincide con el total', orderId: o?.id, riderId: rider.id, contexto: { salida: s } });
    }
    const qMoneda = v.preguntas.find((q) => q.botones?.includes('Pesos (RD$)'));
    const sinMoneda = (s.amounts ?? []).map((a) => ({ kind: a.kind, ...parsearMonto(a.evidence) }))
      .filter((m) => m.minor != null && (m.currency === 'unspecified' || m.currency === 'mixed'));
    if (qMoneda && sinMoneda.length) {
      return preguntar(ctx, conv, comandosDe(s, { montos: [...v.montos, ...sinMoneda.map((m) => ({ ...m, currency: null }))] }, o, oferta),
        qMoneda.texto, o?.id, true);
    }
    const q = v.preguntas.find((x) => x.botones?.[0] === 'Sí') ?? { texto: 'Entendí: ' + (s.reply || s.intent) + '. ¿Correcto?' };
    if (!cmds.length) return enviar(ctx, conv, { texto: s.reply || 'No te entendí. ¿Me lo repites?' }, o?.id);
    return preguntar(ctx, conv, cmds, q.texto, o?.id);
  }

  if (s.reply && !cmds.some((c) => ['llegue', 'retire', 'en_destino', 'cobro', 'aceptar', 'ticket'].includes(c.tipo))) {
    await enviar(ctx, conv, { texto: s.reply }, o?.id);
  }
  for (const c of cmds) await ejecutar(ctx, conv, rider, c);
  if (s.intent === 'cash_advance_request') {
    await crearIncidente(ctx, { severidad: 'warning', tipo: 'adelanto_solicitado', riderId: rider.id, conv, resumen: `${rider.full_name} pide un adelanto`,
      contexto: { texto } });
  }
  if (s.intent === 'location_update' || s.intent === 'question' || s.intent === 'other') return;
}

async function preguntar(ctx, conv, comandos, texto, orderId, moneda = false) {
  const [p] = await ctx.db.insert('pending_actions', { conversation_id: conv.id, kind: 'confirm_commands', payload: { comandos }, question: texto });
  const botones = moneda
    ? [{ id: `pa:${p.id}:DOP`, titulo: 'Pesos (RD$)' }, { id: `pa:${p.id}:USD`, titulo: 'Dólares (US$)' }]
    : [{ id: `pa:${p.id}:si`, titulo: 'Sí' }, { id: `pa:${p.id}:no`, titulo: 'No' }];
  return enviar(ctx, conv, { texto, botones }, orderId);
}

function comandosDe(s, v, o, oferta) {
  const m = (kind) => (v.montos ?? []).filter((x) => x.kind === kind);
  const conf = s.confidence;
  switch (s.intent) {
    case 'status_available': return [{ tipo: 'estado', a: 'available', fuente: 'nlu', confianza: conf }];
    case 'status_pause': return [{ tipo: 'estado', a: 'paused', fuente: 'nlu', confianza: conf }];
    case 'status_off_shift': return [{ tipo: 'pedir_cierre' }];
    case 'accept_offer': return oferta ? [{ tipo: 'aceptar', offerId: oferta.id }] : [];
    case 'reject_offer': return oferta ? [{ tipo: 'rechazar', offerId: oferta.id }] : [];
    default:
  }
  if (!o) return [];
  switch (s.intent) {
    case 'arrived_pickup': return o.status === 'assigned' ? [{ tipo: 'llegue', orderId: o.id }] : [];
    case 'ticket_amount': {
      const t = m('ticket')[0];
      return t ? [{ tipo: 'ticket', orderId: o.id, minor: t.minor, currency: t.currency }] : [];
    }
    case 'picked_up': return [{ tipo: 'retire', orderId: o.id }];
    case 'paid_merchant': {
      const p = m('paid_merchant')[0];
      return [{ tipo: 'pague_comercio', orderId: o.id, minor: p?.minor, currency: p?.currency }];
    }
    case 'arrived_dropoff': return o.status === 'picked_up' ? [{ tipo: 'en_destino', orderId: o.id }] : [];
    case 'payment_collected': case 'delivered': {
      const pagos = [...m('collected'), ...m('change_given')].map((x) => ({ kind: x.kind, minor: x.minor, currency: x.currency }));
      return [{ tipo: 'cobro', orderId: o.id, pagos }];
    }
    case 'delivery_problem': return [{ tipo: 'problema', orderId: o.id, motivo: s.intent_evidence }];
    default: return [];
  }
}

// Respuesta a una pregunta de confirmación (botón pa:… o texto "sí"/"no"/"pesos"/"dólares")
export async function resolverPendienteRepartidor(ctx, conv, p, resp) {
  const rider = await riderDe(ctx, conv);
  if (resp === 'no') return enviar(ctx, conv, { texto: 'Ok, no registré nada. Dímelo de nuevo o usa los botones.' });
  for (const c of p.payload.comandos) {
    if (resp === 'DOP' || resp === 'USD') {
      if ('currency' in c && !c.currency) c.currency = resp;
      for (const x of c.pagos ?? []) if (!x.currency) x.currency = resp;
    }
    await ejecutar(ctx, conv, rider, c);
  }
}

export { BOTONES_ESTADO };
