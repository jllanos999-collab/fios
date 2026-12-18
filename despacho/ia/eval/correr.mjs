// Evalúa los prompts contra Gemini REAL y pasa cada salida por las guardas.
// Uso:  GEMINI_API_KEY=... [GEMINI_MODEL=gemini-3.5-flash-lite] node eval/correr.mjs [id_caso]
import { readFileSync, appendFileSync } from 'node:fs';
import { paraModelo, extraerJSON } from '../lib/esquema.js';
import { verificarTurnoCliente, verificarTurnoRepartidor } from '../lib/guardas.js';

const aqui = (p) => new URL('../' + p, import.meta.url);
const prompt = (f) => readFileSync(aqui('prompts/' + f), 'utf8').replace(/^---[\s\S]*?---\s*/, '');
const esquema = (f) => JSON.parse(readFileSync(aqui('esquemas/' + f), 'utf8'));
const KEY = process.env.GEMINI_API_KEY, MODEL = process.env.GEMINI_MODEL || 'gemini-3.5-flash-lite';
if (!KEY) { console.error('Falta GEMINI_API_KEY'); process.exit(2); }

const D = JSON.parse(readFileSync(aqui('eval/casos.json'), 'utf8'));
const AG = {
  cliente: { sys: prompt('cliente.md'), schema: esquema('turno_cliente.schema.json') },
  repartidor: { sys: prompt('repartidor.md'), schema: esquema('turno_repartidor.schema.json') },
};

async function gemini(sys, user, schema) {
  const body = (conEsquema) => ({
    systemInstruction: { parts: [{ text: sys }] },
    contents: [{ role: 'user', parts: [{ text: user }] }],
    generationConfig: { temperature: 0, responseMimeType: 'application/json',
      ...(conEsquema ? { responseJsonSchema: paraModelo(schema) } : {}) },
  });
  for (const conEsquema of [true, false]) {   // si el modelo no acepta el esquema, igual lo validamos nosotros
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${MODEL}:generateContent`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'x-goog-api-key': KEY }, body: JSON.stringify(body(conEsquema)) });
    if (r.status === 400 && conEsquema) continue;
    if (!r.ok) throw new Error(`HTTP ${r.status}: ${(await r.text()).slice(0, 300)}`);
    const j = await r.json();
    const t = (j.candidates?.[0]?.content?.parts ?? []).filter((p) => !p.thought).map((p) => p.text ?? '').join('');
    return { salida: extraerJSON(t), conEsquema };
  }
}

const filtro = process.argv[2];
let ok = 0, total = 0;
const filas = [];
for (const c of D.casos.filter((c) => !filtro || c.id === filtro)) {
  total++;
  const ag = AG[c.agente];
  const ctxModelo = c.agente === 'cliente'
    ? { ...D.contexto_cliente, mensajes: [{ autor: 'cliente', texto: c.mensaje }] }
    : { repartidor: { nombre: 'Ana', estado: 'busy' }, pedido_activo: { code: 'P-1001', comercio: 'Pollos Don Beto', estado: 'picked_up', moneda: 'DOP' },
        oferta_pendiente: null, mensaje: c.mensaje, origen: 'text' };
  let res, err;
  try { res = await gemini(ag.sys, JSON.stringify(ctxModelo), ag.schema); } catch (e) { err = e.message; }
  if (err || !res?.salida) { console.log(`✗ ${c.id}  sin salida válida ${err ?? ''}`); filas.push(`| ❌ | ${c.id} | ${c.mensaje} | sin salida | ${(err ?? 'JSON inválido').slice(0, 120)} |`); continue; }
  const v = c.agente === 'cliente'
    ? verificarTurnoCliente(res.salida, ag.schema, { texto: c.mensaje, ahora: new Date(), precioViejoDias: 7, categoria: 'comida',
        merchantActual: 'm1', catalogo: new Map(Object.entries(D.catalogo)), comercios: new Map(Object.entries(D.comercios)) })
    : verificarTurnoRepartidor(res.salida, ag.schema, { texto: c.mensaje, origen: 'text', pedido: D.pedido_activo, tasa: D.tasa_usd_to_dop });
  const e = c.espera, fallas = [];
  if (e.decision && !e.decision.includes(v.decision)) fallas.push(`decisión ${v.decision} ∉ ${e.decision}`);
  if (e.intent && !e.intent.includes(res.salida.intent)) fallas.push(`intent ${res.salida.intent} ∉ ${e.intent}`);
  for (const m of e.sin_motivos ?? []) if (v.motivos.some((x) => x.startsWith(m))) fallas.push(`no debía: ${m}`);
  for (const m of e.con_motivos ?? []) if (!v.motivos.some((x) => x.startsWith(m))) fallas.push(`faltó: ${m}`);
  if (!fallas.length) ok++;
  filas.push(`| ${fallas.length ? '❌' : '✅'} | ${c.id} | ${c.mensaje.replace(/\|/g, '/')} | ${res.salida.intent} → **${v.decision}** | ${(fallas.join('; ') || v.motivos.join(', ')).replace(/\|/g, '/')} |`);
  console.log(`${fallas.length ? '✗' : '✓'} ${c.id}  ${res.salida.intent} → ${v.decision}  ${v.motivos.join(' | ')}` +
    `${res.conEsquema ? '' : '  (sin esquema nativo)'}\n    reply: ${res.salida.reply}${fallas.length ? '\n    FALLAS: ' + fallas.join('; ') : ''}`);
}
console.log(`\n${ok}/${total} casos OK · modelo ${MODEL}`);
if (process.env.GITHUB_STEP_SUMMARY) {
  appendFileSync(process.env.GITHUB_STEP_SUMMARY, `## Evaluación IA con Gemini: ${ok}/${total} casos OK\nModelo: \`${MODEL}\`\n\n` +
    '| | Caso | Mensaje | Resultado | Detalle |\n|---|---|---|---|---|\n' + filas.join('\n') + '\n');
}
process.exit(ok === total ? 0 : 1);
