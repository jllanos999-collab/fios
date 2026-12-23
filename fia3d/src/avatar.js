// Carga de los modelos de Fia (uno por conjunto de ropa) y API pública del componente.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
import { Stage, SCENES } from './stage.js';
import { FiaAnimator, GESTURES, EXPRESSIONS } from './animator.js';
import { STANCES } from './body.js';
import { FiaCloth } from './cloth.js';
import { tuneMaterials, applyLook, LOOK } from './materials.js';

const LOOK_CALM = 0.22; // parte del impulso que llega al pelo (0 = nada, 1 = todo)
/** Conjuntos de ropa: archivo del modelo, nombre y altura mínima de la cámara (con falda, siempre se mira desde arriba). */
export const OUTFITS = { uniform: { file: 'fia.vrm', label: 'Uniforme', camY: 0.8 }, beach: { file: 'fia-playa.vrm', label: 'Playa', camY: 0.4 } };
export { GESTURES, EXPRESSIONS, LOOK, STANCES, SCENES };

/**
 * Crea a Fia dentro de un <canvas>.
 * @param {HTMLCanvasElement} canvas
 * @param {{model?: string, models?: Record<string,string>, outfit?: string, scene?: string, poses?: string, onProgress?: (f:number)=>void, stage?: object, manual?: boolean}} opts
 *   model: dirección del uniforme · models: direcciones por conjunto ({uniform, beach}) · outfit/scene: con qué ropa y dónde empieza
 * @returns {Promise<FiaAvatar>}
 */
export async function createFia(canvas, opts = {}) {
  const base = opts.base || new URL('.', import.meta.url).href, stage = new Stage(canvas, opts.stage), urls = {};
  for (const [k, o] of Object.entries(OUTFITS)) urls[k] = (opts.models && opts.models[k]) || (k === 'uniform' && opts.model) || base + o.file;
  const first = opts.outfit || 'uniform', posesP = fetch(opts.poses || base + 'poses.json').then((r) => r.json());
  const fia = new FiaAvatar(stage, urls); const [body, poses] = await Promise.all([fia._load(first, opts.onProgress), posesP]);
  fia._wear(first, body, poses); if (opts.scene) fia.setScene(opts.scene);
  // manual: sin bucle propio; quien la usa llama fia.step(dt) (render de video cuadro a cuadro)
  if (!opts.manual) stage.start(fia._tick);
  return fia;
}

export class FiaAvatar {
  constructor(stage, urls) {
    this.stage = stage; this.urls = urls; this.bodies = {}; this.outfit = null;
    stage.onScene = (S) => { LOOK.sceneRim = S.rim; LOOK.sceneSkin = S.skin; for (const b of Object.values(this.bodies)) if (b.looks) applyLook(b.looks); };
    stage.onScene(SCENES[stage.sceneName]);
    this._tick = (dt) => {
      const { anim, vrm, cloth } = this; anim.update(dt);
      const b = anim.body; stage.setSeat(b.seatK, vrm.scene.position, b.yaw); cloth.seat = b.seatK > 0.3 ? stage.seatBox : null; // la ropa se apoya en el asiento
      this._follow(dt); vrm.update(dt); cloth.update(dt);
    };
  }

  // ---------------------------------------------------------------- ropa
  _load(name, onProgress) {
    return (this.bodies[name] ||= { ready: this._fetch(name, onProgress).catch((e) => { delete this.bodies[name]; throw e; }) }).ready;
  }
  async _fetch(name, onProgress) {
    const loader = new GLTFLoader(); loader.register((p) => new VRMLoaderPlugin(p));
    const gltf = await loader.loadAsync(this.urls[name], (e) => onProgress && e.total && onProgress(Math.min(1, e.loaded / e.total))), vrm = gltf.userData.vrm;
    VRMUtils.removeUnnecessaryVertices(gltf.scene); VRMUtils.combineSkeletons(gltf.scene); vrm.scene.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
    // cabeza un poco más grande (proporción anime, igual que en los renders)
    const head = vrm.humanoid.getRawBoneNode('head'); if (head) head.scale.setScalar(1.06);
    for (const b of Object.values(this.bodies)) if (b.vrm) shareTextures(vrm, b.vrm); // piel, cara y pelo son iguales: una sola copia en la memoria del teléfono
    const body = this.bodies[name]; body.vrm = vrm; body.looks = tuneMaterials(vrm); return body;
  }
  _wear(name, body, poses) {
    const { stage } = this, old = this.vrm, vrm = body.vrm; if (old) stage.scene.remove(old.scene);
    this.outfit = name; this.vrm = vrm; this.looks = body.looks; stage.minCamY = OUTFITS[name].camY; stage.scene.add(vrm.scene); applyLook(body.looks);
    if (!this.anim) this.anim = new FiaAnimator(vrm, poses, stage.camera); else { this.anim.rebind(vrm); vrm.scene.position.copy(old.scene.position); vrm.scene.rotation.copy(old.scene.rotation); }
    if (!body.cloth) { // en su pose de reposo: la tela y el pelo miden de ahí sus formas
      const p = vrm.scene.position.clone(), r = vrm.scene.rotation.y; vrm.scene.position.set(0, 0, 0); vrm.scene.rotation.y = 0; body.cloth = new FiaCloth(vrm); vrm.scene.position.copy(p); vrm.scene.rotation.y = r;
    }
    this.cloth = body.cloth; stage.setBody(vrm); this._calm(vrm);
  }
  /** Cambia de ropa: 'uniform' o 'beach'. La primera vez descarga ese modelo. Fia sigue con la misma pose, gesto y voz. */
  async setOutfit(name, onProgress) {
    if (!OUTFITS[name]) return; this._want = name; if (name === this.outfit) return; const body = await this._load(name, onProgress); if (this._want !== name || this.outfit === name) return;
    this._wear(name, body); this._settle();
  }
  /** Tela y pelo en reposo en el lugar y la pose actuales (tras cambiar de ropa o de sitio). */
  _settle() { this.anim.update(0); this._follow(0, true); this.vrm.update(0); this.vrm.scene.updateMatrixWorld(true); if (this.vrm.springBoneManager) this.vrm.springBoneManager.reset(); this.cloth.reset(); }
  /** Cambia de escenario: 'studio' o 'beach'. */
  setScene(name) {
    this.stage.setScene(name); const b = this.anim.body, B = this.stage.sceneName === 'beach' ? this.stage.beach : null; b.around = B ? (p, d) => B.steer(p, d) : null; b.limit = B ? 99 : 1.25;
    const p = b.scenePos(); if (!B && Math.hypot(p.x, p.z) > 1.25) { b.place(); this._settle(); } // el estudio es pequeño: vuelve al centro
  }

  // pelo y corbata: sienten solo una parte del impulso al saltar, correr o girar (si no, salen disparados)
  _calm(vrm) {
    const anim = this.anim, calm = (this.calm ||= this.stage.scene.add(new THREE.Object3D()) && this.stage.scene.children.at(-1)), headB = vrm.humanoid.getRawBoneNode('head'), hipB = vrm.humanoid.getRawBoneNode('hips'), hd = new THREE.Vector3(), hp = new THREE.Vector3(), lag = new THREE.Vector3(); let lagYaw = 0, first = true, headUp = 0;
    this._follow = (dt, snap) => {
      vrm.humanoid.update(); hipB.updateWorldMatrix(true, false); headB.updateWorldMatrix(true, false); hp.setFromMatrixPosition(hipB.matrixWorld); const yaw = anim.body.yaw;
      hd.setFromMatrixPosition(headB.matrixWorld); if (first) headUp = hd.y - hp.y; hd.y -= headUp; hp.lerp(hd, anim.body.mix); // al caminar y correr, el pelo va con la cabeza
      if (first || snap || hp.distanceTo(lag) > 1) { lag.copy(hp); lagYaw = yaw; first = false; }
      const k = 1 - Math.exp(-dt / 0.1); lag.lerp(hp, k); let d = yaw - lagYaw; d -= 2 * Math.PI * Math.round(d / (2 * Math.PI)); lagYaw += d * k; d *= 1 - k;
      calm.position.copy(hp).lerp(lag, LOOK_CALM); calm.rotation.y = yaw - d * LOOK_CALM; calm.updateMatrixWorld();
    };
    this._follow(0); const sm = vrm.springBoneManager; if (!sm) return;
    for (const j of sm.joints) if (!/Bust/.test(j.bone.name)) j.center = calm; vrm.scene.updateMatrixWorld(true); sm.reset();
  }

  /** Plano rápido: face, bust, legs, shoes; sin nombre vuelve al cuerpo entero de frente. */
  focus(name) { name ? this.stage.focus(name) : this.stage.resetCamera(); }
  /** Gesto: wave, explain, point, think, surprise, cheer, heart, peace, summer, selfie, present, pointSide */
  play(gesture, opts) { return this.anim.play(gesture, opts); }
  /** Postura de piernas: base, relax, relaxR, crossed, tiptoe, kickback, lean, crouch, sit. */
  stance(name, dur) { this.anim.body.setStance(name, dur); }
  /** Camina o corre hacia una dirección del escenario: {x, z, run, inPlace, strafe}. z+ = hacia la cámara. */
  move(o) { this.anim.body.move(o); }
  stop() { this.anim.body.stop(); }
  /** Se gira dando pasitos: 0 = de frente, 90 = hacia la derecha de la pantalla, 180 = de espaldas. */
  turnTo(deg) { this.anim.body.turnTo(deg); }
  /** Acciones: jump({height, turns}), spin(vueltas), dance(tiempos). Devuelven una promesa. */
  jump(o) { return this.anim.body.jump(o); }
  spin(n) { return this.anim.body.spin(n); }
  dance(n) { return this.anim.body.dance(n); }
  /** Vuelve caminando al centro y se pone de frente. */
  home() { this.anim.body.home(); }
  /** Expresión de la app: neutral, happy, wink, think, concern, surprise */
  setExpression(name) { this.anim.setExpression(name); this.anim._faceLock = 0; }
  /** Habla sin audio (la boca sigue el texto). */
  say(text, opts) { return this.anim.say(text, opts); }
  /** Habla con tiempos exactos por letra (ElevenLabs with-timestamps). */
  sayAligned(alignment, opts) { return this.anim.sayAligned(alignment, opts); }
  /** Avanza dt segundos y dibuja (solo con createFia(..., {manual: true})); draw=false solo avanza. */
  step(dt, { draw = true } = {}) { this._t = (this._t || 0) + dt; this.stage.step(dt, this._t, this._tick, draw); }
  /** Habla con audio real: un <audio> que ya está sonando (p. ej. voz de ElevenLabs). */
  attachAudio(el) { return this.anim.attachAudio(el); }
  /** Respuesta completa de la API de Fia ({reply, expression}): cara + gesto + boca. */
  react({ reply = '', expression = 'neutral' } = {}) {
    const g = { happy: 'cheer', surprise: 'surprise', think: 'think', wink: 'peace', concern: 'heart' }[expression] || 'explain';
    this.setExpression(expression);
    this.play(g, { face: expression });
    return this.say(reply);
  }
  set look(v) { Object.assign(LOOK, v); applyLook(this.looks); }
  stats() { return this.stage.stats(); }
}

/** Reutiliza en el modelo nuevo las texturas iguales que ya tiene el otro (mismo material y tamaño) y libera las repetidas. */
function shareTextures(vrm, other) {
  const keys = ['map', 'normalMap', 'emissiveMap', 'shadeMultiplyTexture', 'shadingShiftTexture', 'matcapTexture', 'rimMultiplyTexture', 'outlineWidthMultiplyTexture', 'uvAnimationMaskTexture'];
  const each = (v, f) => v.scene.traverse((o) => { if (o.isMesh) for (const m of Array.isArray(o.material) ? o.material : [o.material]) for (const k of keys) if (m[k]) f(m, k, m[k]); });
  const seen = new Map(), gone = new Set(), kept = new Set(); each(other, (m, k, t) => { if (!m.name.startsWith('Fia_')) seen.set(m.name + k, t); });
  each(vrm, (m, k, t) => { const s = seen.get(m.name + k); if (s && s !== t && s.image && t.image && s.image.width === t.image.width && s.image.height === t.image.height) { m[k] = s; gone.add(t); } });
  each(vrm, (m, k, t) => kept.add(t).add(t.image)); for (const t of gone) if (!kept.has(t)) { t.dispose(); if (t.image.close && !kept.has(t.image)) t.image.close(); }
}
