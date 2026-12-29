// Cuenta las llamadas externas (base de datos + IA + WhatsApp) del turno MÁS pesado de un cliente: la IA busca, se equivoca
// dos veces y el pedido se cierra en ese mismo mensaje. En Cloudflare cada una es una "subrequest": el plan gratis permite 50.
// (La prueba 42 de punta a punta vigila que ningún mensaje se acerque.)
// Uso: node dev/contar-llamadas.mjs   (requiere el Postgres de pruebas)
import { prepararDb, configPg } from './preparar-db.mjs';
import { crearDbPg } from './pg-db.mjs';
import { crearCanalSim } from './canal-prueba.mjs';
import { procesarEntrada } from '../src/orquestador.js';

await prepararDb('despacho_conteo');
const real = crearDbPg(configPg('despacho_conteo'));
let n = 0; const orden = [];
const db = new Proxy(real, { get: (o, k) => (typeof o[k] === 'function' && k !== 'cerrar' ? (...a) => { n++; orden.push(`${k} ${a[0]}${a[1]?.columns ? ' (' + a[1].columns + ')' : ''}`); return o[k](...a); } : o[k]) });
const base = { need_human: false, need_human_reason: 'none', confidence: 0.9 };
const mal = (cart_ops) => ({ ...base, action: 'reply', intent: 'ready_for_summary', reply: 'Te preparo el resumen', cart_ops,
  order_fields: { merchant_id: 'Don Beto', category: 'comida', payment_method: 'cash', dropoff_reference: 'casa azul', money_mentions: [{ kind: 'tender', evidence: '20 dólares' }] } });
const op = (evidence, mas) => ({ op: 'add', qty: 1, evidence, ...mas });
const salidas = [
  () => ({ ...base, action: 'tools', intent: 'build_order', reply: '', tool_requests: [{ tool: 'search_catalog', query: 'pollo don beto' }, { tool: 'lookup_business', query: 'Don Beto' }, { tool: 'get_merchant', merchant_id: 'Don Beto' }] }),
  () => mal([op('2 pollos', { catalog_item_id: '00000000-0000-0000-0000-0000000fffff' })]),
  () => mal([op('un refresco', { free_text: 'refresco' })]),
  (u) => mal([op('2 pollos', { catalog_item_id: u.resultados_herramientas.at(-1).result.items[0].id })]),
];
const llm = { json: async ({ user }) => { n++; orden.push('IA'); return { salida: salidas.shift()(JSON.parse(user)), modelo: 'sim', version: 'sim' }; }, web: async () => { n++; orden.push('IA internet'); return { error: 'sin_cupo', intentos: [] }; } };
const ctx = { db, llm, canal: crearCanalSim(db), programar: async () => {} };
await procesarEntrada(ctx, { canal: 'sim', id_externo: 'c0', wa_id: '18090000001', tipo: 'location', lat: 18.6160, lng: -68.7080 });
n = 0; orden.length = 0;
await procesarEntrada(ctx, { canal: 'sim', id_externo: 'c1', wa_id: '18090000001', tipo: 'text', texto: 'Mándame 2 pollos y un refresco de Don Beto a la casa azul, pago con 20 dólares' });
console.log(orden.map((x, i) => `${String(i + 1).padStart(2)} ${x}`).join('\n'));
console.log('llamadas externas en el turno:', n, '· último mensaje:', (await real.pool.query(`select payload->>'texto' t from sim_outbox order by created_at desc limit 1`)).rows[0].t.split('\n')[0]);
await real.cerrar();
