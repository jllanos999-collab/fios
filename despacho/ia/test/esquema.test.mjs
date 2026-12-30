import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { acomodar, formatoEnTexto, paraModelo, validar } from '../lib/esquema.js';

const DIR = new URL('../esquemas/', import.meta.url), leer = (f) => JSON.parse(readFileSync(new URL(f, DIR), 'utf8'));
const CLIENTE = leer('turno_cliente.schema.json');

test('a la IA no se le manda ningún tope de lista alto (Gemini rechazaría el formato entero); nosotros sí lo revisamos', () => {
  const topes = [];
  const mirar = (x) => { if (Array.isArray(x)) x.forEach(mirar); else if (x && typeof x === 'object') { if (typeof x.maxItems === 'number') topes.push(x.maxItems); Object.values(x).forEach(mirar); } };
  for (const f of readdirSync(DIR)) mirar(paraModelo(leer(f)));
  assert.ok(topes.length && Math.max(...topes) <= 10, String(topes));
  assert.equal(CLIENTE.properties.cart_ops.maxItems, 40);
  assert.equal(paraModelo(CLIENTE).properties.cart_ops.maxItems, undefined);
  assert.equal(paraModelo(CLIENTE).properties.cart_ops.items.properties.op.enum.length, 4, 'lo demás va igual');
  const ops = (n) => ({ action: 'reply', intent: 'build_order', reply: 'ok', need_human: false, need_human_reason: 'none', confidence: 0.9,
    cart_ops: Array.from({ length: n }, () => ({ op: 'add', free_text: 'arroz', evidence: 'arroz' })) });
  assert.deepEqual(validar(CLIENTE, ops(40)), []);
  assert.match(validar(CLIENTE, ops(41))[0], /más de 40/);
});

test('acomodar: completa el trámite que la IA dejó en blanco; lo que cambia el sentido sigue siendo un error', () => {
  const casi = { action: 'reply', intent: 'build_order', reply: 'Anotado', need_human_reason: null, tool_requests: null,
    cart_ops: [{ op: 'add', free_text: 'barra de salami', catalog_item_id: null, evidence: 'una barra de salami' }], order_fields: { category: 'mandados', merchant_id: null, pickup_text: 'La Sirena' } };
  const o = acomodar(CLIENTE, casi);
  assert.deepEqual(validar(CLIENTE, o), []);
  assert.deepEqual([o.need_human, o.need_human_reason, o.confidence, 'merchant_id' in o.order_fields, 'tool_requests' in o], [false, 'none', 0.7, false, false]);
  assert.equal(casi.need_human_reason, null, 'no toca lo que dijo la IA');
  // Si dijo por qué hace falta una persona, no se pierde
  assert.deepEqual([acomodar(CLIENTE, { need_human_reason: 'complaint' }).need_human, acomodar(CLIENTE, { need_human: true }).need_human_reason], [true, 'other']);
  // Una respuesta completa queda igual
  const bien = { action: 'reply', intent: 'other', reply: 'Hola', need_human: true, need_human_reason: 'complaint', confidence: 0.4 };
  assert.deepEqual(acomodar(CLIENTE, bien), bien);
  // Lo importante no se adivina
  assert.ok(validar(CLIENTE, acomodar(CLIENTE, { reply: 'Hola' })).some((e) => /action: falta/.test(e)));
  assert.ok(validar(CLIENTE, acomodar(CLIENTE, { ...bien, order_fields: { payment_method: 'efectivo' } })).some((e) => /payment_method/.test(e)));
  // Otros formatos: solo se quitan los vacíos
  assert.deepEqual(acomodar(leer('foto_catalogo.schema.json'), { description: 'Un pollo', visible_text: null }), { description: 'Un pollo' });
  assert.equal(acomodar(CLIENTE, null), null);
});

test('el formato por escrito trae los campos obligatorios y los valores permitidos', () => {
  const t = formatoEnTexto(paraModelo(CLIENTE));
  assert.match(t, /"required":\["action","intent","reply","need_human","need_human_reason","confidence","cart_ops"\]/);
  assert.match(t, /"enum":\["cash","transfer","unknown"\]/);
  assert.equal(formatoEnTexto({}), '');
});

test('ningún campo obligatorio se pierde al preparar el formato para la IA (el menú en foto tiene uno que se llama "title")', () => {
  for (const f of readdirSync(DIR)) {
    const m = paraModelo(leer(f));
    assert.equal(m.title, undefined);
    for (const k of m.required) assert.ok(m.properties[k], `${f}: ${k}`);
  }
  assert.deepEqual(paraModelo(leer('menu_foto.schema.json')).properties.title, { type: 'string', maxLength: 60 });
});
