// Prueba del almacén real: sube una imagen, la lee por el enlace público (como hará WhatsApp) y la borra.
import { readFileSync } from 'node:fs';
import { crearFotosSupabase } from '../src/fotos.js';

const f = crearFotosSupabase({ url: process.env.SB_URL, key: process.env.KEY });
const ruta = `prueba/${crypto.randomUUID()}.jpg`;
const bytes = new Uint8Array(readFileSync(new URL('../../ia/eval/fotos/pizza.jpg', import.meta.url)));
await f.subir(ruta, bytes, 'image/jpeg');
try {
  const r = await fetch(f.url(ruta));
  const n = (await r.arrayBuffer()).byteLength;
  if (!r.ok || r.headers.get('content-type') !== 'image/jpeg' || n !== bytes.length) throw new Error(`enlace público: ${r.status} ${r.headers.get('content-type')} ${n} bytes`);
  if ((await f.leer(ruta)).length !== bytes.length) throw new Error('lectura incompleta');
} finally { await f.borrar(ruta); }
console.log(`almacén de fotos OK (${bytes.length} bytes, enlace público y borrado)`);
