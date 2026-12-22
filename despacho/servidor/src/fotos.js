// Fotos del catálogo: guardar, que la IA las mire ANTES de usarlas, y enviarlas al cliente.
// ctx.fotos = almacén { subir(ruta, bytes, mime), leer(ruta) → bytes, borrar(ruta), url(ruta) }
import { validar } from '../../ia/lib/esquema.js';
import { leerMenusPendientes } from './menus.js';
import { esquemaDe } from './llm.js';
import { ajuste, ahoraIso, enviar, enviarImagenes, formatear, registrarIA } from './base.js';

const BUCKET = 'catalogo';
const MAX_BYTES = 3 * 1024 * 1024;       // el panel ya las achica; WhatsApp acepta hasta 5 MB
const REINTENTO_MS = 10 * 60e3;          // si la IA no estaba disponible, se vuelve a mirar
export const MAX_FOTOS = 3;              // por mensaje

// ---------------------------------------------------------------- almacenes
export function crearFotosSupabase({ url, key, fetchImpl = fetch }) {
  const base = new URL(/^https?:\/\//.test(url) ? url : 'https://' + url).origin + '/storage/v1/object/';
  const h = { apikey: key, Authorization: 'Bearer ' + key };
  const pedir = async (ruta, op) => {
    const r = await fetchImpl(base + ruta, { ...op, signal: AbortSignal.timeout(20000) });
    if (!r.ok) throw new Error('PHOTO_STORAGE_FAILED: ' + r.status + ' ' + (await r.text().catch(() => '')).slice(0, 160));
    return r;
  };
  return {
    url: (ruta) => `${base}public/${BUCKET}/${ruta}`,
    subir: (ruta, bytes, mime) => pedir(`${BUCKET}/${ruta}`, { method: 'POST', body: bytes, headers: { ...h, 'Content-Type': mime, 'Cache-Control': 'max-age=31536000' } }),
    borrar: (ruta) => pedir(`${BUCKET}/${ruta}`, { method: 'DELETE', headers: h }),
    leer: async (ruta) => new Uint8Array(await (await pedir(`${BUCKET}/${ruta}`, { headers: h })).arrayBuffer()),
  };
}
// Para pruebas y el servidor local
export function crearFotosMemoria(prefijo = '/fotos/') {
  const m = new Map();
  return { archivos: m, url: (r) => prefijo + r, subir: async (r, bytes, mime) => { m.set(r, { bytes, mime }); }, borrar: async (r) => { m.delete(r); },
    leer: async (r) => { if (!m.has(r)) throw new Error('PHOTO_STORAGE_FAILED: 404'); return m.get(r).bytes; } };
}

// El tipo sale del contenido, no de lo que diga el navegador
export const tipoReal = (b) => (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff ? 'image/jpeg'
  : b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47 ? 'image/png' : null);
function deBase64(s) {
  try { return Uint8Array.from(atob(String(s ?? '')), (c) => c.charCodeAt(0)); } catch { throw new Error('PHOTO_BAD_FORMAT'); }
}
export function aBase64(bytes) {
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

// ---------------------------------------------------------------- panel
async function itemDe(ctx, id) {
  const [i] = await ctx.db.select('catalog_items', { where: { id }, limit: 1 });
  if (!i) throw new Error('NOT_FOUND');
  return i;
}
const SIN_FOTO = { image_path: null, image_status: null, image_info: null, image_checked_at: null };
export const conUrl = (ctx, i) => ({ ...i, image_url: i.image_path ? ctx.fotos.url(i.image_path) : null });

export function leerImagen(base64) {
  if (String(base64 ?? '').length > MAX_BYTES * 1.4) throw new Error('PHOTO_TOO_BIG');
  const bytes = deBase64(base64), mime = tipoReal(bytes);
  if (!mime) throw new Error('PHOTO_BAD_FORMAT');
  if (bytes.length > MAX_BYTES) throw new Error('PHOTO_TOO_BIG');
  return { bytes, mime };
}
export async function guardarFoto(ctx, id, base64) {
  const { bytes, mime } = leerImagen(base64);
  const antes = await itemDe(ctx, id);
  const ruta = `${antes.merchant_id}/${id}-${crypto.randomUUID().slice(0, 8)}.${mime === 'image/png' ? 'png' : 'jpg'}`;
  await ctx.fotos.subir(ruta, bytes, mime);
  // Queda "pendiente" desde ya: si algo se corta aquí, el barrido la termina de mirar
  const [item] = await ctx.db.update('catalog_items', { id }, { image_path: ruta, image_status: 'pendiente', image_info: null, image_checked_at: ahoraIso(ctx) });
  if (antes.image_path) await ctx.fotos.borrar(antes.image_path).catch(() => {});
  return mirarFoto(ctx, item, bytes);
}
export async function quitarFoto(ctx, id) {
  const i = await itemDe(ctx, id);
  const [r] = await ctx.db.update('catalog_items', { id }, SIN_FOTO);
  if (i.image_path) await ctx.fotos.borrar(i.image_path).catch(() => {});
  return r;
}
// Una persona la vio y dice que sí es: solo vale si la IA ya la miró (el bot necesita saber qué muestra)
export async function aprobarFoto(ctx, id, quien) {
  const i = await itemDe(ctx, id);
  if (i.image_status !== 'revisar' || !i.image_info?.descripcion) throw new Error('PHOTO_NOT_REVIEWED');
  return (await ctx.db.update('catalog_items', { id, image_path: i.image_path }, { image_status: 'lista', image_info: { ...i.image_info, aprobada_por: quien } }))[0] ?? itemDe(ctx, id);
}

// ---------------------------------------------------------------- la IA mira la foto
const MOTIVOS = {
  otra_cosa: 'No parece ser este producto', dudosa: 'No se puede saber si es este producto', precio: 'En la foto se lee un precio (puede no coincidir con el del catálogo)',
  calidad: 'Se ve borrosa, oscura o cortada', inapropiada: 'Tiene contenido que no se debe enviar',
};
export async function mirarFoto(ctx, item, bytes) {
  bytes ??= await ctx.fotos.leer(item.image_path);
  const [comercio] = await ctx.db.select('merchants', { where: { id: item.merchant_id }, limit: 1 });
  const r = await ctx.llm.json({ agente: 'foto', adjuntos: [{ mime: tipoReal(bytes) ?? 'image/jpeg', base64: aBase64(bytes) }],
    user: JSON.stringify({ producto: item.name, descripcion: item.description ?? '', comercio: comercio?.name ?? '' }) });
  const s = r.salida, valida = !r.error && !validar(esquemaDe('foto'), s).length && !!s.description.trim();
  await registrarIA(ctx, { agente: 'foto', r, valida, motivos: valida ? [] : [r.error ?? 'esquema'] });
  const cambios = { image_checked_at: ahoraIso(ctx) };
  if (valida) {
    const m = [s.inappropriate && 'inapropiada', s.matches === 'no' && 'otra_cosa', s.matches === 'unsure' && 'dudosa', s.shows_price && 'precio', s.quality === 'poor' && 'calidad'].filter(Boolean);
    cambios.image_status = m.length ? 'revisar' : 'lista';
    cambios.image_info = { descripcion: s.description.trim(), texto: s.visible_text ?? '', motivos: m.map((x) => MOTIVOS[x]), modelo: r.modelo };
  }
  // Solo si sigue siendo la misma foto del mismo producto (pudo cambiar mientras la IA miraba)
  const [f] = await ctx.db.update('catalog_items', { id: item.id, image_path: item.image_path, name: item.name }, cambios);
  return f ?? itemDe(ctx, item.id);
}
// Barrido: una foto pendiente por minuto como mucho
export async function mirarPendientes(ctx) {
  if (!ctx.fotos) return 0;
  const limite = new Date(Date.parse(ahoraIso(ctx)) - REINTENTO_MS).toISOString();
  const [i] = await ctx.db.select('catalog_items', { where: { image_status: 'pendiente', image_checked_at: ['lt', limite] }, order: 'image_checked_at.asc', limit: 1 });
  if (!i) return leerMenusPendientes(ctx, limite);
  // Se marca antes de mirar: si falla, le toca a otra y esta espera su turno
  await ctx.db.update('catalog_items', { id: i.id }, { image_checked_at: ahoraIso(ctx) });
  await mirarFoto(ctx, i);
  return 1;
}

// ---------------------------------------------------------------- cliente
export const PIDE_FOTO = /(?<!\p{L})(fotos?|fotico|im[aá]gen(es)?)(?!\p{L})/iu;
const PIDE = /(?<!\p{L})(tienen?|tienes|hay|m[aá]nd[ae](me|nme|n)?|env[ií][ae](me|nme|n)?|p[aá]s[ae](me|nme|n)?|ens[eé][ñn][ae](me|nme|n)?|mu[eé]str[ae](me|nme|n)?|quiero ver|puedo ver|ver|d[aá]me|a ver|podr[ií]as?|puedes?)(?!\p{L})/iu;
export const pideFoto = (t) => PIDE_FOTO.test(t ?? '') && PIDE.test(t ?? '');
// "aquí tienes la foto", "te mando la imagen": afirma que la foto va en este mensaje
export const prometeFoto = (t) => /(aqu[ií]|ah[ií]|te (la |las )?(mando|env[ií]o|paso|dejo|muestro|ense[ñn]o)|mira|👇)[^.!?\n]{0,40}(?<!\p{L})(fotos?|im[aá]gen(es)?)(?!\p{L})|(?<!\p{L})(fotos?|im[aá]gen(es)?)[^.!?\n]{0,25}(aqu[ií]|👇|abajo)/iu.test(t ?? '') && !/si (quieres|gustas|deseas)|quieres que|(?<!\p{L})no (tengo|tenemos|hay)[^.!?\n]{0,30}(fotos?|im[aá]gen)/iu.test(t ?? '');

// De los ids que propuso la IA, los que de verdad se pueden enviar (vistos en herramientas, disponibles y foto 'lista')
export async function fotosEnviables(ctx, ids, vistos) {
  const u = [...new Set(ids ?? [])].filter((id) => vistos.has(id));
  if (!u.length || !ctx.fotos) return [];
  const items = await ctx.db.select('catalog_items', { where: { id: ['in', u] } });
  return u.map((id) => items.find((i) => i.id === id)).filter((i) => i?.image_status === 'lista' && i.image_path && i.is_available).slice(0, MAX_FOTOS);
}
export async function enviarFotos(ctx, conv, items) {
  const dias = Number(await ajuste(ctx, 'price_stale_days', 7));
  const fallo = await enviarImagenes(ctx, conv, items.map((i) => {
    const viejo = Date.parse(ahoraIso(ctx)) - Date.parse(i.last_verified_at) > dias * 864e5;
    const pie = `*${i.name}* — ${formatear(Number(i.price_minor), i.currency)}${viejo ? ' (precio de referencia)' : ''}`;
    return { imagen: { url: ctx.fotos.url(i.image_path), item_id: i.id }, texto: pie };
  }));
  if (fallo) await enviar(ctx, conv, { texto: 'No pude mandarte la foto ahora mismo 🙏 Si quieres, seguimos con tu pedido.' });
}
