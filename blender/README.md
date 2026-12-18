# Avatar + escenarios de aeropuerto (Blender)

`avatar_aeropuerto.blend` (Blender 5.x) trae 5 escenas, cada una con cámara fija y luces:

| Escena | Contenido |
|---|---|
| **Avatar** | Personaje de presentación (camisa celeste de uniforme, carnet con cinta azul, pulsera, pelo rizado) |
| **CheckIn** | 3 mostradores, balanzas de equipaje, letreros, pantallas de vuelos, filas con postes |
| **Gate** | Puerta A5: podio, pantalla de embarque, asientos, ventanal, manga y avión afuera |
| **Rampa** | En tierra bajo el avión: belt loader a la bodega abierta, carretón con maletas, tractor, calzos, conos. El avatar lleva chaleco reflectivo y orejeras |
| **Podcast** | Set con mesa redonda, 2 sillones, micrófonos, laptop, neón "PODCAST", paneles acústicos y ON AIR |

## Rig
Cada avatar es un objeto `Avatar_<escena>` (Armature) con huesos `hips, spine, neck, head,
upper_arm/forearm/hand .L/.R, thigh/shin .L/.R`. Todas las piezas van emparentadas a los huesos:
selecciona el rig → Pose Mode y rota huesos para posar o animar. En **Podcast** está sentado.

## Regenerar / renderizar
```
blender -b -P avatar_aeropuerto.py -- --out . --render --samples 64
# solo algunas escenas:  --only Gate,Rampa     resolución: --res 1920x1080
```
Los renders de vista previa están en `renders/`.
