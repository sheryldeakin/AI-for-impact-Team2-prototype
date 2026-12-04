// Pilot 5: bundle the line-art-animation library's ink and motion modules with our scene.
//
// usage: node explainer/pilot/make_lineart.js <path to a checkout of line-art-animation>
// Reads lib/ink.ts and lib/motion.ts from the checkout, removes the TypeScript types and the
// export keywords, appends lineart_scene.js, and writes lineart.html beside this file: one
// fragment (a stage element, a style rule and a module script) that build_gallery.py embeds.
// The library is MIT licensed; its notice is kept at the top of the script.
const fs = require('node:fs');
const path = require('node:path');
const { stripTypeScriptTypes } = require('node:module');

const src = process.argv[2];
const name = process.argv[3] || 'lineart';   // lineart or hybrid: reads <name>_scene.js, writes <name>.html
if (!src || !fs.existsSync(path.join(src, 'lib', 'ink.ts'))) {
  console.error('not built: give the path to a checkout of line-art-animation');
  process.exit(1);
}
const holder = fs.readFileSync(path.join(src, 'LICENSE'), 'utf8').split('\n').find((l) => l.startsWith('Copyright'));
if (!holder) { console.error('not built: no copyright line in the LICENSE'); process.exit(1); }
const mod = (name) => stripTypeScriptTypes(fs.readFileSync(path.join(src, 'lib', name), 'utf8'), { mode: 'strip' })
  .replace(/^export /gm, '')
  .replace(/^declare global[^\n]*$/gm, '');
const code = [mod('ink.ts'), mod('motion.ts'), fs.readFileSync(path.join(__dirname, name + '_scene.js'), 'utf8')].join('\n');
if (/^\s*(import|export)\s/m.test(code)) { console.error('not built: an import or export is left in the bundle'); process.exit(1); }
if (code.includes('</script')) { console.error('not built: the bundle would close its own script tag'); process.exit(1); }
const out = '<div id="' + name + '-stage" style="width:100%;height:100%"></div>'
  + '<style>#' + name + '-stage svg{display:block;width:100%;height:100%}#' + name + '-stage .pp{fill:var(--paper)}</style>'
  + '<script type="module">\n/* Drawing primitives and motion from line-art-animation, MIT License. ' + holder.trim() + ' */\n' + code + '\n</script>';
fs.writeFileSync(path.join(__dirname, name + '.html'), out);
console.log('wrote ' + name + '.html, ' + out.length + ' bytes');
