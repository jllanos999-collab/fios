// Canal WhatsApp Cloud API (Meta). Misma interfaz que el canal de pruebas (dev/canal-prueba.mjs): enviar(wa_id, salida).
// Además: verificación de firma del webhook, traducción del webhook a mensajes internos y descarga de audios.
const GRAPH = 'https://graph.facebook.com/v21.0';
const corta = (s, n) => (String(s).length > n ? String(s).slice(0, n - 1) + '…' : String(s));

export function crearCanalWhatsApp({ token, phoneId, fetchImpl = fetch }) {
  async function post(cuerpo) {
    const r = await fetchImpl(`${GRAPH}/${phoneId}/messages`, { method: 'POST', signal: AbortSignal.timeout(15000),
      headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
      body: JSON.stringify({ messaging_product: 'whatsapp', ...cuerpo }) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error('WA_SEND_FAILED: ' + (j.error?.message ?? r.status));
    return j.messages?.[0]?.id ?? null;
  }
  return {
    nombre: 'whatsapp',
    async enviar(wa_id, salida) {
      if (salida.ubicacion) {
        const u = salida.ubicacion;
        return post({ to: wa_id, type: 'location', location: { latitude: u.lat, longitude: u.lng, name: u.nombre ?? '' } });
      }
      if (salida.imagen) return post({ to: wa_id, type: 'image', image: { link: salida.imagen.url, caption: corta(salida.texto ?? '', 1024) } });
      const b = salida.botones ?? [], simple = () => post({ to: wa_id, type: 'text', text: { body: corta(salida.texto ?? '', 4096), preview_url: false } });
      let texto = salida.texto ?? '';
      // Con botones solo caben 1024 letras: lo largo (el resumen de una lista del súper) va completo en su propio mensaje y los botones debajo
      if (b.length && texto.length > 1024) { await simple(); texto = `👆 ${texto.match(/P-\d+/)?.[0] ?? 'Revísalo'}: elige una opción`; }
      if (b.length && b.length <= 3) {
        return post({ to: wa_id, type: 'interactive', interactive: { type: 'button', body: { text: texto },
          action: { buttons: b.map((x) => ({ type: 'reply', reply: { id: x.id, title: corta(x.titulo, 20) } })) } } });
      }
      if (b.length > 3) {
        return post({ to: wa_id, type: 'interactive', interactive: { type: 'list', body: { text: texto },
          action: { button: 'Opciones', sections: [{ title: 'Elige', rows: b.slice(0, 10).map((x) => ({ id: x.id, title: corta(x.titulo, 24) })) }] } } });
      }
      return simple();
    },
    // Plantilla aprobada (sirve fuera de la ventana de 24 h). payloads = ids de los botones de respuesta rápida, en orden.
    async enviarPlantilla(wa_id, { nombre, idioma = 'es', variables = [], payloads = [] }) {
      const components = [];
      if (variables.length) components.push({ type: 'body', parameters: variables.map((v) => ({ type: 'text', text: variablePlantilla(v) })) });
      payloads.forEach((p, i) => components.push({ type: 'button', sub_type: 'quick_reply', index: String(i), parameters: [{ type: 'payload', payload: p }] }));
      return post({ to: wa_id, type: 'template', template: { name: nombre, language: { code: idioma }, components } });
    },
    async descargarMedia(mediaId) {
      const h = { Authorization: 'Bearer ' + token };
      const meta = await (await fetchImpl(`${GRAPH}/${mediaId}`, { headers: h, signal: AbortSignal.timeout(10000) })).json();
      if (!meta.url) throw new Error('WA_MEDIA_URL');
      if (Number(meta.file_size) > 8 * 1024 * 1024) throw new Error('WA_MEDIA_TOO_BIG');
      const bin = await (await fetchImpl(meta.url, { headers: h, signal: AbortSignal.timeout(20000) })).arrayBuffer();
      return { mime: meta.mime_type, base64: aBase64(bin) };
    },
  };
}

// Meta no acepta saltos de línea, tabs ni más de 4 espacios seguidos en una variable, ni variables vacías
export const variablePlantilla = (v) => corta(String(v ?? '').replace(/[\n\t\r]+/g, ' ').replace(/ {2,}/g, ' ').trim() || '—', 200);

function aBase64(buf) {
  const bytes = new Uint8Array(buf);
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

// X-Hub-Signature-256: sha256=HMAC(app_secret, cuerpo crudo)
export async function firmaValida(cuerpoCrudo, cabecera, appSecret) {
  appSecret = appSecret?.trim();
  if (!cabecera?.startsWith('sha256=') || !appSecret) return false;
  const k = await crypto.subtle.importKey('raw', new TextEncoder().encode(appSecret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const mac = new Uint8Array(await crypto.subtle.sign('HMAC', k, new TextEncoder().encode(cuerpoCrudo)));
  const hex = [...mac].map((x) => x.toString(16).padStart(2, '0')).join('');
  const dada = cabecera.slice(7);
  if (dada.length !== hex.length) return false;
  let d = 0;
  for (let i = 0; i < hex.length; i++) d |= hex.charCodeAt(i) ^ dada.charCodeAt(i);
  return d === 0;
}

// Webhook de Meta → [{ m (mensaje interno), mediaId? }] y estados de entrega
export function leerWebhook(body) {
  const mensajes = [], estados = [];
  for (const e of body?.entry ?? []) for (const c of e.changes ?? []) {
    const v = c.value ?? {};
    const nombres = Object.fromEntries((v.contacts ?? []).map((x) => [x.wa_id, x.profile?.name]));
    for (const x of v.messages ?? []) {
      const m = { canal: 'whatsapp', id_externo: x.id, wa_id: x.from, nombre: nombres[x.from],
        enviado_at: x.timestamp ? new Date(Number(x.timestamp) * 1000).toISOString() : undefined };   // cuándo lo escribió la persona
      let mediaId = null;
      switch (x.type) {
        case 'text': Object.assign(m, { tipo: 'text', texto: x.text?.body ?? '' }); break;
        case 'interactive': {
          const r = x.interactive?.button_reply ?? x.interactive?.list_reply;
          Object.assign(m, { tipo: 'button', boton_id: r?.id, boton_titulo: r?.title });
          break;
        }
        case 'button': Object.assign(m, { tipo: 'button', boton_id: x.button?.payload, boton_titulo: x.button?.text }); break;
        case 'location': Object.assign(m, { tipo: 'location', lat: x.location?.latitude, lng: x.location?.longitude }); break;
        case 'audio': Object.assign(m, { tipo: 'audio' }); mediaId = x.audio?.id; break;
        case 'image': Object.assign(m, { tipo: 'image', texto: x.image?.caption }); mediaId = x.image?.id; break;
        default: Object.assign(m, { tipo: 'otro' });
      }
      mensajes.push({ m, mediaId });
    }
    for (const s of v.statuses ?? []) estados.push({ wamid: s.id, estado: s.status, wa_id: s.recipient_id });
  }
  return { mensajes, estados };
}
