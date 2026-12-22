// Canal de WhatsApp sin red: forma de la plantilla y caída a plantilla fuera de la ventana de 24 h.
import test from 'node:test';
import assert from 'node:assert/strict';
import { crearCanalWhatsApp, leerWebhook, variablePlantilla } from '../src/canal/whatsapp.js';
import { enviarAlarma } from '../src/alertas.js';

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
