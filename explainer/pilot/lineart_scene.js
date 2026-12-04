// Pilot 5: the same night scene drawn with the line-art-animation library's pen primitives.
// This file is plain JavaScript appended after the library's ink and motion modules by
// make_lineart.js, so el, pen, shape, blot, paint, limb, solid, shoe, place, toScene, inkDefs,
// run, f, pt, spring, pendulum, pointerWind, wobble, ease, seeded and clamp are in scope.
// Room is 600 by 320 with the floor at y = 270. Sarah is drawn in the library's figure space
// (feet on y = 120, standing on x = 40, facing right) and placed at scale 2.3.

const W = 600, H = 320, FLOOR = 270, S = 2.3;
const NAVY = '#14207A', INKC = '#F1E7CC', GOLD = '#E9C46A', BLUE = '#5C6BC8', SKIN = '#D9B08C', HAIR = '#6B4630', TROUSER = '#0A1250';
const stage = document.querySelector('#lineart-stage');
const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', preserveAspectRatio: 'xMidYMid slice',
  'aria-label': 'Line drawing: at night, Sarah sits on her couch looking at her phone, worried' });
svg.style.color = INKC;
svg.style.setProperty('--paper', NAVY);
const { defs, filter } = inkDefs(svg, 'la');
stage.appendChild(svg);

const wall = el('linearGradient', { id: 'la-wall', x1: 0, y1: 0, x2: 0, y2: 1 }, defs);
el('stop', { offset: 0, 'stop-color': '#1B2A7A' }, wall);
el('stop', { offset: 1, 'stop-color': '#0B1560' }, wall);
const glow = el('radialGradient', { id: 'la-glow' }, defs);
el('stop', { offset: 0, 'stop-color': '#FFD76A', 'stop-opacity': 0.7 }, glow);
el('stop', { offset: 1, 'stop-color': '#FFD76A', 'stop-opacity': 0 }, glow);
el('rect', { width: W, height: H, fill: 'url(#la-wall)' }, svg);
const scene = el('g', { filter }, svg);
const lights = el('g', { style: 'mix-blend-mode:screen;pointer-events:none' }, svg);
const pick = seeded(5);

// floor and rug
pen(scene, 1.4).setAttribute('d', `M0 ${FLOOR} L${W} ${FLOOR}`);
pen(scene, 0.7).setAttribute('d', Array.from({ length: 9 }, (_, i) => `M${i * 70 + 20} ${FLOOR + 14} l46 0`).join(' ') + Array.from({ length: 8 }, (_, i) => `M${i * 78 + 50} ${FLOOR + 34} l52 0`).join(' '));
el('ellipse', { cx: 300, cy: 293, rx: 196, ry: 13, fill: 'none', stroke: 'currentColor', 'stroke-width': 1.3 }, scene);
el('ellipse', { cx: 300, cy: 293, rx: 180, ry: 9.5, fill: 'none', stroke: 'currentColor', 'stroke-width': 0.6 }, scene);

// window with a moon and stars
paint(scene, '#070D45', 1.6).setAttribute('d', 'M52 40 L168 40 L168 150 L52 150Z');
pen(scene, 1.1).setAttribute('d', 'M110 40 L110 150 M52 95 L168 95');
paint(scene, '#F6E7A8', 0.8).setAttribute('d', 'M140 58 Q128 66 134 80 Q146 82 152 72 Q142 72 140 58Z');
const stars = [[68, 56], [88, 78], [124, 62], [76, 118], [96, 132], [130, 112], [154, 128]].map(([x, y]) => el('circle', { cx: x, cy: y, r: 1.2, fill: 'currentColor' }, scene));
shape(scene, 1.4).setAttribute('d', 'M44 150 L176 150 L176 157 L44 157Z');
pen(scene, 1.6).setAttribute('d', 'M30 32 L190 32');
const curtains = [paint(scene, '#3A4AA8', 1.3), paint(scene, '#3A4AA8', 1.3)];
const sway = [pendulum(9, 1.4), pendulum(7, 1.2)];

// picture on the wall
shape(scene, 1.3).setAttribute('d', 'M318 46 L384 46 L384 92 L318 92Z');
pen(scene, 0.8).setAttribute('d', 'M324 86 L340 66 L352 78 L362 62 L378 86 M366 58 a3 3 0 1 0 0.1 0');

// bookshelf
shape(scene, 1.5).setAttribute('d', 'M484 58 L588 58 L588 270 L484 270Z');
for (let r = 0; r < 4; r++) {
  const top = 64 + r * 52, bot = top + 44;
  pen(scene, 1.2).setAttribute('d', `M484 ${bot + 4} L588 ${bot + 4}`);
  let x = 490;
  while (x < 578) {
    const w = pick(5, 10), h = pick(26, 42), lean = pick() > 0.88 ? 4 : 0;
    const colour = pick() > 0.72 ? (pick() > 0.5 ? GOLD : BLUE) : null;
    const d = `M${f(x + lean)} ${f(bot + 4 - h)} L${f(x + w + lean)} ${f(bot + 4 - h)} L${f(x + w)} ${bot + 4} L${f(x)} ${bot + 4}Z`;
    (colour ? paint(scene, colour, 0.8) : shape(scene, 0.8)).setAttribute('d', d);
    x += w + 1;
  }
}

// floor lamp
pen(scene, 1.6).setAttribute('d', `M456 ${FLOOR} L456 122`);
shape(scene, 1.2).setAttribute('d', `M442 ${FLOOR} Q456 ${FLOOR - 7} 470 ${FLOOR}Z`);
paint(scene, '#F3D98A', 1.3).setAttribute('d', 'M440 122 L472 122 L465 94 L447 94Z');
el('circle', { cx: 456, cy: 126, r: 96, fill: 'url(#la-glow)', opacity: 0.55 }, lights);

// side table with a mug
pen(scene, 1.3).setAttribute('d', `M126 214 L160 214 M143 214 L143 ${FLOOR} M132 ${FLOOR} L154 ${FLOOR}`);
shape(scene, 1.1).setAttribute('d', 'M136 201 L150 201 L149 214 L137 214Z');
pen(scene, 0.9).setAttribute('d', 'M150 204 q5 3 -0.5 7');
const steam = [pen(scene, 0.7), pen(scene, 0.7)];

// couch: back, arms, seat, feet
shape(scene, 1.6).setAttribute('d', 'M184 214 L184 160 Q184 146 198 146 L402 146 Q416 146 416 160 L416 214Z');
pen(scene, 0.7).setAttribute('d', 'M300 150 L300 200');
shape(scene, 1.6).setAttribute('d', 'M166 252 L166 192 Q166 180 178 180 Q190 180 190 192 L190 252Z');
shape(scene, 1.6).setAttribute('d', 'M410 252 L410 192 Q410 180 422 180 Q434 180 434 192 L434 252Z');
shape(scene, 1.6).setAttribute('d', 'M188 204 Q188 200 194 200 L406 200 Q412 200 412 204 L412 238 L188 238Z');
shape(scene, 1.4).setAttribute('d', 'M172 238 L428 238 L428 256 L172 256Z');
pen(scene, 1.4).setAttribute('d', `M184 256 L184 ${FLOOR} M416 256 L416 ${FLOOR}`);
paint(scene, GOLD, 1.2).setAttribute('d', 'M352 200 Q346 176 366 170 Q392 166 398 184 Q402 196 396 200Z');

// Sarah, back to front
const fig = el('g', { style: 'cursor:pointer' }, scene);
place(fig, 292, FLOOR, 1, S);
const farArm = solid(limb(fig, 4.6), BLUE);
const farLeg = solid(limb(fig, 6.4), TROUSER);
const torso = paint(fig, BLUE);
const nearLeg = solid(limb(fig, 6.4), TROUSER);
const shoes = [blot(fig), blot(fig)];
const headG = el('g', {}, fig);
const hairBack = paint(headG, HAIR, 1.1);
const head = el('ellipse', { rx: 6, ry: 7.2, fill: SKIN, stroke: 'currentColor', 'stroke-width': 1.2 }, headG);
const hairFront = paint(headG, HAIR, 1.1);
const eyes = [el('ellipse', { rx: 0.6, ry: 0.75, fill: '#1c1c1c' }, headG), el('ellipse', { rx: 0.6, ry: 0.75, fill: '#1c1c1c' }, headG)];
const brows = el('path', { fill: 'none', stroke: '#1c1c1c', 'stroke-width': 0.7, 'stroke-linecap': 'round' }, headG);
const mouth = el('path', { fill: 'none', stroke: '#1c1c1c', 'stroke-width': 0.7, 'stroke-linecap': 'round' }, headG);
const phone = paint(fig, '#FFF2B8', 0.9);
const nearArm = solid(limb(fig, 4.6), BLUE);
const hands = [el('circle', { r: 1.9, fill: SKIN, stroke: 'currentColor', 'stroke-width': 0.9 }, fig), el('circle', { r: 1.9, fill: SKIN, stroke: 'currentColor', 'stroke-width': 0.9 }, fig)];
fig.insertBefore(hands[0], phone);
const phoneGlow = el('circle', { r: 46, fill: 'url(#la-glow)' }, lights);

const wind = pointerWind(svg, 0.25);
const nod = spring(26, 7, 14);
let lookT = -1, nextLook = 6;
fig.addEventListener('pointerdown', () => { if (lookT < 0) lookT = 0; });

run((t, dt) => {
  wind.step(t);
  // room: curtains sway, stars twinkle, steam rises
  curtains.forEach((c, i) => {
    const a = sway[i].step(wind.value * (0.5 + i * 0.2), dt) * 14;
    const x0 = i ? 150 : 34, x1 = i ? 186 : 70;
    c.setAttribute('d', `M${x0} 32 L${x1} 32 Q${f(x1 + a * 0.5)} 100 ${f(x1 + a)} 166 Q${f((x0 + x1) / 2 + a)} 160 ${f(x0 + a)} 168 Q${f(x0 + a * 0.5)} 100 ${x0} 32Z`);
  });
  stars.forEach((s, i) => s.setAttribute('opacity', f(0.55 + 0.45 * Math.sin(t * (0.9 + i * 0.23) + i * 2.1))));
  steam.forEach((s, i) => {
    const k = wobble(t * 0.8 + i * 3) * 2.2, x = 140 + i * 6;
    s.setAttribute('d', `M${x} 198 Q${f(x + k)} 191 ${x} 184 Q${f(x - k)} 178 ${f(x + k * 0.4)} 172`);
    s.setAttribute('opacity', f(0.35 + 0.25 * Math.sin(t * 0.7 + i)));
  });

  // she looks up from the phone now and then, or when clicked
  if (lookT < 0 && t > nextLook) lookT = 0;
  let up = 0;
  if (lookT >= 0) { lookT += dt; up = lookT < 0.5 ? ease(lookT / 0.5) : lookT < 2.2 ? 1 : 1 - ease((lookT - 2.2) / 0.6); if (lookT > 2.8) { lookT = -1; nextLook = t + 7; } }
  const b = Math.sin(t * 1.5) * 0.4 - up * 0.8;
  const tilt = nod.step(14 - up * 22, dt);

  const hip = [36, 91];
  farLeg.draw([[hip[0], hip[1] + 0.6], [51, 90.6], [51.4, 117]], [0.2, 0.4]);
  nearLeg.draw([hip, [53.4, 90], [55.4, 117]], [0.2, 0.4]);
  shoe(shoes[0], [51.4, 117.4], 0); shoe(shoes[1], [55.4, 117.4], 0);
  torso.setAttribute('d', `M30.6 92 Q26.4 72 32 ${f(58.4 + b)} Q37.4 ${f(53 + b)} 43.4 ${f(57.4 + b)} Q46.6 72 43.4 92Z`);

  const hc = [42.6, 46 + b];
  headG.setAttribute('transform', `rotate(${f(tilt)} 40 ${f(54 + b)})`);
  head.setAttribute('cx', f(hc[0])); head.setAttribute('cy', f(hc[1]));
  const X = (dx) => f(hc[0] + dx), Y = (dy) => f(hc[1] + dy);
  hairBack.setAttribute('d', `M${X(-1)} ${Y(-8.4)} Q${X(-9.4)} ${Y(-8)} ${X(-8.6)} ${Y(2)} Q${X(-10.4)} ${Y(14)} ${X(-7.4)} ${Y(23)} L${X(-1.4)} ${Y(21)} Q${X(-3)} ${Y(9)} ${X(-2)} ${Y(2)}Z`);
  hairFront.setAttribute('d', `M${X(-6.4)} ${Y(-2)} Q${X(-7.2)} ${Y(-8.8)} ${X(0)} ${Y(-8.6)} Q${X(6.8)} ${Y(-8.2)} ${X(6.3)} ${Y(-2.6)} Q${X(2)} ${Y(-5.6)} ${X(-2)} ${Y(-4.6)} Q${X(-3.4)} ${Y(1)} ${X(-4.4)} ${Y(5.4)} Q${X(-7.2)} ${Y(2)} ${X(-6.4)} ${Y(-2)}Z`);
  const blink = (t % 4.3) < 0.13 ? 0.12 : 1;
  eyes.forEach((e, i) => { e.setAttribute('cx', X(1.5 + i * 3)); e.setAttribute('cy', Y(-0.2)); e.setAttribute('ry', f(0.75 * blink)); });
  brows.setAttribute('d', `M${X(0.3)} ${Y(-1.9)} L${X(2.2)} ${Y(-2.8)} M${X(3.7)} ${Y(-2.8)} L${X(5.6)} ${Y(-1.9)}`);
  mouth.setAttribute('d', `M${X(1.9)} ${Y(3.8)} Q${X(3)} ${Y(3.0)} ${X(4.1)} ${Y(3.8)}`);

  // both hands hold the phone; the thumbs fidget while she reads
  const fid = (1 - up) * Math.sin(t * 6.3) * 0.25;
  const hN = [54, 77 + fid], hF = [55.2, 78.6 - fid];
  farArm.draw([[39, 60 + b], [43, 77.4], hF], [0.2, 0.4]);
  nearArm.draw([[41.4, 60.4 + b], [44.4, 76.4], hN], [0.2, 0.4]);
  hands[0].setAttribute('cx', f(hF[0])); hands[0].setAttribute('cy', f(hF[1]));
  hands[1].setAttribute('cx', f(hN[0])); hands[1].setAttribute('cy', f(hN[1]));
  const pc = [56.6, 74.2];
  phone.setAttribute('d', 'M-1.7 -4.6 L1.7 -4.6 Q2.1 -4.6 2.1 -4.2 L2.1 4.2 Q2.1 4.6 1.7 4.6 L-1.7 4.6 Q-2.1 4.6 -2.1 4.2 L-2.1 -4.2 Q-2.1 -4.6 -1.7 -4.6Z');
  phone.setAttribute('transform', `translate(${pt(pc)}) rotate(${f(22 + fid * 4)})`);
  const g = toScene(292, FLOOR, 1, pc[0] - 2, pc[1] - 4, S);
  phoneGlow.setAttribute('cx', f(g[0])); phoneGlow.setAttribute('cy', f(g[1]));
  phoneGlow.setAttribute('opacity', f(0.62 + 0.06 * Math.sin(t * 3.1)));
});
