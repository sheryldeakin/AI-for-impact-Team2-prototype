// Copy the two modules we use from the line-art-animation library into explainer/live-lib.js.
//
// usage: node explainer/vendor_live_lib.js <path to a checkout of line-art-animation>
// Run once, and again only to take a newer version of the library. It reads lib/ink.ts and
// lib/motion.ts, removes the TypeScript types and the export keywords so the result is plain
// JavaScript that can sit in a page's module script, and writes live-lib.js with the library's
// MIT license notice at the top. The builders read live-lib.js, never the checkout.
const fs = require('node:fs');
const path = require('node:path');
const { stripTypeScriptTypes } = require('node:module');

const src = process.argv[2];
if (!src || !fs.existsSync(path.join(src, 'lib', 'ink.ts'))) {
  console.error('not written: give the path to a checkout of line-art-animation');
  process.exit(1);
}
const license = fs.readFileSync(path.join(src, 'LICENSE'), 'utf8').trim();
if (!/^MIT License/.test(license) || !/Copyright/.test(license)) { console.error('not written: the LICENSE is not the MIT text with a copyright line'); process.exit(1); }
const mod = (file) => stripTypeScriptTypes(fs.readFileSync(path.join(src, 'lib', file), 'utf8'), { mode: 'strip' })
  .replace(/^export /gm, '')
  .replace(/^declare global[^\n]*$/gm, '');
const code = mod('ink.ts') + '\n' + mod('motion.ts');
if (/^\s*(import|export)\s/m.test(code) || code.includes('</script')) { console.error('not written: an import, an export or a closing script tag is left'); process.exit(1); }
const head = '/* live-lib.js: drawing and motion helpers from line-art-animation (lib/ink.ts and lib/motion.ts),\n   types removed. Written by vendor_live_lib.js; do not edit by hand.\n\n'
  + license.split('\n').map((l) => '   ' + l).join('\n') + '\n*/\n';
fs.writeFileSync(path.join(__dirname, 'live-lib.js'), head + code);
console.log('wrote live-lib.js, ' + (head + code).length + ' bytes');
