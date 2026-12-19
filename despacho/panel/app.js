// Panel del dueño: tablero, pedidos, simulador de WhatsApp, repartidores, catálogo, cuentas, ajustes y auditoría.
// Sin dependencias ni compilación. Todo texto que viene de la base se escapa antes de pintarlo.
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
const dinero = (minor, cur = 'DOP') => (minor == null ? '—' : `${Number(minor) < 0 ? '-' : ''}${cur === 'USD' ? 'US$' : 'RD$'}${nf.format(Math.abs(Number(minor)) / 100)}`);
const aMinor = (txt) => Math.round(Number(String(txt).replace(/[^\d.-]/g, '')) * 100);
const hora = (t) => (t ? new Date(t).toLocaleTimeString('es-DO', { hour: '2-digit', minute: '2-digit' }) : '');
const fechaHora = (t) => (t ? new Date(t).toLocaleString('es-DO', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }) : '');
const ESTADOS_PEDIDO = { draft: 'Borrador', awaiting_customer_confirmation: 'Esperando confirmación', confirmed: 'Confirmado', dispatching: 'Buscando repartidor',
  no_rider: 'Sin repartidor', assigned: 'Asignado', at_pickup: 'En el comercio', picked_up: 'En camino', at_dropoff: 'En destino',
  delivered: 'Entregado', failed_delivery: 'Entrega fallida', closed: 'Cerrado', cancelled: 'Cancelado' };
const ESTADOS_REP = { available: ['Disponible', 'ok'], busy: ['Ocupado', 'info'], paused: ['Pausa', 'aviso'], unconfirmed: ['Sin confirmar', 'aviso'],
  off_shift: ['Fuera de turno', ''], suspended: ['Suspendido', 'peligro'] };
const chipEstadoPedido = (s) => h`<span class="chip ${s === 'no_rider' ? 'peligro' : s === 'delivered' || s === 'closed' ? 'ok' : s === 'cancelled' ? '' : 'info'}">${ESTADOS_PEDIDO[s] ?? s}</span>`;
const chipRider = (s) => h`<span class="chip ${ESTADOS_REP[s]?.[1] ?? ''}">${ESTADOS_REP[s]?.[0] ?? s}</span>`;
const RUBROS = ['comida', 'farmacia', 'supermercado', 'mandados', 'paqueteria'];

function avisar(msg, mal = false) {
  const a = $('#aviso');
  a.textContent = msg; a.className = 'toast' + (mal ? ' mal' : ''); a.hidden = false;
  clearTimeout(avisar.t); avisar.t = setTimeout(() => { a.hidden = true; }, mal ? 6000 : 2500);
}
const ERRORES = {
  TARIFF_ONLY_OWNER: 'Solo el dueño puede cambiar la tarifa.', FX_RATE_OUT_OF_RANGE: 'Esa tasa no parece real (30–150).',
  MERCHANT_OVERPAY: 'Ese pago supera lo que se le debe al comercio.', ORDER_BAD_TRANSITION: 'Ese cambio de estado no está permitido.',
  RIDER_HAS_ACTIVE_ORDERS: 'El repartidor tiene pedidos activos.', SETTLE_NEEDS_ACTOR: 'Falta el responsable.', no_autorizado: 'Sesión vencida.',
  ONLY_OWNER: 'Solo el dueño puede cambiar esto.', FX_ONLY_OWNER: 'Solo el dueño cambia la tasa.', FX_BAD_DISCOUNT: 'El descuento debe estar entre 0 y 20 pesos.', BAD_PHONE: 'Hay un número que no parece válido (ej.: 809-555-1234).',
  ZONE_ONLY_OWNER: 'Solo el dueño puede cambiar la zona.', ZONE_BAD_CENTER: 'El centro no parece estar en RD.', ZONE_BAD_RADIUS: 'Radio entre 0.5 y 80 km.',
  APPROVAL_ONLY_OWNER: 'Solo el dueño aprueba envíos.', APPROVAL_NOT_PENDING: 'Ese envío ya no espera aprobación.', APPROVAL_NEEDS_DESTINATION: 'Falta a dónde lleva el paquete el repartidor.',
  BAD_WA_ID: 'Ese número no es válido (ej. 18095551234).', WA_ID_IS_RIDER: 'Ese número es de un repartidor.', BAD_PARTNER: 'Falta el nombre del socio.',
};

// ---------------------------------------------------------------- sesión y API
const sesion = {
  get: () => JSON.parse(localStorage.getItem('despacho.sesion') || 'null'),
  set: (s) => localStorage.setItem('despacho.sesion', JSON.stringify(s)),
  borrar: () => localStorage.removeItem('despacho.sesion'),
};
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
  const j = await r.json().catch(() => ({}));
  if (r.status === 401) { sesion.borrar(); mostrarLogin(); throw new Error('Sesión vencida'); }
  if (!r.ok) throw new Error(ERRORES[j.error] ?? (j.detalle || j.error || 'Error ' + r.status));
  return j;
}
const GET = (r) => api('GET', r), POST = (r, b = {}) => api('POST', r, b);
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
    await GET('/api/yo');
    iniciar();
  } catch (err) { sesion.borrar(); $('#login-error').textContent = err.message === 'Sesión vencida' ? 'Credenciales inválidas' : err.message; mostrarLogin(); }
});
$('#btn-salir').addEventListener('click', () => { sesion.borrar(); location.reload(); });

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
  const chip = $('#alarma-chip');
  chip.hidden = n === 0; chip.querySelector('span').textContent = `${n} alarma${n === 1 ? '' : 's'} sin atender`;
  document.title = n ? `(${n}) 🚨 Despacho` : 'Despacho · Panel';
  clearInterval(alarma.timer);
  if (n && alarma.activa) { pitar(); alarma.timer = setInterval(pitar, 4000); }
}
function pintarBotonSonido() { $('#btn-sonido').innerHTML = alarma.activa ? '🔔<span class="txt"> Alarma activa</span>' : '🔕<span class="txt"> Activar alarma</span>'; }
$('#btn-sonido').addEventListener('click', () => {
  alarma.activa = !alarma.activa;
  localStorage.setItem('despacho.sonido', alarma.activa ? '1' : '0');
  if (alarma.activa) { alarma.ctx ??= new AudioContext(); alarma.ctx.resume(); pitar(); }
  pintarBotonSonido(); actualizarAlarma(alarma.pendientes);
});
$('#alarma-chip').addEventListener('click', () => ir('hoy'));
// Los navegadores solo dejan sonar audio tras un toque del usuario: el primer toque reactiva la alarma
document.addEventListener('pointerdown', () => { if (alarma.activa) { alarma.ctx ??= new AudioContext(); alarma.ctx.resume(); } }, { once: true });

// ---------------------------------------------------------------- navegación
let vistaActual = 'hoy';
const VISTAS = {};
async function ir(v) {
  vistaActual = v;
  document.querySelectorAll('.pestanas button').forEach((b) => b.classList.toggle('activa', b.dataset.vista === v));
  clearInterval(sim.poll);
  const main = $('#vista');
  main.innerHTML = '<p class="vacio">Cargando…</p>';
  try { main.innerHTML = await VISTAS[v](); VISTAS[v].despues?.(); } catch (e) { main.innerHTML = h`<p class="error">${e.message}</p>`; }
}
document.querySelectorAll('.pestanas button').forEach((b) => b.addEventListener('click', () => ir(b.dataset.vista)));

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

// ---------------------------------------------------------------- HOY
VISTAS.hoy = async () => {
  const [d, incidentes] = await Promise.all([GET('/api/tablero'), GET('/api/incidentes')]);
  actualizarAlarma(incidentes.filter((i) => i.severity === 'critical' && i.status === 'open').length);
  const gan = Object.fromEntries((d.ganancias_hoy ?? []).map((g) => [g.currency, g]));
  const activos = Object.values(d.pedidos_activos ?? {}).reduce((a, b) => a + Number(b), 0);
  const disponibles = d.riders.filter((r) => r.estado === 'available').length;
  return h`
  <section class="kpis">
    <div class="kpi"><div class="valor">${d.entregados_hoy}</div><div class="etq">Entregados hoy</div></div>
    <div class="kpi"><div class="valor">${dinero(gan.DOP?.owner_revenue_minor ?? 0)}</div><div class="etq">Ganancia de la casa hoy (40% del delivery)</div></div>
    <div class="kpi"><div class="valor">${activos}</div><div class="etq">Pedidos en curso</div></div>
    <div class="kpi"><div class="valor">${disponibles}/${d.riders.length}</div><div class="etq">Repartidores disponibles</div></div>
    <div class="kpi"><div class="valor">${d.tasa ? Number(d.tasa).toFixed(2) : '—'}</div><div class="etq">Tasa US$ → RD$</div></div>
  </section>
  <section class="rejilla">
    <div class="tarjeta">
      <h2>Alarmas y pendientes</h2>
      <div class="lista">${incidentes.length ? incidentes.map(tarjetaIncidente) : crudo('<p class="vacio">Todo en orden ✅</p>')}</div>
    </div>
    <div class="tarjeta">
      <h2>Repartidores</h2>
      <div class="lista">${d.riders.map((r) => crudo(h`
        <div class="item"><div class="principal"><div>${r.nombre}</div>
          <div class="sutil num">${r.activos} activo(s) · debe ${dinero(Math.max(0, r.saldo?.DOP ?? 0))} / ${dinero(Math.max(0, r.saldo?.USD ?? 0), 'USD')} · se le debe ${dinero(Math.max(0, -(r.saldo?.DOP ?? 0)))}</div></div>
          ${crudo(chipRider(r.estado))}${r.turno === 'closing' ? crudo('<span class="chip aviso">Por liquidar</span>') : ''}</div>`))}</div>
      <h3 style="margin-top:1rem">Pedidos en curso</h3>
      <div class="fila">${Object.entries(d.pedidos_activos ?? {}).map(([s, n]) => crudo(h`<span class="chip">${ESTADOS_PEDIDO[s] ?? s}: ${n}</span>`))}</div>
      ${(d.comercios_pendientes ?? []).length ? crudo(h`<h3 style="margin-top:1rem">Comercios por pagar</h3>
        <div class="lista">${d.comercios_pendientes.map((p) => crudo(h`<div class="item"><div class="principal"><div>${p.merchant} · ${p.code}</div>
          <div class="sutil">${p.rider ?? ''}</div></div><strong class="num">${dinero(p.pending_minor, p.currency)}</strong></div>`))}</div>`) : ''}
    </div>
  </section>`;
};
function tarjetaIncidente(i) {
  return crudo(h`<div class="item incidente ${i.severity}">
    <div class="principal"><div>${i.summary}</div>
      <div class="sutil">${fechaHora(i.created_at)} · ${i.kind}${i.status === 'acknowledged' ? ' · reconocida' : ''}</div></div>
    <div class="fila">
      ${i.status === 'open' ? crudo(h`<button class="chico" data-acc="reconocer" data-id="${i.id}">Reconocer</button>`) : ''}
      ${i.conversation_id ? crudo(h`<button class="chico" data-acc="conversacion" data-id="${i.conversation_id}">Chat</button>`) : ''}
      ${i.order_id ? crudo(h`<button class="chico" data-acc="pedido" data-id="${i.order_id}">Pedido</button>`) : ''}
      <button class="chico primario" data-acc="resolver" data-id="${i.id}" data-conv="${i.conversation_id ?? ''}">Resolver</button>
    </div></div>`);
}
ACC.reconocer = async ({ id }) => { await intentar(() => POST(`/api/incidentes/${id}/reconocer`), 'Reconocida'); recargar(); };
ACC.resolver = ({ id, conv }) => dialogo(h`<form class="form"><h2 class="ancho">Resolver alarma</h2>
    <label class="ancho">¿Qué se hizo? <textarea name="resolucion" required rows="3"></textarea></label>
    ${conv ? crudo('<label class="ancho fila" style="display:flex"><input type="checkbox" name="devolver" style="width:auto" checked> Devolver la conversación al bot</label>') : ''}
    <label class="ancho fila" style="display:flex"><input type="checkbox" name="descartar" style="width:auto"> Era una falsa alarma</label>
    ${crudo(botonesDialogo('Resolver'))}</form>`,
  async (v) => { await intentar(() => POST(`/api/incidentes/${id}/resolver`, { resolucion: v.resolucion, devolver_a_bot: !!v.devolver, descartar: !!v.descartar }), 'Resuelta'); recargar(); });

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
const FILTROS = { activos: 'awaiting_customer_confirmation,confirmed,dispatching,no_rider,assigned,at_pickup,picked_up,at_dropoff',
  entregados: 'delivered,closed', cancelados: 'cancelled,failed_delivery', todos: '' };
let filtroPedidos = 'activos';
VISTAS.pedidos = async () => {
  const f = FILTROS[filtroPedidos];
  const ps = await GET('/api/pedidos?limite=100' + (f ? '&estado=' + f : ''));
  return h`<div class="tarjeta"><div class="fila" style="margin-bottom:.75rem"><h2 style="margin:0">Pedidos</h2><span class="espacio"></span>
    ${Object.keys(FILTROS).map((k) => crudo(h`<button class="chico ${k === filtroPedidos ? 'primario' : ''}" data-acc="filtro" data-f="${k}">${k}</button>`))}</div>
    <div class="tabla-scroll"><table><thead><tr><th>Código</th><th>Estado</th><th>Cliente</th><th>Rubro</th><th class="num">Productos</th><th class="num">Delivery</th><th>Hora</th></tr></thead><tbody>
    ${ps.length ? ps.map((p) => crudo(h`<tr data-acc="pedido" data-id="${p.id}" style="cursor:pointer"><td><strong>${p.code}</strong></td><td>${crudo(chipEstadoPedido(p.status))}</td>
      <td>${p.customer_name_snapshot ?? ''}</td><td>${p.category_id}</td><td class="num">${dinero(p.product_amount_final_minor ?? p.product_amount_estimated_minor, p.currency)}</td>
      <td class="num">${dinero(p.delivery_fee_minor, p.currency)}</td><td>${fechaHora(p.created_at)}</td></tr>`)) : crudo('<tr><td colspan="7" class="vacio">Sin pedidos</td></tr>')}
    </tbody></table></div></div>`;
};
ACC.filtro = ({ f }) => { filtroPedidos = f; recargar(); };
ACC.pedido = async ({ id }) => {
  const o = await intentar(() => GET(`/api/pedidos/${id}`));
  if (!o) return;
  const plan = o.payment_plan ?? {};
  dialogo(h`<h2>${o.code} ${crudo(chipEstadoPedido(o.status))}</h2>
    <div class="sutil">${o.merchant?.name ?? o.pickup_text ?? ''} → ${o.shipping_mode === 'intercity' ? '🚌 ' + (o.destination_place ?? 'fuera de la zona') : o.dropoff_reference ?? 'sin referencia'} · ${o.customer?.wa_id ?? ''}</div>
    ${o.shipping_mode === 'intercity' ? crudo(h`<div class="tarjeta" style="margin:.75rem 0;border-color:var(--aviso,#d97706)">
      <strong>Envío fuera de la zona</strong> · ${{ pending: 'esperando tu aprobación', approved: 'aprobado', rejected: 'rechazado' }[o.owner_approval?.status] ?? 'el cliente aún no termina'}
      ${o.notes ? crudo(h`<div class="sutil">📦 ${o.notes}</div>`) : ''}
      ${o.pickup_lat != null ? crudo(h`<div class="sutil">Recoger en: <a target="_blank" rel="noopener" href="https://maps.google.com/?q=${o.pickup_lat},${o.pickup_lng}">ver mapa</a></div>`) : ''}
      ${o.dropoff_text ? crudo(h`<div class="sutil">Llevar a: ${o.dropoff_text}</div>`) : ''}
      ${o.owner_approval?.status === 'pending' && o.status === 'draft' ? crudo(h`<div class="acciones"><button class="peligro" data-acc="rechazar-envio" data-id="${o.id}">Rechazar</button>
        <button class="primario" data-acc="aprobar-envio" data-id="${o.id}" data-lugar="${o.destination_place ?? ''}">Aprobar y poner costo</button></div>`) : ''}</div>`) : ''}
    <table><tbody>${o.items.map((i) => crudo(h`<tr><td>${Number(i.qty)} × ${i.description}</td><td class="num">${dinero(i.line_total_minor, o.currency)}</td></tr>`))}
      <tr><td>Productos ${o.product_amount_final_minor != null ? '(ticket)' : '(estimado)'}</td><td class="num">${dinero(o.product_amount_final_minor ?? o.product_amount_estimated_minor, o.currency)}</td></tr>
      <tr><td>Delivery ${o.delivery_quote?.km ? `(${Number(o.delivery_quote.km).toFixed(1)} km)` : ''}</td><td class="num">${dinero(o.delivery_fee_minor, o.currency)}</td></tr>
      <tr><td>Pago</td><td class="num">${plan.method === 'transfer' ? 'Transferencia' : 'Efectivo'} ${plan.tender_minor ? 'con ' + dinero(plan.tender_minor, plan.currency) : ''} ${plan.rate ? '@ ' + plan.rate : ''}</td></tr>
      <tr><td>Repartidor</td><td class="num">${o.rider?.full_name ?? '—'} ${o.rider_share_bps ? `(${o.rider_share_bps / 100}%)` : ''}</td></tr>
    </tbody></table>
    <h3>Historia</h3><ul class="linea-tiempo">${o.eventos.map((e) => crudo(h`<li><time>${hora(e.created_at)}</time><span>${ESTADOS_PEDIDO[e.to_status] ?? e.to_status} · ${e.actor_type}${e.reason ? ' · ' + e.reason : ''}</span></li>`))}</ul>
    ${o.ofertas.length ? crudo(h`<h3>Ofertas</h3><table><thead><tr><th>Ronda/ola</th><th>Repartidor</th><th>Puntaje</th><th>Resultado</th></tr></thead><tbody>
      ${o.ofertas.map((x) => crudo(h`<tr><td>${x.round}/${x.wave}</td><td>${x.rider_name ?? x.rider_id.slice(0, 8)}</td><td class="num">${x.score ?? ''}</td><td>${x.status}</td></tr>`))}</tbody></table>`) : ''}
    ${o.pagos.length ? crudo(h`<h3>Cobros</h3><table><tbody>${o.pagos.map((p) => crudo(h`<tr><td>${p.method} · ${p.received_by}</td><td class="num">${dinero(p.amount_minor, p.currency)} ${p.rate_usd_to_dop ? '@' + p.rate_usd_to_dop : ''}</td></tr>`))}</tbody></table>`) : ''}
    <div class="acciones">
      ${['no_rider', 'dispatching'].includes(o.status) ? crudo(h`<button data-acc="redespachar" data-id="${o.id}">Volver a ofrecer</button>`) : ''}
      ${o.status === 'at_pickup' ? crudo(h`<button data-acc="fijar-ticket" data-id="${o.id}">Fijar ticket</button>`) : ''}
      ${!['delivered', 'closed', 'cancelled', 'failed_delivery'].includes(o.status) ? crudo(h`<button class="peligro" data-acc="cancelar" data-id="${o.id}" data-st="${o.status}">${['picked_up', 'at_dropoff'].includes(o.status) ? 'Entrega fallida' : 'Cancelar'}</button>`) : ''}
      <button data-cerrar>Cerrar</button></div>`);
};
ACC['aprobar-envio'] = ({ id, lugar }) => dialogo(h`<form class="form"><h2 class="ancho">Aprobar envío a ${lugar}</h2>
  <p class="ancho sutil" style="margin:0">Revisa el chat: si el bot respondió bien, pon lo que se le cobra al cliente y a dónde lleva el repartidor el paquete. El cliente recibe el resumen y confirma con botones.</p>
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
  <label class="ancho">Motivo <input name="motivo" required></label>${crudo(botonesDialogo('Confirmar'))}</form>`,
  async (v) => { await intentar(() => POST(`/api/pedidos/${id}/transicion`, { a: ['picked_up', 'at_dropoff'].includes(st) ? 'failed_delivery' : 'cancelled', motivo: v.motivo }), 'Listo'); recargar(); });
ACC['fijar-ticket'] = ({ id }) => dialogo(h`<form class="form"><h2 class="ancho">Monto final del ticket</h2>
  <label class="ancho">Monto (RD$) <input name="monto" inputmode="decimal" required></label>${crudo(botonesDialogo())}</form>`,
  async (v) => { await intentar(() => POST(`/api/pedidos/${id}/ticket`, { monto_minor: aMinor(v.monto) }), 'Ticket guardado'); });

// ---------------------------------------------------------------- SIMULADOR
const sim = { activo: null, historial: null, firma: '', extra: JSON.parse(localStorage.getItem('despacho.simtel') || '[]'), poll: null, telefonos: null };
const LUGARES = [['Higüey centro', 18.6160, -68.7080], ['Higüey norte', 18.6300, -68.7080], ['Higüey oeste', 18.6160, -68.7300], ['La Otra Banda', 18.6502, -68.6628],
  ['Bávaro (fuera)', 18.6880, -68.4510], ['Santo Domingo (fuera)', 18.4861, -69.9312]];
async function leerHistorial() {
  if (!sim.activo) return false;
  const r = await GET('/sim/historial?wa_id=' + encodeURIComponent(sim.activo));
  const firma = r.mensajes.length + ':' + (r.mensajes.at(-1)?.id ?? '') + ':' + r.modo;
  if (firma === sim.firma) return false;
  sim.firma = firma; sim.historial = r;
  return true;
}
VISTAS.simulador = async () => {
  sim.telefonos = await GET('/sim/telefonos');
  const tels = [...sim.telefonos.riders.map((r) => ({ wa: r.wa_id, nombre: r.full_name, tipo: 'Repartidor', estado: r.status })),
    ...(sim.telefonos.socios ?? []).map((x) => ({ wa: x.wa_id, nombre: x.name, tipo: 'Socio' })),
    ...sim.telefonos.clientes.filter((c) => !(sim.telefonos.socios ?? []).some((x) => x.wa_id === c.wa_id)).map((c) => ({ wa: c.wa_id, nombre: c.name ?? 'Cliente', tipo: 'Cliente' })),
    ...sim.extra.filter((w) => !sim.telefonos.clientes.some((c) => c.wa_id === w) && !(sim.telefonos.socios ?? []).some((x) => x.wa_id === w)).map((w) => ({ wa: w, nombre: 'Cliente nuevo', tipo: 'Cliente' }))];
  sim.activo ??= tels.find((x) => x.tipo === 'Cliente')?.wa ?? tels[0]?.wa;
  sim.firma = ''; await leerHistorial();
  return h`<div class="sim">
    <div class="tarjeta telefonos"><h2>Teléfonos</h2><div class="lista">
      ${tels.map((x) => crudo(h`<div class="item ${x.wa === sim.activo ? 'activo' : ''}" data-acc="tel" data-wa="${x.wa}"><div class="principal"><div>${x.nombre}</div>
        <div class="sutil">${x.tipo} · ${x.wa}</div></div>${x.estado ? crudo(chipRider(x.estado)) : ''}</div>`))}
      <form id="nuevo-tel" class="fila"><input name="wa" placeholder="Nuevo número (ej. 18097771234)" inputmode="numeric"><button class="chico">Agregar</button></form>
      <p class="sutil" style="font-size:.82rem">Escribe como si fueras el cliente, el repartidor o un socio. Lo que el sistema responde aparece en su teléfono, con botones. En un solo número de prueba: <b>/cliente</b> y <b>/repartidor</b> cambian el papel.</p>
    </div></div>
    <div class="telefono"><header><strong>${tels.find((x) => x.wa === sim.activo)?.nombre ?? ''}</strong><span style="color:#cfe">${sim.activo ?? ''}</span><span class="espacio"></span><span id="modo"></span></header>
      <div class="chat" id="chat"></div>
      <form class="redactar" id="redactar">
        <select id="lugar" title="Enviar ubicación" style="width:auto"><option value="">📍</option>${LUGARES.map(([n], i) => crudo(h`<option value="${i}">${n}</option>`))}</select>
        <label title="Enviar audio" style="display:block;cursor:pointer">🎤<input type="file" id="audio" accept="audio/*" hidden></label>
        <input type="text" name="texto" placeholder="Mensaje" autocomplete="off"><button class="primario">Enviar</button></form></div></div>`;
};
VISTAS.simulador.despues = () => {
  pintarChat();
  $('#redactar').onsubmit = async (e) => { e.preventDefault(); const t = e.target.texto.value.trim(); if (!t) return; e.target.texto.value = ''; await simEnviar({ tipo: 'text', texto: t }); };
  $('#lugar').onchange = async (e) => { const l = LUGARES[e.target.value]; e.target.value = ''; if (l) await simEnviar({ tipo: 'location', lat: l[1], lng: l[2] }); };
  $('#audio').onchange = async (e) => {
    const f = e.target.files[0]; if (!f) return;
    const b64 = await new Promise((ok) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(',')[1]); r.readAsDataURL(f); });
    await simEnviar({ tipo: 'audio', media: { mime: f.type || 'audio/ogg', base64: b64 } });
  };
  $('#nuevo-tel').onsubmit = (e) => { e.preventDefault(); const w = e.target.wa.value.replace(/\D/g, ''); if (w.length < 8) return; sim.extra = [...new Set([...sim.extra, w])];
    localStorage.setItem('despacho.simtel', JSON.stringify(sim.extra)); sim.activo = w; recargar(); };
  sim.poll = setInterval(async () => { if (await leerHistorial().catch(() => false)) pintarChat(); }, 1500);
};
// Formato de WhatsApp (*negrita*, _cursiva_) sobre texto YA escapado
const formatoWa = (escapado) => escapado.replace(/\*([^*\n]+)\*/g, '<b>$1</b>').replace(/(^|\s)_([^_\n]+)_/g, '$1<i>$2</i>');
function cuerpoMensaje(m, titulos) {
  const p = m.payload ?? {};
  if (m.direction === 'in') {
    if (m.type === 'interactive') return '🔘 ' + (titulos.get(p.boton_id) ?? (p.boton_titulo && p.boton_titulo !== p.boton_id ? p.boton_titulo : 'Botón'));
    if (m.type === 'location') return `📍 Ubicación (${Number(p.lat).toFixed(4)}, ${Number(p.lng).toFixed(4)})`;
    if (m.type === 'audio') return '🎤 ' + (m.body ? '“' + m.body + '”' : 'Audio');
    return m.body ?? '[' + m.type + ']';
  }
  if (p.ubicacion) return `📍 ${p.ubicacion.nombre ?? ''} (${Number(p.ubicacion.lat).toFixed(4)}, ${Number(p.ubicacion.lng).toFixed(4)})`;
  return p.texto ?? m.body ?? '';
}
function pintarChat() {
  const c = $('#chat'); if (!c) return;
  const r = sim.historial ?? { mensajes: [] };
  $('#modo').innerHTML = r.modo === 'human' ? '<span class="chip aviso">Atiende una persona</span>' : '';
  const titulos = new Map(r.mensajes.flatMap((m) => (m.direction === 'out' ? m.payload?.botones ?? [] : []).map((b) => [b.id, b.titulo])));
  const ultimoConBotones = [...r.mensajes].reverse().find((m) => m.direction === 'out' && m.payload?.botones?.length)?.id;
  c.innerHTML = r.mensajes.length ? r.mensajes.map((m) => {
    const botones = m.direction === 'out' ? m.payload?.botones ?? [] : [];
    return h`<div class="burbuja ${m.direction === 'in' ? 'entra' : 'sale'}">${crudo(formatoWa(esc(cuerpoMensaje(m, titulos))))}${botones.length ? crudo(h`<div class="botones">${botones.map((b) =>
      crudo(h`<button type="button" data-acc="simboton" data-id="${b.id}" data-t="${b.titulo}" ${m.id === ultimoConBotones ? '' : 'class="viejo"'}>${b.titulo}</button>`))}</div>`) : ''}<span class="hora">${hora(m.created_at)}</span></div>`;
  }).join('') : '<p class="vacio">Sin mensajes. Escribe “Hola” para empezar.</p>';
  c.scrollTop = c.scrollHeight;
}
async function simEnviar(m) {
  const boton = $('#redactar button'); boton.disabled = true;
  const r = await intentar(() => POST('/sim/entrada', { wa_id: sim.activo, ...m }));
  boton.disabled = false;
  if (r && r.ok === false) avisar('El sistema registró un error: ' + r.error, true);
  if (await leerHistorial()) pintarChat();
}
ACC.tel = ({ wa }) => { sim.activo = wa; recargar(); };
ACC.simboton = ({ id, t }) => simEnviar({ tipo: 'button', boton_id: id, boton_titulo: t });

// ---------------------------------------------------------------- REPARTIDORES
VISTAS.repartidores = async () => {
  const rs = await GET('/api/repartidores');
  const s = (r, cur) => Number(r.saldos.find((x) => x.currency === cur)?.balance_minor ?? 0);
  return h`<div class="tarjeta"><div class="fila" style="margin-bottom:.75rem"><h2 style="margin:0">Repartidores</h2><span class="espacio"></span>
    <button class="primario chico" data-acc="rider-editar">+ Nuevo</button></div>
    <p class="sutil" style="margin-top:0">Saldo positivo = el repartidor le debe a la casa. Negativo = la casa le debe.</p>
    <div class="tabla-scroll"><table><thead><tr><th>Nombre</th><th>Estado</th><th class="num">Saldo RD$</th><th class="num">Saldo US$</th><th class="num">Entregas 30d</th><th class="num">Ofertas ignoradas</th><th></th></tr></thead><tbody>
    ${rs.map((r) => crudo(h`<tr><td><strong>${r.full_name}</strong><div class="sutil">${r.wa_id} · ${(r.skills ?? []).join(', ')}</div></td>
      <td>${crudo(chipRider(r.status))} ${r.turno?.status === 'closing' ? crudo('<span class="chip aviso">Por liquidar</span>') : ''}</td>
      <td class="num">${dinero(s(r, 'DOP'))}</td><td class="num">${dinero(s(r, 'USD'), 'USD')}</td>
      <td class="num">${r.stats?.delivered ?? 0}</td><td class="num">${r.stats?.offers_ignored ?? 0}</td>
      <td><div class="fila">
        <button class="chico" data-acc="rider-estado" data-id="${r.id}">Estado</button>
        <button class="chico" data-acc="rider-adelanto" data-id="${r.id}" data-n="${r.full_name}">Adelanto</button>
        ${r.turno?.status === 'closing' ? crudo(h`<button class="chico primario" data-acc="liquidar" data-turno="${r.turno.id}" data-n="${r.full_name}" data-dop="${s(r, 'DOP')}" data-usd="${s(r, 'USD')}">Liquidar</button>`) : ''}
        <button class="chico" data-acc="rider-editar" data-r="${encodeURIComponent(JSON.stringify(r))}">Editar</button></div></td></tr>`))}
    </tbody></table></div></div>`;
};
ACC['rider-editar'] = ({ r }) => {
  const x = r ? JSON.parse(decodeURIComponent(r)) : { skills: ['comida'], max_concurrent: 1, is_active: true };
  dialogo(h`<form class="form"><h2 class="ancho">${x.id ? 'Editar' : 'Nuevo'} repartidor</h2>
    <label>Nombre <input name="full_name" value="${x.full_name ?? ''}" required></label>
    <label>WhatsApp <input name="wa_id" value="${x.wa_id ?? ''}" inputmode="numeric" placeholder="1809…" required></label>
    <label>Pedidos a la vez <input name="max_concurrent" type="number" min="1" max="4" value="${x.max_concurrent}"></label>
    <label>Vehículo <input name="vehicle" value="${x.vehicle ?? ''}"></label>
    <fieldset class="ancho fila" style="border:0;padding:0">${RUBROS.map((k) => crudo(h`<label style="display:flex;gap:.3rem;align-items:center"><input type="checkbox" name="sk_${k}" style="width:auto" ${x.skills?.includes(k) ? 'checked' : ''}>${k}</label>`))}</fieldset>
    <label class="ancho" style="display:flex;gap:.4rem;align-items:center"><input type="checkbox" name="is_active" style="width:auto" ${x.is_active ? 'checked' : ''}> Activo</label>
    ${crudo(botonesDialogo())}</form>`,
  async (v) => { const r2 = await intentar(() => POST('/api/repartidores', { id: x.id, full_name: v.full_name, wa_id: v.wa_id, max_concurrent: Number(v.max_concurrent), vehicle: v.vehicle,
    skills: RUBROS.filter((k) => v['sk_' + k]), is_active: !!v.is_active }), 'Guardado'); if (r2) recargar(); return !!r2; });
};
ACC['rider-estado'] = ({ id }) => dialogo(h`<form class="form"><h2 class="ancho">Cambiar estado</h2>
  <label class="ancho">Estado <select name="a">${Object.entries(ESTADOS_REP).map(([k, [n]]) => crudo(h`<option value="${k}">${n}</option>`))}</select></label>
  <label class="ancho">Nota <input name="nota"></label>${crudo(botonesDialogo())}</form>`,
  async (v) => { await intentar(() => POST(`/api/repartidores/${id}/estado`, v), 'Estado cambiado'); recargar(); });
ACC['rider-adelanto'] = ({ id, n }) => dialogo(h`<form class="form"><h2 class="ancho">Adelanto a ${n}</h2>
  <label>Monto <input name="monto" inputmode="decimal" required></label><label>Moneda <select name="moneda"><option>DOP</option><option>USD</option></select></label>
  <label class="ancho">Motivo <input name="motivo" required></label>${crudo(botonesDialogo('Registrar'))}</form>`,
  async (v) => { await intentar(() => POST(`/api/repartidores/${id}/adelanto`, { monto_minor: aMinor(v.monto), moneda: v.moneda, motivo: v.motivo }), 'Adelanto registrado'); recargar(); });
ACC.liquidar = ({ turno, n, dop, usd }) => {
  const linea = (cur, b) => (Number(b) === 0 ? '' : h`<label>${cur} — ${Number(b) > 0 ? `${n} entrega` : 'la casa paga'} (esperado ${dinero(Math.abs(b), cur)})
    <input name="${cur}" inputmode="decimal" value="${(Math.abs(b) / 100).toFixed(2)}"></label>`);
  dialogo(h`<form class="form"><h2 class="ancho">Liquidar turno de ${n}</h2>
    <p class="ancho sutil">Escribe lo que REALMENTE se entregó o pagó. Si no coincide, queda una alarma de diferencia.</p>
    ${crudo(linea('DOP', dop))}${crudo(linea('USD', usd))}
    ${Number(dop) === 0 && Number(usd) === 0 ? crudo('<p class="ancho">Todo en cero ✅</p>') : ''}
    <label>Método <select name="metodo"><option value="cash">Efectivo</option><option value="transfer">Transferencia</option></select></label>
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

// ---------------------------------------------------------------- CATÁLOGO
let comercioSel = null;
VISTAS.catalogo = async () => {
  const cs = await GET('/api/comercios');
  comercioSel ??= cs[0]?.id;
  const items = comercioSel ? await GET('/api/catalogo?comercio=' + comercioSel) : [];
  const viejo = (t) => (Date.now() - new Date(t)) / 864e5 > 7;
  return h`<div class="rejilla" style="grid-template-columns:minmax(260px,1fr) 2fr">
    <div class="tarjeta"><div class="fila" style="margin-bottom:.5rem"><h2 style="margin:0">Comercios</h2><span class="espacio"></span><button class="chico primario" data-acc="comercio">+ Nuevo</button></div>
      <div class="lista">${cs.map((c) => crudo(h`<div class="item ${c.id === comercioSel ? 'activo' : ''}" style="cursor:pointer;${c.id === comercioSel ? 'border-color:var(--marca-2)' : ''}" data-acc="sel-comercio" data-id="${c.id}">
        <div class="principal"><div>${c.name}</div><div class="sutil">${c.category_id}${c.lat == null ? ' · ⚠️ sin ubicación' : ''}</div></div>
        ${c.is_active ? '' : crudo('<span class="chip">Inactivo</span>')}
        <button class="chico" data-acc="comercio" data-c="${encodeURIComponent(JSON.stringify(c))}">Editar</button></div>`))}</div></div>
    <div class="tarjeta"><div class="fila" style="margin-bottom:.5rem"><h2 style="margin:0">Productos</h2><span class="espacio"></span>
      ${comercioSel ? crudo(h`<button class="chico primario" data-acc="item">+ Producto</button>`) : ''}</div>
      <p class="sutil" style="margin-top:0">La IA solo ofrece lo que está aquí. Un precio sin verificar en 7 días se anuncia como referencial.</p>
      <div class="tabla-scroll"><table><thead><tr><th>Producto</th><th class="num">Precio</th><th>Disponible</th><th>Verificado</th><th></th></tr></thead><tbody>
      ${items.length ? items.map((i) => crudo(h`<tr><td><strong>${i.name}</strong><div class="sutil">${i.description ?? ''}</div></td><td class="num">${dinero(i.price_minor, i.currency)}</td>
        <td>${crudo(i.is_available ? '<span class="chip ok">Sí</span>' : '<span class="chip">No</span>')}</td>
        <td>${crudo(viejo(i.last_verified_at) ? '<span class="chip aviso">Referencial</span>' : '<span class="chip ok">Al día</span>')}</td>
        <td><button class="chico" data-acc="item" data-i="${encodeURIComponent(JSON.stringify(i))}">Editar</button></td></tr>`)) : crudo('<tr><td colspan="5" class="vacio">Sin productos</td></tr>')}
      </tbody></table></div></div></div>`;
};
ACC['sel-comercio'] = ({ id }) => { comercioSel = id; recargar(); };
ACC.comercio = ({ c }) => {
  const x = c ? JSON.parse(decodeURIComponent(c)) : { category_id: 'comida', is_active: true, default_payer: 'rider' };
  dialogo(h`<form class="form"><h2 class="ancho">${x.id ? 'Editar' : 'Nuevo'} comercio</h2>
    <label class="ancho">Nombre <input name="name" value="${x.name ?? ''}" required></label>
    <label>Rubro <select name="category_id">${RUBROS.map((k) => crudo(h`<option ${k === x.category_id ? 'selected' : ''}>${k}</option>`))}</select></label>
    <label>Teléfono <input name="phone" value="${x.phone ?? ''}"></label>
    <label class="ancho">Dirección <input name="address_text" value="${x.address_text ?? ''}"></label>
    <label>Latitud <input name="lat" value="${x.lat ?? ''}" inputmode="decimal" placeholder="18.61…"></label>
    <label>Longitud <input name="lng" value="${x.lng ?? ''}" inputmode="decimal" placeholder="-68.70…"></label>
    <label>¿Quién le paga? <select name="default_payer"><option value="rider" ${x.default_payer === 'rider' ? 'selected' : ''}>El repartidor</option><option value="owner" ${x.default_payer === 'owner' ? 'selected' : ''}>El dueño (transferencia)</option></select></label>
    <label style="display:flex;gap:.4rem;align-items:center"><input type="checkbox" name="is_active" style="width:auto" ${x.is_active ? 'checked' : ''}> Activo</label>
    <label class="ancho">Nota para el repartidor <input name="notes_for_rider" value="${x.notes_for_rider ?? ''}"></label>
    <p class="ancho sutil">La ubicación es necesaria para cobrar el delivery por distancia (en Google Maps: mantén presionado el lugar y copia las coordenadas).</p>
    ${crudo(botonesDialogo())}</form>`,
  async (v) => { const r = await intentar(() => POST('/api/comercios', { ...v, id: x.id, lat: v.lat ? Number(v.lat) : null, lng: v.lng ? Number(v.lng) : null, is_active: !!v.is_active }), 'Guardado');
    if (r) { comercioSel = r.id; recargar(); } return !!r; });
};
ACC.item = ({ i }) => {
  const x = i ? JSON.parse(decodeURIComponent(i)) : { currency: 'DOP', is_available: true };
  dialogo(h`<form class="form"><h2 class="ancho">${x.id ? 'Editar' : 'Nuevo'} producto</h2>
    <label class="ancho">Nombre <input name="name" value="${x.name ?? ''}" required></label>
    <label class="ancho">Descripción <input name="description" value="${x.description ?? ''}"></label>
    <label>Precio <input name="precio" inputmode="decimal" value="${x.price_minor != null ? (x.price_minor / 100).toFixed(2) : ''}" required></label>
    <label>Moneda <select name="currency"><option ${x.currency === 'DOP' ? 'selected' : ''}>DOP</option><option ${x.currency === 'USD' ? 'selected' : ''}>USD</option></select></label>
    <label class="ancho">Palabras para buscar (separadas por coma) <input name="tags" value="${(x.tags ?? []).join(', ')}"></label>
    <label style="display:flex;gap:.4rem;align-items:center"><input type="checkbox" name="is_available" style="width:auto" ${x.is_available ? 'checked' : ''}> Disponible</label>
    <label style="display:flex;gap:.4rem;align-items:center"><input type="checkbox" name="requires_prescription" style="width:auto" ${x.requires_prescription ? 'checked' : ''}> Requiere receta</label>
    <p class="ancho sutil">Guardar marca el precio como verificado hoy.</p>${crudo(botonesDialogo())}</form>`,
  async (v) => { const r = await intentar(() => POST('/api/catalogo', { id: x.id, merchant_id: comercioSel, name: v.name, description: v.description || null,
    price_minor: aMinor(v.precio), currency: v.currency, tags: v.tags.split(',').map((t) => t.trim()).filter(Boolean),
    is_available: !!v.is_available, requires_prescription: !!v.requires_prescription }), 'Guardado'); if (r) recargar(); return !!r; });
};

// ---------------------------------------------------------------- SOCIOS
const TIPOS_SOCIO = { comercio: 'Comercio', cadena: 'Cadena', proveedor: 'Proveedor', mensajeria: 'Mensajería / guagua', otro: 'Otro' };
VISTAS.socios = async () => {
  const [ss, cs] = await Promise.all([GET('/api/socios'), GET('/api/comercios')]);
  window.__comercios = cs;
  return h`<div class="tarjeta"><div class="fila" style="margin-bottom:.5rem"><h2 style="margin:0">Socios</h2><span class="espacio"></span>
    <button class="chico primario" data-acc="socio">+ Nuevo socio</button></div>
    <p class="sutil" style="margin-top:0">Los números de un socio NO se atienden como clientes: el bot los reconoce, les da su menú (pedido listo, pedir repartidor, hablar con el encargado) y te pasa sus mensajes. El teléfono de un comercio del catálogo también se reconoce solo.</p>
    <div class="tabla-scroll"><table><thead><tr><th>Socio</th><th>Tipo</th><th>Comercio</th><th>Números</th><th></th></tr></thead><tbody>
    ${ss.length ? ss.map((x) => crudo(h`<tr><td><strong>${x.name}</strong>${x.is_active ? '' : crudo(' <span class="chip">Inactivo</span>')}<div class="sutil">${x.notes ?? ''}</div></td>
      <td>${TIPOS_SOCIO[x.kind] ?? x.kind}</td><td>${cs.find((c) => c.id === x.merchant_id)?.name ?? '—'}</td>
      <td class="sutil">${x.numeros.map((n) => n.wa_id + (n.contact_name ? ` (${n.contact_name})` : '')).join(', ')}</td>
      <td><button class="chico" data-acc="socio" data-s="${encodeURIComponent(JSON.stringify(x))}">Editar</button></td></tr>`)) : crudo('<tr><td colspan="5" class="vacio">Sin socios todavía</td></tr>')}
    </tbody></table></div></div>`;
};
ACC.socio = ({ s: sx }) => {
  const x = sx ? JSON.parse(decodeURIComponent(sx)) : { kind: 'comercio', is_active: true, numeros: [] };
  const cs = window.__comercios ?? [];
  dialogo(h`<form class="form"><h2 class="ancho">${x.id ? 'Editar' : 'Nuevo'} socio</h2>
    <label class="ancho">Nombre <input name="name" value="${x.name ?? ''}" required placeholder="Pollos Don Beto, Expreso Higüey…"></label>
    <label>Tipo <select name="kind">${Object.entries(TIPOS_SOCIO).map(([k, n]) => crudo(h`<option value="${k}" ${k === x.kind ? 'selected' : ''}>${n}</option>`))}</select></label>
    <label>Comercio del catálogo <select name="merchant_id"><option value="">— ninguno —</option>${cs.map((c) => crudo(h`<option value="${c.id}" ${c.id === x.merchant_id ? 'selected' : ''}>${c.name}</option>`))}</select></label>
    <label class="ancho">Números de WhatsApp (uno por línea: número, nombre de la persona) <textarea name="numeros" rows="4" placeholder="18095551234, María (caja)">${x.numeros.map((n) => n.wa_id + (n.contact_name ? ', ' + n.contact_name : '')).join('\n')}</textarea></label>
    <label class="ancho">Notas <input name="notes" value="${x.notes ?? ''}"></label>
    <label style="display:flex;gap:.4rem;align-items:center"><input type="checkbox" name="is_active" style="width:auto" ${x.is_active ? 'checked' : ''}> Activo</label>
    ${crudo(botonesDialogo())}</form>`,
  async (v) => {
    const numeros = v.numeros.split('\n').map((l) => l.trim()).filter(Boolean).map((l) => { const [w, ...n] = l.split(','); return { wa_id: w.trim(), contact_name: n.join(',').trim() || null }; });
    const r = await intentar(() => POST('/api/socios', { id: x.id, name: v.name, kind: v.kind, merchant_id: v.merchant_id || null, notes: v.notes || null, is_active: !!v.is_active, numeros }), 'Socio guardado');
    if (r) recargar(); return !!r;
  });
};

// ---------------------------------------------------------------- CUENTAS
VISTAS.cuentas = async () => {
  const c = await GET('/api/contabilidad');
  const deuda = c.comercios.filter((x) => Number(x.owed_minor) !== 0);
  return h`<section class="rejilla">
    <div class="tarjeta"><h2>Se le debe a comercios</h2>
      <div class="lista">${deuda.length ? deuda.map((x) => crudo(h`<div class="item"><div class="principal"><div>${x.name}</div></div>
        <strong class="num">${dinero(x.owed_minor, x.currency)}</strong>
        <button class="chico primario" data-acc="pagar-comercio" data-id="${x.merchant_id}" data-n="${x.name}" data-cur="${x.currency}" data-m="${x.owed_minor}">Registrar pago</button></div>`)) : crudo('<p class="vacio">Nada pendiente ✅</p>')}</div>
      ${c.pendientes.length ? crudo(h`<h3 style="margin-top:1rem">Por pedido</h3><table><tbody>${c.pendientes.map((p) => crudo(h`<tr><td>${p.code} · ${p.merchant}</td><td>${p.rider ?? ''}</td><td class="num">${dinero(p.pending_minor, p.currency)}</td></tr>`))}</tbody></table>`) : ''}
    </div>
    <div class="tarjeta"><h2>Ganancias por día</h2><div class="tabla-scroll"><table><thead><tr><th>Día</th><th>Moneda</th><th class="num">Casa</th><th class="num">Repartidores</th><th class="num">Propinas</th><th class="num">Pedidos</th></tr></thead><tbody>
      ${c.ganancias.length ? c.ganancias.map((g) => crudo(h`<tr><td>${new Date(g.day).toLocaleDateString('es-DO', { timeZone: 'UTC' })}</td><td>${g.currency}</td><td class="num">${dinero(g.owner_revenue_minor, g.currency)}</td>
        <td class="num">${dinero(g.riders_earnings_minor, g.currency)}</td><td class="num">${dinero(g.tips_minor, g.currency)}</td><td class="num">${g.orders_delivered}</td></tr>`)) : crudo('<tr><td colspan="6" class="vacio">Sin entregas todavía</td></tr>')}
      </tbody></table></div>
      <p class="sutil">El precio de los productos NO es ganancia: pertenece al comercio y se muestra aparte.</p></div>
  </section>`;
};
ACC['pagar-comercio'] = ({ id, n, cur, m }) => dialogo(h`<form class="form"><h2 class="ancho">Pago a ${n}</h2>
  <label>Monto (${cur}) <input name="monto" inputmode="decimal" value="${(m / 100).toFixed(2)}" required></label>
  <label>Método <select name="metodo"><option value="transfer">Transferencia</option><option value="cash">Efectivo</option></select></label>
  <label class="ancho">Referencia / comprobante <input name="referencia"></label>${crudo(botonesDialogo('Registrar'))}</form>`,
  async (v) => { await intentar(() => POST(`/api/comercios/${id}/pago`, { monto_minor: aMinor(v.monto), moneda: cur, metodo: v.metodo, referencia: v.referencia || null }), 'Pago registrado'); recargar(); });

// ---------------------------------------------------------------- AJUSTES
VISTAS.ajustes = async () => {
  const [a, cs, encs] = await Promise.all([GET('/api/ajustes'), GET('/api/comercios'), GET('/api/ajustes/encargados')]);
  const extra = (a.ajustes ?? []).find((x) => x.key === 'alert_extra')?.value ?? [];
  const pt = a.politica_tasa ?? {};
  const t = a.tarifa ?? {};
  const z = (a.ajustes ?? []).find((x) => x.key === 'service_area')?.value ?? {};
  const rd = (x) => (x == null ? '' : (Number(x) / 100).toFixed(2));
  return h`<section class="rejilla">
    <form class="tarjeta form" id="f-tarifa"><h2 class="ancho">Delivery por distancia</h2>
      <p class="ancho sutil" style="margin:0">Precio = base (incluye los primeros km) + precio por km extra. La distancia en línea recta se multiplica por el factor de calles. Se redondea hacia arriba.</p>
      <label>Base (RD$) <input name="base" inputmode="decimal" value="${rd(t.base_minor)}" required></label>
      <label>Km incluidos <input name="included_km" inputmode="decimal" value="${t.included_km ?? 2}" required></label>
      <label>Por km extra (RD$) <input name="per_km" inputmode="decimal" value="${rd(t.per_km_minor)}" required></label>
      <label>Mínimo (RD$) <input name="min" inputmode="decimal" value="${rd(t.min_minor)}"></label>
      <label>Máximo de km (más lejos → humano) <input name="max_km" inputmode="decimal" value="${t.max_km ?? 15}"></label>
      <label>Factor de calles <input name="road_factor" inputmode="decimal" value="${t.road_factor ?? 1.35}"></label>
      <label>Redondear a (RD$) <input name="round_to" inputmode="decimal" value="${rd(t.round_to_minor ?? 2500)}"></label>
      <div class="acciones ancho"><button class="primario">Guardar tarifa</button></div>
      <div class="ancho fila" style="border-top:1px solid var(--borde);padding-top:.75rem">
        <strong>Probar:</strong>
        <select id="q-desde" style="width:auto">${cs.filter((c) => c.lat != null).map((c) => crudo(h`<option value="${c.lat},${c.lng}">${c.name}</option>`))}</select> →
        <select id="q-hasta" style="width:auto">${LUGARES.map(([n, la, ln]) => crudo(h`<option value="${la},${ln}">${n}</option>`))}</select>
        <button type="button" class="chico" data-acc="cotizar">Cotizar</button><span id="q-res" class="num"></span></div>
    </form>
    <form class="tarjeta form" id="f-zona"><h2 class="ancho">Zona de reparto</h2>
      <p class="ancho sutil" style="margin:0">Con el pin del cliente decide la distancia al centro. Las listas orientan al bot cuando el cliente escribe un lugar sin pin. Fuera de la zona: el bot lo explica, te llega una alarma y los envíos por guagua/mensajería esperan tu aprobación.</p>
      <label class="ancho">Nombre <input name="nombre" value="${z.nombre ?? ''}" required></label>
      <label>Centro: latitud <input name="lat" inputmode="decimal" value="${z.centro?.lat ?? ''}" required></label>
      <label>Centro: longitud <input name="lng" inputmode="decimal" value="${z.centro?.lng ?? ''}" required></label>
      <label>Radio (km en línea recta) <input name="radio_km" inputmode="decimal" value="${z.radio_km ?? ''}" required></label>
      <label class="ancho">Lugares dentro (separados por coma) <input name="dentro" value="${(z.dentro ?? []).join(', ')}"></label>
      <label class="ancho">Lugares fuera (ejemplos, separados por coma) <textarea name="fuera" rows="2">${(z.fuera ?? []).join(', ')}</textarea></label>
      <div class="acciones ancho"><button class="primario">Guardar zona</button></div>
      <div class="ancho fila" style="border-top:1px solid var(--borde);padding-top:.75rem"><strong>Probar:</strong>
        <select id="z-lugar" style="width:auto">${LUGARES.map(([n, la, ln]) => crudo(h`<option value="${la},${ln}">${n}</option>`))}</select>
        <button type="button" class="chico" data-acc="probar-zona">Probar</button><span id="z-res"></span></div>
    </form>
    <div class="lista" style="align-content:start">
      <form class="tarjeta form" id="f-tasa"><h2 class="ancho">Tasa del dólar</h2>
        <p class="ancho" style="margin:0"><strong class="num">1 US$ = RD$${a.tasa ?? '—'}</strong>
          ${pt.mercado ? crudo(h`<span class="sutil"> · mercado RD$${pt.mercado} (${fechaHora(pt.mercado_at)})</span>`) : ''}</p>
        ${pt.error ? crudo(h`<p class="ancho" style="margin:0">⚠ ${pt.error}; se mantiene la tasa anterior.</p>`) : ''}
        <label class="ancho fila" style="display:flex"><input type="radio" name="modo" value="auto" style="width:auto" ${pt.modo !== 'manual' ? 'checked' : ''}>
          Automática: mercado menos RD$ <input name="descuento" inputmode="decimal" value="${pt.descuento ?? 5}" style="width:5rem"> (cada 6 h)</label>
        <label class="ancho fila" style="display:flex"><input type="radio" name="modo" value="manual" style="width:auto" ${pt.modo === 'manual' ? 'checked' : ''}>
          Fija a mano: RD$ <input name="tasa" inputmode="decimal" value="${a.tasa ?? ''}" style="width:6rem"></label>
        <p class="ancho sutil" style="margin:0">Cada pedido congela la tasa al mostrar el resumen al cliente.</p>
        <div class="acciones ancho"><button class="primario">Guardar tasa</button></div></form>
      <form class="tarjeta form" id="f-comision"><h2 class="ancho">Comisión del repartidor</h2>
        <label class="ancho">% del delivery para el repartidor <input name="pct" inputmode="decimal" value="${(a.comision_bps ?? 6000) / 100}" required></label>
        <p class="ancho sutil" style="margin:0">Aplica a pedidos que se confirmen desde ahora; los anteriores conservan la suya.</p>
        <div class="acciones ancho"><button class="primario">Guardar comisión</button></div></form>
      <form class="tarjeta form" id="f-encargados"><h2 class="ancho">Quién recibe las alarmas</h2>
        <p class="ancho sutil" style="margin:0">Además del dueño (${encs.filter((x) => !extra.some((e) => e.wa_id === x.wa_id)).map((x) => x.wa_id).join(', ') || 'sin número'}).
          Pueden marcar una alarma como atendida o responderle al cliente desde su WhatsApp. Un número por línea: <code>número, nombre</code>.</p>
        <label class="ancho">Encargados <textarea name="lista" rows="3" placeholder="809-555-1234, Pedro">${extra.map((x) => `${x.wa_id}, ${x.nombre}`).join('\n')}</textarea></label>
        <div class="acciones ancho"><button class="primario">Guardar encargados</button></div></form>
    </div>
    <div class="tarjeta"><h2>Historial de tarifas</h2><div class="tabla-scroll"><table><thead><tr><th>Desde</th><th class="num">Base</th><th class="num">Km incl.</th><th class="num">Por km</th><th class="num">Máx km</th></tr></thead><tbody>
      ${a.historial_tarifas.map((x) => crudo(h`<tr><td>${fechaHora(x.effective_from)}</td><td class="num">${dinero(x.base_minor)}</td><td class="num">${x.included_km}</td><td class="num">${dinero(x.per_km_minor)}</td><td class="num">${x.max_km}</td></tr>`))}
    </tbody></table></div></div>
  </section>`;
};
VISTAS.ajustes.despues = () => {
  $('#f-tarifa').onsubmit = async (e) => { e.preventDefault(); const v = Object.fromEntries(new FormData(e.target));
    await intentar(() => POST('/api/ajustes/tarifa', { base_minor: aMinor(v.base), included_km: Number(v.included_km), per_km_minor: aMinor(v.per_km),
      min_minor: v.min ? aMinor(v.min) : 0, max_km: Number(v.max_km), road_factor: Number(v.road_factor), round_to_minor: aMinor(v.round_to) }), 'Tarifa guardada'); recargar(); };
  $('#f-zona').onsubmit = async (e) => { e.preventDefault(); const v = Object.fromEntries(new FormData(e.target));
    await intentar(() => POST('/api/ajustes/zona', { nombre: v.nombre, lat: Number(v.lat), lng: Number(v.lng), radio_km: Number(v.radio_km), dentro: v.dentro, fuera: v.fuera }), 'Zona guardada'); recargar(); };
  $('#f-tasa').onsubmit = async (e) => { e.preventDefault(); const f = e.target;
    const cuerpo = f.modo.value === 'auto' ? { modo: 'auto', descuento: Number(f.descuento.value) } : { modo: 'manual', tasa: Number(f.tasa.value) };
    await intentar(() => POST('/api/ajustes/tasa', cuerpo), 'Tasa guardada'); recargar(); };
  $('#f-encargados').onsubmit = async (e) => { e.preventDefault();
    const encargados = e.target.lista.value.split('\n').map((l) => l.trim()).filter(Boolean).map((l) => { const [n, ...r] = l.split(','); return { wa_id: n.trim(), nombre: r.join(',').trim() }; });
    await intentar(() => POST('/api/ajustes/encargados', { encargados }), 'Encargados guardados'); recargar(); };
  $('#f-comision').onsubmit = async (e) => { e.preventDefault(); await intentar(() => POST('/api/ajustes/comision', { bps: Math.round(Number(e.target.pct.value) * 100) }), 'Comisión guardada'); recargar(); };
};
ACC['probar-zona'] = async () => {
  const [la, ln] = $('#z-lugar').value.split(',').map(Number);
  const r = await intentar(() => POST('/api/ajustes/zona/probar', { lat: la, lng: ln }));
  if (r) $('#z-res').textContent = `${Number(r.km).toFixed(1)} km del centro → ${r.ok ? 'dentro ✅' : 'fuera ⛔'}`;
};
ACC.cotizar = async () => {
  const [fl, fg] = $('#q-desde').value.split(',').map(Number), [tl, tg] = $('#q-hasta').value.split(',').map(Number);
  const q = await intentar(() => POST('/api/ajustes/cotizar', { from_lat: fl, from_lng: fg, to_lat: tl, to_lng: tg }));
  if (q) $('#q-res').textContent = q.ok ? `${Number(q.km).toFixed(2)} km → ${dinero(q.fee_minor)}` : `Fuera de cobertura (${Number(q.km).toFixed(1)} km)`;
};

// ---------------------------------------------------------------- AUDITORÍA IA
VISTAS.auditoria = async () => {
  const ds = await GET('/api/auditoria');
  window.__auditoria = ds;
  return h`<div class="tarjeta"><h2>Decisiones de la IA</h2>
    <p class="sutil" style="margin-top:0">Cada respuesta de la IA pasa por guardas antes de tocar pedidos o dinero. Aquí se ve qué propuso, qué modelo respondió y qué se rechazó.</p>
    <div class="tabla-scroll"><table><thead><tr><th>Hora</th><th>Agente</th><th>Modelo</th><th>Resultado</th><th>Motivos</th><th></th></tr></thead><tbody>
    ${ds.map((d, i) => crudo(h`<tr><td>${fechaHora(d.created_at)}</td><td>${d.agent}</td><td>${d.model}</td>
      <td>${crudo(d.escalated ? '<span class="chip peligro">A humano</span>' : d.schema_valid ? '<span class="chip ok">Aplicada</span>' : '<span class="chip aviso">Rechazada</span>')}</td>
      <td class="sutil">${(d.validation_errors ?? []).join(', ')}</td><td><button class="chico" data-acc="ver-ia" data-i="${i}">Ver</button></td></tr>`))}
    </tbody></table></div></div>`;
};
ACC['ver-ia'] = ({ i }) => { const d = window.__auditoria[i]; dialogo(h`<h2>${d.agent} · ${d.model}</h2><pre class="json">${JSON.stringify(d.output, null, 2)}</pre><div class="acciones"><button data-cerrar>Cerrar</button></div>`); };

// ---------------------------------------------------------------- arranque
async function vigilarAlarmas() {
  try {
    const inc = await GET('/api/incidentes');
    actualizarAlarma(inc.filter((i) => i.severity === 'critical' && i.status === 'open').length);
  } catch { /* sin conexión: se reintenta */ }
}
function iniciar() {
  $('#login').hidden = true; $('#app').hidden = false;
  pintarBotonSonido();
  if (alarma.activa) alarma.ctx ??= new AudioContext();
  ir('hoy');
  clearInterval(iniciar.t); iniciar.t = setInterval(vigilarAlarmas, 10000);
}
if (sesion.get()) GET('/api/yo').then(iniciar).catch(mostrarLogin); else mostrarLogin();
