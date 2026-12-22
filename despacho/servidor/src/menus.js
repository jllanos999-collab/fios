// Menús en foto: varias imágenes por comercio. La IA lee cada una antes de poder enviarla; los precios quedan en la foto
// (lo que se pide de ahí se cobra por el ticket de caja, nunca por un número leído por la IA).
import { validar } from '../../ia/lib/esquema.js';
import { esquemaDe } from './llm.js';
import { aBase64, leerImagen, tipoReal } from './fotos.js';
import { ahoraIso, enviar, enviarImagenes, registrarIA } from './base.js';

const MAX_MENUS = 6;   // por comercio: se envían todas en un mismo turno
const MOTIVOS = { no_menu: 'No parece un menú', calidad: 'Buena parte no se puede leer', otro_negocio: 'Se lee el nombre de otro negocio',
  inapropiada: 'Tiene contenido que no se debe enviar', vacio: 'La IA no pudo leer ningún producto' };
export const menuConUrl = (ctx, m) => ({ ...m, image_url: ctx.fotos.url(m.image_path) });

async function menuDe(ctx, id) {
  const [m] = await ctx.db.select('merchant_menus', { where: { id }, limit: 1 });
  if (!m) throw new Error('NOT_FOUND');
  return m;
}
export const menusDe = (ctx, comercio) => ctx.db.select('merchant_menus', { where: { merchant_id: comercio }, order: 'created_at.asc', limit: 50 });

export async function agregarMenu(ctx, comercio, base64) {
  const { bytes, mime } = leerImagen(base64);
  if (!(await ctx.db.select('merchants', { where: { id: comercio }, limit: 1 })).length) throw new Error('NOT_FOUND');
  if ((await menusDe(ctx, comercio)).length >= MAX_MENUS) throw new Error('MENU_LIMIT');
  const ruta = `${comercio}/menu-${crypto.randomUUID().slice(0, 13)}.${mime === 'image/png' ? 'png' : 'jpg'}`;
  await ctx.fotos.subir(ruta, bytes, mime);
  const [m] = await ctx.db.insert('merchant_menus', { merchant_id: comercio, image_path: ruta, image_checked_at: ahoraIso(ctx) });
  return leerMenu(ctx, m, bytes);
}
export async function quitarMenu(ctx, id) {
  const m = await menuDe(ctx, id);
  await ctx.db.borrar('merchant_menus', { id });
  await ctx.fotos.borrar(m.image_path).catch(() => {});
}
export async function aprobarMenu(ctx, id, quien) {
  const m = await menuDe(ctx, id);
  if (m.image_status !== 'revisar') throw new Error('PHOTO_NOT_REVIEWED');
  return (await ctx.db.update('merchant_menus', { id }, { image_status: 'lista', image_info: { ...m.image_info, aprobada_por: quien } }))[0];
}

// "Pizzas: Pepperoni (personal, familiar); Hawaiana | Bebidas: Refresco"
function textoDe(items) {
  const s = new Map();
  for (const i of items) { const k = i.section?.trim() || ''; s.set(k, [...(s.get(k) ?? []), i.name.trim() + (i.detail?.trim() ? ` (${i.detail.trim()})` : '')]); }
  return [...s].map(([k, v]) => (k ? k + ': ' : '') + v.join('; ')).join(' | ');
}
export async function leerMenu(ctx, menu, bytes) {
  bytes ??= await ctx.fotos.leer(menu.image_path);
  const [c] = await ctx.db.select('merchants', { where: { id: menu.merchant_id }, limit: 1 });
  const r = await ctx.llm.json({ agente: 'menu', user: JSON.stringify({ comercio: c?.name ?? '' }),
    adjuntos: [{ mime: tipoReal(bytes) ?? 'image/jpeg', base64: aBase64(bytes) }] });
  const s = r.salida;
  if (Array.isArray(s?.items)) s.items = s.items.filter((i) => i?.name?.trim()).slice(0, 150);
  const valida = !r.error && !validar(esquemaDe('menu'), s).length;
  await registrarIA(ctx, { agente: 'menu', r, valida, motivos: valida ? [] : [r.error ?? 'esquema'] });
  const cambios = { image_checked_at: ahoraIso(ctx) };
  if (valida) {
    const m = [s.inappropriate && 'inapropiada', !s.is_menu && 'no_menu', s.is_menu && !s.items.length && 'vacio', s.other_business && 'otro_negocio', s.quality === 'poor' && 'calidad'].filter(Boolean);
    Object.assign(cambios, { title: s.title.trim() || 'Menú', texto: textoDe(s.items), image_status: m.length ? 'revisar' : 'lista',
      image_info: { descripcion: s.summary.trim(), productos: s.items.length, motivos: m.map((x) => MOTIVOS[x]), modelo: r.modelo } });
  }
  return (await ctx.db.update('merchant_menus', { id: menu.id }, cambios))[0] ?? menu;
}
// Barrido: si la IA no estaba cuando se subió
export async function leerMenusPendientes(ctx, limite) {
  const [m] = await ctx.db.select('merchant_menus', { where: { image_status: 'pendiente', image_checked_at: ['lt', limite] }, order: 'image_checked_at.asc', limit: 1 });
  if (!m) return 0;
  await ctx.db.update('merchant_menus', { id: m.id }, { image_checked_at: ahoraIso(ctx) });
  await leerMenu(ctx, m);
  return 1;
}

// ---------------------------------------------------------------- cliente
export const NOMBRA_MENU = /(?<!\p{L})(men[uú]s?|la carta)(?!\p{L})/iu;
export const prometeMenu = (t) => /(aqu[ií]|ah[ií]|te (lo |los )?(mando|env[ií]o|paso|dejo|muestro)|mira|👇)[^.!?\n]{0,40}(?<!\p{L})(men[uú]s?|la carta)(?!\p{L})/iu.test(t ?? '')
  && !/si (quieres|gustas|deseas)|quieres que|(?<!\p{L})no (tengo|tenemos|hay)[^.!?\n]{0,30}(men[uú]|carta)/iu.test(t ?? '');

export async function menusEnviables(ctx, comercio, vistos) {
  if (!ctx.fotos || !comercio || !vistos.has(comercio)) return [];
  return (await ctx.db.select('merchant_menus', { where: { merchant_id: comercio, image_status: 'lista' }, order: 'created_at.asc', limit: MAX_MENUS }));
}
export async function enviarMenus(ctx, conv, menus, nombre) {
  const fallo = await enviarImagenes(ctx, conv, menus.map((m, i) => ({ imagen: { url: ctx.fotos.url(m.image_path), menu_id: m.id },
    texto: `📋 *${nombre}* — ${m.title}${menus.length > 1 ? ` (${i + 1} de ${menus.length})` : ''}` })));
  if (fallo) await enviar(ctx, conv, { texto: 'No pude mandarte el menú completo ahora mismo 🙏 Si me dices qué quieres, seguimos con tu pedido.' });
}
