// Firma el APK siempre con la misma llave.   node firmar.mjs <sin-firmar.apk> <firmado.apk>
//   Variables: SB_URL, KEY (clave de servicio de Supabase) y ANDROID_HOME.
//
// Android solo instala una versión encima de otra si las dos llevan LA MISMA firma. Antes cada compilación inventaba una y
// por eso había que desinstalar. Ahora la llave se crea una sola vez y vive en un almacén PRIVADO de Supabase que solo abre la
// clave de servicio: nunca en el repositorio (es público), ni en el chat, ni en los registros de GitHub.
// huella.txt es la huella pública de esa llave: si lo firmado no coincide, no se entrega nada.
import { execFileSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const [entrada, salida] = process.argv.slice(2);
const { SB_URL, KEY, ANDROID_HOME } = process.env;
if (!entrada || !salida || !SB_URL || !KEY || !ANDROID_HOME) throw new Error('Uso: SB_URL=… KEY=… ANDROID_HOME=… node firmar.mjs <sin-firmar.apk> <firmado.apk>');
const CUBO = 'firma', OBJETO = 'despacho-panel.json';
const HUELLA = new URL('huella.txt', import.meta.url);
const esperada = existsSync(HUELLA) ? readFileSync(HUELLA, 'utf8').trim() : null;
const versiones = readdirSync(join(ANDROID_HOME, 'build-tools')).filter((v) => /^[\d.]+$/.test(v)).sort((a, b) => b.localeCompare(a, 'en', { numeric: true }));
const APKSIGNER = join(ANDROID_HOME, 'build-tools', versiones[0], 'apksigner');

const pedir = (ruta, op = {}) => fetch(`${SB_URL}/storage/v1/${ruta}`, { ...op, signal: AbortSignal.timeout(30000),
  headers: { apikey: KEY, Authorization: 'Bearer ' + KEY, 'Content-Type': 'application/json', ...op.headers } });
const carpetaTemporal = (fn) => { const d = mkdtempSync(join(tmpdir(), 'llave-')); try { return fn(d); } finally { rmSync(d, { recursive: true, force: true }); } };

async function leerLlave() {
  const r = await pedir(`object/${CUBO}/${OBJETO}`), texto = await r.text();
  if (r.ok) return JSON.parse(texto);
  // Solo "no existe" significa que no hay llave. Con cualquier otro fallo se detiene: crear otra obligaría a desinstalar.
  // Supabase también contesta "no existe" cuando la clave no sirve; por eso se comprueba que la clave ve los almacenes
  const cubos = await pedir('bucket').then((x) => x.json()).catch(() => null);
  if (/"statusCode"\s*:\s*"?404/.test(texto) && Array.isArray(cubos) && cubos.some((c) => c.id === 'catalogo')) return null;
  throw new Error(`No se pudo leer la llave de firma (¿clave de servicio equivocada?): ${r.status} ${texto.slice(0, 200)}`);
}
async function crearLlave() {
  const clave = randomBytes(24).toString('hex');
  const p12 = carpetaTemporal((d) => {
    execFileSync('keytool', ['-genkeypair', '-keystore', join(d, 'llave.p12'), '-storetype', 'PKCS12', '-alias', 'despacho', '-keyalg', 'RSA', '-keysize', '4096',
      '-validity', '36500', '-dname', 'CN=Despacho, O=Chamaquito Express, C=DO', '-storepass:env', 'CLAVE'], { env: { ...process.env, CLAVE: clave }, stdio: ['ignore', 'ignore', 'pipe'] });
    return readFileSync(join(d, 'llave.p12')).toString('base64');
  });
  const cubo = await pedir('bucket', { method: 'POST', body: JSON.stringify({ id: CUBO, name: CUBO, public: false }) });
  if (!cubo.ok && !/already exists/i.test(await cubo.text())) throw new Error('No se pudo crear el almacén privado: ' + cubo.status);
  const r = await pedir(`object/${CUBO}/${OBJETO}`, { method: 'POST', body: JSON.stringify({ creada: new Date().toISOString(), alias: 'despacho', clave, p12 }) });
  if (!r.ok) throw new Error(`No se pudo guardar la llave de firma: ${r.status} ${(await r.text()).slice(0, 200)}`);
  const guardada = await leerLlave();
  if (guardada?.p12 !== p12 || guardada.clave !== clave) throw new Error('La llave guardada no es la que se creó');
  console.log('Llave de firma creada y guardada en el almacén privado');
  return guardada;
}

let llave = await leerLlave();
if (!llave && esperada) throw new Error('La llave de firma ya no está en el almacén privado. No se crea otra: con otra firma habría que desinstalar la app en cada teléfono.');
llave ??= await crearLlave();
carpetaTemporal((d) => {
  writeFileSync(join(d, 'llave.p12'), Buffer.from(llave.p12, 'base64'), { mode: 0o600 });
  execFileSync(APKSIGNER, ['sign', '--ks', join(d, 'llave.p12'), '--ks-type', 'PKCS12', '--ks-key-alias', llave.alias, '--ks-pass', 'env:CLAVE', '--out', salida, entrada],
    { env: { ...process.env, CLAVE: llave.clave }, stdio: ['ignore', 'inherit', 'inherit'] });
});
const huella = /certificate SHA-256 digest: ([0-9a-f]{64})/.exec(execFileSync(APKSIGNER, ['verify', '--print-certs', salida]).toString())?.[1];
if (!huella || (esperada && huella !== esperada)) { rmSync(salida, { force: true }); throw new Error(`Firma inesperada (${huella}); se esperaba ${esperada}`); }
console.log(`Firmado. Huella: ${huella}${esperada ? ' (la de siempre)' : '  ← guardar en despacho/apk/huella.txt'}`);
