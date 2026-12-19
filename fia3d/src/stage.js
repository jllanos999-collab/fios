// Escenario: render, cámara, luces, fondo Fi.OS, bloom y control automático de rendimiento.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const BLUE = 0x2a8cff;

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
    this.insets = { top: 0, bottom: 0 }; // px tapados por la interfaz (botones, barra de chat)
    this.shot = this.opts.shot; this._camGoal = { pos: new THREE.Vector3(), tgt: new THREE.Vector3() }; this._camSnap = true;

    this._lights();
    if (this.opts.background) this._backdrop();

    this.composer = new EffectComposer(r);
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
    const s = this.scene;
    const key = new THREE.DirectionalLight(0xffffff, 1.55); key.position.set(-0.8, 1.6, 2.2); s.add(key);
    const fill = new THREE.DirectionalLight(0x9cc8ff, 0.35); fill.position.set(1.2, 0.8, 1.5); s.add(fill);
    // contraluz azul eléctrico: marca la silueta (junto con el rim de MToon)
    const back = new THREE.DirectionalLight(0x3a9bff, 1.1); back.position.set(0.4, 1.4, -2.0); s.add(back);
    s.add(new THREE.AmbientLight(0x5c7fc8, 0.55));
    this.key = key;
  }

  _panelTexture(draw, w, h) {
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d'); draw(g, w, h);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
  }

  _backdrop() {
    const s = this.scene;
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
    const floor = new THREE.Mesh(new THREE.CircleGeometry(3.5, 64), new THREE.MeshBasicMaterial({ color: 0x050e26 }));
    floor.rotation.x = -Math.PI / 2; s.add(floor);
    // partículas
    const N = 90, pos = new Float32Array(N * 3);
    for (let i = 0; i < N; i++) { pos[i * 3] = (Math.random() - 0.5) * 4.5; pos[i * 3 + 1] = Math.random() * 2.8; pos[i * 3 + 2] = -1.6 - Math.random() * 0.8; }
    const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    this.dust = new THREE.Points(pg, new THREE.PointsMaterial({ color: new THREE.Color(0x6cc0ff).multiplyScalar(1.6), size: 0.025, transparent: true, opacity: 0.8, depthWrite: false }));
    s.add(this.dust);
  }

  resize() {
    const c = this.renderer.domElement; const w = c.clientWidth || window.innerWidth, h = c.clientHeight || window.innerHeight;
    this.renderer.setSize(w, h, false); this.composer.setSize(w, h);
    this.bloom.resolution.set(Math.max(128, w / 2), Math.max(128, h / 2));
    this.camera.aspect = w / h;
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
    if (this._camSnap) { cam.position.copy(this._camGoal.pos); this.target.copy(this._camGoal.tgt); this._camSnap = false; }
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
    if (this.dust) this.dust.rotation.y = Math.sin(t * 0.05) * 0.08;
    if (this.rings) this.rings.forEach((m, i) => (m.material.opacity = 0.65 + 0.3 * Math.sin(t * 1.4 + i * 1.7)));
    // la cámara se desliza al nuevo encuadre (cambio de plano o de interfaz)
    if (!this.manualCamera) {
      const k = 1 - Math.exp(-dt * 4);
      this.camera.position.lerp(this._camGoal.pos, k); this.target.lerp(this._camGoal.tgt, k);
    }
    this.camera.lookAt(this.target);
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

  /** Mantiene los cuadros por segundo: baja la resolución interna si el teléfono no llega, la sube si sobra. */
  _tune(dt, t) {
    this._ft.push(dt);
    if (!this.opts.adaptive) { if (t - this._lastTune >= 2) { this._lastTune = t; this.fps = this._ft.length / this._ft.reduce((a, b) => a + b, 0); this._ft = []; } return; }
    if (t - this._lastTune < 2) return;
    this._lastTune = t;
    const avg = this._ft.reduce((a, b) => a + b, 0) / this._ft.length; this._ft = [];
    this.fps = 1 / avg;
    const target = 1 / this.opts.targetFps;
    if (avg > target * 1.25) {
      if (this.pixelRatio > 1) this.pixelRatio = Math.max(1, this.pixelRatio - 0.25);
      else if (this.bloom.enabled) this.bloom.enabled = false;
    } else if (avg < target * 0.8 && this.pixelRatio < Math.min(window.devicePixelRatio || 1, this.opts.maxPixelRatio)) {
      this.pixelRatio = Math.min(this.pixelRatio + 0.25, this.opts.maxPixelRatio);
    } else return;
    this.renderer.setPixelRatio(this.pixelRatio); this.composer.setPixelRatio && this.composer.setPixelRatio(this.pixelRatio);
    this.resize();
  }

  stats() {
    const i = this.renderer.info;
    return { fps: this.fps ? Math.round(this.fps) : 0, drawCalls: i.render.calls, triangles: i.render.triangles, pixelRatio: this.pixelRatio, bloom: this.bloom.enabled };
  }
}

function roundRect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
