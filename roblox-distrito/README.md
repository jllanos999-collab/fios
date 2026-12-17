# Distrito Neón — juego de Roblox

Una ciudad nocturna de neón con varios juegos dentro de un mismo mapa:

| Zona | Qué se hace | Inspirado en el género de |
|---|---|---|
| 🥊 **Gimnasio Puño de Hierro** | Boxeo 1v1 por rounds, sparring contra bot, sacos de entrenamiento, 3 estilos | juegos de boxeo |
| 🎯 **Zona de Tiro · La Jaula** | Desafío de dianas de 30 s y arena todos contra todos con 4 armas | shooters de arena |
| 🎨 **Galería Pincel Hambriento** | Pintar pixel‑art 32×32, exponer, vender obras y recibir propinas | juegos de artistas/donaciones |
| 🔴 **El Sótano (secreto)** | *Ruleta de Plomo*: duelo por turnos con escopeta de cartuchos reales/fogueo y objetos | ruleta con escopeta |
| 🎩 **Salón Sereno** | *Magnate*: juego de mesa de comprar calles, construir casas y llevar a la quiebra a los demás (2‑4 jugadores + bots) | juegos de propiedades |
| 🚧 **Próximamente** | Lote en obras para las siguientes atracciones | — |

Todos los nombres, el mapa, las reglas concretas, los objetos y el arte son propios: el juego toma **géneros y mecánicas**, no copia ningún juego existente.

---

## Cómo abrirlo (la forma rápida)

1. Descarga `build/DistritoNeon.rbxlx`.
2. Ábrelo con **Roblox Studio** (doble clic o *Archivo → Abrir*).
3. Pulsa **Play**. El mapa se construye por código al arrancar el servidor (tarda 1‑2 s), por eso en modo edición verás el mundo vacío.

Para probar el boxeo PvP, la ruleta entre jugadores o Magnate con varias personas usa *Test → Clients and Servers → 2 jugadores*. En solitario funcionan el sparring contra el bot, el desafío de dianas, la ruleta contra la casa y Magnate con bots.

### Publicarlo

1. *Archivo → Publicar en Roblox*.
2. En *Configuración del juego → Seguridad* activa **Enable Studio Access to API Services** (para que se guarde el progreso con DataStore).
3. Sin publicar, el juego funciona igual pero el progreso no se guarda.

### Trabajar con Rojo (opcional, para desarrolladores)

```bash
rojo serve default.project.json      # y conecta el plugin de Rojo en Studio
rojo build default.project.json -o build/DistritoNeon.rbxlx
```

---

## Controles

**General:** botones a la izquierda — 🗺 Viajar, 👤 Perfil, ❔ Ayuda. Los puntos de interacción usan la tecla **E** (o tocar en móvil).

**Boxeo** (también hay botones táctiles en móvil y mando):

| Acción | Tecla |
|---|---|
| Jab | Clic izquierdo |
| Directo | Clic derecho |
| Gancho | Q |
| Uppercut (rompe guardias) | E |
| Guardia | Mantener F |
| Esquiva (esquiva perfecta = contra lista) | Espacio |
| Levantarse tras una caída | Pulsar Espacio rápido |

**Armas:** clic = disparar, clic derecho = apuntar (el rifle tiene mira), R = recargar.

---

## Cómo se juega cada zona

### 🥊 Boxeo
- Únete a la **esquina roja o azul** de un ring. Cuando hay dos jugadores empieza el combate: 3 rounds de 90 s.
- Poste amarillo (**G**): sparring contra un bot.
- Vida y aguante: cada golpe gasta aguante; sin aguante no golpeas. Los combos suben el daño; la guardia reduce el daño al 20 % pero gasta aguante; el uppercut castiga la guardia.
- **Esquiva perfecta** (esquivar justo antes del golpe) deja una **contra** lista con bonus de daño.
- Al llegar a 0 de vida caes: tienes 10 s para levantarte pulsando Espacio. 3 caídas = TKO. Si no hay KO, gana quien hizo más daño.
- Estilos (kiosco del gimnasio): **Fajador** (pegada), **Estilista** (velocidad), **Contragolpe** (contras dobles y guardia firme).
- Sacos: entrenamiento libre que da fichas (con límite por minuto).

### 🎯 Zona de Tiro
- **Carriles**: 30 s de dianas que aparecen a distintas distancias. Centro + distancia = más puntos. Récord por carril y récord personal guardado.
- **La Jaula**: eliges arma principal (Pistola, Subfusil, Escopeta o Rifle) + pistola. Todos contra todos, reaparición dentro con protección, +15 fichas por baja y bonus por rachas. Fuera de la arena no hay daño entre jugadores.

### 🎨 Galería
- Reclama un puesto en el podio, pulsa **F** para abrir tu caballete: pincel, borrador, cubo, gotero, 3 tamaños, deshacer, paleta de 32 colores.
- Cada puesto tiene 3 marcos: pon título y precio (0 = solo exposición). Tus obras se guardan en tu portafolio y vuelven a colgarse cuando reclamas un puesto.
- Los demás pueden **comprar** (te llegan las fichas) o dejar **propinas**. Lo que compras va a *Mi colección* (kiosco junto a la entrada).

### 🔴 El Sótano (secreto)
- Hay **4 dígitos** escondidos por la ciudad, marcados con 1º, 2º, 3º y 4º (uno en el gimnasio, uno en la zona de tiro, uno en la galería y uno en el salón). Cambian en cada servidor.
- En el callejón detrás de la galería hay una **rejilla oxidada**: mete el código y bajarás. Desde entonces puedes viajar al sótano con el mapa.
- **Ruleta de Plomo**: la escopeta se carga con cartuchos rojos (reales) y azules (fogueo); se anuncia cuántos hay de cada uno, no el orden. En tu turno usas objetos y luego disparas a tu rival o a ti mismo: si te disparas con fogueo, repites turno. Mejor de 3 rounds.
- Objetos: 🔍 Lupa (ves el cartucho actual), 🔧 Palanca (expulsa el actual), 🪚 Sierra (doble daño), ⛓ Esposas (el rival pierde un turno), 🩹 Vendaje (+1 vida), 📡 Sonar (revela un cartucho futuro).
- Contra **El Tasador** (la casa): entrada 20, premio 60. Entre jugadores: apuesta opcional, el ganador se lleva el bote.

### 🎩 Magnate
- Siéntate en una de las 4 sillas. El primero en sentarse es el anfitrión: puede añadir bots y empezar (mínimo 2).
- 32 casillas: 18 calles en 6 colores, 4 estaciones de Metro, Central Eléctrica, cartas de Suerte, impuestos, cárcel.
- Color completo = renta doble y permiso para construir casas (hasta hotel), de forma pareja. Si no puedes pagar se venden casas e hipotecan propiedades automáticamente; si aun así no alcanza, quiebras.
- Turnos con temporizador para que nadie bloquee la partida. Gana el último en pie (+120 fichas).

---

## Personalización

Todo lo ajustable está en `src/shared/Config.lua`:

- **Recompensas y precios** (`Config.Rewards`, `Config.Gallery`, `Config.Roulette`, `Config.Magnate`).
- **Balance del boxeo** (daños, tiempos, estilos) y **armas**.
- **Sonidos y música** (`Config.Sounds`): están vacíos a propósito; pega IDs `rbxassetid://...` de audios de tu inventario o del Creator Store y se usarán automáticamente.
- **Posiciones de zonas**.

### Añadir una zona nueva («próximamente»)

1. Crea `src/server/World/MiZona.lua` con una función `Build(root)` (usa los helpers de `Build.lua`: `Room`, `Part`, `NeonSign`, `Prompt`...).
2. Añade la zona a `Config.Zones` y a `Config.ZoneOrder` (aparecerá sola en el menú de viaje y con su cartel al entrar).
3. Crea su servicio en `src/server/Services/` y su controlador en `src/client/Controllers/`, y regístralos en `Main.server.lua` / `Main.client.lua`.
4. Puedes reemplazar el lote `Próximamente` (función `comingSoon` en `City.lua`).

---

## Estructura

```
src/
  shared/        Config, Net (remotes), Palette (lienzos), BoardData (tablero Magnate)
  server/
    Main.server.lua
    World/       City, Gym, Range, Gallery, Lounge, Basement, Build (helpers)
    Services/    Data, Activity, Zone, Boxing, Weapon, Gallery, Roulette, Magnate
  client/
    Main.client.lua
    UI/Theme.lua
    Controllers/ HUD, Ambient, Effects, Secret, Boxing, Weapons, Gallery, Roulette, Magnate
```

**Seguridad:** el servidor valida todo (daño, distancia de golpes, cadencia y munición de armas, precios, códigos, turnos). El cliente solo envía intenciones y dibuja.

## Estado

Primera versión (1.0.0). El código se revisó con el analizador de tipos de Luau y se compila con Rojo, pero **no se ha probado dentro de Roblox Studio** (no se puede ejecutar Roblox en el entorno donde se creó). Antes de publicar, pruébalo en Studio con 1 y con 2 jugadores; si algo falla, la consola de salida (*Output*) mostrará el mensaje y el archivo.
