// Despacho · Chamaquito Express — panel de administración.
// Inicio, Pedidos, Finanzas, Reportes y Más (gestión, configuración, auditoría IA).
// Sin dependencias ni compilación. Todo texto que viene de la base se escapa antes de pintarlo.
// Las cifras de dinero salen del libro contable (servidor): aquí solo se muestran, nunca se recalculan reglas.
const CFG = window.DESPACHO_CONFIG ?? {};
const API = (CFG.api ?? '').replace(/\/$/, '');
const $ = (s, r = document) => r.querySelector(s);

// ---------------------------------------------------------------- utilidades
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
function h(partes, ...vals) {   // plantilla que escapa por defecto; crudo(x) para HTML ya armado
  return partes.reduce((s, p, i) => s + p + (i < vals.length ? (vals[i]?.__crudo ?? (Array.isArray(vals[i]) ? vals[i].map((x) => x?.__crudo ?? esc(x)).join('') : esc(vals[i]))) : ''), '');
}
const crudo = (x) => ({ __crudo: x });
const nf = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const nf0 = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 });
const dinero = (minor, cur = 'DOP') => (minor == null ? '—' : `${Number(minor) < 0 ? '-' : ''}${cur === 'USD' ? 'US$' : 'RD$'}${nf.format(Math.abs(Number(minor)) / 100)}`);
const dineroCorto = (minor, cur = 'DOP') => (minor == null ? '—' : `${Number(minor) < 0 ? '-' : ''}${cur === 'USD' ? 'US$' : 'RD$'}${nf0.format(Math.abs(Number(minor)) / 100)}`);
const aMinor = (txt) => Math.round(Number(String(txt).replace(/[^\d.-]/g, '')) * 100);
const hora = (t) => (t ? new Date(t).toLocaleTimeString('es-DO', { hour: '2-digit', minute: '2-digit' }) : '');
const fechaHora = (t) => (t ? new Date(t).toLocaleString('es-DO', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }) : '');
const hace = (t) => { const m = Math.round((Date.now() - Date.parse(t)) / 60e3); return m < 1 ? 'ahora' : m < 60 ? `hace ${m} min` : m < 1440 ? `hace ${Math.round(m / 60)} h` : fechaHora(t); };
const diaCorto = (d) => new Date(d + 'T12:00:00Z').toLocaleDateString('es-DO', { weekday: 'short', timeZone: 'UTC' }).replace('.', '');
const fechaLarga = (d) => new Date(d + 'T12:00:00Z').toLocaleDateString('es-DO', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
const variacion = (a, b) => (b ? Math.round(((a - b) / Math.abs(b)) * 100) : null);
const pctTxt = (p) => (p == null ? '' : crudo(h`<span class="${p >= 0 ? 'sube' : 'baja'}">${p >= 0 ? '+' : ''}${p}%</span>`));
const sumaMinor = (xs, k) => xs.reduce((s, x) => s + Number(x[k] ?? 0), 0);

const ESTADOS_PEDIDO = { draft: 'Borrador', awaiting_customer_confirmation: 'Esperando confirmación', confirmed: 'Confirmado', dispatching: 'Buscando repartidor',
  no_rider: 'Sin repartidor', assigned: 'Asignado', at_pickup: 'En el comercio', picked_up: 'En camino', at_dropoff: 'En destino',
  delivered: 'Entregado', failed_delivery: 'Entrega fallida', closed: 'Cerrado', cancelled: 'Cancelado', sin_confirmar: 'No se confirmó' };
const TONO_PEDIDO = (s) => (s === 'no_rider' || s === 'failed_delivery' ? 'peligro' : ['delivered', 'closed'].includes(s) ? 'ok' : ['cancelled', 'sin_confirmar'].includes(s) ? '' : s === 'awaiting_customer_confirmation' ? 'aviso' : 'info');
const ESTADOS_REP = { available: ['Disponible', 'ok'], busy: ['Ocupado', 'info'], paused: ['Pausa', 'aviso'], unconfirmed: ['Sin confirmar', 'aviso'],
  off_shift: ['Fuera de turno', ''], suspended: ['Suspendido', 'peligro'] };
const estadoPedido = (o) => (o.status === 'cancelled' && o.rider_share_bps == null ? 'sin_confirmar' : o.status);   // el cliente lo dejó a medias
const chipEstadoPedido = (s) => h`<span class="chip ${TONO_PEDIDO(s)}">${ESTADOS_PEDIDO[s] ?? s}</span>`;
const chipRider = (s) => h`<span class="chip ${ESTADOS_REP[s]?.[1] ?? ''}">${ESTADOS_REP[s]?.[0] ?? s}</span>`;
const RUBROS = ['comida', 'farmacia', 'supermercado', 'mandados', 'paqueteria'];
const NOMBRE_RUBRO = { comida: 'Comida', farmacia: 'Farmacia', supermercado: 'Supermercado', mandados: 'Mandados', paqueteria: 'Paquetería' };
const COMPONENTES = { advance: 'Fondo que le dio la casa', collection: 'Cobró a clientes', merchant_payment: 'Pagó a comercios',
  delivery_fee_rider: 'Su parte del delivery', tip: 'Propinas (son suyas)', product: 'Compras de mandados', settlement: 'Entregado / pagado en liquidación',
  fx_conversion: 'Cambio de moneda', adjustment: 'Ajustes' };
const TIPOS_MOV = { order_delivered: 'Pedido entregado', cash_advance: 'Fondo entregado', shift_settlement: 'Liquidación de turno',
  merchant_payment: 'Pago a comercio', merchant_payout: 'Pago a comercio', transfer_reconcile: 'Transferencia conciliada', adjustment: 'Ajuste', reversal: 'Reverso' };

// Iconos (trazos simples, se pintan con el color del texto)
const IC = {
  inicio: '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/>',
  pedidos: '<path d="M21 8l-9-5-9 5 9 5 9-5z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/>',
  finanzas: '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18"/><path d="M16 15h2"/>',
  reportes: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  mas: '<circle cx="5" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="19" cy="12" r="1.3"/>',
  tienda: '<path d="M3 9l2-5h14l2 5"/><path d="M4 9v11h16V9"/><path d="M9 20v-6h6v6"/>',
  personas: '<circle cx="9" cy="7" r="3"/><path d="M3 20c0-3 3-5 6-5s6 2 6 5"/><path d="M16 11a3 3 0 1 0 0-6"/><path d="M21 20c0-2.5-2-4-4-4.5"/>',
  socio: '<path d="M8 12l3 3 5-6"/><circle cx="12" cy="12" r="9"/>',
  mapa: '<path d="M12 21s-7-6-7-12a7 7 0 0 1 14 0c0 6-7 12-7 12z"/><circle cx="12" cy="9" r="2.5"/>',
  moneda: '<circle cx="12" cy="12" r="9"/><path d="M15 9a3 3 0 0 0-3-1.5c-1.7 0-3 .9-3 2.2 0 3 6 1.6 6 4.6 0 1.3-1.3 2.2-3 2.2A3 3 0 0 1 9 15M12 6v1.5M12 16.5V18"/>',
  campana: '<path d="M6 8a6 6 0 1 1 12 0c0 7 3 8 3 8H3s3-1 3-8"/><path d="M10 20a2 2 0 0 0 4 0"/>',
  campanaNo: '<path d="M6 8a6 6 0 0 1 9.5-4.9M18 8c0 7 3 8 3 8H8"/><path d="M10 20a2 2 0 0 0 4 0"/><path d="M3 3l18 18"/>',
  escudo: '<path d="M12 3l8 4v5c0 5-3.5 8-8 9-4.5-1-8-4-8-9V7z"/><path d="M9 12l2 2 4-4"/>',
  candado: '<rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
  atras: '<path d="M15 18l-6-6 6-6"/>',
  descargar: '<path d="M12 4v11"/><path d="M7 10l5 5 5-5"/><path d="M5 20h14"/>',
};
const ESTADO_FOTO = { lista: ['El bot puede enviarla', 'ok'], pendiente: ['La IA aún no la ha visto', 'aviso'], revisar: ['Revisar foto', 'aviso'] };
const icono = (n, clase = '') => `<svg class="i ${clase}" viewBox="0 0 24 24" aria-hidden="true">${IC[n] ?? ''}</svg>`;

function avisar(msg, mal = false) {
  const a = $('#aviso');
  a.textContent = msg; a.className = 'toast' + (mal ? ' mal' : ''); a.hidden = false;
  clearTimeout(avisar.t); avisar.t = setTimeout(() => { a.hidden = true; }, mal ? 6000 : 2500);
}
const ERRORES = {
  TARIFF_ONLY_OWNER: 'Solo el dueño puede cambiar la tarifa.', FX_RATE_OUT_OF_RANGE: 'Esa tasa no parece real (30–150).',
  MERCHANT_OVERPAY: 'Ese pago supera lo que se le debe al comercio.', ORDER_BAD_TRANSITION: 'Ese cambio de estado no está permitido.',
  RIDER_HAS_ACTIVE_ORDERS: 'El repartidor tiene pedidos activos.', SETTLE_NEEDS_ACTOR: 'Falta el responsable.', no_autorizado: 'Sesión vencida.',
  AREA_DUPLICATE: 'Ya tienes una provincia con ese nombre.', AREA_LAST_ACTIVE: 'Tiene que quedar al menos una provincia abierta.', AREA_NAME_REQUIRED: 'Falta el nombre de la provincia.',
  AREA_NOT_EMPTY: 'Ya tiene repartidores, comercios o pedidos: no se puede borrar, pero sí cerrar.', ZONE_NAME_REQUIRED: 'Falta el nombre de la zona.',
  ONLY_OWNER: 'Solo el dueño puede ver o cambiar esto.', FX_ONLY_OWNER: 'Solo el dueño cambia la tasa.', FX_BAD_DISCOUNT: 'El descuento debe estar entre 0 y 20 pesos.', BAD_PHONE: 'Hay un número que no parece válido (ej.: 809-555-1234).',
  ZONE_ONLY_OWNER: 'Solo el dueño puede cambiar la zona.', ZONE_BAD_CENTER: 'El centro no parece estar en RD.', ZONE_BAD_RADIUS: 'Radio entre 0.5 y 80 km.',
  APPROVAL_ONLY_OWNER: 'Solo el dueño aprueba envíos.', APPROVAL_NOT_PENDING: 'Ese envío ya no espera aprobación.', APPROVAL_NEEDS_DESTINATION: 'Falta a dónde lleva el paquete el repartidor.',
  BAD_WA_ID: 'Ese número no es válido (ej. 18095551234).', WA_ID_IS_RIDER: 'Ese número es de un repartidor.', BAD_PARTNER: 'Falta el nombre del socio.',
  PHOTO_BAD_FORMAT: 'Ese archivo no es una foto JPG o PNG.', PHOTO_TOO_BIG: 'La foto pesa demasiado (máximo 3 MB).', PHOTO_STORAGE_FAILED: 'No se pudo guardar la foto. Prueba otra vez.',
  MENU_LIMIT: 'Máximo 6 fotos de menú por comercio. Quita una para agregar otra.', PHOTO_NOT_REVIEWED: 'La IA todavía no ha visto esa foto.',
  BAD_DATE: 'Fecha inválida.', BAD_RANGE: 'El período debe ser de 1 a 366 días.', SHIFT_NOT_CLOSING: 'El repartidor todavía no cerró su turno.',
};

// ---------------------------------------------------------------- sesión y API
const sesion = {
  get: () => JSON.parse(localStorage.getItem('despacho.sesion') || 'null'),
  set: (s) => localStorage.setItem('despacho.sesion', JSON.stringify(s)),
  borrar: () => localStorage.removeItem('despacho.sesion'),
};
let yo = { role: 'operator' };
const esDueno = () => yo.role === 'owner';
async function supabaseToken(grant, body) {
  const r = await fetch(`${CFG.supabaseUrl}/auth/v1/token?grant_type=${grant}`, { method: 'POST',
    headers: { apikey: CFG.supabaseAnonKey, 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error_description || j.msg || 'No se pudo entrar');
  return { token: j.access_token, refresh: j.refresh_token, vence: Date.now() + (j.expires_in - 60) * 1000 };
}
async function api(metodo, ruta, body) {
  let s = sesion.get();
  if (s?.refresh && s.vence < Date.now()) { s = await supabaseToken('refresh_token', { refresh_token: s.refresh }).catch(() => null); s ? sesion.set(s) : sesion.borrar(); }
  if (!s) { mostrarLogin(); throw new Error('Sesión vencida'); }
  const r = await fetch(API + ruta, { method: metodo, headers: { Authorization: 'Bearer ' + s.token, 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined });
  const publicada = r.headers.get('X-Version');
  if (publicada && CFG.version && publicada !== CFG.version) otraVersion = true;
  const j = await r.json().catch(() => ({}));
  if (r.status === 401) { sesion.borrar(); mostrarLogin(); throw new Error('Sesión vencida'); }
  if (!r.ok) throw new Error(ERRORES[j.error] ?? (j.detalle || j.error || 'Error ' + r.status));
  return j;
}
const GET = (r) => api('GET', r), POST = (r, b = {}) => api('POST', r, b);

// Provincias: con una sola no se ve nada de esto; con varias se elige arriba cuál mirar (vacío = todas)
let areas = [], areaSel = localStorage.getItem('despacho.area') ?? '';
const varias = () => areas.length > 1;
const nombreArea = (id) => (varias() ? areas.find((a) => a.id === id)?.name ?? '' : '');
const chipArea = (id) => (nombreArea(id) ? crudo(h` <span class="chip turq">${nombreArea(id)}</span>`) : '');
const conArea = (ruta) => (varias() && areaSel ? `${ruta}${ruta.includes('?') ? '&' : '?'}area=${areaSel}` : ruta);
const campoArea = (id) => (varias() ? crudo(h`<label class="ancho">Provincia <select name="area_id">${areas.map((a) => crudo(h`<option value="${a.id}" ${a.id === (id ?? (areaSel || areas[0].id)) ? 'selected' : ''}>${a.name}</option>`))}</select></label>`) : '');
function pintarAreas(lista) {
  areas = lista ?? [];
  if (!areas.some((a) => a.id === areaSel)) areaSel = '';
  $('#area-sel').hidden = !varias(); $('#marca-txt').hidden = varias();
  $('#area-sel').innerHTML = h`<option value="">Todas las provincias</option>${areas.map((a) => crudo(h`<option value="${a.id}" ${a.id === areaSel ? 'selected' : ''}>${a.name}${a.is_active ? '' : ' (cerrada)'}</option>`))}`;
}
$('#area-sel').addEventListener('change', (e) => { areaSel = e.target.value; localStorage.setItem('despacho.area', areaSel); comercioSel = null; Object.assign(filtroPed, { comercio: '', repartidor: '' }); recargar(); });
async function intentar(fn, ok) { try { const r = await fn(); if (ok) avisar(ok); return r; } catch (e) { avisar(e.message, true); return null; } }

function mostrarLogin() {
  $('#app').hidden = true; $('#login').hidden = false;
  $('#login-supabase').hidden = !CFG.supabaseUrl; $('#login-token').hidden = !!CFG.supabaseUrl;
}
$('#form-login').addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  $('#login-error').textContent = '';
  try {
    if (CFG.supabaseUrl) sesion.set(await supabaseToken('password', { email: f.get('email'), password: f.get('password') }));
    else sesion.set({ token: String(f.get('token')).trim() });
    iniciar(await GET('/api/yo'));
  } catch (err) { sesion.borrar(); $('#login-error').textContent = err.message === 'Sesión vencida' ? 'Credenciales inválidas' : err.message; mostrarLogin(); }
});
$('#btn-salir').addEventListener('click', () => dialogo(h`<h2>¿Cerrar sesión?</h2><p class="sutil">Tendrás que volver a escribir tu correo y contraseña.</p>
  <div class="acciones"><button data-cerrar>Cancelar</button><button class="primario" id="si-salir">Cerrar sesión</button></div>`)
  || ($('#si-salir').onclick = () => { sesion.borrar(); location.reload(); }));

// ---------------------------------------------------------------- versiones
// El panel es siempre el último publicado (también en la app: el APK solo lo abre). Si se publica otro mientras está
// abierto, se carga solo al tocar una pestaña: nunca a mitad de un formulario ni con la pantalla sola.
let otraVersion = false;
// Número del APK instalado (0 = navegador). Cuando hay uno más nuevo se ofrece descargarlo: se instala encima, sin borrar nada.
const APP = Number(/DespachoApp\/(\d+)/.exec(navigator.userAgent)?.[1] ?? 0);
if (APP && CFG.supabaseUrl) (async () => {
  const carpeta = `${CFG.supabaseUrl}/storage/v1/object/public/app/`;
  const ultima = await fetch(carpeta + 'version.json', { cache: 'no-store' }).then((r) => r.json()).catch(() => null);
  const v = Number(ultima?.version);
  if (v > APP) { const a = $('#app-nueva'); a.href = `${carpeta}Despacho.apk?download=Despacho.apk&v=${v}`; a.hidden = false; }
})();

// ---------------------------------------------------------------- alarma sonora
const alarma = { activa: localStorage.getItem('despacho.sonido') === '1', ctx: null, pendientes: 0, timer: null };
function pitar() {
  if (!alarma.ctx) return;
  const t = alarma.ctx.currentTime;
  for (const [i, f] of [[0, 880], [0.25, 660], [0.5, 880]]) {
    const o = alarma.ctx.createOscillator(), g = alarma.ctx.createGain();
    o.frequency.value = f; o.type = 'square'; g.gain.setValueAtTime(0.12, t + i); g.gain.exponentialRampToValueAtTime(0.001, t + i + 0.22);
    o.connect(g).connect(alarma.ctx.destination); o.start(t + i); o.stop(t + i + 0.23);
  }
  navigator.vibrate?.([300, 150, 300]);
}
function actualizarAlarma(n) {
  alarma.pendientes = n;
  const p = $('#btn-alarmas .punto');
  p.hidden = n === 0; p.textContent = n > 9 ? '9+' : String(n);
  document.title = n ? `(${n}) Despacho` : 'Despacho · Chamaquito Express';
  clearInterval(alarma.timer);
  if (n && alarma.activa) { pitar(); alarma.timer = setInterval(pitar, 4000); }
}
function pintarBotonSonido() {
  const b = $('#btn-sonido');
  b.innerHTML = icono(alarma.activa ? 'campana' : 'campanaNo');
  b.classList.toggle('on', alarma.activa);
  b.title = alarma.activa ? 'Alarma sonora activa (toca para silenciar)' : 'Alarma sonora apagada (toca para activar)';
}
$('#btn-sonido').addEventListener('click', () => {
  alarma.activa = !alarma.activa;
  localStorage.setItem('despacho.sonido', alarma.activa ? '1' : '0');
  if (alarma.activa) { alarma.ctx ??= new AudioContext(); alarma.ctx.resume(); pitar(); }
  avisar(alarma.activa ? 'Alarma sonora activada' : 'Alarma sonora apagada');
  pintarBotonSonido(); actualizarAlarma(alarma.pendientes);
});
$('#btn-alarmas').addEventListener('click', () => ir('inicio'));
// Los navegadores solo dejan sonar audio tras un toque del usuario: el primer toque reactiva la alarma
document.addEventListener('pointerdown', () => { if (alarma.activa) { alarma.ctx ??= new AudioContext(); alarma.ctx.resume(); } }, { once: true });

// ---------------------------------------------------------------- navegación
// Pestañas principales; las secciones de "Más" se abren dentro de su pestaña
const PESTANAS = [
  { id: 'inicio', nombre: 'Inicio' }, { id: 'pedidos', nombre: 'Pedidos' },
  { id: 'finanzas', nombre: 'Finanzas', dueno: true }, { id: 'reportes', nombre: 'Reportes', dueno: true }, { id: 'mas', nombre: 'Más' },
];
const PADRE = { repartidores: 'mas', catalogo: 'mas', socios: 'mas', ajustes: 'mas', auditoria: 'mas', provincias: 'mas', provincia: 'mas' };
let vistaActual = 'inicio';
const VISTAS = {};
function pintarNav() {
  $('#nav').innerHTML = PESTANAS.filter((p) => !p.dueno || esDueno()).map((p) => h`<button data-ir="${p.id}"><span class="pastilla">${crudo(icono(p.id))}</span>${p.nombre}</button>`).join('');
}
async function ir(v) {
  if (!VISTAS[v]) v = 'inicio';
  vistaActual = v;
  const tab = PADRE[v] ?? v;
  document.querySelectorAll('#nav button').forEach((b) => b.classList.toggle('on', b.dataset.ir === tab));
  const main = $('#vista');
  main.innerHTML = '<p class="vacio">Cargando…</p>';
  scrollTo(0, 0);
  try { main.innerHTML = await VISTAS[v](); VISTAS[v].despues?.(); } catch (e) { main.innerHTML = h`<div class="tarjeta"><p class="error">${e.message}</p><button data-ir="${v}">Reintentar</button></div>`; }
}
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-ir]');
  if (!b) return;
  e.preventDefault();
  if (otraVersion && b.closest('#nav')) { sessionStorage.setItem('despacho.ir', b.dataset.ir); location.reload(); } else ir(b.dataset.ir);
});
const volver = (a = 'mas', txt = 'Más') => crudo(h`<button class="enlace volver" data-ir="${a}">${crudo(icono('atras', 'chico'))} ${txt}</button>`);

// Acciones por delegación: <button data-acc="nombre" data-x="...">
const ACC = {};
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-acc]');
  if (!b || !ACC[b.dataset.acc]) return;
  e.preventDefault();
  ACC[b.dataset.acc](b.dataset, b);
});
const recargar = () => ir(vistaActual);

// Diálogo simple con formulario
function dialogo(html, alEnviar) {
  const d = $('#dialogo');
  $('#dialogo-cuerpo').innerHTML = html;
  const f = $('#dialogo-cuerpo form');
  if (f) f.onsubmit = async (e) => { e.preventDefault(); const ok = await alEnviar(Object.fromEntries(new FormData(f)), f); if (ok !== false) d.close(); };
  $('#dialogo-cuerpo').querySelectorAll('[data-cerrar]').forEach((x) => x.addEventListener('click', () => d.close()));
  d.showModal();
}
const botonesDialogo = (txt = 'Guardar') => h`<div class="acciones ancho"><button type="button" data-cerrar>Cancelar</button><button class="primario">${txt}</button></div>`;

// Descarga un CSV (abre en Excel). En el APK usa el menú de compartir si el sistema lo permite.
async function descargarCsv(nombre, filas) {
  const texto = '\ufeff' + filas.map((f) => f.map((c) => { const s = String(c ?? ''); return /[",;\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; }).join(',')).join('\n');
  const archivo = new File([texto], nombre, { type: 'text/csv' });
  if (navigator.canShare?.({ files: [archivo] })) { try { await navigator.share({ files: [archivo], title: nombre }); return; } catch { /* cancelado: se descarga */ } }
  const a = document.createElement('a'); a.href = URL.createObjectURL(archivo); a.download = nombre; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

// Gráfico de barras simple (valores reales; la última barra resaltada)
function grafico(puntos, { resaltarUltima = true } = {}) {
  if (!puntos.some((p) => p.v)) return crudo('<p class="vacio">Sin movimiento en estos días</p>');
  const max = Math.max(1, ...puntos.map((p) => p.v));
  const cada = Math.ceil(puntos.length / 10);   // con muchos días, se rotula uno de cada N
  return crudo(h`<div class="grafico" role="img" aria-label="Gráfico de barras">${puntos.map((p, i) => crudo(h`<div class="col" title="${p.x}: ${p.v}">
    ${puntos.length <= 14 ? crudo(h`<span class="n num">${p.v}</span>`) : ''}<div class="b ${resaltarUltima && i === puntos.length - 1 ? 'hoy' : ''}" style="height:${Math.round((p.v / max) * 110)}px"></div>
    <span class="x">${i % cada === 0 || i === puntos.length - 1 ? p.x : ''}</span></div>`))}</div>`);
}

// ---------------------------------------------------------------- INICIO
VISTAS.inicio = async () => {
  const [d, incidentes, ini] = await Promise.all([GET(conArea('/api/tablero')), GET('/api/incidentes'), GET(conArea('/api/inicio'))]);
  actualizarAlarma(incidentes.filter((i) => i.severity === 'critical' && i.status === 'open').length);
  const gan = Object.fromEntries((d.ganancias_hoy ?? []).map((g) => [g.currency, g]));
  const activos = Object.values(d.pedidos_activos ?? {}).reduce((a, b) => a + Number(b), 0);
  const buscando = Number(d.pedidos_activos?.dispatching ?? 0) + Number(d.pedidos_activos?.no_rider ?? 0);
  const disponibles = d.riders.filter((r) => r.estado === 'available').length;
  const ocupados = d.riders.filter((r) => r.estado === 'busy').length;
  const hoy = ini.serie.at(-1);
  const gHoy = Number(gan.DOP?.owner_revenue_minor ?? 0);
  const criticas = incidentes.filter((i) => i.severity === 'critical').length;
  const porPagar = d.comercios_pendientes ?? [];
  const saludo = new Date().getHours() < 12 ? 'Buenos días' : new Date().getHours() < 19 ? 'Buenas tardes' : 'Buenas noches';
  return h`
  <div class="cabeza"><div><h1>${saludo}${(yo.display_name ?? yo.nombre) ? ', ' + (yo.display_name ?? yo.nombre).split(' ')[0] : ''}</h1>
    <p class="sutil">${new Date().toLocaleDateString('es-DO', { weekday: 'long', day: 'numeric', month: 'long' })}${d.tasa ? ` · Tasa US$1 = RD$${Number(d.tasa).toFixed(2)}` : ''}</p></div></div>
  <section class="kpis">
    ${esDueno() ? crudo(h`<div class="kpi destacado"><div class="valor">${dineroCorto(gHoy)}</div><div class="etq">Ganancia de la casa hoy</div>
      <div class="det">${100 - (d.comision_bps ?? 6000) / 100}% del delivery${ini.semana_pasada?.ganancia_minor ? crudo(h` · ${pctTxt(variacion(gHoy, ini.semana_pasada.ganancia_minor))} vs. ${diaCorto(ini.semana_pasada.dia)} pasado`) : ''}</div></div>`) : ''}
    <div class="kpi"><div class="valor num">${ini.pedidos_hoy}</div><div class="etq">Pedidos hoy</div><div class="det">${hoy?.entregados ?? d.entregados_hoy} entregados${ini.cancelados_hoy ? ` · ${ini.cancelados_hoy} cancelado(s)` : ''}</div></div>
    <div class="kpi"><div class="valor num">${activos}</div><div class="etq">En curso</div><div class="det">${buscando ? `${buscando} buscando repartidor` : 'todos asignados'}</div></div>
    <div class="kpi"><div class="valor num">${disponibles}/${d.riders.length}</div><div class="etq">Repartidores disponibles</div><div class="det">${ocupados} ocupado(s)</div></div>
  </section>

  <section class="tarjeta">
    <div class="cabeza"><h2>Requiere atención</h2>${criticas ? crudo(h`<span class="chip peligro">${criticas} crítica${criticas === 1 ? '' : 's'}</span>`) : ''}</div>
    <div class="lista">${incidentes.length ? incidentes.map(tarjetaIncidente) : crudo('<p class="vacio">Todo en orden ✓</p>')}</div>
  </section>

  <div class="dos">
    <section class="tarjeta">
      <div class="cabeza"><div><h2>Pedidos por día</h2><p class="sutil">Últimos 7 días</p></div>${esDueno() ? crudo('<button class="enlace" data-ir="reportes">Reportes →</button>') : ''}</div>
      ${grafico(ini.serie.map((s, i) => ({ x: i === ini.serie.length - 1 ? 'Hoy' : diaCorto(s.dia), v: s.pedidos })))}
    </section>
    <section class="tarjeta">
      <div class="cabeza"><h2>Repartidores ahora</h2><button class="enlace" data-ir="repartidores">Ver todos →</button></div>
      <div class="lista">${d.riders.length ? d.riders.map((r) => crudo(h`<div class="item"><div class="t">${r.nombre} ${crudo(chipRider(r.estado))}${r.turno === 'closing' ? crudo(' <span class="chip aviso">Por liquidar</span>') : ''}</div>
        <div class="s">${r.activos ? `${r.activos} pedido(s) activo(s)` : 'sin pedidos activos'}</div>
        ${esDueno() ? crudo(saldoRider(r.saldo?.DOP ?? 0)) : ''}</div>`)) : crudo('<p class="vacio">Sin repartidores registrados</p>')}</div>
    </section>
  </div>

  ${esDueno() && porPagar.length ? crudo(h`<section class="tarjeta"><div class="cabeza"><h2>Comercios por pagar</h2><button class="enlace" data-ir="finanzas">Finanzas →</button></div>
    <div class="lista">${porPagar.slice(0, 5).map((p) => crudo(h`<div class="item"><div class="t">${p.merchant}</div><div class="s">${p.code}${p.rider ? ' · ' + p.rider : ''}</div>
      <div class="m rojo">${dinero(p.pending_minor, p.currency)}</div></div>`))}</div></section>`) : ''}`;
};
const saldoRider = (minor) => (Number(minor) > 0 ? h`<div class="m verde">${dinero(minor)}<small>debe a la casa</small></div>`
  : Number(minor) < 0 ? h`<div class="m rojo">${dinero(-minor)}<small>la casa le debe</small></div>` : h`<div class="m">${dinero(0)}<small>al día</small></div>`);
function tarjetaIncidente(i) {
  return crudo(h`<div class="alerta ${i.severity}"><div class="sev"></div><div>
    <p><b>${i.summary}</b></p>
    <p class="sutil">${nombreArea(i.area_id) ? nombreArea(i.area_id) + ' · ' : ''}${hace(i.created_at)} · ${i.kind}${i.status === 'acknowledged' ? ' · reconocida' : ''}</p>
    ${i.context?.alarma_no_enviada?.length ? crudo(h`<p class="sutil">⚠️ La alarma no salió por WhatsApp (${i.context.alarma_no_enviada.join('; ')})</p>`) : ''}
    <div class="acciones izq">
      ${i.conversation_id ? crudo(h`<button class="chico primario" data-acc="conversacion" data-id="${i.conversation_id}">Abrir chat</button>`) : ''}
      ${i.order_id ? crudo(h`<button class="chico" data-acc="pedido" data-id="${i.order_id}">Ver pedido</button>`) : ''}
      ${i.status === 'open' ? crudo(h`<button class="chico" data-acc="reconocer" data-id="${i.id}">Reconocer</button>`) : ''}
      <button class="chico ${i.conversation_id ? '' : 'primario'}" data-acc="resolver" data-id="${i.id}" data-conv="${i.conversation_id ?? ''}">Atendido</button>
    </div></div></div>`);
}
ACC.reconocer = async ({ id }) => { await intentar(() => POST(`/api/incidentes/${id}/reconocer`), 'Reconocida'); recargar(); };
ACC.resolver = ({ id, conv }) => dialogo(h`<form class="form"><h2 class="ancho">Marcar como atendida</h2>
    <label class="ancho">¿Qué se hizo? <textarea name="resolucion" required rows="3"></textarea></label>
    ${conv ? crudo('<label class="ancho check"><input type="checkbox" name="devolver" checked> Devolver la conversación al bot</label>') : ''}
    <label class="ancho check"><input type="checkbox" name="descartar"> Era una falsa alarma</label>
    ${crudo(botonesDialogo('Marcar atendida'))}</form>`,
  async (v) => { await intentar(() => POST(`/api/incidentes/${id}/resolver`, { resolucion: v.resolucion, devolver_a_bot: !!v.devolver, descartar: !!v.descartar }), 'Atendida'); recargar(); });

ACC.conversacion = async ({ id }) => {
  const c = await intentar(() => GET(`/api/conversaciones/${id}`));
  if (!c) return;
  dialogo(h`<h2>${c.wa_id} · ${{ rider: 'repartidor', partner: 'socio' }[c.role] ?? 'cliente'} ${crudo(c.mode === 'human' ? '<span class="chip aviso">Atiende una persona</span>' : '<span class="chip ok">Bot</span>')}</h2>
    <div class="chat" style="background:#ece5dd;border-radius:10px;max-height:45vh">${c.mensajes.map((m) => crudo(h`<div class="burbuja ${m.direction === 'in' ? 'entra' : 'sale'}">${m.body ?? '[' + m.type + ']'}<span class="hora">${hora(m.created_at)}</span></div>`))}</div>
    <form class="form"><label class="ancho">Responder como el negocio <input name="texto" required></label>
      <div class="acciones ancho"><button type="button" data-acc="devolver" data-id="${c.id}">Devolver al bot</button><button type="button" data-cerrar>Cerrar</button><button class="primario">Enviar</button></div></form>`,
  async (v) => { await intentar(() => POST(`/api/conversaciones/${id}/mensaje`, { texto: v.texto }), 'Enviado'); });
};
ACC.devolver = async ({ id }) => { await intentar(() => POST(`/api/conversaciones/${id}/devolver`), 'La IA vuelve a atender'); $('#dialogo').close(); };

// ---------------------------------------------------------------- PEDIDOS
const FILTROS = { activos: ['Activos', 'awaiting_customer_confirmation,confirmed,dispatching,no_rider,assigned,at_pickup,picked_up,at_dropoff'],
  atencion: ['Atención', 'no_rider,failed_delivery'], entregados: ['Entregados', 'delivered,closed'], cancelados: ['Cancelados', 'cancelled,failed_delivery'], todos: ['Todos', ''] };
const filtroPed = { estado: 'activos', texto: '', comercio: '', repartidor: '', desde: '' };
VISTAS.pedidos = async () => {
  const f = FILTROS[filtroPed.estado][1];
  const qs = new URLSearchParams({ limite: '200' });
  if (f) qs.set('estado', f);
  for (const k of ['comercio', 'repartidor', 'desde']) if (filtroPed[k]) qs.set(k, filtroPed[k]);
  const [ps, cs, rs] = await Promise.all([GET(conArea('/api/pedidos?' + qs)), GET(conArea('/api/comercios')), GET(conArea('/api/repartidores'))]);
  const comercio = new Map(cs.map((c) => [c.id, c.name])), rider = new Map(rs.map((r) => [r.id, r.full_name]));
  window.__ped = { ps, comercio, rider, cs, rs };
  const extra = [filtroPed.comercio && comercio.get(filtroPed.comercio), filtroPed.repartidor && rider.get(filtroPed.repartidor), filtroPed.desde && 'desde ' + fechaLarga(filtroPed.desde)].filter(Boolean);
  return h`<div class="cabeza"><div><h1>Pedidos</h1><p class="sutil" id="ped-cuenta"></p></div>
      <button data-acc="ped-filtros">Filtros${extra.length ? ` (${extra.length})` : ''}</button></div>
    <input id="ped-buscar" type="search" placeholder="Buscar por código, cliente o comercio…" value="${filtroPed.texto}" autocomplete="off">
    <div class="chips">${Object.entries(FILTROS).map(([k, [n]]) => crudo(h`<button class="filtro ${k === filtroPed.estado ? 'on' : ''}" data-acc="filtro" data-f="${k}">${n}</button>`))}</div>
    ${extra.length ? crudo(h`<div class="fila">${extra.map((x) => crudo(h`<span class="chip turq">${x}</span>`))}<button class="enlace" data-acc="ped-limpiar">Quitar filtros</button></div>`) : ''}
    <section class="tarjeta"><div class="lista" id="ped-lista"></div></section>`;
};
VISTAS.pedidos.despues = () => {
  const pintar = () => {
    const { ps, comercio, rider } = window.__ped;
    const q = filtroPed.texto.trim().toLowerCase();
    const vis = ps.filter((p) => !q || [p.code, p.customer_name_snapshot, comercio.get(p.merchant_id), p.pickup_text].some((x) => String(x ?? '').toLowerCase().includes(q)));
    $('#ped-cuenta').textContent = `${vis.length} pedido${vis.length === 1 ? '' : 's'}${ps.length === 200 ? ' (los 200 más recientes)' : ''}`;
    $('#ped-lista').innerHTML = vis.length ? vis.map((p) => h`<div class="item toque" data-acc="pedido" data-id="${p.id}">
      <div class="t">${p.code} ${crudo(chipEstadoPedido(estadoPedido(p)))}${areaSel ? '' : chipArea(p.area_id)}</div>
      <div class="s">${comercio.get(p.merchant_id) ?? p.pickup_text ?? NOMBRE_RUBRO[p.category_id] ?? p.category_id}${p.customer_name_snapshot ? ' → ' + p.customer_name_snapshot : ''}${p.rider_id ? ' · ' + (rider.get(p.rider_id) ?? '') : ''}</div>
      <div class="m">${dinero(p.delivery_fee_minor, p.currency)}<small>${p.delivered_at ? 'entregado ' + hora(p.delivered_at) : hace(p.created_at)}</small></div></div>`).join('')
      : '<p class="vacio">Sin pedidos con esos filtros</p>';
  };
  $('#ped-buscar').oninput = (e) => { filtroPed.texto = e.target.value; pintar(); };
  pintar();
};
ACC.filtro = ({ f }) => { filtroPed.estado = f; recargar(); };
ACC['ped-limpiar'] = () => { Object.assign(filtroPed, { comercio: '', repartidor: '', desde: '' }); recargar(); };
ACC['ped-filtros'] = () => {
  const { cs, rs } = window.__ped;
  dialogo(h`<form class="form"><h2 class="ancho">Filtrar pedidos</h2>
    <label class="ancho">Comercio <select name="comercio"><option value="">Todos</option>${cs.map((c) => crudo(h`<option value="${c.id}" ${c.id === filtroPed.comercio ? 'selected' : ''}>${c.name}</option>`))}</select></label>
    <label class="ancho">Repartidor <select name="repartidor"><option value="">Todos</option>${rs.map((r) => crudo(h`<option value="${r.id}" ${r.id === filtroPed.repartidor ? 'selected' : ''}>${r.full_name}</option>`))}</select></label>
    <label class="ancho">Desde el día <input type="date" name="desde" value="${filtroPed.desde}"></label>
    ${crudo(botonesDialogo('Aplicar'))}</form>`, (v) => { Object.assign(filtroPed, v); recargar(); });
};
ACC.pedido = async ({ id }) => {
  const o = await intentar(() => GET(`/api/pedidos/${id}`));
  if (!o) return;
  const plan = o.payment_plan ?? {};
  const fila = (a, b) => crudo(h`<tr><td>${a}</td><td class="num">${b}</td></tr>`);
  dialogo(h`<div class="cabeza"><div><h2>${o.code}</h2><p class="sutil">${NOMBRE_RUBRO[o.category_id] ?? o.category_id} · creado ${fechaHora(o.created_at)}</p></div>${crudo(chipEstadoPedido(estadoPedido(o)))}</div>
    ${o.shipping_mode === 'intercity' ? crudo(h`<div class="nota" style="border-left:4px solid var(--aviso)">
      <b>Envío fuera de la zona</b> · ${{ pending: 'esperando tu aprobación', approved: 'aprobado', rejected: 'rechazado' }[o.owner_approval?.status] ?? 'el cliente aún no termina'}
      ${o.notes ? crudo(h`<div>📦 ${o.notes}</div>`) : ''}
      ${o.pickup_lat != null ? crudo(h`<div>Recoger en: <a target="_blank" rel="noopener" href="https://maps.google.com/?q=${o.pickup_lat},${o.pickup_lng}">ver mapa</a></div>`) : ''}
      ${o.dropoff_text ? crudo(h`<div>Llevar a: ${o.dropoff_text}</div>`) : ''}
      ${o.owner_approval?.status === 'pending' && o.status === 'draft' && esDueno() ? crudo(h`<div class="acciones" style="margin-top:8px"><button class="peligro" data-acc="rechazar-envio" data-id="${o.id}">Rechazar</button>
        <button class="primario" data-acc="aprobar-envio" data-id="${o.id}" data-lugar="${o.destination_place ?? ''}">Aprobar y poner costo</button></div>`) : ''}</div>`) : ''}
    <h3>Cliente</h3>
    <p>${o.customer_name_snapshot ?? o.customer?.name ?? 'Sin nombre'} · ${o.customer?.wa_id ?? ''}</p>
    <p class="sutil">📍 ${o.dropoff_reference ?? 'sin referencia'}${o.dropoff_lat != null ? crudo(h` · <a target="_blank" rel="noopener" href="https://maps.google.com/?q=${o.dropoff_lat},${o.dropoff_lng}">ver mapa</a>`) : ''}</p>
    <h3>Comercio</h3><p>${o.merchant?.name ?? o.pickup_text ?? '—'}</p>
    <h3>Productos e importes</h3>
    <table><tbody>${o.items.map((i) => fila(`${Number(i.qty)} × ${i.description}`, dinero(i.line_total_minor, o.currency)))}
      ${fila(`Productos ${o.product_amount_final_minor != null ? '(ticket)' : '(estimado)'}`, dinero(o.product_amount_final_minor ?? o.product_amount_estimated_minor, o.currency))}
      ${fila(`Delivery ${o.delivery_quote?.km ? `(${Number(o.delivery_quote.km).toFixed(1)} km)` : ''}`, dinero(o.delivery_fee_minor, o.currency))}
      ${o.tip_minor ? fila('Propina', dinero(o.tip_minor, o.currency)) : ''}
      ${fila('Pago', `${plan.method === 'transfer' ? 'Transferencia' : 'Efectivo'} ${plan.tender_minor ? 'con ' + dinero(plan.tender_minor, plan.currency) : ''} ${plan.rate ? '@ ' + plan.rate : ''}`)}
    </tbody></table>
    <h3>Repartidor</h3><p>${o.rider?.full_name ?? 'Sin asignar'} ${o.rider_share_bps ? `· ${o.rider_share_bps / 100}% del delivery` : ''}</p>
    <h3>Historial</h3><ul class="linea-tiempo">${o.eventos.map((e) => crudo(h`<li><time>${hora(e.created_at)}</time><span>${ESTADOS_PEDIDO[e.to_status] ?? e.to_status} · ${e.actor_type}${e.reason ? ' · ' + e.reason : ''}</span></li>`))}</ul>
    ${o.ofertas.length ? crudo(h`<h3>Ofertas a repartidores</h3><table><thead><tr><th>Ronda</th><th>Repartidor</th><th>Resultado</th></tr></thead><tbody>
      ${o.ofertas.map((x) => crudo(h`<tr><td>${x.round}/${x.wave}</td><td>${x.rider_name ?? x.rider_id.slice(0, 8)}</td><td>${x.status}</td></tr>`))}</tbody></table>`) : ''}
    ${o.pagos.length ? crudo(h`<h3>Cobros</h3><table><tbody>${o.pagos.map((p) => fila(`${p.method} · ${p.received_by}`, `${dinero(p.amount_minor, p.currency)} ${p.rate_usd_to_dop ? '@' + p.rate_usd_to_dop : ''}`))}</tbody></table>`) : ''}
    <div class="acciones">
      ${['no_rider', 'dispatching'].includes(o.status) ? crudo(h`<button class="primario" data-acc="redespachar" data-id="${o.id}">Volver a ofrecer</button>`) : ''}
      ${o.status === 'at_pickup' ? crudo(h`<button data-acc="fijar-ticket" data-id="${o.id}">Fijar ticket</button>`) : ''}
      ${!['delivered', 'closed', 'cancelled', 'failed_delivery'].includes(o.status) ? crudo(h`<button class="peligro" data-acc="cancelar" data-id="${o.id}" data-st="${o.status}">${['picked_up', 'at_dropoff'].includes(o.status) ? 'Entrega fallida' : 'Cancelar pedido'}</button>`) : ''}
      <button data-cerrar>Cerrar</button></div>`);
};
ACC['aprobar-envio'] = ({ id, lugar }) => dialogo(h`<form class="form"><h2 class="ancho">Aprobar envío a ${lugar}</h2>
  <p class="ancho sutil">Revisa el chat: si el bot respondió bien, pon lo que se le cobra al cliente y a dónde lleva el repartidor el paquete. El cliente recibe el resumen y confirma con botones.</p>
  <label>Costo total del envío (RD$) <input name="costo" inputmode="decimal" required></label>
  <label class="ancho">El repartidor lo lleva a <input name="llevar_a" required placeholder="Parada de guagua / oficina de mensajería"></label>
  <label class="ancho">Nota (opcional) <input name="nota"></label>${crudo(botonesDialogo('Aprobar'))}</form>`,
  async (v) => { const r = await intentar(() => POST(`/api/pedidos/${id}/aprobar-envio`, { costo_minor: aMinor(v.costo), llevar_a: v.llevar_a, nota: v.nota || null }), 'Aprobado: el cliente recibió el resumen');
    if (r) recargar(); return !!r; });
ACC['rechazar-envio'] = ({ id }) => dialogo(h`<form class="form"><h2 class="ancho">Rechazar envío</h2>
  <label class="ancho">Motivo (se le envía al cliente) <input name="motivo" required></label>${crudo(botonesDialogo('Rechazar'))}</form>`,
  async (v) => { const r = await intentar(() => POST(`/api/pedidos/${id}/rechazar-envio`, { motivo: v.motivo }), 'Envío rechazado'); if (r) recargar(); return !!r; });
ACC.redespachar = async ({ id }) => { await intentar(() => POST(`/api/pedidos/${id}/redespachar`), 'Ofrecido de nuevo'); $('#dialogo').close(); recargar(); };
ACC.cancelar = ({ id, st }) => dialogo(h`<form class="form"><h2 class="ancho">${['picked_up', 'at_dropoff'].includes(st) ? 'Marcar entrega fallida' : 'Cancelar pedido'}</h2>
  <p class="ancho sutil">Esta acción no se puede deshacer.</p>
  <label class="ancho">Motivo <input name="motivo" required></label>${crudo(botonesDialogo('Confirmar'))}</form>`,
  async (v) => { await intentar(() => POST(`/api/pedidos/${id}/transicion`, { a: ['picked_up', 'at_dropoff'].includes(st) ? 'failed_delivery' : 'cancelled', motivo: v.motivo }), 'Listo'); recargar(); });
ACC['fijar-ticket'] = ({ id }) => dialogo(h`<form class="form"><h2 class="ancho">Monto final del ticket</h2>
  <label class="ancho">Monto (RD$) <input name="monto" inputmode="decimal" required></label>${crudo(botonesDialogo())}</form>`,
  async (v) => { await intentar(() => POST(`/api/pedidos/${id}/ticket`, { monto_minor: aMinor(v.monto) }), 'Ticket guardado'); });

// ---------------------------------------------------------------- FINANZAS (solo el dueño)
let pestFin = 'deudas';
const PEST_FIN = { deudas: 'Deudas', fondos: 'Fondos', liquidaciones: 'Liquidaciones', movimientos: 'Movimientos' };
VISTAS.finanzas = async () => {
  const f = await GET(conArea('/api/finanzas'));
  window.__fin = f;
  const saldo = (r, cur) => Number(r.saldos.find((x) => x.currency === cur)?.balance_minor ?? 0);
  const deben = f.repartidores.filter((r) => saldo(r, 'DOP') > 0 || saldo(r, 'USD') > 0);
  const lesDebe = f.repartidores.filter((r) => saldo(r, 'DOP') < 0 || saldo(r, 'USD') < 0);
  const totalCobrar = { DOP: deben.reduce((s, r) => s + Math.max(0, saldo(r, 'DOP')), 0), USD: deben.reduce((s, r) => s + Math.max(0, saldo(r, 'USD')), 0) };
  const totalPagar = { DOP: sumaMinor(f.comercios.filter((c) => c.currency === 'DOP'), 'owed_minor') + lesDebe.reduce((s, r) => s + Math.max(0, -saldo(r, 'DOP')), 0),
    USD: sumaMinor(f.comercios.filter((c) => c.currency === 'USD'), 'owed_minor') + lesDebe.reduce((s, r) => s + Math.max(0, -saldo(r, 'USD')), 0) };
  const usd = (m) => (m ? h` + ${dinero(m, 'USD')}` : '');
  const cuerpo = {
    deudas: () => h`
      <div class="kpis" style="grid-template-columns:repeat(2,minmax(0,1fr))">
        <div class="deuda cobrar"><span class="etq">Le deben a la casa</span><span class="valor">${dineroCorto(totalCobrar.DOP)}${usd(totalCobrar.USD)}</span><span class="etq">${deben.length} repartidor(es)</span></div>
        <div class="deuda pagar"><span class="etq">La casa debe</span><span class="valor">${dineroCorto(totalPagar.DOP)}${usd(totalPagar.USD)}</span><span class="etq">${new Set(f.comercios.map((c) => c.merchant_id)).size} comercio(s)${lesDebe.length ? ` · ${lesDebe.length} repartidor(es)` : ''}</span></div>
      </div>
      <section class="tarjeta"><div class="cabeza"><h2>Repartidores que deben a la casa</h2></div><div class="lista">
        ${deben.length ? deben.map((r) => crudo(h`<div class="item toque" data-acc="ver-liq" data-id="${r.id}"><div class="t">${r.full_name}${r.turno?.status === 'closing' ? crudo(' <span class="chip aviso">Por liquidar</span>') : ''}</div>
          <div class="s">${resumenDesglose(r)}</div><div class="m verde">${dinero(saldo(r, 'DOP'))}${saldo(r, 'USD') > 0 ? crudo(h`<small>+ ${dinero(saldo(r, 'USD'), 'USD')}</small>`) : ''}<small>ver liquidación →</small></div></div>`))
          : crudo('<p class="vacio">Ningún repartidor debe ahora ✓</p>')}</div></section>
      <section class="tarjeta"><div class="cabeza"><h2>Comercios a los que se les debe</h2></div><div class="lista">
        ${f.comercios.length ? f.comercios.map((c) => { const peds = f.pendientes.filter((p) => p.merchant_id === c.merchant_id && p.currency === c.currency);
          return crudo(h`<div class="item"><div class="t">${c.name}${peds.length ? crudo(h` <span class="chip aviso">${peds.length} pedido${peds.length === 1 ? '' : 's'}</span>`) : ''}</div>
            <div class="s">${peds.length ? peds.map((p) => p.code + (p.rider ? ` (${p.rider})` : '')).join(', ') : 'Saldo pendiente'}</div>
            <div class="m rojo">${dinero(c.owed_minor, c.currency)}<small>por pagar</small></div>
            <div class="acciones izq"><button class="chico primario" data-acc="pagar-comercio" data-id="${c.merchant_id}" data-n="${c.name}" data-cur="${c.currency}" data-m="${c.owed_minor}">Registrar pago</button></div></div>`); })
          : crudo('<p class="vacio">No se le debe a ningún comercio ✓</p>')}</div></section>
      <section class="tarjeta"><div class="cabeza"><h2>La casa le debe a repartidores</h2></div><div class="lista">
        ${lesDebe.length ? lesDebe.map((r) => crudo(h`<div class="item toque" data-acc="ver-liq" data-id="${r.id}"><div class="t">${r.full_name}</div><div class="s">${resumenDesglose(r)}</div>
          <div class="m rojo">${dinero(-saldo(r, 'DOP'))}<small>ver liquidación →</small></div></div>`))
          : crudo('<p class="vacio">Nadie por ahora ✓ (pasa cuando un repartidor pone dinero suyo o su parte del delivery supera lo que cobró)</p>')}</div></section>`,
    fondos: () => h`
      <section class="tarjeta"><div class="cabeza"><div><h2>Fondos entregados</h2><p class="sutil">Dinero que la casa le da a un repartidor para dejar pagos los pedidos. Lo devuelve al final del día: se descuenta en su liquidación.</p></div>
        <button class="primario" data-acc="dar-fondo">+ Dar fondo</button></div>
        <div class="lista">${f.fondos.length ? f.fondos.map((m) => crudo(h`<div class="item"><div class="t">${m.rider_name ?? 'Repartidor'}</div><div class="s">${fechaHora(m.created_at)} · ${m.description}</div>
          <div class="m">${dinero(m.amount_minor, m.currency)}</div></div>`)) : crudo('<p class="vacio">Todavía no se ha entregado ningún fondo</p>')}</div></section>`,
    liquidaciones: () => h`
      <p class="nota">Cada repartidor se liquida cuando cierra su turno (escribe “terminé turno” por WhatsApp). Ahí aparece el botón <b>Liquidar</b>.</p>
      <section class="tarjeta"><div class="lista">${f.repartidores.filter((r) => r.is_active || saldo(r, 'DOP') || saldo(r, 'USD')).map((r) => crudo(h`<div class="item toque" data-acc="ver-liq" data-id="${r.id}">
        <div class="t">${r.full_name} ${r.turno?.status === 'closing' ? crudo('<span class="chip aviso">Por liquidar</span>') : r.turno?.status === 'open' ? crudo('<span class="chip info">En turno</span>') : crudo('<span class="chip">Sin turno</span>')}</div>
        <div class="s">${resumenDesglose(r)}</div>${crudo(saldoRider(saldo(r, 'DOP')))}</div>`))}</div></section>`,
    movimientos: () => h`
      <section class="tarjeta"><div class="cabeza"><div><h2>Movimientos</h2><p class="sutil">Los últimos ${f.movimientos.length} asientos del libro contable</p></div>
        <button data-acc="csv-mov">${crudo(icono('descargar', 'chico'))} CSV</button></div>
        <div class="lista">${f.movimientos.length ? f.movimientos.map((m) => crudo(h`<div class="item"><div class="t">${TIPOS_MOV[m.kind] ?? m.kind}${m.order_code ? ' · ' + m.order_code : ''}</div>
          <div class="s">${fechaHora(m.created_at)}${m.rider_name ? ' · ' + m.rider_name : ''}${m.merchant_name ? ' · ' + m.merchant_name : ''}</div>
          <div class="m">${dinero(m.amount_minor, m.currency)}</div></div>`)) : crudo('<p class="vacio">Sin movimientos todavía</p>')}</div></section>`,
  };
  return h`<div class="cabeza"><div><h1>Finanzas</h1><p class="sutil">¿Quién le debe a quién? · al momento</p></div></div>
    <div class="chips">${Object.entries(PEST_FIN).map(([k, n]) => crudo(h`<button class="filtro ${k === pestFin ? 'on' : ''}" data-acc="pest-fin" data-p="${k}">${n}</button>`))}</div>
    ${crudo(cuerpo[pestFin]())}`;
};
function resumenDesglose(r) {
  const d = r.desglose.filter((x) => x.currency === 'DOP');
  const v = (c) => Number(d.find((x) => x.component === c)?.amount_minor ?? 0);
  const partes = [];
  if (v('advance')) partes.push('fondo ' + dineroCorto(v('advance')));
  if (v('collection')) partes.push('cobró ' + dineroCorto(v('collection')));
  if (v('merchant_payment')) partes.push('pagó a comercios ' + dineroCorto(-v('merchant_payment')));
  return partes.join(' · ') || 'Sin movimientos desde su última liquidación';
}
ACC['pest-fin'] = ({ p }) => { pestFin = p; recargar(); };
ACC['ver-liq'] = ({ id }) => {
  const r = window.__fin.repartidores.find((x) => x.id === id);
  if (!r) return;
  const bloques = ['DOP', 'USD'].map((cur) => {
    const saldo = Number(r.saldos.find((x) => x.currency === cur)?.balance_minor ?? 0);
    const lineas = r.desglose.filter((x) => x.currency === cur && Number(x.amount_minor) !== 0);
    if (!saldo && !lineas.length) return '';
    const anterior = saldo - sumaMinor(lineas, 'amount_minor');
    return h`<div class="liq num">
      ${anterior ? crudo(h`<div class="l"><span>Saldo de antes</span><b>${dinero(anterior, cur)}</b></div>`) : ''}
      ${lineas.map((x) => crudo(h`<div class="l"><span>${COMPONENTES[x.component] ?? x.component}${Number(x.pedidos) ? ` (${x.pedidos} ped.)` : ''}</span>
        <b class="${Number(x.amount_minor) < 0 ? 'neg' : ''}">${Number(x.amount_minor) < 0 ? '− ' : ''}${dinero(Math.abs(x.amount_minor), cur)}</b></div>`))}
      <div class="l total"><span>${saldo > 0 ? 'Debe entregar a la casa' : saldo < 0 ? 'La casa le debe' : 'Al día'}</span><span>${dinero(Math.abs(saldo), cur)}</span></div></div>`;
  }).filter(Boolean);
  const dop = Number(r.saldos.find((x) => x.currency === 'DOP')?.balance_minor ?? 0), usd = Number(r.saldos.find((x) => x.currency === 'USD')?.balance_minor ?? 0);
  dialogo(h`<h2>Liquidación de ${r.full_name}</h2><p class="sutil">Desde su última liquidación · ${r.turno?.status === 'closing' ? 'cerró su turno' : r.turno?.status === 'open' ? 'en turno' : 'sin turno abierto'}</p>
    ${bloques.length ? crudo(bloques.join('<hr style="border:0;border-top:1px solid var(--borde);margin:4px 0">')) : crudo('<p class="vacio">Sin saldo ✓</p>')}
    <p class="nota">Las cifras salen del libro contable. El fondo se descuenta aquí mismo. Esta pantalla no recalcula nada.</p>
    <div class="acciones"><button data-cerrar>Cerrar</button>
      ${r.turno?.status === 'closing' ? crudo(h`<button class="primario" data-acc="liquidar" data-turno="${r.turno.id}" data-n="${r.full_name}" data-dop="${dop}" data-usd="${usd}">Liquidar</button>`) : ''}</div>`);
};
ACC['dar-fondo'] = () => {
  const rs = window.__fin.repartidores.filter((r) => r.is_active);
  dialogo(h`<form class="form"><h2 class="ancho">Dar fondo a un repartidor</h2>
    <label class="ancho">Repartidor <select name="rider" required>${rs.map((r) => crudo(h`<option value="${r.id}">${r.full_name}</option>`))}</select></label>
    <label>Monto <input name="monto" inputmode="decimal" required placeholder="2000"></label>
    <label>Moneda <select name="moneda"><option value="DOP">RD$</option><option value="USD">US$</option></select></label>
    <label class="ancho">Nota <input name="motivo" value="fondo del día" required></label>
    <p class="ancho sutil">Queda en el saldo del repartidor y se descuenta cuando se liquide su turno.</p>
    ${crudo(botonesDialogo('Registrar fondo'))}</form>`,
  async (v) => { const r = await intentar(() => POST(`/api/repartidores/${v.rider}/adelanto`, { monto_minor: aMinor(v.monto), moneda: v.moneda, motivo: v.motivo }), 'Fondo registrado');
    if (r) recargar(); return !!r; });
};
ACC['csv-mov'] = () => descargarCsv('movimientos.csv', [['Fecha', 'Tipo', 'Pedido', 'Repartidor', 'Comercio', 'Moneda', 'Importe', 'Descripción'],
  ...window.__fin.movimientos.map((m) => [new Date(m.created_at).toLocaleString('es-DO'), TIPOS_MOV[m.kind] ?? m.kind, m.order_code ?? '', m.rider_name ?? '', m.merchant_name ?? '',
    m.currency, (Number(m.amount_minor) / 100).toFixed(2), m.description])]);
ACC['pagar-comercio'] = ({ id, n, cur, m }) => dialogo(h`<form class="form"><h2 class="ancho">Pago a ${n}</h2>
  <label>Monto (${cur}) <input name="monto" inputmode="decimal" value="${(m / 100).toFixed(2)}" required></label>
  <label>Método <select name="metodo"><option value="transfer">Transferencia</option><option value="cash">Efectivo</option></select></label>
  <label class="ancho">Referencia / comprobante <input name="referencia"></label>${crudo(botonesDialogo('Registrar pago'))}</form>`,
  async (v) => { await intentar(() => POST(`/api/comercios/${id}/pago`, { monto_minor: aMinor(v.monto), moneda: cur, metodo: v.metodo, referencia: v.referencia || null }), 'Pago registrado'); recargar(); });
ACC.liquidar = ({ turno, n, dop, usd }) => {
  const linea = (cur, b) => (Number(b) === 0 ? '' : h`<label class="ancho">${cur === 'USD' ? 'US$' : 'RD$'} — ${Number(b) > 0 ? `${n} entrega` : 'la casa paga'} (esperado ${dinero(Math.abs(b), cur)})
    <input name="${cur}" inputmode="decimal" value="${(Math.abs(b) / 100).toFixed(2)}"></label>`);
  dialogo(h`<form class="form"><h2 class="ancho">Liquidar turno de ${n}</h2>
    <p class="ancho sutil">Escribe lo que REALMENTE se entregó o pagó. Si no coincide, queda una alarma de diferencia.</p>
    ${crudo(linea('DOP', dop))}${crudo(linea('USD', usd))}
    ${Number(dop) === 0 && Number(usd) === 0 ? crudo('<p class="ancho">Todo en cero ✓</p>') : ''}
    <label class="ancho">Método <select name="metodo"><option value="cash">Efectivo</option><option value="transfer">Transferencia</option></select></label>
    ${crudo(botonesDialogo('Liquidar'))}</form>`,
  async (v) => {
    for (const cur of ['DOP', 'USD']) {
      const b = cur === 'DOP' ? dop : usd;
      if (Number(b) === 0 && !(cur === 'DOP' && Number(usd) === 0)) continue;
      const r = await intentar(() => POST(`/api/turnos/${turno}/liquidar`, { moneda: cur, declarado_minor: v[cur] ? aMinor(v[cur]) : 0, metodo: v.metodo }));
      if (!r) return false;
    }
    avisar('Turno liquidado'); recargar();
  });
};

// ---------------------------------------------------------------- REPORTES (solo el dueño)
const hoyRD = () => new Date(Date.now() - 4 * 3600e3).toISOString().slice(0, 10);
const masDias = (d, n) => new Date(Date.parse(d + 'T00:00:00Z') + n * 864e5).toISOString().slice(0, 10);
const PERIODOS = {
  hoy: ['Hoy', () => [hoyRD(), hoyRD()]], ayer: ['Ayer', () => [masDias(hoyRD(), -1), masDias(hoyRD(), -1)]],
  d7: ['7 días', () => [masDias(hoyRD(), -6), hoyRD()]], d30: ['30 días', () => [masDias(hoyRD(), -29), hoyRD()]],
  mes: ['Este mes', () => [hoyRD().slice(0, 8) + '01', hoyRD()]],
  mesAnt: ['Mes pasado', () => { const ini = hoyRD().slice(0, 8) + '01'; const fin = masDias(ini, -1); return [fin.slice(0, 8) + '01', fin]; }],
};
const periodo = { clave: 'd7', desde: null, hasta: null };
VISTAS.reportes = async () => {
  const [desde, hasta] = periodo.clave === 'rango' ? [periodo.desde, periodo.hasta] : PERIODOS[periodo.clave][1]();
  const r = await GET(conArea(`/api/reportes?desde=${desde}&hasta=${hasta}`));
  window.__rep = r;
  const d = r.dinero.DOP, a = r.dinero_anterior.DOP;
  const deliveryProm = d.entregados ? Math.round((d.casa + d.repartidores) / d.entregados) : null;
  const rubros = Object.entries(r.pedidos.por_rubro).sort((x, y) => y[1] - x[1]);
  const colores = ['var(--petroleo)', 'var(--turq)', 'var(--turq-2)', '#9FB3AF', '#C9D6D3'];
  const estados = Object.entries(r.pedidos.por_estado).sort((x, y) => y[1] - x[1]);
  return h`<div class="cabeza"><div><h1>Reportes</h1><p class="sutil">${r.desde === r.hasta ? fechaLarga(r.desde) : `${fechaLarga(r.desde)} – ${fechaLarga(r.hasta)}`} · fuente: pedidos y libro contable</p></div>
      <button data-acc="csv-rep">${crudo(icono('descargar', 'chico'))} Exportar CSV</button></div>
    <div class="chips">${Object.entries(PERIODOS).map(([k, [n]]) => crudo(h`<button class="filtro ${k === periodo.clave ? 'on' : ''}" data-acc="periodo" data-p="${k}">${n}</button>`))}
      <button class="filtro ${periodo.clave === 'rango' ? 'on' : ''}" data-acc="rango">Rango…</button></div>
    <section class="kpis">
      <div class="kpi destacado"><div class="valor">${dineroCorto(d.casa)}</div><div class="etq">Ganancia de la casa</div><div class="det">${a.casa ? crudo(h`${pctTxt(variacion(d.casa, a.casa))} vs. período anterior`) : 'sin datos del período anterior'}</div></div>
      <div class="kpi"><div class="valor">${dineroCorto(d.repartidores)}</div><div class="etq">Ganado por repartidores</div><div class="det">${d.propinas ? 'más ' + dineroCorto(d.propinas) + ' en propinas' : 'su parte del delivery'}</div></div>
      <div class="kpi"><div class="valor num">${d.entregados}</div><div class="etq">Pedidos entregados</div><div class="det">${r.pedidos.total} pedidos en total${r.pedidos.anterior ? crudo(h` · ${pctTxt(variacion(r.pedidos.total, r.pedidos.anterior))}`) : ''}</div></div>
      <div class="kpi"><div class="valor">${deliveryProm == null ? '—' : dineroCorto(deliveryProm)}</div><div class="etq">Delivery promedio</div><div class="det">${r.pedidos.minutos_promedio != null ? `${r.pedidos.minutos_promedio} min de pedido a entrega` : 'sin entregas'}</div></div>
    </section>
    ${r.dinero.USD.entregados ? crudo(h`<p class="nota">Además, en dólares: casa ${dinero(r.dinero.USD.casa, 'USD')} · repartidores ${dinero(r.dinero.USD.repartidores, 'USD')} (${r.dinero.USD.entregados} pedidos).</p>`) : ''}
    <div class="dos">
      <section class="tarjeta"><div class="cabeza"><h2>Pedidos por día</h2></div>${grafico(r.serie.map((s) => ({ x: r.dias <= 7 ? diaCorto(s.dia) : s.dia.slice(8), v: s.pedidos })), { resaltarUltima: periodo.clave !== 'ayer' && periodo.clave !== 'mesAnt' })}</section>
      <section class="tarjeta"><div class="cabeza"><h2>Ganancia de la casa por día</h2></div>${grafico(r.serie.map((s) => ({ x: r.dias <= 7 ? diaCorto(s.dia) : s.dia.slice(8), v: Math.round(s.casa_minor / 100) })), { resaltarUltima: periodo.clave !== 'ayer' && periodo.clave !== 'mesAnt' })}</section>
    </div>
    <div class="dos">
      <section class="tarjeta"><div class="cabeza"><h2>Pedidos por rubro</h2></div>
        ${rubros.length ? crudo(h`<div class="barra-h">${rubros.map(([, n], i) => crudo(h`<span style="width:${(n / r.pedidos.total) * 100}%;background:${colores[i % colores.length]}"></span>`))}</div>
        <div class="lista" style="margin-top:10px">${rubros.map(([k, n], i) => crudo(h`<div class="item"><div class="t"><span class="punto-color" style="background:${colores[i % colores.length]}"></span>${NOMBRE_RUBRO[k] ?? k}</div><div class="m num">${n}</div></div>`))}</div>`)
          : crudo('<p class="vacio">Sin pedidos en el período</p>')}</section>
      <section class="tarjeta"><div class="cabeza"><h2>Pedidos por estado</h2></div>
        <div class="lista">${estados.length ? estados.map(([k, n]) => crudo(h`<div class="item"><div class="t">${crudo(chipEstadoPedido(k))}</div><div class="m num">${n}</div></div>`)) : crudo('<p class="vacio">Sin pedidos en el período</p>')}</div></section>
    </div>
    <section class="tarjeta"><div class="cabeza"><h2>Rendimiento de repartidores</h2></div>
      <div class="lista">${r.repartidores.length ? r.repartidores.map((x) => crudo(h`<div class="item"><div class="t">${x.nombre}</div>
        <div class="s">${x.entregas} entrega${x.entregas === 1 ? '' : 's'}${x.minutos_promedio != null ? ` · ${x.minutos_promedio} min promedio` : ''}${x.propinas_minor ? ` · ${dineroCorto(x.propinas_minor)} en propinas` : ''}</div>
        <div class="m">${dinero(x.ganancia_minor)}<small>ganó</small></div></div>`)) : crudo('<p class="vacio">Sin entregas en el período</p>')}</div></section>`;
};
ACC.periodo = ({ p }) => { periodo.clave = p; recargar(); };
ACC.rango = () => dialogo(h`<form class="form"><h2 class="ancho">Rango de fechas</h2>
  <label>Desde <input type="date" name="desde" required value="${periodo.desde ?? masDias(hoyRD(), -13)}"></label>
  <label>Hasta <input type="date" name="hasta" required value="${periodo.hasta ?? hoyRD()}"></label>${crudo(botonesDialogo('Ver'))}</form>`,
  (v) => { if (v.desde > v.hasta) { avisar('“Desde” debe ser antes que “hasta”', true); return false; } Object.assign(periodo, { clave: 'rango', ...v }); recargar(); });
ACC['csv-rep'] = () => {
  const r = window.__rep;
  descargarCsv(`reporte_${r.desde}_${r.hasta}.csv`, [
    ['Reporte', `${r.desde} a ${r.hasta}`], [],
    ['Día', 'Pedidos', 'Ganancia de la casa (RD$)'], ...r.serie.map((s) => [s.dia, s.pedidos, (s.casa_minor / 100).toFixed(2)]), [],
    ['Repartidor', 'Entregas', 'Ganó (RD$)', 'Propinas (RD$)', 'Minutos promedio'],
    ...r.repartidores.map((x) => [x.nombre, x.entregas, (x.ganancia_minor / 100).toFixed(2), (x.propinas_minor / 100).toFixed(2), x.minutos_promedio ?? '']), [],
    ['Total', '', 'Casa (RD$)', 'Repartidores (RD$)', 'Propinas (RD$)', 'Entregados'],
    ['', '', (r.dinero.DOP.casa / 100).toFixed(2), (r.dinero.DOP.repartidores / 100).toFixed(2), (r.dinero.DOP.propinas / 100).toFixed(2), r.dinero.DOP.entregados],
  ]);
};

// ---------------------------------------------------------------- MÁS
VISTAS.mas = async () => {
  const opcion = (ir2, ic, t, s, sec) => crudo(h`<button data-ir="${ir2}" ${sec ? crudo(h`data-acc="aj-sec" data-s="${sec}"`) : ''}><span class="ic">${crudo(icono(ic))}</span><span><b>${t}</b><small>${s}</small></span>›</button>`);
  return h`<h1>Más</h1>
    <h3>Gestión</h3>
    <section class="tarjeta menu">
      ${opcion('catalogo', 'tienda', 'Comercios y catálogo', 'Negocios, productos y precios')}
      ${opcion('repartidores', 'personas', 'Repartidores', 'Fichas, estados, rubros y saldos')}
      ${opcion('socios', 'socio', 'Socios', 'Comercios aliados, mensajerías y guaguas')}
    </section>
    ${esDueno() ? crudo(h`<h3>Configuración</h3><section class="tarjeta menu">
      ${opcion('provincias', 'mapa', 'Provincias', 'Dónde trabajas: zona, precios y comisión de cada una')}
      ${opcion('ajustes', 'moneda', 'Tasa del dólar', 'Tasa del día, igual en todas partes', 'tasa')}
      ${opcion('ajustes', 'campana', 'Alarmas y encargados', 'Quién recibe los avisos por WhatsApp', 'alarmas')}
    </section>`) : ''}
    <h3>Supervisión</h3>
    <section class="tarjeta menu">
      ${opcion('auditoria', 'escudo', 'Auditoría IA', 'Qué decidió el bot y por qué')}
    </section>
    <p class="sutil" style="text-align:center">Sesión: ${(yo.display_name ?? yo.nombre) ?? ''} · ${esDueno() ? 'Dueño' : 'Operador'}
      ${CFG.version ? crudo(h`<br>Versión ${CFG.version}${APP ? ` · app ${APP}` : ''}`) : ''}</p>`;
};

// ---------------------------------------------------------------- REPARTIDORES
let buscarRider = '';
VISTAS.repartidores = async () => {
  const rs = await GET(conArea('/api/repartidores'));
  window.__riders = rs;
  const s = (r, cur) => Number(r.saldos.find((x) => x.currency === cur)?.balance_minor ?? 0);
  const disp = rs.filter((r) => r.is_active && r.status === 'available').length;
  return h`${volver()}<div class="cabeza"><div><h1>Repartidores</h1><p class="sutil">${rs.filter((r) => r.is_active).length} activos · ${disp} disponibles ahora</p></div>
      <button class="primario" data-acc="rider-editar">+ Nuevo</button></div>
    <input id="rider-buscar" type="search" placeholder="Buscar por nombre o teléfono…" value="${buscarRider}" autocomplete="off">
    ${esDueno() ? crudo('<p class="nota">Saldo en verde = el repartidor le debe a la casa. En rojo = la casa le debe a él.</p>') : ''}
    <section class="tarjeta"><div class="lista" id="rider-lista">
    ${rs.map((r) => crudo(h`<div class="item" data-buscar="${(r.full_name + ' ' + r.wa_id).toLowerCase()}">
      <div class="t">${r.full_name} ${crudo(chipRider(r.status))}${r.is_active ? '' : crudo(' <span class="chip">Desactivado</span>')}${r.turno?.status === 'closing' ? crudo(' <span class="chip aviso">Por liquidar</span>') : ''}${areaSel ? '' : chipArea(r.area_id)}</div>
      <div class="s">${r.wa_id} · ${(r.skills ?? []).map((k) => NOMBRE_RUBRO[k] ?? k).join(', ') || 'sin rubros'} · ${r.stats?.delivered ?? 0} entregas (30 días)${r.stats?.offers_ignored ? ` · ${r.stats.offers_ignored} ofertas ignoradas` : ''}</div>
      ${esDueno() ? crudo(h`<div class="m ${s(r, 'DOP') > 0 ? 'verde' : s(r, 'DOP') < 0 ? 'rojo' : ''}">${dinero(Math.abs(s(r, 'DOP')))}${s(r, 'USD') ? crudo(h`<small>${dinero(s(r, 'USD'), 'USD')}</small>`) : ''}<small>${s(r, 'DOP') > 0 ? 'debe a la casa' : s(r, 'DOP') < 0 ? 'la casa le debe' : 'al día'}</small></div>`) : ''}
      <div class="acciones izq">
        <button class="chico" data-acc="rider-estado" data-id="${r.id}">Cambiar estado</button>
        ${esDueno() ? crudo(h`<button class="chico" data-acc="rider-adelanto" data-id="${r.id}" data-n="${r.full_name}">Dar fondo</button>`) : ''}
        ${esDueno() && r.turno?.status === 'closing' ? crudo(h`<button class="chico primario" data-acc="liquidar" data-turno="${r.turno.id}" data-n="${r.full_name}" data-dop="${s(r, 'DOP')}" data-usd="${s(r, 'USD')}">Liquidar</button>`) : ''}
        <button class="chico" data-acc="rider-editar" data-id="${r.id}">Editar</button></div></div>`))}
    ${rs.length ? '' : crudo('<p class="vacio">Sin repartidores todavía</p>')}</div></section>`;
};
VISTAS.repartidores.despues = () => {
  const filtrar = () => { const q = buscarRider.trim().toLowerCase(); document.querySelectorAll('#rider-lista [data-buscar]').forEach((x) => { x.hidden = q && !x.dataset.buscar.includes(q); }); };
  $('#rider-buscar').oninput = (e) => { buscarRider = e.target.value; filtrar(); };
  filtrar();
};
ACC['rider-editar'] = ({ id }) => {
  const x = id ? (window.__riders ?? []).find((r) => r.id === id) : { skills: ['comida'], max_concurrent: 1, is_active: true };
  dialogo(h`<form class="form"><h2 class="ancho">${x.id ? 'Editar' : 'Nuevo'} repartidor</h2>
    <label>Nombre <input name="full_name" value="${x.full_name ?? ''}" required></label>
    <label>WhatsApp <input name="wa_id" value="${x.wa_id ?? ''}" inputmode="numeric" placeholder="1809…" required></label>
    ${campoArea(x.area_id)}
    <label>Pedidos a la vez <input name="max_concurrent" type="number" min="1" max="4" value="${x.max_concurrent}"></label>
    <label>Vehículo <input name="vehicle" value="${x.vehicle ?? ''}"></label>
    <fieldset class="ancho fila" style="border:0;padding:0;margin:0"><legend class="sutil" style="margin-bottom:4px">Rubros que atiende</legend>${RUBROS.map((k) => crudo(h`<label class="check"><input type="checkbox" name="sk_${k}" ${x.skills?.includes(k) ? 'checked' : ''}>${NOMBRE_RUBRO[k]}</label>`))}</fieldset>
    <label class="ancho check"><input type="checkbox" name="is_active" ${x.is_active ? 'checked' : ''}> Activo</label>
    ${crudo(botonesDialogo())}</form>`,
  async (v) => { const r2 = await intentar(() => POST('/api/repartidores', { id: x.id, full_name: v.full_name, wa_id: v.wa_id, max_concurrent: Number(v.max_concurrent), vehicle: v.vehicle, area_id: v.area_id,
    skills: RUBROS.filter((k) => v['sk_' + k]), is_active: !!v.is_active }), 'Guardado'); if (r2) recargar(); return !!r2; });
};
ACC['rider-estado'] = ({ id }) => dialogo(h`<form class="form"><h2 class="ancho">Cambiar estado</h2>
  <label class="ancho">Estado <select name="a">${Object.entries(ESTADOS_REP).map(([k, [n]]) => crudo(h`<option value="${k}">${n}</option>`))}</select></label>
  <label class="ancho">Nota <input name="nota"></label>${crudo(botonesDialogo())}</form>`,
  async (v) => { await intentar(() => POST(`/api/repartidores/${id}/estado`, v), 'Estado cambiado'); recargar(); });
ACC['rider-adelanto'] = ({ id, n }) => dialogo(h`<form class="form"><h2 class="ancho">Fondo para ${n}</h2>
  <label>Monto <input name="monto" inputmode="decimal" required placeholder="2000"></label><label>Moneda <select name="moneda"><option value="DOP">RD$</option><option value="USD">US$</option></select></label>
  <label class="ancho">Nota <input name="motivo" value="fondo del día" required></label>
  <p class="ancho sutil">Lo devuelve al final del día: se descuenta en su liquidación.</p>${crudo(botonesDialogo('Registrar fondo'))}</form>`,
  async (v) => { await intentar(() => POST(`/api/repartidores/${id}/adelanto`, { monto_minor: aMinor(v.monto), moneda: v.moneda, motivo: v.motivo }), 'Fondo registrado'); recargar(); });

// ---------------------------------------------------------------- COMERCIOS Y CATÁLOGO
let comercioSel = null;
VISTAS.catalogo = async () => {
  const cs = await GET(conArea('/api/comercios'));
  window.__comercios = cs;
  if (!cs.some((c) => c.id === comercioSel)) comercioSel = cs[0]?.id ?? null;
  const [items, menus] = comercioSel ? await Promise.all([GET('/api/catalogo?comercio=' + comercioSel), GET(`/api/comercios/${comercioSel}/menus`)]) : [[], []];
  window.__items = items; window.__menus = menus;
  const viejo = (t) => (Date.now() - new Date(t)) / 864e5 > 7;
  const sel = cs.find((c) => c.id === comercioSel);
  return h`${volver()}<div class="cabeza"><div><h1>Comercios y catálogo</h1><p class="sutil">La IA solo ofrece lo que está aquí. Un precio sin verificar en 7 días se anuncia como referencial.</p></div></div>
    <div class="dos">
    <section class="tarjeta"><div class="cabeza"><h2>Comercios</h2><button class="chico primario" data-acc="comercio">+ Nuevo</button></div>
      <div class="lista">${cs.length ? cs.map((c) => crudo(h`<div class="item toque ${c.id === comercioSel ? 'activo' : ''}" data-acc="sel-comercio" data-id="${c.id}">
        <div class="t">${c.name}${c.is_active ? '' : crudo(' <span class="chip">Inactivo</span>')}${c.lat == null ? crudo(' <span class="chip aviso">Sin ubicación</span>') : ''}${areaSel ? '' : chipArea(c.area_id)}</div>
        <div class="s">${NOMBRE_RUBRO[c.category_id] ?? c.category_id}${c.phone ? ' · ' + c.phone : ''}</div></div>`)) : crudo('<p class="vacio">Sin comercios todavía</p>')}</div></section>
    <section class="tarjeta"><div class="cabeza"><div><h2>${sel?.name ?? 'Productos'}</h2>${sel ? crudo(h`<p class="sutil">${sel.address_text ?? ''}${sel.default_payer === 'owner' ? ' · le paga el dueño' : ' · le paga el repartidor'}</p>`) : ''}</div>
      ${sel ? crudo(h`<div class="fila"><button class="chico" data-acc="comercio" data-id="${sel.id}">Editar comercio</button><button class="chico primario" data-acc="item">+ Producto</button></div>`) : ''}</div>
      ${sel ? crudo(h`<div class="menus"><div class="cabeza"><div><h3>Menú en fotos</h3><p class="sutil">El bot lo envía y toma pedidos de ahí. No hace falta poner precios.</p></div>
        <label class="boton" id="menu-boton">+ Menú<input type="file" id="menu-archivos" accept="image/*" multiple></label></div>
        <p class="nota" id="menu-estado" hidden></p>
        ${menus.length ? crudo(h`<div class="tira">${menus.map((m) => crudo(h`<button type="button" data-acc="menu" data-id="${m.id}"><img src="${m.image_url}" alt="${m.title}" loading="lazy"><span>${m.title}</span>
          ${m.image_status === 'lista' ? '' : crudo(h`<span class="chip aviso">${m.image_status === 'revisar' ? 'Revisar' : 'Sin leer aún'}</span>`)}</button>`))}</div>`) : ''}</div><h3>Productos con precio</h3>`) : ''}
      <div class="lista">${items.length ? items.map((i) => crudo(h`<div class="item toque" data-acc="item" data-id="${i.id}">
        <div class="t">${i.image_url ? crudo(h`<img class="mini" src="${i.image_url}" alt="" loading="lazy">`) : ''}${i.name} ${i.image_status && i.image_status !== 'lista' ? crudo(h`<span class="chip aviso">${ESTADO_FOTO[i.image_status][0]}</span>`) : ''}${crudo(i.is_available ? '' : '<span class="chip">No disponible</span>')}${crudo(viejo(i.last_verified_at) ? ' <span class="chip aviso">Referencial</span>' : '')}${i.requires_prescription ? crudo(' <span class="chip info">Receta</span>') : ''}</div>
        <div class="s">${i.description ?? ''}</div><div class="m">${dinero(i.price_minor, i.currency)}</div></div>`)) : crudo('<p class="vacio">Sin productos</p>')}</div></section>
    </div>`;
};
VISTAS.catalogo.despues = () => {
  const entrada = $('#menu-archivos'); if (!entrada) return;
  entrada.onchange = async () => {
    const archivos = [...entrada.files], comercio = comercioSel, nota = $('#menu-estado');
    if (!archivos.length) return;
    entrada.disabled = true; nota.hidden = false;
    let listos = 0, revisar = 0, luego = 0, error = '';
    for (const [n, a] of archivos.entries()) {
      nota.textContent = `La IA está leyendo el menú (${n + 1} de ${archivos.length})… No cierres la app.`;
      let foto;
      try { foto = await achicarFoto(a, 2000); } catch { error = `No se pudo abrir "${a.name}". Prueba con JPG o PNG.`; continue; }
      try { const m = await POST(`/api/comercios/${comercio}/menus`, { base64: foto }); if (m.image_status === 'lista') listos++; else if (m.image_status === 'revisar') revisar++; else luego++; }
      catch (e) { error = e.message; }
    }
    if (vistaActual === 'catalogo') await recargar();
    avisar([error, listos && `${listos} ${listos === 1 ? 'menú listo' : 'menús listos'}`, revisar && `${revisar} por revisar (tócalo)`, luego && `${luego} se leerá en unos minutos`].filter(Boolean).join(' · '), !!error);
  };
};
ACC.menu = ({ id }) => {
  const m = window.__menus.find((x) => x.id === id), i = m.image_info ?? {};
  dialogo(h`<h2>${m.title}</h2><img class="grande" src="${m.image_url}" alt="${m.title}">
    <div><span class="chip ${ESTADO_FOTO[m.image_status][1]}">${ESTADO_FOTO[m.image_status][0]}</span></div>
    ${(i.motivos ?? []).map((x) => crudo(h`<p class="nota">${x}</p>`))}
    ${m.texto ? crudo(h`<details><summary>La IA leyó ${i.productos ?? ''} productos</summary><p class="sutil">${m.texto.split(' | ').map((s) => crudo(h`${s}<br>`))}</p></details>`) : i.descripcion ? crudo(h`<p class="sutil"><b>La IA ve:</b> ${i.descripcion}</p>`) : ''}
    <div class="acciones"><button data-acc="menu-quitar" data-id="${m.id}">Quitar</button>${m.image_status === 'revisar' ? crudo(h`<button data-acc="menu-aprobar" data-id="${m.id}">Está bien, usarlo</button>`) : ''}<button class="primario" data-cerrar>Cerrar</button></div>`);
};
ACC['menu-quitar'] = async ({ id }) => { if (await intentar(() => POST(`/api/menus/${id}/quitar`), 'Menú quitado')) { $('#dialogo').close(); recargar(); } };
ACC['menu-aprobar'] = async ({ id }) => { if (await intentar(() => POST(`/api/menus/${id}/aprobar`), 'Listo: el bot ya puede enviarlo')) { $('#dialogo').close(); recargar(); } };
ACC['sel-comercio'] = ({ id }) => { comercioSel = id; recargar(); };
ACC.comercio = ({ id }) => {
  const x = id ? window.__comercios.find((c) => c.id === id) : { category_id: 'comida', is_active: true, default_payer: 'rider' };
  dialogo(h`<form class="form"><h2 class="ancho">${x.id ? 'Editar' : 'Nuevo'} comercio</h2>
    <label class="ancho">Nombre <input name="name" value="${x.name ?? ''}" required></label>
    <label>Rubro <select name="category_id">${RUBROS.map((k) => crudo(h`<option value="${k}" ${k === x.category_id ? 'selected' : ''}>${NOMBRE_RUBRO[k]}</option>`))}</select></label>
    <label>Teléfono <input name="phone" value="${x.phone ?? ''}"></label>
    ${campoArea(x.area_id)}
    <label class="ancho">Dirección <input name="address_text" value="${x.address_text ?? ''}"></label>
    <label>Latitud <input name="lat" value="${x.lat ?? ''}" inputmode="decimal" placeholder="18.61…"></label>
    <label>Longitud <input name="lng" value="${x.lng ?? ''}" inputmode="decimal" placeholder="-68.70…"></label>
    <label>¿Quién le paga? <select name="default_payer"><option value="rider" ${x.default_payer === 'rider' ? 'selected' : ''}>El repartidor</option><option value="owner" ${x.default_payer === 'owner' ? 'selected' : ''}>El dueño (transferencia)</option></select></label>
    <label class="check"><input type="checkbox" name="is_active" ${x.is_active ? 'checked' : ''}> Activo</label>
    <label class="ancho">Nota para el repartidor <input name="notes_for_rider" value="${x.notes_for_rider ?? ''}"></label>
    <p class="ancho sutil">La ubicación es necesaria para cobrar el delivery por distancia (en Google Maps: mantén presionado el lugar y copia las coordenadas).</p>
    ${crudo(botonesDialogo())}</form>`,
  async (v) => { const r = await intentar(() => POST('/api/comercios', { ...v, id: x.id, lat: v.lat ? Number(v.lat) : null, lng: v.lng ? Number(v.lng) : null, is_active: !!v.is_active }), 'Guardado');
    if (r) { comercioSel = r.id; recargar(); } return !!r; });
};
ACC.item = ({ id }) => {
  const x = id ? window.__items.find((i) => i.id === id) : { currency: 'DOP', is_available: true };
  dialogo(h`<form class="form"><h2 class="ancho">${x.id ? 'Editar' : 'Nuevo'} producto</h2>
    <label class="ancho">Nombre <input name="name" value="${x.name ?? ''}" required></label>
    <label class="ancho">Descripción <input name="description" value="${x.description ?? ''}"></label>
    <label>Precio <input name="precio" inputmode="decimal" value="${x.price_minor != null ? (x.price_minor / 100).toFixed(2) : ''}" required></label>
    <label>Moneda <select name="currency"><option value="DOP" ${x.currency === 'DOP' ? 'selected' : ''}>RD$</option><option value="USD" ${x.currency === 'USD' ? 'selected' : ''}>US$</option></select></label>
    <div class="ancho foto">
      <div class="marco" id="foto-marco">${x.image_url ? crudo(h`<img src="${x.image_url}" alt="Foto de ${x.name}">`) : crudo('<span class="sutil">Sin foto</span>')}</div>
      <div class="datos"><div class="fila"><label class="boton">${x.image_url ? 'Cambiar foto' : 'Elegir foto'}<input type="file" id="foto-archivo" accept="image/*"></label>
        ${x.image_url ? crudo(h`<button type="button" class="chico" data-acc="foto-quitar" data-id="${x.id}">Quitar</button>`) : ''}</div>
        <div id="foto-estado">${x.image_status ? crudo(h`<span class="chip ${ESTADO_FOTO[x.image_status][1]}">${ESTADO_FOTO[x.image_status][0]}</span>
          ${(x.image_info?.motivos ?? []).map((m) => crudo(h`<p class="nota">${m}</p>`))}
          ${x.image_info?.descripcion ? crudo(h`<p class="sutil"><b>La IA ve:</b> ${x.image_info.descripcion}</p>`) : ''}
          ${x.image_status === 'revisar' ? crudo(h`<button type="button" class="chico" data-acc="foto-aprobar" data-id="${x.id}">Está bien, usarla</button>`) : ''}`)
          : crudo('<p class="sutil">La IA la mira al guardar. El bot se la envía al cliente cuando pide verla.</p>')}</div></div></div>
    <label class="ancho">Palabras para buscar (separadas por coma) <input name="tags" value="${(x.tags ?? []).join(', ')}"></label>
    <label class="check"><input type="checkbox" name="is_available" ${x.is_available ? 'checked' : ''}> Disponible</label>
    <label class="check"><input type="checkbox" name="requires_prescription" ${x.requires_prescription ? 'checked' : ''}> Requiere receta</label>
    <p class="ancho sutil">Guardar marca el precio como verificado hoy.</p>${crudo(botonesDialogo())}</form>`,
  async (v, f) => {
    const guardar = f.querySelector('button.primario');
    if (guardar.disabled) return false;
    guardar.disabled = true;
    try {
    const r = await intentar(() => POST('/api/catalogo', { id: x.id, foto_nueva: !!foto, merchant_id: comercioSel, name: v.name, description: v.description || null,
    price_minor: aMinor(v.precio), currency: v.currency, tags: v.tags.split(',').map((t) => t.trim()).filter(Boolean),
    is_available: !!v.is_available, requires_prescription: !!v.requires_prescription }), 'Guardado');
    if (!r) return false;
    if (!foto) { recargar(); return true; }
    x.id = r.id;   // si la foto falla, el siguiente intento edita este producto en vez de crear otro
    $('#foto-estado').innerHTML = '<p class="sutil">La IA está mirando la foto…</p>';
    const con = await intentar(() => POST(`/api/catalogo/${r.id}/foto`, { base64: foto }));
    if (!con) { $('#foto-estado').innerHTML = '<p class="nota">El producto se guardó, pero la foto no. Toca Guardar para probar otra vez.</p>'; recargar(); return false; }
    await recargar();
    if (con.image_status === 'revisar') { ACC.item({ id: con.id }); return false; }
    avisar(con.image_status === 'lista' ? 'Foto lista: el bot ya puede enviarla' : 'Foto guardada. La IA la mirará en unos minutos');
    return true;
    } finally { guardar.disabled = false; }
  });
  let foto = null;
  $('#foto-archivo').onchange = async (e) => {
    const archivo = e.target.files[0]; if (!archivo) return;
    try { foto = await achicarFoto(archivo); } catch { e.target.value = ''; return avisar('No se pudo abrir esa foto. Prueba con una JPG o PNG.', true); }
    $('#foto-marco').innerHTML = `<img src="data:image/jpeg;base64,${foto}" alt="Foto elegida">`;
    $('#foto-estado').innerHTML = '<p class="sutil">Toca Guardar para subirla.</p>';
  };
};
// La foto se achica en el teléfono (máx. 1280 px, o 2000 si es un menú; JPG): sube rápido y WhatsApp la acepta. De paso pierde la ubicación GPS.
async function achicarFoto(archivo, maximo = 1280) {
  const url = URL.createObjectURL(archivo);
  try {
    const img = new Image(); img.src = url; await img.decode();
    const k = Math.min(1, maximo / Math.max(img.naturalWidth, img.naturalHeight));
    const c = document.createElement('canvas'); c.width = Math.round(img.naturalWidth * k); c.height = Math.round(img.naturalHeight * k);
    const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height);
    return c.toDataURL('image/jpeg', 0.85).split(',')[1];
  } finally { URL.revokeObjectURL(url); }
}
ACC['foto-quitar'] = async ({ id }) => { if (await intentar(() => POST(`/api/catalogo/${id}/foto/quitar`), 'Foto quitada')) { $('#dialogo').close(); recargar(); } };
ACC['foto-aprobar'] = async ({ id }) => { if (await intentar(() => POST(`/api/catalogo/${id}/foto/aprobar`), 'Listo: el bot ya puede enviarla')) { $('#dialogo').close(); recargar(); } };

// ---------------------------------------------------------------- SOCIOS
const TIPOS_SOCIO = { comercio: 'Comercio', cadena: 'Cadena', proveedor: 'Proveedor', mensajeria: 'Mensajería / guagua', otro: 'Otro' };
VISTAS.socios = async () => {
  const [ss, cs] = await Promise.all([GET('/api/socios'), GET('/api/comercios')]);
  window.__comercios = cs; window.__socios = ss;
  return h`${volver()}<div class="cabeza"><div><h1>Socios</h1><p class="sutil">Sus números NO se atienden como clientes: el bot los reconoce, les da su menú y te pasa sus mensajes.</p></div>
      <button class="primario" data-acc="socio">+ Nuevo socio</button></div>
    <section class="tarjeta"><div class="lista">
    ${ss.length ? ss.map((x) => crudo(h`<div class="item toque" data-acc="socio" data-id="${x.id}"><div class="t">${x.name} <span class="chip turq">${TIPOS_SOCIO[x.kind] ?? x.kind}</span>${x.is_active ? '' : crudo(' <span class="chip">Inactivo</span>')}</div>
      <div class="s">${cs.find((c) => c.id === x.merchant_id)?.name ? 'Comercio: ' + cs.find((c) => c.id === x.merchant_id).name + ' · ' : ''}${x.numeros.map((n) => n.wa_id + (n.contact_name ? ` (${n.contact_name})` : '')).join(', ') || 'sin números'}</div></div>`))
      : crudo('<p class="vacio">Sin socios todavía</p>')}</div></section>`;
};
ACC.socio = ({ id }) => {
  const x = id ? window.__socios.find((s) => s.id === id) : { kind: 'comercio', is_active: true, numeros: [] };
  const cs = window.__comercios ?? [];
  dialogo(h`<form class="form"><h2 class="ancho">${x.id ? 'Editar' : 'Nuevo'} socio</h2>
    <label class="ancho">Nombre <input name="name" value="${x.name ?? ''}" required placeholder="Pollos Don Beto, Expreso Higüey…"></label>
    <label>Tipo <select name="kind">${Object.entries(TIPOS_SOCIO).map(([k, n]) => crudo(h`<option value="${k}" ${k === x.kind ? 'selected' : ''}>${n}</option>`))}</select></label>
    <label>Comercio del catálogo <select name="merchant_id"><option value="">— ninguno —</option>${cs.map((c) => crudo(h`<option value="${c.id}" ${c.id === x.merchant_id ? 'selected' : ''}>${c.name}</option>`))}</select></label>
    <label class="ancho">Números de WhatsApp (uno por línea: número, nombre de la persona) <textarea name="numeros" rows="4" placeholder="18095551234, María (caja)">${x.numeros.map((n) => n.wa_id + (n.contact_name ? ', ' + n.contact_name : '')).join('\n')}</textarea></label>
    <label class="ancho">Notas <input name="notes" value="${x.notes ?? ''}"></label>
    <label class="check"><input type="checkbox" name="is_active" ${x.is_active ? 'checked' : ''}> Activo</label>
    ${crudo(botonesDialogo())}</form>`,
  async (v) => {
    const numeros = v.numeros.split('\n').map((l) => l.trim()).filter(Boolean).map((l) => { const [w, ...n] = l.split(','); return { wa_id: w.trim(), contact_name: n.join(',').trim() || null }; });
    const r = await intentar(() => POST('/api/socios', { id: x.id, name: v.name, kind: v.kind, merchant_id: v.merchant_id || null, notes: v.notes || null, is_active: !!v.is_active, numeros }), 'Socio guardado');
    if (r) recargar(); return !!r;
  });
};

// ---------------------------------------------------------------- CONFIGURACIÓN (por secciones; solo el dueño)
// ---------------------------------------------------------------- PROVINCIAS (áreas de trabajo; solo el dueño)
// Pueblo cabecera de cada provincia (coordenadas de GeoNames): solo sirve para rellenar el formulario, todo se puede cambiar
const PROVINCIAS = [
  ['Azua', 'Azua', 18.4532, -70.7349],
  ['Bahoruco', 'Neiba', 18.4898, -71.4189],
  ['Barahona', 'Barahona', 18.2086, -71.1007],
  ['Bávaro – Punta Cana', 'Bávaro, Punta Cana', 18.6391, -68.4192],
  ['Dajabón', 'Dajabón', 19.5481, -71.7082],
  ['Distrito Nacional', 'Santo Domingo', 18.4719, -69.8923],
  ['Duarte', 'San Francisco de Macorís', 19.2938, -70.2529],
  ['El Seibo', 'El Seibo', 18.7648, -69.0399],
  ['Elías Piña', 'Comendador', 18.8776, -71.7032],
  ['Espaillat', 'Moca', 19.3929, -70.5235],
  ['Hato Mayor', 'Hato Mayor', 18.7658, -69.2558],
  ['Hermanas Mirabal', 'Salcedo', 19.3777, -70.4172],
  ['Independencia', 'Jimaní', 18.4878, -71.8515],
  ['La Altagracia', 'Higüey', 18.615, -68.708],
  ['La Romana', 'La Romana', 18.4233, -68.9664],
  ['La Vega', 'La Vega', 19.2203, -70.531],
  ['María Trinidad Sánchez', 'Nagua', 19.3832, -69.8474],
  ['Monseñor Nouel', 'Bonao', 18.9415, -70.4111],
  ['Monte Cristi', 'Monte Cristi', 19.848, -71.646],
  ['Monte Plata', 'Monte Plata', 18.8075, -69.7843],
  ['Pedernales', 'Pedernales', 18.0356, -71.7467],
  ['Peravia', 'Baní', 18.2797, -70.3318],
  ['Puerto Plata', 'Puerto Plata', 19.7934, -70.6884],
  ['Samaná', 'Samaná', 19.204, -69.3341],
  ['San Cristóbal', 'San Cristóbal', 18.4171, -70.1068],
  ['San José de Ocoa', 'San José de Ocoa', 18.5469, -70.5069],
  ['San Juan', 'San Juan de la Maguana', 18.8064, -71.2263],
  ['San Pedro de Macorís', 'San Pedro de Macorís', 18.4539, -69.3086],
  ['Sánchez Ramírez', 'Cotuí', 19.0539, -70.1512],
  ['Santiago', 'Santiago', 19.4504, -70.6909],
  ['Santiago Rodríguez', 'Sabaneta', 19.4784, -71.3393],
  ['Santo Domingo', 'Santo Domingo Este', 18.4851, -69.8476],
  ['Valverde', 'Mao', 19.5491, -71.0781],
];
const FUERA_COMUN = ['Santo Domingo', 'Santiago', 'La Romana', 'San Pedro de Macorís', 'Higüey', 'Bávaro', 'Punta Cana', 'Puerto Plata', 'La Vega', 'San Cristóbal', 'Samaná', 'Barahona'];
const rd = (x) => (x == null ? '' : (Number(x) / 100).toFixed(2));
let areaVer = null;
const chipAbierta = (a) => crudo(a.is_active ? ' <span class="chip ok">Abierta</span>' : ' <span class="chip aviso">Cerrada</span>');
VISTAS.provincias = async () => {
  const as = await GET('/api/areas');
  window.__areas = as;
  return h`${volver()}<div class="cabeza"><div><h1>Provincias</h1><p class="sutil">Cada una con su zona, precios, comisión, repartidores y comercios. Agrega más según crezca el negocio.</p></div>
      <button class="primario" data-acc="area-nueva">+ Agregar</button></div>
    <section class="tarjeta"><div class="lista">${as.map((a) => crudo(h`<div class="item toque" data-acc="area-ver" data-id="${a.id}"><div class="t">${a.name}${chipAbierta(a)}</div>
      <div class="s">${a.repartidores} repartidor(es) · ${a.comercios} comercio(s) · ${a.zona.nombre}, ${a.zona.radio_km} km</div>
      <div class="m">${dineroCorto(a.tarifa?.base_minor)}<small>delivery base</small></div></div>`))}</div></section>`;
};
ACC['area-ver'] = ({ id }) => { areaVer = id; ir('provincia'); };
const refrescarAreas = async () => { const d = await GET('/api/yo').catch(() => null); if (d) pintarAreas(d.areas); };
ACC['area-nueva'] = () => {
  const as = window.__areas, libres = PROVINCIAS.filter(([n]) => !as.some((a) => a.name.toLowerCase() === n.toLowerCase()));
  dialogo(h`<form class="form"><h2 class="ancho">Agregar provincia</h2>
    <label class="ancho">Provincia <select id="ap-cual">${libres.map(([n], i) => crudo(h`<option value="${i}">${n}</option>`))}<option value="">Otra zona…</option></select></label>
    <label class="ancho">Nombre <input name="name" required maxlength="60"></label>
    <label class="ancho">Hasta dónde repartes <input name="nombre" required></label>
    <label>Centro: latitud <input name="lat" inputmode="decimal" required></label><label>Centro: longitud <input name="lng" inputmode="decimal" required></label>
    <label>Radio (km) <input name="radio_km" inputmode="decimal" value="8" required></label>
    <label>Copiar precios de <select name="copiar_de">${as.map((a) => crudo(h`<option value="${a.id}">${a.name}</option>`))}</select></label>
    <p class="ancho nota">Empieza cerrada: el bot no la atiende hasta que la abras. Así te da tiempo de ponerle repartidores, comercios y precios.</p>
    ${crudo(botonesDialogo('Agregar'))}</form>`,
  async (v) => {
    const r = await intentar(() => POST('/api/areas', { ...v, lat: Number(v.lat), lng: Number(v.lng), radio_km: Number(v.radio_km), dentro: v.nombre,
      fuera: FUERA_COMUN.filter((x) => ![v.nombre, v.name].some((y) => y.toLowerCase().includes(x.toLowerCase()))) }), 'Provincia agregada');
    if (r) { await refrescarAreas(); areaVer = r.id; ir('provincia'); } return !!r;
  });
  const f = $('#dialogo-cuerpo form'), poner = () => { const [n, pueblo, la, ln] = libres[$('#ap-cual').value] ?? ['', '', '', '']; f.elements.name.value = n; f.nombre.value = pueblo; f.lat.value = la; f.lng.value = ln; };
  $('#ap-cual').onchange = poner; poner();
};
VISTAS.provincia = async () => {
  const as = await GET('/api/areas');
  window.__areas = as;
  const p = as.find((x) => x.id === areaVer) ?? as[0];
  areaVer = p.id;
  const [a, cs] = await Promise.all([GET('/api/ajustes?area=' + p.id), GET('/api/comercios?area=' + p.id)]);
  a.comision_bps = p.comision_bps;
  const t = p.tarifa ?? {}, z = p.zona;
  // Puntos para probar: a distintas distancias del centro (1° de latitud ≈ 111 km), más los conocidos si es la zona de Higüey
  const lugares = [0, 2, 5, 10, 20].map((k) => [k ? `a ${k} km del centro` : 'el centro', (z.centro.lat + k / 111.2).toFixed(4), z.centro.lng])
    .concat(Math.abs(z.centro.lat - 18.616) < 0.1 && Math.abs(z.centro.lng + 68.708) < 0.1 ? LUGARES : []);
  const falta = [!p.repartidores && 'repartidores', !p.comercios && 'comercios'].filter(Boolean);
  return h`${volver('provincias', 'Provincias')}<div class="cabeza"><div><h1>${p.name}${chipAbierta(p)}</h1><p class="sutil">${p.repartidores} repartidor(es) · ${p.comercios} comercio(s). Lo que cambies aquí no toca a las otras provincias.</p></div></div>
    <div class="fila"><button class="${p.is_active ? '' : 'primario'}" data-acc="area-accion" data-a="${p.is_active ? 'cerrar' : 'abrir'}">${p.is_active ? 'Cerrar provincia' : 'Abrir provincia'}</button>
      <button data-acc="area-renombrar">Cambiar nombre</button>
      <button data-acc="area-ir" data-v="repartidores">Repartidores</button><button data-acc="area-ir" data-v="catalogo">Comercios</button>
      ${p.vacia && as.length > 1 ? crudo('<button data-acc="area-accion" data-a="borrar">Borrar</button>') : ''}</div>
    ${falta.length ? crudo(h`<p class="nota">Todavía no tiene ${falta.join(' ni ')}.</p>`) : ''}
    <div class="dos">
      <form class="tarjeta form" id="f-tarifa"><h2 class="ancho">Delivery por distancia</h2>
        <p class="ancho sutil">Precio = base (incluye los primeros km) + precio por km extra. La distancia en línea recta se multiplica por el factor de calles. Se redondea hacia arriba.</p>
        <label>Base (RD$) <input name="base" inputmode="decimal" value="${rd(t.base_minor)}" required></label>
        <label>Km incluidos <input name="included_km" inputmode="decimal" value="${t.included_km ?? 2}" required></label>
        <label>Por km extra (RD$) <input name="per_km" inputmode="decimal" value="${rd(t.per_km_minor)}" required></label>
        <label>Mínimo (RD$) <input name="min" inputmode="decimal" value="${rd(t.min_minor)}"></label>
        <label>Máximo de km <input name="max_km" inputmode="decimal" value="${t.max_km ?? 15}"></label>
        <label>Factor de calles <input name="road_factor" inputmode="decimal" value="${t.road_factor ?? 1.35}"></label>
        <label>Redondear a (RD$) <input name="round_to" inputmode="decimal" value="${rd(t.round_to_minor ?? 2500)}"></label>
        <p class="ancho sutil">Más lejos del máximo de km, el pedido pasa a una persona.</p>
        <div class="acciones ancho"><button class="primario">Guardar tarifa</button></div>
        <div class="ancho seccion" style="border-top:1px solid var(--borde);padding-top:12px"><b>Probar la tarifa</b>
          <select id="q-desde">${cs.filter((c) => c.lat != null).map((c) => crudo(h`<option value="${c.lat},${c.lng}">Desde: ${c.name}</option>`))}<option value="${z.centro.lat},${z.centro.lng}">Desde: el centro</option></select>
          <select id="q-hasta">${lugares.map(([n, la, ln]) => crudo(h`<option value="${la},${ln}">Hasta: ${n}</option>`))}</select>
          <div class="fila"><button type="button" data-acc="cotizar">Cotizar</button><b id="q-res" class="num"></b></div></div>
      </form>
      <form class="tarjeta form" id="f-zona"><h2 class="ancho">Zona de reparto</h2>
        <p class="ancho sutil">Con el pin del cliente decide la distancia al centro. Las listas orientan al bot cuando el cliente escribe un lugar sin pin. Fuera de la zona: el bot lo explica, te llega una alarma y los envíos por guagua/mensajería esperan tu aprobación.</p>
        <label class="ancho">Nombre <input name="nombre" value="${z.nombre ?? ''}" required></label>
        <label>Centro: latitud <input name="lat" inputmode="decimal" value="${z.centro?.lat ?? ''}" required></label>
        <label>Centro: longitud <input name="lng" inputmode="decimal" value="${z.centro?.lng ?? ''}" required></label>
        <label>Radio (km en línea recta) <input name="radio_km" inputmode="decimal" value="${z.radio_km ?? ''}" required></label>
        <label class="ancho">Lugares dentro (separados por coma) <input name="dentro" value="${(z.dentro ?? []).join(', ')}"></label>
        <label class="ancho">Lugares fuera (ejemplos, separados por coma) <textarea name="fuera" rows="2">${(z.fuera ?? []).join(', ')}</textarea></label>
        <div class="acciones ancho"><button class="primario">Guardar zona</button></div>
        <div class="ancho seccion" style="border-top:1px solid var(--borde);padding-top:12px"><b>Probar un lugar</b>
          <select id="z-lugar">${lugares.map(([n, la, ln]) => crudo(h`<option value="${la},${ln}">${n}</option>`))}</select>
          <div class="fila"><button type="button" data-acc="probar-zona">Probar</button><b id="z-res"></b></div></div>
      </form></div>
      <form class="tarjeta form" id="f-comision"><h2 class="ancho">Comisión del repartidor</h2>
        <label class="ancho">% del delivery para el repartidor <input name="pct" inputmode="decimal" value="${(a.comision_bps ?? 6000) / 100}" required></label>
        <p class="ancho sutil">La casa se queda con el resto. Aplica a pedidos que se confirmen desde ahora; los anteriores conservan la suya.</p>
        <div class="acciones ancho"><button class="primario">Guardar comisión</button></div></form>
      <section class="tarjeta"><div class="cabeza"><h2>Historial de tarifas</h2></div><div class="lista">
        ${a.historial_tarifas.map((x) => crudo(h`<div class="item"><div class="t">Desde ${fechaHora(x.effective_from)}</div>
          <div class="s">Base ${dinero(x.base_minor)} (${x.included_km} km) · ${dinero(x.per_km_minor)} por km · máx. ${x.max_km} km</div></div>`))}</div></section>`;
};
ACC['area-ir'] = ({ v }) => { if (varias()) { areaSel = areaVer; localStorage.setItem('despacho.area', areaSel); pintarAreas(areas); } ir(v); };
ACC['area-accion'] = ({ a }) => {
  const [titulo, texto] = { abrir: ['¿Abrir esta provincia?', 'El bot empieza a tomar pedidos ahí desde ahora.'], cerrar: ['¿Cerrar esta provincia?', 'El bot deja de tomar pedidos nuevos ahí. Los que ya están en camino siguen normal y no se borra nada.'],
    borrar: ['¿Borrar esta provincia?', 'Se borran su zona y sus precios. No tiene repartidores, comercios ni pedidos.'] }[a];
  dialogo(h`<h2>${titulo}</h2><p class="sutil">${texto}</p><div class="acciones"><button data-cerrar>Cancelar</button><button class="primario" id="si-area">Sí</button></div>`);
  $('#si-area').onclick = async () => { $('#dialogo').close(); if (await intentar(() => POST('/api/areas/' + areaVer, { accion: a }), 'Listo')) { await refrescarAreas(); ir(a === 'borrar' ? 'provincias' : 'provincia'); } };
};
ACC['area-renombrar'] = () => dialogo(h`<form class="form"><h2 class="ancho">Cambiar nombre</h2><label class="ancho">Nombre <input name="name" value="${window.__areas.find((x) => x.id === areaVer).name}" required maxlength="60"></label>${crudo(botonesDialogo())}</form>`,
  async (v) => { const r = await intentar(() => POST('/api/areas/' + areaVer, { accion: 'renombrar', name: v.name }), 'Guardado'); if (r) { await refrescarAreas(); recargar(); } return !!r; });

// Lugares de ejemplo para probar la tarifa y la zona
const LUGARES = [['Higüey centro', 18.6160, -68.7080], ['Higüey norte', 18.6300, -68.7080], ['Higüey oeste', 18.6160, -68.7300], ['La Otra Banda', 18.6502, -68.6628],
  ['Bávaro (fuera)', 18.6880, -68.4510], ['Santo Domingo (fuera)', 18.4861, -69.9312]];
let ajSec = 'tasa';
const AJ_SECCIONES = { tasa: 'Tasa del dólar', alarmas: 'Alarmas y encargados' };
ACC['aj-sec'] = ({ s }) => { ajSec = s; };   // el data-ir del mismo botón abre la vista
VISTAS.ajustes = async () => {
  const [a, encs] = await Promise.all([GET('/api/ajustes'), GET('/api/ajustes/encargados')]);
  const extra = (a.ajustes ?? []).find((x) => x.key === 'alert_extra')?.value ?? [];
  const pt = a.politica_tasa ?? {};
  const secciones = {
    tasa: () => h`<div class="dos">
      <form class="tarjeta form" id="f-tasa"><h2 class="ancho">Tasa del dólar</h2>
        <p class="ancho"><b class="num" style="font-size:1.2rem">US$1 = RD$${a.tasa ?? '—'}</b>
          ${pt.mercado ? crudo(h`<br><span class="sutil">Mercado RD$${pt.mercado} (${fechaHora(pt.mercado_at)})</span>`) : ''}</p>
        ${pt.error ? crudo(h`<p class="ancho nota">⚠ ${pt.error}; se mantiene la tasa anterior.</p>`) : ''}
        <label class="ancho check"><input type="radio" name="modo" value="auto" ${pt.modo !== 'manual' ? 'checked' : ''}> Automática: mercado menos RD$
          <input name="descuento" inputmode="decimal" value="${pt.descuento ?? 5}" style="width:5rem"> (cada 6 h)</label>
        <label class="ancho check"><input type="radio" name="modo" value="manual" ${pt.modo === 'manual' ? 'checked' : ''}> Fija a mano: RD$
          <input name="tasa" inputmode="decimal" value="${a.tasa ?? ''}" style="width:6rem"></label>
        <p class="ancho sutil">El bot solo da la tasa si el cliente pregunta. Cada pedido congela la tasa al mostrar el resumen.</p>
        <div class="acciones ancho"><button class="primario">Guardar tasa</button></div></form></div>`,
    alarmas: () => h`<form class="tarjeta form" id="f-encargados"><h2 class="ancho">Quién recibe las alarmas</h2>
        <p class="ancho sutil">Además del dueño (${encs.filter((x) => !extra.some((e) => e.wa_id === x.wa_id)).map((x) => x.wa_id).join(', ') || 'sin número'}).
          Pueden marcar una alarma como atendida o responderle al cliente desde su WhatsApp. Un número por línea: <code>número, nombre</code>.${varias() ? crudo(' Para que reciba solo las de una provincia, agrégala al final: <code>número, nombre, provincia</code>.') : ''}</p>
        <label class="ancho">Encargados <textarea name="lista" rows="4" placeholder="809-555-1234, Pedro">${extra.map((x) => `${x.wa_id}, ${x.nombre}${nombreArea(x.area_id) ? ', ' + nombreArea(x.area_id) : ''}`).join('\n')}</textarea></label>
        <div class="acciones ancho"><button class="primario">Guardar encargados</button></div></form>`,
  };
  return h`${volver()}<div class="cabeza"><div><h1>${AJ_SECCIONES[ajSec]}</h1><p class="sutil">Configuración · los cambios quedan registrados</p></div></div>
    <div class="chips">${Object.entries(AJ_SECCIONES).map(([k, n]) => crudo(h`<button class="filtro ${k === ajSec ? 'on' : ''}" data-acc="aj-sec" data-ir="ajustes" data-s="${k}">${n}</button>`))}</div>
    ${crudo(secciones[ajSec]())}`;
};
const confirmar = (texto, fn) => dialogo(h`<h2>¿Guardar el cambio?</h2><p class="sutil">${texto}</p><div class="acciones"><button data-cerrar>Cancelar</button><button class="primario" id="si-conf">Guardar</button></div>`)
  || ($('#si-conf').onclick = async () => { $('#dialogo').close(); await fn(); });
const en = (id, fn) => { const f = $(id); if (f) f.onsubmit = (e) => { e.preventDefault(); fn(e.target, Object.fromEntries(new FormData(e.target))); }; };
VISTAS.provincia.despues = () => {
  en('#f-tarifa', (_, v) => confirmar('La nueva tarifa se usará en los próximos pedidos que se coticen.', async () => {
    await intentar(() => POST('/api/ajustes/tarifa', { area_id: areaVer, base_minor: aMinor(v.base), included_km: Number(v.included_km), per_km_minor: aMinor(v.per_km),
      min_minor: v.min ? aMinor(v.min) : 0, max_km: Number(v.max_km), road_factor: Number(v.road_factor), round_to_minor: aMinor(v.round_to) }), 'Tarifa guardada'); recargar(); }));
  en('#f-zona', (_, v) => confirmar('El bot usará la nueva zona desde ahora.', async () => {
    await intentar(() => POST('/api/ajustes/zona', { area_id: areaVer, nombre: v.nombre, lat: Number(v.lat), lng: Number(v.lng), radio_km: Number(v.radio_km), dentro: v.dentro, fuera: v.fuera }), 'Zona guardada'); recargar(); }));
  en('#f-comision', (f) => confirmar(`El repartidor recibirá ${f.pct.value}% del delivery en los pedidos nuevos.`, async () => {
    await intentar(() => POST('/api/ajustes/comision', { area_id: areaVer, bps: Math.round(Number(f.pct.value) * 100) }), 'Comisión guardada'); recargar(); }));
};
VISTAS.ajustes.despues = () => {
  en('#f-tasa', (f) => confirmar('La tasa nueva se usará en los próximos resúmenes.', async () => {
    const cuerpo = f.modo.value === 'auto' ? { modo: 'auto', descuento: Number(f.descuento.value) } : { modo: 'manual', tasa: Number(f.tasa.value) };
    await intentar(() => POST('/api/ajustes/tasa', cuerpo), 'Tasa guardada'); recargar(); }));
  en('#f-encargados', (f) => {
    const encargados = f.lista.value.split('\n').map((l) => l.trim()).filter(Boolean).map((l) => { const [n, nombre = '', prov = ''] = l.split(',').map((x) => x.trim());
      const a = areas.find((x) => x.name.toLowerCase() === prov.toLowerCase());
      return { wa_id: n, nombre, prov: prov && !a ? prov : '', area_id: a?.id }; });
    const mala = encargados.find((x) => x.prov);
    if (mala) { avisar(`No tienes una provincia llamada “${mala.prov}”.`, true); return; }
    confirmar(`Recibirán las alarmas ${encargados.length} encargado(s) además del dueño.`, async () => { await intentar(() => POST('/api/ajustes/encargados', { encargados }), 'Encargados guardados'); recargar(); });
  });
};
ACC['probar-zona'] = async () => {
  const [la, ln] = $('#z-lugar').value.split(',').map(Number);
  const r = await intentar(() => POST('/api/ajustes/zona/probar', { lat: la, lng: ln, area_id: areaVer }));
  if (r) $('#z-res').textContent = `${Number(r.km).toFixed(1)} km del centro → ${r.ok ? 'dentro ✓' : 'fuera ⛔'}`;
};
ACC.cotizar = async () => {
  if (!$('#q-desde').value) { avisar('Ningún comercio tiene ubicación cargada', true); return; }
  const [fl, fg] = $('#q-desde').value.split(',').map(Number), [tl, tg] = $('#q-hasta').value.split(',').map(Number);
  const q = await intentar(() => POST('/api/ajustes/cotizar', { area_id: areaVer, from_lat: fl, from_lng: fg, to_lat: tl, to_lng: tg }));
  if (q) $('#q-res').textContent = q.ok ? `${Number(q.km).toFixed(2)} km → ${dinero(q.fee_minor)}` : `Fuera de cobertura (${Number(q.km).toFixed(1)} km)`;
};

// ---------------------------------------------------------------- AUDITORÍA IA
let filtroIA = 'todas';
VISTAS.auditoria = async () => {
  const ds = await GET('/api/auditoria' + (filtroIA === 'humano' ? '?escaladas=1' : ''));
  window.__auditoria = ds;
  const vis = filtroIA === 'rechazadas' ? ds.filter((d) => !d.schema_valid && !d.escalated) : ds;
  const estado = (d) => (d.escalated ? '<span class="chip peligro">Pasó a una persona</span>' : d.schema_valid ? '<span class="chip ok">Aplicada</span>' : '<span class="chip aviso">Rechazada por las guardas</span>');
  return h`${volver()}<div class="cabeza"><div><h1>Auditoría IA</h1><p class="sutil">Cada respuesta de la IA pasa por guardas antes de tocar pedidos o dinero. La IA nunca ejecuta pagos ni cambia ajustes: solo propone.</p></div></div>
    <div class="chips">${[['todas', 'Todas'], ['humano', 'Pasaron a una persona'], ['rechazadas', 'Rechazadas']].map(([k, n]) => crudo(h`<button class="filtro ${k === filtroIA ? 'on' : ''}" data-acc="filtro-ia" data-f="${k}">${n}</button>`))}</div>
    <section class="tarjeta"><div class="lista">${vis.length ? vis.map((d) => crudo(h`<div class="item toque" data-acc="ver-ia" data-i="${ds.indexOf(d)}">
      <div class="t">${{ cliente: 'Cliente', repartidor: 'Repartidor', buscar_negocio: 'Búsqueda en internet', auditoria: 'Auditoría' }[d.agent] ?? d.agent} ${crudo(estado(d))}</div>
      <div class="s">${fechaHora(d.created_at)} · ${d.model}${(d.validation_errors ?? []).length ? ' · ' + d.validation_errors.join(', ') : ''}</div></div>`)) : crudo('<p class="vacio">Sin decisiones en este filtro</p>')}</div></section>`;
};
ACC['filtro-ia'] = ({ f }) => { filtroIA = f; recargar(); };
ACC['ver-ia'] = ({ i }) => { const d = window.__auditoria[i]; dialogo(h`<h2>${d.agent} · ${d.model}</h2><p class="sutil">${fechaHora(d.created_at)}</p><pre class="json">${JSON.stringify(d.output, null, 2)}</pre><div class="acciones"><button data-cerrar>Cerrar</button></div>`); };

// ---------------------------------------------------------------- arranque
async function vigilarAlarmas() {
  try {
    const inc = await GET('/api/incidentes');
    actualizarAlarma(inc.filter((i) => i.severity === 'critical' && i.status === 'open').length);
  } catch { /* sin conexión: se reintenta */ }
}
function iniciar(datos) {
  yo = datos ?? yo;
  $('#login').hidden = true; $('#app').hidden = false;
  pintarNav(); pintarBotonSonido(); pintarAreas(yo.areas);
  if (alarma.activa) alarma.ctx ??= new AudioContext();
  ir(sessionStorage.getItem('despacho.ir') ?? 'inicio'); sessionStorage.removeItem('despacho.ir');
  const antes = localStorage.getItem('despacho.version');
  if (CFG.version) localStorage.setItem('despacho.version', CFG.version);
  if (CFG.version && antes && antes !== CFG.version) avisar('Actualizado a la versión ' + CFG.version);
  clearInterval(iniciar.t); iniciar.t = setInterval(vigilarAlarmas, 10000);
}
if (sesion.get()) GET('/api/yo').then(iniciar).catch(mostrarLogin); else mostrarLogin();
