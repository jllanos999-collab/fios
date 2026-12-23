// Publica la app ya firmada y probada en un enlace fijo.   node publicar.mjs <firmado.apk> <versión>
//   Variables: SB_URL y KEY (clave de servicio de Supabase).
// El panel, dentro de la app, lee version.json: si la instalada es más vieja, ofrece descargar esta y se instala encima.
import { readFileSync } from 'node:fs';

const [apk, version] = process.argv.slice(2);
const { SB_URL, KEY } = process.env;
if (!apk || !/^\d+$/.test(version ?? '') || !SB_URL || !KEY) throw new Error('Uso: SB_URL=… KEY=… node publicar.mjs <firmado.apk> <versión>');
const PUBLICO = `${SB_URL}/storage/v1/object/public/app/`;
const pedir = async (ruta, body, tipo = 'application/json', siExiste) => {
  const r = await fetch(`${SB_URL}/storage/v1/${ruta}`, { method: 'POST', body, signal: AbortSignal.timeout(120000),
    headers: { apikey: KEY, Authorization: 'Bearer ' + KEY, 'Content-Type': tipo, 'x-upsert': 'true', 'Cache-Control': 'max-age=0' } });
  const texto = await r.text();
  if (!r.ok && !(siExiste && /already exists/i.test(texto))) throw new Error(`${ruta}: ${r.status} ${texto.slice(0, 200)}`);
};

const antes = await fetch(PUBLICO + 'version.json?t=' + Date.now(), { cache: 'no-store' }).then((r) => (r.ok ? r.json() : null));
if (Number(antes?.version ?? 0) > Number(version)) throw new Error(`Ya está publicada una más nueva (${antes.version})`);
await pedir('bucket', JSON.stringify({ id: 'app', name: 'app', public: true }), undefined, true);
const bytes = readFileSync(apk);
await pedir('object/app/Despacho.apk', bytes, 'application/vnd.android.package-archive');   // primero la app y después el número: nunca se anuncia algo que no está
const baja = await fetch(PUBLICO + 'Despacho.apk?v=' + version, { cache: 'no-store' });
if (!baja.ok || !Buffer.from(await baja.arrayBuffer()).equals(bytes)) throw new Error('El enlace público no entrega la app que se subió');
await pedir('object/app/version.json', JSON.stringify({ version: Number(version) }));
console.log(`App ${version} publicada: ${PUBLICO}Despacho.apk`);
