// Pilot 6: our own flat, filled drawing style (the Sarah of people-kit.js, her colours and shapes)
// with the light and the live movement of pilot 5. Plain JavaScript appended after the
// line-art-animation library's ink and motion modules by make_lineart.js; only el, f, run,
// spring, pendulum, pointerWind, wobble, ease and seeded are used from it. Nothing is outlined
// and the ink filter is not applied, so shapes stay as crisp as the rest of the site.
// Room is 600 by 320, floor at y = 270. Sarah is drawn feet on y = 0, facing us, as in our kit.

const W = 600, H = 320, FLOOR = 270, SC = 0.85, SX = 300;
const C = { ink: '#070D45', wall1: '#1B2A7A', wall2: '#0E1A66', floor: '#000F5D', couch: '#34449C', seat: '#4152B0', base: '#2B3A8A', blue: '#8794D6',
  wood: '#CDB48A', woodD: '#A88F66', shelf: '#3B2F22', gold: '#F6D98A', leaf: '#FFF1C7', white: '#FFFFFF', skin: '#E8B793', skinS: '#D39C77', hair: '#5B3A29', pants: '#0B1445' };
const stage = document.querySelector('#hybrid-stage');
const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', preserveAspectRatio: 'xMidYMid slice',
  'aria-label': 'At night, Sarah sits on her couch looking at her phone, worried' });
stage.appendChild(svg);
const defs = el('defs', {}, svg);
const grad = (id, kind, stops, attrs = {}) => { const g = el(kind, Object.assign({ id }, attrs), defs); stops.forEach(([o, c, a]) => el('stop', { offset: o, 'stop-color': c, 'stop-opacity': a }, g)); };
grad('hy-wall', 'linearGradient', [[0, C.wall1, 1], [1, C.wall2, 1]], { x1: 0, y1: 0, x2: 0, y2: 1 });
grad('hy-warm', 'radialGradient', [[0, '#FFD76A', 0.75], [0.55, '#FFD76A', 0.22], [1, '#FFD76A', 0]]);
grad('hy-cool', 'radialGradient', [[0, '#AFC0FF', 0.55], [1, '#AFC0FF', 0]]);
grad('hy-screen', 'radialGradient', [[0, '#FFF1C7', 0.8], [0.5, '#FFF1C7', 0.25], [1, '#FFF1C7', 0]]);

const fill = (parent, colour, d) => { const p = el('path', { fill: colour }, parent); if (d) p.setAttribute('d', d); return p; };
const line = (parent, colour, w, d) => { const p = el('path', { fill: 'none', stroke: colour, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, parent); if (d) p.setAttribute('d', d); return p; };
const rect = (parent, x, y, w, h, colour, rx = 0) => el('rect', { x, y, width: w, height: h, rx, fill: colour }, parent);
const pick = seeded(9);

const room = el('g', {}, svg);
rect(room, 0, 0, W, H, 'url(#hy-wall)');
rect(room, 0, FLOOR, W, H - FLOOR, C.floor);
rect(room, 0, FLOOR - 5, W, 5, '#16236F');

// window: white frame, dark panes, a moon, stars that twinkle
rect(room, 52, 40, 118, 108, C.white, 5);
[[58, 46], [114, 46], [58, 97], [114, 97]].forEach(([x, y]) => rect(room, x, y, 50, 45, '#0B1445', 2));
fill(room, C.leaf, 'M142 56 Q130 64 136 78 Q148 80 154 70 Q144 70 142 56Z');
const stars = [[70, 60], [92, 80], [126, 62], [74, 116], [98, 130], [132, 110], [152, 126]].map(([x, y]) => el('circle', { cx: x, cy: y, r: 1.4, fill: C.white }, room));
rect(room, 44, 148, 134, 7, C.white, 3);
rect(room, 26, 28, 170, 5, C.wood, 2.5);
const curtains = [fill(room, C.blue), fill(room, C.blue)];
const folds = [line(room, '#6F7CC4', 1.5), line(room, '#6F7CC4', 1.5)];
const sway = [pendulum(9, 1.4), pendulum(7, 1.2)];

// picture
rect(room, 350, 54, 62, 46, C.wood, 3);
rect(room, 355, 59, 52, 36, '#2B3A8A', 1);
fill(room, C.blue, 'M355 95 L372 72 L384 84 L394 70 L407 95Z');
el('circle', { cx: 398, cy: 68, r: 4, fill: C.gold }, room);

// bookshelf with coloured spines
rect(room, 486, 62, 104, 208, C.woodD, 4);
rect(room, 492, 68, 92, 196, C.shelf, 2);
const BOOKS = ['#F6D98A', '#8794D6', '#B3261E', '#5E7F73', '#E3E6EF', '#FDB913', '#CDB48A', '#6F7CC4'];
for (let r = 0; r < 4; r++) {
  const bot = 112 + r * 50;
  let x = 495;
  while (x < 574) {
    const w = pick(5, 10), h = pick(24, 40);
    rect(room, f(x), f(bot - h), f(w), f(h), BOOKS[Math.floor(pick(0, BOOKS.length))], 1);
    x += w + 1.2;
  }
  rect(room, 492, bot, 92, 5, C.woodD);
}

// floor lamp
rect(room, 454.5, 122, 3, 148, C.wood);
el('ellipse', { cx: 456, cy: FLOOR, rx: 15, ry: 4, fill: C.wood }, room);
fill(room, C.gold, 'M438 124 L474 124 L466 94 L446 94Z');

// side table and mug
rect(room, 124, 212, 40, 5, C.wood, 2.5);
rect(room, 142.5, 217, 3, 53, C.wood);
el('ellipse', { cx: 144, cy: FLOOR, rx: 12, ry: 3.2, fill: C.wood }, room);
rect(room, 137, 199, 13, 13, C.white, 2);
line(room, C.white, 2, 'M150 202 q6 3 0 7');
const steam = [line(room, C.white, 1.6), line(room, C.white, 1.6)];

// rug and couch
el('ellipse', { cx: SX, cy: 294, rx: 204, ry: 15, fill: '#2B3A8A' }, room);
el('ellipse', { cx: SX, cy: 294, rx: 184, ry: 10.5, fill: 'none', stroke: C.blue, 'stroke-width': 2 }, room);
rect(room, 180, 140, 240, 84, C.couch, 18);
rect(room, 298.5, 150, 3, 48, '#2B3A8A', 1.5);
rect(room, 158, 176, 32, 80, C.couch, 14);
rect(room, 410, 176, 32, 80, C.couch, 14);
rect(room, 186, 194, 228, 46, C.seat, 11);
rect(room, 170, 236, 260, 20, C.base, 6);
rect(room, 184, 256, 8, 14, C.woodD, 2);
rect(room, 408, 256, 8, 14, C.woodD, 2);
el('ellipse', { cx: 374, cy: 184, rx: 24, ry: 17, fill: C.gold, transform: 'rotate(-12 374 184)' }, room);

// light that falls on the room, under Sarah
const under = el('g', { style: 'mix-blend-mode:screen;pointer-events:none' }, svg);
el('circle', { cx: 456, cy: 126, r: 120, fill: 'url(#hy-warm)', opacity: 0.6 }, under);
el('ellipse', { cx: 456, cy: 276, rx: 92, ry: 12, fill: 'url(#hy-warm)', opacity: 0.45 }, under);
el('circle', { cx: 140, cy: 72, r: 78, fill: 'url(#hy-cool)', opacity: 0.5 }, under);
el('ellipse', { cx: 150, cy: 262, rx: 70, ry: 10, fill: 'url(#hy-cool)', opacity: 0.3 }, under);

// Sarah, back to front. Shapes and colours follow people-kit.js; arms and head are driven live.
const fig = el('g', { transform: `translate(${SX} ${FLOOR}) scale(${SC})`, style: 'cursor:pointer' }, svg);
rect(fig, -19, -84, 15, 82, C.pants, 6);
rect(fig, 4, -84, 15, 82, C.pants, 6);
el('ellipse', { cx: -12, cy: -3, rx: 11, ry: 5, fill: C.ink }, fig);
el('ellipse', { cx: 12, cy: -3, rx: 11, ry: 5, fill: C.ink }, fig);
const upper = el('g', {}, fig);
const hairBack = fill(upper, C.hair, 'M-24,-200 Q-30,-232 0,-228 Q30,-232 24,-200 L28,-160 Q16,-162 16,-176 L-16,-176 Q-16,-162 -28,-160 Z');
rect(upper, -6, -178, 12, 22, C.skinS);
fill(upper, C.blue, 'M-30,-162 Q0,-172 30,-162 L33,-92 Q0,-86 -33,-92 Z');
rect(fig, -24, -100, 48, 26, C.pants, 12);
const headG = el('g', {}, upper);
el('circle', { cx: 0, cy: -196, r: 22, fill: C.skin }, headG);
fill(headG, C.hair, 'M-23,-198 Q-22,-224 2,-222 Q22,-221 23,-200 Q12,-214 -2,-212 Q-14,-210 -23,-198Z');
const eyes = [el('ellipse', { rx: 2.4, ry: 2.4, fill: C.ink }, headG), el('ellipse', { rx: 2.4, ry: 2.4, fill: C.ink }, headG)];
line(headG, C.ink, 2.2, 'M-13,-201.1 L-4,-206.5 M4,-206.5 L13,-201.1');
const mouth = line(headG, C.ink, 2);
const arms = [line(upper, C.blue, 11), line(upper, C.blue, 11)];
const phone = el('g', {}, upper);
rect(phone, -11, -17, 22, 34, C.ink, 3.5);
const screen = rect(phone, -8, -13, 16, 25, C.leaf, 1.5);
const hands = [el('circle', { r: 6, fill: C.skin }, upper), el('circle', { r: 6, fill: C.skin }, upper)];

// light that falls on Sarah: the phone on her face and chest
const over = el('g', { style: 'mix-blend-mode:screen;pointer-events:none' }, svg);
const phoneGlow = el('circle', { r: 62, fill: 'url(#hy-screen)' }, over);

const wind = pointerWind(svg, 0.25);
const nod = spring(26, 7, 5), hairLag = spring(18, 5, 0), drop = spring(30, 8, 0);
let lookT = -1, nextLook = 5;
fig.addEventListener('pointerdown', () => { if (lookT < 0) lookT = 0; });

run((t, dt) => {
  wind.step(t);
  curtains.forEach((c, i) => {
    const a = sway[i].step(wind.value * (0.5 + i * 0.2), dt) * 14;
    const x0 = i ? 152 : 30, x1 = i ? 192 : 70, m = (x0 + x1) / 2;
    c.setAttribute('d', `M${x0} 31 L${x1} 31 Q${f(x1 + a * 0.5)} 100 ${f(x1 + a)} 166 Q${f(m + a)} 159 ${f(x0 + a)} 168 Q${f(x0 + a * 0.5)} 100 ${x0} 31Z`);
    folds[i].setAttribute('d', `M${m - 7} 36 Q${f(m - 7 + a * 0.5)} 100 ${f(m - 7 + a)} 160 M${m + 7} 36 Q${f(m + 7 + a * 0.5)} 100 ${f(m + 7 + a)} 161`);
  });
  stars.forEach((s, i) => s.setAttribute('opacity', f(0.5 + 0.5 * Math.sin(t * (0.9 + i * 0.23) + i * 2.1))));
  steam.forEach((s, i) => {
    const k = wobble(t * 0.8 + i * 3) * 2.4, x = 140 + i * 7;
    s.setAttribute('d', `M${x} 195 Q${f(x + k)} 188 ${x} 181 Q${f(x - k)} 175 ${f(x + k * 0.4)} 169`);
    s.setAttribute('opacity', f(0.3 + 0.22 * Math.sin(t * 0.7 + i)));
  });

  // she reads the phone, thumbs tapping; now and then (or when clicked) she lowers it and looks up
  if (lookT < 0 && t > nextLook) lookT = 0;
  let up = 0;
  if (lookT >= 0) { lookT += dt; up = lookT < 0.5 ? ease(lookT / 0.5) : lookT < 2.4 ? 1 : 1 - ease((lookT - 2.4) / 0.6); if (lookT > 3) { lookT = -1; nextLook = t + 7; } }
  const breath = Math.sin(t * 1.4) * 1.1;
  upper.setAttribute('transform', `translate(0 ${f(breath - up * 1.5)})`);
  const tilt = nod.step(5 - up * 9 + wobble(t * 0.5) * 1.2, dt);
  headG.setAttribute('transform', `rotate(${f(tilt)} 0 -176) translate(0 ${f(3 - up * 5)})`);
  hairBack.setAttribute('transform', `rotate(${f(hairLag.step(tilt * 0.6, dt))} 0 -200) translate(0 ${f(1 - up * 2)})`);
  const blink = (t % 4.6) < 0.13 ? 0.12 : 1;
  eyes.forEach((e, i) => { e.setAttribute('cx', i ? 8 : -8); e.setAttribute('cy', f(-192 - up * 3.5)); e.setAttribute('ry', f(2.4 * blink * (1 - 0.3 * (1 - up)))); });
  mouth.setAttribute('d', `M-6,${f(-181 + up * 0.5)} Q0,${f(-184.5 + up * 1.5)} 6,${f(-181 + up * 0.5)}`);

  const d = drop.step(up * 16, dt);
  const tap = (1 - up) * Math.sin(t * 7) * 0.9;
  const py = -138 + d;
  phone.setAttribute('transform', `translate(0 ${f(py)}) rotate(${f((1 - up) * Math.sin(t * 1.1) * 1.5)})`);
  const hL = [-12, py + 12 + tap], hR = [12, py + 12 - tap];
  arms[0].setAttribute('d', `M-27,-154 Q${f(-40 - up * 3)},${f(-112 + d * 0.5)} ${f(hL[0])},${f(hL[1])}`);
  arms[1].setAttribute('d', `M27,-154 Q${f(40 + up * 3)},${f(-112 + d * 0.5)} ${f(hR[0])},${f(hR[1])}`);
  hands[0].setAttribute('cx', f(hL[0])); hands[0].setAttribute('cy', f(hL[1]));
  hands[1].setAttribute('cx', f(hR[0])); hands[1].setAttribute('cy', f(hR[1]));
  const flick = 0.82 + 0.1 * Math.sin(t * 3.1) + 0.05 * Math.sin(t * 7.7);
  screen.setAttribute('opacity', f(0.85 + 0.15 * Math.sin(t * 3.1)));
  phoneGlow.setAttribute('cx', SX); phoneGlow.setAttribute('cy', f(FLOOR + SC * (py - 16 + breath)));
  phoneGlow.setAttribute('opacity', f(flick * (1 - up * 0.35)));
});
