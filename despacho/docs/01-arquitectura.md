# 01 · Arquitectura end-to-end

## 1. Stack elegido (y por qué)

| Pieza | Elección | Por qué | Costo aprox. |
|---|---|---|---|
| Canal | **WhatsApp Cloud API de Meta, directo** | Sin intermediario: más barato, sin bloqueo de proveedor, webhooks oficiales y botones interactivos | Sin mensualidad. Las respuestas dentro de la ventana de 24 h son gratis; las plantillas "utility" se cobran por mensaje |
| Entrada y orquestación | **Cloudflare Workers + Queues + Durable Objects** | Ya lo usas en Fi.OS. Responde a Meta en milisegundos, escala a cero y los Durable Objects dan **un proceso único por pedido** (temporizadores de ofertas, orden de mensajes) | Plan de 5 USD/mes alcanza para miles de pedidos al día |
| Base de datos | **Supabase Postgres** (proyecto nuevo, separado de Fi.OS) | Transacciones y bloqueos reales para dinero y carreras, RLS, Realtime para el panel, Storage para audios | Gratis al inicio; Pro a 25 USD/mes en producción (respaldos) |
| IA conversacional | **Gemini con salida JSON por esquema** detrás de un adaptador `LLMProvider` | Ya tienes las claves y la cascada de modelos en `worker.js`. El adaptador permite cambiar de proveedor sin tocar la lógica | Centavos por cada cien pedidos con modelos Flash |
| Voz a texto | **STT dedicado con confianza por palabra** (Deepgram Nova-3, `es`) detrás de `STTProvider`. Respaldo: Gemini con audio | La confianza por palabra es lo que permite detectar "¿quince o cincuenta?". Los LLM de audio no la entregan | ~0,005 USD/min |
| Panel del dueño | **PWA (React + Vite) en Cloudflare Pages** + Supabase Auth con MFA | Instalable en iPhone y Android como ya haces, con push y sonido | Gratis |
| Alarmas | Supabase Realtime → panel (sonido en bucle) + Web Push + **plantilla de WhatsApp al número personal del dueño** | Tres canales; la alarma no se apaga hasta que alguien la reconoce | Centavos |

> **Regla de oro del diseño:** la IA **interpreta y redacta**. **Nunca** decide precios, montos, asignaciones ni estados por su cuenta. Los números los saca el backend de la base; los cambios de estado pasan por funciones SQL con guardas (`fn_transition_order`, `fn_claim_offer`, `fn_set_rider_status`), que rechazan lo que la IA no puede hacer. Esto ya está probado en `db/tests/`.

## 2. Vista de componentes

```mermaid
flowchart LR
  subgraph Meta[WhatsApp Cloud API]
    L1[Número CLIENTES]
    L2[Número REPARTIDORES]
  end
  L1 & L2 -- webhook POST firmado --> IN[Worker /webhooks/whatsapp<br/>verifica firma, guarda crudo, responde 200]
  IN --> Q[(Cloudflare Queue<br/>inbound)]
  Q --> CONV[Durable Object<br/>ConversationActor por wa_id]
  CONV -->|audio| STT[Pipeline de audio<br/>STT + extracción + validación]
  STT --> CONV
  CONV --> AG[Agentes IA<br/>cliente / repartidor<br/>JSON estricto + herramientas]
  AG -->|herramientas de solo lectura| DB[(Supabase Postgres)]
  CONV -->|comandos validados| DB
  CONV --> DISP[Durable Object<br/>OrderDispatcher por pedido<br/>oleadas + temporizadores]
  DISP -->|fn_claim_offer| DB
  DISP & CONV --> OUT[(Queue outbound)] --> SEND[Worker emisor<br/>reintentos, límites de Meta] --> Meta
  DB -- Realtime --> ADM[PWA del dueño]
  DB -- incidente crítico --> ALR[Alarma: push + sonido + WhatsApp al dueño]
  ADM -- acciones --> API[Worker /admin/api<br/>JWT de admin + auditoría] --> DB
  CRON[Cron Triggers<br/>barridos y cierres] --> DB
```

### Por qué dos números de WhatsApp
- **Clientes** y **repartidores** tienen conversaciones, prompts y reglas distintas. Con un solo número, un repartidor que también pide comida confunde al bot.
- Los dos números pueden colgar de la **misma cuenta de WhatsApp Business**, sin costo extra.
- Un `wa_id` registrado en `riders` que escribe al número de clientes se trata como cliente. El rol lo define la línea, no la persona.

### Por qué Durable Objects además de la cola
Cloudflare Queues **no garantiza el orden** y puede entregar un mensaje dos veces. Por eso:
1. **Idempotencia:** `webhook_events (source, external_id, kind)` es único. Un `wamid` repetido se descarta.
2. **Orden por conversación:** cada `wa_id` tiene su `ConversationActor`, que procesa los mensajes de uno en uno. Además **agrupa ráfagas**: si el cliente manda 3 mensajes en 2,5 s, se interpretan juntos.
3. **Un dueño por pedido:** el `OrderDispatcher` maneja las oleadas de ofertas con `alarm()`. Aun así, la garantía final contra dobles asignaciones está en Postgres (`SELECT … FOR UPDATE`), así que aunque fallara el Durable Object nunca hay dos repartidores en un pedido.

## 3. Flujo de webhooks y eventos

### 3.1 Entrada (siempre igual)
1. `GET /webhooks/whatsapp`: verificación de Meta (`hub.verify_token`).
2. `POST /webhooks/whatsapp`:
   - Valida `X-Hub-Signature-256` (HMAC-SHA256 con el App Secret). Si falla: 401 y no se procesa nada.
   - Separa `messages[]` y `statuses[]`. Inserta cada uno en `webhook_events` con `on conflict do nothing`.
   - Encola **solo los nuevos** y responde `200` en menos de 1 s. Meta reintenta si no recibe respuesta rápida.
3. **Consumidor:** enruta al `ConversationActor(wa_id, línea)`.
4. **Estados de entrega** (`sent`, `delivered`, `read`, `failed`): actualizan `messages.delivery_status`. Un `failed` en una oferta a un repartidor cuenta como "no respondió". Un `failed` en una confirmación al cliente genera un incidente.

### 3.2 Catálogo de eventos internos
| Evento | Lo emite | Efecto |
|---|---|---|
| `customer.message` | ConversationActor | Agente cliente → borrador de pedido o respuesta |
| `order.summary_sent` | Agente cliente | `draft → awaiting_customer_confirmation`; resumen con botones **[Confirmar] [Cambiar] [Cancelar]** |
| `order.confirmed` | Botón del cliente | Congela la foto económica → `confirmed` → crea OrderDispatcher |
| `dispatch.wave_sent` | OrderDispatcher | Ofertas con botones **[Acepto] [No puedo]** y TTL de 60 s |
| `offer.accepted` | Botón del repartidor | `fn_claim_offer` → `won` / `already_taken` / `expired` |
| `dispatch.exhausted` | OrderDispatcher | `no_rider` + incidente crítico |
| `rider.status_signal` | Agente repartidor | `fn_set_rider_status` o pregunta con botones si hay duda |
| `rider.pickup_amount` | Repartidor (texto, audio o foto del ticket) | Valida contra lo estimado; si difiere más de lo tolerado, pide confirmar al cliente |
| `order.delivered` | Botón o comando del repartidor | Asiento contable automático (`fn_post_order_delivered`) |
| `incident.created` | Cualquiera | Si es crítico: alarma y, si es bloqueante, pedido congelado |
| `shift.closing` | El repartidor sale de turno | Le envía al dueño la liquidación esperada |

### 3.3 Secuencia: pedido feliz
```mermaid
sequenceDiagram
  participant C as Cliente
  participant B as Bot clientes
  participant DB as Postgres
  participant D as OrderDispatcher
  participant R1 as Ana
  participant R2 as Beto
  C->>B: "2 cuartos de pollo de Don Beto a mi casa"
  B->>DB: search_catalog("pollo", comercio activo)
  DB-->>B: ítems reales + precios + foto
  B->>C: Resumen con precio del catálogo, delivery y total (sin inventar nada) [Confirmar]
  C->>B: [Confirmar]
  B->>DB: fn_transition_order(confirmed, customer)
  B->>D: start(order)
  D->>DB: ranking + insertar ofertas (oleada 1)
  par oferta
    D->>R1: Pedido P-1001 · Retiro: Don Beto · Cobrar 16,50 [Acepto]
  and
    D->>R2: (igual)
  end
  R1->>D: [Acepto]
  R2->>D: [Acepto] (200 ms después)
  D->>DB: fn_claim_offer(Ana) → won
  D->>DB: fn_claim_offer(Beto) → already_taken
  D->>R1: ✅ Es tuyo. Cliente Carla, pin, referencia, cobro
  D->>R2: "P-1001 ya fue tomado por un compañero. Gracias 🙌"
  D->>C: "Ana va en camino a retirar tu pedido"
```

## 4. Despacho inteligente

### 4.1 Elegibles
Repartidor `is_active`, en estado `available` o `busy` con capacidad libre, con el rubro del pedido en `skills` y sin ofertas ignoradas de este mismo pedido. Los `unconfirmed` entran solo en la oleada 3 o en el chequeo rápido.

### 4.2 Puntaje (0 a 1, explicable, guardado en `dispatch_offers.score_breakdown`)
```
score = 0.30·cercanía      (1 − min(dist_km_al_comercio / 5, 1))
      + 0.20·cumplimiento  (entregados / (entregados + fallidos), 30 días)
      + 0.15·respuesta     (aceptadas / ofertas, 30 días)
      + 0.15·rapidez       (mediana asignado→entregado, normalizada en la zona)
      + 0.10·limpieza      (1 − min(incidentes_30d / 5, 1))
      + 0.10·equidad       (sube con el tiempo libre; baja con los pedidos del día)
```
- **Repartidor nuevo** (menos de 10 pedidos): se usa la media de la flota, para no castigarlo ni premiarlo.
- **Cercanía:** WhatsApp Cloud API **no transmite la ubicación en tiempo real** por webhook. Se usa, en este orden: el último pin que envió el repartidor (se le pide al ponerse disponible), el punto de su última entrega o el centro de su zona. Para GPS continuo, en la Fase 4 se puede sumar una mini PWA del repartidor. El diseño ya guarda `last_lat`, `last_lng` y `last_location_at`.
- Los pesos viven en `settings`, así que se ajustan sin desplegar.

### 4.3 Oleadas
| Oleada | A quién | Ventana |
|---|---|---|
| 1 | Top 3 del puntaje | 60 s |
| 2 | Siguientes 5 | 60 s |
| 3 | Todos los elegibles + `unconfirmed` | 90 s |
| Agotado | → `no_rider`, incidente **crítico**, aviso al cliente con un tiempo estimado honesto | — |

**Gana el primero que acepta, dentro de la oleada.** La aceptación pasa por `fn_claim_offer`, que bloquea la fila del pedido: dos aceptaciones simultáneas se procesan en serie, una gana y la otra recibe `already_taken`. La función devuelve la lista `losers` para avisar a todos los rezagados de inmediato. Cada botón lleva el `offer_id`, así que un botón viejo o reenviado se rechaza (`invalid` o `expired`). *Probado con dos conexiones concurrentes reales en `db/tests/race.sh`.*

### 4.4 Chequeo rápido de disponibilidad
Se dispara cuando entra un pedido y **no hay elegibles claros**: todos `busy` o `unconfirmed`, o con `last_signal_at` de más de 45 min.
- Plantilla (para salir de la ventana de 24 h) a los repartidores en turno: *"¿Puedes tomar un pedido ahora? [Sí, disponible] [En 10 min] [Termino turno]"*.
- 90 s de espera. Los "Sí" pasan a `available` y entran en la oleada. "En 10 min" agenda un nuevo intento. El silencio deja al repartidor en `unconfirmed`.

### 4.5 La ventana de 24 h de WhatsApp (afecta la arquitectura)
Meta solo permite **mensajes libres** dentro de las 24 h siguientes al último mensaje del usuario. Fuera de esa ventana hay que usar **plantillas aprobadas**. Por eso:
- Las ofertas a repartidores salen como plantilla *utility* `nueva_oferta` con botones si `conversations.last_inbound_at` tiene más de 23 h. Si no, salen como mensaje interactivo gratuito.
- Plantillas a aprobar el primer día: `nueva_oferta`, `chequeo_disponibilidad`, `pedido_en_camino`, `alerta_critica_dueno`, `cierre_turno`.

## 5. Pipeline de audio

```mermaid
flowchart TD
  A[Audio de WhatsApp] --> B[Descargar con token<br/>la URL de Meta dura minutos → Storage + sha256]
  B --> C[STT es con keyterms:<br/>comercios, productos, calles de la zona,<br/>nombres de repartidores, comandos]
  C --> D[Transcripción + confianza por palabra]
  D --> E[LLM extrae JSON estricto<br/>cada campo trae su cita textual]
  E --> F{Validación determinística}
  F -->|cita no está en la transcripción| X[RECHAZO: posible alucinación]
  F -->|campo crítico con palabra < 0.85| CONF
  F -->|monto ≠ esperado| CONF
  F -->|dirección fuera de zona o sin geocodificar| CONF
  F -->|todo OK y nada crítico| OK[Aplicar · decision=auto_applied]
  CONF[Confirmación con botones:<br/>Entendí: cobraste 15.000 ¿Correcto? Sí / No] -->|Sí| OK2[confirmed_by_user]
  CONF -->|No / sin respuesta 2 min| ESC[Incidente + revisión humana<br/>el audio queda en la auditoría]
  X --> ESC
```

**Campos críticos** (nunca se aplican sin confirmación si hay cualquier duda): montos, dirección y referencia, comandos de cierre (`entregado`, `cobré`, `terminé turno`), cancelaciones y cantidades.

**Validaciones determinísticas** (en código, no en la IA):
- *Anclaje:* cada `evidence` debe aparecer en la transcripción. Se compara normalizado: minúsculas, sin acentos y con los números escritos pasados a dígitos.
- *Números en español:* un parser propio convierte "quince mil quinientos" a 15500 y marca **pares confusos** (quince/cincuenta, dos/doce, seis/siete, cien/mil…). Si alguno aparece, se pide confirmación siempre.
- *Coherencia:* el monto cobrado debe ser igual a `collect_cash_minor`; el ticket, igual a lo estimado ±15% (configurable); la dirección, a menos de X km de la zona.
- Todo queda en `audio_transcriptions`, con el audio original para la auditoría del panel.

## 6. Anti-alucinación y escalamiento

### 6.1 Barreras, en capas
1. **Herramientas de solo lectura** como única fuente de verdad: `search_catalog`, `get_merchant`, `get_order`, `quote_delivery`. La IA no tiene herramientas de escritura.
2. **Salida con esquema JSON estricto** (Fase 2). Cualquier salida que no valide se descarta. Un reintento; si vuelve a fallar → escalar.
3. **Reidratación:** la IA devuelve `catalog_item_id` y cantidad; el **backend** copia nombre y precio desde la base. Un `id` inexistente, inactivo o de otro comercio → incidente `ai_guard`.
4. **Precio viejo:** si `last_verified_at` tiene más de `price_stale_days`, el bot dice "precio referencial, el repartidor lo confirma en caja" o escala, según el rubro.
5. **Farmacia:** `requires_prescription` o `requires_human_check` → un humano revisa antes de despachar.
6. **Campo `need_human` obligatorio** en toda salida de la IA, con motivo. Si es `true`, se escala sin discusión.
7. **Guardas en SQL:** aunque todo lo anterior falle, la base rechaza transiciones prohibidas, montos descuadrados y producto contabilizado como ganancia.

### 6.2 Escalamiento
- `conversations.mode = 'human'`: la IA **se calla** en esa conversación. El cliente recibe: *"Te comunico con una persona del equipo, ya te responde."*
- **Incidente** con `context` completo: últimos mensajes, audio, transcripción, salida de la IA, regla que falló y pedido.
- **Severidad crítica** (sin repartidor, diferencia de dinero, monto ambiguo con el pedido en curso, queja, salida inválida repetida):
  - Panel: **sonido en bucle** + notificación push hasta que alguien pulse "Reconocer".
  - WhatsApp al dueño (plantilla `alerta_critica_dueno`).
  - Si nadie reconoce en `critical_ack_sla_seconds` (180 s): se reenvía al resto de los operadores y vuelve a sonar.
- El operador responde **desde el panel**: el mensaje sale por la API, queda registrado y puede devolver la conversación al bot.

## 7. Seguridad y operación
- Secretos solo en Cloudflare (`WA_TOKEN`, `WA_APP_SECRET`, `SUPABASE_SECRET_KEY`, `GEMINI_API_KEY`, `STT_API_KEY`), igual que en Fi.OS.
- RLS: el panel **solo lee** (dueño y operadores en `admin_users`). Toda escritura pasa por el Worker con auditoría. Las funciones que mueven dinero están revocadas para `anon` y `authenticated`.
- Datos personales: los audios y los teléfonos son datos sensibles. Se retienen 90 días (configurable) y luego se borran los audios, pero se conservan las transcripciones de los pedidos con incidente.
- Respaldos: Supabase Pro (PITR) antes de manejar dinero real.
- Observabilidad: `ai_decisions` registra cada llamada a la IA (modelo, versión del prompt, validez y latencia), y el panel muestra la tasa de escalamiento por día.
