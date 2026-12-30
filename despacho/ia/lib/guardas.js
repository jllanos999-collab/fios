// Guardas determinísticas que se aplican a TODA salida de la IA antes de tocar la base o
// escribirle a alguien. La IA propone; esto decide:
//   apply    → se ejecuta tal cual
//   confirm  → se le pregunta a la persona con botones (texto armado aquí, no por la IA)
//   retry    → la salida violó una regla: se le devuelve a la IA con el motivo para que la corrija
//   escalate → humano + alarma. Con clientes, solo por algo del CLIENTE (queja, receta, lo pidió…):
//              un error de la propia IA (un código mal puesto, una cita que no está) se corrige, nunca lo paga el cliente
import { validar } from './esquema.js';
import { normalizar, palabrasANumero, parsearMonto, montoYMedio, preciosYMedio, mismoMonto, HAY_MEDIDA, equivalente, formatear } from './numeros.js';
import { limpio, claves, dichoAsi, mismoLugar, mismoNegocio, parecida } from './parecido.js';

// La cita debe estar en lo que la persona REALMENTE dijo (normalizado). Si no, la IA la inventó.
// Una cita de 2 o 3 letras ("sí") tiene que ser una palabra entera: "si" no sale de "sirena".
export const anclada = (evidencia, fuente) => {
  const e = limpio(evidencia), f = limpio(fuente);
  return e.length > 0 && (e.length > 3 || /\d/.test(e) ? f.includes(e) : ` ${f} `.includes(` ${e} `));
};

// Montos en el texto de respuesta: la IA no debe dar precios; los pone el sistema.
const MONTO_EN_TEXTO = /(rd\s?\$|us\s?\$|\$)\s?\d|\d[\d.,]*\s?(pesos|dolares|d[oó]lares|usd|dop)\b/i;

const PRIORIDAD = { apply: 0, confirm: 1, retry: 2, escalate: 3 };
function resultado() {
  const r = { decision: 'apply', motivos: [], errores: [], preguntas: [], montos: [], revision: false };   // errores: lo que la IA debe corregir
  r.subir = (d, motivo) => { if (PRIORIDAD[d] > PRIORIDAD[r.decision]) r.decision = d; r.motivos.push(motivo); if (d === 'retry') r.errores.push(motivo); };
  return r;
}
const fin = (r) => { delete r.subir; return r; };

// ---------------------------------------------------------------- clientes
// ctx: { texto, catalogo: Map(id → {merchant_id, is_available, requires_prescription, last_verified_at}),
//        comercios: Map(id → {is_active, category_id}), merchantActual, categoria, precioViejoDias, ahora,
//        textosPrevios: lo que dijo antes · textosTema: de eso, lo de ESTE pedido,
//        borrador: { negocio, items: [{catalog_item_id, description}], categoria } }
export const PIDE_MENU = /precio|cu[aá]nto (cuesta|vale|sale|cobran)|a c[oó]mo (est[aá]n?|es|son|sale|venden)|men[uú]|la carta|qu[ée] (\p{L}+ )?(tienen|tienes|hay|venden|ofrecen)|(tienen|tienes|hay|venden) (arepa|pollo|pizza|comida|hamburguesa|empanada|pica ?pollo|medicina|algo)/iu;

// Lugar de destino dicho en el texto: primero uno de la lista de lugares fuera de la zona; si no, "a/en/para <Nombre Propio>"
function lugarDelTexto(texto, lista = []) {
  const plano = (x) => String(x).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const enLista = lista.find((l) => plano(texto).includes(plano(l)));
  if (enLista) return enLista;
  const m = String(texto).match(/\b(?:a|en|para|hasta|hacia)\s+((?:(?:de|del|la|las|los)\s+)?[A-ZÁÉÍÓÚÑ][\p{L}]+(?:\s+(?:de\s+|del\s+)?[A-ZÁÉÍÓÚÑ][\p{L}]+){0,2})/u);
  return m ? m[1].slice(0, 80) : null;
}
const ENVIO_GUAGUA = /\b(por|en) (la |una )?(guagua|mensajer[ií]a|caribe ?tours|metro ?tours|vimenpaq|courier)\b/i;

// ¿De dónde sale lo que se anota? 'ahora' = de este mensaje · 'antes' = de uno anterior del cliente · null = de ninguno (la IA se lo inventó o citó mal)
const cita = (c, t) => anclada(c, t) || dichoAsi(c, t);
function origenProducto(op, ctx) {
  if (cita(op.evidence, ctx.texto)) return 'ahora';
  if (claves(op.evidence).length && (ctx.textosPrevios ?? []).some((t) => cita(op.evidence, t))) return 'antes';
  // Citó mal, pero el producto sí está en el mensaje
  return ['add', 'set_qty'].includes(op.op) && op.free_text && dichoAsi(op.free_text, ctx.texto) ? 'ahora' : null;
}
function origenMonto(c, ctx) {
  if (anclada(c, ctx.texto) || mismoMonto(c, ctx.texto)) return 'ahora';
  return (ctx.textosPrevios ?? []).some((t) => anclada(c, t) || mismoMonto(c, t)) ? 'antes' : null;
}
// El producto del pedido al que se refiere una operación. Para quitar o cambiar basta nombrarlo ("el salami" = "barra de salami") si no hay
// duda de cuál es; y si solo hay uno, ni eso ("mejor que sean 3")
export function itemDe(op, items) {
  if (op.op !== 'add' && !op.catalog_item_id && !op.free_text && items.length === 1) return items[0];
  const exacto = items.find((i) => (op.catalog_item_id ? op.catalog_item_id === i.catalog_item_id : !!op.free_text && limpio(op.free_text) === limpio(i.description)));
  if (exacto || op.op === 'add' || !op.free_text) return exacto;
  const parecidos = items.filter((i) => enMenu(op.free_text, i.description));
  return parecidos.length === 1 ? parecidos[0] : undefined;
}
// Lo que queda del pedido con este mensaje (lo que se quitó en otro ya no cuenta)
export function queQueda(items, ops) {
  const valen = ops.filter((o) => !o._repetida);
  return valen.some((o) => o.op === 'clear') ? [] : items.filter((i) => !valen.some((o) => o.op === 'remove' && itemDe(o, items) === i));
}

// La IA quiere pasar el chat a una persona. Solo vale por algo del cliente: una queja, una receta, una política, o que lo pida.
// "Me falta un dato", "no está en el catálogo" o "no entendí" se resuelve preguntando.
const PIDE_PERSONA = /(?<!\p{L})(encargad[oa]|due[ñn][oa]|representante|humano|agente|operador|supervisor|gerente|jef[ea])(?!\p{L})|(?<!\p{L})(habl|comun[ií]|p[aá]s[ae]|ati[eé]nd|atend|contact|ll[aá]m)\p{L}*[^.!?\n]{0,30}(?<!\p{L})(persona|alguien)(?!\p{L})/iu;
const SON_DUDAS = ['missing_data', 'not_in_catalog', 'unverified_price', 'ambiguous'], DEL_CLIENTE = ['complaint', 'prescription', 'policy'];
export const escalaSinRazon = (salida, texto) => (salida?.action === 'escalate' || salida?.need_human === true)
  && salida.intent !== 'complaint' && !DEL_CLIENTE.includes(salida.need_human_reason)
  && !(salida.intent === 'human_request' && !SON_DUDAS.includes(salida.need_human_reason)) && !PIDE_PERSONA.test(texto ?? '');

// ¿Lo pedido comparte alguna palabra con sentido con el menú? (singular/plural da igual)
const GENERICAS = new Set('para con sin una uno unas unos por favor grande mediana mediano pequena pequeno personal familiar orden combo extra'.split(' '));
const raices = (t) => limpio(t).split(' ').filter((w) => w.length > 2 && !GENERICAS.has(w)).map((w) => (w.length > 4 ? w.replace(/(es|s)$/, '') : w));
export function enMenu(pedido, menu) {
  const m = new Set(raices(menu)), p = raices(pedido);
  return p.length ? p.some((w) => m.has(w)) : limpio(menu).includes(limpio(pedido));
}

const PREGUNTA_MONEDA = /(en )?qu[ée] moneda|pesos o (en )?d[oó]lares|d[oó]lares o (en )?pesos/i;
const DOLAR = /d[oó]lar|us\$|usd|verdes?\b/i;

// "Quiero una pizza de Little Caesars" y la IA contesta solo "¿qué te llevamos hoy?": ya lo dijo, hay que anotarlo
const PREGUNTA_QUE = /qu[ée] (te|le|les) (llevamos|traemos|mandamos|buscamos|enviamos)|qu[ée] (quieres|deseas|necesitas|vas a (querer|pedir))|en qu[ée] (te|le) (podemos |puedo )?ayud/i;
// "Una compra", "un mandado", "unas cositas del súper": así se empieza, pero todavía no ha dicho qué quiere
const SERVICIO = 'compras? pedidos? mandados? orden delivery domicilio servicios? encargos? diligencias? cosas? cositas? algo productos? art[ií]culos? s[uú]per supermercado'.split(' ').join('|');
const PIDE_ALGO = new RegExp('(?<!\\p{L})(quiero|dame|m[aá]nda(me|nos)|tr[aá]e(me|nos)|c[oó]mpra(me|nos)|b[uú]sca(me|nos)|necesito)\\s+(un|una|uno|unos|unas|dos|tres|cuatro|cinco|medi[ao]|\\d+)' +
  `\\s+(?!(?:${SERVICIO})(?!\\p{L}))\\p{L}{3,}`, 'iu');
const SIN_PRODUCTO = new RegExp(`^(?:${SERVICIO}|un[ao]?s?|el|l[ao]s?|mis?|del?|en|para|por|con|hacer|quiero|necesito|favor|vari[ao]s|algun[ao]s?)$`);
const GESTION = /^(compras?|pedidos?|mandados?|encargos?|diligencias?|cosas?|cositas?|algo|productos?|articulos?)$/;
// "Una compra", "compra en La Sirena". Pero "pica pollo" del Pica Pollo Yulissa sí es lo que quiere, aunque sea parte del nombre del negocio
const noEsProducto = (t, negocio) => {
  const dice = limpio(t).split(' ').filter(Boolean), resto = dice.filter((w) => !SIN_PRODUCTO.test(w));
  if (!dice.length || !resto.length) return dice.length > 0;
  const suyo = limpio(negocio).split(' ').filter((w) => w && !SIN_PRODUCTO.test(w));
  return dice.some((w) => GESTION.test(w)) && resto.every((w) => suyo.includes(w)) && (dice.includes('en') || suyo.every((w) => resto.includes(w)));
};
// "2 libras de arroz" con qty 2 se leería "2 × 2 libras de arroz" (¿cuatro?): la cantidad va una sola vez, en qty.
// "Dos libras y media" son 2.5 aunque la IA ponga 2. "7 up", "tres leches" o "1/4 de pollo" son parte del nombre
const NUMERO_EN_EL_NOMBRE = /^(7 ?up|tres leches|(4|cuatro) quesos)(?![a-z])/;
export function cantidadUnaVez(op) {
  if (!['add', 'set_qty'].includes(op?.op) || op.catalog_item_id || typeof op.free_text !== 'string' || NUMERO_EN_EL_NOMBRE.test(normalizar(op.free_text))) return;
  const m = op.free_text.trim().match(/^(\d+(?:[.,]\d+)?|\p{L}+)\s+(\p{L}.+)$/su);
  const n = !m ? null : /^\d/.test(m[1]) ? Number(m[1].replace(',', '.')) : /^medi[ao]$/i.test(m[1]) ? 0.5 : palabrasANumero(m[1]);
  if (!n) return;
  const qty = Number(op.qty ?? 1), media = m[2].match(/^(\p{L}+\s+)?y\s+medi[ao]\s+(.+)$/isu);
  if (media) {
    if (HAY_MEDIDA.test(normalizar(op.free_text)) && [1, n, n + 0.5, n + 1].includes(qty)) Object.assign(op, { qty: n + 0.5, free_text: (media[1] ?? '') + media[2] });
  } else if (n === qty || /^una?$/i.test(m[1])) op.free_text = m[2];
}
export function soloProductos(salida, { negocio, paquete } = {}) {   // en un paquete sí puede ser "una compra"
  const f = salida?.order_fields ?? {}, ops = salida?.cart_ops;
  if (!Array.isArray(ops) || paquete || f.category === 'paqueteria' || f.shipping_mode === 'intercity') return false;
  salida.cart_ops = ops.filter((o) => !(o?.op === 'add' && !o.catalog_item_id && typeof o.free_text === 'string' && noEsProducto(o.free_text, f.pickup_text ?? negocio)));
  return salida.cart_ops.length < ops.length;
}
// …o sigue adelante ("para mandártelo necesito tu ubicación") sin haber anotado nada
const SIGUE_PEDIDO = /para (mand|llev|ped|busc|tra)\p{L}+.{0,80}necesito|(?<!\p{L})(anotad[oa]|te (lo |la |los |las )?(mandamos|llevamos))|que te busco/iu;
const NO_SE_PUEDE = /cerrad|no (lo |la |los |las )?(hay|tienen?|tenemos|encontr|aparece|llega|podemos)|otra opci[oó]n/i;
// Va armando el pedido, no hay nada anotado y lo que quiere lo dijo en un mensaje anterior ("Quiero una pizza" → "De Little Caesars"): devuelve ese mensaje
export const olvidoAnotar = (salida, antes = []) => (salida?.action === 'reply' && ['build_order', 'modify_order', 'ready_for_summary'].includes(salida.intent) && !salida.cart_ops?.length
  && salida.order_fields?.category !== 'paqueteria' && salida.order_fields?.shipping_mode !== 'intercity' && !NO_SE_PUEDE.test(salida.reply ?? '') ? antes.findLast((t) => PIDE_ALGO.test(t)) : undefined);
export const yaLoDijo = (salida, texto) => salida?.action === 'reply' && ['build_order', 'greeting'].includes(salida.intent) && !salida.cart_ops?.length &&
  (PREGUNTA_QUE.test(salida.reply ?? '') || (SIGUE_PEDIDO.test(salida.reply ?? '') && !NO_SE_PUEDE.test(salida.reply))) && PIDE_ALGO.test(texto ?? '') && !/qu[ée] sucursal|de qu[ée] negocio/i.test(salida.reply);

// Cómo paga y dónde encontrarlo, dicho por el cliente. Se anota aunque la IA lo olvide: nunca se le pide lo que ya dio
export function pagoDicho(texto) {
  const dice = (...p) => limpio(texto).split(' ').some((w) => p.some((x) => parecida(w, x)));
  const efectivo = dice('efectivo', 'cash'), transferencia = dice('transferencia', 'transferir', 'transfiero');
  if (efectivo === transferencia || /(?<!\p{L})(no|sin)\s+(\p{L}+\s+){0,3}(efe|trans)/iu.test(texto)) return null;
  return efectivo ? 'cash' : 'transfer';
}
// "estoy al lado de la iglesia", "es la casa amarilla frente al parque". Si habla del negocio ("el colmado que está al lado del parque"), no
const LUGAR = '((?:(?:(?:la|una|el|un)\\s+)?(?:casa(?!\\s+de\\s+mi\\s)|edificio|apartamento|residencial|callej[oó]n|port[oó]n|calle)' +
  '|(?:al lado|al frente|enfrente|frente|detr[aá]s|atr[aá]s?|cerca|pegad[oa]|diagonal|a la vuelta|(?:la )?esquina)\\s+(?:del?|al?|con))\\s+[^,.;:!?\\n]{3,80}?)' +
  '(?=\\s+(?:y\\s+)?(?:pag\\p{L}+|te\\s|me\\s|quiero|m[aá]nda|en efe|efe|transf|por favor)|\\s*[,.;:!?\\n]|\\s*$)';
const REFERENCIA = new RegExp('(?:(?<!\\p{L})(?:(?:es)?toy|estamos|vivo|vivimos|mi casa (?:es|est[aá]|queda))|(?:^|[,.;:!\\n]\\s*|\\sy\\s+)(?:es|queda))\\s+(?:(?:en|justo|por|ah[ií])\\s+){0,2}' + LUGAR, 'iu');
const REFERENCIA_SUELTA = new RegExp('(?<!\\p{L})' + LUGAR, 'iu');   // se le acaba de pedir: "casa verde frente al parque, en efectivo"
export function referenciaDicha(texto, pedida = false) {
  const r = String(texto ?? '').match(pedida ? REFERENCIA_SUELTA : REFERENCIA)?.[1].trim();
  return r && claves(r).length > 1 ? r : null;
}

// ¿Anotó varios productos como uno solo? ("arroz, aceite y salami"): después no se podría quitar ni cambiar uno
const CANTIDAD = /^\s*(\d|un[ao]?s?\s|dos\s|tres\s|cuatro\s|cinco\s|seis\s|medi[ao]\s)/i;
function variosEnUno(t) {
  const p = String(t ?? '').replace(/\sy\s+(medi[ao]|cuarto)(?!\p{L})/giu, '').split(/[,;\n+]|\s[ye]\s/i).filter((x) => limpio(x));
  return p.length >= 3 || (p.length === 2 && p.every((x) => CANTIDAD.test(x)));
}

const PIDE = { referencia: /¿[^?]*referencia|(?:falta|necesit\p{L}*|dime|m[aá]ndame|dame|alguna|una)\s[^.!?\n]{0,40}referencia/iu,
  pago: /c[oó]mo (?:\p{L}+ ){0,2}pag|efectivo o (?:por |con |en )?transferencia|(?:forma|m[eé]todo) de pago/iu,
  pin: /(?:falta|necesit\p{L}*|m[aá]nda(?:me|r|rme|s)?|env[ií]a(?:me|r|rme|s)?|dame|comp[aá]rte(?:me)?)\s[^.!?]{0,60}ubicaci[oó]n/iu };
/**
 * Lo que la IA entendió pero dejó sin anotar, anotó mal o volvió a preguntar: se le devuelve UNA vez, todo junto. [[motivo, aviso]…]
 *   antes: lo que el cliente dijo de este pedido en otros mensajes · vacio: el pedido no tiene productos · tiene: { referencia, pago, pin } ya anotados
 *   sinProducto: anotó "una compra" como si fuera un producto (soloProductos lo quitó)
 */
export function descuidos(salida, texto, { antes = [], vacio = true, tiene = {}, sinProducto = false } = {}) {
  const r = [], f = salida?.order_fields ?? {}, reply = salida?.reply ?? '';
  if (yaLoDijo(salida, texto)) r.push(['ya_lo_dijo', 'El cliente YA dijo lo que quiere en este mensaje. No se lo vuelvas a preguntar: anótalo en cart_ops (con evidence) y order_fields, y pide solo lo que falta.']);
  else if (vacio) {
    const olvido = olvidoAnotar(salida, antes);
    if (olvido) r.push(['olvido_anotar', `El cliente ya dijo lo que quiere en un mensaje anterior ("${olvido.slice(0, 160)}") y el pedido no tiene nada anotado. Si sigue siendo eso, anótalo en cart_ops (en evidence, esas mismas palabras) junto con lo que dijo ahora, y no se lo vuelvas a preguntar.`]);
  }
  if (salida?.action !== 'reply' || !['build_order', 'modify_order', 'ready_for_summary'].includes(salida.intent)) return r;
  if (sinProducto && vacio && !r.length && !salida.cart_ops?.length && !/\?/.test(reply)) r.push(['falta_el_producto', 'El cliente todavía no ha dicho qué quiere ("una compra", "un mandado" o "un pedido" no es un producto). Pregúntaselo en tu respuesta.']);
  const junto = (Array.isArray(salida.cart_ops) ? salida.cart_ops : []).find((o) => o?.op === 'add' && !o.catalog_item_id && variosEnUno(o.free_text));
  if (junto) r.push(['varios_en_uno', `Anotaste "${String(junto.free_text).slice(0, 160)}" como un solo producto. Pon una operación por cada producto, con su qty y su evidence, sin dejar ninguno fuera (si de verdad es uno solo con sus ingredientes, déjalo igual).`]);
  if (f.category === 'paqueteria' || f.shipping_mode === 'intercity' || tiene.paquete) return r;
  const dicha = referenciaDicha(texto), sabe = [];
  const anotada = (x) => dichoAsi(x, Object.values(f).filter((y) => typeof y === 'string').join(' '));
  if (dicha && !tiene.referencia && !anotada(dicha)) sabe.push(`dijo "${dicha}" (si es para encontrarlo a él, va en dropoff_reference)`);
  else if (PIDE.referencia.test(reply) && (f.dropoff_reference || tiene.referencia)) sabe.push(`la referencia es "${String(f.dropoff_reference || tiene.referencia).slice(0, 120)}"`);
  const metodo = f.payment_method && f.payment_method !== 'unknown' ? f.payment_method : pagoDicho(texto) ?? tiene.pago;
  if (metodo && PIDE.pago.test(reply)) sabe.push(`paga ${metodo === 'transfer' ? 'por transferencia (payment_method "transfer")' : 'en efectivo (payment_method "cash")'}`);
  if (tiene.pin && PIDE.pin.test(reply)) sabe.push('ya mandó su ubicación 📍');
  if (sabe.length) r.push(['ya_se_sabe', `Esto el cliente ya lo dio: ${sabe.join('; ')}. Anótalo si falta y no se lo vuelvas a pedir (salvo que lo esté cambiando): pide solo lo que de verdad falta.`]);
  return r;
}

export function verificarTurnoCliente(salida, schema, ctx) {
  const r = resultado();
  const errores = validar(schema, salida);
  if (errores.length) { r.subir('retry', 'esquema: ' + errores.slice(0, 3).join('; ')); return fin(r); }
  if (salida.need_human || salida.action === 'escalate') r.subir('escalate', 'ia_pide_humano:' +
    (!DEL_CLIENTE.includes(salida.need_human_reason) && (salida.intent === 'human_request' || PIDE_PERSONA.test(ctx.texto ?? '')) ? 'human_request' : salida.need_human_reason));
  if (MONTO_EN_TEXTO.test(salida.reply)) r.subir('retry', 'reply_con_montos: los precios los pone el sistema');
  // No se le pregunta la moneda al cliente: se asume pesos. Solo se habla de dólares si él los menciona
  if (PREGUNTA_MONEDA.test(salida.reply ?? '') && !DOLAR.test(ctx.texto ?? '')) r.subir('retry', 'pregunta_moneda: no preguntes la moneda; se asume pesos (RD$) salvo que el cliente diga dólares');
  // Preguntó por el menú/productos y la IA contesta sin haber buscado: podría inventar que hay o que no hay
  if (salida.action !== 'tools' && salida.action !== 'escalate' && !ctx.buscoCatalogo && PIDE_MENU.test(ctx.texto ?? ''))
    r.subir('retry', 'debe_buscar: pide search_catalog o list_merchants antes de responder sobre el menú o los productos');

  // Pide una foto: solo se sabe si hay (y qué muestra) buscando en el catálogo
  if (salida.action !== 'tools' && salida.action !== 'escalate' && !ctx.buscoCatalogo && ctx.pideFoto)
    r.subir('retry', 'debe_buscar: pide search_catalog para saber qué productos tienen foto (has_image)');

  // "por guagua", "por mensajería": es un envío fuera de la zona aunque la IA olvide marcarlo
  // (se corrige aquí mismo, sin reintentar: el modelo a veces lo olvida también en el 2.º intento)
  if (ENVIO_GUAGUA.test(ctx.texto ?? '') && ['build_order', 'modify_order', 'ready_for_summary', 'out_of_zone'].includes(salida.intent) &&
      salida.order_fields?.shipping_mode !== 'intercity' && !ctx.envioMarcado && !errores.length) {
    const f = (salida.order_fields ??= {});
    f.shipping_mode = 'intercity';
    if (!f.category || f.category === 'mandados') f.category = 'paqueteria';
    if (!f.out_of_zone_place) { const l = lugarDelTexto(ctx.texto, ctx.lugaresFuera); if (l) f.out_of_zone_place = l; }
    r.motivos.push('envio_marcado_por_sistema');
  }

  const b = ctx.borrador ?? {};
  if (soloProductos(salida, { negocio: b.negocio, paquete: ctx.categoria === 'paqueteria' })) r.motivos.push('no_es_un_producto');
  const ops = salida.cart_ops ?? [];
  ops.forEach(cantidadUnaVez);
  // Cómo paga se anota aunque la IA lo haya olvidado
  if (['build_order', 'modify_order', 'ready_for_summary'].includes(salida.intent) && [undefined, 'unknown'].includes(salida.order_fields?.payment_method) && pagoDicho(ctx.texto)) {
    (salida.order_fields ??= {}).payment_method = pagoDicho(ctx.texto);
    r.motivos.push('forma_de_pago_anotada_por_sistema');
  }
  if (salida.order_fields?.merchant_id) {
    const m = ctx.comercios.get(salida.order_fields.merchant_id);
    if (!m) r.subir('retry', 'ai_guard:comercio_no_visto: merchant_id solo puede ser un id que venga en resultados_herramientas, nunca un nombre. Si el negocio no está registrado, quita merchant_id y pon su nombre en pickup_text con category "mandados"');
    else if (!m.is_active) r.subir('escalate', 'comercio_inactivo');
    // El rubro es el del comercio registrado, diga lo que diga la IA
    else if (m.category_id && salida.order_fields.category !== 'paqueteria') salida.order_fields.category = m.category_id;
  }
  // ¿Habla de otro negocio que el del pedido en curso? Lo que ya hay en el pedido y este mensaje no quita:
  const f0 = salida.order_fields ?? {};
  // De qué mensaje sale cada operación. Vaciar el pedido se justifica con nombrar ahora el otro negocio, cite lo que cite
  const otro = f0.merchant_id ? ctx.comercios.get(f0.merchant_id)?.name : f0.pickup_text;
  const origenes = new Map(ops.map((op) => [op, op.op === 'clear' && otro && !mismoNegocio(otro, b.negocio ?? '') && dichoAsi(otro, ctx.texto) ? 'ahora' : origenProducto(op, ctx)]));
  const quedan = queQueda(b.items ?? [], ops.filter((op) => origenes.get(op) !== 'antes'));
  const otroNegocio = f0.merchant_id ? f0.merchant_id !== ctx.merchantActual && !mismoNegocio(b.negocio ?? '', ctx.comercios.get(f0.merchant_id)?.name ?? '')
    : !!ctx.merchantActual && f0.category === 'mandados' && !!f0.pickup_text && !mismoNegocio(f0.pickup_text, b.negocio ?? '');
  // Producto de otro comercio con el pedido todavía vacío: el pedido es de ese comercio
  const delCatalogo = ops.map((o) => ctx.catalogo.get(o.catalog_item_id)).find(Boolean);
  if (!f0.merchant_id && ctx.merchantActual && !quedan.length && delCatalogo && delCatalogo.merchant_id !== ctx.merchantActual && ctx.comercios.get(delCatalogo.merchant_id)?.is_active) {
    Object.assign(salida.order_fields ??= {}, { merchant_id: delCatalogo.merchant_id, category: ctx.comercios.get(delCatalogo.merchant_id).category_id });
  }
  const merchant = salida.order_fields?.merchant_id ?? (otroNegocio ? null : ctx.merchantActual) ?? delCatalogo?.merchant_id;
  // Con un comercio registrado manda SU rubro (lo que diga la IA no abre el texto libre en un pedido de comida)
  const delPedido = ctx.merchantActual && !salida.order_fields?.merchant_id && !otroNegocio && salida.order_fields?.category !== 'paqueteria';
  const categoria = (delPedido ? b.categoria : null) ?? salida.order_fields?.category ?? ctx.categoria;
  const permiteTextoLibre = ['farmacia', 'supermercado', 'mandados', 'paqueteria'].includes(categoria);

  // "una pizza de tres y medio" son 350 pesos, no 3.5 pizzas: se corrige aquí aunque la IA lo confunda
  const ym = montoYMedio(ctx.texto);
  if (ym && !HAY_MEDIDA.test(normalizar(ctx.texto))) for (const op of salida.cart_ops ?? []) {
    if (Number(op.qty) !== ym.n + 0.5) continue;
    op.qty = 1;
    r.motivos.push('precio_tomado_como_cantidad');
  }
  // El precio dicho ("de dos y medio") se anota aunque la IA lo haya olvidado; en productos del catálogo manda el catálogo
  if ((salida.cart_ops ?? []).some((op) => op.free_text && !op.catalog_item_id && ['add', 'set_qty'].includes(op.op))) {
    const f = (salida.order_fields ??= {});
    for (const cita of preciosYMedio(ctx.texto)) {
      const v = parsearMonto(cita).value;
      if ((f.money_mentions ?? []).some((m) => parsearMonto(m.evidence)?.value === v)) continue;
      f.money_mentions = [...(f.money_mentions ?? []), { kind: 'budget', evidence: cita }];
      r.motivos.push('precio_anotado_por_sistema');
    }
  }

  // "Pago con 500": con cuánto paga se anota aunque la IA lo haya olvidado
  const paga = /(?<!\p{L})(?:pago|pagar[eé]?|voy a pagar)\s+con\s+((?:RD|US)?\$?\s?\d[\d,.]{1,6}(?!\d)(?:\s*(?:pesos|d[oó]lares|usd))?)/iu.exec(ctx.texto ?? '');
  if (paga && !salida.order_fields?.money_mentions?.length && parsearMonto(paga[1])) {
    (salida.order_fields ??= {}).money_mentions = [{ kind: 'tender', evidence: paga[1].trim() }];
    r.motivos.push('pago_anotado_por_sistema');
  }

  for (const op of salida.cart_ops ?? []) {
    const origen = origenes.get(op);
    if (!origen) {
      r.subir('retry', `ai_guard:cita_inventada: "${op.evidence}" no está en el mensaje del cliente. En evidence copia palabras de su último mensaje (aunque sea solo "sí" o "dale"); si no lo pidió, quita esa operación`);
      continue;
    }
    if (origen === 'antes') {
      // Lo dijo en un mensaje ANTERIOR: ya se anotó en su turno y repetirlo lo duplicaría. Si es de este pedido y al final
      // no quedó anotado nada, se anota ahora (lo decide quien aplica, que sabe lo que hay en el pedido)
      op._repetida = true;
      if ((ctx.textosTema ?? []).some((t) => cita(op.evidence, t))) op._tema = true;
      r.motivos.push('op_repetida_ignorada');
      if (!op._tema || quedan.length) continue;
    }
    if (op.op === 'clear') continue;
    if (op.op === 'remove') {
      if (b.items?.length && !itemDe(op, b.items)) r.subir('retry', `no_esta_en_el_pedido: "${op.free_text ?? op.catalog_item_id ?? op.evidence}" no coincide con un solo producto del pedido (${b.items.map((i) => i.description).join(', ')}). Copia en free_text el nombre tal como está en borrador, o pregúntale al cliente cuál quita`);
      continue;
    }
    if (op.catalog_item_id) {
      const it = ctx.catalogo.get(op.catalog_item_id);
      if (!it) {
        r.subir('retry', `ai_guard:item_no_devuelto_por_herramienta: ${op.catalog_item_id} no salió en ninguna búsqueda. catalog_item_id solo puede ser un id de resultados_herramientas; si el negocio no está registrado, usa free_text con category "mandados"`);
        continue;
      }
      if (merchant && it.merchant_id !== merchant) r.subir('retry', 'ai_guard:item_de_otro_comercio: ese producto es de otro negocio. Usa uno del comercio del pedido, o pregúntale al cliente de cuál lo quiere');
      if (!it.is_available) r.subir('retry', 'item_no_disponible: ese producto no está disponible ahora. No lo anotes: dilo y ofrece otro que sí haya');
      if (it.requires_prescription) r.subir('escalate', 'requiere_receta');
      const dias = (ctx.ahora - new Date(it.last_verified_at)) / 864e5;
      if (dias > ctx.precioViejoDias) r.motivos.push('precio_referencial:' + op.catalog_item_id);
    } else if (op.free_text) {
      // Comercio registrado con menú en foto: se puede pedir lo que el menú dice (sin precio: se sabe en caja)
      if (!permiteTextoLibre && ctx.menuTexto) {
        if (enMenu(op.free_text, ctx.menuTexto)) op._menu = true;
        else r.subir('retry', `no_esta_en_el_menu: "${op.free_text}" no aparece en el menú de ese comercio; dilo y ofrece algo que sí esté`);
      } else if (!permiteTextoLibre) r.subir('retry', `free_text_en_${categoria}: si el negocio no está registrado es un mandado (category "mandados", el negocio en pickup_text); si está registrado, usa ids de search_catalog`);
    } else if (op.op === 'add' || !itemDe(op, b.items ?? [])) r.subir('retry', `add_sin_item: "${op.evidence}" no dice de qué producto es. Pon catalog_item_id, o el producto en free_text; si no se sabe cuál, pregúntale al cliente`);
  }
  const nuevo = ops.some((o) => ['add', 'set_qty'].includes(o.op) && !o._repetida), hay = quedan.map((i) => i.description).join(', ');
  // Un mandado sí puede tener dos paradas, pero el repartidor tiene que saber las dos
  if (!ctx.merchantActual && !f0.merchant_id && f0.pickup_text && b.negocio && quedan.length && nuevo && !mismoLugar(f0.pickup_text, b.negocio))
    r.subir('retry', `dos_lugares: este mandado ya se compra en ${b.negocio} (${hay}). Si el cliente también quiere algo de otro lugar, pon los dos en pickup_text ("${b.negocio} y ${f0.pickup_text}") y di en free_text de cuál es lo nuevo; si se cambió de lugar, pon primero una operación "clear" con su cita y luego lo nuevo`);
  // Un pedido es de un solo comercio registrado: lo del otro ni se mezcla ni se pierde callado
  if (otroNegocio && b.negocio && quedan.length && ['build_order', 'modify_order', 'ready_for_summary'].includes(salida.intent)) {
    r.aparte = otro;
    r.subir('retry', `dos_negocios: el pedido en curso es de ${b.negocio} y ya tiene ${hay}. Si el cliente quiere las dos cosas, dile que lo de ${otro} va en un pedido aparte apenas confirme este, y no lo anotes ahora (sin cart_ops, merchant_id ni pickup_text; la referencia, el pago y lo demás que dijo sí se anotan). Si lo que quiere es que sea de ${otro}, pon primero una operación "clear" con su cita y luego otra vez todo lo que quiere`);
  }

  for (const mm of salida.order_fields?.money_mentions ?? []) {
    const origen = origenMonto(mm.evidence, ctx);
    if (!origen) { r.subir('retry', `ai_guard:monto_inventado: el cliente no dijo "${mm.evidence}" en este mensaje. Copia el monto tal cual lo escribió, o quítalo de money_mentions`); continue; }
    if (origen === 'antes') {
      // Monto de un mensaje anterior: es real. Si es de este pedido y no quedó anotado, sirve; si no, no cambia nada
      mm._repetida = true; r.motivos.push('monto_repetido_ignorado');
      const x = parsearMonto(mm.evidence);
      if (x && !x.ambiguous.some((a) => a !== 'moneda_no_dicha') && (ctx.textosTema ?? []).some((t) => anclada(mm.evidence, t) || mismoMonto(mm.evidence, t)))
        r.montos.push({ kind: mm.kind, ...x, currency: x.currency === 'unspecified' ? 'DOP' : x.currency, ambiguous: [], repetido: true });
      continue;
    }
    const p = parsearMonto(mm.evidence);
    if (!p) { r.subir('confirm', 'monto_ilegible'); r.preguntas.push({ texto: `No entendí bien el monto "${mm.evidence}". ¿Me lo escribes en números?`, botones: [] }); continue; }
    // Sin moneda dicha = pesos (en RD es lo normal; el dólar solo si el cliente lo dice)
    if (p.currency === 'unspecified') {
      p.currency = 'DOP'; p.ambiguous = p.ambiguous.filter((x) => x !== 'moneda_no_dicha'); r.motivos.push('moneda_supuesta_dop');
    }
    r.montos.push({ kind: mm.kind, ...p });
    if (p.ambiguous.length) {
      r.subir('confirm', 'monto_ambiguo:' + p.ambiguous.join(','));
      r.preguntas.push({ texto: `Para confirmar: ¿${formatear(p.minor, p.currency)}?`, botones: ['Sí', 'No'] });
    }
  }
  if (salida.confidence < 0.6 && r.decision === 'apply') r.subir('confirm', 'confianza_baja');
  return fin(r);
}

// ---------------------------------------------------------------- repartidores
const CRITICOS = new Set(['status_off_shift', 'ticket_amount', 'paid_merchant', 'payment_collected', 'delivered', 'reject_offer']);

// ctx: { texto, origen: 'text'|'audio', pedido: {code, currency, total_minor, product_estimated_minor} | null,
//        tasa, toleranciaTicket (0.15), verificacion (salida de audio_verificacion) | null,
//        transcripcion (salida de audio_transcripcion) | null }
export function verificarTurnoRepartidor(salida, schema, ctx) {
  const r = resultado();
  const errores = validar(schema, salida);
  if (errores.length) { r.subir('retry', 'esquema: ' + errores.slice(0, 3).join('; ')); return fin(r); }
  if (salida.need_human) r.subir('escalate', 'ia_pide_humano:' + salida.need_human_reason);
  if (!anclada(salida.intent_evidence, ctx.texto)) r.subir('escalate', 'ai_guard:cita_inventada');

  const p = ctx.pedido;
  const digitos = (c) => String(c).replace(/\D/g, '');   // "el 1001" = "P-1001"
  if (salida.order_code && p && digitos(salida.order_code) !== digitos(p.code)) {
    r.subir('confirm', 'codigo_distinto_al_activo');
    r.preguntas.push({ texto: `Tienes activo el ${p.code}. ¿Hablas de ese?`, botones: ['Sí', 'No'] });
  }
  if (salida.intent === 'ambiguous_status' || (salida.intent.startsWith('status_') && salida.confidence < 0.9)) {
    r.subir('confirm', 'estado_dudoso');
    r.preguntas.push({ texto: '¿Cómo estás ahora?', botones: ['Disponible', 'Pausa', 'Terminé turno'] });
  }

  // Montos: se convierten aquí, no en la IA
  let neto = 0, hayCobro = false;
  for (const a of salida.amounts ?? []) {
    if (!anclada(a.evidence, ctx.texto)) { r.subir('escalate', 'ai_guard:monto_inventado:' + a.evidence); continue; }
    const m = parsearMonto(a.evidence);
    if (!m) { r.subir('confirm', 'monto_ilegible'); continue; }
    let currency = m.currency;
    if (currency === 'unspecified' || currency === 'mixed') {
      r.subir('confirm', 'moneda_no_dicha');
      r.preguntas.push({ texto: `¿${m.value} en pesos o en dólares?`, botones: ['Pesos (RD$)', 'Dólares (US$)'] });
      continue;
    }
    if (m.ambiguous.length) r.subir('confirm', 'monto_ambiguo:' + m.ambiguous.join(','));
    r.montos.push({ kind: a.kind, ...m });
    if (!p) continue;
    const eq = equivalente(m.minor, currency, p.currency, ctx.tasa);
    if (a.kind === 'collected') { neto += eq; hayCobro = true; }
    if (a.kind === 'change_given') neto -= eq;
    if (a.kind === 'ticket' && p.product_estimated_minor) {
      const desvio = Math.abs(m.minor - p.product_estimated_minor) / p.product_estimated_minor;
      if (desvio > (ctx.toleranciaTicket ?? 0.15)) {
        r.subir('confirm', 'ticket_fuera_de_rango');
        r.motivos.push('avisar_cliente_diferencia_ticket');
      }
    }
  }
  if (hayCobro && p) {
    // Tolerancia: 1 centavo por conversión de moneda
    if (Math.abs(neto - p.total_minor) > 1) {
      r.subir('confirm', 'cobro_no_coincide');
      r.preguntas.push({ texto: `El ${p.code} es ${formatear(p.total_minor, p.currency)}. Registré ${formatear(neto, p.currency)} neto. ¿Cobraste exacto?`,
        botones: ['Sí, cobré completo', 'No, hay diferencia'] });
    }
  }

  // Audio: lo crítico siempre se confirma; si la segunda escucha no coincide, además va a revisión
  if (ctx.origen === 'audio') {
    if (CRITICOS.has(salida.intent) || (salida.amounts ?? []).length) {
      r.subir('confirm', 'audio_critico_requiere_lectura');
      const resumen = r.montos.map((m) => formatear(m.minor, m.currency)).join(' + ');
      r.preguntas.push({ texto: `Entendí: ${traducirIntent(salida.intent)}${resumen ? ' · ' + resumen : ''}${p ? ' (' + p.code + ')' : ''}. ¿Correcto?`,
        botones: ['Sí', 'No'] });
    }
    const v = ctx.verificacion;
    if (v) {
      const montosV = v.amounts.map((x) => parsearMonto(x.spoken)?.minor).filter((x) => x != null).sort();
      const montosA = r.montos.map((m) => m.minor).sort();
      if (JSON.stringify(montosV) !== JSON.stringify(montosA)) { r.revision = true; r.motivos.push('doble_escucha:montos_distintos'); }
      const esperado = MAPA_COMANDO[salida.intent] ?? 'none';
      if (v.status_command !== esperado) { r.revision = true; r.motivos.push('doble_escucha:comando_distinto'); }
      if (!v.heard_clearly) { r.revision = true; r.motivos.push('doble_escucha:no_claro'); }
    }
    if (ctx.transcripcion?.audio_quality === 'unintelligible') r.subir('escalate', 'audio_ininteligible');
  }

  if (CRITICOS.has(salida.intent) && salida.confidence < 0.8) r.subir('confirm', 'critico_con_confianza_baja');
  if (salida.intent === 'status_off_shift') {   // dispara la liquidación: siempre con botones
    r.subir('confirm', 'salida_de_turno_siempre_se_confirma');
    r.preguntas.push({ texto: '¿Cierras tu turno ahora? Te mando tu liquidación.', botones: ['Sí, cierro', 'No, sigo'] });
  }
  return fin(r);
}

const MAPA_COMANDO = {
  status_available: 'available', status_pause: 'pause', status_off_shift: 'off_shift',
  picked_up: 'picked_up', delivered: 'delivered', payment_collected: 'collected',
};
const traducirIntent = (i) => ({
  status_available: 'quedas disponible', status_pause: 'te pones en pausa', status_off_shift: 'terminas tu turno',
  ticket_amount: 'el ticket fue', paid_merchant: 'le pagaste al comercio', payment_collected: 'cobraste',
  delivered: 'entregaste', picked_up: 'retiraste el pedido', reject_offer: 'no tomas el pedido',
}[i] ?? i);

// ---------------------------------------------------------------- auditoría
// Quita observaciones con referencias o cifras que no estén en los datos de entrada.
export function verificarAuditoria(salida, schema, entrada) {
  const errores = validar(schema, salida);
  if (errores.length) return { decision: 'retry', motivos: errores, observations: [], descartadas: [] };
  const crudo = JSON.stringify(entrada);
  const numerosEntrada = new Set((crudo.match(/-?\d+(?:\.\d+)?/g) || []).flatMap((n) => [Math.abs(Number(n)), Math.abs(Number(n)) / 100]));
  const observations = [], descartadas = [];
  for (const o of salida.observations) {
    const refsMalas = o.refs.filter((ref) => !crudo.includes(ref));
    const numeros = (o.summary.replace(/(\d),(\d{3})/g, '$1$2').match(/\d+(?:\.\d+)?/g) || []).map(Number)
      .filter((n) => !o.refs.some((ref) => ref.includes(String(n))));   // el 1001 de "P-1001" no es una cifra
    const cifrasMalas = numeros.filter((n) => !numerosEntrada.has(n));
    if (refsMalas.length || cifrasMalas.length) descartadas.push({ ...o, refsMalas, cifrasMalas });
    else observations.push(o);
  }
  return { decision: 'apply', motivos: descartadas.length ? ['observaciones_descartadas:' + descartadas.length] : [],
           observations, descartadas, data_gaps: salida.data_gaps };
}
