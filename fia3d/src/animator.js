// Controlador de animación: poses de gestos con transiciones suaves + capa "viva" procedural
// (respiración, balanceo, parpadeo, mirada) + expresiones + lip-sync.
import * as THREE from 'three';
import { LipSync } from './lipsync.js';
import { FiaBody } from './body.js';

// gestos: secuencias de poses [segundos, pose]; terminan volviendo a 'idle'
export const GESTURES = {
  wave: [[0, 'wave_a'], [0.32, 'wave_b'], [0.64, 'wave_a'], [0.96, 'wave_b'], [1.28, 'wave_a'], [1.6, 'wave_b'], [1.92, 'wave_a']],
  explain: [[0, 'explain_a'], [1.3, 'explain_b'], [2.6, 'explain_a']],
  heart: [[0, 'heart'], [1.8, 'heart']],
  point: [[0, 'point'], [2.2, 'point']],
  think: [[0, 'think'], [2.6, 'think']],
  surprise: [[0, 'surprise'], [1.1, 'surprise']],
  cheer: [[0, 'cheer'], [0.45, 'cheer'], [1.6, 'cheer']],
  peace: [[0, 'peace'], [2.2, 'peace']],
  summer: [[0, 'summer'], [4.5, 'summer']], // la V junto a la cara, como en la imagen de la playa
  selfie: [[0, 'selfie'], [2.6, 'selfie']],
  // presentar con la mano abierta y señalar de lado (hacia la derecha de la pantalla: ahí va el teléfono en los tutoriales)
  present: [[0, 'present'], [2.0, 'present']],
  pointSide: [[0, 'point_side'], [1.8, 'point_side']],
};

// expresiones de la app (worker.js -> expression) -> expresiones del VRM con su peso
export const EXPRESSIONS = {
  neutral: { smileSoft: 0.35 },
  happy: { fiaHappy: 1.0 },
  wink: { fiaWink: 1.0 },
  think: { think: 0.9 },
  concern: { concern: 0.85 },
  surprise: { surprised: 0.9 },
};
// expresión que acompaña a cada gesto si no se pide otra
const GESTURE_FACE = { wave: 'happy', cheer: 'happy', surprise: 'surprise', think: 'think', peace: 'wink', summer: 'wink', selfie: 'wink', heart: 'happy' };
// hacia dónde mira en cada pose (metros, sumados a la posición de la cámara)
const LOOK_OFFSET = { point: [1.2, 0, 0], think: [0, 0.6, 0], present: [0.9, -0.15, 0], point_side: [1.1, -0.2, 0] };

const ease = (u) => u * u * (3 - 2 * u);
const _q = new THREE.Quaternion(), _e = new THREE.Euler(), _qa = new THREE.Quaternion(), _qb = new THREE.Quaternion();

export class FiaAnimator {
  constructor(vrm, poses, camera) {
    this.vrm = vrm; this.poses = poses; this.h = vrm.humanoid;
    this.bones = Object.keys(this.h.humanBones);
    this.cur = {}; this.from = {}; this.to = {};
    for (const b of this.bones) { this.cur[b] = new THREE.Quaternion(); this.from[b] = new THREE.Quaternion(); this.to[b] = new THREE.Quaternion(); }
    this.blendT = 1; this.blendDur = 0.5;
    this.seq = null; this.seqT = 0; this.seqName = null; this.queue = [];
    this.face = { cur: {}, target: {} }; this.exprName = 'neutral'; this._faceLock = 0;
    this.blink = { next: 1.5, t: -1 };
    this.lip = new LipSync(); this.body = new FiaBody(vrm, poses); this.gestW = 0;
    this.t = 0;
    // mirada: sigue a la cámara con pequeños saltos de ojos
    this.lookTarget = new THREE.Object3D(); this.camera = camera; this.sacc = new THREE.Vector3(); this.saccNext = 0;
    if (vrm.lookAt) { vrm.lookAt.target = this.lookTarget; vrm.lookAt.autoUpdate = true; }
    this.setPose('idle', 0);
    this.setExpression('neutral', 0);
  }

  /** Cambio de ropa: el mismo estado (pose, gesto, voz, cara) pasa a otro modelo con el mismo esqueleto. */
  rebind(vrm) {
    this.vrm = vrm; this.h = vrm.humanoid; this.body.rebind(vrm); if (vrm.lookAt) { vrm.lookAt.target = this.lookTarget; vrm.lookAt.autoUpdate = true; }
  }

  // ---------------------------------------------------------------- poses
  _poseQ(name, b, out) {
    const p = this.poses[name] && this.poses[name][b];
    return p ? out.set(p[0], p[1], p[2], p[3]) : out.identity();
  }

  setPose(name, dur = 0.5) {
    for (const b of this.bones) { this.from[b].copy(this.cur[b]); this._poseQ(name, b, this.to[b]); }
    this.blendT = dur > 0 ? 0 : 1; this.blendDur = Math.max(dur, 1e-3); this.poseName = name;
  }

  /** Reproduce un gesto (wave, explain, point, think, surprise, cheer, heart, peace, selfie). */
  play(name, { face, hold } = {}) {
    if (!GESTURES[name]) return Promise.resolve();
    // hold: segundos que se mantiene la última pose (para alargar un gesto mientras habla)
    const g = GESTURES[name], last = g[g.length - 1];
    this.seq = hold ? [...g.slice(0, -1), [Math.max(last[0], hold), last[1]]] : g; this.seqName = name; this.seqT = 0; this.seqStep = -1;
    const f = face || GESTURE_FACE[name];
    if (f) { this.setExpression(f); this._faceLock = this.seq[this.seq.length - 1][0] + 0.8; }
    return new Promise((res) => (this._seqDone = res));
  }

  _updateSeq(dt) {
    if (!this.seq) return;
    this.seqT += dt;
    const s = this.seq;
    while (this.seqStep + 1 < s.length && this.seqT >= s[this.seqStep + 1][0]) {
      this.seqStep++;
      const nxt = s[this.seqStep + 1];
      const dur = this.seqStep === 0 ? 0.45 : Math.min(0.5, nxt ? nxt[0] - s[this.seqStep][0] : 0.35);
      if (s[this.seqStep][1] !== this.poseName || this.seqStep === 0) this.setPose(s[this.seqStep][1], dur);
    }
    if (this.seqT > s[s.length - 1][0] + 0.5) {
      this.seq = null; this.setPose('idle', 0.7);
      if (this._seqDone) { this._seqDone(); this._seqDone = null; }
    }
  }

  // ---------------------------------------------------------------- expresiones
  /** Expresión de la app: neutral, happy, wink, think, concern, surprise (o un nombre del VRM). */
  setExpression(name, fade = 0.25) {
    const m = EXPRESSIONS[name] || { [name]: 1 };
    this.exprName = name; this.face.target = { ...m }; this.face.fade = fade;
    for (const k of Object.keys(this.face.cur)) if (!(k in m)) this.face.target[k] = 0;
    if (!fade) this.face.cur = { ...this.face.target };
  }

  // ---------------------------------------------------------------- habla
  say(text, opts) { return this.lip.say(text, opts); }
  sayAligned(al, opts) { return this.lip.sayAligned(al, opts); }
  attachAudio(el) { return this.lip.attachAudio(el); }

  // ---------------------------------------------------------------- cuadro a cuadro
  update(dt) {
    this.t += dt; const t = this.t;
    this._updateSeq(dt);
    if (this._faceLock > 0) { this._faceLock -= dt; if (this._faceLock <= 0 && !this.seq && this.exprName !== 'neutral' && this.autoNeutral !== false) this.setExpression('neutral', 0.5); }

    // mezcla de poses
    if (this.blendT < 1) this.blendT = Math.min(1, this.blendT + dt / this.blendDur);
    const u = ease(this.blendT);
    for (const b of this.bones) this.cur[b].copy(this.from[b]).slerp(this.to[b], u);

    // capa viva
    const talk = this.lip.talking ? 1 : 0;
    const add = (b, x, y, z) => { if (!this.cur[b]) return; _q.setFromEuler(_e.set(x, y, z)); this.cur[b].multiply(_q); };
    const br = Math.sin(t * 2 * Math.PI / 3.6);
    add('spine', 0.012 * br, 0, 0.01 * Math.sin(t * 0.7));
    add('upperChest', 0.018 * br, 0, 0);
    add('hips', 0, 0.025 * Math.sin(t * 0.45), 0.012 * Math.sin(t * 0.6 + 1));
    add('neck', 0.015 * Math.sin(t * 0.9 + 2) + talk * 0.03 * Math.sin(t * 7.5), 0.04 * Math.sin(t * 0.37), 0);
    add('head', talk * 0.025 * Math.sin(t * 5.3 + 1), 0.03 * Math.sin(t * 0.53 + 0.5), 0.02 * Math.sin(t * 0.41));

    // cuerpo entero: piernas con los pies clavados al suelo, caminar, girar, saltar...
    this.gestW += ((this.seq || this.poseName !== 'idle' ? 1 : 0) - this.gestW) * (1 - Math.exp(-dt / 0.15));
    const bounce = this.seq && this.seqName === 'cheer' ? Math.abs(Math.sin(this.seqT * Math.PI * 2.4)) * 0.025 - 0.02 : 0;
    const hipPos = this.body.update(dt, this.cur, this.gestW, bounce + 0.002 * br);

    for (const b of this.bones) {
      const n = this.h.getNormalizedBoneNode(b); if (n) n.quaternion.copy(this.cur[b]);
    }
    const hips = this.h.getNormalizedBoneNode('hips'); if (hips) hips.position.copy(hipPos);

    // mirada
    if (this.camera) {
      if (t > this.saccNext) { this.sacc.set((Math.random() - 0.5) * 0.18, (Math.random() - 0.5) * 0.1, 0); this.saccNext = t + 0.8 + Math.random() * 2.2; }
      this.lookTarget.position.copy(this.camera.position).add(this.sacc);
      const lo = LOOK_OFFSET[this.poseName];
      if (lo) { this.lookTarget.position.x += lo[0]; this.lookTarget.position.y += lo[1]; this.lookTarget.position.z += lo[2]; }
      // de lado o de espaldas no tuerce los ojos: mira hacia donde camina
      const sp = this.vrm.scene.position, a = this.body.yaw, dx = this.lookTarget.position.x - sp.x, dz = this.lookTarget.position.z - sp.z;
      if ((dx * Math.sin(a) + dz * Math.cos(a)) / (Math.hypot(dx, dz) || 1) < 0.45) this.lookTarget.position.set(sp.x + Math.sin(a) * 3 + this.sacc.x, 1.35 + this.sacc.y, sp.z + Math.cos(a) * 3);
      if (this.gaze) this.lookTarget.position.add(this.gaze); // mirada extra pedida desde fuera (p. ej. mirar el teléfono)
    }

    // expresiones (fundido)
    const em = this.vrm.expressionManager;
    const fk = this.face.fade ? 1 - Math.exp(-dt / Math.max(0.05, this.face.fade) * 3) : 1;
    for (const [k, v] of Object.entries(this.face.target)) {
      const c = this.face.cur[k] || 0; this.face.cur[k] = c + (v - c) * fk;
    }
    if (em) {
      for (const [k, v] of Object.entries(this.face.cur)) if (em.getExpression(k)) em.setValue(k, v);
      // parpadeo
      const eyesBusy = (this.face.cur.fiaWink || 0) > 0.3 || (this.face.cur.fiaHappy || 0) > 0.3 || (this.face.cur.happy || 0) > 0.5;
      let bl = 0;
      if (this.blink.t >= 0) {
        this.blink.t += dt; const d = 0.16; bl = this.blink.t < d / 2 ? this.blink.t / (d / 2) : Math.max(0, 1 - (this.blink.t - d / 2) / (d / 2));
        if (this.blink.t > d) { this.blink.t = -1; this.blink.next = t + 1.8 + Math.random() * 3.5 + (Math.random() < 0.15 ? -1.5 : 0); }
      } else if (t > this.blink.next && !eyesBusy) this.blink.t = 0;
      em.setValue('blink', eyesBusy ? 0 : bl);
      // boca
      const w = this.lip.update(dt);
      for (const k of ['aa', 'ih', 'ou', 'ee', 'oh']) em.setValue(k, w[k]);
    }
  }
}
