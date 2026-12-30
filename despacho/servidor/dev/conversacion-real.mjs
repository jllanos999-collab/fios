// Conversaciones completas contra la IA REAL (Gemini) y el sistema de verdad: base de datos, reglas, resumen…
// Solo se simulan WhatsApp y la búsqueda en internet. Cada una salió de un chat real en el que el bot falló.
// Uso:  GEMINI_API_KEY=... node dev/conversacion-real.mjs [n.º]   (requiere el Postgres de pruebas)
import { appendFileSync } from 'node:fs';
import { configPg, prepararDb } from './preparar-db.mjs';
import { crearDbPg } from './pg-db.mjs';
import { crearCanalSim } from './canal-prueba.mjs';
import { pasaElTiempo } from './pasa-el-tiempo.mjs';
import { crearLlmGemini } from '../src/llm.js';
import { procesarEntrada } from '../src/orquestador.js';

const key = process.env.GEMINI_API_KEY;
if (!key) { console.error('Falta GEMINI_API_KEY'); process.exit(2); }

const PIN = { lat: 18.6160, lng: -68.7080 }, id = (x) => `00000000-0000-0000-0000-00000000${x}`;
const DON_BETO = id('aa01'), LA_ESQUINA = id('aa03'), CHICHARRON = id('ab02');
const EN_MANDADO = (negocio, producto) => (o) => [
  [o.mode === 'bot', 'se rindió y lo pasó a una persona'], [!o.merchant_id && negocio.test(o.pickup_text), `se compra en: ${o.pickup_text}`],
  [o.items.length === 1 && producto.test(o.items[0]?.description), 'productos: ' + JSON.stringify(o.items.map((i) => i.description))],
  [o.payment_plan?.method === 'cash', 'pago: ' + JSON.stringify(o.payment_plan)], [o.status === 'awaiting_customer_confirmation', `no llegó al resumen (${o.status})`]];
const VUELVE_A_PEDIR = /(una|alguna) referencia|efectivo o (por )?transferencia|c[oó]mo (vas a |quieres )?pag/i;   // yaDijo: desde qué mensaje ya dio la referencia y el pago
const CASOS = [
  { nombre: 'Lo dio todo en un mensaje, de un súper sin registrar (26 dic)', yaDijo: 2,
    pasos: ['Hola', 'Una compra', 'En la sirena, quiero una barra de salami te mando la ubicación ahora, es al lado de la casa verde, pago en efectivo', PIN],
    espera: (o) => [...EN_MANDADO(/sirena/i, /salami/i)(o), [/casa verde/i.test(o.dropoff_reference), `referencia: ${o.dropoff_reference}`]] },
  { nombre: 'Primero el producto y después el negocio (21 dic)', yaDijo: 2,
    pasos: ['Quiero una pizza', 'De Little Caesars', 'Efectivo, es la casa azul frente al parque', PIN], espera: EN_MANDADO(/c[ae]+s[ae]r/i, /pizza/i) },
  { nombre: 'Negocio registrado, mal escrito', pasos: ['wenas kiero una funda de arro del super la eskina, pago en efetivo'],
    espera: (o) => [[o.mode === 'bot', 'se rindió y lo pasó a una persona'], [o.merchant_id === LA_ESQUINA, `comercio: ${o.merchant_id ?? o.pickup_text}`],
      [o.items.length === 1 && /arro/i.test(o.items[0]?.description), 'productos: ' + JSON.stringify(o.items.map((i) => i.description))]] },
  { nombre: 'Producto del catálogo, y después algo de otro negocio', yaDijo: 0,
    pasos: ['Mándame un chicharrón de Don Beto, estoy al lado de la iglesia, pago con mil', PIN, 'y también una barra de salami de La Sirena'],
    espera: (o) => [[o.mode === 'bot', 'se rindió y lo pasó a una persona'], [o.merchant_id === DON_BETO, `comercio: ${o.merchant_id ?? o.pickup_text}`],
      [o.items.length === 1 && o.items[0]?.catalog_item_id === CHICHARRON, 'productos: ' + JSON.stringify(o.items.map((i) => i.description))],
      [Number(o.payment_plan?.tender_minor) === 100000, 'pago: ' + JSON.stringify(o.payment_plan)], [/sirena/i.test(o.ultimo), 'no contestó nada sobre lo de La Sirena']] },
  { nombre: 'Una lista larga del súper', yaDijo: 0, pasos: ['Buenas, necesito una compra de La Sirena: 2 libras de arroz, 1 aceite, 1 barra de salami, un cartón de huevos, 1 libra de azúcar, café, ' +
      '2 leches, pan, detergente, jabón de cuaba, queso y 3 jugos. Es la casa amarilla frente al parque, pago en efectivo', PIN],
    espera: (o) => [[o.mode === 'bot', 'se rindió y lo pasó a una persona'], [/sirena/i.test(o.pickup_text), `se compra en: ${o.pickup_text}`],
      [o.items.length === 12 && o.items.some((i) => Number(i.qty) === 3 && /^jugo/i.test(i.description)), `${o.items.length} de 12 productos: ` + o.items.map((i) => `${Number(i.qty)} ${i.description}`).join(', ')], [o.status === 'awaiting_customer_confirmation', `no llegó al resumen (${o.status})`]] },
  { nombre: 'Vuelve días después y solo saluda (30 dic)', pasos: ['En la sirena, quiero una barra de salami, es al lado de la casa verde, pago en efectivo', PIN, { dias: 4 }, 'Buenos días'],
    espera: (o) => [[o.mode === 'bot', 'se rindió y lo pasó a una persona'], [o.ultimo && !/salami|sirena|casa verde|resumen/i.test(o.ultimo), 'sacó lo de hace días'], [o.cuantos === 1, `abrió otro pedido (${o.cuantos})`]] },
];
// El primer chat otra vez, como si Google rechazara el formato: así contestan los modelos de reserva
CASOS.push({ ...CASOS[0], nombre: 'El primer chat, contestando sin la guía de formato (modelos de reserva)', sinGuia: true });

await prepararDb('despacho_real');
const db = crearDbPg(configPg('despacho_real'));
const tropiezos = {};   // modelos que fallaron antes de que otro contestara
let rechazo = null;     // Google rechazó de verdad el formato
function crearLlm(sinGuia) {
  const l = crearLlmGemini({ key, ...(sinGuia ? { fetchImpl: async (u, o) => (String(o?.body ?? '').includes('"responseJsonSchema"') ? new Response('{}', { status: 400 }) : fetch(u, o)) } : {}) });
  return { web: async () => ({ error: 'sin_cupo', intentos: [] }),   // que no dependa de la hora ni de lo que diga internet
    json: async (x) => {
      const r = await l.json(x);
      for (const i of r.intentos ?? []) if (i.error && !(sinGuia && i.conEsquema)) {
        const k = `${i.modelo} ${i.error}${i.conEsquema ? ' (con esquema)' : ''}`; tropiezos[k] = (tropiezos[k] ?? 0) + 1;
        if (i.error === 'http_400' && i.conEsquema) rechazo ??= `${i.modelo}: ${i.detalle}`;
      }
      return r;
    } };
}
const conGuia = crearLlm(false), sinGuia = crearLlm(true);
const ctx = { db, llm: conGuia, canal: crearCanalSim(db), programar: async () => {} };
const uno = async (sql, p) => (await db.pool.query(sql, p)).rows[0];
let n = 0, ok = 0;
const partes = [], elegidos = CASOS.map((c, i) => ({ ...c, i })).filter((c) => !process.argv[2] || c.i + 1 === Number(process.argv[2]));
for (const c of elegidos) {
  if (rechazo) break;   // no se gasta más cupo: hay que arreglar el formato
  ctx.llm = c.sinGuia ? sinGuia : conGuia;
  const wa = `1809777${String(9000 + c.i)}`, chat = [], repite = [];
  let ultimo = '';
  for (const [paso, p] of c.pasos.entries()) {
    if (p.dias) { await pasaElTiempo(db.pool, wa, p.dias * 24); chat.push(`⏳ (${p.dias} días después)`); ultimo = ''; continue; }
    chat.push(typeof p === 'string' ? `👤 ${p}` : '👤 📍 (ubicación)');
    await procesarEntrada(ctx, { canal: 'sim', id_externo: 'real-' + ++n, wa_id: wa, ...(typeof p === 'string' ? { tipo: 'text', texto: p } : { tipo: 'location', ...p }) });
    const { rows } = await db.pool.query('delete from sim_outbox where wa_id = $1 returning payload, created_at', [wa]);
    for (const m of rows.sort((a, b) => a.created_at - b.created_at)) {
      ultimo = String(m.payload.texto ?? '');
      if (paso >= (c.yaDijo ?? Infinity) && VUELVE_A_PEDIR.test(ultimo)) repite.push(ultimo.match(VUELVE_A_PEDIR)[0]);
      chat.push('🤖 ' + String(m.payload.texto ?? '').replace(/\n/g, '\n   ') + (m.payload.botones?.length ? `\n   [${m.payload.botones.map((b) => b.titulo).join('] [')}]` : ''));
    }
  }
  const o = { items: [], ultimo, ...(await uno('select o.*, count(*) over ()::int cuantos from orders o join customers c on c.id = o.customer_id where c.wa_id = $1 order by o.created_at desc limit 1', [wa])),
    ...(await uno('select mode from conversations where wa_id = $1', [wa])) };
  if (o.id) o.items = (await db.pool.query('select * from order_items where order_id = $1 order by created_at', [o.id])).rows;
  const ia = (await db.pool.query(`select a.model, a.validation_errors v from ai_decisions a join conversations c on c.id = a.conversation_id where c.wa_id = $1 order by a.id`, [wa])).rows;
  const doble = o.items.filter((i) => Number(i.description.match(/^\s*(\d+)\s/)?.[1]) === Number(i.qty) && Number(i.qty) > 1);   // "2 × 2 libras de arroz"
  if (doble.length) repite.push('la cantidad dos veces: ' + doble.map((i) => `${Number(i.qty)} × ${i.description}`).join(', '));
  const fallas = [...c.espera(o).filter(([bien]) => !bien).map(([, x]) => x), ...(repite.length ? ['repite: ' + repite.join(', ')] : [])];
  if (!fallas.length) ok++;
  const parte = `${fallas.length ? '❌' : '✅'} ${c.i + 1}. ${c.nombre}\n${chat.join('\n')}\n   · IA: ${ia.map((x) => `${x.model}${x.v?.length ? ' (' + x.v.map((y) => y.slice(0, 160)).join('; ') + ')' : ''}`).join(' → ')}` +
    (fallas.length ? `\n   FALLAS: ${fallas.join(' · ')}` : '');
  console.log(parte + '\n'); partes.push(parte);
}
await db.cerrar();
console.log(`${ok}/${elegidos.length} conversaciones OK · tropiezos: ${JSON.stringify(tropiezos)}`);
if (rechazo) console.log('❌ Google rechazó el formato de respuesta (paraModelo en ia/lib/esquema.js) · ' + rechazo);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `\n## Conversaciones completas con la IA real: ${ok}/${elegidos.length}\n\n\`\`\`\n${partes.join('\n\n')}\n\`\`\`\n`);
process.exit(ok === elegidos.length && !rechazo ? 0 : 1);
