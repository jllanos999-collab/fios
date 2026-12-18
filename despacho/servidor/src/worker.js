// Cloudflare Worker: webhook de WhatsApp, API del panel y simulador.
//   ConversationActor (uno por número): procesa los mensajes de esa persona EN ORDEN, uno a la vez.
//   OrderDispatcher (uno por pedido): temporizador de las oleadas de ofertas (alarm()).
//   Cron cada minuto: barrido (temporizadores perdidos, alarmas sin atender).
// Secretos (wrangler secret put): SUPABASE_SERVICE_KEY, GEMINI_API_KEY, WA_TOKEN, WA_VERIFY_TOKEN, WA_APP_SECRET.
import { DurableObject } from 'cloudflare:workers';
import { crearDbPostgrest } from './db/postgrest.js';
import { crearLlmGemini } from './llm.js';
import { crearCanalSim, crearCanalMixto } from './canal/sim.js';
import { crearCanalWhatsApp, firmaValida, leerWebhook } from './canal/whatsapp.js';
import { procesarEntrada } from './orquestador.js';
import { alTemporizador } from './despacho.js';
import { manejarApi } from './api.js';
import { crearAuthSupabase } from './auth.js';
import { barrido, crearAlertador } from './barrido.js';

function crearCtx(env) {
  const db = crearDbPostgrest({ url: env.SUPABASE_URL, key: env.SUPABASE_SERVICE_KEY });
  const wa = env.CANAL === 'whatsapp' ? crearCanalWhatsApp({ token: env.WA_TOKEN, phoneId: env.WA_PHONE_ID }) : null;
  const canal = wa ? crearCanalMixto(db, wa) : crearCanalSim(db);
  return {
    db, canal, wa,
    llm: crearLlmGemini({ key: env.GEMINI_API_KEY }),
    alAlertar: crearAlertador(db, canal),
    programar: async (orderId, ms) => {
      const stub = env.DESPACHO.get(env.DESPACHO.idFromName(orderId));
      await stub.programar(orderId, ms);
    },
    entrada: (m) => env.CONVERSACION.get(env.CONVERSACION.idFromName(m.wa_id)).entrada(m),
  };
}

export class ConversationActor extends DurableObject {
  constructor(state, env) { super(state, env); this.cola = Promise.resolve(); }
  entrada(m) {
    const r = this.cola.then(() => procesarEntrada(crearCtx(this.env), m));
    this.cola = r.catch(() => {});
    return r;
  }
}

export class OrderDispatcher extends DurableObject {
  async programar(orderId, ms) {
    await this.ctx.storage.put('orderId', orderId);
    const actual = await this.ctx.storage.getAlarm();
    if (!actual || ms < actual || actual < Date.now()) await this.ctx.storage.setAlarm(ms);
  }
  async alarm() {
    const orderId = await this.ctx.storage.get('orderId');
    if (orderId) await alTemporizador(crearCtx(this.env), orderId);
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
        for (const { m, mediaId } of mensajes) {
          if (mediaId && ctx.wa) m.media = await ctx.wa.descargarMedia(mediaId).catch(() => null);
          await ctx.entrada(m);
        }
        for (const s of estados) await ctx.db.update('messages', { wamid: s.wamid }, { delivery_status: s.estado }).catch(() => {});
      })());
      return new Response('ok');
    }

    if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/sim/')) {
      if (url.pathname.startsWith('/sim/') && env.CANAL === 'whatsapp' && env.SIMULADOR !== 'si') return new Response('simulador apagado', { status: 404 });
      const auth = crearAuthSupabase({ url: env.SUPABASE_URL, anonKey: env.SUPABASE_ANON_KEY, db: ctx.db });
      return manejarApi(ctx, req, { auth, origenes: (env.PANEL_ORIGENES ?? '').split(',').map((s) => s.trim()).filter(Boolean) });
    }
    if (url.pathname === '/salud') return new Response('ok');
    if (url.pathname === '/config.js') {   // el panel servido por el Worker entra con Supabase Auth (valores públicos)
      const cfg = { api: '', supabaseUrl: env.SUPABASE_URL ?? '', supabaseAnonKey: env.SUPABASE_ANON_KEY ?? '' };
      return new Response(`window.DESPACHO_CONFIG = ${JSON.stringify(cfg)};\n`, { headers: { 'Content-Type': 'text/javascript; charset=utf-8', 'Cache-Control': 'no-store' } });
    }
    return env.ASSETS ? env.ASSETS.fetch(req) : new Response('not found', { status: 404 });
  },

  async scheduled(_evento, env, ectx) {
    ectx.waitUntil(barrido(crearCtx(env)));
  },
};
