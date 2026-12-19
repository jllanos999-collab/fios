// Empaqueta el componente en dos archivos que GitHub Pages sirve tal cual (sin servidor ni npm en el celular):
//   fia3d-lib.js  el componente (three.js + three-vrm + src/), para usarlo dentro de la app
//   fia3d.js      la página de prueba (index.html), que importa fia3d-lib.js
import { build } from 'esbuild';
const common = { bundle: true, format: 'esm', minify: true, target: 'es2020', legalComments: 'eof', logLevel: 'info' };
await build({ ...common, entryPoints: ['src/index.js'], outfile: 'fia3d-lib.js' });
const useLib = {
  name: 'use-lib',
  setup(b) { b.onResolve({ filter: /^\.\/avatar\.js$/ }, () => ({ path: './fia3d-lib.js', external: true })); },
};
await build({ ...common, entryPoints: ['src/main.js'], outfile: 'fia3d.js', plugins: [useLib] });
