import test from 'node:test';
import assert from 'node:assert/strict';
import { generarJSON, MODELOS_GRATIS } from '../lib/gemini.js';

const modelos = MODELOS_GRATIS.map((m) => ({ label: m.label, id: m.ids[0] }));
const ok = (obj) => ({ ok: true, status: 200, json: async () => ({ candidates: [{ content: { parts: [{ text: JSON.stringify(obj) }] } }] }) });
const err = (status) => ({ ok: false, status, json: async () => ({}), text: async () => '' });

function falso(respuestas) {
  const llamadas = [];
  return { llamadas, fetchImpl: async (url, opt) => {
    const id = url.match(/models\/([^:]+):/)[1];
    llamadas.push({ id, body: JSON.parse(opt.body) });
    const r = respuestas[id];
    return typeof r === 'function' ? r(llamadas) : (r ?? err(503));
  } };
}

test('el orden de la cascada es el pedido por el dueño', () => {
  assert.deepEqual(MODELOS_GRATIS.map((m) => m.label),
    ['Gemini 3.5 Flash-Lite', 'Gemma 4 (31B)', 'Gemini 3.1 Flash-Lite', 'Gemini 3.8 Flash', 'Gemini 4 Hydrogen']);
});

test('503 en el primero → responde Gemma, con el prompt unido y sin modo JSON', async () => {
  const f = falso({ 'gemini-3.5-flash-lite': err(503), 'gemma-4-31b-it': ok({ a: 1 }) });
  const r = await generarJSON({ key: 'k', sys: 'SYS', user: 'USR', schema: { type: 'object' }, modelos, fetchImpl: f.fetchImpl });
  assert.equal(r.label, 'Gemma 4 (31B)');
  assert.deepEqual(r.salida, { a: 1 });
  const g = f.llamadas.at(-1).body;
  assert.equal(g.systemInstruction, undefined);
  assert.match(g.contents[0].parts[0].text, /^SYS[\s\S]*USR$/);
  assert.equal(g.generationConfig.responseMimeType, undefined);
});

test('sin formato guiado (Gemma, o el esquema rechazado) el formato va escrito en las instrucciones; con él, no se repite', async () => {
  const schema = { type: 'object', required: ['pago'], properties: { pago: { type: 'string', enum: ['cash', 'transfer'] } } };
  const f = falso({ 'gemini-3.5-flash-lite': err(503), 'gemma-4-31b-it': ok({ pago: 'cash' }) });
  await generarJSON({ key: 'k', sys: 'SYS', user: 'USR', schema, modelos, fetchImpl: f.fetchImpl });
  assert.equal(f.llamadas[0].body.systemInstruction.parts[0].text, 'SYS');
  assert.match(f.llamadas[1].body.contents[0].parts[0].text, /^SYS[\s\S]*"enum":\["cash","transfer"\][\s\S]*USR$/);
  const g = falso({ 'gemini-3.5-flash-lite': (ll) => (ll.at(-1).body.generationConfig.responseJsonSchema ? { ...err(400), text: async () => '{"error":\n "too many states"}' } : ok({ pago: 'cash' })) });
  const r = await generarJSON({ key: 'k', sys: 'SYS', user: 'USR', schema, modelos, fetchImpl: g.fetchImpl });
  assert.match(g.llamadas[1].body.systemInstruction.parts[0].text, /^SYS[\s\S]*"enum":\["cash","transfer"\]/);
  assert.equal(r.intentos[0].detalle, '{"error": "too many states"}', 'queda por qué lo rechazó');
});

test('salta 503, 429, timeout y respuesta no-JSON hasta el que responde', async () => {
  const f = falso({
    'gemini-3.5-flash-lite': err(503), 'gemma-4-31b-it': err(429),
    'gemini-3.1-flash-lite': async () => { const e = new Error('t'); e.name = 'TimeoutError'; throw e; },
    'gemini-3.8-flash': { ok: true, status: 200, json: async () => ({ candidates: [{ content: { parts: [{ text: 'hola' }] } }] }) },
    'gemini-4-hydrogen': ok({ fin: true }) });
  const r = await generarJSON({ key: 'k', sys: 's', user: 'u', schema: {}, modelos, fetchImpl: f.fetchImpl });
  assert.equal(r.label, 'Gemini 4 Hydrogen');
  assert.deepEqual(r.intentos.filter((i) => i.error).map((i) => i.error), ['http_503', 'http_429', 'timeout', 'no_es_json']);
});

test('400 por el esquema → reintenta el mismo modelo sin esquema', async () => {
  const f = falso({ 'gemini-3.5-flash-lite': (ll) => (ll.at(-1).body.generationConfig.responseJsonSchema ? err(400) : ok({ x: 2 })) });
  const r = await generarJSON({ key: 'k', sys: 's', user: 'u', schema: { type: 'object' }, modelos, fetchImpl: f.fetchImpl });
  assert.equal(r.label, 'Gemini 3.5 Flash-Lite');
  assert.equal(r.conEsquema, false);
});

test('todos saturados → segunda vuelta; si sigue igual, error claro', async () => {
  const f = falso({});
  const r = await generarJSON({ key: 'k', sys: 's', user: 'u', schema: {}, modelos, esperaMs: 1, fetchImpl: f.fetchImpl });
  assert.equal(r.error, 'todos_los_modelos_fallaron');
  assert.equal(f.llamadas.length, 10); // 5 modelos × 2 vueltas
});

test('clave inválida → no insiste con los demás modelos', async () => {
  const f = falso({ 'gemini-3.5-flash-lite': err(403) });
  const r = await generarJSON({ key: 'k', sys: 's', user: 'u', schema: {}, modelos, fetchImpl: f.fetchImpl });
  assert.equal(r.error, 'clave_invalida');
  assert.equal(f.llamadas.length, 1);
});
