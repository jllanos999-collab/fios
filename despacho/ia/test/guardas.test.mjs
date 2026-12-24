import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { verificarTurnoCliente, verificarTurnoRepartidor, verificarAuditoria, anclada } from '../lib/guardas.js';

const S = (f) => JSON.parse(readFileSync(new URL('../esquemas/' + f, import.meta.url)));
const CLI = S('turno_cliente.schema.json'), REP = S('turno_repartidor.schema.json'), AUD = S('auditoria.schema.json');

const base = { need_human: false, need_human_reason: 'none', confidence: 0.9 };
const ctxCliente = (texto, extra = {}) => ({
  texto, ahora: new Date('2026-12-18T15:00:00Z'), precioViejoDias: 7, categoria: 'comida',
  comercios: new Map([['m1', { is_active: true, category_id: 'comida' }], ['m9', { is_active: false }]]),
  catalogo: new Map([
    ['i1', { merchant_id: 'm1', is_available: true, last_verified_at: '2026-12-17' }],
    ['i2', { merchant_id: 'm1', is_available: true, last_verified_at: '2026-10-01' }],
    ['ix', { merchant_id: 'm2', is_available: true, last_verified_at: '2026-12-17' }],
  ]), ...extra,
});

test('cita anclada tolera acentos y puntuación pero no paráfrasis', () => {
  assert.ok(anclada('dame 2 cuartos de pollo', 'Hola!! Dáme 2 cuartos de pollo, porfa'));
  assert.ok(!anclada('quiero dos cuartos de pollo', 'dame 2 cuartos de pollo'));
});

test('cliente: pedido limpio se aplica', () => {
  const out = { ...base, action: 'reply', intent: 'build_order', reply: 'Listo, ¿me mandas tu ubicación?',
    order_fields: { merchant_id: 'm1' },
    cart_ops: [{ op: 'add', catalog_item_id: 'i1', qty: 2, evidence: 'dame 2 cuartos de pollo' }] };
  const r = verificarTurnoCliente(out, CLI, ctxCliente('dame 2 cuartos de pollo de don beto'));
  assert.equal(r.decision, 'apply', r.motivos.join());
});

test('cliente: ítem que ninguna herramienta devolvió = alucinación → escalar', () => {
  const out = { ...base, action: 'reply', intent: 'build_order', reply: 'ok',
    cart_ops: [{ op: 'add', catalog_item_id: 'inventado', qty: 1, evidence: 'un mofongo' }] };
  assert.equal(verificarTurnoCliente(out, CLI, ctxCliente('quiero un mofongo')).decision, 'escalate');
});

test('cliente: ítem de otro comercio → escalar; comida en texto libre → reintentar como mandado', () => {
  const otro = { ...base, action: 'reply', intent: 'build_order', reply: 'ok', order_fields: { merchant_id: 'm1' },
    cart_ops: [{ op: 'add', catalog_item_id: 'ix', qty: 1, evidence: 'una pizza' }] };
  assert.equal(verificarTurnoCliente(otro, CLI, ctxCliente('una pizza')).decision, 'escalate');
  const libre = { ...base, action: 'reply', intent: 'build_order', reply: 'ok',
    cart_ops: [{ op: 'add', free_text: 'mofongo', qty: 1, evidence: 'un mofongo' }] };
  const l = verificarTurnoCliente(libre, CLI, ctxCliente('un mofongo'));
  assert.equal(l.decision, 'retry');
  assert.match(l.motivos.join(), /mandados/);
  assert.equal(verificarTurnoCliente(libre, CLI, ctxCliente('un mofongo', { categoria: 'mandados' })).decision, 'apply');
  const super_ = verificarTurnoCliente(libre, CLI, ctxCliente('un mofongo', { categoria: 'supermercado' }));
  assert.equal(super_.decision, 'apply');
});

test('cliente: la IA escribe un precio → reintentar', () => {
  const out = { ...base, action: 'reply', intent: 'browse', reply: 'El pollo cuesta RD$350 😊' };
  assert.equal(verificarTurnoCliente(out, CLI, ctxCliente('cuanto cuesta')).decision, 'retry');
});

test('cliente: paga "con 500" sin moneda → se asume pesos, sin preguntar', () => {
  const out = { ...base, action: 'reply', intent: 'build_order', reply: 'Anotado',
    order_fields: { money_mentions: [{ kind: 'tender', evidence: 'pago con 500' }] } };
  const r = verificarTurnoCliente(out, CLI, ctxCliente('pago con 500'));
  assert.equal(r.decision, 'apply');
  assert.equal(r.montos[0].currency, 'DOP');
  assert.equal(r.preguntas.length, 0);
});

test('cliente: la IA pregunta "¿en qué moneda?" sin que el cliente hable de dólares → reintentar', () => {
  const out = { ...base, action: 'reply', intent: 'build_order', reply: '¿Cómo vas a pagar y en qué moneda?' };
  assert.equal(verificarTurnoCliente(out, CLI, ctxCliente('una pizza')).decision, 'retry');
  assert.equal(verificarTurnoCliente({ ...out, reply: 'Sí, aceptamos dólares. ¿Pagas en pesos o en dólares?' }, CLI, ctxCliente('aceptan dólares?')).decision, 'apply');
});

test('cliente: precio viejo se marca como referencial', () => {
  const out = { ...base, action: 'reply', intent: 'build_order', reply: 'ok',
    cart_ops: [{ op: 'add', catalog_item_id: 'i2', qty: 1, evidence: 'una ensalada' }] };
  const r = verificarTurnoCliente(out, CLI, ctxCliente('una ensalada'));
  assert.ok(r.motivos.some((m) => m.startsWith('precio_referencial')));
});

test('cliente: salida fuera de esquema → reintentar', () => {
  const r = verificarTurnoCliente({ action: 'reply', reply: 'hola', extra: 1 }, CLI, ctxCliente('hola'));
  assert.equal(r.decision, 'retry');
});

const pedido = { code: 'P-1001', currency: 'DOP', total_minor: 85000, product_estimated_minor: 70000 };
const ctxRep = (texto, extra = {}) => ({ texto, origen: 'text', pedido, tasa: 59.5, ...extra });
const rbase = { confidence: 0.95, reply: 'Recibido', need_human: false, need_human_reason: 'none' };

test('repartidor: cobro en USD con vuelto en pesos que cuadra → aplicar', () => {
  const t = 'entregué el 1001, cobré 15 dólares y di 42.50 pesos de vuelto';
  const out = { ...rbase, intent: 'delivered', intent_evidence: 'entregué el 1001', order_code: 'P-1001',
    amounts: [{ kind: 'collected', evidence: 'cobré 15 dólares' }, { kind: 'change_given', evidence: 'di 42.50 pesos' }] };
  const r = verificarTurnoRepartidor({ ...out, order_code: 'el 1001' }, REP, ctxRep(t));
  assert.equal(r.decision, 'apply', r.motivos.join());  // "el 1001" = P-1001 y el dinero cuadra
  const r2 = verificarTurnoRepartidor({ ...out, order_code: 'P-1002' }, REP, ctxRep(t));
  assert.equal(r2.decision, 'confirm');                 // habla de otro pedido → se pregunta
  assert.ok(!r2.motivos.includes('cobro_no_coincide'));
});

test('repartidor: cobro que no cuadra → confirmar con el monto esperado', () => {
  const out = { ...rbase, intent: 'payment_collected', intent_evidence: 'cobré 800 pesos',
    amounts: [{ kind: 'collected', evidence: 'cobré 800 pesos' }] };
  const r = verificarTurnoRepartidor(out, REP, ctxRep('cobré 800 pesos'));
  assert.equal(r.decision, 'confirm');
  assert.match(r.preguntas.at(-1).texto, /RD\$850\.00/);
});

test('repartidor: monto inventado por la IA → escalar', () => {
  const out = { ...rbase, intent: 'payment_collected', intent_evidence: 'ya cobré',
    amounts: [{ kind: 'collected', evidence: 'cobré 850 pesos' }] };
  assert.equal(verificarTurnoRepartidor(out, REP, ctxRep('ya cobré')).decision, 'escalate');
});

test('repartidor: "ahí voy" → botones de estado, no cambia nada', () => {
  const out = { ...rbase, confidence: 0.5, intent: 'ambiguous_status', intent_evidence: 'ahí voy' };
  const r = verificarTurnoRepartidor(out, REP, ctxRep('ahí voy'));
  assert.equal(r.decision, 'confirm');
  assert.deepEqual(r.preguntas[0].botones, ['Disponible', 'Pausa', 'Terminé turno']);
});

test('repartidor: ticket de súper 40% más caro → confirmar y avisar al cliente', () => {
  const out = { ...rbase, intent: 'ticket_amount', intent_evidence: 'salió en 980 pesos',
    amounts: [{ kind: 'ticket', evidence: 'salió en 980 pesos' }] };
  const r = verificarTurnoRepartidor(out, REP, ctxRep('la compra salió en 980 pesos'));
  assert.equal(r.decision, 'confirm');
  assert.ok(r.motivos.includes('avisar_cliente_diferencia_ticket'));
});

test('audio: lo crítico se lee de vuelta; si la segunda escucha difiere → revisión', () => {
  const t = 'entregué y cobré cincuenta dólares';
  const out = { ...rbase, intent: 'delivered', intent_evidence: 'entregué',
    amounts: [{ kind: 'collected', evidence: 'cobré cincuenta dólares' }] };
  const r = verificarTurnoRepartidor(out, REP, ctxRep(t, { origen: 'audio', pedido: null,
    verificacion: { amounts: [{ spoken: 'quince dólares' }], status_command: 'delivered', heard_clearly: true } }));
  assert.equal(r.decision, 'confirm');
  assert.ok(r.revision);
  assert.match(r.preguntas.at(-1).texto, /US\$50\.00/);
});

test('auditoría: descarta observaciones con cifras o pedidos que no existen', () => {
  const entrada = { pedidos: [{ code: 'P-1001', total: 85000 }], saldos: [{ rider: 'Ana', DOP: -39250 }] };
  const salida = { data_gaps: [], observations: [
    { severity: 'info', category: 'cash', summary: 'Ana tiene saldo a favor de 392.50', refs: ['Ana'] },
    { severity: 'warning', category: 'cash', summary: 'P-1002 quedó con 500 pendientes', refs: ['P-1002'] },
    { severity: 'warning', category: 'cash', summary: 'Ana debe 1,200', refs: ['Ana'] }] };
  const r = verificarAuditoria(salida, AUD, entrada);
  assert.equal(r.observations.length, 1);
  assert.equal(r.descartadas.length, 2);
});

test('cliente: pregunta por el menú y responde sin buscar → reintentar; si ya buscó, pasa', () => {
  const out = { ...base, action: 'reply', intent: 'browse', reply: 'No tenemos arepas, pero mira lo que hay' };
  const r = verificarTurnoCliente(out, CLI, ctxCliente('qué arepas tienen?'));
  assert.equal(r.decision, 'retry');
  assert.match(r.motivos.join(), /debe_buscar/);
  assert.equal(verificarTurnoCliente(out, CLI, { ...ctxCliente('qué arepas tienen?'), buscoCatalogo: true }).decision, 'apply');
});

test('cliente: cita de un mensaje ANTERIOR del cliente → no es inventada: se ignora sin escalar (no se duplica)', () => {
  const out = { ...base, action: 'reply', intent: 'build_order', reply: 'Anoto efectivo',
    cart_ops: [{ op: 'add', free_text: 'dulce de leche', qty: 1, evidence: '150 pesos de dulce de leche' }],
    order_fields: { category: 'mandados', payment_method: 'cash', money_mentions: [{ kind: 'budget', evidence: '150 pesos de dulce de leche' }] } };
  const ctx = { ...ctxCliente('Efectivos mi rey', { categoria: 'mandados' }), textosPrevios: ['traeme 150 pesos de dulce de leche donde Miguel Repostería'] };
  const r = verificarTurnoCliente(out, CLI, ctx);
  assert.equal(r.decision, 'apply');
  assert.ok(out.cart_ops[0]._repetida && out.order_fields.money_mentions[0]._repetida);
  assert.equal(r.montos.length, 0, 'el monto ya se anotó en su turno');
  // sin ese mensaje anterior, sigue siendo inventado
  const limpia = JSON.parse(JSON.stringify(out, (k, v) => (k === '_repetida' ? undefined : v)));
  assert.equal(verificarTurnoCliente(limpia, CLI, ctxCliente('Efectivos mi rey', { categoria: 'mandados' })).decision, 'escalate');
});

test('cliente: habla de mandar algo por guagua y la IA no marca el envío → reintentar; marcado, pasa', () => {
  const t = 'Quiero mandar una caja con ropa a mi hermana en Santiago por guagua';
  const sin = { ...base, action: 'reply', intent: 'build_order', reply: 'Claro, ¿de dónde la buscamos?' };
  const r0 = verificarTurnoCliente(sin, CLI, ctxCliente(t));
  assert.equal(r0.decision, 'apply', 'lo corrige el sistema sin reintentar');
  assert.equal(sin.order_fields.shipping_mode, 'intercity');
  assert.equal(sin.order_fields.out_of_zone_place, 'Santiago');
  assert.equal(sin.order_fields.category, 'paqueteria');
  delete sin.order_fields;
  const con = { ...sin, order_fields: { category: 'paqueteria', shipping_mode: 'intercity', out_of_zone_place: 'Santiago' } };
  assert.equal(verificarTurnoCliente(con, CLI, ctxCliente(t)).decision, 'apply');
  assert.equal(verificarTurnoCliente(sin, CLI, ctxCliente(t, { envioMarcado: true })).decision, 'apply', 'el borrador ya es un envío');
});

test('cliente: "por guagua" con intent out_of_zone y sin marcar → el sistema lo marca como envío', () => {
  const out = { ...base, action: 'reply', intent: 'out_of_zone', reply: 'Santiago queda fuera de la zona; lo coordinamos por guagua con el encargado 📦' };
  const r = verificarTurnoCliente(out, CLI, ctxCliente('Quiero mandar una caja con ropa a mi hermana en Santiago por guagua', { lugaresFuera: ['Santiago', 'Santo Domingo'] }));
  assert.equal(out.order_fields.shipping_mode, 'intercity');
  assert.equal(out.order_fields.out_of_zone_place, 'Santiago');
  assert.ok(r.motivos.includes('envio_marcado_por_sistema'));
});

test('ya dijo lo que quiere: la IA no se lo vuelve a preguntar', async () => {
  const { yaLoDijo } = await import('../lib/guardas.js');
  const s = (reply, mas = {}) => ({ action: 'reply', intent: 'build_order', reply, ...mas });
  assert.ok(yaLoDijo(s('¡Buenas! Chamaquito Express a la orden 🛵 ¿Qué te llevamos hoy?'), 'Quiero una pizza de tres y medio de Little Caesars'));
  assert.ok(!yaLoDijo(s('¿Qué te llevamos hoy?', { cart_ops: [{ op: 'add' }] }), 'Quiero una pizza'));
  assert.ok(!yaLoDijo(s('¿Qué te llevamos hoy?'), 'Hola, buenas'));
  // Dice que va a mandarlo, pero no anotó nada (respuestas reales de la evaluación)
  for (const [reply, txt] of [
    ['Para mandarte tus arepas y la malta necesito:\n1️⃣ Tu ubicación', 'Quiero dos reina pepiada y una malta de la Arepera'],
    ['Dámelo en un segundo que te busco eso.', 'Buena, yo quiero una pisa de tre y medio de litel sisar'],
    ['Claro que sí, te mandamos a buscar tu pizza. Para pedírtela necesito:', 'Quiero una pizza de tres y medio']]) assert.ok(yaLoDijo(s(reply), txt), reply);
  assert.ok(!yaLoDijo(s('Está cerrado ahora. ¿Te busco otra opción?'), 'Comprame una pizza'));
  assert.ok(!yaLoDijo(s('Ese producto no lo tienen. ¿Quieres otro?'), 'Quiero una pizza'));
});

test('"pago con 500" se anota aunque la IA lo olvide; "con tarjeta" no', () => {
  const v = (texto) => verificarTurnoCliente({ ...base, action: 'reply', intent: 'build_order', reply: 'Listo', cart_ops: [] }, CLI, ctxCliente(texto));
  const r = v('Ok mándamelo, pago con 500 en efectivo');
  assert.deepEqual(r.montos.map((m) => [m.kind, m.minor, m.currency]), [['tender', 50000, 'DOP']]);
  assert.deepEqual(v('pago con 20 dólares').montos.map((m) => [m.minor, m.currency]), [[2000, 'USD']]);
  assert.equal(v('pago con 1,000.').montos[0].minor, 100000);
  for (const t of ['pago con tarjeta', 'pago con transferencia', 'pago con 4111111111111111']) assert.equal(v(t).montos.length, 0, t);
});
