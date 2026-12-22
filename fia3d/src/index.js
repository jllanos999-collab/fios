// Punto de entrada del componente (fia3d-lib.js): lo que la app de Fi.OS importa.
//   import { createFia } from './fia3d/fia3d-lib.js';
//   const fia = await createFia(canvas);            // carga fia.vrm y poses.json de la misma carpeta
//   fia.react({ reply, expression });               // respuesta del worker: cara + gesto + boca
export { createFia, FiaAvatar, GESTURES, EXPRESSIONS, LOOK, STANCES, OUTFITS, SCENES } from './avatar.js';
export { Stage } from './stage.js';
export { FiaAnimator } from './animator.js';
export { LipSync } from './lipsync.js';
// Piezas de Three.js del mismo paquete, para añadir objetos a la escena de Fia sin cargar otra copia
// (solo estas: exportar todo Three.js haría la librería ~170 KB más pesada).
import { Group, Mesh, PlaneGeometry, ShaderMaterial, MeshBasicMaterial, Texture, Vector3, Quaternion, Color, SRGBColorSpace, LinearFilter } from 'three';
export const THREE = { Group, Mesh, PlaneGeometry, ShaderMaterial, MeshBasicMaterial, Texture, Vector3, Quaternion, Color, SRGBColorSpace, LinearFilter };
