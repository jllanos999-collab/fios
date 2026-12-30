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

test('cliente: ítem que ninguna herramienta devolvió = alucinación → no se aplica: la IA lo corrige (no se pasa a una persona)', () => {
  const out = { ...base, action: 'reply', intent: 'build_order', reply: 'ok',
    cart_ops: [{ op: 'add', catalog_item_id: 'inventado', qty: 1, evidence: 'un mofongo' }] };
  const r = verificarTurnoCliente(out, CLI, ctxCliente('quiero un mofongo'));
  assert.equal(r.decision, 'retry');
  assert.match(r.errores[0], /ai_guard:item_no_devuelto_por_herramienta: inventado no salió en ninguna búsqueda/);
});

test('cliente: el NOMBRE del negocio donde va su código ("La Sirena") → se corrige, no se pasa a una persona', () => {
  const r = verificarTurnoCliente({ ...base, action: 'reply', intent: 'build_order', reply: 'Anotado', order_fields: { category: 'supermercado', merchant_id: 'La Sirena' } }, CLI, ctxCliente('en la sirena'));
  assert.equal(r.decision, 'retry');
  assert.match(r.errores.join(), /comercio_no_visto.*pickup_text con category "mandados"/);
  // Un comercio registrado pone su rubro, diga lo que diga la IA; uno inactivo sí lo ve una persona
  const out = { ...base, action: 'reply', intent: 'build_order', reply: 'Anotado', order_fields: { category: 'mandados', merchant_id: 'm1' } };
  assert.equal(verificarTurnoCliente(out, CLI, ctxCliente('de don beto')).decision, 'apply');
  assert.equal(out.order_fields.category, 'comida');
  assert.equal(verificarTurnoCliente({ ...out, order_fields: { merchant_id: 'm9' } }, CLI, ctxCliente('de don beto')).decision, 'escalate');
});

test('cliente: ítem de otro comercio → corregir; comida en texto libre → reintentar como mandado', () => {
  const otro = { ...base, action: 'reply', intent: 'build_order', reply: 'ok', order_fields: { merchant_id: 'm1' },
    cart_ops: [{ op: 'add', catalog_item_id: 'ix', qty: 1, evidence: 'una pizza' }] };
  assert.equal(verificarTurnoCliente(otro, CLI, ctxCliente('una pizza')).decision, 'retry');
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
  const inv = verificarTurnoCliente(limpia, CLI, ctxCliente('Efectivos mi rey', { categoria: 'mandados' }));
  assert.equal(inv.decision, 'retry');
  assert.match(inv.errores.join(), /cita_inventada.*monto_inventado/);
  // De ESTE pedido y sin nada anotado todavía ("Quiero una pizza" → "De Little Caesars"): ahora sí se anota
  const rescata = JSON.parse(JSON.stringify(limpia)), r2 = verificarTurnoCliente(rescata, CLI, { ...ctx, textosTema: ctx.textosPrevios });
  assert.equal(r2.decision, 'apply');
  assert.ok(rescata.cart_ops[0]._tema);
  assert.deepEqual(r2.montos.map((m) => [m.minor, m.repetido]), [[15000, true]]);
});

test('cliente: la cita perdona la ortografía, pero un "sí" suelto tiene que ser una palabra entera', () => {
  const v = (evidence, texto, mas = {}) => verificarTurnoCliente({ ...base, action: 'reply', intent: 'build_order', reply: 'Anotado', order_fields: { category: 'mandados' },
    cart_ops: [{ op: 'add', free_text: 'salami', qty: 1, evidence, ...mas }] }, CLI, ctxCliente(texto)).decision;
  assert.equal(v('quiero una barra de salami', 'kiero una bara de salami ombe'), 'apply');
  assert.equal(v('sí', 'Sí, ese mismo'), 'apply');
  assert.equal(v('si', 'en la sirena', { free_text: 'jamón' }), 'retry');
  assert.equal(v('el salami que me gusta', 'mándame un salami'), 'apply', 'citó mal, pero el producto está en el mensaje');
});

test('cliente: un pedido es de un solo comercio; un mandado puede tener dos paradas si se dicen las dos', () => {
  const DB = { negocio: 'Pollos Don Beto', categoria: 'comida', items: [{ catalog_item_id: 'i1', description: '1/4 pollo' }] };
  const SIRENA = { negocio: 'La Sirena', categoria: 'mandados', items: [{ catalog_item_id: null, description: 'barra de salami' }] };
  const v = (texto, order_fields, cart_ops, borrador, merchantActual) => verificarTurnoCliente({ ...base, action: 'reply', intent: 'build_order', reply: 'Anotado', order_fields, cart_ops }, CLI,
    ctxCliente(texto, { borrador, merchantActual, categoria: borrador.categoria }));
  const add = (free_text, evidence) => ({ op: 'add', qty: 1, free_text, evidence });
  // Con pollo de Don Beto anotado pide salami de La Sirena: ni se mezcla ni se pierde
  let r = v('y un salami de la sirena', { category: 'mandados', pickup_text: 'La Sirena' }, [add('salami', 'un salami')], DB, 'm1');
  assert.equal(r.decision, 'retry');
  assert.match(r.errores.join(), /dos_negocios: el pedido en curso es de Pollos Don Beto y ya tiene 1\/4 pollo/);
  // Se cambió de negocio: primero quita lo anterior
  r = v('mejor no, tráeme un salami de la sirena', { category: 'mandados', pickup_text: 'La Sirena' }, [{ op: 'clear', evidence: 'mejor no' }, add('salami', 'un salami')], DB, 'm1');
  assert.equal(r.decision, 'apply', r.motivos.join());
  // Mandado: el segundo lugar no puede borrar el primero
  r = v('y un pica pollo de yulissa', { category: 'mandados', pickup_text: 'Yulissa' }, [add('pica pollo', 'un pica pollo')], SIRENA);
  assert.match(r.errores.join(), /dos_lugares.*"La Sirena y Yulissa"/);
  r = v('y un pica pollo de yulissa', { category: 'mandados', pickup_text: 'La Sirena y Yulissa' }, [add('pica pollo de Yulissa', 'un pica pollo')], SIRENA);
  assert.equal(r.decision, 'apply', r.motivos.join());
  r = v('la sirena de la libertad, y un pan', { category: 'mandados', pickup_text: 'La Sirena de la Libertad' }, [add('pan', 'un pan')], SIRENA);
  assert.equal(r.decision, 'apply', 'es el mismo lugar con más detalle');
});

test('cliente: quitar algo basta con nombrarlo; si no está en el pedido, no se dice que se quitó', () => {
  const borrador = { negocio: 'La Sirena', categoria: 'mandados', items: [{ catalog_item_id: null, description: 'barra de salami' }, { catalog_item_id: null, description: 'pan de agua' }] };
  const v = (texto, free_text) => verificarTurnoCliente({ ...base, action: 'reply', intent: 'modify_order', reply: 'Quitado', cart_ops: [{ op: 'remove', free_text, evidence: texto }] }, CLI, ctxCliente(texto, { borrador, categoria: 'mandados' }));
  assert.equal(v('quita el salami', 'salami').decision, 'apply');
  const r = v('quita el queso', 'queso');
  assert.equal(r.decision, 'retry');
  assert.match(r.errores.join(), /no_esta_en_el_pedido: "queso".*barra de salami, pan de agua/);
});

test('cliente: pasar el chat a una persona solo vale por algo del cliente, no por una duda de la IA', async () => {
  const { escalaSinRazon } = await import('../lib/guardas.js');
  const s = (need_human_reason, intent = 'build_order') => ({ action: 'escalate', need_human: true, intent, need_human_reason });
  for (const [salida, texto, espera] of [
    [s('missing_data'), 'quiero una barra de salami', true], [s('not_in_catalog'), 'quiero un taladro', true], [s('ambiguous'), 'lo de siempre', true],
    [s('other'), 'comida para 4 personas', true], [s('unverified_price', 'human_request'), 'precios del pollo?', true],
    [s('complaint'), 'llegó frío', false], [s('other', 'complaint'), 'llegó frío', false], [s('prescription'), 'tengo la receta', false], [s('policy'), 'aceptan devoluciones?', false],
    [s('other', 'human_request'), 'ponme con alguien de verdad', false], [s('ambiguous'), 'quiero hablar con una persona', false], [s('missing_data'), 'pásame al dueño', false],
    [{ action: 'reply', need_human: false, intent: 'build_order', need_human_reason: 'none' }, 'quiero pan', false],
  ]) assert.equal(escalaSinRazon(salida, texto), espera, `${salida.need_human_reason} | ${texto}`);
});

test('cliente: lo pidió en un mensaje anterior y la IA sigue sin anotarlo → se le recuerda', async () => {
  const { olvidoAnotar } = await import('../lib/guardas.js');
  const s = (mas = {}) => ({ action: 'reply', intent: 'build_order', reply: 'Perfecto, mándame tu ubicación 📍', ...mas });
  const antes = ['Hola', 'Quiero una pizza'];
  assert.equal(olvidoAnotar(s(), antes), 'Quiero una pizza');
  assert.equal(olvidoAnotar(s({ cart_ops: [{ op: 'add' }] }), antes), undefined);
  assert.equal(olvidoAnotar(s({ reply: 'Little Caesars está cerrado ahora' }), antes), undefined);
  assert.equal(olvidoAnotar(s({ intent: 'browse' }), antes), undefined);
  assert.equal(olvidoAnotar(s({ order_fields: { category: 'paqueteria' } }), antes), undefined);
  assert.equal(olvidoAnotar(s(), ['Hola', 'Una compra']), undefined);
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

test('"mejor que sean 3": con un solo producto en el pedido es ese; con varios, la IA tiene que decir cuál', () => {
  const v = (items, op) => verificarTurnoCliente({ ...base, action: 'reply', intent: 'modify_order', reply: 'Listo', cart_ops: [{ op: 'set_qty', qty: 3, evidence: 'mejor que sean 3', ...op }] }, CLI,
    ctxCliente('mejor que sean 3', { merchantActual: null, categoria: 'mandados', borrador: { negocio: 'La Sirena', categoria: 'mandados', items: items.map((description) => ({ description })) } }));
  assert.equal(v(['pan']).decision, 'apply');
  const r = v(['pan', 'leche']);
  assert.equal(r.decision, 'retry');
  assert.match(r.errores.join(), /add_sin_item/);
  assert.equal(v(['pan', 'leche'], { free_text: 'pan' }).decision, 'apply');
});

test('"una compra", "un mandado" o "unas cositas del súper" no son productos; lo demás sí', async () => {
  const { soloProductos } = await import('../lib/guardas.js');
  const quedan = (free_text, order_fields = {}, ctx = {}) => { const s = { order_fields, cart_ops: [{ op: 'add', free_text, evidence: 'x' }] }; soloProductos(s, ctx); return s.cart_ops.length; };
  for (const t of ['Una compra', 'una compra de supermercado', 'un mandado', 'mi pedido', 'unas cositas del súper', 'delivery', 'algo']) assert.equal(quedan(t), 0, t);
  assert.equal(quedan('compra en La Sirena', { pickup_text: 'La Sirena' }), 0);
  assert.equal(quedan('compra de La Sirena', {}, { negocio: 'La Sirena' }), 0);
  for (const t of ['té', '7 up', 'M&M', 'una orden de mofongo', 'comida de perro', 'algo de comer', 'compra del mes', 'pan']) assert.equal(quedan(t), 1, t);
  assert.equal(quedan('una compra', { category: 'paqueteria' }), 1, 'un paquete sí puede ser una compra que ya está hecha');
  // Lo que venden suele estar en el nombre del negocio: sigue siendo un producto
  for (const [t, pickup_text] of [['pica pollo', 'Pica Pollo Yulissa'], ['una orden de pica pollo', 'Pica Pollo Yulissa'], ['pedido de pollo', 'Pollo Loco'], ['un servicio de empanadas', 'Empanadas Doña Ana']]) assert.equal(quedan(t, { pickup_text }), 1, t);
  assert.equal(quedan('pollos', {}, { negocio: 'Pollos Don Beto' }), 1);
  assert.equal(quedan('compra en la sirena', { pickup_text: 'La Sirena de Higüey' }), 0);
  assert.equal(quedan('', {}), 1, 'vacío: lo revisa la regla de siempre');
  // Por el catálogo o con la guarda completa
  const o = { ...base, action: 'reply', intent: 'build_order', reply: '¿Qué te compro?', order_fields: { category: 'mandados' }, cart_ops: [{ op: 'add', free_text: 'una compra', evidence: 'una compra' }] };
  const r = verificarTurnoCliente(o, CLI, ctxCliente('una compra'));
  assert.deepEqual([r.decision, o.cart_ops, r.motivos.includes('no_es_un_producto')], ['apply', [], true]);
});

test('la cantidad va una sola vez: "2 libras de arroz" con qty 2 no sale como "2 × 2 libras de arroz"', async () => {
  const { cantidadUnaVez } = await import('../lib/guardas.js');
  const queda = (free_text, qty, mas) => { const op = { op: 'add', free_text, evidence: 'x', ...(qty === undefined ? {} : { qty }), ...mas }; cantidadUnaVez(op); return [op.qty, op.free_text]; };
  for (const [t, qty, ...x] of [
    ['2 libras de arroz', 2, 2, 'libras de arroz'], ['3 jugos', 3, 3, 'jugos'], ['dos panes', 2, 2, 'panes'], ['un cartón de huevos', 1, 1, 'cartón de huevos'], ['una barra de salami', undefined, undefined, 'barra de salami'],
    ['una barra de salami', 2, 2, 'barra de salami'], ['dos libras y media de pollo', 2.5, 2.5, 'libras de pollo'], ['dos libras y media de pollo', 2, 2.5, 'libras de pollo'], ['2 y media libras de pollo', 1, 2.5, 'libras de pollo'],
    ['media libra de queso', 0.5, 0.5, 'libra de queso'],
    // así ya se entiende, o el número es parte del nombre
    ['2 libras de arroz', 1, 1, '2 libras de arroz'], ['media libra de queso', 1, 1, 'media libra de queso'], ['dos y medio de salami', 1, 1, 'dos y medio de salami'], ['1/4 de pollo', 1, 1, '1/4 de pollo'], ['7 up', 7, 7, '7 up'],
    ['tres leches', 3, 3, 'tres leches'], ['arroz', 2, 2, 'arroz'], ['pan', 1, 1, 'pan']]) assert.deepEqual(queda(t, qty), x, `${t} (${qty})`);
  assert.deepEqual(queda('2 refrescos', 2, { catalog_item_id: 'i1' }), [2, '2 refrescos'], 'en los del catálogo el nombre lo pone el catálogo');
  const o = { ...base, action: 'reply', intent: 'build_order', reply: 'Anotado', order_fields: { category: 'mandados' }, cart_ops: [{ op: 'add', free_text: '2 libras de arroz', qty: 2, evidence: '2 libras de arroz' }] };
  assert.equal(verificarTurnoCliente(o, CLI, ctxCliente('2 libras de arroz')).decision, 'apply');
  assert.deepEqual([o.cart_ops[0].qty, o.cart_ops[0].free_text], [2, 'libras de arroz']);
});

test('cómo paga y la referencia se entienden aunque estén mal escritos, y sin confundirlos con otra cosa', async () => {
  const { pagoDicho, referenciaDicha } = await import('../lib/guardas.js');
  for (const [t, x] of [['pago en efetivo', 'cash'], ['no, en efectivo', 'cash'], ['efestivo mi rey', 'cash'], ['por trasferencia', 'transfer'], ['te transfiero', 'transfer'],
    ['no tengo efectivo', null], ['sin efectivo', null], ['¿efectivo o transferencia?', null], ['mi casa es la azul', null], ['pago con tarjeta', null], ['', null]]) assert.equal(pagoDicho(t), x, t);
  for (const [t, x] of [
    ['En la sirena, quiero una barra de salami te mando la ubicación ahora, es al lado de la casa verde, pago en efectivo', 'al lado de la casa verde'],
    ['Mándame un chicharrón de Don Beto, estoy al lado de la iglesia, pago con mil', 'al lado de la iglesia'], ['toy atra del play pago en efetivo', 'atra del play'],
    ['Es la casa amarilla frente al parque, pago en efectivo', 'la casa amarilla frente al parque'], ['vivo en la calle Duarte 5 te mando la ubicación', 'la calle Duarte 5'],
    ['una pizza del Little Caesars que está al lado del parque', null], ['el colmado es al lado del parque', null], ['estoy en La Romana', null], ['estoy cerca de ahí', null],
    ['estoy en la casa de mi mamá', null], ['es una pizza grande', null], [null, null]]) assert.equal(referenciaDicha(t), x, t);
  assert.equal(referenciaDicha('casa verde frente al colmado, en efectivo'), null);
  assert.equal(referenciaDicha('casa verde frente al colmado, en efectivo', true), 'casa verde frente al colmado', 'se le acaba de pedir: no hace falta el "es"');
  // La guarda anota el pago; lo que diga la IA manda
  const v = (order_fields, intent = 'build_order') => { const o = { ...base, action: 'reply', intent, reply: 'Listo', ...(order_fields ? { order_fields } : {}) }; const r = verificarTurnoCliente(o, CLI, ctxCliente('pago en efectivo')); return [o.order_fields?.payment_method, r.motivos.includes('forma_de_pago_anotada_por_sistema')]; };
  assert.deepEqual([v(undefined), v({ payment_method: 'unknown' }), v({ payment_method: 'transfer' }), v(undefined, 'other')], [['cash', true], ['cash', true], ['transfer', false], [undefined, false]]);
});

test('descuidos: todo lo que la IA dejó sin anotar o volvió a pedir se le devuelve junto; una respuesta buena, no', async () => {
  const { descuidos } = await import('../lib/guardas.js');
  const s = (reply, mas = {}) => ({ action: 'reply', intent: 'build_order', reply, cart_ops: [{ op: 'add', free_text: 'salami', evidence: 'salami' }], ...mas });
  const motivos = (...x) => descuidos(...x).map((y) => y[0]);
  const T = 'un salami, es al lado de la iglesia, pago en efectivo', TODO = { order_fields: { dropoff_reference: 'al lado de la iglesia', payment_method: 'cash' } };
  assert.deepEqual(motivos(s('Anotado. Mándame tu ubicación 📍', TODO), T), []);
  assert.deepEqual(motivos(s('Anotado. Mándame tu ubicación 📍', TODO), T, { tiene: { pin: true } }), ['ya_se_sabe']);
  assert.match(descuidos(s('Me falta una referencia (ej. casa verde) y ¿pagas en efectivo o transferencia?', TODO), T)[0][1], /la referencia es "al lado de la iglesia"; paga en efectivo/);
  assert.match(descuidos(s('Anotado', { order_fields: { payment_method: 'cash' } }), T)[0][1], /dijo "al lado de la iglesia"/);
  assert.deepEqual(motivos(s('¿Cómo pagas?'), 'un salami', { tiene: { pago: 'cash' } }), ['ya_se_sabe'], 'lo había dicho en otro mensaje');
  assert.deepEqual(motivos(s('¿Cómo pagas? Mándame una referencia y tu ubicación'), 'un salami'), [], 'eso sí falta');
  assert.deepEqual(motivos(s('Anotado', { order_fields: { pickup_text: 'el colmado al lado de la iglesia', payment_method: 'cash' } }), T), [], 'ya lo puso como lugar de compra');
  assert.deepEqual(motivos(s('¿Alguna referencia?', { order_fields: { category: 'paqueteria' } }), T), [], 'en un paquete hay dos lugares');
  // Varios productos en uno
  const lista = (t) => motivos(s('Anotado', { cart_ops: [{ op: 'add', free_text: t, evidence: 'x' }] }), t);
  for (const t of ['arroz, aceite y salami', '2 panes y 1 leche', 'arroz\naceite\npan']) assert.deepEqual(lista(t), ['varios_en_uno'], t);
  for (const t of ['dos libras y media de pollo', 'arroz con habichuela', 'pan y queso', 'pizza grande']) assert.deepEqual(lista(t), [], t);
  assert.deepEqual(motivos(s('Anotado. ¿Cómo pagas?', { cart_ops: [{ op: 'add', free_text: 'arroz, aceite, pan', evidence: 'x' }] }), 'arroz, aceite, pan, en efectivo'), ['varios_en_uno', 'ya_se_sabe']);
  // Empezó con "una compra": hay que preguntarle qué quiere, no anotar eso
  const compra = (reply, op = {}) => motivos(s(reply, { cart_ops: [] }), 'quiero una compra', { sinProducto: true, ...op });
  assert.deepEqual([compra('Listo, mándame tu ubicación 📍'), compra('¿Qué te compro?'), compra('Listo', { vacio: false })], [['falta_el_producto'], [], []]);
});

test('cambiar el pedido de negocio: vaciarlo vale si ahora nombró el otro, cite lo que cite; una operación vieja ya no cuenta', async () => {
  const { queQueda } = await import('../lib/guardas.js');
  const borrador = { negocio: 'Pollos Don Beto', categoria: 'comida', items: [{ catalog_item_id: 'i1', description: '1/4 pollo' }] };
  const v = (texto, cart_ops) => verificarTurnoCliente({ ...base, action: 'reply', intent: 'modify_order', reply: 'Listo', order_fields: { category: 'mandados', pickup_text: 'La Sirena' }, cart_ops }, CLI,
    ctxCliente(texto, { borrador, merchantActual: 'm1', textosPrevios: ['quiero pollo'], textosTema: ['quiero pollo'] }));
  const otraVez = { op: 'add', free_text: 'pollo', qty: 1, evidence: 'quiero pollo' };
  assert.equal(v('no, de la sirena', [{ op: 'clear', evidence: 'quiero pollo' }, { ...otraVez }]).decision, 'apply');
  const r = v('no, de allá', [{ op: 'clear', evidence: 'quiero pollo' }, { ...otraVez }]);
  assert.equal(r.decision, 'retry', 'aquí no dijo de dónde: no se le vacía el pedido');
  assert.equal(r.aparte, 'La Sirena');
  const [a, b] = [{ description: 'a' }, { description: 'b' }];
  assert.deepEqual(queQueda([a, b], [{ op: 'clear', _repetida: true }]), [a, b]);
  assert.deepEqual(queQueda([a, b], [{ op: 'remove', free_text: 'a' }]), [b]);
});
