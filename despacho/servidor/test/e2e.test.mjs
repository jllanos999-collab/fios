// Punta a punta: Postgres real (local), IA simulada por guion, canal de pruebas.
// Requiere el Postgres de pruebas (PGHOST/PGPORT). Si no hay, la prueba se salta.
import test from 'node:test';
import assert from 'node:assert/strict';
import { prepararDb } from '../dev/preparar-db.mjs';
import { crearDbPg } from '../dev/pg-db.mjs';
import { crearCanalSim } from '../dev/canal-prueba.mjs';
import { pasaElTiempo } from '../dev/pasa-el-tiempo.mjs';
import { procesarEntrada, procesarLote } from '../src/orquestador.js';
import { iniciarDespacho, TAREAS } from '../src/despacho.js';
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
const cola = {}, IA_CAIDA = Symbol('ningún modelo respondió'), fallas = [];   // fallas: lo que un guion no esperaba (el sistema atrapa el error; la prueba no)
const llm = {
  usados: [],
  async json({ agente, user }) {
    const sig = (cola[agente] ?? []).shift();
    try {
      if (!sig) throw new Error(`guion vacío para ${agente}; entrada: ${String(user).slice(0, 300)}`);
      this.usados.push(agente);
      if (sig === IA_CAIDA) return { error: 'sin_cupo', intentos: [], ms: 1 };
      return { salida: typeof sig === 'function' ? sig(JSON.parse(user)) : sig, modelo: 'simulado', version: 'sim', ms: 1 };
    } catch (e) { fallas.push(e); throw e; }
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
// Cada lectura, escritura, mensaje o consulta a la IA es una llamada externa: el plan gratis de Cloudflare permite 50 por mensaje
let llamadas = 0, inicio = 0;
const pesados = [];
const contar = (o) => new Proxy(o, { get: (x, k) => (typeof x[k] === 'function' && k !== 'cerrar' ? (...a) => { llamadas++; return x[k](...a); } : x[k]) });
async function contando(ms, trabajo) {
  inicio = llamadas;
  const r = await trabajo();
  pesados.push({ n: llamadas - inicio, que: ms.map((m) => m.texto ?? m.boton_id ?? m.tipo).join(' + ') });
  await temporizadores('avisar');   // este corre enseguida
  return r;
}
// Lo que hace el temporizador de cada pedido, cada tarea aparte y con su propio cupo
const tarea = (nombre, orderId) => contando([{ texto: 'temporizador: ' + nombre }], () => TAREAS[nombre](ctx, orderId));
const alTemporizador = (_, orderId) => tarea('oleada', orderId);
async function temporizadores(nombre) {
  const l = timers.filter((x) => x.tarea === nombre);
  for (const x of l) timers.splice(timers.indexOf(x), 1);
  for (const x of l) await tarea(nombre, x.orderId);
  return l.length;
}
const mensaje = (wa_id, m) => ({ canal: 'sim', id_externo: 'e2e-' + ++n, wa_id, tipo: 'text', ...m });
const llega = (wa_id, m) => contando([m], () => procesarEntrada(ctx, mensaje(wa_id, m)));
const juntos = (wa_id, ...ms) => contando(ms, () => procesarLote(ctx, ms.map((m) => mensaje(wa_id, m))));   // escritos uno detrás del otro
// Como si lo último que se le preguntó a los repartidores hubiera sido hace rato (las pruebas corren en segundos)
const pasaRato = () => db.pool.query(`update messages set created_at = created_at - interval '10 min' where body = '¿Puedes tomar un pedido ahora?'`);
const pasan = (wa, horas) => pasaElTiempo(db.pool, wa, horas);
const repaso = () => contando([{ texto: 'repaso de cada minuto' }], () => barrido(ctx));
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
const estadoDe = async (id) => (await uno('select status from orders where id = $1', [id])).status;
const memoria = async (wa) => (await uno('select state from conversations where wa_id = $1', [wa])).state;
const riderPorWa = (wa) => uno('select * from riders where wa_id = $1', [wa]);

let disponible = true;
let mercado = 64.5;   // precio de mercado simulado: 64.50 − 5 = 59.50, la tasa de la semilla
test.before(async () => {
  try { await prepararDb('despacho_e2e'); } catch (e) { disponible = false; console.log('sin Postgres local, se salta:', e.message); return; }
  db = contar(crearDbPg({ ...(await import('../dev/preparar-db.mjs')).configPg('despacho_e2e') }));
  ctx = { db, llm: contar(llm), canal: crearCanalSim(db), usadas: () => llamadas - inicio, programar: async (orderId, ms, tarea) => { timers.push({ orderId, ms, tarea }); }, precioMercado: async () => mercado };
});
test.after(async () => { if (db) await db.cerrar(); });
const t = (nombre, fn) => test(nombre, async (tt) => {
  if (!disponible) return tt.skip('sin Postgres');
  try { await fn(); } catch (e) { fallas.push(e); }
  const sobro = Object.entries(cola).flatMap(([k, v]) => v.splice(0).map(() => k));   // que no se le cuele a la siguiente
  if (fallas.length) throw fallas.splice(0)[0];
  assert.deepEqual(sobro, [], 'sobró guion');
});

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

t('9. anti-alucinación: un código que ninguna herramienta devolvió no se anota; la IA lo corrige con datos reales, y si no sabe el cliente solo repite (a la segunda, una persona)', async () => {
  const pedidos = async (wa) => (await uno('select count(*)::int c from orders o join customers c on c.id = o.customer_id where c.wa_id = $1', [wa])).c;
  const alarmas = async (wa) => (await uno(`select count(*)::int c from incidents where summary like $1`, ['%' + wa + '%'])).c;
  // a) puso códigos sin haber buscado (aunque existan en la base) → el sistema busca y ella los corrige
  const C3 = '18097770003', CHICHARRON = '00000000-0000-0000-0000-00000000ab02';
  const mal = cli({ intent: 'build_order', reply: 'Anotado', cart_ops: [{ op: 'add', catalog_item_id: CHICHARRON, qty: 1, evidence: 'un chicharrón' }], order_fields: { category: 'comida', merchant_id: DON_BETO } });
  guion('cliente', mal, (u) => {
    assert.match(u.nota_sistema, /rechazada.*comercio_no_visto.*item_no_devuelto/);
    assert.equal(u.tu_salida_anterior.cart_ops[0].evidence, 'un chicharrón');
    const r = u.resultados_herramientas.at(-1);
    assert.equal(r.args.por, 'sistema');
    return { ...mal, cart_ops: [{ op: 'add', catalog_item_id: r.result.items.find((i) => /chicharr/i.test(i.name)).id, qty: 1, evidence: 'un chicharrón' }] };
  });
  await texto(C3, 'mándame un chicharrón');
  const o = await pedidoDe(C3);
  assert.equal(o.merchant_id, DON_BETO);
  assert.equal(Number((await uno('select unit_price_minor p from order_items where order_id = $1', [o.id])).p), 45000, 'el precio es el del catálogo');
  assert.equal(await alarmas(C3), 0);
  // b) insiste en un código que no existe: no se anota nada ni se dice que quedó anotado; la 2.ª vez seguida lo atiende una persona
  const C9 = '18097770009', no = cli({ intent: 'build_order', reply: 'Anotado', cart_ops: [{ op: 'add', catalog_item_id: '00000000-0000-0000-0000-0000000fffff', qty: 1, evidence: 'un pescado' }], order_fields: { category: 'comida' } });
  await bandeja(C9);
  guion('cliente', no, no, no);
  await texto(C9, 'mándame un pescado');
  assert.match(textos(await bandeja(C9)), /no te entendí bien 🙏 ¿Me lo escribes otra vez\?/);
  assert.deepEqual([await pedidos(C9), await alarmas(C9), await modoDe(C9)], [0, 0, 'bot']);
  guion('cliente', no, no, no);
  await texto(C9, 'que me mandes un pescado');
  assert.match(textos(await bandeja(C9)), /persona del equipo/);
  assert.deepEqual([await pedidos(C9), await alarmas(C9), await modoDe(C9)], [0, 1, 'human']);
  assert.match((await uno(`select context from incidents where summary like $1`, ['%' + C9 + '%'])).context.motivo, /no entendió dos mensajes seguidos.*item_no_devuelto/);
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
  assert.match(textos(await bandeja(C4)), /Todavía no hay un repartidor libre para tu pedido P-/);

  timers.length = 0;
  await boton(P, 'est:available');                       // P vuelve a estar libre → ronda 2
  assert.equal(await temporizadores('reofrecer'), 1);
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
    await repaso();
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
      await repaso();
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

t('22. mensaje que llega con horas de atraso (reintento de WhatsApp): se guarda con su hora, pero no se contesta', async () => {
  const C = '18097770022', escrito = new Date(Date.now() - 5 * 3600e3);
  await llega(C, { texto: 'Hola', enviado_at: escrito.toISOString() });
  assert.equal((await bandeja(C)).length, 0);
  const ev = await uno(`select processed_at, error from webhook_events where external_id = $1`, ['e2e-' + n]);
  assert.ok(ev.processed_at);
  assert.match(ev.error, /^atrasado/);
  assert.deepEqual((await uno(`select m.created_at from messages m join conversations c on c.id = m.conversation_id where c.wa_id = $1 and m.body = 'Hola'`, [C])).created_at, escrito);
  guion('cliente', (u) => { assert.equal(u.mensajes.length, 1, 'lo de hace horas no es de esta conversación'); return cli({ intent: 'greeting', reply: '¡Hola! ¿Qué te gustaría pedir?' }); });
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

  // c) lo que dejó a medias hace más de 3 h no se usa para lo nuevo
  guion('cliente', cli({ intent: 'build_order', reply: '¡Claro! ¿De dónde lo retiramos?', order_fields: { category: 'paqueteria' } }));
  await texto(C, 'necesito llevar un paquete');
  const d3 = await borradorDe();
  await pasan(C, 4);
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
  const pago = (reply) => cli({ intent: 'build_order', reply,
    cart_ops: [{ op: 'add', free_text: 'dulce de leche', qty: 1, evidence: 'traeme 150 pesos de dulce de leche' }],
    order_fields: { payment_method: 'cash', payment_currency: 'DOP', money_mentions: [{ kind: 'budget', evidence: '150 pesos de dulce de leche' }] } });
  guion('cliente', pago('¿Cómo pagas?'), (u) => { assert.match(u.nota_sistema, /ya lo dio: paga en efectivo/); return pago('Listo, en efectivo. Mándame tu ubicación 📍'); });
  await texto(C, 'Efectivos mi rey');
  assert.doesNotMatch(textos(await bandeja(C)), /Cómo pagas/, 'lo que ya dijo no se le vuelve a preguntar');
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
  guion('cliente', (u) => {
    assert.equal(u.ubicacion_recibida, true, 'la IA sabe que ya llegó el pin');
    return cli({ intent: 'build_order', reply: 'Claro, te la compramos 🛵 ¿Alguna referencia para encontrarte?',
      cart_ops: [{ op: 'add', free_text: 'pizza de 350', qty: 1, evidence: 'una pizza de little ceasers, la de 350' }],
      order_fields: { category: 'mandados', pickup_text: 'Little Caesars' } });
  });
  const r = await juntos(C, { texto: 'Weo, comprame una pizza de little ceasers, la de 350 y un refresco familiar' }, { tipo: 'location', lat: 18.6135, lng: -68.7040 });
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

t('12. no quedaron errores de sistema', async () => {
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
  // (antes pidió "una pizza y un refresco" y no quedó anotado: el sistema se lo recuerda a la IA)
  guion('cliente', cli({ intent: 'build_order', reply: 'Dale, ¿de dónde la quieres?' }), (u) => {
    assert.match(u.nota_sistema, /mensaje anterior \("Quiero una pizza y un refresco"\)/);
    return cli({ intent: 'build_order', reply: 'Dale, ¿de dónde la quieres?', order_fields: { category: 'mandados' },
      cart_ops: [{ op: 'add', qty: 1, free_text: 'pizza', evidence: 'una pizza para mí' }, { op: 'add', qty: 1, free_text: 'refresco', evidence: 'un refresco' }] });
  });
  await texto(CARLOS, 'quiero pedir una pizza para mí');
  ms = textos(await bandeja(CARLOS));
  assert.match(ms, /de dónde/);
  assert.equal(llm.usados.at(-1), 'cliente');
  assert.deepEqual((await db.pool.query('select description, qty::int from order_items where order_id = $1 order by description', [(await pedidoDe(CARLOS)).id])).rows,
    [{ description: 'pizza', qty: 1 }, { description: 'refresco', qty: 1 }], 'quedó anotado también lo del mensaje anterior');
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
  await pasaRato();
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

// ---------------------------------------------------------------- el bot no se rinde por errores propios
const modoDe = async (wa) => (await uno('select mode from conversations where wa_id = $1', [wa])).mode;

t('36. "una compra… en la sirena, una barra de salami": lo dijo todo → no se pasa a una persona; con el pin sale el resumen', async () => {
  const C = '18297770037';
  guion('cliente', cli({ intent: 'greeting', reply: '¡Buenas! Chamaquito Express a la orden 🛵 ¿Qué te llevamos hoy?', cart_ops: [] }));
  await texto(C, 'Hola');
  guion('cliente', cli({ intent: 'build_order', reply: '¡Claro! Para hacer tu súper o compra, dime:\n1️⃣ ¿En qué supermercado o colmado lo compramos?', cart_ops: [], order_fields: { category: 'supermercado' } }));
  await texto(C, 'Una compra');
  await bandeja(C);
  // Lo que contestó la IA de verdad: entendió todo, pero puso el NOMBRE del negocio donde va su código
  guion('cliente', cli({ intent: 'build_order', reply: '¡Claro! Anotada la barra de salami de La Sirena y que pagas en efectivo. Mándame tu ubicación de WhatsApp 📍 y te tengo todo listo.',
    missing: ['dropoff_location'], cart_ops: [{ op: 'add', qty: 1, evidence: 'quiero una barra de salami', free_text: 'barra de salami' }],
    order_fields: { category: 'supermercado', merchant_id: 'La Sirena', payment_method: 'cash', payment_currency: 'DOP', dropoff_reference: 'al lado de la casa verde' } }));
  await texto(C, 'En la sirena, quiero una barra de salami te mando la ubicación ahora, es al lado de la casa verde, pago en efectivo');
  let ms = await bandeja(C);
  assert.doesNotMatch(textos(ms), /persona del equipo/);
  assert.match(textos(ms), /Anotada la barra de salami/);
  assert.equal(await modoDe(C), 'bot');
  await llega(C, { tipo: 'location', ...CENTRO });
  ms = await bandeja(C);
  const o = await pedidoDe(C);
  assert.equal(o.status, 'awaiting_customer_confirmation', textos(ms));
  assert.equal(o.category_id, 'mandados'); assert.equal(o.pickup_text, 'La Sirena'); assert.equal(o.merchant_id, null);
  assert.equal(o.payment_plan.method, 'cash');
  assert.match(textos(ms), /La Sirena\n• 1 × barra de salami[\s\S]*al lado de la casa verde/, 'el resumen dice dónde se compra');
  assert.ok(botones(ms).some((b) => b.startsWith('ped:conf:')));
});

const itemsDe = async (wa) => (await db.pool.query(`select i.description d, i.qty::float n, i.unit_price_minor::int p from order_items i where i.order_id = $1 order by i.created_at, i.description`,
  [(await pedidoDe(wa)).id])).rows.map((x) => `${x.n} ${x.d}${x.p != null ? ' ' + x.p / 100 : ''}`);
const alarmasDe = async (wa) => (await uno(`select count(*)::int c from incidents where summary like $1`, ['%' + wa + '%'])).c;
const libre = (free_text, evidence, mas = {}) => ({ op: 'add', qty: 1, free_text, evidence, ...mas });

t('37. negocio REGISTRADO dicho por su nombre (y mal escrito): el pedido es de ese comercio, no un mandado', async () => {
  const C = '18297770038';
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado el arroz del Súper La Esquina. Mándame tu ubicación 📍', cart_ops: [libre('funda de arroz', 'una funda de arroz')],
    order_fields: { category: 'supermercado', merchant_id: 'Super La Esquina', payment_method: 'cash' } }));
  await texto(C, 'kiero una funda de arro del super la eskina, pago en efectivo');
  const o = await pedidoDe(C);
  assert.deepEqual([o.merchant_id, o.category_id, o.kind, o.pickup_text], ['00000000-0000-0000-0000-00000000aa03', 'supermercado', 'shopping', null]);
  assert.deepEqual(await itemsDe(C), ['1 funda de arroz']);
  assert.match(textos(await bandeja(C)), /Anotado el arroz/);
  // En pickup_text pasa lo mismo: el sistema reconoce que está registrado
  const C2 = '18297770039';
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado', cart_ops: [libre('leche', 'una leche')], order_fields: { category: 'mandados', pickup_text: 'súper la esquina' } }));
  await texto(C2, 'cómprame una leche en el súper la esquina');
  assert.deepEqual([(await pedidoDe(C2)).merchant_id, (await pedidoDe(C2)).pickup_text], ['00000000-0000-0000-0000-00000000aa03', null]);
  // Un negocio que el cliente nunca nombró no se anota
  const C3 = '18297770040';
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado de La Sirena', cart_ops: [libre('salami', 'un salami')], order_fields: { category: 'supermercado', merchant_id: 'La Sirena' } }),
    (u) => { assert.match(u.nota_sistema, /negocio_no_dicho.*"La Sirena"/); return cli({ intent: 'build_order', reply: 'Anotado el salami', cart_ops: [libre('salami', 'un salami')], order_fields: { category: 'mandados' } }); });
  await texto(C3, 'mándame un salami');
  assert.equal((await pedidoDe(C3)).pickup_text, null);
  assert.deepEqual(await itemsDe(C3), ['1 salami']);
  assert.doesNotMatch(textos(await bandeja(C3)), /Sirena/);
  assert.equal(await alarmasDe(C) + await alarmasDe(C2) + await alarmasDe(C3), 0);
});

t('38. "Quiero una pizza" (la IA no lo anotó) → "De Little Caesars": queda anotada una sola pizza y no se vuelve a preguntar qué quiere', async () => {
  const C = '18297770041';
  guion('cliente', cli({ intent: 'build_order', reply: '¡Claro! ¿De qué negocio la quieres?', order_fields: { category: 'comida' } }));
  await texto(C, 'Quiero una pizza');
  assert.equal(await pedidoDe(C), undefined, 'nada que guardar todavía');
  const conPizza = (reply, mas = {}) => cli({ intent: 'build_order', reply, cart_ops: [libre('pizza', 'Quiero una pizza')], order_fields: { category: 'mandados', pickup_text: 'Little Caesars', ...mas } });
  guion('cliente', conPizza('Anotada la pizza de Little Caesars. ¿Cómo pagas y dónde estás?'));
  await texto(C, 'De Little Caesars');
  assert.deepEqual(await itemsDe(C), ['1 pizza']);
  assert.equal((await pedidoDe(C)).pickup_text, 'Little Caesars');
  // La vuelve a repetir al contestar cómo paga: no se duplica
  guion('cliente', conPizza('Pagas en efectivo. Mándame tu ubicación 📍', { payment_method: 'cash', dropoff_reference: 'casa azul' }));
  await texto(C, 'En efectivo, es la casa azul');
  assert.deepEqual(await itemsDe(C), ['1 pizza']);
  await bandeja(C);
  await llega(C, { tipo: 'location', ...CENTRO });
  const ms = await bandeja(C);
  assert.match(textos(ms), /Lo compramos en: Little Caesars\n• 1 × pizza/);
  assert.ok(botones(ms).some((b) => b.startsWith('ped:conf:')));
});

t('39. anotó algo sin negocio y después dice uno del catálogo: el pedido pasa a ese comercio, con su producto y su precio (sin duplicar)', async () => {
  const C = '18297770042', CHICHARRON = '00000000-0000-0000-0000-00000000ab02';
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado. ¿De qué negocio?', cart_ops: [libre('chicharrón', 'un chicharrón')], order_fields: { category: 'mandados' } }));
  await texto(C, 'Quiero un chicharrón');
  assert.equal((await pedidoDe(C)).kind, 'errand');
  guion('cliente', cli({ action: 'tools', intent: 'build_order', reply: '', tool_requests: [{ tool: 'search_catalog', query: 'chicharron', merchant_id: 'Pollos Don Beto' }] }),
    (u) => {
      const r = u.resultados_herramientas[0].result;
      assert.ok(r.some((i) => i.id === CHICHARRON), 'buscar con el nombre del negocio en vez del código también sirve');
      return cli({ intent: 'build_order', reply: 'Anotado de Don Beto', cart_ops: [{ op: 'add', catalog_item_id: CHICHARRON, qty: 1, evidence: 'Quiero un chicharrón' }], order_fields: { merchant_id: DON_BETO, category: 'comida' } });
    });
  await texto(C, 'de don beto');
  const o = await pedidoDe(C);
  assert.deepEqual([o.merchant_id, o.kind, o.category_id], [DON_BETO, 'catalog', 'comida']);
  assert.deepEqual(await itemsDe(C), ['1 Chicharrón de pollo 450']);
  assert.equal(Number(o.product_amount_estimated_minor), 45000);
  // Se arrepiente y quiere otra cosa de un sitio que no está registrado: el pedido se vacía y pasa a mandado
  guion('cliente', cli({ intent: 'modify_order', reply: 'Listo, te compro el salami en La Sirena', cart_ops: [libre('salami', 'un salami'), { op: 'clear', evidence: 'mejor no' }],
    order_fields: { category: 'mandados', pickup_text: 'La Sirena' } }));
  await texto(C, 'mejor no, cómprame un salami en la sirena');
  const o2 = await pedidoDe(C);
  assert.equal(o2.id, o.id);
  assert.deepEqual([o2.merchant_id, o2.kind, o2.category_id, o2.pickup_text, o2.product_amount_estimated_minor], [null, 'errand', 'mandados', 'La Sirena', null]);
  assert.deepEqual(await itemsDe(C), ['1 salami']);
});

t('40. un pedido es de un solo comercio: lo de otro negocio no se mezcla ni se pierde callado; un mandado sí puede tener dos paradas', async () => {
  const C = '18297770043';
  await pedirPollo(C); await bandeja(C);
  const antes = await itemsDe(C), mezcla = () => cli({ intent: 'modify_order', reply: 'Anotado el salami', cart_ops: [libre('salami', 'un salami')], order_fields: { category: 'mandados', pickup_text: 'La Sirena' } });
  guion('cliente', mezcla(), (u) => {
    assert.match(u.nota_sistema, /dos_negocios: el pedido en curso es de Pollos Don Beto/);
    return cli({ intent: 'modify_order', reply: 'El salami de La Sirena te lo llevamos en un pedido aparte, apenas confirmes este 👍' });
  });
  await texto(C, 'y mándame un salami de la sirena');
  assert.match(textos(await bandeja(C)), /pedido aparte/);
  assert.deepEqual(await itemsDe(C), antes);
  assert.equal((await pedidoDe(C)).merchant_id, DON_BETO);
  // Si la IA no lo arregla, lo dice el sistema (nunca "anotado" sin anotarlo)
  guion('cliente', mezcla(), mezcla(), mezcla());
  await texto(C, 'y un salami de la sirena');
  assert.match(textos(await bandeja(C)), /ya es de \*Pollos Don Beto\*.*pedido aparte/);
  assert.deepEqual([await itemsDe(C), await modoDe(C), await alarmasDe(C)], [antes, 'bot', 0]);
  // Mandado con dos paradas: el repartidor ve los dos lugares
  const C2 = '18297770044';
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado', cart_ops: [libre('barra de salami', 'una barra de salami')], order_fields: { category: 'mandados', pickup_text: 'La Sirena' } }));
  await texto(C2, 'una barra de salami de la sirena');
  const dos = (pickup_text, free_text) => cli({ intent: 'modify_order', reply: 'Anotado también', cart_ops: [libre(free_text, 'un pica pollo')], order_fields: { category: 'mandados', pickup_text } });
  guion('cliente', dos('Yulissa', 'pica pollo'), (u) => { assert.match(u.nota_sistema, /dos_lugares/); return dos('La Sirena y Yulissa', 'pica pollo de Yulissa'); });
  await texto(C2, 'y un pica pollo de yulissa');
  assert.equal((await pedidoDe(C2)).pickup_text, 'La Sirena y Yulissa');
  assert.deepEqual(await itemsDe(C2), ['1 barra de salami', '1 pica pollo de Yulissa']);
  // Cambiar y quitar nombrando el producto a medias
  guion('cliente', cli({ intent: 'modify_order', reply: 'Son dos', cart_ops: [{ op: 'set_qty', qty: 2, free_text: 'salami', evidence: 'dos salamis' }, { op: 'remove', free_text: 'pica pollo', evidence: 'quita el pica pollo' }] }));
  await texto(C2, 'que sean dos salamis y quita el pica pollo');
  assert.deepEqual(await itemsDe(C2), ['2 barra de salami']);
});

t('41. la IA quiere pasar el chat a una persona sin motivo → lo resuelve ella; si el cliente lo pide o insiste, sí pasa; y si se cae a mitad, vale lo que ya tenía', async () => {
  const C = '18297770045';
  const rinde = (need_human_reason) => cli({ action: 'escalate', intent: 'build_order', reply: 'Te paso con alguien', need_human: true, need_human_reason });
  guion('cliente', rinde('ambiguous'), (u) => {
    assert.match(u.nota_sistema, /no es motivo para pasar el chat a una persona/);
    return cli({ intent: 'build_order', reply: 'Te anoté el salami. ¿Cómo pagas?', cart_ops: [libre('salami', 'un salami')], order_fields: { category: 'mandados' } });
  });
  await texto(C, 'mándame un salami de los buenos');
  assert.match(textos(await bandeja(C)), /Te anoté el salami/);
  assert.deepEqual([await modoDe(C), await alarmasDe(C)], ['bot', 0]);
  guion('cliente', rinde('other'));   // lo pidió el cliente: a la primera
  await texto(C, 'pásame con una persona');
  assert.deepEqual([await modoDe(C), await alarmasDe(C)], ['human', 1]);
  const C2 = '18297770046';
  guion('cliente', rinde('other'), rinde('other'));
  await texto(C2, 'necesito que me resuelvan lo del otro día');
  assert.equal(await modoDe(C2), 'human', 'insiste: lo ve una persona');
  // Contestó bien pero sin anotar; al pedirle que lo anote no respondió ningún modelo: el cliente recibe su respuesta
  const C3 = '18297770047';
  guion('cliente', cli({ intent: 'build_order', reply: '¡Claro! Para mandártelo necesito tu ubicación 📍' }), IA_CAIDA);
  await texto(C3, 'Quiero una pizza');
  assert.match(textos(await bandeja(C3)), /necesito tu ubicación/);
  assert.deepEqual([await modoDe(C3), await alarmasDe(C3)], ['bot', 0]);
  guion('cliente', IA_CAIDA);
  await texto(C3, 'hola?');
  assert.equal(await modoDe(C3), 'human', 'sin ninguna respuesta, una persona');
});

t('42. una lista larga del súper se anota completa y en orden, aunque llegue en varios mensajes seguidos', async () => {
  const C = '18297770049', LISTA = ['arroz', 'aceite', 'salami', 'leche', 'pan', 'huevos', 'azúcar', 'café', 'pasta', 'detergente', 'jabón', 'queso', 'jugo', 'galletas'];
  guion('cliente', (u) => {
    assert.deepEqual(u.mensajes.map((x) => x.texto), ['Hola', `De La Sirena: ${LISTA.join(', ')}`, '📍 [envió su ubicación]', 'Es la casa verde, pago en efectivo'], 'le llegan en el orden en que los escribió');
    return cli({ intent: 'ready_for_summary', reply: 'Te preparo el resumen', cart_ops: LISTA.map((x) => libre(x, x)),
      order_fields: { category: 'mandados', merchant_id: 'La Sirena', payment_method: 'cash', dropoff_reference: 'casa verde' } });
  });
  await juntos(C, { texto: 'Hola' }, { texto: `De La Sirena: ${LISTA.join(', ')}` }, { tipo: 'location', ...CENTRO }, { texto: 'Es la casa verde, pago en efectivo' });
  const ms = await bandeja(C);
  assert.equal(ms.length, 1, textos(ms));
  assert.ok(textos(ms).includes('🛒 Lo compramos en: La Sirena\n' + LISTA.map((x) => `• 1 × ${x}`).join('\n') + '\nProductos:'), textos(ms));
});

t('43. "Una compra" no es un producto: si la IA la anota (y hasta elige el negocio), el pedido queda limpio y pasa al que diga el cliente', async () => {
  // Así contestó un modelo de reserva el chat del 26 de diciembre
  const C = '18297770055', ESQUINA = '00000000-0000-0000-0000-00000000aa03';
  guion('cliente', cli({ intent: 'greeting', reply: '¡Buenas! Chamaquito Express a la orden 🛵 ¿Qué te llevamos hoy?' }));
  await texto(C, 'Hola');
  guion('cliente', cli({ action: 'tools', intent: 'browse', reply: '', tool_requests: [{ tool: 'list_merchants', category: 'supermercado' }] }),
    cli({ intent: 'build_order', reply: '¡Claro! Súper La Esquina está disponible. ¿Qué te anoto de Súper La Esquina?', cart_ops: [libre('Una compra', 'Una compra')], order_fields: { category: 'supermercado', merchant_id: ESQUINA } }));
  await texto(C, 'Una compra');
  assert.match(textos(await bandeja(C)), /Qué te anoto/);
  assert.deepEqual(await itemsDe(C), [], '"Una compra" no se anota como producto');
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotada la barra de salami de La Sirena. Mándame tu ubicación 📍', cart_ops: [libre('barra de salami', 'una barra de salami')],
    order_fields: { category: 'supermercado', merchant_id: 'La Sirena', payment_method: 'cash', dropoff_reference: 'al lado de la casa verde' } }));
  await texto(C, 'En la sirena, quiero una barra de salami te mando la ubicación ahora, es al lado de la casa verde, pago en efectivo');
  assert.match(textos(await bandeja(C)), /salami de La Sirena/);
  await llega(C, { tipo: 'location', ...CENTRO });
  const ms = await bandeja(C), o = await pedidoDe(C);
  assert.deepEqual([o.status, o.merchant_id, o.category_id, o.pickup_text], ['awaiting_customer_confirmation', null, 'mandados', 'La Sirena'], textos(ms));
  assert.match(textos(ms), /Lo compramos en: La Sirena\n• 1 × barra de salami\nProductos[\s\S]*al lado de la casa verde/);
  assert.deepEqual([await modoDe(C), await alarmasDe(C)], ['bot', 0]);
  // Si además no pregunta qué quiere, se le devuelve para que lo pregunte
  const C2 = '18297770056';
  guion('cliente', cli({ intent: 'build_order', reply: 'Listo, te hago la compra. Mándame tu ubicación 📍', cart_ops: [libre('una compra', 'quiero una compra')], order_fields: { category: 'mandados' } }),
    (u) => { assert.match(u.nota_sistema, /todavía no ha dicho qué quiere/); return cli({ intent: 'build_order', reply: '¡Claro! ¿Qué te compro y dónde?' }); });
  await texto(C2, 'quiero una compra');
  assert.match(textos(await bandeja(C2)), /Qué te compro/);
});

t('44. "No, de La Sirena": el negocio lo había elegido la IA → el pedido se cambia entero, sin perder lo que pidió antes', async () => {
  const C = '18297770057', SALAMI = 'Quiero una barra de salami';
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotada la barra de salami de Súper La Esquina. Mándame tu ubicación 📍', cart_ops: [libre('barra de salami', SALAMI)], order_fields: { category: 'supermercado', merchant_id: 'Súper La Esquina' } }));
  await texto(C, SALAMI);
  assert.equal((await pedidoDe(C)).merchant_id, '00000000-0000-0000-0000-00000000aa03');
  const cambio = { category: 'mandados', pickup_text: 'La Sirena' };
  guion('cliente', cli({ intent: 'modify_order', reply: 'Perfecto, de La Sirena', order_fields: cambio }), (u) => {
    assert.match(u.nota_sistema, /dos_negocios.*Si lo que quiere es que sea de La Sirena, pon primero una operación "clear"/);
    // cita el mensaje anterior en las dos operaciones: igual vale, porque ahora nombró el otro negocio
    return cli({ intent: 'modify_order', reply: 'Perfecto, te compro la barra de salami en La Sirena', cart_ops: [{ op: 'clear', evidence: SALAMI }, libre('barra de salami', SALAMI)], order_fields: cambio });
  });
  await texto(C, 'No, de la sirena');
  const o = await pedidoDe(C);
  assert.deepEqual([o.merchant_id, o.pickup_text, o.kind], [null, 'La Sirena', 'errand']);
  assert.deepEqual(await itemsDe(C), ['1 barra de salami']);
  assert.match(textos(await bandeja(C)), /en La Sirena/);
});

t('45. una lista entera anotada como UN producto → se le devuelve una vez para que la separe', async () => {
  const C = '18297770058', LISTA = '2 libras de arroz, 1 aceite, un cartón de huevos, café y 3 jugos';
  const f = { category: 'mandados', pickup_text: 'La Sirena', dropoff_reference: 'la casa amarilla frente al parque', payment_method: 'cash' };
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado. Mándame tu ubicación 📍', cart_ops: [libre(LISTA, LISTA)], order_fields: f }), (u) => {
    assert.match(u.nota_sistema, /Pon una operación por cada producto/);
    assert.equal(u.tu_salida_anterior.cart_ops[0].free_text, LISTA);
    return cli({ intent: 'build_order', reply: 'Anotado todo. Mándame tu ubicación 📍', order_fields: f,
      cart_ops: [['libras de arroz', 2, '2 libras de arroz'], ['aceite', 1, '1 aceite'], ['cartón de huevos', 1, 'un cartón de huevos'], ['café', 1, 'café'], ['jugos', 3, '3 jugos']].map(([x, qty, e]) => libre(x, e, { qty })) });
  });
  await texto(C, `Necesito de La Sirena: ${LISTA}. Es la casa amarilla frente al parque, pago en efectivo`);
  assert.deepEqual(await itemsDe(C), ['2 libras de arroz', '1 aceite', '1 cartón de huevos', '1 café', '3 jugos']);
  // Una pizza con sus ingredientes sí es un solo producto: si la IA lo sostiene, se queda así
  const C2 = '18297770059', pizza = () => cli({ intent: 'build_order', reply: 'Anotada', cart_ops: [libre('pizza de jamón, queso y maíz', 'una pizza de jamón, queso y maíz')], order_fields: { category: 'mandados', pickup_text: 'Yulissa' } });
  guion('cliente', pizza(), pizza());
  await texto(C2, 'una pizza de jamón, queso y maíz de Yulissa');
  assert.deepEqual(await itemsDe(C2), ['1 pizza de jamón, queso y maíz']);
});

t('45b. la cantidad sale una sola vez en el resumen, y lo que vende el negocio no se confunde con su nombre', async () => {
  const C = '18297770064', f = { category: 'mandados', pickup_text: 'La Sirena', dropoff_reference: 'la casa amarilla', payment_method: 'cash' };
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado todo. Mándame tu ubicación 📍', order_fields: f, cart_ops: [libre('2 libras de arroz', '2 libras de arroz', { qty: 2 }), libre('3 jugos', '3 jugos', { qty: 3 }),
    libre('media libra de queso', 'media libra de queso', { qty: 0.5 }), libre('un cartón de huevos', 'un cartón de huevos')] }));
  await texto(C, 'De La Sirena: 2 libras de arroz, 3 jugos, media libra de queso y un cartón de huevos. Es la casa amarilla, pago en efectivo');
  assert.deepEqual(await itemsDe(C), ['2 libras de arroz', '3 jugos', '0.5 libra de queso', '1 cartón de huevos']);
  await llega(C, { tipo: 'location', ...CENTRO });
  assert.match(textos(await bandeja(C)), /• 2 × libras de arroz\n• 3 × jugos\n• 0\.5 × libra de queso\n• 1 × cartón de huevos/);
  // "Pica pollo" del Pica Pollo Yulissa: es lo que quiere, no el nombre del negocio (sin devolvérselo a la IA)
  const C2 = '18297770065';
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado tu pica pollo de Yulissa. Solo me falta tu ubicación 📍', cart_ops: [libre('pica pollo', 'un pica pollo')],
    order_fields: { category: 'mandados', pickup_text: 'Pica Pollo Yulissa', dropoff_reference: 'al lao de la iglesia', payment_method: 'cash', money_mentions: [{ kind: 'tender', evidence: 'pago con mil' }] } }));
  await texto(C2, 'mandame un pica pollo de yulissa que toy al lao de la iglesia y pago con mil');
  assert.deepEqual(await itemsDe(C2), ['1 pica pollo']);
  const o = await pedidoDe(C2);
  assert.deepEqual([o.pickup_text, Number(o.payment_plan.tender_minor)], ['Pica Pollo Yulissa', 100000]);
  await bandeja(C2);
});

t('46. la referencia y el pago que ya dijo no se le piden otra vez, aunque la IA no los anote ni a la segunda', async () => {
  const C = '18297770060', DIJO = 'Mándame un pica pollo de Yulissa, estoy al lado de la iglesia, pago en efectivo';
  const f = { category: 'mandados', pickup_text: 'Yulissa' }, pica = [libre('pica pollo', 'un pica pollo')];
  guion('cliente', cli({ intent: 'build_order', reply: 'Para mandártelo necesito:\n1️⃣ Tu ubicación 📍\n2️⃣ Una referencia\n3️⃣ ¿Pagas en efectivo o transferencia?', cart_ops: pica, order_fields: f }), (u) => {
    assert.match(u.nota_sistema, /ya lo dio: dijo "al lado de la iglesia".*paga en efectivo/);
    return cli({ intent: 'build_order', reply: '¡Claro! Solo mándame tu ubicación 📍', cart_ops: pica, order_fields: f });   // no repregunta, pero sigue sin anotarlos
  });
  await texto(C, DIJO);
  assert.match(textos(await bandeja(C)), /Solo mándame tu ubicación/);
  let o = await pedidoDe(C);
  assert.deepEqual([o.dropoff_reference, o.payment_plan?.method], ['al lado de la iglesia', 'cash'], 'los anota el sistema');
  await llega(C, { tipo: 'location', ...CENTRO });
  assert.match(textos(await bandeja(C)), /Resumen de tu pedido[\s\S]*al lado de la iglesia/);
  // Lo dijo antes de que hubiera pedido: al llegar el pin se busca en lo que ya escribió
  const C2 = '18297770061', sinAnotarla = () => cli({ intent: 'build_order', reply: '¿De qué negocio lo quieres?', cart_ops: pica, order_fields: { category: 'mandados' } });
  guion('cliente', sinAnotarla(), sinAnotarla());
  await texto(C2, 'Mándame un pica pollo que estoy frente a la bomba');
  await db.pool.query(`update orders set dropoff_reference = null, payment_plan = null where id = $1`, [(await pedidoDe(C2)).id]);
  await bandeja(C2);
  await llega(C2, { tipo: 'location', ...CENTRO });
  const ms = textos(await bandeja(C2));
  assert.doesNotMatch(ms, /referencia/);
  assert.match(ms, /me falta:\n• cómo pagas/, 'solo lo que de verdad no ha dicho');
  // Si al corregir otra cosa la IA olvida lo que ya había entendido, no se pierde
  const C3 = '18297770062';
  await pedirPollo(C3); await db.pool.query(`update orders set dropoff_reference = null where id = $1`, [(await pedidoDe(C3)).id]); await bandeja(C3);
  guion('cliente', cli({ intent: 'modify_order', reply: 'Anotado el salami', cart_ops: [libre('salami', 'un salami')], order_fields: { category: 'mandados', pickup_text: 'La Sirena', dropoff_reference: 'la casa verde de dos pisos', payment_method: 'transfer' } }),
    cli({ intent: 'modify_order', reply: 'Lo de La Sirena va en un pedido aparte 👍' }));
  await texto(C3, 'y un salami de la sirena. Es la casa verde de dos pisos, pago por transferencia');
  o = await pedidoDe(C3);
  assert.deepEqual([o.dropoff_reference, o.payment_plan.method, o.merchant_id], ['la casa verde de dos pisos', 'transfer', DON_BETO]);
});

t('47. pide algo de otro negocio y ese mismo mensaje completa el pedido: el resumen lo menciona, y al confirmar se sigue con lo otro', async () => {
  const C = '18297770063', PIDE = 'y también una barra de salami de La Sirena';
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado el chicharrón. Mándame tu ubicación 📍', cart_ops: [libre('chicharrón', 'un chicharrón')], order_fields: { merchant_id: 'Don Beto', payment_method: 'cash' } }),
    cli({ intent: 'build_order', reply: 'Anotado el chicharrón. Mándame tu ubicación 📍', cart_ops: [{ op: 'add', catalog_item_id: '00000000-0000-0000-0000-00000000ab02', qty: 1, evidence: 'un chicharrón' }], order_fields: { merchant_id: DON_BETO, payment_method: 'cash' } }));
  await texto(C, 'Mándame un chicharrón de Don Beto, pago en efectivo');
  await llega(C, { tipo: 'location', ...CENTRO });
  assert.match(textos(await bandeja(C)), /Alguna referencia/);
  guion('cliente', cli({ intent: 'modify_order', reply: 'Anotado el salami', cart_ops: [libre('barra de salami', PIDE)], order_fields: { category: 'mandados', pickup_text: 'La Sirena', dropoff_reference: 'la casa verde' } }),
    cli({ intent: 'modify_order', reply: 'El salami te lo llevo en otro viaje', order_fields: { dropoff_reference: 'la casa verde' } }));
  await texto(C, `Es la casa verde, ${PIDE}`);
  const ms = await bandeja(C);
  assert.match(textos(ms), /Resumen de tu pedido[\s\S]*Chicharrón[\s\S]*👉 Lo de \*La Sirena\* va en un pedido aparte, apenas confirmes este\./);
  await db.pool.query(`update riders set status = 'off_shift'`);
  await boton(C, botones(ms).find((b) => b.startsWith('ped:conf:')));
  assert.match(textos(await bandeja(C)), /¡Confirmado![\s\S]*¿Te armo ahora lo de \*La Sirena\*\?/);
  const primero = (await pedidoDe(C)).id;
  guion('cliente', cli({ intent: 'build_order', reply: '¡Claro! Anotada la barra de salami de La Sirena. Mándame tu ubicación 📍', cart_ops: [libre('barra de salami', 'sí')], order_fields: { category: 'mandados', pickup_text: 'La Sirena' } }));
  await texto(C, 'sí');
  assert.notEqual((await pedidoDe(C)).id, primero, 'es un pedido nuevo');
  assert.deepEqual(await itemsDe(C), ['1 barra de salami']);
  assert.equal((await pedidoDe(C)).pickup_text, 'La Sirena');
  assert.equal((await uno('select state from conversations where wa_id = $1', [C])).state.aparte, null, 'no se vuelve a ofrecer');
});

t('48. varios pedidos sin repartidor: a quien queda disponible se le ofrecen todos (menos el suyo) y su mensaje no gasta de más', async () => {
  const CLIENTES = [BETO, '18297770051', '18297770052', '18297770053', '18297770054'];
  await db.pool.query(`update orders set status = 'cancelled' where status in ('no_rider', 'dispatching', 'assigned', 'at_pickup', 'picked_up', 'at_dropoff')`);
  await db.pool.query(`update riders set status = case when wa_id = $1 then 'off_shift' else 'paused' end::rider_status`, [BETO]);   // Beto pide estando fuera de turno
  await pasaRato();
  // Con las alarmas prendidas (dueño + un encargado que no ha escrito) y seis repartidores en pausa
  const DUENO = '18490000001', PEDRO = '18490000002';
  await db.pool.query(`update admin_users set alert_wa_id = $1 where role = 'owner'`, [DUENO]);
  await db.pool.query(`insert into conversations(wa_id, line, role, last_inbound_at, state) values ($1, 'principal', 'customer', now(), '{"canal":"whatsapp"}')
    on conflict (wa_id, line) do update set last_inbound_at = now()`, [DUENO]);
  await db.pool.query(`insert into settings(key, value) values ('alert_extra', $1) on conflict (key) do update set value = excluded.value`, [JSON.stringify([{ wa_id: PEDRO, nombre: 'Pedro' }])]);
  await db.pool.query(`insert into riders(wa_id, full_name, status) select '1829777008' || g, 'Repartidor ' || g, 'paused' from generate_series(1, 6) g`);
  ctx.alAlertar = crearAlertador(db, ctx.canal);
  const codigos = [];
  for (const wa of CLIENTES) {
    await pedirPollo(wa);
    const o = await pedidoDe(wa);
    await boton(wa, 'ped:conf:' + o.id);
    assert.equal((await pedidoDe(wa)).status, 'no_rider');
    codigos.push(o.code);
  }
  const preguntas = async (wa) => (await bandeja(wa)).filter((m) => /Puedes tomar un pedido/.test(m.texto)).length;
  assert.equal(await preguntas(ANA), 1, 'son cinco pedidos, pero en 5 minutos se le pregunta una sola vez');
  timers.length = 0; await db.pool.query('delete from sim_outbox');
  await boton(BETO, 'est:available');
  assert.ok(pesados.at(-1).n < 25, `el mensaje del repartidor gastó ${pesados.at(-1).n}`);
  assert.equal(await temporizadores('reofrecer'), 4);
  const ofertas = (await bandeja(BETO)).filter((m) => /Nuevo pedido/.test(m.texto));
  assert.deepEqual(ofertas.map((m) => m.texto.match(/P-\d+/)[0]), codigos.slice(1), 'los de los demás, del más viejo al más nuevo, nunca el suyo');
  assert.equal((await pedidoDe(BETO)).status, 'no_rider');
  // Un temporizador repetido no los ofrece dos veces
  await tarea('reofrecer', (await pedidoDe(CLIENTES[1])).id);
  assert.deepEqual(await bandeja(BETO), []);

  // Toma el primero; los otros tres vencen juntos: a nadie se le repite lo que ya se le dijo ni se abre otra alarma por el mismo pedido
  await boton(BETO, ofertas[0].botones[0].id);
  assert.equal((await pedidoDe(CLIENTES[1])).status, 'assigned');
  await db.pool.query('delete from sim_outbox');
  await db.pool.query(`update dispatch_offers set expires_at = now() - interval '1 s' where status = 'sent'`);
  for (const wa of CLIENTES.slice(2)) await alTemporizador(ctx, (await pedidoDe(wa)).id);
  for (const wa of CLIENTES.slice(2)) {
    const o = await pedidoDe(wa);
    assert.equal(o.status, 'no_rider');
    assert.deepEqual(await bandeja(wa), [], 'el cliente ya sabe que se está buscando');
    assert.equal((await uno(`select count(*)::int c from incidents where kind = 'no_rider' and order_id = $1`, [o.id])).c, 1);
  }
  assert.equal(await preguntas(ANA), 0);
  assert.equal(await preguntas(BETO), 1, 'a Beto no se le había preguntado');

  // El repaso cierra sola la alarma del que ya tiene repartidor; las otras siguen avisando
  await db.pool.query(`update incidents set status = 'resolved' where severity = 'critical' and status = 'open' and kind <> 'no_rider'`);
  await db.pool.query(`update incidents set created_at = now() - interval '1 hour' where kind = 'no_rider'`);
  await bandeja(DUENO); await repaso(); await repaso(); await repaso();
  const avisos = textos(await bandeja(DUENO)), alarma = async (wa) => (await uno(`select status from incidents where kind = 'no_rider' and order_id = $1`, [(await pedidoDe(wa)).id])).status;
  assert.doesNotMatch(avisos, new RegExp(codigos[1] + '\\b'));
  for (const c of [codigos[0], ...codigos.slice(2)]) assert.match(avisos, new RegExp(c + ' sin repartidor'));
  assert.deepEqual([await alarma(CLIENTES[1]), await alarma(CLIENTES[2])], ['resolved', 'open']);
  ctx.alAlertar = undefined;
  await db.pool.query(`update admin_users set alert_wa_id = null where role = 'owner'`);
  await db.pool.query(`delete from settings where key = 'alert_extra'`);
  await db.pool.query(`update orders set status = 'cancelled' where status in ('no_rider', 'dispatching', 'assigned')`);
});

const PIZZA = (reply = '¡Claro! Mándame tu ubicación 📍') => cli({ intent: 'build_order', reply, cart_ops: [libre('pizza', 'una pizza')], order_fields: { category: 'mandados', pickup_text: 'Little Caesars' } });
const QUIERE_PIZZA = 'Quiero una pizza de Little Caesars';

t('50. vuelve días después y saluda: se empieza de cero, sin el pedido, el pin ni lo hablado aquella vez', async () => {
  const C = '18297770066';
  guion('cliente', cli({ intent: 'build_order', reply: 'Anotado 👍 Mándame tu ubicación 📍', cart_ops: [libre('barra de salami', 'una barra de salami')],
    order_fields: { category: 'mandados', pickup_text: 'La Sirena', dropoff_reference: 'al lado de la casa verde' } }));
  await texto(C, 'En la sirena, quiero una barra de salami, es al lado de la casa verde');
  await llega(C, { tipo: 'location', ...CENTRO });
  const viejo = await pedidoDe(C);
  assert.equal(viejo.dropoff_reference, 'al lado de la casa verde');
  await bandeja(C); await pasan(C, 96);
  guion('cliente', (u) => {
    assert.deepEqual(u.mensajes, [{ autor: 'cliente', texto: 'Buenos días' }], 'la IA no ve lo de hace días');
    assert.deepEqual([u.primer_mensaje, u.borrador, u.ubicacion_recibida], [true, null, undefined]);
    return cli({ intent: 'greeting', reply: '¡Buenos días! Chamaquito Express a la orden 🛵 ¿Qué te llevamos hoy?' });
  });
  await texto(C, 'Buenos días');
  assert.equal((await bandeja(C)).length, 1);
  assert.equal((await pedidoDe(C)).id, viejo.id, 'saludar no abre ningún pedido');
  assert.equal(await estadoDe(viejo.id), 'cancelled');
  // Y sigue siendo la misma conversación: lo que pida ahora no arrastra nada de aquella
  guion('cliente', (u) => { assert.equal(u.mensajes.length, 3); assert.equal(u.ubicacion_recibida, undefined); return PIZZA(); });
  await texto(C, QUIERE_PIZZA);
  const o = await pedidoDe(C);
  assert.notEqual(o.id, viejo.id);
  assert.deepEqual([o.dropoff_lat, o.dropoff_reference, await itemsDe(C)], [null, null, ['1 pizza']]);
  await bandeja(C);

  // El pin que mandó aquella vez sin pedir nada tampoco cuenta; el que manda ahora junto con su mensaje, sí
  const C2 = '18297770067';
  await llega(C2, { tipo: 'location', lat: 18.6140, lng: -68.7490 });
  assert.ok((await memoria(C2)).pin);
  await pasan(C2, 5);
  guion('cliente', (u) => { assert.equal(u.ubicacion_recibida, undefined); return PIZZA(); });
  await texto(C2, QUIERE_PIZZA);
  const primero = await pedidoDe(C2);
  assert.equal(primero.dropoff_lat, null);
  await pasan(C2, 5);
  guion('cliente', (u) => { assert.deepEqual([u.ubicacion_recibida, u.mensajes.length, u.borrador], [true, 2, null]); return PIZZA('¡Claro! ¿Una referencia para encontrarte y cómo pagas?'); });
  await juntos(C2, { tipo: 'location', ...CENTRO }, { texto: QUIERE_PIZZA });
  assert.equal(Number((await pedidoDe(C2)).dropoff_lat), CENTRO.lat);
  assert.equal(await estadoDe(primero.id), 'cancelled');
  await bandeja(C2);
  // Un mensaje suyo que WhatsApp entrega tarde, en medio de la conversación, no la hace empezar otra vez
  const C3 = '18297770078';
  await llega(C3, { texto: 'Hola', enviado_at: new Date(Date.now() - 48 * 3600e3).toISOString() });
  await llega(C3, { tipo: 'location', ...CENTRO });
  await llega(C3, { texto: 'Buenas', enviado_at: new Date(Date.now() - 1800e3).toISOString() });
  guion('cliente', (u) => { assert.deepEqual([u.ubicacion_recibida, u.mensajes[0].texto], [true, 'Buenas']); return PIZZA('¡Claro! ¿Una referencia para encontrarte y cómo pagas?'); });
  await texto(C3, QUIERE_PIZZA);
  await bandeja(C3);
});

t('51. si siguen hablando, el pedido no se pierde aunque pasen más de 3 horas; cuando se callan, se cancela solo y sin escribirle', async () => {
  const C = '18297770068';
  guion('cliente', PIZZA(), cli({ reply: 'Dale, aquí espero 👍' }));
  await texto(C, QUIERE_PIZZA);
  const { id } = await pedidoDe(C);
  await pasan(C, 2);
  await texto(C, 'Espérate, que voy a preguntar la dirección');
  await pasan(C, 2);
  guion('cliente', (u) => {
    assert.deepEqual([u.borrador?.items.length, u.mensajes.length], [1, 5]);
    return cli({ intent: 'modify_order', reply: 'Anotado. Mándame tu ubicación 📍', order_fields: { dropoff_reference: 'la casa azul', payment_method: 'cash' } });
  });
  await texto(C, 'Es la casa azul, pago en efectivo');
  assert.deepEqual([(await pedidoDe(C)).id, (await pedidoDe(C)).dropoff_reference], [id, 'la casa azul']);
  await db.pool.query(`update orders set updated_at = now() - interval '7 hours' where id = $1`, [id]);
  await repaso();
  assert.equal(await estadoDe(id), 'draft', 'lo está armando ahora');
  await bandeja(C); await pasan(C, 4); await repaso();
  assert.deepEqual([await estadoDe(id), (await pedidoDe(C)).cancel_reason, await bandeja(C)], ['cancelled', 'nadie lo confirmó', []]);
});

t('52. el resumen que no confirmó vale el mismo día con su botón, sin mezclarse con lo nuevo; después el botón dice que ya no está activo', async () => {
  const C = '18297770069';
  const viejo = async () => { await pedirPollo(C); await bandeja(C); await pasan(C, 4); return pedidoDe(C); };
  const nuevo = async (o) => {
    guion('cliente', (u) => { assert.deepEqual([u.borrador, u.pedido_en_curso, u.mensajes.length], [null, null, 1]); return PIZZA(); });
    await texto(C, QUIERE_PIZZA); await repaso(); await bandeja(C);
    assert.equal(await estadoDe(o.id), 'awaiting_customer_confirmation');
    return (await pedidoDe(C)).id;
  };
  await db.pool.query(`update riders set status = 'off_shift'`);
  let o = await viejo(), pizza = await nuevo(o);
  await boton(C, 'ped:conf:' + o.id);
  assert.match(textos(await bandeja(C)), new RegExp(`¡Confirmado! Tu pedido es el \\*${o.code}\\*`));
  assert.equal(await estadoDe(o.id), 'no_rider');
  assert.equal((await memoria(C)).draft_order_id, pizza, 'la pizza que está armando sigue ahí');
  await db.pool.query(`update orders set status = 'cancelled' where status = 'no_rider'`);
  await pasan(C, 9);

  o = await viejo(); pizza = await nuevo(o);
  await boton(C, 'ped:canc:' + o.id);
  assert.deepEqual([await estadoDe(o.id), (await memoria(C)).draft_order_id], ['cancelled', pizza]);
  await bandeja(C); await pasan(C, 9);

  o = await viejo(); pizza = await nuevo(o);
  await boton(C, 'ped:camb:' + o.id);
  assert.match(textos(await bandeja(C)), /¿qué cambiamos\?/);
  assert.deepEqual([await estadoDe(o.id), (await memoria(C)).draft_order_id], ['draft', o.id], 'lo próximo que diga es de este');

  // Al otro día ya no vale
  const C2 = '18297770070';
  await pedirPollo(C2);
  const v = await pedidoDe(C2);
  await bandeja(C2); await pasan(C2, 7); await repaso();
  assert.deepEqual([await estadoDe(v.id), await bandeja(C2)], ['cancelled', []]);
  for (const [b, dice] of [['conf', /ya no está activo 🙏 Dime qué quieres/], ['camb', /ya no está activo/], ['canc', /ya está cancelado/]]) {
    await boton(C2, `ped:${b}:${v.id}`);
    assert.match(textos(await bandeja(C2)), dice);
  }
  assert.equal(await estadoDe(v.id), 'cancelled');
  await db.pool.query(`update orders set status = 'delivered' where id = $1`, [v.id]);
  await boton(C2, 'ped:canc:' + v.id);
  assert.match(textos(await bandeja(C2)), /ya fue entregado/);
  assert.deepEqual([await modoDe(C2), await alarmasDe(C2)], ['bot', 0], 'no molesta a nadie del equipo');

  // Si mientras vale contesta "sí" por escrito, es a ese resumen: se le manda otra vez con sus botones
  const C3 = '18297770071';
  await pedirPollo(C3);
  const p = await pedidoDe(C3);
  await bandeja(C3); await pasan(C3, 5);
  guion('cliente', (u) => { assert.deepEqual([u.borrador?.code, u.mensajes.length], [p.code, 1]); return cli({ intent: 'ready_for_summary', reply: 'Te preparo el resumen' }); });
  await texto(C3, 'Sí, mándamelo 👍');
  const ms = await bandeja(C3);
  assert.ok(botones(ms).includes('ped:conf:' + p.id), textos(ms));
});

t('53. un envío que está con el encargado no se vence ni se mezcla con lo próximo que pida; ya aprobado, tiene un día para confirmarlo', async () => {
  const envio = async (wa) => {
    guion('cliente', cli({ intent: 'ready_for_summary', reply: 'Perfecto', cart_ops: [libre('una caja', 'una caja')], order_fields: { category: 'paqueteria', shipping_mode: 'intercity',
      out_of_zone_place: 'Santo Domingo', pickup_text: 'la tienda de Ana', recipient_name: 'Ana Gómez', notes: 'Recibe: Ana Gómez, 809-555-1111', payment_method: 'cash' } }));
    await texto(wa, 'Quiero mandar una caja a Santo Domingo por guagua, se recoge en la tienda de Ana. La recibe Ana Gómez 809-555-1111, pago en efectivo');
    assert.match(textos(await bandeja(wa)), /Se lo paso al encargado/);
    return pedidoDe(wa);
  };
  const aprobar = async (o) => {
    await db.rpc('fn_approve_shipment', { p_actor: OWNER, p_order: o.id, p_fee: 50000, p_drop_text: 'Parada de la guagua', p_note: null });
    await enviarResumenAprobado(ctx, o.id);
  };
  const C = '18297770072', o = await envio(C);
  await pasan(C, 30); await repaso();
  assert.equal(await estadoDe(o.id), 'draft', 'lo decide el encargado');
  guion('cliente', (u) => { assert.deepEqual([u.borrador, u.pedido_en_curso], [null, { code: o.code, status: 'envio_esperando_al_encargado' }]); return PIZZA(); });
  await texto(C, QUIERE_PIZZA);
  const pizza = await pedidoDe(C);
  assert.deepEqual([pizza.shipping_mode, await itemsDe(C)], ['local', ['1 pizza']]);
  assert.equal((await uno('select owner_approval a from orders where id = $1', [o.id])).a.status, 'pending');
  await bandeja(C); await aprobar(o);
  assert.match(textos(await bandeja(C)), /aprobó tu envío/);
  assert.equal((await memoria(C)).draft_order_id, pizza.id, 'sigue armando la pizza');

  // Sin nada más en curso, lo que conteste tras la aprobación es de ese envío, aunque haga horas que no escribía
  const C2 = '18297770073', o2 = await envio(C2);
  await pasan(C2, 5);
  guion('cliente', cli({ intent: 'greeting', reply: '¡Hola! Tu envío sigue con el encargado' }));
  await texto(C2, 'Hola');
  await pasan(C2, 5); await bandeja(C2); await aprobar(o2); await bandeja(C2);
  guion('cliente', (u) => {
    assert.deepEqual([u.borrador?.code, u.borrador?.estado, u.mensajes.length], [o2.code, 'awaiting_customer_confirmation', 2]);
    return cli({ reply: 'Sale en la próxima guagua' });
  }, cli({ intent: 'ready_for_summary', reply: 'Te preparo el resumen' }));
  await texto(C2, '¿Y cuándo sale?'); await bandeja(C2);
  await texto(C2, 'dale');
  const ms = await bandeja(C2);
  assert.ok(botones(ms).includes('ped:conf:' + o2.id), textos(ms));
  await pasan(C2, 20); await repaso();
  assert.equal(await estadoDe(o2.id), 'awaiting_customer_confirmation');
  await pasan(C2, 5); await repaso();
  assert.deepEqual([await estadoDe(o2.id), await bandeja(C2)], ['cancelled', []]);
});

t('54. lo viejo tampoco vuelve tras hablar mucho con una persona, ni en las alarmas, ni con los repartidores', async () => {
  const C = '18297770074', C2 = '18297770077';
  const conPersona = (wa, cuantos) => db.pool.query(`insert into messages(conversation_id, direction, type, body, created_at) select c.id, case when g % 2 = 0 then 'in' else 'out' end, 'text', 'hablando con el equipo ' || g,
    now() - ($2::int + 5 - g) * interval '1 min' from conversations c, generate_series(1, $2::int) g where c.wa_id = $1`, [wa, cuantos]);
  await llega(C2, { tipo: 'location', ...CENTRO });
  await pasan(C2, 48); await conPersona(C2, 15); await bandeja(C2);
  guion('cliente', (u) => { assert.equal(u.ubicacion_recibida, undefined); return PIZZA(); });
  await texto(C2, QUIERE_PIZZA);
  assert.equal((await pedidoDe(C2)).dropoff_lat, null, 'el pin de hace días no es a donde va esta pizza');

  guion('cliente', PIZZA());
  await texto(C, QUIERE_PIZZA);
  const { id } = await pedidoDe(C);
  await pasan(C, 48);
  await conPersona(C, 35);
  guion('cliente', (u) => { assert.equal(u.borrador, null); assert.ok(!JSON.stringify(u.mensajes).includes('pizza')); return cli({ reply: '¡A la orden!' }); });
  await texto(C, 'gracias');
  assert.equal(await estadoDe(id), 'cancelled');
  await pasan(C, 24); await bandeja(C);
  guion('cliente', cli({ action: 'escalate', intent: 'human_request', reply: 'Te paso con alguien', need_human: true, need_human_reason: 'other' }));
  await texto(C, 'Quiero hablar con una persona');
  const { context } = await uno('select context from incidents where summary like $1 order by created_at desc limit 1', ['%' + C + '%']);
  assert.deepEqual(context.ultimos_mensajes.map((m) => m.body), ['Quiero hablar con una persona']);

  await db.pool.query(`update riders set status = 'available' where wa_id = $1`, [ANA]);
  await db.pool.query(`update conversations set role = 'rider', state = state - 'rol_forzado' - 'modo_cliente_hasta' where wa_id = $1`, [ANA]);
  await pasan(ANA, 5); await bandeja(ANA);
  guion('repartidor', (u) => { assert.deepEqual(u.mensajes, [{ autor: 'repartidor', texto: 'Hola, buenas' }]); return rep({ intent: 'other', intent_evidence: 'Hola, buenas', reply: '¡Hola!' }); });
  await texto(ANA, 'Hola, buenas');
  assert.equal(textos(await bandeja(ANA)), '¡Hola!');
  await db.pool.query(`update riders set status = 'off_shift' where wa_id = $1`, [ANA]);
});

t('55. un pedido confirmado que nadie tomó: horas después ya no se ofrece solo ni se cancela; lo decide el equipo en el panel', async () => {
  await db.pool.query(`update orders set status = 'cancelled' where status in ('no_rider', 'dispatching', 'assigned', 'at_pickup', 'picked_up', 'at_dropoff')`);
  await db.pool.query(`update riders set status = 'off_shift'`);
  await db.pool.query(`update conversations set role = 'rider', state = state - 'rol_forzado' - 'modo_cliente_hasta' where wa_id = $1`, [BETO]);
  const ps = [];
  for (const wa of ['18297770075', '18297770076']) {
    await pedirPollo(wa);
    ps.push(await pedidoDe(wa));
    await boton(wa, 'ped:conf:' + ps.at(-1).id);
    assert.equal(await estadoDe(ps.at(-1).id), 'no_rider');
  }
  const [viejo, nuevo] = ps;
  await pasan('18297770075', 7);
  const ofrecidos = async () => (await bandeja(BETO)).filter((m) => /Nuevo pedido/.test(m.texto)).map((m) => m.texto.match(/P-\d+/)[0]);
  timers.length = 0; await bandeja(BETO);
  await boton(BETO, 'est:available');
  await temporizadores('reofrecer');
  assert.deepEqual(await ofrecidos(), [nuevo.code]);
  await repaso();
  assert.equal(await estadoDe(viejo.id), 'no_rider');
  await iniciarDespacho(ctx, viejo.id);   // botón "Volver a ofrecer" del panel
  assert.deepEqual(await ofrecidos(), [viejo.code]);
  await db.pool.query(`update orders set status = 'cancelled' where id = any($1)`, [ps.map((o) => o.id)]);
});

// Va de última: mira lo que gastaron todas las demás
t('49. ningún mensaje se acerca a las 50 llamadas externas: ni si la IA se corrige dos veces y cierra el pedido, ni con Google saturado', async () => {
  const C = '18297770048';
  await llega(C, { tipo: 'location', ...CENTRO });
  const mal = (reply) => cli({ intent: 'ready_for_summary', reply, cart_ops: [{ op: 'add', qty: 2, catalog_item_id: '00000000-0000-0000-0000-0000000fffff', evidence: '2 pollos' }, libre('refresco', 'un refresco')],
    order_fields: { merchant_id: 'Don Beto', category: 'comida', payment_method: 'cash', dropoff_reference: 'casa azul', money_mentions: [{ kind: 'tender', evidence: '20 dólares' }] } });
  guion('cliente', cli({ action: 'tools', intent: 'build_order', reply: '', tool_requests: [{ tool: 'search_catalog', query: 'pollo don beto' }, { tool: 'lookup_business', query: 'Don Beto' }, { tool: 'get_merchant', merchant_id: 'Don Beto' }] }),
    mal('Listo'), mal('Ya'), (u) => {
      const items = u.resultados_herramientas.findLast((x) => x.args.por === 'sistema').result.items;
      return { ...mal('Te preparo el resumen'), cart_ops: [['pollo con', '2 pollos', 2], ['refresco', 'un refresco', 1]].map(([x, evidence, qty]) => ({ op: 'add', qty, evidence, catalog_item_id: items.find((i) => i.name.toLowerCase().includes(x)).id })) };
    });
  await texto(C, 'Mándame 2 pollos y un refresco de Don Beto a la casa azul, pago con 20 dólares');
  const ms = await bandeja(C);
  assert.ok(botones(ms).some((b) => b.startsWith('ped:conf:')), textos(ms));
  assert.match(textos(ms), /Pollos Don Beto\n• 2 × 1\/4 pollo con tostones — RD\$700\.00\n• 1 × Refresco 20 oz — RD\$75\.00/);

  // Google saturado: cada respuesta de la IA gastó 12 llamadas. No se queda corrigiéndola hasta que Cloudflare corte: contesta
  const S = '18297770050', cara = (salida) => () => { llamadas += 11; return salida; };
  guion('cliente', cara(mal('Listo')));
  await texto(S, 'Mándame 2 pollos y un refresco de Don Beto a la casa azul, pago con 20 dólares');
  assert.match(textos(await bandeja(S)), /no te entendí bien/);
  assert.equal(await modoDe(S), 'bot');
  assert.equal(cola.cliente.length, 0);

  const top = pesados.sort((a, b) => b.n - a.n).slice(0, 6);
  console.log('mensajes con más llamadas externas:', top.map((x) => `${x.n} "${String(x.que).slice(0, 50)}"`).join(' · '));
  assert.ok(top[0].n < 45, JSON.stringify(top[0]));
});
