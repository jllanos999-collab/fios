// Cloudflare Worker: webhook de WhatsApp, API del panel y el panel mismo.
//   ConversationActor (uno por número): procesa los mensajes de esa persona EN ORDEN, uno a la vez.
//   OrderDispatcher (uno por pedido): temporizador de las oleadas de ofertas (alarm()).
//   Cron cada minuto: barrido (temporizadores perdidos, alarmas sin atender).
// Secretos (wrangler secret put): SUPABASE_SERVICE_KEY, GEMINI_API_KEY, ANTHROPIC_API_KEY (respaldo), WA_TOKEN, WA_VERIFY_TOKEN, WA_APP_SECRET.
import { DurableObject } from 'cloudflare:workers';
import { crearDbPostgrest } from './db/postgrest.js';
import { crearLlmGemini } from './llm.js';
import { crearCanalWhatsApp, firmaValida, leerWebhook } from './canal/whatsapp.js';
import { procesarLote } from './orquestador.js';
import { TAREAS } from './despacho.js';
import { manejarApi } from './api.js';
import { crearAuthSupabase } from './auth.js';
import { crearFotosSupabase } from './fotos.js';
import { barrido, crearAlertador } from './barrido.js';

function crearCtx(env) {
  let usadas = 0;   // llamadas externas de este mensaje: el plan gratis de Cloudflare corta en 50 (ver LLAMADAS_PARA_PENSAR)
  const fetchImpl = (...a) => { usadas++; return fetch(...a); };
  const db = crearDbPostgrest({ url: env.SUPABASE_URL, key: env.SUPABASE_SERVICE_KEY, fetchImpl });
  const canal = crearCanalWhatsApp({ token: env.WA_TOKEN, phoneId: env.WA_PHONE_ID, fetchImpl });
  return {
    db, canal, usadas: () => usadas,
    fotos: crearFotosSupabase({ url: env.SUPABASE_URL, key: env.SUPABASE_SERVICE_KEY, fetchImpl }),
    llm: crearLlmGemini({ key: env.GEMINI_API_KEY, claudeKey: env.ANTHROPIC_API_KEY, fetchImpl }),
    alAlertar: crearAlertador(db, canal),
    programar: async (orderId, ms, tarea = null) => {
      const stub = env.DESPACHO.get(env.DESPACHO.idFromName(orderId));
      await stub.programar(orderId, ms, tarea);
    },
    entrada: (m) => env.CONVERSACION.get(env.CONVERSACION.idFromName(m.wa_id)).entrada(m),
  };
}

// Mensajes seguidos (el pedido y enseguida el pin 📍) se esperan un momento y se atienden juntos, como UN caso.
const ESPERA_MS = 2500;      // silencio que se espera después del último mensaje
const ESPERA_MAX_MS = 8000;  // nunca se espera más que esto desde el primero
export class ConversationActor extends DurableObject {
  constructor(state, env) { super(state, env); this.cola = Promise.resolve(); this.lote = []; this.desde = 0; }
  // Cada mensaje espera un momento. El ÚLTIMO en llegar (o el que agota la espera máxima) atiende todo el lote,
  // dentro de su propia solicitud: así cada lote tiene su propio cupo de llamadas en Cloudflare.
  async entrada(m) {
    let resolver, fallar;
    const yo = { m, p: new Promise((a, b) => { resolver = a; fallar = b; }) };
    Object.assign(yo, { resolver, fallar });
    if (!this.lote.length) this.desde = Date.now();
    this.lote.push(yo);
    await new Promise((r) => setTimeout(r, Math.max(0, Math.min(ESPERA_MS, this.desde + ESPERA_MAX_MS - Date.now()))));
    if (this.lote.includes(yo) && (this.lote.at(-1) === yo || Date.now() - this.desde >= ESPERA_MAX_MS)) {
      const lote = this.lote.splice(0);
      const r = this.cola.then(() => procesarLote(crearCtx(this.env), lote.map((x) => x.m)));
      this.cola = r.catch(() => {});
      try { const rs = await r; lote.forEach((x, k) => x.resolver(rs[k])); } catch (e) { lote.forEach((x) => x.fallar(e)); }
    }
    return yo.p;
  }
}

export class OrderDispatcher extends DurableObject {
  async programar(orderId, ms, tarea = null) {
    const s = this.ctx.storage, tareas = (await s.get('tareas')) ?? [];
    await s.put({ orderId, tareas: tarea && !tareas.includes(tarea) ? [...tareas, tarea] : tareas });
    const actual = await s.getAlarm();
    if (!actual || ms < actual || actual < Date.now()) await s.setAlarm(ms);
  }
  async alarm() {
    const s = this.ctx.storage, g = await s.get(['orderId', 'tareas', 'enCurso']);
    if (!g.get('orderId')) return;
    // Una tarea por alarma (sin tareas: revisar la oleada). Si falla, Cloudflare repite la alarma y se retoma la que estaba en curso
    const [tarea, ...tareas] = [...new Set([g.get('enCurso'), ...(g.get('tareas') ?? [])].filter(Boolean))];
    await s.put({ tareas, enCurso: tarea ?? null });
    await TAREAS[tarea ?? 'oleada'](crearCtx(this.env), g.get('orderId'));
    await s.delete('enCurso');
    if (tareas.length && !(await s.getAlarm())) await s.setAlarm(Date.now());
  }
}

export default {
  async fetch(req, env, ectx) {
    const url = new URL(req.url);
    const ctx = crearCtx(env);

    if (url.pathname === '/webhook/whatsapp') {
      if (req.method === 'GET') {   // verificación de Meta al registrar el webhook
        const ok = url.searchParams.get('hub.mode') === 'subscribe' && env.WA_VERIFY_TOKEN &&
          url.searchParams.get('hub.verify_token') === env.WA_VERIFY_TOKEN;
        return ok ? new Response(url.searchParams.get('hub.challenge')) : new Response('forbidden', { status: 403 });
      }
      const crudo = await req.text();
      const cabecera = req.headers.get('X-Hub-Signature-256');
      if (!(await firmaValida(crudo, cabecera, env.WA_APP_SECRET))) {
        // Se anota el rechazo (sin el contenido) para poder diagnosticar un app secret equivocado
        const motivo = !env.WA_APP_SECRET ? 'falta WA_APP_SECRET en el servidor' : !cabecera ? 'llegó sin firma' : 'la firma no coincide con WA_APP_SECRET';
        ectx.waitUntil(ctx.db.insert('webhook_events', { source: 'whatsapp', external_id: 'rechazo-' + crypto.randomUUID(), kind: 'rechazado',
          payload: { bytes: crudo.length }, error: motivo }).catch(() => {}));
        return new Response('bad signature', { status: 401 });
      }
      const { mensajes, estados } = leerWebhook(JSON.parse(crudo));
      // Meta exige 200 rápido: el trabajo sigue en segundo plano, ordenado por número
      ectx.waitUntil((async () => {
        for (const { m, mediaId } of mensajes) if (mediaId) m.media = await ctx.canal.descargarMedia(mediaId).catch(() => null);
        // todos a la vez (en orden): si vienen juntos, el actor de esa conversación los atiende juntos
        await Promise.all(mensajes.map(({ m }) => ctx.entrada(m).catch(() => {})));
        for (const s of estados) await ctx.db.update('messages', { wamid: s.wamid }, { delivery_status: s.estado }).catch(() => {});
      })());
      return new Response('ok');
    }

    if (url.pathname.startsWith('/api/')) {
      const auth = crearAuthSupabase({ url: env.SUPABASE_URL, anonKey: env.SUPABASE_ANON_KEY, db: ctx.db });
      const r = await manejarApi(ctx, req, { auth, origenes: (env.PANEL_ORIGENES ?? '').split(',').map((s) => s.trim()).filter(Boolean) });
      if (env.VERSION) r.headers.set('X-Version', env.VERSION);   // así el panel abierto sabe que se publicó otra versión
      return r;
    }
    if (url.pathname === '/salud') return new Response('ok');
    if (url.pathname === '/config.js') {   // el panel servido por el Worker entra con Supabase Auth (valores públicos)
      const cfg = { api: '', supabaseUrl: env.SUPABASE_URL ?? '', supabaseAnonKey: env.SUPABASE_ANON_KEY ?? '', version: env.VERSION ?? '' };
      return new Response(`window.DESPACHO_CONFIG = ${JSON.stringify(cfg)};\n`, { headers: { 'Content-Type': 'text/javascript; charset=utf-8', 'Cache-Control': 'no-store' } });
    }
    return env.ASSETS ? env.ASSETS.fetch(req) : new Response('not found', { status: 404 });
  },

  async scheduled(_evento, env, ectx) {
    ectx.waitUntil(barrido(crearCtx(env)));
  },
};
