// Canal de WhatsApp sin red: forma de la plantilla y caída a plantilla fuera de la ventana de 24 h.
import test from 'node:test';
import assert from 'node:assert/strict';
import { crearCanalWhatsApp, leerWebhook, variablePlantilla } from '../src/canal/whatsapp.js';
import { crearAlertador, enviarAlarma, motivoLegible, porQueNoSalio } from '../src/alertas.js';

function falsoFetch(responder) {
  const enviados = [];
  const f = async (url, op) => { const cuerpo = JSON.parse(op.body); enviados.push(cuerpo); const [ok, j] = responder(cuerpo);
    return { ok, status: ok ? 200 : 400, json: async () => j }; };
  return { f, enviados };
}

test('plantilla: variables limpias y payload de los botones de respuesta rápida', async () => {
  const { f, enviados } = falsoFetch(() => [true, { messages: [{ id: 'wamid.1' }] }]);
  const wa = crearCanalWhatsApp({ token: 't', phoneId: 'p', fetchImpl: f });
  await wa.enviarPlantilla('18490000001', { nombre: 'alerta_encargado', variables: ['Cliente\nnecesita    atención', ''], payloads: ['al:ok:1', 'al:yo:1'] });
  const t = enviados[0].template;
  assert.equal(enviados[0].type, 'template');
  assert.deepEqual(t.language, { code: 'es' });
  assert.deepEqual(t.components[0].parameters.map((x) => x.text), ['Cliente necesita atención', '—']);
  assert.deepEqual(t.components.slice(1).map((c) => [c.sub_type, c.index, c.parameters[0].payload]), [['quick_reply', '0', 'al:ok:1'], ['quick_reply', '1', 'al:yo:1']]);
  assert.equal(variablePlantilla('x'.repeat(500)).length, 200);
});

test('resumen de una lista larga: llega completo (con su total) y los botones debajo; uno corto va en un solo mensaje', async () => {
  const { f, enviados } = falsoFetch(() => [true, {}]);
  const wa = crearCanalWhatsApp({ token: 't', phoneId: 'p', fetchImpl: f }), botones = [{ id: 'ped:conf:1', titulo: 'Confirmar' }, { id: 'ped:canc:1', titulo: 'Cancelar' }];
  const largo = '🧾 *Resumen de tu pedido P-1001*\n' + Array.from({ length: 40 }, (_, k) => `• 1 × producto número ${k + 1} de la lista`).join('\n') + '\n*Total: RD$150.00 + los productos*';
  await wa.enviar('1849', { texto: largo, botones });
  assert.deepEqual(enviados.map((x) => x.type), ['text', 'interactive']);
  assert.equal(enviados[0].text.body, largo);
  assert.equal(enviados[1].interactive.body.text, '👆 P-1001: elige una opción');
  assert.deepEqual(enviados[1].interactive.action.buttons.map((b) => b.reply.id), ['ped:conf:1', 'ped:canc:1']);
  enviados.length = 0;
  await wa.enviar('1849', { texto: 'corto', botones });
  assert.deepEqual(enviados.map((x) => [x.type, x.interactive.body.text]), [['interactive', 'corto']]);
});

test('alarma: ventana abierta → mensaje libre; Meta lo rechaza por la ventana → plantilla; sin ventana → plantilla directo', async () => {
  const inc = { id: 'i1', kind: 'escalamiento', severity: 'critical', summary: 'Cliente 1: x', context: { motivo: 'ia_pide_humano:complaint' } };
  const db = (last) => ({ select: async (t) => (t === 'conversations' ? (last ? [{ last_inbound_at: last, state: { canal: 'whatsapp' } }] : []) : []) });
  let rechazar = true;
  const { f, enviados } = falsoFetch((c) => (c.type !== 'template' && rechazar
    ? [false, { error: { message: '(#131047) Re-engagement message' } }] : [true, { messages: [{ id: 'w' }] }]));
  const wa = crearCanalWhatsApp({ token: 't', phoneId: 'p', fetchImpl: f });
  const ahora = Date.parse('2026-12-19T12:00:00Z');

  await enviarAlarma(db('2026-12-19T11:00:00Z'), wa, '1849', inc, { ahora });   // abierta, pero Meta dice que no
  assert.deepEqual(enviados.map((x) => x.type), ['interactive', 'template']);
  rechazar = false; enviados.length = 0;
  await enviarAlarma(db('2026-12-19T11:00:00Z'), wa, '1849', inc, { ahora });
  assert.deepEqual(enviados.map((x) => x.type), ['interactive']);
  enviados.length = 0;
  await enviarAlarma(db('2026-12-17T11:00:00Z'), wa, '1849', inc, { ahora });  // hace 2 días
  await enviarAlarma(db(null), wa, '1849', inc, { ahora });                     // nunca escribió
  assert.deepEqual(enviados.map((x) => x.type), ['template', 'template']);
  assert.match(enviados[0].template.components[0].parameters[2].text, /queja/);
});

test('alarma: el motivo va en palabras claras, nunca el código interno', () => {
  for (const [motivo, espera] of [
    ['el bot no entendió dos mensajes seguidos: ai_guard:comercio_no_visto: merchant_id solo…', 'El bot no le entendió dos mensajes seguidos'],
    ['ia_pide_humano:complaint', 'Tiene una queja o reclamo'], ['ia_pide_humano:human_request', 'Pidió hablar con una persona'],
    ['ia_pide_humano:other', 'El bot no pudo resolverlo solo'], ['ia_pide_humano:not_in_catalog', 'Pidió algo que no está en el catálogo'],
    ['ai_guard:cita_inventada', 'El bot se confundió armando el pedido'], ['cliente quiere cancelar P-1001 en estado picked_up', 'Quiere cancelar un pedido que ya está en marcha'],
    ['fuera de cobertura (16.2 km)', 'Fuera de cobertura (16.2 km)'], ['pago a comercio RD$350.00 no cuadra con RD$400.00', 'Pago a comercio RD$350.00 no cuadra con RD$400.00'],
    ['algo_interno', 'Necesita que lo atienda una persona'], ['', 'Necesita que lo atienda una persona']]) assert.equal(motivoLegible(motivo), espera);
});

test('alarma que no sale por WhatsApp: queda anotado en el aviso y a los demás les llega', async () => {
  const cambios = [], llegaron = [];
  const db = { select: async (t) => (t === 'admin_users' ? [{ alert_wa_id: '1849', display_name: 'Dueño' }, { alert_wa_id: '1829', display_name: 'Pedro' }] : []),
    update: async (t, donde, c) => { cambios.push([t, donde, c]); } };
  const canal = { enviar: async () => { throw new Error('sin red'); }, enviarPlantilla: async (wa) => { if (wa === '1849') throw new Error('(#132001) Template name does not exist'); llegaron.push(wa); } };
  await crearAlertador(db, canal)({ id: 'i1', kind: 'escalamiento', severity: 'critical', summary: 'Cliente 1: x', context: { motivo: 'ia_pide_humano:complaint' } });
  assert.deepEqual(llegaron, ['1829']);
  assert.deepEqual(cambios, [['incidents', { id: 'i1' }, { context: { motivo: 'ia_pide_humano:complaint', alarma_no_enviada: ['Dueño: la plantilla de las alarmas no está activa en Meta (código 132001)'] } }]]);
  assert.equal(porQueNoSalio('WA_400: (#131047) Re-engagement message'), 'hace más de 24 horas que no le escribe al bot (código 131047)');
  assert.equal(porQueNoSalio('WA_401: (#190) Error validating access token'), 'la clave de WhatsApp venció (código 190)');
  assert.equal(porQueNoSalio('fetch failed'), 'fetch failed');
});

test('webhook: guarda cuándo escribió la persona (para descartar reintentos atrasados)', () => {
  const { mensajes } = leerWebhook({ entry: [{ changes: [{ value: { messages: [{ id: 'w1', from: '1829', timestamp: '1766102400', type: 'text', text: { body: 'Hola' } }] } }] }] });
  assert.equal(mensajes[0].m.enviado_at, '2025-12-19T00:00:00.000Z');
});

test('foto del catálogo: va como imagen con enlace y pie', async () => {
  const { f, enviados } = falsoFetch(() => [true, { messages: [{ id: 'w' }] }]);
  await crearCanalWhatsApp({ token: 't', phoneId: 'p', fetchImpl: f }).enviar('1829', { imagen: { url: 'https://x/a.jpg' }, texto: 'Pollo' });
  assert.equal(enviados[0].type, 'image');
  assert.deepEqual(enviados[0].image, { link: 'https://x/a.jpg', caption: 'Pollo' });
});
