# 01 · Arquitectura end-to-end

**Contexto real (decidido):** República Dominicana · pesos (DOP) y dólares (USD) · ~30–50 pedidos/día · ~6 repartidores · comisión del 60% del delivery para el repartidor · catálogos cargados por el dueño desde el panel · WhatsApp Cloud API de Meta con **un solo número** al inicio.

## 1. Stack

| Pieza | Elección | Por qué |
|---|---|---|
| Canal | **WhatsApp Cloud API de Meta, directa** | Detrás del adaptador `Canal`: las pruebas automáticas usan otro que no sale a WhatsApp |
| Orquestación | **Cloudflare Worker + Durable Objects** | Ya lo usas en Fi.OS. Un objeto por conversación (orden y agrupación de ráfagas) y uno por pedido (temporizadores de ofertas). A este volumen no hacen falta colas |
| Base de datos | **Supabase Postgres** (proyecto nuevo) | Bloqueos reales para dinero y carreras, RLS, Realtime para el panel, Storage para audios y fotos de tickets |
| IA | **Gemini con salida JSON por esquema**, detrás del adaptador `LLM` | Ya tienes claves y la cascada de modelos en `worker.js` |
| Audio | **Gemini con audio, en doble escucha independiente** (ver §5) | Un solo proveedor para validar. Si en el piloto falla en montos o direcciones, el adaptador `STT` permite sumar un STT con confianza por palabra sin tocar nada más |
| Panel | **PWA** (como Fi.OS) en Cloudflare Pages + Supabase Auth con MFA | Instalable en el teléfono, con sonido y notificaciones |

**Costo esperado a este volumen:** los Durable Objects y Supabase deberían entrar en los planes gratuitos al principio. Hay que confirmar los límites vigentes al crear las cuentas. Antes de manejar dinero real, recomiendo **Supabase Pro (~25 USD/mes) por los respaldos con restauración puntual**. Gemini Flash cuesta centavos al día con ~1.500 mensajes.

> **Regla de oro:** la IA **interpreta y redacta**. No decide precios, montos, asignaciones ni estados, y **ni siquiera escribe montos como número**: cita lo que dijo la persona y un parser determinístico lo convierte (`ia/lib/numeros.js`). Lo que cambia estados o dinero pasa por funciones SQL con guardas, que rechazan lo prohibido aunque el código tenga un bug. Todo esto está probado en `db/tests/` e `ia/test/`.

## 2. Componentes

```mermaid
flowchart LR
  subgraph Canales[Adaptador Canal]
    WA[WhatsApp Cloud API]
  end
  WA --> IN[Worker /webhook/whatsapp<br/>firma, idempotencia, 200 rápido]
  IN --> CONV[DO ConversationActor<br/>uno por teléfono<br/>orden + ráfagas de 2,5 s]
  CONV --> ROLE{¿Quién escribe?}
  ROLE -->|está en riders| AR[Agente repartidor]
  ROLE -->|cualquier otro| AC[Agente cliente]
  CONV -->|audio| AUD[Doble escucha Gemini]
  AR & AC --> G[Guardas determinísticas<br/>apply / confirm / retry / escalate]
  G -->|apply| DB[(Supabase)]
  G -->|confirm| BTN[Pregunta con botones<br/>armada por el sistema]
  G -->|escalate| INC[Incidente + alarma]
  DB --> DISP[DO OrderDispatcher<br/>uno por pedido<br/>oleadas con alarm]
  DISP -->|fn_claim_offer| DB
  DB -- Realtime --> PANEL[Panel del dueño<br/>web y app]
  PANEL -- acciones --> API[Worker /admin<br/>JWT admin + auditoría] --> DB
```

### Un solo número: cómo se separan los roles
- Si el `wa_id` está registrado y activo en `riders`, el mensaje va al **agente de repartidor**. Si no, al **de cliente**.
- Si un repartidor quiere pedir comida para sí mismo, escribe `/cliente` y la conversación queda en modo cliente hasta `/repartidor` o 2 h de inactividad.
- La tabla `conversations.line` ya acepta `principal`, `clientes` y `repartidores`. Pasar a dos números es solo configuración.

### Adaptador `Canal`
```
recibir(evento) → MensajeNormalizado {wa_id, tipo: text|audio|image|location|button, texto?, media?, boton_id?, lat?, lng?}
enviar(wa_id, Salida {texto, botones[≤3]?, lista?, imagen?, plantilla?})
```
- **Pruebas** (`servidor/dev/canal-prueba.mjs`): los mensajes entran con el mismo formato y las salidas van a la tabla `sim_outbox`. Solo existe en local y en las pruebas automáticas; en producción no hay simulador.
- **Meta:** traduce del y al formato de la Cloud API, valida `X-Hub-Signature-256` y maneja la ventana de 24 h (plantillas fuera de ventana).
- Ambos guardan en `webhook_events` con su id externo único, así que un reintento nunca se procesa dos veces.

## 3. Flujo de eventos

| Evento | Lo emite | Efecto |
|---|---|---|
| `customer.message` | ConversationActor | Agente cliente → borrador o respuesta |
| `order.summary_sent` | Sistema (plantilla, **no la IA**) | Resumen con precios del catálogo, delivery, total en RD$ (y equivalente en US$ si el cliente paga en dólares, con la tasa del día) + **[Confirmar] [Cambiar] [Cancelar]** |
| `order.confirmed` | Botón del cliente | Congela la comisión → `confirmed` → OrderDispatcher |
| `dispatch.wave_sent` | OrderDispatcher | Oferta con **[Acepto] [No puedo]**, 45 s |
| `offer.accepted` | Botón del repartidor | `fn_claim_offer` → `won` / `already_taken` (aviso inmediato a los demás) |
| `dispatch.exhausted` | OrderDispatcher | `no_rider` + alarma crítica |
| `rider.ticket` | Repartidor (texto, audio o foto) | Monto final; si difiere más del 15% de lo estimado, se le pregunta al cliente antes de comprar |
| `merchant.paid` | Repartidor ("ya le pagué") o dueño (transferencia) | `fn_record_merchant_payment` |
| `order.payment` | Repartidor | `order_payments` (incluye vuelto en otra moneda) |
| `order.delivered` | Repartidor | Asiento contable automático |
| `shift.closing` | Repartidor (siempre con botón) | Liquidación por moneda para él y para el dueño |

### Secuencia: pedido con pago en dólares
```mermaid
sequenceDiagram
  participant C as Cliente
  participant S as Sistema
  participant A as Ana
  participant B as Beto
  C->>S: "2 cuartos de pollo de Don Beto, pago con 15 dólares"
  S->>S: search_catalog → ítems reales · guardas OK
  S->>C: Resumen: RD$700 + delivery RD$150 = RD$850<br/>(US$15 = RD$892.50 a 59.50 → vuelto RD$42.50) [Confirmar]
  C->>S: [Confirmar]
  S->>A: Oferta P-1001 · Don Beto → Carla · cobrar US$15, llevar RD$42.50 de vuelto [Acepto]
  S->>B: (misma oferta)
  A->>S: [Acepto]
  B->>S: [Acepto]
  S->>A: ✅ Es tuyo + pin y referencia
  S->>B: "P-1001 ya fue tomado, gracias 🙌"
  A->>S: 🎤 "pagué los setecientos pesos en Don Beto"
  S->>A: Entendí: le pagaste al comercio · RD$700.00 (P-1001). ¿Correcto? [Sí] [No]
  A->>S: [Sí]
  A->>S: "entregué, cobré 15 dólares y di 42.50 pesos de vuelto"
  S->>S: neto = 892.50 − 42.50 = 850 = total ✔ → delivered + asiento
```

## 4. Despacho para ~6 repartidores

**Elegibles:** activos; en `available` o `busy` con capacidad libre; con el rubro en `skills`.

**Puntaje (0–1, guardado en `dispatch_offers.score_breakdown`):**
```
0.30 cercanía · 0.20 cumplimiento · 0.15 respuesta · 0.15 rapidez · 0.10 sin incidentes · 0.10 equidad
```
Con 6 personas, la **equidad** pesa: evita que el más rápido se lleve todo y los demás se vayan.

**Oleadas** (en `settings`): **top 2 durante 45 s → todos los elegibles durante 60 s → `no_rider` + alarma.** Gana el primero que acepta; el otro recibe "ya fue tomado" al instante (probado con carrera real en `db/tests/race.sh`).

**Ubicación:** sin la API de Meta no hay ubicación en tiempo real. Se usa el último pin que mandó el repartidor (se le pide al ponerse disponible) o su última entrega.

**Chequeo rápido:** si entra un pedido y nadie está claramente libre (todos `busy` o `unconfirmed`, o sin señal hace más de 45 min), se envía "¿Puedes tomar uno ahora? [Sí] [En 10 min] [Terminé]" y se espera 90 s.

## 5. Audio con Gemini: doble escucha
Gemini no entrega la confianza por palabra, así que la duda se detecta **comparando dos escuchas independientes** y con reglas fijas:

```mermaid
flowchart TD
  A[Audio] --> S[Storage + sha256]
  S --> P1[Escucha 1: transcripción literal<br/>+ fragmentos dudosos]
  S --> P2[Escucha 2, en paralelo y SIN ver la 1:<br/>solo montos, dirección, código, comando]
  P1 --> AG[Agente cliente o repartidor<br/>sobre la transcripción]
  AG --> G{Guardas}
  P2 --> G
  G -->|dato crítico| CONF[Lectura de vuelta con botones<br/>Entendí: cobraste US$15.00 ¿Correcto?]
  G -->|las escuchas difieren| REV[revision = true → auditoría]
  G -->|inaudible| ESC[Escalar]
  G -->|no crítico y coincide| OK[Aplicar]
  CONF -->|No / 2 min sin respuesta| ESC
```
- **Crítico = siempre se confirma** cuando viene de audio: montos, comandos de cierre, cobros, pagos y salida de turno.
- **Moneda no dicha = siempre se pregunta** "¿pesos o dólares?". En RD, "$500" no dice cuál.
- Palabras que la voz confunde (quince/cincuenta, dos/doce, trece/treinta…) y el formato "1.500" se marcan como ambiguas.
- Todo queda en `audio_transcriptions`, con el audio original, para la auditoría del panel.

## 6. Anti-alucinación y escalamiento
1. **Herramientas de solo lectura** como única fuente: `list_merchants`, `search_catalog`, `get_merchant`, `get_saved_addresses`, `get_order_status`, `quote_delivery`.
2. **Esquema JSON estricto** (`ia/esquemas/`). Una salida inválida se reintenta una vez; si vuelve a fallar → escalar.
3. **Citas ancladas:** cada producto, monto o intención lleva la cita textual de la persona. Si la cita no está en lo que realmente escribió o dijo → la IA inventó → escalar.
4. **Reidratación:** la IA da `catalog_item_id`; nombre y precio los copia el backend. Un id que ninguna herramienta devolvió, de otro comercio o inactivo → escalar.
5. **Sin precios en la respuesta de la IA:** si aparece un monto en `reply` → reintentar. El resumen con cifras lo arma el sistema.
6. **Precio viejo** (más de 7 días sin verificar) → el resumen dice "precio referencial".
7. **Farmacia con receta** → humano.
8. **Guardas SQL** como última barrera.

**Escalar** = la IA se calla en esa conversación (`mode = 'human'`); el cliente recibe "Te comunico con una persona del equipo"; se crea un incidente con todo el contexto. Si es **crítico**, suena en bucle en el panel, llega una notificación y un WhatsApp al dueño (cuando esté Meta) y, si nadie lo reconoce en 3 min, se repite.

## 7. Seguridad
- Secretos solo en Cloudflare: `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, y más adelante `WA_TOKEN` y `WA_APP_SECRET`.
- El panel solo lee (RLS: dueño y operadores). Toda escritura pasa por el Worker con auditoría. Las funciones que mueven dinero están revocadas para el navegador.
- Audios y teléfonos son datos personales: los audios se borran a los 90 días, salvo los de pedidos con incidente.

## Código (fase 3)
| Archivo | Qué hace |
|---|---|
| `servidor/src/orquestador.js` | Entrada única: idempotencia por id externo, rol por número (`/cliente`, `/repartidor`), botones siempre, modo humano, audio con doble escucha |
| `servidor/src/cliente.js` | Agente de clientes: herramientas de solo lectura (≤3 rondas), guardas, borrador, resumen armado por el sistema con tarifa por distancia y tasa congelada |
| `servidor/src/repartidor.js` | Botones y lenguaje natural terminan en los mismos **comandos**; cada comando revalida el dinero |
| `servidor/src/botones.js` | Ids de botón (`ped:`, `of:`, `est:`, `rp:`, `pa:`) y respuestas cortas (“sí”, “pesos”) |
| `servidor/src/despacho.js` | Oleadas (top 2 → todos), rondas cuando un pedido quedó sin repartidor, temporizador |
| `servidor/src/barrido.js` | Cada minuto: temporizadores perdidos, preguntas vencidas, alarmas críticas sin atender (se repiten) |
| `servidor/src/api.js` | API privada del panel (dueño/operador) |
| `servidor/src/worker.js` | Cloudflare: webhook de Meta con firma, `ConversationActor` (un mensaje a la vez por número), `OrderDispatcher` (alarma por pedido), cron |
| `servidor/dev/servidor-local.mjs` | Lo mismo sin nube: Postgres local + panel |
| `panel/` | Panel del dueño (web y app) |
| `apk/` | App de Android: marco que abre el panel publicado |

## Lo viejo se descarta
| Qué | Cuándo | Qué pasa |
|---|---|---|
| Conversación | 3 h sin escribirse (`SILENCIO_MS`, `base.js`) | Lo próximo empieza de cero: la IA no ve lo de antes, el pin de entonces no cuenta y el borrador se cancela |
| Pedido sin confirmar | 6 h (`VIEJO_MS`, `pedido.js`). Un envío fuera de la zona no vence mientras lo revisa el encargado y, ya aprobado, dura 24 h | El repaso de cada minuto lo cancela sin escribirle al cliente. El panel lo muestra como "No se confirmó" y no lo cuenta como pedido. Sus botones contestan que ya no está activo |
| Pedido confirmado que nadie tomó | 6 h | Ya no se ofrece solo a los repartidores, pero no se cancela: lo decide el equipo en el panel |
| Mensaje que WhatsApp entrega tarde | 15 min (`ATRASO_MAX_MS`, `orquestador.js`) | Se guarda con la hora en que se escribió y no se contesta |

## Provincias (áreas de trabajo)
`db/009_provincias.sql`. Cada fila de `areas` tiene su zona; `riders`, `merchants`, `orders` e `incidents` llevan `area_id`. Tarifas y comisiones con
`area_id` null son generales; si la provincia tiene la suya, gana la suya. La provincia del pedido la pone la base (comercio → recogida → entrega → la dicha
→ la última del cliente). Las nuevas nacen cerradas. Con una sola abierta el bot funciona igual que antes; con varias recibe `otras_zonas` y pregunta si no
sabe dónde está el cliente. El panel filtra con `?area=`; las alarmas nunca se ocultan. `settings.service_area` es solo una copia de la primera.
