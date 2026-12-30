// Alarmas para el dueño y los encargados por WhatsApp: texto corto y entendible + botones.
//   al:ok:<incidentId>   "✅ Ya se atendió"  → resuelve las alarmas de esa conversación y la devuelve al bot
//   al:yo:<incidentId>   "💬 Respondo yo"    → deja de repetirse; lo que el encargado escriba le llega al cliente
//   al:fin:<convId>      "✅ Terminé"        → cierra la atención y el bot vuelve a atender
// Quién recibe alarmas: los admin con número de alertas + los números de la lista "encargados" (ajuste alert_extra).
import { ahoraIso, enviar, guardarEstado, obtenerConversacion } from './base.js';

const MAX_REPETICIONES_DEF = 3;

// area: solo los que atienden esa provincia (el dueño y los encargados sin provincia reciben todas)
export async function encargados(db, area = null) {
  const admins = (await db.select('admin_users')).filter((a) => a.alert_wa_id)
    .map((a) => ({ wa_id: String(a.alert_wa_id), nombre: a.display_name ?? 'Dueño' }));
  const [s] = await db.select('settings', { where: { key: 'alert_extra' }, limit: 1 });
  const extra = (Array.isArray(s?.value) ? s.value : []).filter((x) => x?.wa_id).map((x) => ({ wa_id: String(x.wa_id), nombre: x.nombre ?? 'Encargado', area_id: x.area_id ?? null }))
    .filter((x) => !area || !x.area_id || x.area_id === area);
  const vistos = new Set();
  return [...admins, ...extra].filter((x) => !vistos.has(x.wa_id) && vistos.add(x.wa_id));
}
export const esEncargado = async (db, wa_id) => (await encargados(db)).find((x) => x.wa_id === String(wa_id)) ?? null;

// "18293855865" → "829-385-5865"
export const telefono = (wa) => {
  const d = String(wa ?? '').replace(/\D/g, '').replace(/^1(?=\d{10}$)/, '');
  return d.length === 10 ? `${d.slice(0, 3)}-${d.slice(3, 6)}-${d.slice(6)}` : String(wa ?? '');
};

// Motivo técnico → frase para el dueño
export function motivoLegible(motivo = '') {
  const m = String(motivo);
  const tabla = [
    [/no entendió dos mensajes seguidos/, 'El bot no le entendió dos mensajes seguidos'],
    [/complaint|queja/, 'Tiene una queja o reclamo'],
    [/prescription|receta/, 'Pide un medicamento que puede requerir receta'],
    [/human_request/, 'Pidió hablar con una persona'],
    [/unverified_price/, 'Pregunta por precios'],
    [/not_in_catalog|fuera_de_catalogo/, 'Pidió algo que no está en el catálogo'],
    [/no_devuelto_por_herramienta|comercio_no_visto|cita_inventada|monto_inventado|item_de_otro_comercio/, 'El bot se confundió armando el pedido'],
    [/ambiguous/, 'El bot no entendió bien lo que pide'],
    [/policy/, 'Pregunta algo de las políticas del negocio'],
    [/comercio_inactivo/, 'Pidió de un comercio que está inactivo'],
    [/IA no disponible/, 'La IA no está disponible en este momento'],
    [/inválida dos veces/, 'El bot no supo qué responder'],
    [/customer_absent/, 'El cliente no aparece en la entrega'],
    [/quiere cancelar/, 'Quiere cancelar un pedido que ya está en marcha'],
    [/no se pudo cotizar/, 'No se pudo calcular el costo del delivery'],
    [/missing_data|other|none|ia_pide_humano/, 'El bot no pudo resolverlo solo'],
  ];
  // "fuera de cobertura (16 km)", "el comercio no tiene ubicación cargada": ya está en cristiano
  const claro = m && m.length <= 160 && !/[a-z]_[a-z]|:/i.test(m) ? m[0].toUpperCase() + m.slice(1) : null;
  return tabla.find(([re]) => re.test(m))?.[1] ?? claro ?? 'Necesita que lo atienda una persona';
}

async function quien(db, i) {
  if (!i.conversation_id) return null;
  const [c] = await db.select('conversations', { where: { id: i.conversation_id }, limit: 1 });
  if (!c) return null;
  let nombre = null;
  if (c.role === 'rider') nombre = (await db.select('riders', { where: { wa_id: c.wa_id }, limit: 1 }))[0]?.full_name;
  else nombre = (await db.select('customers', { where: { wa_id: c.wa_id }, limit: 1 }))[0]?.name;
  const rol = { rider: 'Repartidor', partner: 'Socio' }[c.role] ?? 'Cliente';
  return { conv: c, rol, etiqueta: `${nombre ? nombre + ' · ' : ''}${telefono(c.wa_id)}` };
}

const cita = (t, n = 140) => (t ? `💬 "${String(t).length > n ? String(t).slice(0, n - 1) + '…' : t}"` : null);

// Partes de la alarma: se arman como mensaje libre (ventana de 24 h abierta) o como plantilla
export async function partesAlarma(db, i) {
  const q = await quien(db, i);
  const ultimo = [...(i.context?.ultimos_mensajes ?? [])].reverse().find((x) => x.direction === 'in' && x.body)?.body
    ?? i.context?.mensaje?.texto ?? null;
  const p = { quien: q ? `${q.rol}: ${q.etiqueta}` : null, ultimo: null, nota: null, emoji: '🚨' };
  switch (i.kind) {
    case 'escalamiento':
      Object.assign(p, { titulo: `${q?.rol ?? 'Cliente'} necesita atención`, porque: motivoLegible(i.context?.motivo ?? i.summary),
        ultimo, nota: 'El bot quedó en pausa con este número.' });
      break;
    case 'error_sistema':
      Object.assign(p, { emoji: '⚠️', titulo: 'Falla del sistema', porque: 'No se pudo procesar el mensaje; al cliente le llegó un aviso de error.',
        ultimo, nota: `Detalle: ${String(i.summary).replace(/^Error procesando mensaje de \d+: /, '').slice(0, 90)}` });
      break;
    case 'fuera_de_zona':
      Object.assign(p, { emoji: '📍', titulo: 'Cliente fuera de la zona', porque: String(i.summary).replace(/^.*?:\s*/, '') });
      break;
    case 'no_rider': case 'despacho_trabado': {
      const o = i.order_id ? (await db.select('orders', { where: { id: i.order_id }, limit: 1 }))[0] : null;
      const items = o ? await db.select('order_items', { where: { order_id: o.id } }) : [];
      const cli = o?.customer_id ? (await db.select('customers', { where: { id: o.customer_id }, limit: 1 }))[0] : null;
      const com = o?.merchant_id ? (await db.select('merchants', { where: { id: o.merchant_id }, limit: 1 }))[0] : null;
      const que = items.map((x) => `${Number(x.qty)} ${x.description}`).join(', ') || o?.notes || 'sin detalle';
      const recoger = com?.name ?? o?.pickup_text ?? (o?.pickup_lat != null ? `pin https://maps.google.com/?q=${o.pickup_lat},${o.pickup_lng}` : '—');
      const entregar = o?.dropoff_lat != null ? `https://maps.google.com/?q=${o.dropoff_lat},${o.dropoff_lng}` : (o?.dropoff_text ?? '—');
      Object.assign(p, { emoji: '🛵', titulo: `Pedido ${o?.code ?? ''} sin repartidor`.replace('  ', ' '),
        quien: cli ? `Cliente: ${cli.name ? cli.name + ' · ' : ''}${telefono(cli.wa_id)}` : p.quien,
        porque: i.kind === 'no_rider' ? 'Ningún repartidor lo tomó (o no hay repartidores disponibles).' : 'Lleva más de 10 min en despacho.',
        ultimo: null,
        nota: [`📦 ${que}`, `🏪 Recoger: ${recoger}`, `📍 Entregar: ${entregar}${o?.dropoff_reference ? ` (${o.dropoff_reference})` : ''}`,
          'Asígnalo en el panel → Pedidos, o abre tu turno de repartidor escribiendo "disponible".'].join('\n') });
      break;
    }
    case 'aprobacion_envio':
      Object.assign(p, { emoji: '🚌', titulo: 'Envío por guagua para aprobar', porque: i.summary, nota: 'Apruébalo y ponle el costo en el panel → Pedidos.' });
      break;
    default:
      Object.assign(p, { titulo: 'Alerta', porque: i.summary });
  }
  if (i.repetida) p.repeticion = `${i.context?.realertas ?? 1}/${i.context?.max_realertas ?? MAX_REPETICIONES_DEF}`;
  return p;
}

export async function textoAlarma(db, i, p) {
  p ??= await partesAlarma(db, i);
  return [(p.repeticion ? `⏰ *Sigue sin atender* (${p.repeticion})\n` : '') + `${p.emoji} *${p.titulo}*`,
    p.quien ? `👤 ${p.quien}` : null, cita(p.ultimo), `❓ ${p.porque}`, p.nota].filter(Boolean).join('\n');
}

// Plantilla aprobada en Meta (despacho/whatsapp/plantillas.json): {{1}} título, {{2}} quién, {{3}} motivo, {{4}} último mensaje
export const PLANTILLA_ALARMA = { nombre: 'alerta_encargado', idioma: 'es' };
export async function plantillaAlarma(db, i, p) {
  p ??= await partesAlarma(db, i);
  const b = botonesAlarma(i);
  const payloads = [b[0].id, b[1]?.id ?? `al:yo:${i.id}`];
  return { ...PLANTILLA_ALARMA, titulos: ['Ya se atendió', 'Respondo yo'], payloads,
    variables: [(p.repeticion ? `SIN ATENDER (${p.repeticion}) ` : '') + p.titulo, p.quien ?? '—', p.porque, p.ultimo ? `"${String(p.ultimo).slice(0, 120)}"` : '—'] };
}

const VENTANA_MS = 23.5 * 3600e3;   // WhatsApp: mensaje libre solo dentro de 24 h desde el último mensaje de esa persona
const FUERA_DE_VENTANA = /131047|131026|re-engagement|24 hours|outside the allowed window/i;

// Envía una alarma: libre si la ventana está abierta; si no (o si Meta la rechaza por la ventana), con la plantilla.
// conv y partes: si ya se consultaron (la misma alarma va a varios)
export async function enviarAlarma(db, canal, wa_id, i, { ahora = Date.now(), conv, partes } = {}) {
  const c = conv !== undefined ? conv : (await db.select('conversations', { where: { wa_id, line: 'principal' }, limit: 1, columns: 'last_inbound_at,state' }))[0];
  partes ??= await partesAlarma(db, i);
  const abierta = c?.state?.canal === 'sim' || (c?.last_inbound_at && ahora - Date.parse(c.last_inbound_at) < VENTANA_MS);
  const conPlantilla = async () => (canal.enviarPlantilla ? canal.enviarPlantilla(wa_id, await plantillaAlarma(db, i, partes)) : null);
  if (!abierta && canal.enviarPlantilla) return conPlantilla();
  try {
    return await canal.enviar(wa_id, { texto: await textoAlarma(db, i, partes), botones: botonesAlarma(i) });
  } catch (e) {
    if (FUERA_DE_VENTANA.test(String(e.message))) return conPlantilla();
    throw e;
  }
}

export function botonesAlarma(i) {
  if (!i.conversation_id) return [{ id: `al:ok:${i.id}`, titulo: '✅ Visto' }];
  return [{ id: `al:ok:${i.id}`, titulo: '✅ Ya se atendió' }, { id: `al:yo:${i.id}`, titulo: '💬 Respondo yo' }];
}

// Por qué WhatsApp no la dejó salir, en palabras del dueño (con el código de Meta, por si hay que buscarlo)
const NO_SALIO = [[/131047|re-engagement/i, 'hace más de 24 horas que no le escribe al bot'], [/#132\d{3}|template/i, 'la plantilla de las alarmas no está activa en Meta'],
  [/131026|131030/, 'ese número no puede recibir mensajes del bot'], [/#190\b|access token/i, 'la clave de WhatsApp venció']];
export function porQueNoSalio(error) {
  const m = String(error), claro = NO_SALIO.find(([re]) => re.test(m))?.[1], codigo = m.match(/#(\d+)/)?.[1];
  return claro ? claro + (codigo ? ` (código ${codigo})` : '') : m.slice(0, 160);
}

// Gancho de alarma (ctx.alAlertar): solo las críticas, a todos los encargados
export function crearAlertador(db, canal) {
  return async (i) => {
    if (i.severity !== 'critical') return;
    const fallos = [], quienes = await encargados(db, i.area_id);
    if (!quienes.length) return;
    const partes = await partesAlarma(db, i).catch(() => undefined);
    const convs = await db.select('conversations', { where: { wa_id: ['in', quienes.map((a) => a.wa_id)], line: 'principal' }, columns: 'wa_id,last_inbound_at,state' }).catch(() => null);
    for (const a of quienes) {
      await enviarAlarma(db, canal, a.wa_id, i, { partes, conv: convs ? convs.find((c) => c.wa_id === a.wa_id) ?? null : undefined }).catch((e) => { console.error('alarma', i.id, e.message); fallos.push(`${a.nombre}: ${porQueNoSalio(e.message)}`); });
    }
    // Una alarma que no salió no puede quedar en silencio: el panel lo dice en la tarjeta del aviso
    if (fallos.length) await db.update('incidents', { id: i.id }, { context: { ...(i.context ?? {}), alarma_no_enviada: fallos } }).catch(() => {});
  };
}

// Resuelve las alarmas abiertas de una conversación (por quien atendió) y la devuelve al bot
export async function cerrarAtencion(ctx, convId, { por, nota = 'atendido' } = {}) {
  const ahora = ahoraIso(ctx);
  await ctx.db.update('incidents', { conversation_id: convId, status: ['in', ['open', 'acknowledged']] },
    { status: 'resolved', resolved_at: ahora, resolution: `${nota}${por ? ' · ' + por : ''}` });
  const [c] = await ctx.db.select('conversations', { where: { id: convId }, limit: 1 });
  if (c) {
    await ctx.db.update('conversations', { id: c.id }, { mode: 'bot', operator_id: null,
      state: { ...(c.state ?? {}), atendido_por: null }, updated_at: ahora });
  }
  return c;
}

// Reconoce (deja de repetir) sin devolver al bot
export async function reconocerAtencion(ctx, convId, por) {
  await ctx.db.update('incidents', { conversation_id: convId, status: 'open' },
    { status: 'acknowledged', acked_at: ahoraIso(ctx), resolution: por ? `atendiendo: ${por}` : null });
}

// Mensajes de un encargado: botones de alarma y relevo hacia el cliente que está atendiendo.
// Devuelve true si lo manejó (si no, el mensaje sigue su camino normal).
export async function turnoEncargado(ctx, conv, m, enc) {
  const [pref, accion, arg] = String(m.boton_id ?? '').split(':');
  if (m.tipo === 'button' && pref === 'al') {
    if (accion === 'fin') {
      const c = await cerrarAtencion(ctx, arg, { por: enc.nombre, nota: 'atendido por WhatsApp' });
      await guardarEstado(ctx, conv, { atendiendo: null });
      return enviar(ctx, conv, { texto: c ? `Listo ✅ ${telefono(c.wa_id)} vuelve a ser atendido por el bot.` : 'Listo ✅' }).then(() => true);
    }
    const [i] = await ctx.db.select('incidents', { where: { id: arg }, limit: 1 });
    if (!i) return enviar(ctx, conv, { texto: 'Esa alarma ya no existe.' }).then(() => true);
    if (accion === 'ok') {
      if (i.conversation_id) await cerrarAtencion(ctx, i.conversation_id, { por: enc.nombre });
      else await ctx.db.update('incidents', { id: i.id }, { status: 'resolved', resolved_at: ahoraIso(ctx), resolution: 'visto · ' + enc.nombre });
      if (conv.state?.atendiendo === i.conversation_id) await guardarEstado(ctx, conv, { atendiendo: null });
      const q = i.conversation_id ? await quien(ctx.db, i) : null;
      await avisarOtros(ctx, conv.wa_id, `✅ ${enc.nombre} marcó como atendido${q ? ': ' + q.etiqueta : ''}.`, i.area_id);
      return enviar(ctx, conv, { texto: q ? `Listo ✅ Alarma cerrada. El bot vuelve a atender a ${q.etiqueta}.` : 'Listo ✅ Alarma cerrada.' }).then(() => true);
    }
    if (accion === 'yo') {
      if (!i.conversation_id) return enviar(ctx, conv, { texto: 'Esta alarma no tiene un chat para responder.' }).then(() => true);
      const q = await quien(ctx.db, i);
      await reconocerAtencion(ctx, i.conversation_id, enc.nombre);
      await ctx.db.update('conversations', { id: i.conversation_id }, { mode: 'human', state: { ...(q.conv.state ?? {}), atendido_por: conv.wa_id } });
      await guardarEstado(ctx, conv, { atendiendo: i.conversation_id });
      await avisarOtros(ctx, conv.wa_id, `💬 ${enc.nombre} está atendiendo a ${q.etiqueta}.`, i.area_id);
      return enviar(ctx, conv, { texto: `💬 Atendiendo a *${q.etiqueta}*.\nLo que escribas aquí se lo envío tal cual. Cuando termines toca *Terminé* y el bot vuelve a atenderlo.`,
        botones: [{ id: `al:fin:${i.conversation_id}`, titulo: '✅ Terminé' }] }).then(() => true);
    }
    return false;
  }
  // Relevo: mientras atiende, su texto le llega al cliente
  if (conv.state?.atendiendo && m.tipo === 'text' && m.texto?.trim()) {
    const [c] = await ctx.db.select('conversations', { where: { id: conv.state.atendiendo }, limit: 1 });
    if (!c || c.mode !== 'human' || c.state?.atendido_por !== conv.wa_id) {
      await guardarEstado(ctx, conv, { atendiendo: null });
      return false;
    }
    await enviar(ctx, c, { texto: m.texto.trim() });
    return true;
  }
  return false;
}

// Mientras un encargado atiende a ese cliente, lo que el cliente escriba le llega al encargado
export async function reenviarAlEncargado(ctx, conv, m) {
  const a = conv.state?.atendido_por;
  if (!a) return false;
  const contenido = m.tipo === 'text' ? m.texto
    : m.tipo === 'location' ? `📍 mandó su ubicación: https://maps.google.com/?q=${m.lat},${m.lng}`
    : m.tipo === 'audio' ? '🎤 mandó un audio (escúchalo en el panel)'
    : m.tipo === 'image' ? '📷 mandó una foto (mírala en el panel)'
    : m.tipo === 'button' ? `tocó "${m.boton_titulo ?? m.boton_id}"` : 'mandó un mensaje';
  const encConv = await obtenerConversacion(ctx, a);
  await enviar(ctx, encConv, { texto: `💬 *${telefono(conv.wa_id)}:* ${contenido}`,
    botones: [{ id: `al:fin:${conv.id}`, titulo: '✅ Terminé' }] });
  return true;
}

async function avisarOtros(ctx, menos, texto, area) {
  for (const a of await encargados(ctx.db, area)) if (a.wa_id !== String(menos)) await ctx.canal.enviar(a.wa_id, { texto }).catch(() => {});
}
