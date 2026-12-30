// Respaldo con Claude Haiku: Gemini y Claude simulados (sin red)
import test from 'node:test';
import assert from 'node:assert/strict';
import Anthropic from '@anthropic-ai/sdk';
import { crearLlmGemini, MODELO_CLAUDE } from '../src/llm.js';

const MODELOS = { models: [{ name: 'models/gemini-3.5-flash-lite' }, { name: 'models/gemma-4-31b-it' }] };
const geminiCaido = async (url) => (String(url).endsWith('/models') || String(url).includes('models?')
  ? new Response(JSON.stringify(MODELOS), { status: 200 }) : new Response('{"error":{"code":503}}', { status: 503 }));
const salidaRep = { intent: 'status_available', intent_evidence: 'disponible', confidence: 0.9, reply: 'Listo', need_human: false, need_human_reason: 'none' };

test('Gemini caído (503) → responde Claude Haiku con salida estructurada', async () => {
  const pedidos = [];
  const cliente = { messages: {
    parse: async (p) => { pedidos.push(p); return { stop_reason: 'end_turn', content: [{ type: 'text', text: JSON.stringify(salidaRep) }], parsed_output: salidaRep }; },
    create: async () => { throw new Error('no debía llamarse'); } } };
  const llm = crearLlmGemini({ key: 'x', claudeCliente: cliente, fetchImpl: geminiCaido, esperaMs: 0 });
  const r = await llm.json({ agente: 'repartidor', user: '{"texto":"disponible"}' });
  assert.equal(r.modelo, MODELO_CLAUDE);
  assert.deepEqual(r.salida, salidaRep);
  assert.equal(pedidos[0].model, 'claude-haiku-5-5');
  assert.ok(pedidos[0].output_config.format, 'pidió salida estructurada');
  assert.ok(r.intentos.some((i) => i.error === 'http_503'));
});

test('Claude rechaza el esquema (400) → reintenta sin esquema y extrae el JSON del texto', async () => {
  const cliente = { messages: {
    parse: async () => { throw new Anthropic.BadRequestError(400, { error: { message: 'schema' } }, 'schema', new Headers()); },
    create: async () => ({ stop_reason: 'end_turn', content: [{ type: 'text', text: 'Aquí:\n' + JSON.stringify(salidaRep) }] }) } };
  const llm = crearLlmGemini({ key: 'x', claudeCliente: cliente, fetchImpl: geminiCaido, esperaMs: 0 });
  const r = await llm.json({ agente: 'repartidor', user: '{}' });
  assert.equal(r.modelo, MODELO_CLAUDE);
  assert.equal(r.salida.intent, 'status_available');
});

test('Gemini y Claude caídos → error (el sistema escala; nunca inventa)', async () => {
  const cliente = { messages: { parse: async () => { throw new Anthropic.InternalServerError(529, { error: {} }, 'overloaded', new Headers()); } } };
  const llm = crearLlmGemini({ key: 'x', claudeCliente: cliente, fetchImpl: geminiCaido, esperaMs: 0 });
  const r = await llm.json({ agente: 'cliente', user: '{}' });
  assert.equal(r.error, 'todos_los_modelos_fallaron');
  assert.ok(r.intentos.some((i) => i.modelo === MODELO_CLAUDE && i.error === 'http_529'));
});

test('audio: no se manda a Claude', async () => {
  let llamado = false;
  const cliente = { messages: { parse: async () => { llamado = true; } } };
  const llm = crearLlmGemini({ key: 'x', claudeCliente: cliente, fetchImpl: geminiCaido, esperaMs: 0 });
  const r = await llm.json({ agente: 'audio_transcripcion', user: '{}', adjuntos: [{ mime: 'audio/ogg', base64: 'AA==' }] });
  assert.ok(r.error);
  assert.equal(llamado, false);
});

test('foto con Gemini caído: Claude recibe la imagen; un audio no se le manda', async () => {
  let pedido = null;
  const cliente = { messages: { parse: async (p) => { pedido = p; return { stop_reason: 'end_turn', content: [], parsed_output: { ok: 1 } }; } } };
  const llm = crearLlmGemini({ key: 'k', claudeCliente: cliente, esperaMs: 0, fetchImpl: async () => new Response('{}', { status: 503 }) });
  const r = await llm.json({ agente: 'foto', user: 'u', adjuntos: [{ mime: 'image/jpeg', base64: 'AAA' }] });
  assert.equal(r.salida.ok, 1);
  assert.deepEqual(pedido.messages[0].content[0], { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: 'AAA' } });
  pedido = null;
  assert.ok((await llm.json({ agente: 'audio_transcripcion', user: 'u', adjuntos: [{ mime: 'audio/ogg', base64: 'AAA' }] })).error);
  assert.equal(pedido, null);
});

test('la respuesta llega con el trámite completo: null y campos en blanco no la echan a perder', async () => {
  const llm = crearLlmGemini({ key: 'x', esperaMs: 0, fetchImpl: async (url) => (String(url).includes('models?') ? new Response(JSON.stringify(MODELOS), { status: 200 })
    : new Response(JSON.stringify({ candidates: [{ content: { parts: [{ text: '{"action":"reply","intent":"greeting","reply":"Hola","need_human_reason":null,"order_fields":{"merchant_id":null}}' }] } }] }), { status: 200 })) });
  const r = await llm.json({ agente: 'cliente', user: '{}' });
  assert.deepEqual(r.salida, { action: 'reply', intent: 'greeting', reply: 'Hola', order_fields: {}, need_human: false, need_human_reason: 'none', confidence: 0.7 });
});
