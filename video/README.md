# Video de prueba – Podcast (vertical 9:16)

`video_podcast_prueba.mp4`: 720x1280, 30 fps, 2:43. Voz: Chris (ElevenLabs, eleven_multilingual_v2, tono sereno).

Proceso:
1. `guion.txt` → ElevenLabs con marcas de tiempo → `voz_chris.mp3`, `alineacion.json`, `palabras.json`
2. `render_tomas.py` → 17 tomas (poses y ángulos) desde `../blender/avatar_aeropuerto.blend` → `tomas/`
3. `editar.py` → cortes, zoom, subtítulos palabra por palabra, etiquetas, chats anonimizados, SFX y música sintetizados

Los chats del video son recreaciones sin nombres reales, sin teléfonos ni fotos de terceros.
Fuentes: Silkscreen y Press Start 2P (SIL Open Font License).
