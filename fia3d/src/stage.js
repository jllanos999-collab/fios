// Escenario: render, cámara, luces, fondo Fi.OS, bloom y control automático de rendimiento.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Beach, cooler } from './beach.js';

const BLUE = 0x2a8cff;

// Luz de cada escenario: [color, fuerza] de la principal, el relleno, el contraluz y el ambiente · rim: luz de borde de la ropa y el pelo · skin: tono de la piel bajo esa luz (medido en las ilustraciones)
export const SCENES = {
  studio: { back: 0x040b1f, key: [0xffffff, 1.55], fill: [0x9cc8ff, 0.35], rimL: [0x3a9bff, 1.1], amb: [0x5c7fc8, 0.55], rim: 1, skin: [1.08, 1.033, 1.106], bloom: 0.45, far: 60 },
  beach: { back: 0x2a86de, key: [0xffeadc, 1.5], fill: [0xbfdcff, 0.32], rimL: [0xfff1d6, 0.8], amb: [0xb9c6e8, 0.7], sun: [-1.7, 1.9, 1.7], rim: 0.5, skin: [0.955, 0.95, 0.94], bloom: 0.12, far: 260 },
};

// Planos rápidos: altura del centro, alto y ancho que se ven (m) e inclinación de la cámara
export const FOCUS = { face: { y: 1.5, h: 0.46, w: 0.42, pitch: 0.04 }, bust: { y: 1.27, h: 0.95, w: 0.78, pitch: 0.05 }, legs: { y: 0.45, h: 0.98, w: 0.62, pitch: 0.12 }, shoes: { y: 0.1, h: 0.4, w: 0.54, pitch: 0.35 } };

export class Stage {
  /**
   * @param {HTMLCanvasElement} canvas
   * @param {{maxPixelRatio?: number, bloom?: boolean, background?: boolean, targetFps?: number}} opts
   */
  constructor(canvas, opts = {}) {
    this.opts = { maxPixelRatio: 2, bloom: true, background: true, targetFps: 60, adaptive: true, shot: 'full', ...opts };
    const r = (this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }));
    r.outputColorSpace = THREE.SRGBColorSpace;
    r.toneMapping = THREE.NoToneMapping; // MToon ya trae su propio tono anime
    r.info.autoReset = false; // el bloom dibuja varias pasadas: contamos el cuadro completo
    this.pixelRatio = Math.min(window.devicePixelRatio || 1, this.opts.maxPixelRatio);
    r.setPixelRatio(this.pixelRatio);

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x040b1f);
    this.camera = new THREE.PerspectiveCamera(28, 1, 0.05, 60);
    this.camera.position.set(0, 1.18, 3.1);
    this.target = new THREE.Vector3(0, 0.92, 0);
    this.minCamY = 0.8; // altura mínima de la cámara (la fija la ropa puesta)
    this.insets = { top: 0, bottom: 0 }; // px tapados por la interfaz (botones, barra de chat)
    this.shot = this.opts.shot; this._camGoal = { pos: new THREE.Vector3(), tgt: new THREE.Vector3() }; this._camSnap = true;

    this._lights();
    if (this.opts.background) this._backdrop();

    // bordes suaves: las pasadas de bloom no usan el suavizado del lienzo, así que lo lleva su propio destino
    this.samples = this.opts.samples ?? 4; const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: this.samples });
    this.composer = new EffectComposer(r, rt); this.composer.setPixelRatio(this.pixelRatio);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    // solo brilla lo que pasa de 1.0: neones, logos y anillos (no la piel ni la ropa)
    this.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.45, 0.12, 1.0);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());
    this.bloom.enabled = this.opts.bloom;

    this.timer = new THREE.Timer(); this.timer.connect(document);
    this._ft = []; this._lastTune = 0;
    this.onUpdate = [];
    this.resize();
    window.addEventListener('resize', () => this.resize());
  }

  _lights() {
    const s = (this.lights = new THREE.Group()); this.scene.add(s);
    const key = new THREE.DirectionalLight(); key.position.set(-0.8, 1.6, 2.2); s.add(key);
    const fill = new THREE.DirectionalLight(); fill.position.set(1.2, 0.8, 1.5); s.add(fill);
    // contraluz azul eléctrico: marca la silueta (junto con el rim de MToon)
    const back = new THREE.DirectionalLight(); back.position.set(0.4, 1.4, -2.0); s.add(back);
    const amb = new THREE.AmbientLight(); s.add(amb); this.key = key; this._lamps = { key, fill, rimL: back, amb }; this.sceneName = 'studio'; this._light();
  }
  _light() {
    const S = SCENES[this.sceneName]; for (const [k, l] of Object.entries(this._lamps)) { l.color.set(S[k][0]); l.intensity = S[k][1]; } this._lamps.key.position.set(...(S.sun || [-0.8, 1.6, 2.2]));
    this.scene.background.set(S.back); if (this.camera.far !== S.far) { this.camera.far = S.far; this.camera.updateProjectionMatrix(); } if (this.bloom) this.bloom.strength = S.bloom; this.onScene && this.onScene(S);
  }

  /** Cambia de escenario: 'studio' (azul de la app) o 'beach' (playa de Fi.OS). */
  setScene(name) {
    if (!SCENES[name] || name === this.sceneName) return; this.sceneName = name; if (name === 'beach' && !this.beach) { this.beach = new Beach(this.camera.aspect < 0.8); this.scene.add(this.beach.group); this.body && this.beach.setBody(this.body); }
    if (this.studio) this.studio.visible = name === 'studio'; if (this.beach) this.beach.group.visible = name === 'beach'; if (this.seat) { this.scene.remove(this.seat); this.seat = null; } this._light();
  }

  _panelTexture(draw, w, h) {
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d'); draw(g, w, h);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
  }

  _backdrop() {
    const s = (this.studio = new THREE.Group()); this.scene.add(s);
    // pared: degradado azul con rejilla suave
    const wall = this._panelTexture((g, w, h) => {
      const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#071537'); gr.addColorStop(0.6, '#0a1f4f'); gr.addColorStop(1, '#04102c');
      g.fillStyle = gr; g.fillRect(0, 0, w, h);
      g.strokeStyle = 'rgba(80,150,255,0.07)'; g.lineWidth = 2;
      for (let x = 0; x < w; x += 64) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h); g.stroke(); }
      for (let y = 0; y < h; y += 64) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
    }, 1024, 1024);
    const wm = new THREE.Mesh(new THREE.PlaneGeometry(9, 6), new THREE.MeshBasicMaterial({ map: wall }));
    wm.position.set(0, 2.2, -2.6); s.add(wm);
    // cielo: el mismo azul alrededor, para poder girar la cámara 360°
    const sky = this._panelTexture((g, w, h) => {
      const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#040d26'); gr.addColorStop(0.45, '#0a1f4f'); gr.addColorStop(0.75, '#04102c'); gr.addColorStop(1, '#050e26');
      g.fillStyle = gr; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(80,150,255,0.07)'; g.lineWidth = 1.5;
      for (let x = 0; x <= w; x += 32) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h * 0.75); g.stroke(); }
      for (let y = 0; y < h * 0.75; y += 32) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
    }, 1024, 512);
    this.sky = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 9, 48, 1, true), new THREE.MeshBasicMaterial({ map: sky, side: THREE.BackSide, depthWrite: false })); this.sky.position.y = 2.2; this.sky.renderOrder = -2; this.sky.visible = false; s.add(this.sky);
    this.wall = wm;

    const glowMat = (tex, k = 1.6) => new THREE.MeshBasicMaterial({ map: tex, transparent: true, color: new THREE.Color(k, k, k), depthWrite: false });
    // logo Fi y Fi.OS a la izquierda
    const logo = this._panelTexture((g, w, h) => {
      g.clearRect(0, 0, w, h);
      g.strokeStyle = '#3aa0ff'; g.lineWidth = 10; roundRect(g, 40, 30, 300, 300, 60); g.stroke();
      g.fillStyle = 'rgba(20,60,140,0.35)'; roundRect(g, 40, 30, 300, 300, 60); g.fill();
      g.fillStyle = '#eaf6ff'; g.font = 'bold 190px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillText('Fi', 190, 190);
      g.font = 'bold 150px system-ui, sans-serif'; g.fillStyle = '#eaf6ff'; g.fillText('Fi', 120 + 40, 520);
      g.fillStyle = '#3aa0ff'; g.fillText('.', 255, 520); g.fillStyle = '#eaf6ff'; g.fillText('OS', 365, 520);
    }, 512, 640);
    const lm = new THREE.Mesh(new THREE.PlaneGeometry(0.85, 1.06), glowMat(logo, 1.35)); lm.position.set(-1.25, 1.85, -2.4); s.add(lm);
    // menú de la app a la derecha
    const menu = this._panelTexture((g, w, h) => {
      g.clearRect(0, 0, w, h);
      g.fillStyle = 'rgba(14,40,100,0.55)'; roundRect(g, 10, 10, w - 20, h - 20, 40); g.fill();
      g.strokeStyle = '#3aa0ff'; g.lineWidth = 8; roundRect(g, 10, 10, w - 20, h - 20, 40); g.stroke();
      g.fillStyle = '#eaf6ff'; g.font = '600 44px system-ui, sans-serif'; g.textAlign = 'center';
      ['Planificación', 'Cuentas', 'Movimientos', 'Configuración'].forEach((t, i) => {
        const y = 150 + i * 190;
        g.fillStyle = '#5ab4ff'; g.fillRect(w / 2 - 34, y - 95, 68, 56);
        g.fillStyle = '#eaf6ff'; g.fillText(t, w / 2, y + 20);
        if (i < 3) { g.fillStyle = 'rgba(90,180,255,0.35)'; g.fillRect(60, y + 60, w - 120, 3); }
      });
    }, 512, 860);
    const mm = new THREE.Mesh(new THREE.PlaneGeometry(0.7, 1.18), glowMat(menu, 1.25)); mm.position.set(1.22, 1.6, -2.3); s.add(mm);
    // burbuja de saludo
    const bub = this._panelTexture((g, w, h) => {
      g.clearRect(0, 0, w, h);
      g.fillStyle = 'rgba(14,40,100,0.6)'; roundRect(g, 8, 8, w - 16, h - 16, 36); g.fill();
      g.strokeStyle = '#3aa0ff'; g.lineWidth = 7; roundRect(g, 8, 8, w - 16, h - 16, 36); g.stroke();
      g.fillStyle = '#eaf6ff'; g.font = '600 46px system-ui, sans-serif'; g.fillText('¡Hola!', 44, 90);
      g.font = '40px system-ui, sans-serif'; g.fillText('¿En qué puedo', 44, 160); g.fillText('ayudarte hoy?', 44, 215);
      g.fillStyle = '#3aa0ff'; g.fillRect(44, 250, 90, 8);
    }, 512, 300);
    const bm = new THREE.Mesh(new THREE.PlaneGeometry(0.72, 0.42), glowMat(bub, 1.2)); bm.position.set(-1.2, 1.05, -2.2); s.add(bm);
    // paneles a los lados: se acercan al centro en pantallas angostas (ver _frame)
    this.panels = [[lm, -1.25], [mm, 1.22], [bm, -1.2]];

    // piso: anillos de luz
    const ring = (r, w, k) => {
      const m = new THREE.Mesh(new THREE.RingGeometry(r, r + w, 96), new THREE.MeshBasicMaterial({ color: new THREE.Color(BLUE).multiplyScalar(k), transparent: true, opacity: 0.9, depthWrite: false }));
      m.rotation.x = -Math.PI / 2; m.position.y = 0.002; s.add(m); return m;
    };
    this.rings = [ring(0.42, 0.012, 1.8), ring(0.62, 0.008, 1.3), ring(0.95, 0.014, 1.1)];
    const floor = new THREE.Mesh(new THREE.CircleGeometry(9, 64), new THREE.MeshBasicMaterial({ color: 0x050e26 }));
    floor.rotation.x = -Math.PI / 2; s.add(floor);
    // partículas
    const N = 90, pos = new Float32Array(N * 3);
    for (let i = 0; i < N; i++) { pos[i * 3] = (Math.random() - 0.5) * 4.5; pos[i * 3 + 1] = Math.random() * 2.8; pos[i * 3 + 2] = -1.6 - Math.random() * 0.8; }
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    this.dust = new THREE.Points(pg, new THREE.PointsMaterial({ color: new THREE.Color(0x6cc0ff).multiplyScalar(1.6), size: 0.025, transparent: true, opacity: 0.8, depthWrite: false }));
    s.add(this.dust);
  }

  /** Modelo que está en escena (para su sombra en la arena). */
  setBody(vrm) { this.body = vrm; if (this.beach) this.beach.setBody(vrm); }

  /** Asiento de luz: aparece bajo Fia cuando se sienta (k de 0 a 1). */
  setSeat(k, pos, yaw) {
    if (k > 0 && !this.seat) {
      const g = (this.seat = new THREE.Group()), box = new THREE.BoxGeometry(0.46, 0.38, 0.4);
      if (this.sceneName === 'beach') { g.add(new THREE.Mesh(cooler(), this.beach.propMat)); this.scene.add(g); } else {
      const m = new THREE.Mesh(box, new THREE.MeshBasicMaterial({ color: 0x0a1a3f })); m.position.y = 0.19; g.add(m);
      const e = new THREE.LineSegments(new THREE.EdgesGeometry(box), new THREE.LineBasicMaterial({ color: new THREE.Color(BLUE).multiplyScalar(1.7) })); e.position.y = 0.19; g.add(e); this.scene.add(g); }
    }
    if (!this.seat) return; this.seat.visible = k > 0.01; const c = Math.cos(yaw), n = Math.sin(yaw), z = -0.19;
    this.seat.position.set(pos.x + z * n, 0, pos.z + z * c); this.seat.rotation.y = yaw; this.seatBox = { x: this.seat.position.x, y: 0.38 * k, z: this.seat.position.z, c, n, w: 0.23, d: 0.2 }; this.seat.scale.set(1, Math.max(0.01, k), 1);
  }

  /**
   * Cámara con los dedos: arrastrar gira alrededor de Fia (360°), dos dedos acercan y mueven, la rueda acerca.
   * Doble toque: vuelve al encuadre automático.
   */
  enableOrbit(getCenter) {
    const c = this.renderer.domElement, o = (this.orbit = { on: false, yaw: 0, pitch: 0, dist: 4, pan: new THREE.Vector3(), vy: 0, vp: 0, center: getCenter }), P = new Map();
    this.sky && (this.sky.visible = true);
    const two = () => { const [a, b] = [...P.values()]; return { d: Math.hypot(a.x - b.x, a.y - b.y), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }; };
    const pan = (dx, dy) => { const k = (2 * o.dist * Math.tan((this.camera.fov * Math.PI) / 360)) / c.clientHeight; o.pan.x -= dx * k * Math.cos(o.yaw); o.pan.z += dx * k * Math.sin(o.yaw); o.pan.y += dy * k; const l = Math.hypot(o.pan.x, o.pan.z); if (l > 1.2) { o.pan.x *= 1.2 / l; o.pan.z *= 1.2 / l; } };
    c.addEventListener('pointerdown', (e) => { P.set(e.pointerId, { x: e.clientX, y: e.clientY }); try { c.setPointerCapture(e.pointerId); } catch {} o.vy = o.vp = 0; });
    c.addEventListener('pointermove', (e) => {
      const p = P.get(e.pointerId); if (!p) return; const dx = e.clientX - p.x, dy = e.clientY - p.y;
      if (P.size === 1) { if (!o.on && Math.hypot(dx, dy) < 4) return; this._orbitOn(); if (e.shiftKey || e.buttons === 2) pan(dx, dy); else { o.vy = -dx * 0.008; o.vp = dy * 0.006; o.yaw += o.vy; o.pitch += o.vp; } p.x = e.clientX; p.y = e.clientY; }
      else if (P.size === 2) { this._orbitOn(); const a = two(); p.x = e.clientX; p.y = e.clientY; const b = two(); if (a.d > 0) o.dist *= a.d / b.d; pan(b.x - a.x, b.y - a.y); }
      this._orbitLimits();
    });
    const up = (e) => { P.delete(e.pointerId); }; c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up); c.addEventListener('contextmenu', (e) => e.preventDefault());
    c.addEventListener('wheel', (e) => { e.preventDefault(); this._orbitOn(); o.dist *= Math.exp(e.deltaY * 0.001); this._orbitLimits(); }, { passive: false });
    this._orbiting = () => P.size > 0;
  }
  /** Pasa a la cámara libre desde donde está la automática. */
  _orbitOn() {
    const o = this.orbit; if (!o || o.on) return; const d = this.camera.position.clone().sub(this.target), k = o.center(); o.dist = d.length(); o.yaw = Math.atan2(d.x, d.z); o.pitch = Math.asin(d.y / o.dist);
    o.pan.copy(this.target); o.pan.x -= k.x; o.pan.z -= k.z; o.cx = k.x; o.cz = k.z; o.vy = o.vp = 0; o.to = null; o.on = true;
  }
  /** Límites: se puede bajar la mirada hasta los pies, con la cámara siempre por encima de minCamY (depende de la ropa). */
  _orbitLimits() {
    const o = this.orbit, c = (v, a, b) => Math.min(b, Math.max(a, v)), top = 1.3; o.pan.y = c(o.pan.y, -0.12, 2); const dy = this.minCamY - o.pan.y;
    o.dist = c(o.dist, Math.max(0.45, dy / Math.sin(top)), 7); o.pitch = c(o.pitch, Math.max(0.03, Math.asin(c(dy / o.dist, -1, 1))), top);
  }
  /** Vuelve al encuadre automático de frente. */
  resetCamera() { if (this.orbit) this.orbit.on = false; }
  /** Gira la cámara a un ángulo (grados: 0 = de frente, 180 = por detrás). */
  viewFrom(deg) {
    if (!this.orbit) return; const o = this.orbit; this._orbitOn();
    o.goal = o.yaw + ((((deg * Math.PI) / 180 - o.yaw + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  }
  /** Plano rápido sin cambiar de lado: 'face', 'bust', 'legs' o 'shoes'. */
  focus(name) {
    const F = FOCUS[name]; if (!this.orbit || !F) return; this._orbitOn(); const h = this.renderer.domElement.clientHeight || 1, free = Math.max(0.35, (h - this.insets.top - this.insets.bottom) / h), H = Math.max(F.h / free, F.w / this.camera.aspect);
    this.orbit.to = { y: F.y - ((this.insets.bottom - this.insets.top) / (2 * h)) * H, dist: H / (2 * Math.tan((this.camera.fov * Math.PI) / 360)), pitch: F.pitch };
  }

  resize() {
    const c = this.renderer.domElement; const w = c.clientWidth || window.innerWidth, h = c.clientHeight || window.innerHeight;
    this.renderer.setSize(w, h, false); this.composer.setSize(w, h);
    this.bloom.resolution.set(Math.max(128, w / 2), Math.max(128, h / 2));
    this.camera.aspect = w / h; if (this.beach) this.beach.layout(w / h < 0.8);
    if (this.manualCamera) this.camera.updateProjectionMatrix(); else this._frame(w, h);
  }

  /**
   * Encuadre automático: Fia entera (o de medio cuerpo) dentro de la zona que la interfaz deja libre.
   * @param {'full'|'bust'} shot
   */
  setShot(shot) { this.shot = shot; this.resize(); }
  /** Píxeles de pantalla tapados arriba/abajo por la interfaz de la app. */
  setInsets({ top = 0, bottom = 0 } = {}) { this.insets = { top, bottom }; this.resize(); }

  _frame(w, h) {
    const a = w / h, cam = this.camera;
    cam.fov = a < 0.8 ? 30 : 24;
    cam.updateProjectionMatrix();
    // caja que debe verse (metros): cuerpo entero con brazos abiertos, o busto
    const box = this.shot === 'bust' ? { y0: 0.9, y1: 1.7, w: 0.78 } : { y0: -0.04, y1: 1.72, w: 1.15 };
    const free = Math.max(0.35, (h - this.insets.top - this.insets.bottom) / h);
    const H = Math.max((box.y1 - box.y0) / free, box.w / a); // alto visible total en el plano de Fia
    const d = H / (2 * Math.tan((cam.fov * Math.PI) / 360));
    const bh = box.y1 - box.y0;
    // la caja queda centrada en la zona libre (si sobra alto porque manda el ancho)
    const yb = box.y0 - (free * H - bh) / 2 - (this.insets.bottom / h) * H;
    const yc = yb + H / 2;
    this._camGoal.tgt.set(0, yc, 0);
    this._camGoal.pos.set(0, yc + 0.06 * H, d);
    if (this._camSnap) { cam.position.copy(this._camGoal.pos); this.target.copy(this._camGoal.tgt); this._base = null; this._camSnap = false; }
    if (this.panels) {
      for (const [m, x0] of this.panels) {
        const half = Math.tan((cam.fov * Math.PI) / 360) * a * (d - m.position.z); // medio ancho visible en ese plano
        const k = Math.min(1, half / 1.75);
        m.scale.setScalar(Math.max(0.62, k));
        m.position.x = Math.sign(x0) * Math.min(Math.abs(x0), half - 0.5 * m.scale.x * m.geometry.parameters.width - 0.06);
      }
    }
  }

  /** Bucle principal. fn(dt, t) se llama antes de dibujar cada cuadro. */
  start(fn) {
    const loop = () => {
      this._raf = requestAnimationFrame(loop);
      this.timer.update();
      this.step(Math.min(this.timer.getDelta(), 1 / 20), this.timer.getElapsed(), fn);
    };
    loop();
  }

  /**
   * Un cuadro: actualiza (fn), mueve la cámara y dibuja. Sirve también para renderizar video
   * cuadro a cuadro con un paso fijo (sin start), p. ej. stage.step(1 / 30, t, fn).
   */
  step(dt, t, fn, draw = true) {
    this.renderer.info.reset();
    fn && fn(dt, t);
    for (const f of this.onUpdate) f(dt, t);
    if (this.beach && this.sceneName === 'beach') this.beach.update(dt, t, this.camera, this.seat && this.seat.visible ? this.seatBox : null);
    if (this.dust) this.dust.rotation.y = Math.sin(t * 0.05) * 0.08;
    if (this.rings) this.rings.forEach((m, i) => (m.material.opacity = 0.65 + 0.3 * Math.sin(t * 1.4 + i * 1.7)));
    // la cámara se desliza al nuevo encuadre (cambio de plano o de interfaz)
    if (!this.manualCamera) {
      const k = 1 - Math.exp(-dt * 4), kf = 1 - Math.exp(-dt * 12);
      const o = this.orbit, c = o ? { ...o.center() } : { x: 0, z: 0 }, m = (this._lead ||= { x: c.x, z: c.z, vx: 0, vz: 0 }); // la cámara acompaña a Fia si se mueve
      if (dt > 0) for (const a of ['x', 'z']) { // y se adelanta un poco según su velocidad: al correr no se queda atrás
        const v = 'v' + a; m[v] += (THREE.MathUtils.clamp((c[a] - m[a]) / dt, -2.5, 2.5) - m[v]) * (1 - Math.exp(-dt * 8)); m[a] = c[a]; c[a] += m[v] / 12;
      }
      if (o && o.on) {
        const T = o.to; if (this._orbiting()) o.goal = o.to = null;
        if (o.goal != null) { o.yaw += (o.goal - o.yaw) * k; if (Math.abs(o.goal - o.yaw) < 0.003) o.goal = null; }
        else if (!this._orbiting()) { o.yaw += o.vy; o.pitch += o.vp; const f = Math.exp(-dt * 6); o.vy *= f; o.vp *= f; }
        if (o.to) { o.pan.x -= o.pan.x * k; o.pan.z -= o.pan.z * k; o.pan.y += (T.y - o.pan.y) * k; o.dist += (T.dist - o.dist) * k; o.pitch += (T.pitch - o.pitch) * k; if (Math.abs(T.y - o.pan.y) + Math.abs(T.dist - o.dist) < 0.004) o.to = null; }
        this._orbitLimits(); o.cx += (c.x - o.cx) * kf; o.cz += (c.z - o.cz) * kf; o.was = true;
        this.target.set(o.pan.x + o.cx, o.pan.y, o.pan.z + o.cz); const q = Math.cos(o.pitch) * o.dist;
        this.camera.position.set(this.target.x + Math.sin(o.yaw) * q, this.target.y + Math.sin(o.pitch) * o.dist, this.target.z + Math.cos(o.yaw) * q);
      } else {
        const g = this._camGoal, B = (this._base ||= { pos: g.pos.clone(), tgt: g.tgt.clone(), x: 0, z: 0 }), keep = (v, f, m) => v - Math.min(m, Math.max(-m, v * f)); // se queda un poco atrás, sin perderla de vista
        if (o && o.was) { o.was = false; B.x = this.target.x; B.z = this.target.z; B.pos.copy(this.camera.position); B.pos.x -= B.x; B.pos.z -= B.z; B.tgt.set(0, this.target.y, 0); } // viene de la cámara libre
        B.pos.lerp(g.pos, k); B.tgt.lerp(g.tgt, k); B.x += (keep(c.x, 0.25, 0.1) - B.x) * kf; B.z += (keep(c.z, 0.4, 0.32) - B.z) * kf;
        this.camera.position.set(B.pos.x + B.x, B.pos.y, B.pos.z + B.z); this.target.set(B.tgt.x + B.x, B.tgt.y, B.tgt.z + B.z);
        this.camera.position.y = Math.max(this.minCamY, this.camera.position.y);
      }
    }
    this.camera.lookAt(this.target);
    // las luces acompañan a la cámara: por detrás Fia se ve igual de iluminada que de frente
    if (this.orbit || this.freeLights) this.lights.rotation.y = Math.atan2(this.camera.position.x - this.target.x, this.camera.position.z - this.target.z);
    // solo avanzar (p. ej. para llegar rápido a un cuadro al renderizar por partes): las matrices se
    // actualizan igual que al dibujar, así la física sigue idéntica
    if (!draw) { this.scene.updateMatrixWorld(); return; }
    this.composer.render(dt);
    this._tune(dt, t);
  }

  /** Cámara manual (videos): posición, punto al que mira y apertura en grados. Desactiva el encuadre automático. */
  setCamera(pos, target, fov) {
    this.manualCamera = true;
    this.camera.position.copy(pos); this.target.copy(target);
    if (fov && fov !== this.camera.fov) { this.camera.fov = fov; this.camera.updateProjectionMatrix(); }
  }

  /** Mantiene los cuadros por segundo: baja la calidad por pasos si el teléfono no llega y la resolución vuelve a subir si sobra. */
  _tune(dt, t) {
    this._ft.push(dt);
    if (!this.opts.adaptive) { if (t - this._lastTune >= 2) { this._lastTune = t; this.fps = this._ft.length / this._ft.reduce((a, b) => a + b, 0); this._ft = []; } return; }
    if (t - this._lastTune < 2) return;
    this._lastTune = t;
    const avg = this._ft.reduce((a, b) => a + b, 0) / this._ft.length; this._ft = [];
    this.fps = 1 / avg;
    const target = 1 / this.opts.targetFps, top = Math.min(window.devicePixelRatio || 1, this.opts.maxPixelRatio);
    if (avg > target * 1.25) {
      if (this.pixelRatio > 1.5) this.pixelRatio = Math.max(1.5, this.pixelRatio - 0.25);
      else if (this.samples) return this._setSamples(0);
      else if (this.pixelRatio > 1) this.pixelRatio = Math.max(1, this.pixelRatio - 0.25);
      else { this.bloom.enabled = false; return; }
    } else if (avg < target * 0.8 && this.pixelRatio < top) this.pixelRatio = Math.min(this.pixelRatio + 0.25, top);
    else return;
    this.renderer.setPixelRatio(this.pixelRatio); this.composer.setPixelRatio(this.pixelRatio);
    this.resize();
  }
  _setSamples(n) { this.samples = n; for (const r of [this.composer.renderTarget1, this.composer.renderTarget2]) { r.samples = n; r.dispose(); } }

  stats() {
    const i = this.renderer.info;
    return { fps: this.fps ? Math.round(this.fps) : 0, drawCalls: i.render.calls, triangles: i.render.triangles, pixelRatio: this.pixelRatio, bloom: this.bloom.enabled };
  }
}

function roundRect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
