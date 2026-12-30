// Turno de un CLIENTE: herramientas de solo lectura → salida JSON → guardas → aplicar/confirmar/escalar.
import { descuidos, enMenu, escalaSinRazon, itemDe, pagoDicho, queQueda, referenciaDicha, soloProductos, verificarTurnoCliente } from '../../ia/lib/guardas.js';
import { equivalente } from '../../ia/lib/numeros.js';
import { claves, dichoAsi, limpio, loNombraron, mismoNegocio } from '../../ia/lib/parecido.js';
import { esquemaDe } from './llm.js';
import { ajuste, ahoraIso, charla, comoHistorial, crearIncidente, enviar, escalar, guardarEstado, historial, obtenerConversacion, porIds, registrarIA, SILENCIO_MS, tasaActual, formatear } from './base.js';
import { cargarPedido, conEncargado, SIN_CONFIRMAR, textoResumen, total, producto } from './pedido.js';
import { enviarFotos, fotosEnviables, pideFoto, prometeFoto } from './fotos.js';
import { enviarMenus, menusEnviables, NOMBRA_MENU, prometeMenu } from './menus.js';
import { buscarNegocio, horaLocal, textoLugar } from './lugares.js';

const SCHEMA = () => esquemaDe('cliente');

export async function asegurarCliente(ctx, conv, nombre) {
  const [c] = await ctx.db.select('customers', { where: { wa_id: conv.wa_id }, limit: 1 });
  if (c) return c;
  return (await ctx.db.insert('customers', { wa_id: conv.wa_id, name: nombre ?? null }, { ignorarDuplicados: 'wa_id' }))[0]
    ?? (await ctx.db.select('customers', { where: { wa_id: conv.wa_id }, limit: 1 }))[0];
}

export async function borrador(ctx, conv) {
  const id = conv.state?.draft_order_id;
  const o = id ? await cargarPedido(ctx, id) : null;
  return o && SIN_CONFIRMAR.includes(o.status) ? o : null;
}

// El cliente cerró el tema ("deja eso") o lo dejó a medias hace horas: se cancela y lo próximo empieza de cero
export async function descartarBorrador(ctx, conv, d, motivo, estado = {}) {
  if (d && SIN_CONFIRMAR.includes(d.status)) {
    await ctx.db.rpc('fn_transition_order', { p_order: d.id, p_to: 'cancelled', p_actor: 'system', p_actor_id: null, p_reason: motivo }).catch(() => {});
  }
  await guardarEstado(ctx, conv, { draft_order_id: null, pin: null, ultima_intencion: null, aparte: null, ...estado });
}
// "sí", "dale, mándalo", "confirmo el pedido": contesta a un resumen, no pide nada nuevo
const SI = 's[ií]+p?|claro( que s[ií])?|dale|okay|ok|confirm\\p{L}*|m[aá]nda(me)?lo|env[ií]a(me)?lo', ENTRE = '[^\\p{L}\\p{N}?]';
const CONFIRMA = new RegExp(`^${ENTRE}*(${SI})(${ENTRE}+(${SI}|lo quiero|por favor|porfa|ya|gracias|((el|mi) )?pedido))*${ENTRE}*$`, 'iu');
// Lo que se está hablando ahora y el pedido que lleva. Si el cliente vuelve horas después se empieza de cero: el pin y el pedido de aquella vez no cuentan
async function charlaDeAhora(ctx, conv, texto = '') {
  const { mensajes, desde, nueva } = await charla(ctx, conv);
  const d = await borrador(ctx, conv);
  // Tras una conversación larguísima (con una persona) el silencio ya no se ve: se nota porque el pedido es de mucho antes
  if (!nueva && !(d && new Date(desde) - new Date(d.updated_at) > SILENCIO_MS)) return { mensajes, d };
  const deCero = { charla: desde, vistos: null, stale: null, fallos_ia: 0 };
  // De ese se habla ahora: el encargado acaba de aprobar su envío, o el cliente contesta "sí" a un resumen que todavía vale
  if (d && (mensajes.some((m) => m.order_id === d.id) || (d.status === 'awaiting_customer_confirmation' && CONFIRMA.test(texto)))) {
    await guardarEstado(ctx, conv, deCero);
    return { mensajes, d };
  }
  // Lo que quedó a medias se cancela. Un resumen ya enviado aguanta un rato más con su botón (lo vence el repaso) y un envío sigue con el encargado
  await descartarBorrador(ctx, conv, d?.status === 'draft' && !conEncargado(d) ? d : null, 'lo dejó a medias', deCero);
  return { mensajes, d: null };
}
const CIERRE = /\b(d[eé]ja(lo|la)?( eso| esto| as[ií])?|olv[ií]d(alo|ate|a eso)|ya no( quiero| lo quiero| hace falta)?|no importa|mejor no|cancela(lo)?)\b/i;

// El último que ya confirmó, o un envío que está con el encargado
const EN_CURSO = ['confirmed', 'dispatching', 'no_rider', 'assigned', 'at_pickup', 'picked_up', 'at_dropoff'];
async function pedidoEnCurso(ctx, cliente) {
  const o = (await ctx.db.select('orders', { where: { customer_id: cliente.id, status: ['in', [...SIN_CONFIRMAR, ...EN_CURSO]] }, order: 'created_at.desc', limit: 10 }))
    .find((x) => EN_CURSO.includes(x.status) || conEncargado(x));
  return o ? { code: o.code, status: EN_CURSO.includes(o.status) ? o.status : o.owner_approval.status === 'pending' ? 'envio_esperando_al_encargado' : 'envio_aprobado_falta_que_confirme' } : null;
}

// ---------------------------------------------------------------- herramientas (solo lectura)
async function herramienta(ctx, conv, cliente, t, vistos, area) {
  const p_area = await areaParaBuscar(ctx, area);
  switch (t.tool) {
    case 'list_merchants': {
      const r = await ctx.db.rpc('fn_list_merchants', { p_category: t.category ?? null, p_area });
      r.forEach((m) => vistos.merchants.add(m.id));
      return r;
    }
    case 'search_catalog': case 'get_merchant': {
      let id = uuidONull(t.merchant_id), otro = null;
      if (!id && t.merchant_id) {   // puso el nombre del negocio en vez de su código
        const iguales = (await comerciosRegistrados(ctx, p_area)).filter((m) => mismoNegocio(t.merchant_id, m.name));
        if (iguales.length === 1) id = iguales[0].id; else if (!iguales.length) otro = t.merchant_id;
      }
      const query = t.query || otro || '';
      const { items: r, menus } = await ctx.db.rpc('fn_search_all', { p_query: query, p_merchant: id, p_category: t.category ?? null, p_area });
      menus.forEach((m) => vistos.merchants.add(m.merchant_id));
      r.forEach((i) => { vistos.items.add(i.id); vistos.merchants.add(i.merchant_id); });
      if (!r.length && !menus.length && !id && query) return { items: [], nota: SIN_RESULTADOS };
      const nota = otro && claves(otro).length ? { nota: `"${otro}" no está registrado: esto es de OTROS negocios. Si el cliente lo quiere de ahí, es un mandado (category "mandados", "${otro}" en pickup_text).` } : null;
      return menus.length || nota ? { items: r, ...(menus.length ? { menus } : {}), ...nota } : r;
    }
    case 'lookup_business':
      return buscarNegocio(ctx, conv, t.query, area?.zona?.nombre);
    case 'get_saved_addresses':
      return (await ctx.db.select('customer_addresses', { where: { customer_id: cliente.id }, order: 'last_used_at.desc', limit: 5 }))
        .map((a) => ({ id: a.id, label: a.label, reference: a.reference }));
    case 'get_order_status': return await pedidoEnCurso(ctx, cliente) ?? { status: 'sin_pedido_en_curso' };
    case 'quote_delivery': {
      const d = await borrador(ctx, conv);
      if (!d?.merchant || d.dropoff_lat == null) return { ok: false, falta: 'ubicacion_o_comercio' };
      try {
        const q = await ctx.db.rpc('fn_quote_delivery', { p_category: d.category_id, p_from_lat: d.merchant.lat, p_from_lng: d.merchant.lng,
          p_to_lat: d.dropoff_lat, p_to_lng: d.dropoff_lng, p_area: d.area_id });
        const z = await revisarZona(ctx, d.dropoff_lat, d.dropoff_lng, d.area_id);
        return { ok: q.ok && z.ok, cobertura: q.ok && z.ok ? 'si' : 'no', dentro_de_la_zona: z.ok };   // sin precio: lo da el resumen
      } catch (e) { return { ok: false, error: String(e.message).split(':')[0] }; }
    }
    default: return { error: 'herramienta_desconocida' };
  }
}
const comerciosRegistrados = (ctx, p_area) => {
  const leer = () => ctx.db.rpc('fn_list_merchants', { p_category: null, p_area });
  return ctx._turno ? (ctx._turno.comercios ??= leer()) : leer();
};
// Búsqueda de respaldo: cada palabra con sentido del mensaje por separado (la búsqueda exige todas las palabras juntas)
const VACIAS = new Set('que qué tienen tienes tiene hay venden ofrecen como cómo cuanto cuánto estan están esta está para precio precios menu menú quiero dame mandame mándame favor oye hola buenas carta cual cuál cuales cuáles algo los las unos unas del por con más mas ahora todos todas foto fotos imagen imagenes imágenes enseñame enséñame muestrame muéstrame enviame envíame pasame pásame puedes'.split(' '));
async function busquedaDelSistema(ctx, texto, draft, vistos, area) {
  const p_area = await areaParaBuscar(ctx, area);
  const palabras = [...new Set(String(texto).toLowerCase().normalize('NFC').match(/\p{L}{4,}/gu) ?? [])].filter((w) => !VACIAS.has(w)).slice(0, 4);
  const vistosIds = new Set(), salida = [], menus = new Map();
  for (const w of palabras.length ? palabras : ['']) {
    const { items: r, menus: mm } = await ctx.db.rpc('fn_search_all', { p_query: w, p_merchant: draft?.merchant_id ?? null, p_category: null, p_area });
    mm.forEach((m) => { menus.set(m.menu_id, m); vistos.merchants.add(m.merchant_id); });
    for (const i of r) if (!vistosIds.has(i.id)) { vistosIds.add(i.id); salida.push(i); }
  }
  if (!salida.length && !menus.size) {   // nada con esas palabras: lo que hay abierto, para ofrecer alternativas reales
    for (const m of (await ctx.db.rpc('fn_list_merchants', { p_category: null, p_area })).slice(0, 3)) {
      for (const i of await ctx.db.rpc('fn_search_catalog', { p_query: '', p_merchant: m.id, p_category: null })) if (!vistosIds.has(i.id)) { vistosIds.add(i.id); salida.push(i); }
    }
  }
  salida.slice(0, 10).forEach((i) => { vistos.items.add(i.id); vistos.merchants.add(i.merchant_id); });
  return menus.size ? { items: salida.slice(0, 10), menus: [...menus.values()].slice(0, 6) } : salida.slice(0, 10);
}
const SIN_RESULTADOS = 'Ningún comercio registrado tiene eso. No repitas la búsqueda. Si el cliente nombró un negocio, pide lookup_business con su nombre ' +
  '(una vez) y luego trátalo como mandado (category "mandados", el negocio en pickup_text, el producto en free_text).';
const BUSQUEDAS = ['search_catalog', 'get_merchant', 'list_merchants', 'lookup_business'];
const uuidONull = (x) => (/^[0-9a-f-]{36}$/i.test(String(x ?? '')) ? x : null);

// Le faltaron los códigos de lo que pidió el cliente: el sistema busca esos productos (en su comercio, si se sabe cuál es)
async function buscarParaIA(ctx, salida, comercio, vistos, area) {
  const palabras = [...new Set((salida.cart_ops ?? []).flatMap((o) => String(o.free_text ?? o.evidence ?? '').toLowerCase().match(/\p{L}{3,}/gu) ?? []))]
    .filter((w) => claves(w).length && !VACIAS.has(w)).slice(0, 8);
  const buscar = async (p_query) => ctx.db.rpc('fn_search_all', { p_query, p_merchant: comercio ?? null, p_category: null, p_area: await areaParaBuscar(ctx, area) });
  let { items, menus } = await buscar(palabras.join(' or '));
  if (comercio && palabras.length && !items.length) ({ items, menus } = await buscar(''));   // no lo tiene: lo que sí hay
  items.forEach((i) => { vistos.items.add(i.id); vistos.merchants.add(i.merchant_id); });
  menus.forEach((m) => vistos.merchants.add(m.merchant_id));
  return items.length || menus.length ? { items, ...(menus.length ? { menus } : {}) } : { items: [], nota: SIN_RESULTADOS };
}

// ---------------------------------------------------------------- el negocio que dijo el cliente
// La IA entiende "La Sirena", pero a veces escribe el NOMBRE donde va el código. No es un dato inventado: se resuelve aquí.
//   está registrado → su código · no lo está → es un mandado a ese negocio (el nombre en pickup_text)
// Devuelve { motivos, error }: con error, la IA tiene que corregirlo (o preguntarle al cliente).
const DE_COMERCIO = ['comida', 'farmacia', 'supermercado'];
async function resolverNegocio(ctx, salida, { draft, vistos, area, buscado, dicho }) {
  const f = salida?.order_fields ?? {}, motivos = [];
  // Lo mismo con un producto: si no es un código, es lo que pidió con sus palabras
  for (const op of salida?.cart_ops ?? []) if (op.catalog_item_id && !uuidONull(op.catalog_item_id)) {
    const nombre = String(op.catalog_item_id).replace(/[_-]+/g, ' ');
    op.free_text ||= loNombraron(nombre, dicho) ? nombre : op.evidence;
    delete op.catalog_item_id;
    motivos.push('producto_sin_codigo');
  }
  const sinCodigo = f.merchant_id && !uuidONull(f.merchant_id);
  const suyo = draft?.merchant?.name ?? draft?.pickup_text;
  // En un paquete, pickup_text es de dónde se recoge, no un negocio donde comprar
  const paquete = f.category === 'paqueteria' || (!f.category && draft?.kind === 'parcel') || [f.shipping_mode, draft?.shipping_mode].includes('intercity');
  // Con comercio registrado, una dirección en pickup_text es la de ese comercio
  if (draft?.merchant && f.pickup_text && !sinCodigo && !paquete && /\d|(?<!\p{L})(calle|c\/|av(enida)?|carretera|km)(?!\p{L})/iu.test(f.pickup_text)) delete f.pickup_text;
  const nombre = sinCodigo ? f.merchant_id : !f.merchant_id && !paquete ? f.pickup_text : null;
  if (sinCodigo) delete f.merchant_id;
  const mandado = () => { f.category = paquete ? 'paqueteria' : 'mandados'; };
  if (nombre) {
    // El mismo negocio que ya tiene el pedido: no cambia nada
    if (draft?.merchant && mismoNegocio(nombre, suyo)) { f.merchant_id = draft.merchant_id; delete f.pickup_text; return { motivos }; }
    const yaSeSabe = draft && !draft.merchant_id && limpio(suyo) === limpio(nombre);   // el pedido ya es un mandado a ese negocio
    const iguales = yaSeSabe ? [] : (await comerciosRegistrados(ctx, await areaParaBuscar(ctx, area))).filter((m) => mismoNegocio(nombre, m.name));
    if (iguales.length === 1) {
      f.merchant_id = iguales[0].id;
      if (!paquete) f.category = iguales[0].category;
      if (f.pickup_text && mismoNegocio(f.pickup_text, iguales[0].name)) delete f.pickup_text;
      vistos.merchants.add(iguales[0].id);
      motivos.push('negocio_por_nombre');
    } else if (iguales.length) {
      iguales.forEach((m) => vistos.merchants.add(m.id));
      return { motivos, error: `varios_negocios: "${nombre}" puede ser ${iguales.slice(0, 5).map((m) => `${m.name} (merchant_id ${m.id})`).join(' o ')}. Pregúntale al cliente cuál es` };
    } else if (!sinCodigo || loNombraron(nombre, [...dicho, suyo ?? ''])) {
      f.pickup_text ||= nombre;
      mandado();
      if (sinCodigo) motivos.push('negocio_no_registrado_es_mandado');
    } else if (claves(nombre).length && !DE_COMERCIO.includes(limpio(nombre))) {
      return { motivos, error: `ai_guard:negocio_no_dicho: el cliente no ha dicho que lo quiera de "${nombre}". No pongas ese negocio en merchant_id, ni en pickup_text, ni en reply` };
    }
  }
  // Ya se buscó en el catálogo y nadie registrado lo tiene: se compra como mandado
  if (buscado && f.category === 'comida' && !f.merchant_id && !draft?.merchant_id && (salida?.cart_ops ?? []).some((o) => o.free_text && !o.catalog_item_id)) mandado();
  return { motivos };
}

// Lo que el cliente ha dicho de ESTE pedido (sin el mensaje actual): desde el último mensaje de otro pedido
function dichoDelPedido(mensajes, draft, texto) {
  let desde = 0;
  mensajes.forEach((m, k) => { if (m.order_id && m.order_id !== draft?.id) desde = k + 1; });
  const t = mensajes.slice(desde).filter((m) => m.direction === 'in' && m.body).map((m) => m.body);
  if (t.at(-1) === texto) t.pop();
  return t;
}
// Cómo paga y la referencia ("es al lado de la casa verde") que el cliente ya dijo de este pedido y la IA no anotó: se completa, no se le vuelve a pedir
function loQueYaDijo(d, textos) {
  if (d.kind === 'parcel' || d.shipping_mode === 'intercity') return {};
  const ref = !d.dropoff_reference && textos.map((t) => referenciaDicha(t)).findLast(Boolean), pago = !d.payment_plan?.method && textos.map(pagoDicho).findLast(Boolean);
  return { ...(ref && !dichoAsi(ref, d.pickup_text ?? '') ? { dropoff_reference: ref } : {}), ...(pago ? { payment_plan: { ...(d.payment_plan ?? {}), method: pago } } : {}) };
}
// Lo que pidió de otro negocio va en un pedido aparte (true: la IA lo dijo sin nombrarlo)
export const elOtro = (x) => (x === true ? 'lo otro que pediste' : `lo de *${x}*`);
const notaAparte = (x) => (x ? `\n\n👉 ${elOtro(x).replace(/^l/, 'L')} va en un pedido aparte, apenas confirmes este.` : '');
const DICE_APARTE = /pedido aparte|en otro pedido/i;
// La IA no supo corregirse: no se aplica nada dudoso ni se dice que quedó anotado. La primera vez el cliente solo tiene que
// repetirlo; si vuelve a pasar en su próximo mensaje, lo atiende una persona.
async function noEntendi(ctx, conv, draft, v, salida) {
  const motivos = v?.motivos ?? [], hay = (x) => motivos.some((m) => m.startsWith(x));
  if (conv.state?.fallos_ia >= 2) {
    await guardarEstado(ctx, conv, { fallos_ia: 0 });
    return escalar(ctx, conv, { motivo: 'el bot no entendió dos mensajes seguidos: ' + motivos.join('; '), orderId: draft?.id, contexto: { salida } });
  }
  if (v?.aparte) await guardarEstado(ctx, conv, { aparte: v.aparte });
  return enviar(ctx, conv, { texto: hay('dos_negocios') ? `Este pedido ya es de *${draft?.merchant?.name ?? draft?.pickup_text}* 👍 Lo del otro negocio te lo llevamos en un pedido aparte, apenas confirmes este.`
    : hay('item_no_disponible') ? 'Ese producto no está disponible ahora mismo 🙏 ¿Qué otra cosa te anoto?'
    : draft?.items.length ? 'Disculpa, eso último no lo entendí bien 🙏 ¿Me lo escribes otra vez, con otras palabras?'
    : 'Disculpa, no te entendí bien 🙏 ¿Me lo escribes otra vez? Dime qué quieres y de qué negocio.' }, draft?.id);
}
const NO_ES_MOTIVO = 'Eso no es motivo para pasar el chat a una persona: resuélvelo tú. Anota lo que sí entendiste y pregúntale al cliente, con palabras sencillas, solo lo que falta o lo que no quedó claro ' +
  '(si algo no lo tenemos, dilo y sigue). Solo si es una emergencia, una queja, una receta, un problema con un pedido en curso o el cliente pide una persona, vuelve a escalar.';

// ---------------------------------------------------------------- turno
const CORRECCIONES = 2;   // veces que se le devuelve a la IA una salida con errores
// Cloudflare corta en 50 llamadas externas por mensaje, y armar y mandar el resumen gasta unas 18. Pasado este punto (p.ej. Google
// saturado: cada modelo que falla es otra llamada) la IA ya no busca ni corrige más: se contesta con lo que hay, nunca silencio
const LLAMADAS_PARA_PENSAR = 26;
export async function turnoCliente(ctx, conv, texto, { origen = 'text', nombre } = {}) {
  const cliente = await asegurarCliente(ctx, conv, nombre);
  const { mensajes: recientes, d: draft } = await charlaDeAhora(ctx, conv, texto);   // va primero: si vuelve horas después, limpia lo de antes
  const vistos = { items: new Set(conv.state?.vistos?.items ?? []), merchants: new Set(conv.state?.vistos?.merchants ?? []) };
  const resultados = [];
  let r, salida, v, nota = null, rechazada = null, correcciones = 0, reintento = false, buena = null, fotos = [], menus = [], sinProducto = false, aparte = null;
  const anotado = {};   // la referencia y el pago que ya entendió en este turno: si al corregir otra cosa los olvida, no se pierden
  let area = await areaDe(ctx, conv, draft, cliente);
  // Lo que no cambia dentro del turno se lee una sola vez
  const mensajes = comoHistorial(conv, recientes.slice(-8));
  // Mensajes anteriores del cliente (sin el actual): una cita de ahí es real, no inventada
  const previos = recientes.filter((m) => m.direction === 'in' && m.body).map((m) => m.body);
  if (previos.at(-1) === texto) previos.pop();
  const tema = dichoDelPedido(recientes, draft, texto);
  const negocio = await ajuste(ctx, 'business_name', 'Chamaquito Express');
  const enCurso = draft ? null : await pedidoEnCurso(ctx, cliente);
  const yaBusco = () => resultados.some((x) => BUSQUEDAS.includes(x.tool));
  // El negocio que dijo el cliente y las reglas: qué se hace con lo que propuso la IA
  const revisar = async () => {
    const neg = await resolverNegocio(ctx, salida, { draft, vistos, area, buscado: yaBusco(),
      dicho: [...recientes.map((m) => m.body ?? ''), texto, ...resultados.filter((x) => x.tool === 'lookup_business').map((x) => JSON.stringify(x))] });
    const res = await verificar(ctx, salida, texto, draft, vistos, { buscoCatalogo: yaBusco(), previos, tema, area });
    res.motivos.unshift(...(sinProducto ? ['no_es_un_producto'] : []), ...neg.motivos, ...(neg.error ? [neg.error] : []));
    if (neg.error) res.errores.unshift(neg.error);
    aparte = res.aparte ?? aparte;
    return res;
  };
  // Se le devuelve a la IA con una nota (y, si se equivocó, con lo que había contestado)
  const deNuevo = (aviso, suya = null) => { nota = aviso; rechazada = suya; };
  const loSuyo = () => Object.fromEntries(['action', 'intent', 'reply', 'cart_ops', 'order_fields'].filter((k) => salida?.[k] !== undefined)
    .map((k) => [k, JSON.parse(JSON.stringify(salida[k], (c, x) => (c.startsWith('_') ? undefined : x)))]));
  for (let paso = 0; paso < 5; paso++) {
    const cabe = (tope) => paso < tope && (ctx.usadas?.() ?? 0) < LLAMADAS_PARA_PENSAR;   // ¿otra vuelta de la IA?
    const { z, otras } = await zonaParaIA(ctx, area);
    const ctxModelo = {
      negocio: negocio ?? 'Chamaquito Express',
      primer_mensaje: mensajes.length <= 1,
      cliente: { nombre: cliente.name },
      zona: z, ...(otras ? { otras_zonas: otras } : {}),
      borrador: draft ? resumenParaIA(draft) : null,
      ...(!draft && conv.state?.pin ? { ubicacion_recibida: true } : {}),
      hora_local: horaLocal(ahoraIso(ctx)),
      pedido_en_curso: enCurso,
      resultados_herramientas: resultados, mensajes, origen,
      ...(nota ? { nota_sistema: nota } : {}), ...(rechazada ? { tu_salida_anterior: rechazada } : {}),
    };
    r = await ctx.llm.json({ agente: 'cliente', user: JSON.stringify(ctxModelo) });
    if (r.error) {
      await registrarIA(ctx, { conv, orderId: draft?.id, agente: 'cliente', r, valida: false, escalada: !buena });
      if (!buena) return escalar(ctx, conv, { motivo: 'IA no disponible: ' + r.error, orderId: draft?.id });
      ({ salida, v } = buena);   // la IA se cayó mientras afinaba un detalle: la respuesta anterior ya servía
      v ??= await revisar();
      break;
    }
    salida = structuredClone(r.salida);   // en el registro queda lo que dijo la IA, sin lo que corrija el sistema
    sinProducto = soloProductos(salida, { negocio: draft?.merchant?.name ?? draft?.pickup_text, paquete: draft?.kind === 'parcel' });
    for (const [k, vale] of [['dropoff_reference', (x) => typeof x === 'string' && x.trim()], ['payment_method', (x) => ['cash', 'transfer'].includes(x)]]) {
      if (vale(salida?.order_fields?.[k])) anotado[k] = salida.order_fields[k];
      else if (anotado[k] && salida?.action === 'reply') (salida.order_fields ??= {})[k] = anotado[k];
    }
    if (salida?.area) area = await fijarArea(ctx, conv, draft, salida.area, [texto, ...previos]) ?? area;
    if (salida?.action === 'tools' && salida.tool_requests?.length && cabe(3)) {
      for (const t of salida.tool_requests) {
        // la misma búsqueda dos veces no trae nada nuevo
        const igual = resultados.find((x) => x.tool === t.tool && (x.args.query ?? '') === (t.query ?? '') && (x.args.merchant_id ?? '') === (t.merchant_id ?? ''));
        resultados.push({ tool: t.tool, args: t, result: igual ? { repetida: true, nota: 'Ya hiciste esta búsqueda; usa ese resultado.' } : await herramienta(ctx, conv, cliente, t, vistos, area) });
      }
      await registrarIA(ctx, { conv, orderId: draft?.id, agente: 'cliente', r, motivos: ['tools'] });
      continue;
    }
    // Ya buscó bastante: tiene que responder con lo que hay (nunca un "dame un segundo" que se queda colgado)
    if (salida?.action === 'tools') {
      await registrarIA(ctx, { conv, orderId: draft?.id, agente: 'cliente', r, motivos: ['demasiadas_busquedas'], valida: false });
      if (paso < 4) { deNuevo('Ya no hay más búsquedas en este turno. Responde AHORA (action "reply") con lo que hay en resultados_herramientas. ' + SIN_RESULTADOS); continue; }
      salida = { ...salida, action: 'reply', tool_requests: [] };
      if (PROMETE_BUSCAR.test(salida.reply) || !salida.reply) salida.reply = RESPUESTA_SIN_RESULTADOS;
    }
    // Red: "déjame ver…" sin pedir herramientas, preguntar lo que ya dijo, o querer pasar el chat a una persona sin motivo → que lo vuelva a hacer
    if (!reintento && cabe(3)) {
      const promete = salida?.action !== 'tools' && !yaBusco() && PROMETE_BUSCAR.test(salida?.reply ?? '');
      const olvidos = descuidos(salida, texto, { antes: tema, vacio: !draft?.items.length && draft?.kind !== 'parcel', sinProducto, tiene: {
        referencia: draft?.dropoff_reference ?? tema.map((t) => referenciaDicha(t)).findLast(Boolean), pago: draft?.payment_plan?.method ?? tema.map(pagoDicho).findLast(Boolean),
        pin: draft ? draft.dropoff_lat != null : !!conv.state?.pin, paquete: draft?.kind === 'parcel' || draft?.shipping_mode === 'intercity' } });
      const porAnotar = [olvidos.map((x) => x[0]).join('+'), olvidos.map((x) => x[1]).join('\nAdemás: ')];
      const enOtra = await zonaNuestra(ctx, area, salida);   // lo dio por fuera, pero es otra provincia que sí atendemos
      const sinRazon = escalaSinRazon(salida, texto);
      const [motivo, aviso] = enOtra ? ['zona_nuestra', `Ese lugar SÍ lo atendemos: pertenece a "${enOtra}". Pon area: "${enOtra}" y sigue con el pedido normal (si es llevar algo de una zona nuestra a otra, regla 13).`]
        : olvidos[0]?.[0] === 'ya_lo_dijo' ? porAnotar
        : promete ? ['promete_buscar_sin_herramienta', 'Dijiste que ibas a buscar pero no pediste herramientas. Pide search_catalog o list_merchants ahora (action "tools").']
        : sinRazon && salida.need_human_reason === 'unverified_price' ? ['escala_por_precio', 'No escales por precios ni por el menú: pide search_catalog y pon los ids en show_items; el sistema muestra los precios reales.']
        : sinRazon ? ['escala_sin_razon:' + salida.need_human_reason, NO_ES_MOTIVO]
        : olvidos.length ? porAnotar : [];
      if (motivo) {
        const soloAnotar = motivo === porAnotar[0];   // la respuesta sirve, solo le falta anotar o no repreguntar
        reintento = true; deNuevo(aviso, soloAnotar ? loSuyo() : null);
        if (soloAnotar) buena = { salida };
        await registrarIA(ctx, { conv, orderId: draft?.id, agente: 'cliente', r, motivos: [motivo], valida: false });
        continue;
      }
    }
    v = await revisar();
    // Un negocio dudoso ya se quitó: con otro intento por delante, que lo corrija; en el último, lo demás sí sirve
    const quedaIntento = correcciones < CORRECCIONES && cabe(4);
    if (v.errores.length && v.decision !== 'escalate' && quedaIntento) v.decision = 'retry';
    await registrarIA(ctx, { conv, orderId: draft?.id, agente: 'cliente', r, motivos: v.motivos,
      valida: v.decision !== 'retry', escalada: v.decision === 'escalate' });
    // No buscó en el catálogo antes de hablar del menú: el sistema busca por las palabras del cliente y se lo da
    if (v.decision === 'retry' && v.motivos.some((x) => x.startsWith('debe_buscar')) && cabe(4)) {
      resultados.push({ tool: 'search_catalog', args: { tool: 'search_catalog', query: texto, por: 'sistema' },
        result: await busquedaDelSistema(ctx, texto, draft, vistos, area) });
      deNuevo('El sistema ya buscó en el catálogo por ti (resultados_herramientas). Responde con esos resultados: pon los ids en show_items; si no hay, dilo y ofrece lo que sí hay.');
      continue;
    }
    // Dice que manda una foto que no existe o que la IA no ha visto: que lo corrija
    fotos = await fotosEnviables(ctx, salida?.show_photos, vistos.items);
    // Pidió el menú y solo se encontró un comercio con menú en foto: va aunque la IA olvide marcarlo
    const losMenus = resultados.flatMap((x) => x.result?.menus ?? []), conMenu = [...new Set(losMenus.map((m) => m.merchant_id))];
    if (salida.show_menu && !uuidONull(salida.show_menu)) salida.show_menu = losMenus.find((m) => mismoNegocio(salida.show_menu, m.merchant ?? ''))?.merchant_id ?? salida.show_menu;   // puso el nombre
    const hayItems = resultados.some((x) => (Array.isArray(x.result) ? x.result : x.result?.items ?? []).some((i) => i.merchant));
    if (NOMBRA_MENU.test(texto) && ['browse', 'greeting', 'other'].includes(salida.intent) && !salida.cart_ops?.length && !uuidONull(salida.show_menu) && conMenu.length === 1) salida.show_menu = conMenu[0];
    menus = await menusEnviables(ctx, uuidONull(salida.show_menu), vistos.merchants);
    const faltaMenu = !menus.length && (salida.show_menu || (prometeMenu(salida.reply) && !salida.show_items?.length && !salida.show_place && !(PIDE_MENU.test(texto) && hayItems)));
    if (['apply', 'confirm'].includes(v.decision) && !reintento && cabe(4) && faltaMenu) {
      reintento = true; buena = { salida, v };
      deNuevo('No hay menú en foto que enviar: show_menu solo admite el merchant_id de un comercio que venga en "menus" o con has_menu true. Usa show_items con productos del catálogo, o di con honestidad que no tienes ese menú.');
      continue;
    }
    if (['apply', 'confirm'].includes(v.decision) && !fotos.length && !menus.length && !reintento && cabe(4) && (salida.show_photos?.length || prometeFoto(salida.reply))) {
      reintento = true; buena = { salida, v };
      deNuevo('No hay foto que enviar: show_photos solo admite ids de search_catalog con has_image true. Pon esos ids, o di con honestidad que no tienes foto de eso y describe el producto con los datos del catálogo.');
      continue;
    }
    if (v.decision === 'retry' && quedaIntento) {
      correcciones++;
      // Le faltan los códigos: el sistema los busca y se los da
      const comercio = uuidONull(salida.order_fields?.merchant_id) ?? draft?.merchant_id;
      if (v.motivos.some((x) => /^(ai_guard:item_|free_text_en_|no_esta_en_el_menu|item_no_disponible)/.test(x)) && (comercio || !yaBusco()) && !resultados.some((x) => x.args.por === 'sistema' && x.args.merchant_id === comercio)) {
        resultados.push({ tool: 'search_catalog', args: { tool: 'search_catalog', merchant_id: comercio, por: 'sistema' }, result: await buscarParaIA(ctx, salida, comercio, vistos, area) });
      }
      deNuevo('Tu salida anterior (tu_salida_anterior) fue rechazada: ' + v.errores.map((x) => x.replace(/^ai_guard:/, '')).join('; ') + '. Corrige eso y conserva lo demás.', loSuyo());
      continue;
    }
    break;
  }
  const stale = (v?.motivos ?? []).filter((x) => x.startsWith('precio_referencial:')).map((x) => x.split(':')[1]);
  const fallo = !v || v.decision === 'retry';
  await guardarEstado(ctx, conv, { stale: [...new Set([...(conv.state?.stale ?? []), ...stale])].slice(-30), vistos: { items: [...vistos.items].slice(-60), merchants: [...vistos.merchants].slice(-30) },
    ultima_intencion: salida?.intent ?? null, fallos_ia: fallo ? (conv.state?.fallos_ia ?? 0) + 1 : 0 });

  if (fallo) return noEntendi(ctx, conv, draft, v, salida);
  if (v.decision === 'escalate') return escalar(ctx, conv, { motivo: v.motivos.join('; '), orderId: draft?.id, contexto: { salida } });

  if (v.decision === 'confirm') {
    const qMoneda = v.preguntas.find((x) => x.botones?.includes('Pesos (RD$)'));
    if (qMoneda) {
      const [p] = await ctx.db.insert('pending_actions', { conversation_id: conv.id, kind: 'ask_currency',
        payload: { salida, texto, motivos: v.motivos, montos: v.montos }, question: qMoneda.texto });
      return enviar(ctx, conv, { texto: qMoneda.texto,
        botones: [{ id: `pa:${p.id}:DOP`, titulo: 'Pesos (RD$)' }, { id: `pa:${p.id}:USD`, titulo: 'Dólares (US$)' }] }, draft?.id);
    }
    const q = v.preguntas.find((x) => x.botones?.length);
    if (q) {
      const [p] = await ctx.db.insert('pending_actions', { conversation_id: conv.id, kind: 'confirm_customer',
        payload: { salida, texto, motivos: v.motivos, montos: v.montos }, question: q.texto });
      return enviar(ctx, conv, { texto: q.texto, botones: [{ id: `pa:${p.id}:si`, titulo: 'Sí' }, { id: `pa:${p.id}:no`, titulo: 'No' }] }, draft?.id);
    }
  }
  if (!(salida.show_items?.length) && PIDE_MENU.test(texto)) {
    const encontrados = resultados.filter((x) => ['search_catalog', 'get_merchant'].includes(x.tool)).flatMap((x) => (Array.isArray(x.result) ? x.result : x.result?.items ?? []));
    salida.show_items = [...new Set(encontrados.map((i) => i.id))].slice(0, 10);
  }
  salida.show_items = (salida.show_items ?? []).filter((id) => vistos.items.has(id));
  salida._texto = texto; salida._dicho = [...tema, texto];
  // Lo de otro negocio va en un pedido aparte: el cliente tiene que enterarse aunque la respuesta sea el resumen de este
  salida._aparte = (salida.cart_ops ?? []).some((o) => o.op === 'clear') ? null : aparte ?? (DICE_APARTE.test(salida.reply ?? '') || null);
  // show_place: el sistema agrega lo que se encontró en internet del último negocio buscado
  const lugar = [...resultados].reverse().find((x) => x.tool === 'lookup_business' && x.result?.encontrado);
  salida._lugar = salida.show_place && lugar ? lugar.result.clave : null;
  if (PIDE_TASA.test(texto)) salida.show_rate = true;
  if (!menus.length && !salida.show_items.length && !salida._lugar && prometeMenu(salida.reply)) salida.reply = 'De ese negocio no tengo el menú 🙏 Dime qué quieres y te lo buscamos.';
  else if (!fotos.length && !menus.length && prometeFoto(salida.reply)) salida.reply = 'Ahora mismo no tengo foto de ese producto 🙏 ¿Te lo anoto o quieres ver otra cosa?';
  const res = await aplicarCliente(ctx, conv, cliente, salida, v);
  if (menus.length) {
    const [c] = await porIds(ctx, 'merchants', [menus[0].merchant_id]);
    await enviarMenus(ctx, conv, menus, c?.name ?? 'Menú');
  }
  if (fotos.length) await enviarFotos(ctx, conv, fotos);
  return res;
}

const sinTilde = (t) => String(t ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const PROMETE_BUSCAR = /d[ée]jame (ver|buscar|revisar|chequear|mostrarte)|te muestro (lo|qu[ée])|(un|dame un) (momento|momentito|segundo)|ya te (busco|digo|reviso)|voy a (buscar|revisar|ver)/i;
const RESPUESTA_SIN_RESULTADOS = 'Ese negocio no lo tengo registrado, pero te lo podemos ir a comprar como mandado 🛵 ' +
  '¿Me confirmas qué quieres exactamente y me mandas tu ubicación 📍?';
const PIDE_TASA = /(a c[oó]mo|a cu[aá]nto|cu[aá]nto).{0,25}(d[oó]lar|d[oó]lares|us\$|usd)|tasa (del d[ií]a|de cambio|del d[oó]lar)/i;
const PIDE_MENU = /precio|cu[aá]nto (cuesta|vale|sale|es|son|cobran)|men[uú]|la carta|qu[ée] (tienen|tienes|hay|venden|ofrecen)|opciones/i;

// Lista con precios REALES del catálogo (la IA solo elige qué mostrar; las cifras salen de la base)
async function textoMenu(ctx, ids) {
  if (!ids?.length) return '';
  const items = (await porIds(ctx, 'catalog_items', ids)).filter((i) => i.is_available);
  if (!items.length) return '';
  const mids = [...new Set(items.map((i) => i.merchant_id))];
  const comercios = new Map((await porIds(ctx, 'merchants', mids)).map((m) => [m.id, m.name]));
  const dias = Number(await ajuste(ctx, 'price_stale_days', 7));
  const viejo = (i) => Date.parse(ahoraIso(ctx)) - Date.parse(i.last_verified_at) > dias * 864e5;
  const orden = new Map(ids.map((id, n) => [id, n]));
  items.sort((a, b) => orden.get(a.id) - orden.get(b.id));
  let hayViejo = false;
  const bloques = mids.map((mid) => {
    const filas = items.filter((i) => i.merchant_id === mid).map((i) => {
      const v = viejo(i); hayViejo ||= v;
      return `• ${i.name} — ${formatear(Number(i.price_minor), i.currency)}${v ? ' *' : ''}`;
    });
    return (mids.length > 1 || comercios.get(mid) ? `*${comercios.get(mid) ?? ''}*\n` : '') + filas.join('\n');
  });
  return '\n\n' + bloques.join('\n\n') + (hayViejo ? '\n\n* precio de referencia, se confirma en el resumen' : '') + '\n\n_El delivery se calcula con tu ubicación._';
}

async function verificar(ctx, salida, texto, draft, vistos, { buscoCatalogo = false, previos = [], tema = [], area = null } = {}) {
  const items = await porIds(ctx, 'catalog_items', [...vistos.items, ...(draft?.items ?? []).map((i) => i.catalog_item_id).filter(Boolean)]);
  const mids = [...vistos.merchants, ...(draft?.merchant_id ? [draft.merchant_id] : [])];
  const comercios = await porIds(ctx, 'merchants', mids);
  // Lo pedido en texto a un comercio registrado: ¿está en su menú en foto?
  const mio = uuidONull(salida?.order_fields?.merchant_id) ?? draft?.merchant_id;
  const menuTexto = mio && (salida?.cart_ops ?? []).some((o) => o.free_text && !o.catalog_item_id)
    ? (await menusEnviables(ctx, mio, new Set(mids))).map((m) => m.texto).join(' | ') : '';
  return verificarTurnoCliente(salida, SCHEMA(), {
    menuTexto, texto, buscoCatalogo, pideFoto: pideFoto(texto), textosPrevios: previos, textosTema: tema, ahora: new Date(ahoraIso(ctx)), precioViejoDias: Number(await ajuste(ctx, 'price_stale_days', 7)),
    categoria: salida?.order_fields?.category ?? draft?.category_id, merchantActual: draft?.merchant_id, envioMarcado: draft?.shipping_mode === 'intercity', lugaresFuera: (await zonaParaIA(ctx, area)).z?.fuera ?? [],
    catalogo: new Map(items.map((i) => [i.id, i])), comercios: new Map(comercios.map((m) => [m.id, m])),
    borrador: draft ? { negocio: draft.kind === 'parcel' ? null : draft.merchant?.name ?? draft.pickup_text, items: draft.items, categoria: draft.category_id } : null,
  });
}

function resumenParaIA(d) {
  return { code: d.code, estado: d.status, comercio: d.merchant ? { id: d.merchant.id, nombre: d.merchant.name } : null, categoria: d.category_id,
    ...(!d.merchant && d.pickup_text ? { [d.kind === 'parcel' ? 'se_recoge_en' : 'se_compra_en']: d.pickup_text } : {}),
    items: d.items.map((i) => ({ catalog_item_id: i.catalog_item_id, descripcion: i.description, cantidad: Number(i.qty) })),
    tiene_pin: d.dropoff_lat != null || d.pickup_lat != null, referencia: d.dropoff_reference, pago: d.payment_plan ?? null,
    envio: d.shipping_mode === 'intercity' ? { destino: d.destination_place, aprobacion: d.owner_approval?.status ?? 'sin_pedir', notas: d.notes } : 'local' };
}

// ---------------------------------------------------------------- aplicar al borrador
const PROMETE_RESUMEN = /(te|le) (preparo|mando|env[ií]o|dejo|paso|hago|armo)[^.!?\n]{0,25}resumen/iu;
export async function aplicarCliente(ctx, conv, cliente, salida, v, monedaElegida = null) {
  let d = await borrador(ctx, conv);
  let reabierto = false;
  const faltabaAntes = d ? faltantes(d).length : 1;   // sin pedido todavía, faltaba todo
  const f = salida.order_fields ?? {};
  // Primero lo que se quita y después lo que se agrega, venga en el orden que venga
  const ops = [...(salida.cart_ops ?? [])].sort((a, b) => ({ clear: 0, remove: 1 }[a.op] ?? 2) - ({ clear: 0, remove: 1 }[b.op] ?? 2));
  const catalogo = await porIds(ctx, 'catalog_items', ops.map((o) => o.catalog_item_id).filter(Boolean));
  const porId = new Map(catalogo.map((i) => [i.id, i]));

  const merchantId = f.merchant_id ?? d?.merchant_id ?? catalogo[0]?.merchant_id ?? null;
  let categoria = f.category ?? d?.category_id ?? null;
  if (!categoria && merchantId) categoria = (await porIds(ctx, 'merchants', [merchantId]))[0]?.category_id;
  const interurbano = f.shipping_mode === 'intercity' || (d?.shipping_mode === 'intercity' && f.shipping_mode !== 'local');
  if (interurbano && !categoria) categoria = 'paqueteria';
  const hayAlgo = ops.length || Object.keys(f).length;
  // Sin un comercio registrado es un mandado: lo que ya dijo queda anotado desde ahora (antes se perdía callado hasta saber el negocio)
  const hayDatos = ops.length || f.pickup_text || f.dropoff_reference || f.notes || (f.payment_method && f.payment_method !== 'unknown') || (v?.montos ?? []).length;
  if (!d && !merchantId && hayDatos && DE_COMERCIO.includes(categoria)) categoria = 'mandados';

  // El cliente cancela o cierra el tema: el borrador se descarta (lo que mande después es otra cosa)
  const textoCliente = v?.texto ?? salida._texto ?? '';
  if (d && (salida.intent === 'cancel_request' || (CIERRE.test(textoCliente) && ['other', 'greeting', 'out_of_scope', 'cancel_request'].includes(salida.intent)))) {
    await descartarBorrador(ctx, conv, d, 'el cliente cerró el tema');
    return enviar(ctx, conv, { texto: salida.reply });
  }

  // Fuera de la zona y NO es un envío por guagua/mensajería: la IA ya lo explicó; el dueño recibe la alarma
  if (!interurbano && (salida.intent === 'out_of_zone' || f.out_of_zone_place)) {
    // Un borrador local sin nada todavía (ni productos ni pines) era para esto mismo: no sirve, se descarta
    if (d && !d.items.length && d.pickup_lat == null && d.dropoff_lat == null) { await descartarBorrador(ctx, conv, d, 'el pedido era fuera de la zona'); d = null; }
    const lugar = f.out_of_zone_place || (await areaDe(ctx, conv, d, cliente))?.zona?.fuera?.find((x) => sinTilde(v?.texto ?? salida._texto).includes(sinTilde(x))) || 'sin especificar';
    await alertaFueraDeZona(ctx, conv, { lugar, respuesta: salida.reply, orderId: d?.id });
    return enviar(ctx, conv, { texto: salida.reply }, d?.id);
  }

  if (!d && hayAlgo && categoria && (merchantId || ['mandados', 'paqueteria'].includes(categoria))) {
    const [cat] = await ctx.db.select('categories', { where: { id: categoria }, limit: 1 });
    const pin = conv.state?.pin;
    const [nuevo] = await ctx.db.insert('orders', { kind: cat.default_order_kind, category_id: categoria, customer_id: cliente.id,
      customer_name_snapshot: cliente.name, merchant_id: merchantId, dropoff_lat: pin?.lat ?? null, dropoff_lng: pin?.lng ?? null,
      ...(conv.state?.area_id ? { area_id: conv.state.area_id } : {}) });   // la base decide: comercio → pin → esta
    await guardarEstado(ctx, conv, { draft_order_id: nuevo.id, pin: null });
    d = { ...nuevo, items: [], merchant: merchantId ? (await porIds(ctx, 'merchants', [merchantId]))[0] : undefined, customer: cliente };
  }

  if (d) {
    if (d.status === 'awaiting_customer_confirmation' && (ops.length || Object.keys(f).length)) {
      await ctx.db.rpc('fn_transition_order', { p_order: d.id, p_to: 'draft', p_actor: 'ai', p_actor_id: null, p_reason: 'cliente cambia' });
      reabierto = true;
    }
    const cambios = await otroNegocio(ctx, d, f, ops, interurbano);
    // Al llegar este mensaje no había ningún producto anotado, o con él se vacía el pedido para armarlo otra vez ("no, de La Sirena")
    const sinNada = !d.items.length || ops.some((o) => o.op === 'clear' && !o._repetida);
    const sueltos = d.items.some((i) => !i.catalog_item_id) && ops.some((o) => o.op === 'add' && o.catalog_item_id) &&
      (!!cambios.merchant_id || (d.kind === 'catalog' && !(await menusEnviables(ctx, d.merchant_id, new Set([d.merchant_id]))).length));
    const nuevos = [];
    for (const op of ops) {
      if (op.op === 'clear') { if (!op._repetida) { await ctx.db.borrar('order_items', { order_id: d.id }); d.items = []; } continue; }
      // "Una pizza", anotada antes de saber de qué comercio, es este producto de su catálogo (no otro más)
      const deCatalogo = op.op === 'add' && op.catalog_item_id ? porId.get(op.catalog_item_id) : null;
      const sueltosHoy = sueltos && deCatalogo?.is_available ? d.items.filter((i) => !i.catalog_item_id) : [];
      const suelto = sueltosHoy.find((i) => enMenu(deCatalogo.name, i.description)) ?? sueltosHoy.find((i) => enMenu(op.evidence, i.description));   // "una fría" = Cerveza Presidente
      if (suelto) {
        Object.assign(suelto, { catalog_item_id: deCatalogo.id, description: deCatalogo.name });
        await ctx.db.update('order_items', { id: suelto.id }, { catalog_item_id: deCatalogo.id, description: deCatalogo.name, unit_price_minor: deCatalogo.price_minor, source: 'catalog',
          ...(op.qty && !op._repetida ? { qty: Math.max(1, Number(op.qty)) } : {}) });
        continue;
      }
      // Lo dijo en otro mensaje: ya se anotó entonces. Si el pedido está vacío, no se anotó: se anota ahora
      if (op._repetida && !(op._tema && op.op === 'add' && sinNada)) continue;
      const existente = itemDe(op, d.items);
      if (op.op === 'remove' && existente) { await ctx.db.borrar('order_items', { id: existente.id }); d.items = d.items.filter((i) => i !== existente); continue; }
      // Media libra sí; medio producto del catálogo no
      const cant = Number(op.qty) > 0 && !(op.catalog_item_id ?? existente?.catalog_item_id) ? Number(op.qty) : Math.max(1, Number(op.qty ?? 1));
      if (existente) { await ctx.db.update('order_items', { id: existente.id }, { qty: op.op === 'set_qty' ? cant : Number(existente.qty) + cant }); continue; }
      if (op.op !== 'add' && op.op !== 'set_qty') continue;
      if (op.free_text && !op.catalog_item_id && !op._menu && !['farmacia', 'supermercado', 'mandados', 'paqueteria'].includes(d.category_id)) continue;
      const ci = op.catalog_item_id ? porId.get(op.catalog_item_id) : null;
      if (ci ? !ci.is_available : op.catalog_item_id || !op.free_text) continue;      // las guardas ya pararon lo inventado
      nuevos.push({ order_id: d.id, catalog_item_id: ci?.id ?? null, description: ci?.name ?? op.free_text,
        qty: cant, unit_price_minor: ci ? ci.price_minor : null, source: ci ? 'catalog' : 'free_text' });
    }
    // Todos de una vez (una lista larga del súper no puede gastar una llamada por producto), en el orden en que los pidió
    if (nuevos.length) await ctx.db.insert('order_items', nuevos.map((x, k) => (ctx._turno?.desde ? { ...x, created_at: new Date(ctx._turno.desde + k).toISOString() } : x)));
    if (interurbano && d.shipping_mode !== 'intercity') {
      cambios.shipping_mode = 'intercity';
      // el pin que mandó el cliente es dónde se recoge, no dónde se entrega
      if (d.dropoff_lat != null && d.pickup_lat == null && !d.merchant_id) Object.assign(cambios, { pickup_lat: d.dropoff_lat, pickup_lng: d.dropoff_lng, dropoff_lat: null, dropoff_lng: null });
    }
    if (interurbano && f.out_of_zone_place) cambios.destination_place = f.out_of_zone_place;
    // Si cambia lo que se envía o el destino, el dueño debe volver a aprobar (el costo puede cambiar)
    if (d.shipping_mode === 'intercity' && ['approved', 'pending'].includes(d.owner_approval?.status) &&
        (ops.length || (f.out_of_zone_place && f.out_of_zone_place !== d.destination_place))) cambios.owner_approval = null;
    if (f.dropoff_reference) cambios.dropoff_reference = f.dropoff_reference;
    // Le pedimos la referencia y contestó con ella, pero la IA no la anotó: la guarda el sistema
    else if (!d.dropoff_reference && conv.state?.pide_ref === d.id) {
      const ref = esReferencia(textoCliente, ops, f) ? textoCliente.trim().slice(0, 200) : !f.pickup_text && referenciaDicha(textoCliente, true);
      if (ref) cambios.dropoff_reference = ref;
    }
    if (f.pickup_text && !d.merchant_id) cambios.pickup_text = f.pickup_text;
    if (f.notes) cambios.notes = f.notes;
    if (f.recipient_name) cambios.customer_name_snapshot = f.recipient_name;
    const plan = { ...(d.payment_plan || {}) };
    if (f.payment_method && f.payment_method !== 'unknown') plan.method = f.payment_method;
    if (f.payment_currency && f.payment_currency !== 'unknown') plan.currency = f.payment_currency;
    // Un monto que ya había dicho antes solo cuenta si no quedó anotado
    const anotado = { tender: plan.tender_minor != null, budget: !sinNada || d.product_amount_estimated_minor != null, tip: Number(d.tip_minor) > 0 };
    const montos = (v.montos ?? []).filter((m) => !m.repetido || !anotado[m.kind]);
    for (const m of montos) {
      const moneda = m.currency === 'unspecified' || m.currency === 'mixed' ? monedaElegida : m.currency;
      if (!moneda) continue;
      if (m.kind === 'tender') { plan.tender_minor = m.minor; plan.currency = moneda; plan.method = plan.method ?? 'cash'; }
      if (m.kind === 'budget') cambios.product_amount_estimated_minor = moneda === d.currency ? m.minor
        : equivalente(m.minor, moneda, d.currency, await tasaActual(ctx));
      if (m.kind === 'tip') cambios.tip_minor = moneda === d.currency ? m.minor : equivalente(m.minor, moneda, d.currency, await tasaActual(ctx));
    }
    // Dijo el precio de varias cosas ("un pollo de dos y medio y un jugo de uno y medio"): el total se sabe en caja, no se toma solo el último
    if (montos.filter((m) => m.kind === 'budget').length > 1) cambios.product_amount_estimated_minor = null;
    if (Object.keys(plan).length) cambios.payment_plan = plan;
    if (Object.keys(cambios).length) await ctx.db.update('orders', { id: d.id }, cambios);
    d = await cargarPedido(ctx, d.id);
    const olvidado = loQueYaDijo(d, salida._dicho ?? []);
    if (Object.keys(olvidado).length) await actualizar(ctx, d, olvidado);
    await recalcularEstimado(ctx, d);
    if (salida._aparte && conv.state?.aparte !== salida._aparte) await guardarEstado(ctx, conv, { aparte: salida._aparte });
  }

  if (salida.intent === 'ready_for_summary' && d) return intentarResumen(ctx, conv, d, salida.reply, salida._aparte);
  // Con este mensaje se completó lo que faltaba (aunque la IA no lo diga): va el resumen para confirmar
  if (d && d.status === 'draft' && faltabaAntes > 0 && !faltantes(d).length && ['build_order', 'modify_order', 'other'].includes(salida.intent) &&
      !/\?/.test(textoCliente)) return intentarResumen(ctx, conv, d, salida.reply, salida._aparte);
  // Cambió algo después del resumen, o la IA dijo que lo preparaba: el resumen sale en este mismo turno
  if (d && d.status === 'draft' && d.shipping_mode !== 'intercity' && !/\?/.test(salida.reply ?? '') && !/\?/.test(textoCliente) &&
      ((reabierto && !faltantes(d).length) || PROMETE_RESUMEN.test(salida.reply ?? ''))) return intentarResumen(ctx, conv, d, salida.reply, salida._aparte);
  if (d && !d.dropoff_reference && /referencia/i.test(salida.reply ?? '') && conv.state?.pide_ref !== d.id) await guardarEstado(ctx, conv, { pide_ref: d.id });
  const tasa = salida.show_rate ? await tasaActual(ctx) : null;
  const lineaTasa = tasa ? `\n\n💵 Tasa de hoy: US$1 = ${formatear(Math.round(tasa * 100), 'DOP')}. Puedes pagar en pesos o en dólares.` : '';
  const lineaLugar = salida._lugar ? textoLugar(conv, salida._lugar) : '';
  const lineaOtro = DICE_APARTE.test(salida.reply ?? '') ? '' : notaAparte(salida._aparte);
  return enviar(ctx, conv, { texto: salida.reply + await textoMenu(ctx, salida.show_items) + lineaLugar + lineaTasa + lineaOtro }, d?.id);
}

// El cliente dijo el negocio después de empezar, o se cambió de negocio: el pedido pasa a ser de ese. Devuelve qué cambiar en él.
// Nunca mueve a otro negocio productos de uno que ya se sabía (eso lo paran las guardas: "dos_negocios")
async function otroNegocio(ctx, d, f, ops, interurbano) {
  if (d.kind === 'parcel' || interurbano || f.category === 'paqueteria') return {};
  const suyo = d.merchant?.name ?? d.pickup_text, vacio = !queQueda(d.items, ops).length;
  let comercio = null;
  if (f.merchant_id && f.merchant_id !== d.merchant_id) {
    [comercio] = await porIds(ctx, 'merchants', [f.merchant_id]);
    if (!comercio || !(vacio || !suyo || mismoNegocio(suyo, comercio.name))) return {};
  } else if (f.merchant_id || !d.merchant_id || f.category !== 'mandados' || !f.pickup_text || !vacio) return {};
  const [cat] = await ctx.db.select('categories', { where: { id: comercio?.category_id ?? 'mandados' }, limit: 1 });
  const cambios = { merchant_id: comercio?.id ?? null, category_id: cat.id, kind: cat.default_order_kind, ...(comercio ? { pickup_text: null } : {}),
    ...(d.merchant_id ? { product_amount_estimated_minor: null } : {}) };   // la suma era de los productos del otro
  Object.assign(d, { merchant_id: cambios.merchant_id, category_id: cat.id, kind: cat.default_order_kind, merchant: comercio ?? undefined });
  return cambios;
}

// d: el pedido recién leído. Lo que cambie en la base queda también en él.
const actualizar = async (ctx, d, cambios) => Object.assign(d, (await ctx.db.update('orders', { id: d.id }, cambios))[0]);
async function recalcularEstimado(ctx, d) {
  const conPrecio = d.items.filter((i) => i.unit_price_minor != null), suma = conPrecio.reduce((s, i) => s + Number(i.line_total_minor), 0);
  if (d.kind !== 'catalog' || !conPrecio.length) return;
  const antes = d.product_amount_estimated_minor == null ? null : Number(d.product_amount_estimated_minor);
  // Se agregó algo sin precio (del menú en foto): la suma anterior ya no es el total, se sabe en caja
  const ahora = conPrecio.length === d.items.length ? suma : antes === suma ? null : antes;
  if (ahora !== antes) await actualizar(ctx, d, { product_amount_estimated_minor: ahora });
}

// ---------------------------------------------------------------- resumen (lo arma el sistema)
// Lo que falta para poder mostrar el resumen (la moneda no: sin decirla, es la del pedido, pesos)
function faltantes(d) {
  if (d.shipping_mode === 'intercity') return ['envio'];   // ese camino lo maneja pedirAprobacionEnvio
  const falta = [];
  if (['catalog', 'shopping'].includes(d.kind) && !d.merchant) falta.push('el comercio');
  if (d.kind !== 'parcel' && !d.items.length) falta.push('qué productos quieres');
  if (d.dropoff_lat == null) falta.push('tu ubicación (envíame el pin 📍)');
  if (!d.dropoff_reference) falta.push('una referencia para encontrarte');
  if (!(d.payment_plan || {}).method) falta.push('cómo pagas (efectivo o transferencia)');
  return falta;
}

// "espérenme afuera del auto aire", "casa verde frente al colmado": no es pregunta, ni saludo, ni trae otros cambios
function esReferencia(texto, ops, f) {
  const t = String(texto ?? '').trim();
  if (!t || t.length > 200 || /\?/.test(t) || ops.length) return false;
  if (f.payment_method && f.payment_method !== 'unknown') return false;
  return !/^(hola|buenas?|ok|okay|dale|gracias|s[ií]|no|listo|perfecto)\W*$/i.test(t);
}
export async function intentarResumen(ctx, conv, d, replyIA, aparte = null) {
  if (d.shipping_mode === 'intercity') return pedirAprobacionEnvio(ctx, conv, d, replyIA);
  const falta = faltantes(d);
  if (falta.length) {
    if (!d.dropoff_reference && conv.state?.pide_ref !== d.id) await guardarEstado(ctx, conv, { pide_ref: d.id });
    return enviar(ctx, conv, { texto: 'Para preparar tu resumen me falta:\n• ' + falta.join('\n• ') }, d.id);
  }
  const plan = d.payment_plan || {};

  const z = await revisarZona(ctx, d.dropoff_lat, d.dropoff_lng, d.area_id);
  if (!z.ok) return fueraDeZonaPorPin(ctx, conv, z, d.id);

  let origen = d.merchant ? { lat: d.merchant.lat, lng: d.merchant.lng } : { lat: d.pickup_lat, lng: d.pickup_lng };
  let origenAprox = false;
  if (origen.lat == null && !d.merchant) {   // mandado a un negocio sin pin: se cotiza desde el centro de la zona (aprox.)
    const zz = (await areaDe(ctx, conv, d))?.zona;
    if (zz?.centro?.lat != null) { origen = { lat: zz.centro.lat, lng: zz.centro.lng }; origenAprox = true; }
  }
  if (origen.lat == null) return escalar(ctx, conv, { motivo: 'el comercio no tiene ubicación cargada', orderId: d.id });
  let q;
  try {
    q = await ctx.db.rpc('fn_quote_delivery', { p_category: d.category_id, p_from_lat: origen.lat, p_from_lng: origen.lng,
      p_to_lat: d.dropoff_lat, p_to_lng: d.dropoff_lng, p_area: d.area_id });
  } catch (e) { return escalar(ctx, conv, { motivo: 'no se pudo cotizar: ' + String(e.message).split(':')[0], orderId: d.id }); }
  if (!q.ok) return escalar(ctx, conv, { motivo: `fuera de cobertura (${q.km} km)`, orderId: d.id,
    aviso: 'Esa dirección queda fuera de nuestra zona normal. Te comunico con una persona del equipo para ver si podemos ayudarte 🙏' });

  const nuevoPlan = { ...plan };
  if (plan.currency && plan.currency !== d.currency) {
    const tasa = await tasaActual(ctx);
    if (!tasa) return escalar(ctx, conv, { motivo: 'falta la tasa del día', orderId: d.id });
    nuevoPlan.rate = tasa;                       // se congela la tasa que ve el cliente
  }
  const stale = d.items.some((i) => i.catalog_item_id && conv.state?.stale?.includes(i.catalog_item_id));
  await actualizar(ctx, d, { delivery_fee_minor: q.fee_minor, delivery_quote: { ...q, precio_referencial: stale, origen_aprox: origenAprox }, payment_plan: nuevoPlan });

  // ¿El billete anunciado alcanza?
  const t = total(d);
  if (nuevoPlan.tender_minor) {
    const eq = nuevoPlan.currency && nuevoPlan.currency !== d.currency ? equivalente(nuevoPlan.tender_minor, nuevoPlan.currency, d.currency, nuevoPlan.rate) : nuevoPlan.tender_minor;
    if (eq < t) return enviar(ctx, conv, { texto: `El total es ${formatear(t, d.currency)} y con ${formatear(nuevoPlan.tender_minor, nuevoPlan.currency ?? d.currency)} ` +
      `(${formatear(eq, d.currency)}) no alcanza. ¿Con cuánto pagarías?` }, d.id);
  }
  if (d.status === 'draft') await ctx.db.rpc('fn_transition_order', { p_order: d.id, p_to: 'awaiting_customer_confirmation', p_actor: 'ai', p_actor_id: null, p_reason: 'resumen' });
  return enviar(ctx, conv, { texto: textoResumen(d) + notaAparte(aparte), botones: botonesResumen(d) }, d.id);
}
const botonesResumen = (d) => [{ id: `ped:conf:${d.id}`, titulo: 'Confirmar' }, { id: `ped:camb:${d.id}`, titulo: 'Cambiar algo' }, { id: `ped:canc:${d.id}`, titulo: 'Cancelar' }];

// ---------------------------------------------------------------- zona de reparto
// Provincias abiertas. Con una sola todo es como siempre; con varias hay que saber en cuál está el cliente.
async function areasAbiertas(ctx) {
  const leer = () => ctx.db.select('areas', { where: { is_active: true }, order: 'created_at.asc' });
  return ctx._turno ? (ctx._turno.areas ??= leer()) : leer();
}
// La del pedido → la que dijo o la de su pin → la de su último pedido → null (varias abiertas y no se sabe)
async function areaDe(ctx, conv, d, cliente) {
  const as = await areasAbiertas(ctx);
  if (as.length <= 1) return as[0] ?? null;
  for (const id of [d?.area_id, conv?.state?.area_id, cliente?.area_id]) { const a = id && as.find((x) => x.id === id); if (a) return a; }
  return null;
}
const areaParaBuscar = async (ctx, area) => ((await areasAbiertas(ctx)).length > 1 ? area?.id ?? null : null);
const lugaresDe = (a) => [a.name, a.zona?.nombre, ...(a.zona?.dentro ?? [])].filter(Boolean).map(sinTilde);
const esDe = (a, lugar) => { const l = sinTilde(lugar).trim(); return !!l && lugaresDe(a).some((x) => x === l || x.startsWith(l + ' ') || l.startsWith(x + ' ')); };
// Lo que ve la IA: la zona del cliente (null = preguntar) y, si hay más provincias abiertas, cuáles son
async function zonaParaIA(ctx, area) {
  const as = await areasAbiertas(ctx), z = area?.zona;
  if (as.length <= 1) return { z: z ? { nombre: z.nombre, dentro: z.dentro, fuera: z.fuera, envios_fuera: z.envios_fuera } : null };
  const otras = as.filter((a) => a.id !== area?.id);
  return { otras: otras.map((a) => ({ area: a.name, nombre: a.zona.nombre, dentro: a.zona.dentro })),
    z: z ? { area: area.name, nombre: z.nombre, dentro: z.dentro, fuera: (z.fuera ?? []).filter((l) => !otras.some((a) => esDe(a, l))), envios_fuera: z.envios_fuera } : null };
}
// La IA dice en qué provincia está el cliente: vale si existe y el cliente la nombró (o un lugar de ahí).
// Con comercio o punto de recogida ya puesto manda el pedido.
async function fijarArea(ctx, conv, d, nombre, textos) {
  const as = await areasAbiertas(ctx);
  if (as.length <= 1) return null;
  const a = as.find((x) => esDe(x, nombre)), dicho = sinTilde(textos.join(' | '));
  if (!a || !lugaresDe(a).some((l) => dicho.includes(l.replace(/ \(.*$/, '')))) return null;
  if (d && (d.merchant_id || d.pickup_lat != null || d.dropoff_lat != null)) return null;
  if (conv.state?.area_id !== a.id) await guardarEstado(ctx, conv, { area_id: a.id });
  if (d && d.area_id !== a.id) { await ctx.db.update('orders', { id: d.id }, { area_id: a.id }); d.area_id = a.id; }
  return a;
}
async function zonaNuestra(ctx, area, salida) {
  const lugar = salida?.order_fields?.out_of_zone_place;
  if (!lugar || salida.order_fields.shipping_mode === 'intercity') return null;
  const as = await areasAbiertas(ctx);
  return as.length > 1 ? as.find((a) => a.id !== area?.id && esDe(a, lugar))?.name ?? null : null;
}
// Un punto en una provincia cerrada cuenta como fuera
async function revisarZona(ctx, lat, lng, area = null) {
  const z = await ctx.db.rpc('fn_zone_check', { p_lat: lat, p_lng: lng, p_area: area });
  return { ...z, ok: z.ok && z.abierta !== false };
}

// Alarma al dueño (una cada 30 min por conversación) para que revise si la IA respondió bien
async function alertaFueraDeZona(ctx, conv, { lugar, km = null, respuesta = null, orderId = null }) {
  const ultima = conv.state?.alerta_zona_at ? Date.parse(conv.state.alerta_zona_at) : 0;
  if (Date.parse(ahoraIso(ctx)) - ultima < 30 * 60e3) return;
  await guardarEstado(ctx, conv, { alerta_zona_at: ahoraIso(ctx) });
  const ultimos = (await historial(ctx, conv)).slice(-6);
  await crearIncidente(ctx, { severidad: 'critical', tipo: 'fuera_de_zona', conv, orderId,
    resumen: `Cliente ${conv.wa_id} fuera de la zona: ${lugar}${km != null ? ` (${Number(km).toFixed(1)} km del centro)` : ''}. Revisa la respuesta del bot.`,
    contexto: { lugar, km, respuesta_bot: respuesta, ultimos_mensajes: ultimos } });
}

async function fueraDeZonaPorPin(ctx, conv, z, orderId = null) {
  const texto = `Ese punto queda fuera de nuestra zona de reparto (*${z.zona}*) 🙏 ` +
    'Si es un paquete o un producto para enviar por guagua o mensajería, dime y lo coordino con el encargado.';
  await alertaFueraDeZona(ctx, conv, { lugar: 'pin fuera de la zona', km: z.km, respuesta: texto, orderId });
  return enviar(ctx, conv, { texto }, orderId);
}

// ---------------------------------------------------------------- envío fuera de la zona: lo aprueba el dueño
async function pedirAprobacionEnvio(ctx, conv, d, replyIA) {
  const falta = [];
  if (!d.items.length && !d.notes) falta.push('qué vamos a enviar');
  if (!d.destination_place) falta.push('a qué lugar va (o de dónde viene)');
  if (!d.merchant && !d.pickup_text && d.pickup_lat == null) falta.push('dónde lo recogemos (mándame el pin 📍)');
  if (!d.notes) falta.push('nombre y teléfono de quien lo recibe');
  if (!(d.payment_plan || {}).method) falta.push('cómo pagas (efectivo o transferencia)');
  if (falta.length) return enviar(ctx, conv, { texto: 'Para pasarle tu envío al encargado me falta:\n• ' + falta.join('\n• ') }, d.id);
  if (d.pickup_lat != null) {
    const z = await revisarZona(ctx, d.pickup_lat, d.pickup_lng, d.area_id);
    if (!z.ok) return fueraDeZonaPorPin(ctx, conv, z, d.id);
  }
  const estado = d.owner_approval?.status;
  if (estado === 'pending') return enviar(ctx, conv, { texto: 'Tu envío ya está con el encargado. Te escribo apenas lo apruebe 🙏' }, d.id);
  if (estado === 'approved') return enviarResumenAprobado(ctx, d.id);
  await ctx.db.update('orders', { id: d.id }, { owner_approval: { status: 'pending', reason: 'envio_fuera_de_zona', lugar: d.destination_place, pedido_at: ahoraIso(ctx) } });
  await crearIncidente(ctx, { severidad: 'critical', tipo: 'aprobacion_envio', orderId: d.id, conv,
    resumen: `${d.code}: envío por guagua/mensajería (${d.destination_place}). Revisa, pon el costo y aprueba.`,
    contexto: { respuesta_bot: replyIA ?? null, ultimos_mensajes: (await historial(ctx, conv)).slice(-8) } });
  return enviar(ctx, conv, { texto: `Listo ✅ Tengo los datos de tu envío (*${d.destination_place}*). Se lo paso al encargado para ` +
    'confirmar el costo y la salida; te escribo apenas lo apruebe 🙏' }, d.id);
}

// El dueño aprobó (fijó costo y a dónde se lleva): ahora el cliente ve el resumen y confirma con botones
export async function enviarResumenAprobado(ctx, orderId) {
  let d = await cargarPedido(ctx, orderId);
  const conv = await obtenerConversacion(ctx, d.customer.wa_id);
  const plan = { ...(d.payment_plan || {}) };
  if (plan.currency && plan.currency !== d.currency) {
    plan.rate = await tasaActual(ctx);
    await ctx.db.update('orders', { id: d.id }, { payment_plan: plan });
  }
  if (d.status === 'draft') await ctx.db.rpc('fn_transition_order', { p_order: d.id, p_to: 'awaiting_customer_confirmation', p_actor: 'owner', p_actor_id: null, p_reason: 'envío aprobado' });
  d = await cargarPedido(ctx, orderId);
  if (!await borrador(ctx, conv)) await guardarEstado(ctx, conv, { draft_order_id: d.id });   // de esto se habla ahora: un "dale" es para este envío
  return enviar(ctx, conv, { texto: `✅ El encargado aprobó tu envío a *${d.destination_place}*.\n\n` + textoResumen(d), botones: botonesResumen(d) }, d.id);
}

// Pin de ubicación del cliente
// silencioso: llegó junto con un texto (mismo lote): se guarda sin contestar; el turno del texto responde por los dos
export async function ubicacionCliente(ctx, conv, lat, lng, { silencioso = false } = {}) {
  const { mensajes: recientes, d } = await charlaDeAhora(ctx, conv);
  // Si ya se sabe de dónde sale (comercio o recogida), el punto tiene que ser de esa misma provincia
  const recoge = d && (d.shipping_mode === 'intercity' || (d.kind === 'parcel' && d.pickup_lat == null));
  const z = await revisarZona(ctx, lat, lng, d && (d.merchant_id || (!recoge && d.pickup_lat != null)) ? d.area_id : null);
  if (z.ok && z.area_id && !d?.merchant_id && conv.state?.area_id !== z.area_id && (await areasAbiertas(ctx)).length > 1) await guardarEstado(ctx, conv, { area_id: z.area_id });
  const enviarSi = (salida, orderId) => (silencioso ? null : enviar(ctx, conv, salida, orderId));
  if (!d) {
    await guardarEstado(ctx, conv, { pin: { lat, lng } });
    if (!z.ok) return fueraDeZonaPorPin(ctx, conv, z);
    if (silencioso) return null;
    // ¿Acaba de pedir algo (y su turno no llegó a armar el pedido)? El pin es parte de esa misma conversación
    const pedido = ['build_order', 'browse', 'modify_order'].includes(conv.state?.ultima_intencion) ? textosRecientes(recientes) : [];
    if (pedido.length) return turnoCliente(ctx, conv, [...pedido, '📍 [envió su ubicación]'].join('\n'), { origen: 'text' });
    return enviar(ctx, conv, { texto: '📍 Ubicación recibida, está dentro de nuestra zona ✅\n¿Qué necesitas? Pedir comida o algo de una tienda, un mandado, o llevar un paquete.' });
  }
  // Paquete dentro de la zona sin comercio: el primer pin es dónde recogemos, el segundo dónde entregamos
  if (d.kind === 'parcel' && !d.merchant_id && d.shipping_mode !== 'intercity' && d.pickup_lat == null) {
    await ctx.db.update('orders', { id: d.id }, { pickup_lat: lat, pickup_lng: lng });
    if (!z.ok) return fueraDeZonaPorPin(ctx, conv, z, d.id);
    return enviarSi({ texto: '📍 Listo, ahí recogemos el paquete ✅\nAhora mándame el pin 📍 de *dónde lo entregamos* (o escríbeme la dirección y una referencia).' }, d.id);
  }
  if (d.shipping_mode === 'intercity') {   // en un envío, el pin es dónde recogemos
    await ctx.db.update('orders', { id: d.id }, { pickup_lat: lat, pickup_lng: lng });
    if (!z.ok) return fueraDeZonaPorPin(ctx, conv, z, d.id);
    return enviarSi({ texto: '📍 Listo, ahí recogemos el paquete ✅' }, d.id);
  }
  await actualizar(ctx, d, { dropoff_lat: lat, dropoff_lng: lng });
  if (!z.ok) return fueraDeZonaPorPin(ctx, conv, z, d.id);
  if (!silencioso && !(d.dropoff_reference && d.payment_plan?.method)) {
    const olvidado = loQueYaDijo(d, dichoDelPedido(recientes, d));
    if (Object.keys(olvidado).length) await actualizar(ctx, d, olvidado);
  }
  if (!d.dropoff_reference) {
    if (conv.state?.pide_ref !== d.id) await guardarEstado(ctx, conv, { pide_ref: d.id });
    return enviarSi({ texto: '📍 Recibido. ¿Alguna referencia para encontrarte? (color de la casa, frente a qué queda…)' }, d.id);
  }
  if (silencioso) return null;
  // Con el pin puede quedar completo: va el resumen (o lo que todavía falte), nunca un "recibido" que deja el pedido parado
  return intentarResumen(ctx, conv, d);
}

// Textos del cliente de los últimos minutos que todavía no armaron un pedido (sin saludos ni el pin mismo)
const RECIENTE_MS = 10 * 60e3;
function textosRecientes(recientes) {
  const m = recientes.slice(-8).reverse();
  const desde = Date.parse(m[0]?.created_at) - RECIENTE_MS;   // m[0] es el pin que acaba de llegar
  const salida = [];
  for (const [n, x] of m.entries()) {   // del más nuevo hacia atrás, hasta otro pin
    if (Date.parse(x.created_at) < desde) break;
    if (x.direction !== 'in') continue;
    if (x.type === 'location') { if (n > 0) break; continue; }
    if (['text', 'audio'].includes(x.type) && x.body && !/^\s*(hola|buenas?( \w+)?|saludos|ok|gracias)\W*$/i.test(x.body)) salida.unshift(x.body);
  }
  return salida.slice(-3);
}

export { producto };
