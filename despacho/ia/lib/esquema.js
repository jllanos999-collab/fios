// Validador mínimo del subconjunto de JSON Schema que usan nuestros esquemas
// (type, enum, required, properties, additionalProperties:false, items, min/max, maxLength, maxItems).
// Sin dependencias para que corra igual en el Worker de Cloudflare y en Node.

const tipoDe = (v) => (v === null ? 'null' : Array.isArray(v) ? 'array' : typeof v);

export function validar(schema, valor, ruta = '$') {
  const errores = [];
  const t = tipoDe(valor);
  const esperado = schema.type;
  if (esperado) {
    const ok = esperado === 'number' ? t === 'number' && Number.isFinite(valor)
      : esperado === 'integer' ? Number.isInteger(valor) : t === esperado;
    if (!ok) return [`${ruta}: se esperaba ${esperado}, llegó ${t}`];
  }
  if (schema.enum && !schema.enum.includes(valor)) errores.push(`${ruta}: "${valor}" no está en ${JSON.stringify(schema.enum)}`);
  if (t === 'string' && schema.maxLength != null && valor.length > schema.maxLength) errores.push(`${ruta}: texto de más de ${schema.maxLength}`);
  if (t === 'number') {
    if (schema.minimum != null && valor < schema.minimum) errores.push(`${ruta}: menor que ${schema.minimum}`);
    if (schema.maximum != null && valor > schema.maximum) errores.push(`${ruta}: mayor que ${schema.maximum}`);
  }
  if (t === 'array') {
    if (schema.maxItems != null && valor.length > schema.maxItems) errores.push(`${ruta}: más de ${schema.maxItems} elementos`);
    if (schema.minItems != null && valor.length < schema.minItems) errores.push(`${ruta}: menos de ${schema.minItems} elementos`);
    if (schema.items) valor.forEach((v, i) => errores.push(...validar(schema.items, v, `${ruta}[${i}]`)));
  }
  if (t === 'object') {
    for (const r of schema.required || []) if (!(r in valor)) errores.push(`${ruta}.${r}: falta`);
    const props = schema.properties || {};
    for (const [k, v] of Object.entries(valor)) {
      if (props[k]) errores.push(...validar(props[k], v, `${ruta}.${k}`));
      else if (schema.additionalProperties === false) errores.push(`${ruta}.${k}: campo no permitido`);
    }
  }
  return errores;
}

// Tolera ```json ... ``` o texto alrededor (algunos modelos lo agregan pese a la instrucción)
export function extraerJSON(texto) {
  try { return JSON.parse(texto); } catch { /* sigue */ }
  const a = texto.indexOf('{'), b = texto.lastIndexOf('}');
  if (a < 0 || b < a) return null;
  try { return JSON.parse(texto.slice(a, b + 1)); } catch { return null; }
}

// Lo que se le manda a la IA como formato de respuesta: sin "$id"/"title" ni topes de lista altos. Con "maxItems: 40" en cart_ops Gemini
// rechaza el esquema ENTERO (400) y contesta sin guía, que es mucho peor; ese tope lo sigue revisando validar()
const TOPE_LISTA = 10;
export function paraModelo(schema) {
  if (Array.isArray(schema)) return schema.map(paraModelo);
  if (schema && typeof schema === 'object') {
    const o = {};
    for (const [k, v] of Object.entries(schema)) {
      if (['$id', 'title'].includes(k) || (k === 'maxItems' && v > TOPE_LISTA)) continue;
      // Dentro de "properties" las claves son campos nuestros (el menú en foto tiene uno que se llama "title")
      o[k] = k === 'properties' ? Object.fromEntries(Object.entries(v).map(([campo, x]) => [campo, paraModelo(x)])) : paraModelo(v);
    }
    // Obligado a decidir qué anota ([] si nada): siendo opcional, a veces contestaba bien y olvidaba el producto
    if (o.properties?.cart_ops && o.required && !o.required.includes('cart_ops')) o.required = [...o.required, 'cart_ops'];
    return o;
  }
  return schema;
}

// Para los modelos que no aceptan el esquema (Gemma nunca; los demás, si lo rechazan): el formato va escrito en las instrucciones.
// Sin esto inventan nombres de campos y valores ("efectivo" en vez de "cash")
export const formatoEnTexto = (schema) => (!schema?.properties ? '' : '\n\n# Formato de la respuesta\nResponde SOLO con un objeto JSON, sin texto antes ni después, que cumpla este JSON Schema: ' +
  'pon todo lo que está en "required"; donde hay "enum", usa exactamente uno de esos valores; lo que no aplique, no lo pongas.\n' + JSON.stringify(schema));

// La IA a veces entiende bien y deja el trámite en blanco (null, sin need_human, sin confidence): se completa aquí en vez de rechazar
// la respuesta entera. Lo que cambia el sentido (qué pidió, de dónde, cuánto) sigue pasando por validar()
const sinNulos = (x) => (Array.isArray(x) ? x.filter((v) => v != null).map(sinNulos)
  : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).filter(([, v]) => v != null).map(([k, v]) => [k, sinNulos(v)])) : x);
export function acomodar(schema, salida) {
  const o = sinNulos(salida), p = schema?.properties ?? {};
  if (!o || typeof o !== 'object' || Array.isArray(o)) return o;
  if (p.need_human && typeof o.need_human !== 'boolean') o.need_human = !!o.need_human_reason && o.need_human_reason !== 'none';
  if (p.need_human_reason) o.need_human_reason ??= o.need_human ? 'other' : 'none';
  if (p.confidence) o.confidence ??= 0.7;   // ni segura ni dudosa: lo crítico igual se confirma con botones
  return o;
}
