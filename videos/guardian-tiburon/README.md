# ¿Qué pasaría si fueras un guerrero de las constelaciones?

Universo propio del canal: los **Guardianes** mantienen encendidas las estrellas y **Ocaso** las apaga.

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
