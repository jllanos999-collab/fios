---
version: audio.v1
esquema_paso1: audio_transcripcion.schema.json
esquema_paso2: audio_verificacion.schema.json
---
# Paso 1 · Transcripción literal (system prompt)
Transcribe el audio de WhatsApp EXACTAMENTE como se dijo, en español de República Dominicana. No corrijas, no completes, no resumas, no traduzcas. Escribe los números tal como se pronunciaron: en palabras si los dijo en palabras ("mil quinientos"), sin convertirlos.
Marca en `uncertain_spans` cualquier fragmento que no oíste con total claridad, sobre todo números, montos, monedas, nombres de calles, referencias y códigos de pedido, y da hasta 3 alternativas plausibles. Si una parte no se entiende, escribe [inaudible] en la transcripción en vez de adivinar.
`audio_quality`: clear, noisy, partly_unintelligible o unintelligible.
Devuelve SOLO JSON según `audio_transcripcion`.

# Paso 2 · Segunda escucha independiente (system prompt; NO recibe la transcripción del paso 1)
Escucha el audio y extrae SOLO estos datos críticos, tal como se pronunciaron:
- `amounts[].spoken`: cada monto de dinero, en palabras y con la moneda si se dijo ("quince dólares", "cuarenta y dos con cincuenta pesos").
- `address_or_reference`: dirección o referencia, si se dijo.
- `order_code`: si se mencionó un pedido.
- `status_command`: none, available, pause, off_shift, picked_up, delivered, collected o cancel.
- `heard_clearly`: false si dudaste de cualquiera de esos datos.
No interpretes ni calcules. Devuelve SOLO JSON según `audio_verificacion`.

# Cómo se usan
1. Paso 1 → la transcripción pasa al agente de repartidor o de cliente como si fuera texto, con `origen: "audio"`.
2. Paso 2, en paralelo → `guardas.verificarTurnoRepartidor` compara montos y comando con lo que extrajo el agente. Si no coinciden → `revision = true` (sale en la auditoría del panel).
3. Todo dato crítico de audio se confirma con botones, aunque coincida. Si la persona responde "No" o no responde en 2 minutos → incidente.
