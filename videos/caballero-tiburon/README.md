# ¿Qué pasaría si fueras un Caballero del Zodiaco?

- `GUION.md`: guion por escalones de velocidad, con lo que es canon y lo que es nuestro.
- `armadura.py`: taller de armaduras (placas, aletas, láminas curvas con adornos), armadura de Tiburón, tótem y caja.
- `tiburon.py`: `python tiburon.py SALIDA civil|aprendiz|bronce|oro|eliseos|totem|caja toma... [--res N]`
- `personajes.py`: `python personajes.py SALIDA thanatos|caido|seiya toma... [--res N]`
- `lamina.py`: arma las hojas de diseño en `entrega/` (no se suben).

## Escenarios
- Primero los modelos: `python tiburon.py out civil --blend entrega/civil.blend` (igual con `aprendiz`, `bronce`, `oro`, `eliseos`) y `python personajes.py out thanatos --blend entrega/thanatos.blend` (igual con `seiya`).
- `python escenarios.py SALIDA nombre... [--res ALTO] [--vacio]`: sala, santuario, rozan, siberia, andromeda, reina, coliseo, jamir, septimo, barrera, eliseos, llegada.
- `python lamina_escenarios.py CARPETA entrega`: junta los doce (uno por subcarpeta) en dos láminas.
