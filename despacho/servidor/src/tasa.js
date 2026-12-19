// Tasa del dólar del negocio. Por defecto AUTOMÁTICA: precio de mercado menos RD$5 (política del dueño),
// actualizada cada 6 h desde una fuente pública. El dueño puede cambiar el descuento o fijarla a mano.
// Ajuste fx_policy: { modo: 'auto'|'manual', descuento: 5, mercado, mercado_at, fuente }
import { ahoraIso } from './base.js';

export const POLITICA_DEF = { modo: 'auto', descuento: 5 };
const FUENTE = 'https://open.er-api.com/v6/latest/USD';
const CADA_MS = 6 * 3600e3;

export async function politicaTasa(db) {
  const [s] = await db.select('settings', { where: { key: 'fx_policy' }, limit: 1 });
  return { ...POLITICA_DEF, ...(s?.value ?? {}) };
}

export async function guardarPolitica(db, cambios, ahora) {
  const p = { ...(await politicaTasa(db)), ...cambios };
  const [s] = await db.select('settings', { where: { key: 'fx_policy' }, limit: 1 });
  if (s) await db.update('settings', { key: 'fx_policy' }, { value: p, updated_at: ahora });
  else await db.insert('settings', { key: 'fx_policy', value: p });
  return p;
}

export const tasaDesdeMercado = (mercado, descuento) => Math.round((Number(mercado) - Number(descuento)) * 100) / 100;

// Precio de mercado USD→DOP. Devuelve null si la fuente falla o da algo raro (entonces se queda la tasa anterior).
export async function precioMercado(fetchImpl = fetch) {
  try {
    const r = await fetchImpl(FUENTE, { signal: AbortSignal.timeout(10000) });
    const j = await r.json();
    const v = Number(j?.rates?.DOP);
    return j?.result === 'success' && v >= 30 && v <= 150 ? v : null;
  } catch { return null; }
}

// Llamada por el barrido (cada minuto): solo trabaja si toca (modo auto y pasaron 6 h) o si se fuerza.
export async function actualizarTasa(ctx, { forzar = false } = {}) {
  const p = await politicaTasa(ctx.db);
  if (p.modo !== 'auto') return { omitido: 'manual' };
  const ahora = ahoraIso(ctx);
  if (!forzar && p.mercado_at && Date.parse(ahora) - Date.parse(p.mercado_at) < CADA_MS) return { omitido: 'reciente' };
  const mercado = await (ctx.precioMercado ?? precioMercado)();
  if (mercado == null) {
    await guardarPolitica(ctx.db, { mercado_at: ahora, error: 'no se pudo leer el precio de mercado' }, ahora);
    return { error: 'sin_mercado' };
  }
  const nueva = tasaDesdeMercado(mercado, p.descuento);
  const [actual] = await ctx.db.select('fx_rates', { order: 'effective_from.desc', limit: 1 });
  if (!actual || Math.abs(Number(actual.usd_to_dop) - nueva) >= 0.01) {
    await ctx.db.insert('fx_rates', { usd_to_dop: nueva, note: `auto: mercado ${mercado.toFixed(2)} − RD$${p.descuento}` });
  }
  await guardarPolitica(ctx.db, { mercado: Math.round(mercado * 100) / 100, mercado_at: ahora, fuente: 'open.er-api.com', error: null }, ahora);
  return { mercado, tasa: nueva };
}
