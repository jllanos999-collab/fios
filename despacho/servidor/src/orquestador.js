// Punto de entrada de TODO mensaje entrante (WhatsApp; en las pruebas, el canal de dev/canal-prueba.mjs).
// m = { canal, id_externo, wa_id, nombre?, tipo: 'text'|'audio'|'location'|'button'|'image',
//       texto?, boton_id?, boton_titulo?, lat?, lng?, media?: {mime, base64} }
// ctx = { db, llm, canal, programar(orderId, ms), reloj?, alAlertar? }
import { ahoraIso, crearIncidente, enviar, guardarEstado, guardarRegistrosIA, obtenerConversacion, registrarIA } from './base.js';
import { procesarBoton, resolverPendiente, respuestaCorta } from './botones.js';
import { turnoCliente, ubicacionCliente } from './cliente.js';
import { riderDe, turnoRepartidor, pedidoActivo } from './repartidor.js';
import { turnoSocio } from './socio.js';
import { esEncargado, reenviarAlEncargado, turnoEncargado } from './alertas.js';
import { esquemaDe } from './llm.js';
import { validar } from '../../ia/lib/esquema.js';

// Número de ejemplo que usa Meta en el botón "Probar" del webhook: no es una persona
const PRUEBA_META = '16315551181';
const ATRASO_MAX_MS = 15 * 60e3;

// Un turno = un ctx propio: ajustes leídos una vez y registros de IA guardados juntos al final
// (Cloudflare limita las llamadas externas por mensaje).
const deTurno = (ctx) => (ctx._turno ? ctx : { ...ctx, _turno: { ia: [] } });

export async function procesarEntrada(ctx, m) {
  ctx = deTurno(ctx);
  const [reg] = await registrar(ctx, [m]);
  return reg.fin ?? ejecutar(ctx, m, () => despachar(ctx, reg.conv, m, reg.msg), [reg.ev]);
}

/**
 * Varios mensajes seguidos de la misma persona (p.ej. "tráeme una pizza…" y enseguida el pin 📍)
 * se atienden como UNO: primero se guarda la ubicación sin contestar y luego un solo turno con todos los textos.
 * Devuelve un resultado por mensaje, en el mismo orden.
 */
export async function procesarLote(ctx, lista) {
  if (lista.length <= 1) return Promise.all(lista.map((m) => procesarEntrada(ctx, m)));
  ctx = deTurno(ctx);
  const regs = await registrar(ctx, lista);
  const vivos = regs.filter((x) => !x.fin);
  const salida = regs.map((r) => r.fin ?? { ok: true, agrupado: true });
  if (!vivos.length) return salida;

  const { conv } = vivos[0];
  const textos = vivos.filter((x) => x.m.tipo === 'text' && x.m.texto?.trim());
  const pines = vivos.filter((x) => x.m.tipo === 'location');
  const juntable = textos.length >= 1 && textos.length + pines.length === vivos.length && conv.mode !== 'human' && !conv.state?.rol_forzado &&
    conv.role !== 'rider' && conv.role !== 'partner' && !(await esEncargado(ctx.db, conv.wa_id)) &&
    !(textos.length === 1 && respuestaCorta(textos[0].m.texto));   // un "sí" suelto responde a una pregunta abierta
  if (!juntable) {   // botones, audios, repartidores…: uno por uno, en orden
    for (const x of vivos) {
      const c = await obtenerConversacion(ctx, x.m.wa_id);
      salida[lista.indexOf(x.m)] = await ejecutar(ctx, x.m, () => despachar(ctx, c, x.m, x.msg), [x.ev]);
    }
    return salida;
  }
  for (const x of pines) {
    salida[lista.indexOf(x.m)] = await ejecutar(ctx, x.m, () => ubicacionCliente(ctx, conv, x.m.lat, x.m.lng, { silencioso: true }), [x.ev]);
  }
  const ultimo = textos.at(-1);
  const junto = { ...ultimo.m, texto: textos.map((x) => x.m.texto.trim()).join('\n') };
  const r = await ejecutar(ctx, junto, () => despachar(ctx, conv, junto, ultimo.msg), textos.map((x) => x.ev));
  for (const x of textos) salida[lista.indexOf(x.m)] = r;
  return salida;
}

// 1. Registro: idempotencia, conversación, mensajes guardados. Varios seguidos de la misma persona cuestan las mismas llamadas que uno.
//    Por cada mensaje: { m, ev, conv, msg }, o { fin } si no hay que contestar.
async function registrar(ctx, lista) {
  const [{ canal: por = 'sim', wa_id }] = lista;
  if (por === 'whatsapp' && String(wa_id) === PRUEBA_META) return lista.map(() => ({ fin: { ignorado: 'prueba_de_meta' } }));
  // Idempotencia: el mismo id externo se procesa una sola vez (Meta reintenta webhooks)
  const eventos = await ctx.db.insert('webhook_events', lista.map((m) => ({ source: por, external_id: String(m.id_externo), kind: 'message', payload: sinMedia(m) })),
    { ignorarDuplicados: 'source,external_id,kind' });
  const regs = lista.map((m) => {
    const k = eventos.findIndex((e) => e.external_id === String(m.id_externo));
    return k < 0 ? { fin: { duplicado: true } } : { m, ev: eventos.splice(k, 1)[0] };
  });
  const nuevos = regs.filter((x) => !x.fin);
  if (!nuevos.length) return regs;

  const conv = await obtenerConversacion(ctx, wa_id, { entrante: true });
  const canal = por === 'sim' ? 'sim' : 'whatsapp';   // por dónde se le responde a este número
  if (conv.state?.canal !== canal) await guardarEstado(ctx, conv, { canal });
  const desde = ctx._turno.desde = +new Date(nuevos[0].ev.received_at);   // la hora de la base
  // Atrasado (p.ej. WhatsApp lo reintentó horas después): se guarda con la hora en que lo escribió, pero no se contesta fuera de contexto
  const atrasado = (m) => m.enviado_at && Date.parse(ahoraIso(ctx)) - Date.parse(m.enviado_at) > ATRASO_MAX_MS;
  const filas = await ctx.db.insert('messages', nuevos.map(({ m }, k) => ({ conversation_id: conv.id, wamid: por === 'whatsapp' ? String(m.id_externo) : null,
    direction: 'in', type: m.tipo === 'button' ? 'interactive' : m.tipo,
    body: m.texto ?? m.boton_titulo ?? (m.tipo === 'location' ? '📍 [envió su ubicación]' : null), payload: sinMedia(m),
    ...(atrasado(m) ? { created_at: m.enviado_at } : nuevos.length > 1 ? { created_at: new Date(desde + k).toISOString() } : {}) })));   // guardados a la vez, pero en el orden en que los escribió
  for (const [k, x] of nuevos.entries()) {
    Object.assign(x, { conv, msg: filas.find((f) => f.wamid && f.wamid === String(x.m.id_externo)) ?? filas[k] });
    if (atrasado(x.m)) {
      await ctx.db.update('webhook_events', { id: x.ev.id }, { processed_at: ahoraIso(ctx), error: `atrasado: escrito ${x.m.enviado_at}, no se respondió` });
      x.fin = { atrasado: true };
    }
  }
  return regs;
}

// 2. Ejecución con registro del resultado (y aviso al equipo si algo se rompe). eventos: los de los mensajes atendidos juntos.
async function ejecutar(ctx, m, trabajo, eventos) {
  const marcar = (cambios) => ctx.db.update('webhook_events', { id: ['in', eventos.map((e) => e.id)] }, cambios);
  try {
    await trabajo();
    await guardarRegistrosIA(ctx).catch(() => {});
    await marcar({ processed_at: ahoraIso(ctx) });
    return { ok: true };
  } catch (e) {
    // Primero lo que menos llamadas cuesta: anotar el error. Cada paso por separado, para que un fallo no tape al siguiente.
    await marcar({ error: String(e.message).slice(0, 500) }).catch(() => {});
    await guardarRegistrosIA(ctx).catch(() => {});
    try {
      const conv = await obtenerConversacion(ctx, m.wa_id);
      await crearIncidente(ctx, { severidad: 'critical', tipo: 'error_sistema', conv, resumen: `Error procesando mensaje de ${m.wa_id}: ${String(e.message).slice(0, 160)}`,
        contexto: { mensaje: sinMedia(m), stack: String(e.stack).slice(0, 1500) } });
      await enviar(ctx, conv, { texto: 'Tuvimos un problema procesando tu mensaje. Ya avisé al equipo 🙏' });
    } catch { /* sin más llamadas disponibles: queda el error anotado */ }
    return { ok: false, error: e.message };
  }
}

const VUELVE_A_TRABAJAR = /(^\s*|\b(estoy|toy|me pongo|quedo) )disponible(?!\p{L})|(?<!\p{L})volv[ií](?!\p{L})|\b(empiezo|empec[eé]|arranco|arranqu[eé]|inicio|abro|comienzo|entro|entr[eé])( (el|mi))? turno\b/iu;
async function repartidorComoCliente(ctx, conv, m) {
  if (m.tipo === 'text' && VUELVE_A_TRABAJAR.test(m.texto ?? '')) {
    if (conv.state?.modo_cliente_hasta) await guardarEstado(ctx, conv, { modo_cliente_hasta: null });
    return false;
  }
  const r = await riderDe(ctx, conv);
  if (!r || await pedidoActivo(ctx, r)) return false;
  if (r.status === 'off_shift') return true;
  // En turno: pidió algo para él (la IA lo marcó como personal_order) → sigue como cliente un rato
  return !!conv.state?.modo_cliente_hasta && Date.parse(conv.state.modo_cliente_hasta) > Date.parse(ahoraIso(ctx));
}

const sinMedia = (m) => ({ ...m, media: m.media ? { mime: m.media.mime, bytes: Math.round((m.media.base64?.length ?? 0) * 0.75) } : undefined });

async function despachar(ctx, conv, m, msg) {
  // Comandos de prueba (un solo número): /cliente y /repartidor cambian el rol de esta conversación
  const t = (m.texto ?? '').trim().toLowerCase();
  if (t === '/cliente' || t === '/repartidor') {
    const rol = t === '/cliente' ? 'customer' : 'rider';
    if (rol === 'rider' && !(await riderDe(ctx, conv))) return enviar(ctx, conv, { texto: 'Este número no está registrado como repartidor.' });
    await ctx.db.update('conversations', { id: conv.id }, { role: rol });
    conv.role = rol;
    await guardarEstado(ctx, conv, { rol_forzado: rol });
    return enviar(ctx, conv, { texto: `Modo ${rol === 'rider' ? 'repartidor' : 'cliente'} activado.` });
  }

  // Encargados (dueño y números de alertas): botones de las alarmas y respuestas a un cliente que están atendiendo
  const enc = await esEncargado(ctx.db, conv.wa_id);
  if (enc && await turnoEncargado(ctx, conv, m, enc)) return;

  // ¿Quién escribe? Un número registrado como socio (o el teléfono de un comercio) no es un cliente.
  if (!conv.state?.rol_forzado) {
    const quien = await ctx.db.rpc('fn_identify_contact', { p_wa_id: conv.wa_id });
    const rol = quien.role === 'customer' && conv.role === 'unknown' ? 'customer' : quien.role;
    if (rol !== conv.role && !(rol === 'customer' && conv.role === 'rider')) {
      await ctx.db.update('conversations', { id: conv.id }, { role: rol });
      conv.role = rol;
    }
    if (conv.role === 'partner') return turnoSocio(ctx, conv, m, quien);
  }

  // Botones: siempre (incluso en modo humano, para que el dinero y los estados no se traben)
  if (m.tipo === 'button') return procesarBoton(ctx, conv, m.boton_id);
  if (conv.mode === 'human') { await reenviarAlEncargado(ctx, conv, m); return; }   // una persona atiende: la IA no habla

  // Respuesta escrita a una pregunta abierta del sistema
  if (m.tipo === 'text') {
    const corta = respuestaCorta(m.texto);
    if (corta) {
      const [p] = await ctx.db.select('pending_actions', { where: { conversation_id: conv.id, status: 'open', kind: ['neq', 'ticket_approval'] },
        order: 'created_at.desc', limit: 1 });
      if (p && Date.parse(p.expires_at) > Date.parse(ahoraIso(ctx))) return resolverPendiente(ctx, conv, p.id, corta);
    }
  }
  // Cualquier mensaje nuevo deja sin efecto las preguntas viejas (no se confirman cosas fuera de contexto)
  await ctx.db.update('pending_actions', { conversation_id: conv.id, status: 'open', kind: ['neq', 'ticket_approval'] },
    { status: 'expired', resolved_at: ahoraIso(ctx) });

  // Un repartidor fuera de turno o en pausa, sin pedido en curso, también es cliente: puede pedir como cualquiera.
  // Sigue en modo repartidor solo si escribe para volver a trabajar ("disponible", "empiezo turno", "volví").
  let rider = conv.role === 'rider';
  if (rider && await repartidorComoCliente(ctx, conv, m)) { rider = false; conv = { ...conv, role: 'customer' }; }
  switch (m.tipo) {
    case 'location':
      if (rider) {
        const r = await riderDe(ctx, conv);
        await ctx.db.update('riders', { id: r.id }, { last_lat: m.lat, last_lng: m.lng, last_location_at: ahoraIso(ctx), last_signal_at: ahoraIso(ctx) });
        return enviar(ctx, conv, { texto: '📍 Ubicación actualizada.' });
      }
      return ubicacionCliente(ctx, conv, m.lat, m.lng);
    case 'image':
      if (rider) {
        const r = await riderDe(ctx, conv);
        const o = await pedidoActivo(ctx, r);
        if (o) {
          await ctx.db.update('messages', { id: msg.id }, { order_id: o.id });
          return enviar(ctx, conv, { texto: `📸 Foto guardada en el ${o.code}. Confirma el monto con los botones.` }, o.id);
        }
      }
      return enviar(ctx, conv, { texto: 'Recibí tu imagen 👍. Por ahora escríbeme el pedido en texto o por audio.' });
    case 'audio': return audio(ctx, conv, m, msg, rider);
    case 'text':
      return rider ? turnoRepartidor(ctx, conv, m.texto) : turnoCliente(ctx, conv, m.texto, { nombre: m.nombre });
    default:
      return enviar(ctx, conv, { texto: 'Ese tipo de mensaje no lo puedo leer todavía.' });
  }
}

// Doble escucha independiente: transcripción literal + verificación SOLO de lo crítico
async function audio(ctx, conv, m, msg, comoRepartidor = conv.role === 'rider') {
  if (!m.media?.base64) return enviar(ctx, conv, { texto: 'No pude descargar el audio. ¿Me lo envías de nuevo?' });
  const adj = [{ mime: m.media.mime || 'audio/ogg', base64: m.media.base64 }];
  const [tr, ve] = await Promise.all([
    ctx.llm.json({ agente: 'audio_transcripcion', user: 'Transcribe el audio adjunto.', adjuntos: adj }),
    ctx.llm.json({ agente: 'audio_verificacion', user: 'Extrae solo los datos críticos del audio adjunto.', adjuntos: adj }),
  ]);
  const okT = !tr.error && !validar(esquemaDe('audio_transcripcion'), tr.salida).length;
  const okV = !ve.error && !validar(esquemaDe('audio_verificacion'), ve.salida).length;
  await registrarIA(ctx, { conv, agente: 'audio_transcripcion', r: tr, valida: okT });
  await registrarIA(ctx, { conv, agente: 'audio_verificacion', r: ve, valida: okV });
  const transcripcion = okT ? tr.salida : null;
  const verificacion = okV ? ve.salida : { amounts: [], status_command: 'none', heard_clearly: false };   // sin 2.ª escucha → a revisión
  const claro = transcripcion && transcripcion.audio_quality !== 'unintelligible' && transcripcion.transcript?.trim();
  await ctx.db.insert('audio_transcriptions', { message_id: msg.id, provider: 'gemini', model: tr.modelo ?? 'ninguno', language: 'es',
    transcript: transcripcion?.transcript ?? null, extraction: { transcripcion, verificacion },
    decision: claro ? 'confirmation_requested' : 'escalated' });
  if (!claro) return enviar(ctx, conv, { texto: 'No te escuché bien 🙏 ¿Me lo escribes o me mandas otro audio?' });
  await ctx.db.update('messages', { id: msg.id }, { body: transcripcion.transcript });
  return comoRepartidor
    ? turnoRepartidor(ctx, conv, transcripcion.transcript, { origen: 'audio', verificacion, transcripcion })
    : turnoCliente(ctx, conv, transcripcion.transcript, { origen: 'audio', nombre: m.nombre });
}
