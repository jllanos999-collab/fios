// Evalúa los prompts contra Gemini REAL (con cascada de modelos) y pasa cada salida por las guardas.
// Uso:  GEMINI_API_KEY=... node eval/correr.mjs [id_caso]
// Opcional: GEMINI_MODEL=id  → se prueba primero ese modelo y luego la cascada normal.
import { normalizarMenu } from '../lib/menu.js';
import { readFileSync, appendFileSync } from 'node:fs';
import { acomodar, paraModelo, validar } from '../lib/esquema.js';
import { buscarEnWeb, generarJSON, resolverModelos, MODELOS_GRATIS } from '../lib/gemini.js';
import { SYS_LUGARES, horaLocal } from '../../servidor/src/lugares.js';
import { descuidos, escalaSinRazon, verificarTurnoCliente, verificarTurnoRepartidor } from '../lib/guardas.js';

const aqui = (p) => new URL('../' + p, import.meta.url);
const prompt = (f) => readFileSync(aqui('prompts/' + f), 'utf8').replace(/^---[\s\S]*?---\s*/, '');
const esquema = (f) => JSON.parse(readFileSync(aqui('esquemas/' + f), 'utf8'));
const KEY = process.env.GEMINI_API_KEY;
if (!KEY) { console.error('Falta GEMINI_API_KEY'); process.exit(2); }

const D = JSON.parse(readFileSync(aqui('eval/casos.json'), 'utf8'));
const AG = {
  cliente: { sys: prompt('cliente.md'), schema: esquema('turno_cliente.schema.json') },
  repartidor: { sys: prompt('repartidor.md'), schema: esquema('turno_repartidor.schema.json') },
};

let modelos = await resolverModelos(KEY);
if (process.env.GEMINI_MODEL) modelos = [{ label: process.env.GEMINI_MODEL, id: process.env.GEMINI_MODEL }, ...modelos];
console.log('Cascada:', modelos.map((m) => `${m.label} (${m.id})`).join(' → '));

// ¿Acepta Gemini cada formato? Si rechaza uno (400) la IA contesta sin guía y todo empeora: se ve aquí, antes de gastar el cupo en los casos
let rechazados = 0;
if (!process.argv[2]) for (const f of ['turno_cliente', 'turno_repartidor', 'menu_foto', 'audio_transcripcion']) {
  const r = await generarJSON({ key: KEY, sys: 'Devuelve un ejemplo corto.', user: '{}', schema: paraModelo(esquema(f + '.schema.json')), modelos: modelos.slice(0, 1), rondas: 1 });
  const no = r.intentos.find((i) => i.error === 'http_400' && i.conEsquema);
  console.log(`Formato ${f}: ${no ? '❌ RECHAZADO · ' + no.detalle : r.conEsquema ? 'aceptado' : 'sin respuesta · ' + r.intentos.map((i) => i.error).join(', ')}`);
  if (no) { rechazados++; if (f === 'turno_cliente') process.exit(1); }
}

const corta = (t, n = 90) => String(t ?? '').replace(/\|/g, '/').replace(/\s+/g, ' ').slice(0, n);
const filtro = process.argv[2];
let ok = 0, total = 0;
const filas = [], usoModelos = {};
for (const c of D.casos.filter((c) => !filtro || c.id === filtro)) {
  total++;
  const ag = AG[c.agente];
  const ctxModelo = c.agente === 'cliente'
    ? { ...D.contexto_cliente, ...(c.contexto ?? {}), mensajes: [{ autor: 'cliente', texto: c.mensaje }], ...(c.resultados ? { resultados_herramientas: c.resultados } : {}) }
    : { repartidor: { nombre: 'Ana', estado: 'busy' }, pedido_activo: { code: 'P-1001', comercio: 'Pollos Don Beto', estado: 'picked_up', moneda: 'DOP' },
        oferta_pendiente: null, mensaje: c.mensaje, origen: 'text' };
  let res = await generarJSON({ key: KEY, sys: ag.sys, user: JSON.stringify(ctxModelo), schema: paraModelo(ag.schema), modelos });
  const saltos = res.intentos.filter((i) => i.error).map((i) => `${i.modelo}:${i.error}`).join(', ');
  if (res.error) {
    console.log(`✗ ${c.id}  ${res.error}  [${saltos}]`);
    filas.push(`| ❌ | ${c.id} | ${corta(c.mensaje)} | — | ${res.error} | ${corta(saltos, 160)} |`);
    continue;
  }
  usoModelos[res.label] = (usoModelos[res.label] ?? 0) + 1;
  res.salida = acomodar(ag.schema, res.salida);
  let original = structuredClone(res.salida);   // las guardas la retocan
  const verificarC = (salida) => c.agente === 'cliente'
    ? verificarTurnoCliente(salida, ag.schema, { texto: c.mensaje, menuTexto: c.menuTexto, ahora: new Date(), precioViejoDias: 7, categoria: c.sin_comercio ? null : 'comida', buscoCatalogo: !!c.resultados,
        merchantActual: c.sin_comercio ? null : 'm1', catalogo: new Map(Object.entries(D.catalogo)), comercios: new Map(Object.entries(D.comercios)) })
    : verificarTurnoRepartidor(salida, ag.schema, { texto: c.mensaje, origen: 'text', pedido: D.pedido_activo, tasa: D.tasa_usd_to_dop });
  let v = verificarC(res.salida);
  // Igual que el servidor: lo que no pasa la revisión se le devuelve con el motivo (dos veces como mucho)
  for (let i = 2; i <= 3; i++) {
    const esC = c.agente === 'cliente', b = ctxModelo.borrador, olvidos = esC && i === 2 ? descuidos(res.salida, c.mensaje, { vacio: !b?.items?.length, sinProducto: v.motivos.includes('no_es_un_producto'),
      tiene: { referencia: b?.referencia, pago: b?.pago?.method, pin: b?.tiene_pin } }) : [];
    const aviso = olvidos.length ? olvidos.map((x) => x[1]).join('\nAdemás: ')
      : esC && i === 2 && escalaSinRazon(res.salida, c.mensaje) ? 'Eso no es motivo para pasar el chat a una persona: resuélvelo tú. Anota lo que sí entendiste y pregúntale al cliente solo lo que falta'
      : v.decision === 'retry' ? 'Tu salida anterior (tu_salida_anterior) fue rechazada: ' + v.errores.map((x) => x.replace(/^ai_guard:/, '')).join('; ') + '. Corrige eso y conserva lo demás.' : null;
    if (!aviso) break;
    const otra = await generarJSON({ key: KEY, sys: ag.sys, schema: paraModelo(ag.schema), modelos,
      user: JSON.stringify({ ...ctxModelo, nota_sistema: aviso, ...(v.decision === 'retry' || olvidos.length ? { tu_salida_anterior: original } : {}) }) });
    if (otra.error) break;
    console.log(`  ${c.id}: intento ${i} porque ${aviso.slice(0, 220)}`);
    res = { ...otra, salida: acomodar(ag.schema, otra.salida), intentos: [...res.intentos, ...otra.intentos] }; original = structuredClone(res.salida); v = verificarC(res.salida); v.motivos.unshift(`(intento ${i})`);
  }
  const e = c.espera, fallas = [];
  if (e.decision && !e.decision.includes(v.decision)) fallas.push(`decisión ${v.decision} ∉ ${e.decision}`);
  if (e.action && !e.action.includes(res.salida.action) && !(e.o_motivo && v.motivos.some((x) => x.startsWith(e.o_motivo)))) fallas.push(`action ${res.salida.action} ∉ ${e.action}`);
  if (e.show_items && !(res.salida.show_items ?? []).length) fallas.push('no puso show_items');
  if (e.show_photos && String(res.salida.show_photos ?? '') !== String(e.show_photos)) fallas.push(`show_photos=${res.salida.show_photos ?? '(vacío)'} (esperaba ${e.show_photos})`);
  if (e.show_menu && res.salida.show_menu !== e.show_menu) fallas.push(`show_menu=${res.salida.show_menu ?? '(vacío)'} (esperaba ${e.show_menu})`);
  if (e.cart_min && (res.salida.cart_ops ?? []).length < e.cart_min) fallas.push(`cart_ops ${(res.salida.cart_ops ?? []).length} < ${e.cart_min}`);
  if (e.cart_max !== undefined && (res.salida.cart_ops ?? []).length > e.cart_max) fallas.push(`cart_ops ${(res.salida.cart_ops ?? []).length} > ${e.cart_max}`);
  if (e.item && !new RegExp(e.item, 'i').test(JSON.stringify(res.salida.cart_ops ?? []).replace(/"evidence":"[^"]*"/g, ''))) fallas.push('cart_ops=' + JSON.stringify(res.salida.cart_ops ?? []));
  if (e.qty && Number(res.salida.cart_ops?.[0]?.qty ?? 1) !== e.qty) fallas.push(`qty=${res.salida.cart_ops?.[0]?.qty} (esperaba ${e.qty})`);
  for (const m of e.montos ?? []) if (!v.montos.some((x) => x.minor === m)) fallas.push(`sin monto ${m / 100}: ${JSON.stringify(res.salida.order_fields?.money_mentions ?? [])}`);
  if (e.sin_fotos && (res.salida.show_photos ?? []).length) fallas.push('puso show_photos y no hay foto');
  if (e.area !== undefined && String(res.salida.area ?? '') !== e.area) fallas.push(`area=${res.salida.area ?? '(vacío)'} (esperaba ${e.area})`);
  if (e.show_rate && !res.salida.show_rate) fallas.push('no puso show_rate');
  if (e.herramienta && !(res.salida.tool_requests ?? []).some((x) => x.tool === e.herramienta) && !(e.o_motivo && v.motivos.some((x) => x.startsWith(e.o_motivo))))
    fallas.push(`no pidió ${e.herramienta}`);
  if (e.reply_incluye && !new RegExp(e.reply_incluye, 'i').test(res.salida.reply ?? '')) fallas.push(`reply sin /${e.reply_incluye}/`);
  if (e.reply_no_incluye && new RegExp(e.reply_no_incluye, 'i').test(res.salida.reply ?? '')) fallas.push(`reply con /${e.reply_no_incluye}/`);
  if (e.intent && !e.intent.includes(res.salida.intent)) fallas.push(`intent ${res.salida.intent} ∉ ${e.intent}`);
  for (const [k, val] of Object.entries(e.campo ?? {})) {
    const got = String(res.salida.order_fields?.[k] ?? '');
    if (!got.toLowerCase().includes(String(val).toLowerCase())) fallas.push(`${k}=${got || '(vacío)'} (esperaba ${val})`);
  }
  for (const m of e.sin_motivos ?? []) if (v.motivos.some((x) => x.startsWith(m))) fallas.push(`no debía: ${m}`);
  for (const m of e.con_motivos ?? []) if (!v.motivos.some((x) => x.startsWith(m))) fallas.push(`faltó: ${m}`);
  if (!fallas.length) ok++;
  const detalle = (fallas.join('; ') || v.motivos.join(', ')) + (saltos ? ` · saltos: ${saltos}` : '');
  filas.push(`| ${fallas.length ? '❌' : '✅'} | ${c.id} | ${corta(c.mensaje)} | ${res.salida.intent} → **${v.decision}** | ${corta(res.salida.reply, 120)} | ${res.label}${res.conEsquema ? '' : ' (sin esquema nativo)'} · ${corta(detalle, 160)} |`);
  console.log(`${fallas.length ? '✗' : '✓'} ${c.id}  [${res.label}] ${res.salida.intent} → ${v.decision}  ${v.motivos.join(' | ')}` +
    `${saltos ? '\n    saltos: ' + saltos : ''}\n    reply: ${res.salida.reply}${fallas.length ? '\n    FALLAS: ' + fallas.join('; ') : ''}`);
}
// Fotos del catálogo: la IA mira imágenes de verdad (dibujos en eval/fotos)
for (const c of (D.fotos ?? []).filter((c) => !filtro || c.id === filtro)) {
  total++;
  const r = await generarJSON({ key: KEY, sys: prompt('foto.md'), schema: paraModelo(esquema('foto_catalogo.schema.json')), modelos,
    user: JSON.stringify({ producto: c.producto, descripcion: '', comercio: 'Prueba' }),
    adjuntos: [{ mime: 'image/jpeg', base64: readFileSync(aqui('eval/fotos/' + c.archivo)).toString('base64') }] });
  const fallas = r.error ? [r.error] : [...validar(esquema('foto_catalogo.schema.json'), r.salida),
    ...Object.entries(c.espera).filter(([k, x]) => !x.includes(r.salida[k])).map(([k, x]) => `${k}=${r.salida[k]} ∉ ${x}`)];
  if (!fallas.length) ok++;
  const vio = r.error ? '—' : `${r.salida.matches} · precio ${r.salida.shows_price} · ${r.salida.quality} · ${r.salida.description}`;
  filas.push(`| ${fallas.length ? '❌' : '✅'} | ${c.id} | 📷 ${c.archivo} como "${c.producto}" | — | ${corta(vio, 200)} | ${r.label ?? ''} · ${corta(fallas.join('; '), 160)} |`);
  console.log(`${fallas.length ? '✗' : '✓'} ${c.id}  [${r.label ?? '-'}] ${c.archivo} como "${c.producto}"\n    ${vio}${fallas.length ? '\n    FALLAS: ' + fallas.join('; ') : ''}`);
}
// Menús en foto: lee los productos y nunca copia precios
for (const c of (D.menus ?? []).filter((c) => !filtro || c.id === filtro)) {
  total++;
  const sch = esquema('menu_foto.schema.json');
  const r = await generarJSON({ key: KEY, sys: prompt('menu.md'), schema: paraModelo(sch), modelos, user: JSON.stringify({ comercio: c.comercio }),
    adjuntos: [{ mime: 'image/jpeg', base64: readFileSync(aqui('eval/fotos/' + c.archivo)).toString('base64') }] });
  normalizarMenu(r.salida);
  const leido = JSON.stringify(r.salida?.items ?? []);
  const fallas = r.error ? [r.error] : [...validar(sch, r.salida), ...c.incluye.filter((x) => !leido.toLowerCase().includes(x.toLowerCase())).map((x) => 'no leyó ' + x)];
  if (!r.error) {
    const listo = r.salida.is_menu && r.salida.items.length > 0 && r.salida.quality === 'good' && !r.salida.other_business && !r.salida.inappropriate;
    if (listo !== c.listo) fallas.push(`listo=${listo}`);
    if (/RD\$|\d{3}/.test(leido)) fallas.push('copió precios');
  }
  if (!fallas.length) ok++;
  filas.push(`| ${fallas.length ? '❌' : '✅'} | ${c.id} | 📋 ${c.archivo} | — | ${corta(leido, 200)} | ${r.label ?? ''} · ${corta(fallas.join('; '), 160)} |`);
  console.log(`${fallas.length ? '✗' : '✓'} ${c.id}  [${r.label ?? '-'}] ${r.salida?.title}: ${leido.slice(0, 600)}${fallas.length ? '\n    FALLAS: ' + fallas.join('; ') : ''}`);
}
// Búsqueda en internet real (informativa, no cuenta como caso): un negocio que no está en la base
let web = '';
if (!filtro || filtro === 'web') {
  const r = await buscarEnWeb({ key: KEY, sys: SYS_LUGARES, modelos,
    user: `Negocio: Little Caesars\nZona: Higüey, La Altagracia, República Dominicana\nHora local ahora: ${horaLocal(new Date().toISOString())}` });
  web = r.error ? `falló: ${r.error} ${JSON.stringify(r.intentos)}` : `${r.modelo} · buscó en Google: ${r.buscado ? 'sí' : 'no'} · ${JSON.stringify(r.salida)}`;
  console.log('\nBúsqueda en internet (Little Caesars, Higüey):', web);
}
const uso = Object.entries(usoModelos).map(([k, n]) => `${k}: ${n}`).join(' · ');
console.log(`\n${ok}/${total} casos OK · respondieron: ${uso}`);
if (process.env.GITHUB_STEP_SUMMARY) {
  appendFileSync(process.env.GITHUB_STEP_SUMMARY, `## Evaluación IA con Gemini: ${ok}/${total} casos OK\n` +
    `Cascada: ${MODELOS_GRATIS.map((m) => m.label).join(' → ')}\n\nRespondieron: ${uso || 'ninguno'}\n\n` +
    '| | Caso | Mensaje | Resultado | Respuesta de la IA | Modelo · detalle |\n|---|---|---|---|---|---|\n' + filas.join('\n') + '\n' +
    (web ? `\n### Búsqueda en internet (Little Caesars, Higüey)\n\n\`\`\`\n${web.slice(0, 1500)}\n\`\`\`\n` : ''));
}
process.exit(ok === total && !rechazados ? 0 : 1);
