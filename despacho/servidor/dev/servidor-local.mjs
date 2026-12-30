// Servidor local: Postgres local + panel, sin Cloudflare, Supabase ni WhatsApp.
//   npm run dev                       → http://127.0.0.1:8787  (token del panel: el que imprime al arrancar)
//   GEMINI_API_KEY=... npm run dev    → con IA real (la clave solo como variable de entorno, nunca en archivos)
// Sin clave, la IA responde "no disponible" y todo lo que no sea botón se escala a humano (útil para probar alarmas).
// Para mandar un mensaje como si fuera un teléfono y leer lo que se le respondió (solo existe aquí, en local):
//   curl -H "Authorization: Bearer TOKEN" -d '{"wa_id":"18095550001","tipo":"text","texto":"hola"}' http://127.0.0.1:8787/sim/entrada
//   curl -H "Authorization: Bearer TOKEN" http://127.0.0.1:8787/sim/bandeja
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import { randomBytes } from 'node:crypto';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { prepararDb } from './preparar-db.mjs';
import { crearDbPg } from './pg-db.mjs';
import { crearCanalSim } from './canal-prueba.mjs';
import { crearLlmGemini } from '../src/llm.js';
import { procesarEntrada } from '../src/orquestador.js';
import { TAREAS } from '../src/despacho.js';
import { manejarApi } from '../src/api.js';
import { crearAuthDev } from '../src/auth.js';
import { crearFotosMemoria } from '../src/fotos.js';
import { barrido, crearAlertador } from '../src/barrido.js';

const PUERTO = Number(process.env.PORT ?? 8787);
const PANEL = fileURLToPath(new URL('../../panel/', import.meta.url));
const TOKEN = process.env.DEV_TOKEN ?? randomBytes(12).toString('hex');

const cfg = await prepararDb(process.env.DB_NOMBRE ?? 'despacho_local', { recrear: process.env.RECREAR === '1' });
const db = crearDbPg(cfg);
const canal = crearCanalSim(db);
const llm = process.env.GEMINI_API_KEY ? crearLlmGemini({ key: process.env.GEMINI_API_KEY })
  : { json: async () => ({ error: 'sin_clave_gemini', version: '-' }) };

const colas = new Map();   // igual que ConversationActor: un mensaje a la vez por número
const timers = new Map();
const fotos = crearFotosMemoria();
const ctx = {
  db, canal, llm, fotos, alAlertar: crearAlertador(db, canal),
  programar: async (orderId, ms, tarea = 'oleada') => {
    const k = orderId + tarea;
    clearTimeout(timers.get(k));
    timers.set(k, setTimeout(() => TAREAS[tarea](ctx, orderId).catch((e) => console.error('temporizador', tarea, e)), Math.max(0, ms - Date.now())));
  },
  entrada: (m) => {
    const r = (colas.get(m.wa_id) ?? Promise.resolve()).then(() => procesarEntrada(ctx, m));
    colas.set(m.wa_id, r.catch(() => {}));
    return r;
  },
};
setInterval(() => barrido(ctx).catch((e) => console.error('barrido', e)), 30_000);

const TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.webmanifest': 'application/manifest+json', '.mp3': 'audio/mpeg', '.wav': 'audio/wav' };
const auth = crearAuthDev({ token: TOKEN, user_id: '00000000-0000-0000-0000-00000000f001' });

async function telefonoDePrueba(req, url) {
  if (!(await auth(req))) return Response.json({ error: 'no_autorizado' }, { status: 401 });
  if (url.pathname === '/sim/bandeja') return Response.json(await db.select('sim_outbox', { order: 'id.desc', limit: 50 }));
  if (url.pathname !== '/sim/entrada' || req.method !== 'POST') return Response.json({ error: 'NOT_FOUND' }, { status: 404 });
  return Response.json(await ctx.entrada({ tipo: 'text', ...(await req.json()), canal: 'sim', id_externo: randomBytes(8).toString('hex') }));
}

http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, `http://127.0.0.1:${PUERTO}`);
    if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/sim/')) {
      const chunks = [];
      for await (const c of req) chunks.push(c);
      const pedido = new Request(url, { method: req.method, headers: req.headers,
        body: ['GET', 'HEAD', 'OPTIONS'].includes(req.method) ? undefined : Buffer.concat(chunks) });
      const r = url.pathname.startsWith('/sim/') ? await telefonoDePrueba(pedido, url)
        : await manejarApi(ctx, pedido, { auth, origenes: [`http://127.0.0.1:${PUERTO}`, 'https://localhost'] });
      res.writeHead(r.status, Object.fromEntries(r.headers));
      return res.end(Buffer.from(await r.arrayBuffer()));
    }
    if (url.pathname.startsWith('/fotos/')) {
      const f = fotos.archivos.get(url.pathname.slice(7));
      res.writeHead(f ? 200 : 404, { 'Content-Type': f?.mime ?? 'text/plain' }); return res.end(f?.bytes);
    }
    let ruta = normalize(decodeURIComponent(url.pathname)).replace(/^(\.\.[/\\])+/, '');
    if (ruta.endsWith('/')) ruta += 'index.html';
    const archivo = join(PANEL, ruta);
    if (!archivo.startsWith(PANEL)) { res.writeHead(403); return res.end(); }
    const datos = await readFile(archivo).catch(() => null);
    if (!datos) { res.writeHead(404); return res.end('no encontrado'); }
    res.writeHead(200, { 'Content-Type': TIPOS[extname(archivo)] ?? 'application/octet-stream', 'Cache-Control': 'no-store' });
    res.end(datos);
  } catch (e) {
    console.error(e);
    res.writeHead(500); res.end('error');
  }
}).listen(PUERTO, '127.0.0.1', () => {
  console.log(`Panel local: http://127.0.0.1:${PUERTO}/  ·  token: ${TOKEN}  ·  base: ${cfg.database}  ·  IA: ${process.env.GEMINI_API_KEY ? 'Gemini' : 'apagada'}`);
});
