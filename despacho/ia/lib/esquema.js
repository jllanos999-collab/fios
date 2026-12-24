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

// Quita "description" y "$id"/"title" para mandarlo a Gemini como responseJsonSchema compacto
export function paraModelo(schema) {
  if (Array.isArray(schema)) return schema.map(paraModelo);
  if (schema && typeof schema === 'object') {
    const o = {};
    for (const [k, v] of Object.entries(schema)) if (!['$id', 'title'].includes(k)) o[k] = paraModelo(v);
    // Obligado a decidir qué anota ([] si nada): siendo opcional, a veces contestaba bien y olvidaba el producto
    if (o.properties?.cart_ops && o.required && !o.required.includes('cart_ops')) o.required = [...o.required, 'cart_ops'];
    return o;
  }
  return schema;
}
