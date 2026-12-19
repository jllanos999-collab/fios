# Grabación del video tutorial

Regraba las escenas reales de la app (1080x1920) cuando la app cambie:

```
cd tools/video
NODE_PATH=$(npm root -g) node director.mjs            # todas las escenas
NODE_PATH=$(npm root -g) node director.mjs fia,gastos # solo algunas
NODE_PATH=$(npm root -g) node cards.mjs               # portada y cierre
```

Necesita Playwright y ffmpeg. Los videos salen en tools/video/out/ (no se suben al repositorio). Guion y pasos en docs/TUTORIAL-VIDEO.md.

**Tutorial nuevo con Fia en 3D y voz:** ver `tools/video/tutorial/README.md`.
