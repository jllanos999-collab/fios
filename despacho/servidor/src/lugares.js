// Negocios que NO están en nuestra base (p.ej. "una pizza de Little Caesars"): se buscan en internet
// (Google Search dentro de Gemini) para saber si existen en la zona, si están abiertos ahora y qué venden.
// Lo encontrado se muestra como "según internet" y los precios como aproximados: el repartidor confirma en el local.
import { ahoraIso, formatear, registrarIA } from './base.js';

export const SYS_LUGARES = `Eres un buscador de negocios locales en República Dominicana. Usa la búsqueda de Google para encontrar el negocio que se te pide, SOLO en la ciudad o zona indicada.
Responde SOLO un objeto JSON, sin texto fuera:
{"encontrado": true|false, "nombre": "", "direccion": "", "telefono": "", "abierto_ahora": true|false|null, "horario_hoy": "",
 "menu": [{"nombre": "", "precio_dop": 0}], "nota": ""}
Reglas:
- "encontrado" es true solo si hallaste ese negocio (o una sucursal) DENTRO de la zona indicada. Si solo existe en otras ciudades, false y dilo en "nota".
- "abierto_ahora": compáralo con la hora local que se te da y el horario publicado. Si no hay horario, null. No adivines.
- "menu": hasta 6 productos populares con precio en pesos si aparece publicado (Google Maps, su página, redes, apps de delivery). Si no hay precio, 0. No inventes productos.
- Textos cortos. Nada de enlaces.`;

const TTL_MS = 6 * 3600e3;
const SIN_CUPO_MS = 30 * 60e3;
let sinCupoDesde = 0;
const NO_DISPONIBLE = 'No se pudo buscar en internet ahora. NO digas si está abierto o cerrado: sigue como mandado normal ' +
  '(category "mandados", el negocio en pickup_text) y pide lo que falte.';
const clave = (q) => String(q ?? '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9 ]/g, '').replace(/\s+/g, ' ').trim();

// Hora local de la zona (RD no tiene horario de verano: UTC−4)
export function horaLocal(iso) {
  const d = new Date(Date.parse(iso) - 4 * 3600e3);
  const dias = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
  return `${dias[d.getUTCDay()]} ${d.getUTCDate()}/${d.getUTCMonth() + 1}/${d.getUTCFullYear()}, ${String(d.getUTCHours()).padStart(2, '0')}:${String(d.getUTCMinutes()).padStart(2, '0')}`;
}

function limpiar(s) {
  if (!s || typeof s !== 'object') return null;
  const txt = (x, n) => (typeof x === 'string' ? x.replace(/\s+/g, ' ').trim().slice(0, n) : '');
  const menu = (Array.isArray(s.menu) ? s.menu : []).slice(0, 6).map((i) => ({
    nombre: txt(i?.nombre, 60), precio_dop: Number.isFinite(Number(i?.precio_dop)) && Number(i.precio_dop) > 0 && Number(i.precio_dop) < 100000 ? Math.round(Number(i.precio_dop)) : null,
  })).filter((i) => i.nombre);
  return { encontrado: s.encontrado === true, nombre: txt(s.nombre, 80), direccion: txt(s.direccion, 140), telefono: txt(s.telefono, 30),
    abierto_ahora: typeof s.abierto_ahora === 'boolean' ? s.abierto_ahora : null, horario_hoy: txt(s.horario_hoy, 80), menu, nota: txt(s.nota, 200) };
}

// Devuelve lo que la IA ve como resultado de la herramienta lookup_business (sin precios: esos los pone el sistema)
export async function buscarNegocio(ctx, conv, consulta, zonaNombre) {
  const k = clave(consulta);
  if (!k) return { encontrado: false, nota: 'sin nombre' };
  const cache = conv.state?.lugares ?? {};
  const ahora = Date.parse(ahoraIso(ctx));
  let info = cache[k] && (!cache[k].zona || !zonaNombre || cache[k].zona === zonaNombre) && ahora - Date.parse(cache[k].t) < TTL_MS ? cache[k].info : null;
  if (!info) {
    if (!ctx.llm?.web || Date.now() - sinCupoDesde < SIN_CUPO_MS) return { encontrado: false, disponible: false, nota: NO_DISPONIBLE };
    const zona = zonaNombre || 'Higüey, La Altagracia, República Dominicana';
    const r = await ctx.llm.web({ sys: SYS_LUGARES, user: `Negocio: ${String(consulta).slice(0, 100)}\nZona: ${zona}, República Dominicana\nHora local ahora: ${horaLocal(ahoraIso(ctx))}` });
    await registrarIA(ctx, { conv, agente: 'buscar_negocio', r, motivos: r.error ? ['web_fallo'] : [], valida: !r.error });
    if (r.error) {
      if ((r.intentos ?? []).some((i) => i.error === 'http_429')) sinCupoDesde = Date.now();   // sin cupo: no se insiste por un rato
      return { encontrado: false, disponible: false, nota: NO_DISPONIBLE };
    }
    info = limpiar(r.salida) ?? { encontrado: false, menu: [] };
    const nuevo = { ...cache, [k]: { t: ahoraIso(ctx), consulta: String(consulta).slice(0, 100), zona: zonaNombre ?? null, info } };
    const recientes = Object.fromEntries(Object.entries(nuevo).sort((a, b) => Date.parse(b[1].t) - Date.parse(a[1].t)).slice(0, 8));
    conv.state = { ...(conv.state || {}), lugares: recientes };
    await ctx.db.update('conversations', { id: conv.id }, { state: conv.state });
  }
  return { ...info, clave: k, menu: info.menu.map((i) => i.nombre), fuente: 'internet (no es un comercio registrado)' };
}

// Bloque que el sistema agrega debajo de la respuesta (show_place): datos y precios aproximados de internet
export function textoLugar(conv, k) {
  const info = conv.state?.lugares?.[k]?.info;
  if (!info?.encontrado) return '';
  const estado = info.abierto_ahora === true ? '🟢 Abierto ahora' : info.abierto_ahora === false ? '🔴 Cerrado ahora' : '';
  const cab = [`*${info.nombre}*`, info.direccion, [estado, info.horario_hoy && `horario de hoy: ${info.horario_hoy}`].filter(Boolean).join(' · ')].filter(Boolean).join('\n');
  const menu = info.menu.length
    ? '\n\nLo que aparece en internet' + (info.menu.some((i) => i.precio_dop) ? ' (precios aprox.)' : '') + ':\n' +
      info.menu.map((i) => `• ${i.nombre}${i.precio_dop ? ' — ' + formatear(i.precio_dop * 100, 'DOP') : ''}`).join('\n')
    : '';
  return `\n\n${cab}${menu}\n\n_Datos de internet: el precio final se confirma en el local._`;
}
