// Utilidades compartidas por el orquestador: conversaciones, envío, escalamiento, ajustes.
import { formatear } from '../../ia/lib/numeros.js';
import { motivoLegible } from './alertas.js';

export { formatear };
export const ahoraIso = (ctx) => new Date(ctx.reloj ? ctx.reloj() : Date.now()).toISOString();
export const ACTIVOS = ['assigned', 'at_pickup', 'picked_up', 'at_dropoff'];
export const primerNombre = (n) => String(n || '').trim().split(/\s+/)[0] || '';

// Dentro de un turno (ctx._turno) los ajustes se leen UNA vez: cada lectura es una llamada externa
// y Cloudflare limita cuántas se pueden hacer por mensaje.
export async function ajuste(ctx, clave, porDefecto) {
  if (ctx._turno) {
    ctx._turno.ajustes ??= ctx.db.select('settings').then((f) => new Map(f.map((x) => [x.key, x.value])));
    const m = await ctx._turno.ajustes;
    return m.has(clave) ? m.get(clave) : porDefecto;
  }
  const [r] = await ctx.db.select('settings', { where: { key: clave }, limit: 1 });
  return r ? r.value : porDefecto;
}

export async function tasaActual(ctx) {
  const [r] = await ctx.db.select('fx_rates', { where: { effective_from: ['lte', ahoraIso(ctx)] }, order: 'effective_from.desc', limit: 1 });
  return r ? Number(r.usd_to_dop) : null;
}

// Filas por su código. Dentro de un turno cada una se lee UNA vez (un producto o un comercio no cambia a mitad de un mensaje).
export async function porIds(ctx, tabla, ids) {
  const u = [...new Set(ids)], leer = (x) => (x.length ? ctx.db.select(tabla, { where: { id: ['in', x] } }) : []);
  if (!ctx._turno) return leer(u);
  const ya = (ctx._turno.filas ??= {})[tabla] ??= new Map();
  const faltan = u.filter((id) => !ya.has(id)), filas = await leer(faltan);
  for (const id of faltan) ya.set(id, filas.find((f) => f.id === id) ?? null);
  return u.map((id) => ya.get(id)).filter(Boolean);
}

// entrante: acaba de escribir (se anota en la misma llamada con la que se lee)
export async function obtenerConversacion(ctx, wa_id, { entrante = false } = {}) {
  const quien = { wa_id, line: 'principal' }, ahora = entrante ? { last_inbound_at: ahoraIso(ctx) } : {};
  const leer = async () => (await (entrante ? ctx.db.update('conversations', quien, ahora) : ctx.db.select('conversations', { where: quien, limit: 1 })))[0];
  const c = await leer();
  if (c) return c;
  const [rider] = await ctx.db.select('riders', { where: { wa_id, is_active: true }, limit: 1 });
  const ins = await ctx.db.insert('conversations', { ...quien, role: rider ? 'rider' : 'customer', ...ahora }, { ignorarDuplicados: 'wa_id,line' });
  return ins[0] ?? leer();
}

export async function guardarEstado(ctx, conv, cambios) {
  conv.state = { ...(conv.state || {}), ...cambios };
  await ctx.db.update('conversations', { id: conv.id }, { state: conv.state, updated_at: ahoraIso(ctx) });
}

// salida: { texto, botones?: [{id, titulo}], ubicacion?: {lat, lng, nombre}, imagen?: {url} (texto = pie de foto) }
const filaSalida = (conv, salida, orderId) => ({ conversation_id: conv.id, direction: 'out',
  type: salida.botones?.length ? 'interactive' : salida.ubicacion ? 'location' : salida.imagen ? 'image' : 'text',
  body: salida.texto ?? null, payload: salida, order_id: orderId });
export async function enviar(ctx, conv, salida, orderId = null) {
  await ctx.canal.enviar(conv.wa_id, salida);
  await ctx.db.insert('messages', filaSalida(conv, salida, orderId));
}

// Varias imágenes seguidas con pocas llamadas externas: el registro se guarda junto.
// Devuelve cuántas no se pudieron enviar.
export async function enviarImagenes(ctx, conv, salidas) {
  const filas = [];
  for (const s of salidas) {
    try { await ctx.canal.enviar(conv.wa_id, s); filas.push(filaSalida(conv, s, null)); }
    catch (e) { console.error('imagen', s.imagen?.url, e.message); }
  }
  if (filas.length) await ctx.db.insert('messages', filas);
  return salidas.length - filas.length;
}

export async function enviarA(ctx, wa_id, salida, orderId = null) {
  return enviar(ctx, await obtenerConversacion(ctx, wa_id), salida, orderId);
}

// A varios repartidores (la oferta de un pedido) con pocas llamadas externas: se lee y se registra todo junto.
// Si a uno no se le pudo mandar, los demás la reciben igual. sinRepetirMs: a quien ya se le dijo lo mismo hace menos de eso, no se le repite.
export async function enviarRepartidores(ctx, lista, orderId = null, { sinRepetirMs = 0 } = {}) {
  if (!lista.length) return;
  const convs = await ctx.db.select('conversations', { where: { wa_id: ['in', lista.map((x) => x.wa_id)], line: 'principal' } }), filas = [];
  const nuevos = lista.filter((x) => !convs.some((c) => c.wa_id === x.wa_id));   // nunca han escrito
  if (nuevos.length) convs.push(...await ctx.db.insert('conversations', nuevos.map((x) => ({ wa_id: x.wa_id, line: 'principal', role: 'rider' })), { ignorarDuplicados: 'wa_id,line' }));
  const recientes = sinRepetirMs && convs.length ? await ctx.db.select('messages', { where: { conversation_id: ['in', convs.map((c) => c.id)], direction: 'out',
    created_at: ['gt', new Date(Date.parse(ahoraIso(ctx)) - sinRepetirMs).toISOString()] }, columns: 'conversation_id,body' }) : [];
  for (const { wa_id, salida } of lista) {
    if ((ctx.usadas?.() ?? 0) >= 47) { console.error('aviso a repartidores: no caben todos en una sola vez', lista.length); break; }   // Cloudflare corta en 50
    const conv = convs.find((c) => c.wa_id === wa_id) ?? await obtenerConversacion(ctx, wa_id);
    if (recientes.some((m) => m.conversation_id === conv.id && m.body === salida.texto)) continue;
    try { await ctx.canal.enviar(wa_id, salida); filas.push(filaSalida(conv, salida, orderId)); }
    catch (e) { console.error('aviso', conv.id, e.message); }
  }
  if (filas.length) await ctx.db.insert('messages', filas);
}

// Dentro de un turno se juntan y se guardan todas al final (una sola llamada); ver guardarRegistrosIA
export async function registrarIA(ctx, { conv, orderId, agente, r, motivos = [], valida = true, escalada = false }) {
  const fila = filaIA({ conv, orderId, agente, r, motivos, valida, escalada });
  if (ctx._turno) { ctx._turno.ia.push(fila); return; }
  await ctx.db.insert('ai_decisions', fila);
}
export async function guardarRegistrosIA(ctx) {
  const filas = ctx._turno?.ia.splice(0) ?? [];
  if (filas.length) await ctx.db.insert('ai_decisions', filas);
}
function filaIA({ conv, orderId, agente, r, motivos, valida, escalada }) {
  return ({
    conversation_id: conv?.id ?? null, order_id: orderId ?? null, agent: agente, prompt_version: r?.version ?? '-',
    model: r?.modelo ?? 'ninguno', output: r?.salida ?? { error: r?.error, intentos: r?.intentos }, schema_valid: valida,
    validation_errors: motivos, escalated: escalada, latency_ms: r?.ms ?? null,
  });
}

export async function crearIncidente(ctx, { severidad = 'critical', tipo, resumen, orderId = null, riderId = null, conv = null,
                                            contexto = {}, bloqueante = false }) {
  const [i] = await ctx.db.insert('incidents', {
    severity: severidad, kind: tipo, summary: resumen, order_id: orderId, rider_id: riderId,
    conversation_id: conv?.id ?? null, context: contexto, blocking: bloqueante,
  });
  if (ctx.alAlertar) await ctx.alAlertar(i);   // gancho para push/WhatsApp al dueño
  return i;
}

// Pasa la conversación a una persona: la IA se calla aquí hasta que el operador la devuelva.
export async function escalar(ctx, conv, { motivo, severidad = 'critical', orderId = null, riderId = null, contexto = {}, aviso }) {
  await ctx.db.update('conversations', { id: conv.id }, { mode: 'human', updated_at: ahoraIso(ctx) });
  conv.mode = 'human';
  const ultimos = await mensajesRecientes(ctx, conv, 8);
  await crearIncidente(ctx, { severidad, tipo: 'escalamiento', resumen: `${{ rider: 'Repartidor', partner: 'Socio' }[conv.role] ?? 'Cliente'} ${conv.wa_id}: ${motivoLegible(motivo)}`,
    orderId, riderId, conv, contexto: { ...contexto, motivo, ultimos_mensajes: ultimos } });
  await enviar(ctx, conv, { texto: aviso ?? (conv.role === 'rider'
    ? 'Entendido, ya lo veo con el equipo. Te escriben en un momento.'
    : 'Te comunico con una persona del equipo, ya te responde 🙏') }, orderId);
}

// Tras 3 h sin escribirse, lo que llegue es una conversación nueva: la IA no ve lo de antes
export const SILENCIO_MS = 3 * 3600e3;
// Lo que se habla AHORA: los últimos n mensajes, del más viejo al más nuevo, y cuándo empezó. nueva: hubo un silencio así y todavía no se había notado
export async function charla(ctx, conv, n = 12) {
  const m = (await ctx.db.select('messages', { where: { conversation_id: conv.id }, order: 'created_at.desc', limit: 30,
    columns: 'direction,type,body,order_id,created_at' })).reverse();
  const k = Math.max(0, m.findLastIndex((x, i) => i > 0 && new Date(x.created_at) - new Date(m[i - 1].created_at) > SILENCIO_MS));
  const desde = m[k] ? new Date(m[k].created_at).toISOString() : null;
  return { mensajes: m.slice(k).slice(-n), desde, nueva: k > 0 && !(conv.state?.charla >= desde) };
}
export const mensajesRecientes = async (ctx, conv, n) => (await charla(ctx, conv, n)).mensajes;
export const comoHistorial = (conv, m) => m
  .map((x) => ({ autor: x.direction === 'in' ? ({ rider: 'repartidor', partner: 'socio' }[conv.role] ?? 'cliente') : 'sistema', texto: x.body })).filter((x) => x.texto);
export const historial = async (ctx, conv, n = 8) => comoHistorial(conv, await mensajesRecientes(ctx, conv, n));
