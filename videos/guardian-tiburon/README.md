# ¿Qué pasaría si fueras un guerrero de las constelaciones?

Universo propio del canal: los caballeros de la **Orden de la Última Luz** mantienen encendidas las estrellas y **Ocaso** las apaga.

- `mundo.py`: el Desierto de las Estrellas Caídas, la sala y Ocaso (coloso de piedra con un eclipse por cabeza).
- `apertura.py`: los siete planos del gancho. `python apertura.py SALIDA a1 a2 a3 a4 a5 a6 a7 --res 1600 --muestras 6 --sigue`
- `voz.py`: narrador (ElevenLabs, Brian). Con `--sfx`, música y efectos.
- `union.py`: une dibujos, voz, rótulos y sonido. `python union.py SALIDA gancho.mp4`
- `armadura.py`, `tiburon.py`: ropa y equipo del protagonista (`civil`, `aprendiz`, `combate`).

`entrega/` (modelos, audio y video) no se sube.

## La Orden de la Última Luz (caballeros)
- `orden.py`: armadura de Tiburón por etapas (`chispa`, `caballero`, `supernova`), el ancla y las piezas comunes de la Orden. `python orden.py SALIDA caballero tres frente lado atras3 busto`.
- `guardianes.py`: Itzel (Colibrí), Tadeo (Tortuga), Nara (Búho), Ciro (Escorpión de Fuego) y Bruno (Rinoceronte), con cara, gestos y arma propios. `python guardianes.py SALIDA ciro tres busto`.
- `laminas.py`: láminas de presentación.

### Estilo aprobable: versión limpia
- `estilo.py`: los seis caballeros y Ocaso en forma de dios, con metal liso, melenas y capas. `python estilo.py SALIDA ocaso tres busto`. Usa piezas de `orden.py` y `guardianes.py`.

## Video completo
- `tiempos.py`: planos y tiempos, sacados de la voz. `python3 tiempos.py` los lista.
- `lugares.py`: escenarios. `figuras.py`: personajes con poses, gestos y utilería. `caras.py`: dibuja los gestos de los caballeros.
- `motor.py`: dibuja planos. `cuerpo_1.py` (estrella, escalera, cascada), `cuerpo_2.py` (hielo, lava, armadura, examen), `cuerpo_3.py` (Ocaso, final y tomas nuevas del gancho): `python cuerpo_2.py SALIDA b_bruno b_pega --sigue`
- `montaje.py`: une gancho y cuerpo con rótulos, subtítulos y sonido. `python montaje.py DIBUJOS video.mp4`; con `revisa` dice qué dibujos faltan.
