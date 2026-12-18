// Punta a punta: Postgres real (local), IA simulada por guion, canal del simulador.
// Requiere el Postgres de pruebas (PGHOST/PGPORT). Si no hay, la prueba se salta.
import test from 'node:test';
import assert from 'node:assert/strict';
import { prepararDb } from '../dev/preparar-db.mjs';
import { crearDbPg } from '../dev/pg-db.mjs';
import { crearCanalSim } from '../src/canal/sim.js';
import { procesarEntrada } from '../src/orquestador.js';
import { alTemporizador } from '../src/despacho.js';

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
test.before(async () => {
  try { await prepararDb('despacho_e2e'); } catch (e) { disponible = false; console.log('sin Postgres local, se salta:', e.message); return; }
  db = crearDbPg({ ...(await import('../dev/preparar-db.mjs')).configPg('despacho_e2e') });
  ctx = { db, llm, canal: crearCanalSim(db), programar: async (orderId, ms) => { timers.push({ orderId, ms }); } };
});
test.after(async () => { if (db) await db.cerrar(); });
const t = (nombre, fn) => test(nombre, async (tt) => { if (!disponible) return tt.skip('sin Postgres'); await fn(); });

// Un cliente pide 2 pollos de Don Beto, manda su pin (Naco, 6.4 km) y paga con US$20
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
  await llega(wa, { tipo: 'location', lat: 18.4740, lng: -69.9290 });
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
  assert.equal(Number(o.delivery_fee_minor), 25000, 'tarifa por distancia Colonial→Naco');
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

t('12. no quedó guion sin usar ni errores de sistema', async () => {
  for (const [k, v] of Object.entries(cola)) assert.equal(v.length, 0, 'sobró guion de ' + k);
  const err = await db.pool.query(`select summary from incidents where kind = 'error_sistema'`);
  assert.deepEqual(err.rows, []);
});
