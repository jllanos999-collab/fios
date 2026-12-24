// Guardas determinísticas que se aplican a TODA salida de la IA antes de tocar la base o
// escribirle a alguien. La IA propone; esto decide:
//   apply    → se ejecuta tal cual
//   confirm  → se le pregunta a la persona con botones (texto armado aquí, no por la IA)
//   retry    → la salida violó una regla de forma; se reintenta una vez con el error
//   escalate → humano + alarma
import { validar } from './esquema.js';
import { normalizar, parsearMonto, montoYMedio, preciosYMedio, HAY_MEDIDA, equivalente, formatear } from './numeros.js';

const limpio = (t) => normalizar(t).replace(/[^a-z0-9$ ]/g, ' ').replace(/\s+/g, ' ').trim();

// La cita debe estar en lo que la persona REALMENTE dijo (normalizado). Si no, la IA la inventó.
export const anclada = (evidencia, fuente) => {
  const e = limpio(evidencia);
  return e.length > 0 && limpio(fuente).includes(e);
};

// Montos en el texto de respuesta: la IA no debe dar precios; los pone el sistema.
const MONTO_EN_TEXTO = /(rd\s?\$|us\s?\$|\$)\s?\d|\d[\d.,]*\s?(pesos|dolares|d[oó]lares|usd|dop)\b/i;

const PRIORIDAD = { apply: 0, confirm: 1, retry: 2, escalate: 3 };
function resultado() {
  const r = { decision: 'apply', motivos: [], preguntas: [], montos: [], revision: false };
  r.subir = (d, motivo) => { if (PRIORIDAD[d] > PRIORIDAD[r.decision]) r.decision = d; r.motivos.push(motivo); };
  return r;
}
const fin = (r) => { delete r.subir; return r; };

// ---------------------------------------------------------------- clientes
// ctx: { texto, catalogo: Map(id → {merchant_id, is_available, requires_prescription, last_verified_at}),
//        comercios: Map(id → {is_active, category_id}), merchantActual, categoria, precioViejoDias, ahora }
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

// ¿La cita está en algún mensaje anterior del cliente? (ctx.textosPrevios: los últimos mensajes del cliente, sin el actual)
const enPrevios = (evidencia, ctx) => (ctx.textosPrevios ?? []).some((t) => anclada(evidencia, t));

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
const PIDE_ALGO = /(?<!\p{L})(quiero|dame|m[aá]nda(me|nos)|tr[aá]e(me|nos)|c[oó]mpra(me|nos)|b[uú]sca(me|nos)|necesito)\s+(un|una|uno|unos|unas|dos|tres|cuatro|cinco|medi[ao]|\d+)\s+\p{L}{3,}/iu;
// …o sigue adelante ("para mandártelo necesito tu ubicación") sin haber anotado nada
const SIGUE_PEDIDO = /para (mand|llev|ped|busc|tra)\p{L}+.{0,80}necesito|(?<!\p{L})(anotad[oa]|te (lo |la |los |las )?(mandamos|llevamos))|que te busco/iu;
const NO_SE_PUEDE = /cerrad|no (lo |la |los |las )?(hay|tienen?|tenemos|encontr|aparece|llega|podemos)|otra opci[oó]n/i;
export const yaLoDijo = (salida, texto) => salida?.action === 'reply' && ['build_order', 'greeting'].includes(salida.intent) && !salida.cart_ops?.length &&
  (PREGUNTA_QUE.test(salida.reply ?? '') || (SIGUE_PEDIDO.test(salida.reply ?? '') && !NO_SE_PUEDE.test(salida.reply))) && PIDE_ALGO.test(texto ?? '') && !/qu[ée] sucursal|de qu[ée] negocio/i.test(salida.reply);

export function verificarTurnoCliente(salida, schema, ctx) {
  const r = resultado();
  const errores = validar(schema, salida);
  if (errores.length) { r.subir('retry', 'esquema: ' + errores.slice(0, 3).join('; ')); return fin(r); }
  if (salida.need_human || salida.action === 'escalate') r.subir('escalate', 'ia_pide_humano:' + salida.need_human_reason);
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

  const merchant = salida.order_fields?.merchant_id ?? ctx.merchantActual;
  if (salida.order_fields?.merchant_id) {
    const m = ctx.comercios.get(salida.order_fields.merchant_id);
    if (!m) r.subir('escalate', 'ai_guard:comercio_no_visto_en_herramientas');
    else if (!m.is_active) r.subir('escalate', 'comercio_inactivo');
  }
  const categoria = salida.order_fields?.category ?? ctx.categoria;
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
    if (!anclada(op.evidence, ctx.texto)) {
      // Cita de un mensaje ANTERIOR del cliente: ya se aplicó en su turno; repetirla duplicaría el producto → se ignora
      if (enPrevios(op.evidence, ctx)) { op._repetida = true; r.motivos.push('op_repetida_ignorada'); continue; }
      r.subir('escalate', 'ai_guard:cita_inventada:' + op.evidence); continue;
    }
    if (op.op === 'clear') continue;
    if (op.catalog_item_id) {
      const it = ctx.catalogo.get(op.catalog_item_id);
      if (!it) { r.subir('escalate', 'ai_guard:item_no_devuelto_por_herramienta:' + op.catalog_item_id); continue; }
      if (merchant && it.merchant_id !== merchant) r.subir('escalate', 'ai_guard:item_de_otro_comercio');
      if (!it.is_available) r.subir('confirm', 'item_no_disponible');
      if (it.requires_prescription) r.subir('escalate', 'requiere_receta');
      const dias = (ctx.ahora - new Date(it.last_verified_at)) / 864e5;
      if (dias > ctx.precioViejoDias) r.motivos.push('precio_referencial:' + op.catalog_item_id);
    } else if (op.free_text) {
      // Comercio registrado con menú en foto: se puede pedir lo que el menú dice (sin precio: se sabe en caja)
      if (!permiteTextoLibre && ctx.menuTexto) {
        if (enMenu(op.free_text, ctx.menuTexto)) op._menu = true;
        else r.subir('retry', `no_esta_en_el_menu: "${op.free_text}" no aparece en el menú de ese comercio; dilo y ofrece algo que sí esté`);
      } else if (!permiteTextoLibre) r.subir('retry', `free_text_en_${categoria}: si el negocio no está registrado es un mandado (category "mandados", el negocio en pickup_text); si está registrado, usa ids de search_catalog`);
    } else if (op.op === 'add') r.subir('retry', 'add_sin_item');
  }

  for (const mm of salida.order_fields?.money_mentions ?? []) {
    if (!anclada(mm.evidence, ctx.texto)) {
      // Monto que el cliente dijo en un mensaje anterior: es real; volver a anotarlo no cambia nada → se ignora sin escalar
      if (enPrevios(mm.evidence, ctx)) { mm._repetida = true; r.motivos.push('monto_repetido_ignorado'); continue; }
      r.subir('escalate', 'ai_guard:monto_inventado:' + mm.evidence); continue;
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
