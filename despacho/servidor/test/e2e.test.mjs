// Punta a punta: Postgres real (local), IA simulada por guion, canal de pruebas.
// Requiere el Postgres de pruebas (PGHOST/PGPORT). Si no hay, la prueba se salta.
import test from 'node:test';
import assert from 'node:assert/strict';
import { prepararDb } from '../dev/preparar-db.mjs';
import { crearDbPg } from '../dev/pg-db.mjs';
import { crearCanalSim } from '../dev/canal-prueba.mjs';
import { procesarEntrada, procesarLote } from '../src/orquestador.js';
import { alTemporizador } from '../src/despacho.js';
import { enviarResumenAprobado } from '../src/cliente.js';
import { crearAlertador } from '../src/alertas.js';
import { barrido } from '../src/barrido.js';
import { actualizarTasa, guardarPolitica } from '../src/tasa.js';
import { aprobarFoto, crearFotosMemoria, guardarFoto, mirarPendientes, pideFoto, prometeFoto, quitarFoto } from '../src/fotos.js';
import { agregarMenu, aprobarMenu, menusDe, prometeMenu, quitarMenu } from '../src/menus.js';

const ANA = '18095550001', BETO = '18095550002';
const NOMBRE = { [ANA]: 'Ana', [BETO]: 'Beto' };
const OWNER = '00000000-0000-0000-0000-00000000f001';
const POLLO = '00000000-0000-0000-0000-00000000ab01', DON_BETO = '00000000-0000-0000-0000-00000000aa01';

// ---------------------------------------------------------------- IA simulada
const cola = {};
const llm = {
  usados: [],
  async json({ agente, user }) {
    const sig = (cola[agente] ?? []).shift();
    if (!sig) throw new Error(`guion vacío para ${agente}; entrada: ${String(user).slice(0, 300)}`);
    this.usados.push(agente);
    return { salida: typeof sig === 'function' ? sig(JSON.parse(user)) : sig, modelo: 'simulado', version: 'sim', ms: 1 };
  },
};
// Búsqueda en internet simulada (negocios que no están en la base)
let webRespuesta = null;
llm.web = async ({ user }) => { llm.webPedidos = [...(llm.webPedidos ?? []), user]; return webRespuesta ? { salida: webRespuesta, modelo: 'simulado', version: 'sim', ms: 1 } : { error: 'sin_web' }; };
const guion = (agente, ...salidas) => { (cola[agente] ??= []).push(...salidas); };
const cli = (o) => ({ action: 'reply', intent: 'other', reply: 'Listo 👍', need_human: false, need_human_reason: 'none', confidence: 0.95, ...o });
const rep = (o) => ({ reply: 'Recibido', need_human: false, need_human_reason: 'none', confidence: 0.95, ...o });

// ---------------------------------------------------------------- arnés
let db, ctx, n = 0;
const timers = [];
async function llega(wa_id, m) { return procesarEntrada(ctx, { canal: 'sim', id_externo: 'e2e-' + ++n, wa_id, tipo: 'text', ...m }); }
const texto = (wa, t) => llega(wa, { texto: t });
const boton = (wa, id) => llega(wa, { tipo: 'button', boton_id: id, boton_titulo: id });
async function bandeja(wa) {   // mensajes salientes nuevos para ese número (y los marca como leídos)
  const r = await db.pool.query('delete from sim_outbox where wa_id = $1 returning payload, created_at', [wa]);
  return r.rows.sort((a, b) => a.created_at - b.created_at).map((x) => x.payload);
}
const textos = (ms) => ms.map((m) => m.texto ?? '').join('\n---\n');
const botones = (ms) => ms.flatMap((m) => (m.botones ?? []).map((b) => b.id));
const uno = async (sql, p = []) => (await db.pool.query(sql, p)).rows[0];
const pedidoDe = (wa) => uno(`select o.* from orders o join customers c on c.id = o.customer_id where c.wa_id = $1 order by o.created_at desc limit 1`, [wa]);
const riderPorWa = (wa) => uno('select * from riders where wa_id = $1', [wa]);

let disponible = true;
let mercado = 64.5;   // precio de mercado simulado: 64.50 − 5 = 59.50, la tasa de la semilla
test.before(async () => {
  try { await prepararDb('despacho_e2e'); } catch (e) { disponible = false; console.log('sin Postgres local, se salta:', e.message); return; }
  db = crearDbPg({ ...(await import('../dev/preparar-db.mjs')).configPg('despacho_e2e') });
  ctx = { db, llm, canal: crearCanalSim(db), programar: async (orderId, ms) => { timers.push({ orderId, ms }); }, precioMercado: async () => mercado };
});
test.after(async () => { if (db) await db.cerrar(); });
const t = (nombre, fn) => test(nombre, async (tt) => { if (!disponible) return tt.skip('sin Postgres'); await fn(); });

// Un cliente pide 2 pollos de Don Beto, manda su pin (a 6.4 km del comercio) y paga con US$20
async function pedirPollo(wa) {
  guion('cliente',
    cli({ action: 'tools', intent: 'browse', reply: 'Déjame ver', tool_requests: [{ tool: 'search_catalog', query: 'pollo' }] }),
    (u) => {
      assert.ok(u.resultados_herramientas[0].result.some((i) => i.id === POLLO), 'la herramienta devolvió el pollo');
      return cli({ intent: 'build_order', reply: 'Anotado. ¿Me mandas tu ubicación?',
        cart_ops: [{ op: 'add', catalog_item_id: POLLO, qty: 2, evidence: '2 pollos' }],
        order_fields: { category: 'comida', merchant_id: DON_BETO } });
    });
  await texto(wa, 'Hola, quiero 2 pollos de Don Beto');
  await llega(wa, { tipo: 'location', lat: 18.6140, lng: -68.7490 });
  guion('cliente', cli({ intent: 'ready_for_summary', reply: 'Perfecto, te preparo el resumen',
    order_fields: { dropoff_reference: 'casa verde frente al colmado', payment_method: 'cash',
      money_mentions: [{ kind: 'tender', evidence: 'pago con 20 dólares' }] } }));
  await texto(wa, 'casa verde frente al colmado, pago con 20 dólares');
}

// ---------------------------------------------------------------- escenario
let G, P;   // ganador y perdedor de la carrera
const C1 = '18097770001';

t('1. repartidores se ponen disponibles con botón (abre turno)', async () => {
  await boton(ANA, 'est:available');
  await boton(BETO, 'est:available');
  assert.equal((await riderPorWa(ANA)).status, 'available');
  assert.equal((await uno(`select count(*)::int c from shifts where status = 'open'`)).c, 2);
  assert.match(textos(await bandeja(ANA)), /disponible/);
  await bandeja(BETO);
});

t('2. idempotencia: el mismo mensaje dos veces se procesa una vez', async () => {
  const m = { canal: 'sim', id_externo: 'dup-1', wa_id: ANA, tipo: 'button', boton_id: 'est:available' };
  assert.deepEqual(await procesarEntrada(ctx, m), { ok: true });
  assert.deepEqual(await procesarEntrada(ctx, m), { duplicado: true });
  await bandeja(ANA);
});

t('3. cliente arma pedido con herramientas, pin y pago en dólares → resumen del sistema', async () => {
  await pedirPollo(C1);
  const o = await pedidoDe(C1);
  assert.equal(o.status, 'awaiting_customer_confirmation');
  assert.equal(Number(o.product_amount_estimated_minor), 70000);
  assert.equal(Number(o.delivery_fee_minor), 25000, 'tarifa por distancia comercio→cliente');
  assert.equal(Number(o.payment_plan.rate), 59.5, 'tasa congelada en el resumen');
  const ms = await bandeja(C1);
  const resumen = ms.at(-1);
  assert.match(resumen.texto, /Total: RD\$950\.00/);
  assert.match(resumen.texto, /US\$20\.00 \(= RD\$1,190\.00 a 59\.5\) → vuelto RD\$240\.00/);
  assert.deepEqual(resumen.botones.map((b) => b.id.split(':')[1]), ['conf', 'camb', 'canc']);
  assert.ok(!/\d/.test(ms[0].texto.replace(/P-\d+/, '')), 'la IA no dio precios');
});

t('4. confirmar → despacho a los 2 mejores; carrera: uno gana y al otro se le avisa', async () => {
  const o = await pedidoDe(C1);
  await boton(C1, `ped:conf:${o.id}`);
  assert.equal((await pedidoDe(C1)).status, 'dispatching');
  const ofertas = (await db.pool.query('select * from dispatch_offers where order_id = $1', [o.id])).rows;
  assert.equal(ofertas.length, 2);
  const deAna = botones(await bandeja(ANA)).find((b) => b.startsWith('of:si'));
  const deBeto = botones(await bandeja(BETO)).find((b) => b.startsWith('of:si'));
  assert.ok(deAna && deBeto, 'ambos recibieron la oferta');
  await Promise.all([boton(ANA, deAna), boton(BETO, deBeto)]);
  const asignado = await pedidoDe(C1);
  assert.equal(asignado.status, 'assigned');
  G = asignado.rider_id === (await riderPorWa(ANA)).id ? ANA : BETO;
  P = G === ANA ? BETO : ANA;
  assert.match(textos(await bandeja(G)), /es tuyo/);
  assert.match(textos(await bandeja(P)), /ya fue tomado por un compañero/);
  assert.match(textos(await bandeja(C1)), new RegExp(`${NOMBRE[G]} tomó tu pedido`));
});

t('5. retiro, pago al comercio y cobro en dólares con vuelto en pesos → contabilidad', async () => {
  const o = await pedidoDe(C1);
  await boton(P, `rp:llegue:${o.id}`);
  assert.match(textos(await bandeja(P)), /no está a tu nombre/);
  await boton(G, `rp:llegue:${o.id}`);
  assert.ok(botones(await bandeja(G)).includes(`rp:retire_ok:${o.id}`));
  await boton(G, `rp:retire_ok:${o.id}`);
  assert.equal((await pedidoDe(C1)).status, 'picked_up');
  assert.ok(botones(await bandeja(G)).includes(`rp:pague:${o.id}`));
  await boton(G, `rp:pague:${o.id}`);
  assert.ok(botones(await bandeja(G)).includes(`rp:cobro_ok:${o.id}`));
  await boton(G, `rp:cobro_ok:${o.id}`);
  assert.equal((await pedidoDe(C1)).status, 'delivered');
  assert.match(textos(await bandeja(G)), /Tu ganancia: RD\$150\.00/);
  assert.match(textos(await bandeja(C1)), /entregado/);

  const r = await riderPorWa(G);
  const saldo = async (cur) => Number((await uno('select balance_minor from v_rider_balances where rider_id = $1 and currency = $2', [r.id, cur])).balance_minor);
  assert.equal(await saldo('USD'), 2000, 'debe los US$20 que cobró');
  assert.equal(await saldo('DOP'), -109000, 'la casa le debe 700 (comercio) + 240 (vuelto) + 150 (su 60%)');
  const casa = await uno(`select coalesce(sum(owner_revenue_minor),0)::bigint v from v_daily_delivery_revenue where currency = 'DOP'`);
  assert.equal(Number(casa.v), 10000, 'la casa gana el 40% del delivery');
});

t('6. estado por lenguaje natural: pausa clara se aplica; ambigua pide botones', async () => {
  guion('repartidor', rep({ intent: 'status_pause', intent_evidence: 'ponme en pausa' }));
  await texto(G, 'voy a almorzar, ponme en pausa');
  assert.equal((await riderPorWa(G)).status, 'paused');
  await bandeja(G);
  guion('repartidor', rep({ intent: 'ambiguous_status', intent_evidence: 'ahorita veo', confidence: 0.5 }));
  await texto(G, 'ahorita veo');
  assert.equal((await riderPorWa(G)).status, 'paused');
  assert.deepEqual(botones(await bandeja(G)), ['est:available', 'est:pause', 'est:off_shift']);
});

t('7. audio del repartidor: doble escucha, se lee de vuelta y se confirma con "sí"', async () => {
  guion('audio_transcripcion', { transcript: 'me voy a pausar un rato', audio_quality: 'clear', uncertain_spans: [] });
  guion('audio_verificacion', { amounts: [], status_command: 'pause', heard_clearly: true });
  guion('repartidor', rep({ intent: 'status_pause', intent_evidence: 'pausar un rato' }));
  await llega(P, { tipo: 'audio', media: { mime: 'audio/ogg', base64: 'T2dnUw==' } });
  assert.equal((await riderPorWa(P)).status, 'available', 'no cambia sin confirmar');
  const ms = await bandeja(P);
  assert.ok(botones(ms).some((b) => /^pa:.+:si$/.test(b)));
  await texto(P, 'sí');
  assert.equal((await riderPorWa(P)).status, 'paused');
  assert.equal((await uno('select count(*)::int c from audio_transcriptions')).c, 1);
  await bandeja(P);
});

t('8. queja → humano + alarma, y la IA se calla', async () => {
  const C2 = '18097770002';
  guion('cliente', cli({ action: 'escalate', intent: 'complaint', reply: 'Lo siento', need_human: true, need_human_reason: 'complaint' }));
  await texto(C2, 'el pedido me llegó frío, quiero hablar con alguien');
  assert.equal((await uno('select mode from conversations where wa_id = $1', [C2])).mode, 'human');
  assert.equal((await uno(`select count(*)::int c from incidents where kind = 'escalamiento' and severity = 'critical' and summary like $1`, ['%' + C2 + '%'])).c, 1);
  assert.match(textos(await bandeja(C2)), /persona del equipo/);
  await texto(C2, '¿hola?');
  assert.deepEqual(await bandeja(C2), [], 'en modo humano la IA no responde');
});

t('9. anti-alucinación: un producto que ninguna herramienta devolvió → humano', async () => {
  const C3 = '18097770003';
  guion('cliente', cli({ intent: 'build_order', cart_ops: [{ op: 'add', catalog_item_id: '00000000-0000-0000-0000-00000000ab02', qty: 1, evidence: 'un chicharrón' }],
    order_fields: { category: 'comida', merchant_id: DON_BETO } }));
  await texto(C3, 'mándame un chicharrón');
  const inc = await uno(`select * from incidents where summary like $1`, ['%' + C3 + '%']);
  assert.match(inc.context.motivo, /comercio_no_visto|item_no_devuelto/);
  assert.equal((await uno('select count(*)::int c from orders o join customers c on c.id = o.customer_id where c.wa_id = $1', [C3])).c, 0);
});

t('10. nadie toma el pedido → sin repartidor + alarma; vuelve uno → ronda nueva y lo toma', async () => {
  const C4 = '18097770004';
  await boton(G, 'est:available'); await boton(P, 'est:available');
  await bandeja(G); await bandeja(P);
  await pedirPollo(C4);
  const o = await pedidoDe(C4);
  await boton(C4, `ped:conf:${o.id}`);
  await bandeja(C4);
  const ofG = botones(await bandeja(G)).find((b) => b.startsWith('of:no'));
  await bandeja(P);
  await boton(G, ofG);                                   // G no puede
  assert.equal((await pedidoDe(C4)).status, 'dispatching', 'P todavía tiene la oferta viva');
  await db.pool.query(`update dispatch_offers set expires_at = now() - interval '1 s' where order_id = $1 and status = 'sent'`, [o.id]);
  await alTemporizador(ctx, o.id);                       // vence la de P → ola 2 → nadie nuevo
  assert.equal((await pedidoDe(C4)).status, 'no_rider');
  assert.equal((await uno(`select count(*)::int c from incidents where kind = 'no_rider' and order_id = $1`, [o.id])).c, 1);
  assert.match(textos(await bandeja(C4)), /Estamos buscando repartidor/);

  await boton(P, 'est:available');                       // P vuelve a estar libre → ronda 2
  const ofP = botones(await bandeja(P)).find((b) => b.startsWith('of:si'));
  assert.ok(ofP, 'P recibe la oferta de nuevo en la ronda 2');
  await boton(P, ofP);
  const fin = await pedidoDe(C4);
  assert.equal(fin.status, 'assigned');
  assert.equal(fin.rider_id, (await riderPorWa(P)).id);
  const rondas = (await db.pool.query('select distinct round from dispatch_offers where order_id = $1 order by 1', [o.id])).rows.map((x) => x.round);
  assert.deepEqual(rondas, [1, 2]);
  await bandeja(G); await bandeja(C4);
});

t('11. cierre de turno con botones → liquidación por moneda → el dueño liquida', async () => {
  await boton(G, 'est:off_shift');
  assert.deepEqual(botones(await bandeja(G)), ['est:cerrar', 'est:available']);
  await boton(G, 'est:cerrar');
  const r = await riderPorWa(G);
  assert.equal(r.status, 'off_shift');
  const liq = textos(await bandeja(G));
  assert.match(liq, /Entregas a la casa: US\$20\.00/);
  assert.match(liq, /La casa te paga: RD\$1,090\.00/);
  const s = await uno(`select * from shifts where rider_id = $1 and status = 'closing'`, [r.id]);
  await db.rpc('fn_settle_shift', { p_shift: s.id, p_currency: 'USD', p_declared: 2000, p_method: 'cash', p_actor: OWNER });
  await db.rpc('fn_settle_shift', { p_shift: s.id, p_currency: 'DOP', p_declared: 109000, p_method: 'cash', p_actor: OWNER });
  assert.equal((await uno('select status from shifts where id = $1', [s.id])).status, 'settled');
  assert.equal((await uno(`select count(*)::int c from incidents where kind = 'cash_discrepancy'`)).c, 0);
});

const SD = { lat: 18.4861, lng: -69.9312 }, CENTRO = { lat: 18.6160, lng: -68.7080 };

t('13. fuera de zona por texto: la IA lo explica, no se arma pedido y el dueño recibe alarma', async () => {
  const C5 = '18097770005';
  guion('cliente', (u) => {
    assert.match(u.zona.nombre, /Higüey/, 'la IA recibe la zona');
    assert.ok(u.zona.fuera.includes('Santo Domingo'));
    return cli({ intent: 'out_of_zone', reply: 'Por ahora repartimos en Higüey hasta La Otra Banda 🙏 Si es un paquete para enviar por guagua, lo coordinamos.',
      order_fields: { out_of_zone_place: 'Santo Domingo' } });
  });
  await texto(C5, 'Hola, estoy en Santo Domingo, quiero un pollo');
  assert.match(textos(await bandeja(C5)), /Higüey hasta La Otra Banda/);
  const inc = await uno(`select * from incidents where kind = 'fuera_de_zona' and summary like $1`, ['%' + C5 + '%']);
  assert.equal(inc.severity, 'critical');
  assert.match(inc.context.respuesta_bot, /Higüey/, 'el dueño ve lo que respondió el bot');
  assert.equal((await uno('select count(*)::int c from orders o join customers c on c.id = o.customer_id where c.wa_id = $1', [C5])).c, 0);
  assert.equal((await uno('select mode from conversations where wa_id = $1', [C5])).mode, 'bot', 'no se pasa a humano: la IA ya respondió');
});

t('14. pin fuera de la zona → aviso al cliente + una sola alarma (no repite)', async () => {
  const C6 = '18097770006';
  await llega(C6, { tipo: 'location', ...SD });
  assert.match(textos(await bandeja(C6)), /fuera de nuestra zona de reparto \(\*Higüey hasta La Otra Banda\*\)/);
  await llega(C6, { tipo: 'location', ...SD });
  await bandeja(C6);
  assert.equal((await uno(`select count(*)::int c from incidents where kind = 'fuera_de_zona' and summary like $1`, ['%' + C6 + '%'])).c, 1);
  const z = await db.rpc('fn_zone_check', { p_lat: 18.6502, p_lng: -68.6628 });
  assert.equal(z.ok, true, `La Otra Banda está dentro (${z.km} km)`);
});

t('15. envío por guagua a Santo Domingo: el dueño aprueba y pone el costo; luego confirma el cliente', async () => {
  const C7 = '18097770007';
  guion('cliente', cli({ intent: 'build_order', reply: 'Claro, lo coordinamos por guagua. ¿Dónde recogemos la caja?',
    cart_ops: [{ op: 'add', free_text: 'una caja', qty: 1, evidence: 'una caja' }],
    order_fields: { category: 'paqueteria', shipping_mode: 'intercity', out_of_zone_place: 'Santo Domingo' } }));
  await texto(C7, 'Quiero mandar una caja a mi hermana en Santo Domingo por guagua');
  await llega(C7, { tipo: 'location', ...CENTRO });
  assert.match(textos(await bandeja(C7)), /ahí recogemos/);
  guion('cliente', cli({ intent: 'ready_for_summary', reply: 'Perfecto',
    order_fields: { recipient_name: 'Ana Gómez', notes: 'Recibe: Ana Gómez, 809-555-1111', payment_method: 'cash', payment_currency: 'DOP' } }));
  await texto(C7, 'La recibe Ana Gómez 809-555-1111, pago en efectivo en pesos');
  assert.match(textos(await bandeja(C7)), /Se lo paso al encargado/);
  let o = await pedidoDe(C7);
  assert.equal(o.status, 'draft');
  assert.equal(o.shipping_mode, 'intercity');
  assert.equal(o.destination_place, 'Santo Domingo');
  assert.equal(o.owner_approval.status, 'pending');
  assert.ok(o.pickup_lat != null && o.dropoff_lat == null, 'el pin es dónde se recoge');
  const inc = await uno(`select * from incidents where kind = 'aprobacion_envio' and order_id = $1`, [o.id]);
  assert.equal(inc.severity, 'critical');
  await assert.rejects(db.rpc('fn_transition_order', { p_order: o.id, p_to: 'awaiting_customer_confirmation', p_actor: 'ai', p_actor_id: null, p_reason: 't' }),
    /OWNER_APPROVAL_PENDING/, 'sin aprobación no hay resumen');

  await db.rpc('fn_approve_shipment', { p_actor: OWNER, p_order: o.id, p_fee: 50000, p_drop_text: 'Parada de la guagua a Santo Domingo', p_note: null });
  await enviarResumenAprobado(ctx, o.id);
  const ms = await bandeja(C7);
  assert.match(textos(ms), /aprobó tu envío a \*Santo Domingo\*/);
  assert.match(textos(ms), /Envío a Santo Domingo \(guagua\/mensajería\): RD\$500\.00/);
  assert.equal((await uno('select status from incidents where id = $1', [inc.id])).status, 'resolved');
  await boton(C7, `ped:conf:${o.id}`);
  o = await pedidoDe(C7);
  assert.ok(['dispatching', 'no_rider', 'assigned'].includes(o.status), 'confirmado y en despacho: ' + o.status);
  await bandeja(C7);
  for (const w of [ANA, BETO]) await bandeja(w);
});

t('16. socios: no son clientes; menú propio, "pedido listo" avisa al repartidor; el teléfono de un comercio también se reconoce', async () => {
  const S = '18096660001';
  await db.rpc('fn_save_partner', { p_id: null, p_name: 'Pollos Don Beto', p_kind: 'comercio', p_merchant: DON_BETO, p_active: true,
    p_notes: null, p_numbers: [{ wa_id: '8096660001', contact_name: 'María' }] });
  await texto(S, 'Buenas, aquí María de Don Beto');           // sin guion de IA: si pasara por la IA, la prueba 12 lo detecta
  const ms = await bandeja(S);
  assert.match(textos(ms), /equipo de \*Pollos Don Beto\*/);
  assert.deepEqual(botones(ms), ['so:listo', 'so:rep', 'so:enc']);
  assert.equal((await uno('select role from conversations where wa_id = $1', [S])).role, 'partner');
  assert.equal((await uno('select count(*)::int c from customers where wa_id = $1', [S])).c, 0, 'no se registró como cliente');
  assert.equal((await uno(`select count(*)::int c from incidents where kind = 'mensaje_socio'`)).c, 1);

  const activo = await uno(`select o.code, r.wa_id from orders o join riders r on r.id = o.rider_id where o.merchant_id = $1 and o.status = 'assigned'`, [DON_BETO]);
  await bandeja(activo.wa_id);
  await boton(S, 'so:listo');
  assert.match(textos(await bandeja(S)), new RegExp(`le avisé a .* que el ${activo.code} está listo`, 'i'));
  assert.match(textos(await bandeja(activo.wa_id)), new RegExp(`Pollos Don Beto avisa: el \\*${activo.code}\\* está listo`));

  await boton(S, 'so:rep');
  assert.equal((await uno(`select count(*)::int c from incidents where kind = 'socio_pide_repartidor' and severity = 'critical'`)).c, 1);
  assert.equal((await uno('select mode from conversations where wa_id = $1', [S])).mode, 'human');
  await bandeja(S);

  await db.pool.query(`update merchants set phone = '809-666-0002' where id = '00000000-0000-0000-0000-00000000aa02'`);
  await texto('18096660002', 'hola');
  assert.match(textos(await bandeja('18096660002')), /equipo de \*Farmacia Central\*/);
});

t('17. menú y precios: el sistema los muestra con cifras reales; no se escala por precios ni se queda en "déjame ver"', async () => {
  const C = '18097770017';
  // a) la IA intenta escalar por precio → se le corrige → busca → muestra con show_items
  guion('cliente',
    cli({ action: 'escalate', intent: 'human_request', reply: 'Te paso con alguien', need_human: true, need_human_reason: 'unverified_price' }),
    (u) => { assert.match(u.nota_sistema, /show_items/); return cli({ action: 'tools', intent: 'browse', reply: '', tool_requests: [{ tool: 'search_catalog', query: 'pollo' }] }); },
    (u) => cli({ intent: 'browse', reply: 'Claro, aquí tienes 👇', show_items: u.resultados_herramientas[0].result.map((i) => i.id) }));
  await texto(C, 'Precios del pollo?');
  let ms = await bandeja(C);
  assert.match(textos(ms), /1\/4 pollo con tostones — RD\$350\.00/);
  assert.match(textos(ms), /Chicharrón de pollo — RD\$450\.00/);
  assert.equal((await uno(`select mode from conversations where wa_id = $1`, [C])).mode, 'bot', 'no se pasó a humano');

  // b) "déjame ver" sin herramientas → se le pide buscar; olvida show_items pero pidió precios → el sistema los muestra igual
  guion('cliente',
    cli({ intent: 'browse', reply: 'Déjame ver qué opciones hay' }),
    (u) => { assert.match(u.nota_sistema, /herramientas/); return cli({ action: 'tools', intent: 'browse', reply: '', tool_requests: [{ tool: 'search_catalog', query: 'refresco' }] }); },
    cli({ intent: 'browse', reply: 'Tenemos esto 👇' }));
  await texto(C, 'Cuánto cuesta el refresco?');
  ms = await bandeja(C);
  assert.equal(ms.length, 1);
  assert.match(ms[0].texto, /Refresco 20 oz — RD\$75\.00/);

  // c) un id que no salió de una herramienta no se muestra
  guion('cliente', cli({ intent: 'browse', reply: 'Mira 👇', show_items: ['00000000-0000-0000-0000-00000000ab04'] }));
  await texto(C, 'ok gracias');
  ms = await bandeja(C);
  assert.doesNotMatch(textos(ms), /Acetaminof/);
});

t('18. alarmas: texto claro con botones; "Respondo yo" pasa mensajes en ambos sentidos; "Terminé" devuelve al bot; repeticiones con tope', async () => {
  const DUENO = '18490000001', C = '18097770018';
  const OTRO = '18490000002';   // encargado extra que no ha escrito en 24 h → le llega la plantilla
  await db.pool.query(`update admin_users set alert_wa_id = $1 where user_id = $2`, [DUENO, OWNER]);
  await db.pool.query(`insert into conversations(wa_id, line, role, last_inbound_at, state) values ($1, 'principal', 'customer', now(), '{"canal":"whatsapp"}')`, [DUENO]);
  await db.pool.query(`insert into settings(key, value) values ('alert_extra', $1) on conflict (key) do update set value = excluded.value`,
    [JSON.stringify([{ wa_id: OTRO, nombre: 'Pedro' }])]);
  ctx.alAlertar = crearAlertador(db, ctx.canal);
  try {
    guion('cliente', cli({ action: 'escalate', intent: 'complaint', reply: 'Lo siento', need_human: true, need_human_reason: 'complaint' }));
    await texto(C, 'El pedido de ayer llegó frío y quiero mi dinero');
    let al = await bandeja(DUENO);
    assert.equal(al.length, 1);
    assert.match(al[0].texto, /Cliente necesita atención/);
    assert.match(al[0].texto, /809-777-0018/);
    assert.match(al[0].texto, /llegó frío/);
    assert.match(al[0].texto, /Tiene una queja/);
    assert.doesNotMatch(al[0].texto, /ia_pide_humano|ai_guard/);
    const [ok, yo] = al[0].botones.map((b) => b.id);
    assert.match(ok, /^al:ok:/); assert.match(yo, /^al:yo:/);
    const pl = await bandeja(OTRO);   // fuera de la ventana de 24 h: plantilla con los mismos botones
    assert.equal(pl.length, 1);
    assert.equal(pl[0].plantilla, 'alerta_encargado');
    assert.match(pl[0].texto, /Cliente necesita atención · Cliente: 809-777-0018 · Tiene una queja o reclamo · "El pedido de ayer llegó frío/);
    assert.deepEqual(pl[0].botones.map((b) => b.id), [ok, yo]);
    await bandeja(C);

    // "Respondo yo": deja de repetirse y se vuelve un chat a través del dueño
    await boton(DUENO, yo);
    assert.match(textos(await bandeja(DUENO)), /Atendiendo a/);
    assert.match(textos(await bandeja(OTRO)), /Dueño \(demo\) está atendiendo a 809-777-0018/);
    const inc = await uno(`select * from incidents where id = $1`, [yo.split(':')[2]]);
    assert.equal(inc.status, 'acknowledged');
    await texto(C, 'hola? alguien?');
    assert.match(textos(await bandeja(DUENO)), /809-777-0018:\* hola\? alguien\?/);
    await texto(DUENO, 'Hola, soy el encargado. Ya te hago el reembolso 🙏');
    assert.equal(textos(await bandeja(C)), 'Hola, soy el encargado. Ya te hago el reembolso 🙏');
    await db.pool.query(`update incidents set created_at = now() - interval '1 hour' where id = $1`, [inc.id]);
    await barrido(ctx);
    assert.equal((await bandeja(DUENO)).length, 0, 'reconocida: no se repite');

    // "Terminé": se resuelve y el bot vuelve a atender
    await boton(DUENO, `al:fin:${inc.conversation_id}`);
    assert.match(textos(await bandeja(DUENO)), /vuelve a ser atendido por el bot/);
    assert.equal((await uno(`select status from incidents where id = $1`, [inc.id])).status, 'resolved');
    assert.equal((await uno(`select mode from conversations where wa_id = $1`, [C])).mode, 'bot');
    guion('cliente', cli({ intent: 'greeting', reply: '¡Hola! ¿Qué te gustaría pedir?' }));
    await texto(C, 'gracias');
    assert.match(textos(await bandeja(C)), /Qué te gustaría pedir/);
    assert.equal(textos(await bandeja(DUENO)), '', 'el dueño ya no recibe lo del cliente');

    // Sin atender: se repite como mucho 3 veces y "Ya se atendió" la cierra
    guion('cliente', cli({ action: 'escalate', intent: 'human_request', reply: 'Te paso', need_human: true, need_human_reason: 'other' }));
    await texto(C, 'quiero hablar con alguien');
    al = await bandeja(DUENO);
    const id2 = al[0].botones[0].id.split(':')[2];
    for (let k = 0; k < 5; k++) {
      await db.pool.query(`update incidents set created_at = now() - interval '1 hour',
        context = context || jsonb_build_object('realertado_at', (now() - interval '1 hour')::text) where id = $1`, [id2]);
      await barrido(ctx);
    }
    const reps = (await bandeja(DUENO)).filter((m) => /Sigue sin atender/.test(m.texto));
    assert.equal(reps.length, 3);
    assert.match(reps[2].texto, /\(3\/3\)/);
    await boton(DUENO, `al:ok:${id2}`);
    assert.match(textos(await bandeja(DUENO)), /Alarma cerrada/);
    assert.equal((await uno(`select mode from conversations where wa_id = $1`, [C])).mode, 'bot');
    await bandeja(C);
  } finally {
    ctx.alAlertar = undefined;
    await db.pool.query(`update admin_users set alert_wa_id = null where user_id = $1`, [OWNER]);
    await db.pool.query(`delete from settings where key = 'alert_extra'`);
    await bandeja(OTRO);
  }
});

t('19. mandado de un negocio no registrado, paquete local con dos pines y tasa del dólar', async () => {
  const C = '18097770019';
  guion('cliente', cli({ intent: 'other', reply: 'Sí aceptamos dólares 👍', show_rate: true }));
  await texto(C, 'a cuánto recibes el dólar?');
  assert.match(textos(await bandeja(C)), /US\$1 = RD\$59\.50/);

  guion('cliente', cli({ intent: 'build_order', reply: 'Claro, ¿dónde lo recogemos y a dónde lo llevamos? 📍',
    order_fields: { category: 'paqueteria', notes: 'paquete de mi negocio' } }));
  await texto(C, 'pueden retirar un paquete en mi negocio y llevarlo a otra parte?');
  await bandeja(C);
  await llega(C, { tipo: 'location', lat: 18.6135, lng: -68.7040 });
  assert.match(textos(await bandeja(C)), /ahí recogemos el paquete.*\n.*dónde lo entregamos/s);
  await llega(C, { tipo: 'location', lat: 18.6200, lng: -68.7300 });
  const o = await pedidoDe(C);
  assert.equal(o.kind, 'parcel');
  assert.ok(o.pickup_lat != null && o.dropoff_lat != null, 'dos puntos distintos');
  assert.notEqual(Number(o.pickup_lng), Number(o.dropoff_lng));
  await bandeja(C);
});

t('20. pregunta por el menú y la IA contesta sin buscar → el sistema busca por ella y muestra lo real', async () => {
  const C = '18097770020';
  guion('cliente',
    cli({ intent: 'browse', reply: 'No tenemos pollos 😕' }),
    (u) => {
      assert.match(u.nota_sistema, /ya buscó/);
      const r = u.resultados_herramientas.at(-1);
      assert.equal(r.args.por, 'sistema');
      assert.ok(r.result.some((i) => i.id === POLLO));
      return cli({ intent: 'browse', reply: 'Mira lo que hay 👇', show_items: r.result.map((i) => i.id) });
    });
  await texto(C, 'Qué pollos tienen?');
  const ms = await bandeja(C);
  assert.equal(ms.length, 1);
  assert.doesNotMatch(ms[0].texto, /No tenemos/);
  assert.match(ms[0].texto, /1\/4 pollo con tostones — RD\$350\.00/);
});

t('21. tasa del dólar automática: mercado − RD$5, cada 6 h; si la fuente falla se queda la anterior; manual no se toca', async () => {
  const tasa = async () => Number((await uno('select usd_to_dop from fx_rates order by effective_from desc, id desc limit 1')).usd_to_dop);
  await db.pool.query(`delete from settings where key = 'fx_policy'`);
  mercado = 66.25;
  assert.deepEqual(await actualizarTasa(ctx), { mercado: 66.25, tasa: 61.25 });
  assert.equal(await tasa(), 61.25);
  mercado = 70;
  assert.equal((await actualizarTasa(ctx)).omitido, 'reciente', 'no vuelve a consultar antes de 6 h');
  mercado = null;
  assert.equal((await actualizarTasa(ctx, { forzar: true })).error, 'sin_mercado');
  assert.equal(await tasa(), 61.25, 'si la fuente falla, se queda la anterior');
  await guardarPolitica(db, { modo: 'manual' }, new Date().toISOString());
  mercado = 70;
  assert.equal((await actualizarTasa(ctx, { forzar: true })).omitido, 'manual');
  await guardarPolitica(db, { modo: 'auto', descuento: 5 }, new Date().toISOString());
  mercado = 64.5;
  await actualizarTasa(ctx, { forzar: true });
  assert.equal(await tasa(), 59.5);
});

t('22. mensaje que llega con horas de atraso (reintento de WhatsApp): se guarda pero no se contesta', async () => {
  const C = '18097770022';
  await llega(C, { texto: 'Hola', enviado_at: new Date(Date.now() - 3 * 3600e3).toISOString() });
  assert.equal((await bandeja(C)).length, 0);
  const ev = await uno(`select processed_at, error from webhook_events where external_id = $1`, ['e2e-' + n]);
  assert.ok(ev.processed_at);
  assert.match(ev.error, /^atrasado/);
  assert.ok(await uno(`select 1 from messages m join conversations c on c.id = m.conversation_id where c.wa_id = $1 and m.body = 'Hola'`, [C]));
  guion('cliente', cli({ intent: 'greeting', reply: '¡Hola! ¿Qué te gustaría pedir?' }));
  await llega(C, { texto: 'Hola otra vez', enviado_at: new Date().toISOString() });   // uno reciente sí se contesta
  assert.equal((await bandeja(C)).length, 1);
});

t('23. temas cerrados no se mezclan: fuera de zona descarta el borrador vacío; "deja eso" lo cierra; un borrador de hace 3 h no recibe el pin nuevo', async () => {
  const C = '18097770023';
  const borradorDe = async () => (await uno(`select state->>'draft_order_id' d from conversations where wa_id = $1`, [C])).d;
  // a) pide un paquete (se abre borrador) y luego resulta que es de Santo Domingo a La Romana
  guion('cliente', cli({ intent: 'build_order', reply: '¡Claro! ¿De dónde lo retiramos?', order_fields: { category: 'paqueteria' } }));
  await texto(C, 'pueden retirar un paquete en mi negocio?');
  const d1 = await borradorDe();
  assert.ok(d1);
  guion('cliente', cli({ intent: 'out_of_zone', reply: 'Eso queda fuera de la zona…', order_fields: { out_of_zone_place: 'Santo Domingo' } }));
  await texto(C, 'Santo domingo para la romana');
  assert.equal(await borradorDe(), null, 'el borrador vacío se descartó');
  assert.equal((await uno('select status from orders where id = $1', [d1])).status, 'cancelled');
  await bandeja(C);
  // el pin que llega después es un tema nuevo
  await llega(C, { tipo: 'location', lat: 18.6135, lng: -68.7040 });
  let ms = textos(await bandeja(C));
  assert.doesNotMatch(ms, /recogemos/);
  assert.match(ms, /Ubicación recibida, está dentro de nuestra zona/);

  // b) "deja eso" cierra un borrador con cosas
  guion('cliente', cli({ action: 'tools', intent: 'browse', reply: '', tool_requests: [{ tool: 'search_catalog', query: 'pollo' }] }),
    cli({ intent: 'build_order', reply: 'Anotado', cart_ops: [{ op: 'add', catalog_item_id: POLLO, qty: 1, evidence: 'un pollo' }],
      order_fields: { category: 'comida', merchant_id: DON_BETO } }));
  await texto(C, 'quiero un pollo de Don Beto');
  const d2 = await borradorDe();
  assert.ok(d2);
  guion('cliente', cli({ intent: 'other', reply: 'De acuerdo, a la orden 🛵' }));
  await texto(C, 'Está bien mnt, deja eso, gracias');
  assert.equal(await borradorDe(), null);
  assert.equal((await uno('select status from orders where id = $1', [d2])).status, 'cancelled');
  await bandeja(C);

  // c) un borrador sin cambios por más de 3 h no se usa para lo nuevo
  guion('cliente', cli({ intent: 'build_order', reply: '¡Claro! ¿De dónde lo retiramos?', order_fields: { category: 'paqueteria' } }));
  await texto(C, 'necesito llevar un paquete');
  const d3 = await borradorDe();
  await db.pool.query(`update orders set updated_at = now() - interval '4 hours' where id = $1`, [d3]);
  await bandeja(C);
  await llega(C, { tipo: 'location', lat: 18.6135, lng: -68.7040 });
  ms = textos(await bandeja(C));
  assert.doesNotMatch(ms, /recogemos/);
  assert.equal((await uno('select status from orders where id = $1', [d3])).status, 'cancelled');
});

t('24. mandado: al decir cómo paga, la IA repite el presupuesto dicho antes → no se escala ni se duplica', async () => {
  const C = '18097770024';
  guion('cliente', cli({ intent: 'build_order', reply: 'Claro, ¿tu ubicación? 📍',
    cart_ops: [{ op: 'add', free_text: 'dulce de leche', qty: 1, evidence: 'traeme 150 pesos de dulce de leche' }],
    order_fields: { category: 'mandados', pickup_text: 'Miguel Repostería', money_mentions: [{ kind: 'budget', evidence: '150 pesos' }] } }));
  await texto(C, 'traeme 150 pesos de dulce de leche donde Miguel Repostería');
  guion('cliente', cli({ intent: 'build_order', reply: '¿Cómo pagas?',
    cart_ops: [{ op: 'add', free_text: 'dulce de leche', qty: 1, evidence: 'traeme 150 pesos de dulce de leche' }],
    order_fields: { payment_method: 'cash', payment_currency: 'DOP', money_mentions: [{ kind: 'budget', evidence: '150 pesos de dulce de leche' }] } }));
  await texto(C, 'Efectivos mi rey');
  const conv = await uno(`select mode from conversations where wa_id = $1`, [C]);
  assert.equal(conv.mode, 'bot', 'no se pasó a humano');
  const o = await pedidoDe(C);
  const items = (await db.pool.query('select qty from order_items where order_id = $1', [o.id])).rows;
  assert.equal(items.length, 1, 'no se duplicó');
  assert.equal(Number(o.product_amount_estimated_minor), 15000);
  assert.equal(o.payment_plan.method, 'cash');
  await bandeja(C);
});

t('25. alarma de pedido sin repartidor: trae qué es, dónde recoger y el mapa de entrega', async () => {
  const { textoAlarma } = await import('../src/alertas.js');
  const o = await pedidoDe('18097770024');
  await db.pool.query(`update orders set dropoff_lat = 18.62, dropoff_lng = -68.71, dropoff_reference = 'fuera del auto aire' where id = $1`, [o.id]);
  const t = await textoAlarma(db, { id: 'x', kind: 'no_rider', severity: 'critical', order_id: o.id, summary: `${o.code}: ningún repartidor aceptó`, context: {} });
  assert.match(t, new RegExp(`Pedido ${o.code} sin repartidor`));
  assert.match(t, /809-777-0024/);
  assert.match(t, /1 dulce de leche/);
  assert.match(t, /Recoger: Miguel Repostería/);
  assert.match(t, /maps\.google\.com\/\?q=18\.62,-68\.71 \(fuera del auto aire\)/);
});

t('26. texto y pin seguidos se atienden como UN caso: una sola respuesta y el pedido ya lleva la ubicación', async () => {
  const C = '18097770026';
  const msj = (m) => ({ canal: 'sim', id_externo: 'e2e-' + ++n, wa_id: C, tipo: 'text', ...m });
  guion('cliente', (u) => {
    assert.equal(u.ubicacion_recibida, true, 'la IA sabe que ya llegó el pin');
    return cli({ intent: 'build_order', reply: 'Claro, te la compramos 🛵 ¿Alguna referencia para encontrarte?',
      cart_ops: [{ op: 'add', free_text: 'pizza de 350', qty: 1, evidence: 'una pizza de little ceasers, la de 350' }],
      order_fields: { category: 'mandados', pickup_text: 'Little Caesars' } });
  });
  const r = await procesarLote(ctx, [msj({ texto: 'Weo, comprame una pizza de little ceasers, la de 350 y un refresco familiar' }),
    msj({ tipo: 'location', lat: 18.6135, lng: -68.7040 })]);
  assert.equal(r.length, 2);
  const ms = await bandeja(C);
  assert.equal(ms.length, 1, 'una sola respuesta: ' + textos(ms));
  assert.doesNotMatch(textos(ms), /Qué necesitas/);
  const o = await pedidoDe(C);
  assert.equal(o.category_id, 'mandados');
  assert.ok(o.dropoff_lat != null, 'el pin quedó como entrega');
  // ambos mensajes quedaron procesados
  const ev = await db.pool.query(`select processed_at from webhook_events where external_id in ($1, $2)`, ['e2e-' + (n - 1), 'e2e-' + n]);
  assert.ok(ev.rows.every((x) => x.processed_at));
});

t('27. pin que llega cuando el turno del pedido ya pasó (sin borrador): se lee junto con lo que pidió, no "¿qué necesitas?"', async () => {
  const C = '18097770027';
  guion('cliente', cli({ intent: 'build_order', reply: '¡Claro! ¿De qué tamaño?' }));   // no armó pedido todavía
  await texto(C, 'Quiero un pica pollo de Yulissa de 250');
  await bandeja(C);
  guion('cliente', (u) => {
    assert.equal(u.ubicacion_recibida, true);
    return cli({ intent: 'build_order', reply: 'Perfecto, ya tengo tu ubicación ✅ ¿Alguna referencia?',
      cart_ops: [{ op: 'add', free_text: 'pica pollo', qty: 1, evidence: 'un pica pollo de Yulissa' }],
      order_fields: { category: 'mandados', pickup_text: 'Yulissa' } });
  });
  await llega(C, { tipo: 'location', lat: 18.6135, lng: -68.7040 });
  const ms = textos(await bandeja(C));
  assert.match(ms, /ya tengo tu ubicación/);
  assert.doesNotMatch(ms, /Qué necesitas/);
  const o = await pedidoDe(C);
  assert.equal(o.pickup_text, 'Yulissa');
  assert.ok(o.dropoff_lat != null);
});

t('28. negocio que no está en la base: se busca en internet; si está cerrado se dice; el menú de internet lo agrega el sistema; nunca se queda en "dame un segundo"', async () => {
  const C = '18097770028';
  webRespuesta = { encontrado: true, nombre: 'Little Caesars Higüey', direccion: 'Av. Laguna Llana, Higüey', abierto_ahora: false,
    horario_hoy: '10:00–22:00', menu: [{ nombre: 'Pizza Classic Pepperoni', precio_dop: 350 }, { nombre: 'Crazy Bread', precio_dop: 150 }] };
  guion('cliente',
    cli({ action: 'tools', intent: 'build_order', reply: 'Déjame ver', tool_requests: [{ tool: 'search_catalog', query: 'Little Caesars' }] }),
    (u) => {
      assert.match(u.resultados_herramientas[0].result.nota, /lookup_business/, 'búsqueda vacía trae la pista');
      return cli({ action: 'tools', intent: 'build_order', reply: '', tool_requests: [{ tool: 'lookup_business', query: 'Little Caesars' }] });
    },
    (u) => {
      const r = u.resultados_herramientas[1].result;
      assert.equal(r.abierto_ahora, false);
      assert.deepEqual(r.menu, ['Pizza Classic Pepperoni', 'Crazy Bread'], 'la IA ve los nombres, no los precios');
      assert.ok(u.hora_local);
      return cli({ intent: 'build_order', reply: 'Little Caesars está cerrado ahora, abre a las 10 de la mañana. ¿Te busco otra opción?', show_place: true });
    });
  await texto(C, 'Comprame una pizza de little caesars');
  let ms = textos(await bandeja(C));
  assert.match(ms, /cerrado ahora/);
  assert.match(ms, /🔴 Cerrado ahora/);
  assert.match(ms, /Pizza Classic Pepperoni — RD\$350/);
  assert.match(ms, /Datos de internet/);
  assert.match(llm.webPedidos.at(-1), /Higüey/);
  // la segunda vez no se vuelve a buscar en internet (guardado unas horas)
  const antes = llm.webPedidos.length;
  guion('cliente',
    cli({ action: 'tools', intent: 'build_order', reply: '', tool_requests: [{ tool: 'lookup_business', query: 'little caesars' }] }),
    cli({ intent: 'build_order', reply: 'Sigue cerrado por ahora 🙏' }));
  await texto(C, 'y a qué hora abre?');
  assert.equal(llm.webPedidos.length, antes);
  await bandeja(C);

  // la IA insiste en buscar y buscar: el sistema la obliga a responder, y si promete "un segundo" se cambia por algo útil
  const otra = cli({ action: 'tools', intent: 'build_order', reply: 'Dame un segundo 👇', tool_requests: [{ tool: 'search_catalog', query: 'pizza' }] });
  guion('cliente', otra, otra, otra, otra, otra);
  await texto(C, 'Te acabo de decir Little Caesar la pizza de 350 pesos y un refresco tamaño familiar');
  ms = textos(await bandeja(C));
  assert.doesNotMatch(ms, /segundo/);
  assert.match(ms, /mandado/);
  webRespuesta = null;
});

t('12. no quedó guion sin usar ni errores de sistema', async () => {
  for (const [k, v] of Object.entries(cola)) assert.equal(v.length, 0, 'sobró guion de ' + k);
  const err = await db.pool.query(`select summary from incidents where kind = 'error_sistema'`);
  assert.deepEqual(err.rows, []);
});

t('29. tu conversación: "pizza de 350" no pregunta moneda (pesos); la referencia que la IA no anotó la guarda el sistema y sale el resumen', async () => {
  const C = '18097770029';
  guion('cliente', cli({ intent: 'build_order', reply: 'Claro, te anoto la pizza y el refresco. ¿Cómo vas a pagar?',
    cart_ops: [{ op: 'add', free_text: 'pizza de 350', qty: 1, evidence: 'quiero una pizza de 350 de little caesar' },
      { op: 'add', free_text: 'refresco tamaño familiar', qty: 1, evidence: 'un refresco tamaño familiar' }],
    order_fields: { category: 'mandados', pickup_text: 'Little Caesars', money_mentions: [{ kind: 'budget', evidence: 'pizza de 350' }] } }));
  await texto(C, 'Hola buenas, quiero una pizza de 350 de little caesar y un refresco tamaño familiar');
  let ms = textos(await bandeja(C));
  assert.doesNotMatch(ms, /pesos o en d[oó]lares/i, 'no se pregunta la moneda');
  let o = await pedidoDe(C);
  assert.equal(Number(o.product_amount_estimated_minor), 35000, 'el 350 se toma en pesos');
  guion('cliente', cli({ intent: 'build_order', reply: 'Perfecto, efectivo. Mándame tu pin 📍',
    order_fields: { payment_method: 'cash' } }));
  await texto(C, 'En efectivo');
  await bandeja(C);
  await llega(C, { tipo: 'location', lat: 18.6135, lng: -68.7040 });
  assert.match(textos(await bandeja(C)), /referencia/);
  guion('cliente', cli({ intent: 'build_order', reply: 'Entendido, le aviso al repartidor 🚗' }));   // la IA no anota la referencia
  await texto(C, 'Esperen afuera del auto aire miguel guilamo');
  ms = await bandeja(C);
  o = await pedidoDe(C);
  assert.equal(o.dropoff_reference, 'Esperen afuera del auto aire miguel guilamo');
  assert.equal(o.status, 'awaiting_customer_confirmation', 'salió el resumen para confirmar');
  assert.ok(botones(ms).some((b) => b.startsWith('ped:conf:')), textos(ms));
  assert.doesNotMatch(textos(ms), /aviso al repartidor/);
});

t('30. repartidor fuera de turno (o en pausa) pide como cliente; "disponible" lo vuelve a poner a trabajar', async () => {
  const CARLOS = '18095550003';
  const r0 = await riderPorWa(CARLOS);
  assert.equal(r0.status, 'off_shift');
  guion('cliente', cli({ intent: 'build_order', reply: '¡Claro! ¿De dónde la quieres?' }));
  await texto(CARLOS, 'Quiero una pizza y un refresco');
  let ms = textos(await bandeja(CARLOS));
  assert.match(ms, /De dónde/);
  assert.doesNotMatch(ms, /repartidores|Usa los botones/);
  assert.ok(llm.usados.at(-1) === 'cliente', 'lo atendió el agente de clientes');
  // Tocar "Terminé turno" estando fuera de turno no vuelve a pedir el cierre
  await boton(CARLOS, 'est:off_shift');
  assert.match(textos(await bandeja(CARLOS)), /Ya estás fuera de turno/);
  // "Disponible" escrito: vuelve al modo repartidor
  guion('repartidor', rep({ intent: 'status_available', intent_evidence: 'disponible' }));
  await texto(CARLOS, 'disponible');
  await bandeja(CARLOS);
  assert.equal(llm.usados.at(-1), 'repartidor');
  assert.equal((await riderPorWa(CARLOS)).status, 'available');
  // En turno, pide algo para él: la IA lo marca y desde ahí lo atiende el agente de clientes
  guion('repartidor', rep({ intent: 'personal_order', intent_evidence: 'quiero pedir una pizza para mí', reply: '' }));
  guion('cliente', cli({ intent: 'build_order', reply: 'Dale, ¿de dónde la quieres?' }));
  await texto(CARLOS, 'quiero pedir una pizza para mí');
  ms = textos(await bandeja(CARLOS));
  assert.match(ms, /de dónde/);
  assert.equal(llm.usados.at(-1), 'cliente');
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado' }));
  await texto(CARLOS, 'de Little Caesars');
  await bandeja(CARLOS);
  assert.equal(llm.usados.at(-1), 'cliente', 'sigue como cliente');
  // Un botón de repartidor lo devuelve al trabajo
  await boton(CARLOS, 'est:pause');
  await bandeja(CARLOS);
  guion('repartidor', rep({ intent: 'ambiguous_status', intent_evidence: 'ahorita veo', confidence: 0.5 }));
  await texto(CARLOS, 'ahorita veo');
  await bandeja(CARLOS);
  assert.equal(llm.usados.at(-1), 'repartidor');
});

t('31. fotos: la IA la mira antes; el bot solo envía las que entendió y nunca promete una que no hay', async () => {
  const C = '18297770031';
  ctx.fotos = crearFotosMemoria('https://fotos.test/');
  const JPG = Buffer.from([0xff, 0xd8, 0xff, 0xe0, 1, 2, 3]).toString('base64');
  const foto = (o) => ({ description: 'Un cuarto de pollo frito con tostones en un plato', matches: 'yes', shows_price: false, quality: 'good', inappropriate: false, ...o });
  await assert.rejects(guardarFoto(ctx, POLLO, Buffer.from('<svg/>').toString('base64')), /PHOTO_BAD_FORMAT/);

  // Otra cosa / con precio → revisar: el bot no la usa
  guion('foto', foto({ matches: 'no', shows_price: true, description: 'Una pizza' }));
  let i = await guardarFoto(ctx, POLLO, JPG);
  assert.equal(i.image_status, 'revisar');
  assert.equal(i.image_info.motivos.length, 2);
  const [antes] = ctx.fotos.archivos.keys();
  let r = await db.rpc('fn_search_catalog', { p_query: 'tostones' });
  assert.equal(r[0].has_image, false); assert.equal(r[0].image_shows, undefined);

  // La IA promete una foto que no se puede enviar: se le devuelve, y si insiste el sistema dice la verdad
  const promete = () => cli({ intent: 'browse', reply: 'Aquí tienes la foto 👇', show_photos: [POLLO] });
  guion('cliente', promete(), promete(), promete());   // 1.º sin buscar → el sistema busca por ella
  await texto(C, 'Mándame una foto del pollo con tostones');
  let ms = await bandeja(C);
  assert.equal(cola.cliente.length, 0);
  assert.ok(!ms.some((m) => m.imagen)); assert.match(textos(ms), /no tengo foto/);

  // La IA no estaba: queda pendiente y el barrido la mira después
  llm.json = ((orig) => async function (p) { if (p.agente === 'foto' && !cola.foto?.length) return { error: 'todos_los_modelos_fallaron', version: 'sim' }; return orig.call(this, p); })(llm.json);
  i = await guardarFoto(ctx, POLLO, JPG);
  assert.equal(i.image_status, 'pendiente');
  assert.ok(!ctx.fotos.archivos.has(antes) && ctx.fotos.archivos.size === 1, 'la foto vieja se borró');
  await assert.rejects(aprobarFoto(ctx, POLLO, 'owner:x'), /PHOTO_NOT_REVIEWED/);
  guion('foto', foto());
  assert.equal(await mirarPendientes(ctx), 0, 'todavía no toca');
  await db.pool.query(`update catalog_items set image_checked_at = now() - interval '11 min' where id = $1`, [POLLO]);
  assert.equal(await mirarPendientes(ctx), 1);
  assert.equal((await uno('select image_status s from catalog_items where id = $1', [POLLO])).s, 'lista');

  // Ahora sí: texto y luego la foto, con el precio real puesto por el sistema
  guion('cliente', cli({ action: 'tools', intent: 'browse', reply: '', tool_requests: [{ tool: 'search_catalog', query: 'tostones' }] }), (u) => {
    assert.match(u.resultados_herramientas[0].result[0].image_shows, /tostones/);
    return cli({ intent: 'browse', reply: 'Aquí tienes la foto 👇', show_photos: [POLLO] });
  });
  await texto(C, '¿tienes foto del pollo?');
  ms = await bandeja(C);
  assert.equal(ms.length, 2);
  assert.match(ms[1].imagen.url, /^https:\/\/fotos\.test\//); assert.match(ms[1].texto, /pollo con tostones\* — RD\$350/);

  for (const [x, si] of [['tienes foto?', 1], ['mándame la imagen del menú', 1], ['te mando la foto de la receta', 0], ['quiero un pollo', 0]]) assert.equal(pideFoto(x), !!si, x);
  for (const [x, si] of [['Te mando la foto del pollo', 1], ['De ese no tengo foto 🙏', 0], ['Si quieres te envío una foto', 0], ['Anotado', 0]]) assert.equal(prometeFoto(x), !!si, x);
  await quitarFoto(ctx, POLLO);
  assert.equal(ctx.fotos.archivos.size, 0);
});

t('32. menús en foto: varios por comercio, el bot los envía y toma el pedido sin precio (se sabe en caja)', async () => {
  const C = '18297770032', JPG = Buffer.from([0xff, 0xd8, 0xff, 0xe0, 9]).toString('base64');
  ctx.fotos = crearFotosMemoria('https://fotos.test/');
  const menu = (o) => ({ is_menu: true, title: 'Pizzas', summary: 'Pizzas en varios tamaños', quality: 'good', other_business: false, inappropriate: false,
    items: [{ section: 'Pizzas', name: 'Hawaiana', detail: 'mediana, familiar' }, { section: 'Pizzas', name: 'Cuatro quesos', detail: null }], ...o });
  guion('menu', menu(), menu({ title: 'Bebidas', items: [{ section: 'Bebidas', name: 'Batida de lechosa' }] }), menu({ is_menu: false, items: [] }));
  assert.equal((await agregarMenu(ctx, DON_BETO, JPG)).image_status, 'lista');
  const m2 = await agregarMenu(ctx, DON_BETO, JPG);
  assert.equal(m2.texto, 'Bebidas: Batida de lechosa');
  const m3 = await agregarMenu(ctx, DON_BETO, JPG);
  assert.equal(m3.image_status, 'revisar');

  // Pide el menú: la IA olvida show_menu y el sistema lo manda igual (solo los 2 listos)
  const buscar = (q) => cli({ action: 'tools', intent: 'browse', reply: '', tool_requests: [{ tool: 'search_catalog', query: q }] });
  guion('cliente', buscar('Don Beto'), (u) => {
    const r = u.resultados_herramientas[0].result;
    assert.equal(r.menus.length, 2); assert.match(r.menus[0].dice, /Hawaiana \(mediana, familiar\)/);
    return cli({ intent: 'browse', reply: 'Aquí tienes el menú 👇 ¿Qué te anoto?' });
  });
  await texto(C, 'Mándame el menú de Don Beto');
  let ms = await bandeja(C);
  assert.equal(ms.filter((m) => m.imagen).length, 2);
  assert.match(ms.at(-1).texto, /Bebidas \(2 de 2\)/);

  // Algo que no está en el menú se devuelve a la IA; lo que sí está se anota sin precio, junto a un producto con precio
  const pide = (x) => cli({ intent: 'build_order', reply: 'Anotado',
    cart_ops: [{ op: 'add', free_text: x, qty: 1, evidence: 'una hawaiana familiar' }, { op: 'add', catalog_item_id: POLLO, qty: 1, evidence: 'un pollo' }],
    order_fields: { category: 'comida', merchant_id: DON_BETO, dropoff_reference: 'casa azul', payment_method: 'cash' } });
  guion('cliente', buscar('tostones'), pide('Sushi'), (u) => { assert.match(u.nota_sistema, /no_esta_en_el_menu/); return pide('Pizza hawaiana familiar'); });
  await texto(C, 'quiero una hawaiana familiar y un pollo, casa azul, en efectivo');
  await bandeja(C);
  await llega(C, { tipo: 'location', lat: 18.6140, lng: -68.7490 });
  ms = await bandeja(C);
  const o = await pedidoDe(C);
  assert.equal(o.merchant_id, DON_BETO); assert.equal(o.kind, 'catalog');
  assert.equal(o.product_amount_estimated_minor, null, 'el precio no lo pone la IA');
  assert.equal(o.status, 'awaiting_customer_confirmation', textos(ms));
  assert.match(textos(ms), /Pizza hawaiana familiar/); assert.match(textos(ms), /lo que salga en caja/);
  await boton(C, 'ped:canc:' + o.id); await bandeja(C);

  // Un comercio sin menú: no lo promete
  const promete = cli({ intent: 'browse', reply: 'Aquí tienes el menú 👇' });
  guion('cliente', buscar('zzzz'), promete, promete);
  await texto('18297770033', 'mándame el menú de zzzz');
  assert.match(textos(await bandeja('18297770033')), /no tengo el menú/);
  assert.ok(!prometeMenu('No tengo el menú de ellos')); assert.ok(!prometeMenu('Si quieres te mando el menú'));

  assert.equal((await aprobarMenu(ctx, m3.id, 'owner:x')).image_status, 'lista');
  for (const m of await menusDe(ctx, DON_BETO)) await quitarMenu(ctx, m.id);
  assert.equal(ctx.fotos.archivos.size, 0);
});

t('33. despacho: nunca a quien hizo el pedido; primero repartidores y el dueño de último recurso', async () => {
  const JEFE = '18095559999', CARLOS = '18095550003', ZOE = '18297770034';
  await db.pool.query(`update riders set status = 'paused' where wa_id <> $1`, [JEFE]);
  await db.pool.query(`update admin_users set alert_wa_id = $1 where role = 'owner'`, [JEFE]);
  await db.pool.query(`insert into riders(wa_id, full_name) values ($1, 'Dueño') on conflict do nothing`, [JEFE]);
  await db.pool.query(`update orders set status = 'cancelled' where status in ('no_rider', 'assigned', 'at_pickup', 'picked_up', 'at_dropoff')`);   // lo que dejaron abiertas las pruebas anteriores
  const limpiar = () => db.pool.query('delete from sim_outbox');
  const ofertas = async (o) => (await db.pool.query(`select r.wa_id, d.wave, d.status, d.id from dispatch_offers d join riders r on r.id = d.rider_id where d.order_id = $1 order by d.sent_at`, [o.id])).rows;
  const vencer = async (o) => { await db.pool.query(`update dispatch_offers set expires_at = now() - interval '1 second' where order_id = $1 and status = 'sent'`, [o.id]); await alTemporizador(ctx, o.id); };
  const confirmar = async (wa) => { await pedirPollo(wa); const o = await pedidoDe(wa); await limpiar(); await boton(wa, 'ped:conf:' + o.id); return o; };

  // ANA está de cliente y figura disponible, igual que Beto: solo Beto recibe la oferta, y el dueño (fuera de turno) todavía no
  await db.pool.query(`update conversations set state = state || '{"rol_forzado":"customer"}', role = 'customer' where wa_id = $1`, [ANA]);
  await db.pool.query(`update riders set status = 'available' where wa_id = any($1)`, [[ANA, BETO]]);
  let o = await confirmar(ANA);
  assert.deepEqual((await ofertas(o)).map((x) => x.wa_id), [BETO]);
  // Beto no responde → le toca al dueño, y solo a él
  await vencer(o);
  let of = await ofertas(o);
  assert.deepEqual(of.map((x) => x.wa_id), [BETO, JEFE]);
  assert.match(textos(await bandeja(JEFE)), /Ningún repartidor lo ha tomado/);
  // Aunque alguien le hiciera llegar una oferta de su propio pedido, no puede tomarla
  const propia = await uno(`insert into dispatch_offers(order_id, rider_id, wave, round, expires_at) select $1, id, 9, 9, now() + interval '1 minute' from riders where wa_id = $2 returning id`, [o.id, ANA]);
  assert.equal((await uno('select fn_claim_offer($1, $2) r', [propia.id, ANA])).r.result, 'own_order');
  // El dueño acepta estando fuera de turno
  await boton(JEFE, 'of:si:' + of[1].id);
  assert.equal((await pedidoDe(ANA)).status, 'assigned');
  const jefe = await riderPorWa(JEFE);
  assert.equal(jefe.status, 'busy');
  assert.equal((await pedidoDe(ANA)).rider_id, jefe.id);
  assert.ok((await pedidoDe(ANA)).shift_id, 'el pedido queda en un turno');

  // Sin nadie más: el dueño ocupado no recibe otro y a quien pidió no se le pregunta si puede llevarlo
  await db.pool.query(`update riders set status = 'paused' where wa_id = $1`, [BETO]);
  await db.pool.query(`update orders set status = 'cancelled' where id = $1`, [o.id]);
  await db.pool.query(`update riders set status = 'paused' where wa_id = $1`, [JEFE]);
  o = await confirmar(ANA);
  assert.equal((await pedidoDe(ANA)).status, 'no_rider');
  assert.deepEqual(await ofertas(o), []);
  assert.doesNotMatch(textos(await bandeja(ANA)), /Puedes tomar un pedido/);
  assert.match(textos(await bandeja(BETO)), /Puedes tomar un pedido/);
  await db.pool.query(`update orders set status = 'cancelled' where id = $1`, [o.id]);
  await db.pool.query(`update riders set status = 'off_shift' where wa_id = $1`, [JEFE]);
});

t('34. cambiar algo después del resumen: sale el resumen nuevo, no queda parado', async () => {
  const C = '18297770035';
  await pedirPollo(C);
  await bandeja(C);
  guion('cliente', cli({ intent: 'modify_order', reply: '¡Perfecto! Te preparo el resumen actualizado para que lo confirmes.', order_fields: { dropoff_reference: 'casa azul' } }));
  await texto(C, 'mejor ponle casa azul');
  const ms = await bandeja(C);
  assert.match(textos(ms), /Resumen de tu pedido[\s\S]*casa azul/);
  assert.equal((await pedidoDe(C)).status, 'awaiting_customer_confirmation');
});

t('35. "una pizza de tres y medio" es UNA pizza de 350 pesos aunque la IA ponga 3.5', async () => {
  const C = '18297770036';
  const T = 'quiero una pizza de tres y medio de Little Caesars';
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado',
    cart_ops: [{ op: 'add', free_text: 'pizza', qty: 3.5, evidence: 'una pizza de tres y medio' }],
    order_fields: { category: 'mandados', pickup_text: 'Little Caesars' } }));
  await texto(C, T);
  await bandeja(C);
  let o = await pedidoDe(C);
  const it = await uno('select qty from order_items where order_id = $1', [o.id]);
  assert.equal(Number(it.qty), 1);
  assert.equal(Number(o.product_amount_estimated_minor), 35000);
  // Dos precios en un mensaje: no se queda con el último, se sabe en caja
  guion('cliente', cli({ intent: 'modify_order', reply: 'Anotado', order_fields: { money_mentions: [{ kind: 'budget', evidence: 'dos y medio' }, { kind: 'budget', evidence: 'uno y medio' }] } }));
  await texto(C, 'mejor un pollo de dos y medio y un jugo de uno y medio');
  o = await pedidoDe(C);
  assert.equal(o.product_amount_estimated_minor, null);
  await bandeja(C);
});

t('provincias: con dos abiertas, el bot pregunta/usa la del cliente, cobra su precio y ofrece solo a sus repartidores', async () => {
  const zona = { nombre: 'La Romana', centro: { lat: 18.42332, lng: -68.96635 }, radio_km: 8, dentro: ['La Romana'], fuera: [] };
  const id = await db.rpc('fn_create_area', { p_actor: OWNER, p_name: 'La Romana', p_zona: zona });
  await db.rpc('fn_set_delivery_tariff', { p_actor: OWNER, p_category: null, p_currency: 'DOP', p_base: 77500, p_included_km: 15, p_per_km: 0, p_min: 0, p_max_km: 15, p_road_factor: 1.35, p_round_to: 2500, p_area: id });
  await db.rpc('fn_update_area', { p_actor: OWNER, p_id: id, p_accion: 'abrir' });
  const [m] = await db.insert('merchants', { name: 'Pica Pollo Romano', category_id: 'comida', lat: 18.424, lng: -68.966, area_id: id });
  const [it] = await db.insert('catalog_items', { merchant_id: m.id, name: 'Pollo romano', price_minor: 30000 });
  const [r] = await db.insert('riders', { wa_id: '18095557701', full_name: 'Rosa', status: 'available', area_id: id });
  const wa = '18097778801';
  guion('cliente',
    (u) => { assert.equal(u.zona, null, 'no se sabe dónde está'); assert.equal(u.otras_zonas.length, 2);
      return cli({ action: 'tools', intent: 'browse', reply: '', area: 'La Romana', tool_requests: [{ tool: 'search_catalog', query: 'pollo' }] }); },
    (u) => { assert.equal(u.zona.area, 'La Romana'); assert.deepEqual(u.resultados_herramientas[0].result.map((x) => x.id), [it.id], 'solo lo de su provincia');
      return cli({ intent: 'build_order', reply: 'Anotado, mándame tu ubicación', cart_ops: [{ op: 'add', catalog_item_id: it.id, qty: 1, evidence: 'un pollo' }],
        order_fields: { category: 'comida', merchant_id: m.id, dropoff_reference: 'frente al parque', payment_method: 'cash' } }); });
  await texto(wa, 'Estoy en La Romana, quiero un pollo, frente al parque, pago en efectivo');
  assert.equal((await pedidoDe(wa)).area_id, id);
  await llega(wa, { tipo: 'location', lat: 18.6140, lng: -68.7490 });
  assert.match(textos(await bandeja(wa)), /fuera de nuestra zona de reparto \(\*La Romana\*\)/, 'comercio en una provincia y entrega en otra');
  await llega(wa, { tipo: 'location', lat: 18.43, lng: -68.97 });
  const o = await pedidoDe(wa);
  assert.equal(o.status, 'awaiting_customer_confirmation');
  assert.equal(Number(o.delivery_fee_minor), 77500, 'precio de su provincia');
  await boton(wa, `ped:conf:${o.id}`);
  assert.deepEqual((await db.select('dispatch_offers', { where: { order_id: o.id } })).map((x) => x.rider_id), [r.id]);
  await db.rpc('fn_update_area', { p_actor: OWNER, p_id: id, p_accion: 'cerrar' });
});
