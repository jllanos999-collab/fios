// Cuenta las llamadas externas (base de datos + IA + WhatsApp) de un turno típico de cliente.
// En Cloudflare cada una es una "subrequest": el plan gratis permite 50 por solicitud.
// Uso: node dev/contar-llamadas.mjs   (requiere el Postgres de pruebas)
import { prepararDb, configPg } from './preparar-db.mjs';
import { crearDbPg } from './pg-db.mjs';
import { crearCanalSim } from '../src/canal/sim.js';
import { procesarEntrada } from '../src/orquestador.js';

await prepararDb('despacho_conteo');
const real = crearDbPg(configPg('despacho_conteo'));
let n = 0; const det = {};
const db = new Proxy(real, { get: (o, k) => (typeof o[k] === 'function' && k !== 'cerrar' ? (...a) => { n++; const c = k + ' ' + a[0]; det[c] = (det[c] ?? 0) + 1; return o[k](...a); } : o[k]) });
const salidas = [
  { action: 'tools', intent: 'build_order', reply: '', need_human: false, need_human_reason: 'none', confidence: 0.9,
    tool_requests: [{ tool: 'search_catalog', query: 'Little Caesars' }, { tool: 'lookup_business', query: 'Little Caesars' }] },
  { action: 'reply', intent: 'build_order', reply: 'Te lo compramos como mandado 🛵 ¿Tu referencia?', need_human: false, need_human_reason: 'none', confidence: 0.9,
    cart_ops: [{ op: 'add', qty: 1, free_text: 'pizza', evidence: 'una pizza de little caesars' }],
    order_fields: { category: 'mandados', pickup_text: 'Little Caesars' } },
];
const llm = { json: async () => { n++; return { salida: salidas.shift(), modelo: 'sim', version: 'sim' }; }, web: async () => { n++; return { error: 'sin_cupo', intentos: [] }; } };
const canal = crearCanalSim(db);
const ctx = { db, llm, canal, programar: async () => {} };
await procesarEntrada(ctx, { canal: 'sim', id_externo: 'c1', wa_id: '18090000001', tipo: 'text', texto: 'comprame una pizza de little caesars' });
console.log('llamadas externas en el turno:', n);
console.log(Object.entries(det).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${v}  ${k}`).join('\n'));
await real.cerrar();
