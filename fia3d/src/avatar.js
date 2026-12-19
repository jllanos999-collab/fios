// Carga del VRM de Fia y API pública del componente.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from '@pixiv/three-vrm';
import { Stage } from './stage.js';
import { FiaAnimator, GESTURES, EXPRESSIONS } from './animator.js';
import { tuneMaterials, applyLook, LOOK } from './materials.js';

export { GESTURES, EXPRESSIONS, LOOK };

/**
 * Crea a Fia dentro de un <canvas>.
 * @param {HTMLCanvasElement} canvas
 * @param {{model?: string, poses?: string, onProgress?: (f:number)=>void, stage?: object}} opts
 * @returns {Promise<FiaAvatar>}
 */
export async function createFia(canvas, opts = {}) {
  const base = opts.base || new URL('.', import.meta.url).href;
  const stage = new Stage(canvas, opts.stage);
  const loader = new GLTFLoader();
  loader.register((p) => new VRMLoaderPlugin(p));
  const [gltf, poses] = await Promise.all([
    loader.loadAsync(opts.model || base + 'fia.vrm', (e) => opts.onProgress && e.total && opts.onProgress(e.loaded / e.total)),
    fetch(opts.poses || base + 'poses.json').then((r) => r.json()),
  ]);
  const vrm = gltf.userData.vrm;
  VRMUtils.removeUnnecessaryVertices(gltf.scene);
  VRMUtils.combineSkeletons(gltf.scene);
  vrm.scene.traverse((o) => { if (o.isMesh) o.frustumCulled = false; });
  // cabeza un poco más grande (proporción anime, igual que en los renders)
  const head = vrm.humanoid.getRawBoneNode('head'); if (head) head.scale.setScalar(1.06);
  stage.scene.add(vrm.scene);
  const looks = tuneMaterials(vrm);
  const anim = new FiaAnimator(vrm, poses, stage.camera);
  const fia = new FiaAvatar(stage, vrm, anim, looks);
  fia._tick = (dt) => { anim.update(dt); vrm.update(dt); };
  // manual: sin bucle propio; quien la usa llama fia.step(dt) (render de video cuadro a cuadro)
  if (!opts.manual) stage.start(fia._tick);
  return fia;
}

export class FiaAvatar {
  constructor(stage, vrm, anim, looks) { this.stage = stage; this.vrm = vrm; this.anim = anim; this.looks = looks; }
  /** Gesto: wave, explain, point, think, surprise, cheer, heart, peace, selfie, present, pointSide */
  play(gesture, opts) { return this.anim.play(gesture, opts); }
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
