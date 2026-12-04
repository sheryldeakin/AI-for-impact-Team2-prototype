// live-rooms.js: the rooms of the scrolling story, drawn flat and filled in our own style and
// moved live. It is appended after live-lib.js in one module script, so el, f, run, spring,
// pendulum, wobble, ease and seeded are in scope.
//
// Every element with data-bg="<room>" gets that room drawn into it. Where the element sits
// inside a .stage, only the room the stage is showing is moved, so eight rooms cost one.
// A room is 600 by 320 with the floor at y = 270. People are drawn feet on y = 0 and placed
// with a transform, with the shapes and colours of people-kit.js. Each piece is a function that
// draws itself and may return a function called every frame with (t, dt, wind).
//
// To change a room, edit its list in ROOMS. To change how something looks, edit its piece.

const LW = 600, LH = 320, FLOOR = 270, SC = 0.85, FAR = 1500;
const K = { ink: '#070D45', navy: '#000F5D', couch: '#34449C', seat: '#4152B0', base: '#2B3A8A', blue: '#8794D6', fold: '#6F7CC4', wood: '#CDB48A', woodD: '#A88F66',
  shelf: '#3B2F22', gold: '#F6D98A', leaf: '#FFF1C7', white: '#FFFFFF', line: '#D9DDE8', skin: '#E8B793', skinS: '#D39C77', hair: '#5B3A29', pants: '#0B1445', green: '#5E7F73', greenD: '#3F5F54' };
const BOOKS = ['#F6D98A', '#8794D6', '#B3261E', '#5E7F73', '#E3E6EF', '#FDB913', '#CDB48A', '#6F7CC4'];
const LAW = ['#7A2E22', '#1B2A7A', '#CDB48A', '#3F5F54', '#7A2E22', '#000F5D'];

const fill = (p, colour, d, extra = {}) => { const n = el('path', Object.assign({ fill: colour }, extra), p); if (d) n.setAttribute('d', d); return n; };
const line = (p, colour, w, d) => { const n = el('path', { fill: 'none', stroke: colour, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, p); if (d) n.setAttribute('d', d); return n; };
const rect = (p, x, y, w, h, colour, rx = 0, extra = {}) => el('rect', Object.assign({ x, y, width: w, height: h, rx, fill: colour }, extra), p);
const circ = (p, cx, cy, r, colour, extra = {}) => el('circle', Object.assign({ cx, cy, r, fill: colour }, extra), p);
const oval = (p, cx, cy, rx, ry, colour, extra = {}) => el('ellipse', Object.assign({ cx, cy, rx, ry, fill: colour }, extra), p);

// ---- the frame of a room: walls, floor, and three layers (things, light under people, light over) ----
function frame(host, id, label, o) {
  const svg = el('svg', { viewBox: `0 0 ${LW} ${LH}`, width: '100%', height: '100%', preserveAspectRatio: 'xMidYMid slice', focusable: 'false', role: 'img', 'aria-label': label });
  host.appendChild(svg);
  const defs = el('defs', {}, svg);
  const grad = (name, kind, stops, attrs = {}) => { const g = el(kind, Object.assign({ id: id + '-' + name }, attrs), defs); stops.forEach(([at, c, a]) => el('stop', { offset: at, 'stop-color': c, 'stop-opacity': a }, g)); return `url(#${id}-${name})`; };
  const R = { svg, defs, id, night: !!o.night, grad, ups: [], people: 0, anchors: {} };
  // the wall's colour at a given height, so a page can continue the wall above the picture without a seam
  R.wallAt = (y) => {
    const t = clamp(y / FLOOR, 0, 1), c = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), a = c(o.wall[0]), b = c(o.wall[1]);
    return 'rgb(' + a.map((v, i) => Math.round(v + (b[i] - v) * t)).join(',') + ')';
  };
  R.warm = grad('warm', 'radialGradient', [[0, '#FFD76A', 0.75], [0.55, '#FFD76A', 0.22], [1, '#FFD76A', 0]]);
  R.cool = grad('cool', 'radialGradient', [[0, '#AFC0FF', 0.55], [1, '#AFC0FF', 0]]);
  R.screen = grad('screen', 'radialGradient', [[0, '#FFF1C7', 0.8], [0.5, '#FFF1C7', 0.25], [1, '#FFF1C7', 0]]);
  R.sun = grad('sun', 'linearGradient', [[0, '#FFE39A', 0.5], [1, '#FFE39A', 0.08]], { x1: 0, y1: 0, x2: 0, y2: 1 });
  // Wall and floor run far past the 600 by 320 picture on every side, so a page that shows the
  // room smaller or off to one side (talk.js does, to keep people clear of the panel) never shows an edge.
  rect(svg, -FAR, -FAR, LW + 2 * FAR, FAR + FLOOR, grad('wall', 'linearGradient', [[0, o.wall[0], 1], [1, o.wall[1], 1]], { gradientUnits: 'userSpaceOnUse', x1: 0, y1: 0, x2: 0, y2: FLOOR }));
  rect(svg, -FAR, FLOOR, LW + 2 * FAR, FAR, o.floor);
  rect(svg, -FAR, FLOOR - 5, LW + 2 * FAR, 5, o.skirt);
  R.things = el('g', {}, svg);
  R.under = el('g', { style: `mix-blend-mode:${o.night ? 'screen' : 'normal'};pointer-events:none` }, svg);
  R.folk = el('g', {}, svg);
  R.over = el('g', { style: `mix-blend-mode:${o.night ? 'screen' : 'normal'};pointer-events:none` }, svg);
  return R;
}
const shadow = (R, cx, rx) => { if (!R.night) oval(R.things, cx, FLOOR + 3, rx, 5, K.navy, { opacity: 0.1 }); };

// ---- pieces of a room ----
function windowPiece(R, x, y, w, h) {
  const g = R.things, pw = (w - 18) / 2, ph = (h - 17) / 2;
  rect(g, x, y, w, h, K.white, 5);
  const clip = el('clipPath', { id: R.id + '-pane' + x }, R.defs);
  const panes = [[x + 6, y + 6], [x + 12 + pw, y + 6], [x + 6, y + 11 + ph], [x + 12 + pw, y + 11 + ph]];
  panes.forEach(([px, py]) => { rect(clip, px, py, pw, ph, '#000', 2); rect(g, px, py, pw, ph, R.night ? '#0B1445' : '#CFE4F7', 2); });
  const sky = el('g', { 'clip-path': `url(#${R.id}-pane${x})` }, g);
  rect(g, x - 8, y + h, w + 16, 7, K.white, 3);
  if (R.night) {
    fill(sky, K.leaf, `M${x + w - 28} ${y + 16} q-12 8 -6 22 q12 2 18 -8 q-10 0 -12 -14Z`);
    const stars = Array.from({ length: 7 }, (_, i) => circ(sky, x + 14 + ((i * 37) % (w - 28)), y + 14 + ((i * 53) % (h - 28)), 1.4, K.white));
    circ(R.under, x + w - 30, y + 30, 78, R.cool, { opacity: 0.5 });
    oval(R.under, x + w / 2 + 40, FLOOR - 8, 70, 10, R.cool, { opacity: 0.3 });
    return (t) => stars.forEach((s, i) => s.setAttribute('opacity', f(0.5 + 0.5 * Math.sin(t * (0.9 + i * 0.23) + i * 2.1))));
  }
  const clouds = [0, 1].map((i) => { const c = el('g', {}, sky); oval(c, 0, 0, 20, 7, K.white); oval(c, 14, -5, 13, 7, K.white); oval(c, -12, -3, 10, 5, K.white); return c; });
  // daylight: a shaft from the window to the floor, a bright patch where it lands, dust in the shaft
  // (drawn with the things, so furniture placed after the window stands in front of the light)
  fill(g, R.sun, `M${x + 4} ${y + h + 7} L${x + w - 4} ${y + h + 7} L${x + w + 120} ${FLOOR} L${x + 96} ${FLOOR}Z`, { opacity: 0.7 });
  fill(g, '#FFE39A', `M${x + 96} ${FLOOR} L${x + w + 120} ${FLOOR} L${x + w + 150} ${FLOOR + 30} L${x + 110} ${FLOOR + 30}Z`, { opacity: 0.4 });
  const motes = Array.from({ length: 7 }, () => circ(R.under, 0, 0, 1.3, K.white));
  return (t) => {
    clouds.forEach((c, i) => c.setAttribute('transform', `translate(${f(x - 30 + ((t * (4 + i * 2) + i * 70) % (w + 60)))} ${y + 22 + i * 34})`));
    motes.forEach((m, i) => {
      const u = ((t * 0.035 + i / 7) % 1), px = x + 40 + u * 120 + Math.sin(t * 0.6 + i) * 8, py = y + h + 4 + u * (FLOOR - y - h - 12) + Math.cos(t * 0.5 + i * 2) * 5;
      m.setAttribute('cx', f(px)); m.setAttribute('cy', f(py)); m.setAttribute('opacity', f(0.75 * Math.sin(u * Math.PI)));
    });
  };
}
function curtains(R, x, y, w, h) {
  const g = R.things, colour = R.night ? K.blue : '#A9B4E6', dark = R.night ? K.fold : '#8794D6';
  rect(g, x - 26, y - 12, w + 52, 5, K.wood, 2.5);
  const parts = [0, 1].map((i) => ({ c: fill(g, colour), s: line(g, dark, 1.5), p: pendulum(9 - i * 2, 1.4 - i * 0.2), x0: i ? x + w - 18 : x - 22, x1: i ? x + w + 22 : x + 18 }));
  return (t, dt, wind) => parts.forEach((q, i) => {
    const a = q.p.step(wind * (0.5 + i * 0.2), dt) * 14, top = y - 9, bot = y + h + 20, m = (q.x0 + q.x1) / 2, mid = (top + bot) / 2;
    q.c.setAttribute('d', `M${q.x0} ${top} L${q.x1} ${top} Q${f(q.x1 + a * 0.5)} ${mid} ${f(q.x1 + a)} ${bot - 2} Q${f(m + a)} ${bot - 9} ${f(q.x0 + a)} ${bot} Q${f(q.x0 + a * 0.5)} ${mid} ${q.x0} ${top}Z`);
    q.s.setAttribute('d', `M${m - 7} ${top + 5} Q${f(m - 7 + a * 0.5)} ${mid} ${f(m - 7 + a)} ${bot - 8} M${m + 7} ${top + 5} Q${f(m + 7 + a * 0.5)} ${mid} ${f(m + 7 + a)} ${bot - 7}`);
  });
}
function picture(R, x, y) {
  const g = R.things;
  rect(g, x, y, 62, 46, K.wood, 3); rect(g, x + 5, y + 5, 52, 36, R.night ? '#2B3A8A' : '#CFE4F7', 1);
  fill(g, K.blue, `M${x + 5} ${y + 41} l17 -23 l12 12 l10 -14 l13 25Z`); circ(g, x + 48, y + 14, 4, K.gold);
}
function shelf(R, x, y, w, h, colours = BOOKS, seed = 9) {
  const g = R.things, pick = seeded(seed), rows = Math.round((h - 12) / 50);
  shadow(R, x + w / 2, w / 2 + 6);
  rect(g, x, y, w, h, K.woodD, 4); rect(g, x + 6, y + 6, w - 12, h - 12, K.shelf, 2);
  for (let r = 0; r < rows; r++) {
    const bot = y + 50 + r * ((h - 12) / rows);
    let bx = x + 9;
    while (bx < x + w - 16) { const bw = pick(5, 10), bh = pick(24, 40); rect(g, f(bx), f(bot - bh), f(bw), f(bh), colours[Math.floor(pick(0, colours.length))], 1); bx += bw + 1.2; }
    rect(g, x + 6, bot, w - 12, 5, K.woodD);
  }
}
function lamp(R, x, on) {
  const g = R.things;
  shadow(R, x, 20);
  rect(g, x - 1.5, 122, 3, FLOOR - 122, K.wood); oval(g, x, FLOOR, 15, 4, K.wood);
  fill(g, on ? K.gold : '#EADFB9', `M${x - 18} 124 L${x + 18} 124 L${x + 10} 94 L${x - 10} 94Z`);
  if (!on) return null;
  const a = circ(R.under, x, 126, 120, R.warm, { opacity: R.night ? 0.6 : 0.5 });
  oval(R.under, x, FLOOR + 6, 92, 12, R.warm, { opacity: R.night ? 0.45 : 0.35 });
  return (t) => a.setAttribute('opacity', f((R.night ? 0.6 : 0.5) + 0.03 * Math.sin(t * 2.3)));
}
function sideTable(R, x) {
  const g = R.things;
  shadow(R, x, 16);
  rect(g, x - 20, 212, 40, 5, K.wood, 2.5); rect(g, x - 1.5, 217, 3, 53, K.wood); oval(g, x, FLOOR, 12, 3.2, K.wood);
  const mug = R.night ? K.white : K.blue;
  rect(g, x - 7, 199, 13, 13, mug, 2); line(g, mug, 2, `M${x + 6} 202 q6 3 0 7`);
  const steam = [line(g, R.night ? K.white : '#B9C2DE', 1.6), line(g, R.night ? K.white : '#B9C2DE', 1.6)];
  return (t) => steam.forEach((s, i) => {
    const k = wobble(t * 0.8 + i * 3) * 2.4, sx = x - 4 + i * 7;
    s.setAttribute('d', `M${sx} 195 Q${f(sx + k)} 188 ${sx} 181 Q${f(sx - k)} 175 ${f(sx + k * 0.4)} 169`);
    s.setAttribute('opacity', f(0.34 + 0.22 * Math.sin(t * 0.7 + i)));
  });
}
function rug(R, cx) {
  oval(R.things, cx, 294, 204, 15, '#2B3A8A');
  oval(R.things, cx, 294, 184, 10.5, 'none', { stroke: K.blue, 'stroke-width': 2 });
}
function couch(R, cx) {
  const g = R.things, x = cx - 120;
  shadow(R, cx, 140);
  rect(g, x, 140, 240, 84, K.couch, 18); rect(g, cx - 1.5, 150, 3, 48, K.base, 1.5);
  rect(g, x - 22, 176, 32, 80, K.couch, 14); rect(g, x + 230, 176, 32, 80, K.couch, 14);
  rect(g, x + 6, 194, 228, 46, K.seat, 11); rect(g, x - 10, 236, 260, 20, K.base, 6);
  rect(g, x + 4, 256, 8, 14, K.woodD, 2); rect(g, x + 228, 256, 8, 14, K.woodD, 2);
  oval(g, cx + 74, 184, 24, 17, K.gold, { transform: `rotate(-12 ${cx + 74} 184)` });
}
function plant(R, x, s = 1) {
  const g = R.things;
  shadow(R, x, 18 * s);
  const leaves = el('g', {}, g), p = pendulum(8, 1.2), n = 7;
  const blades = Array.from({ length: n }, (_, i) => fill(leaves, i % 2 ? K.green : K.greenD));
  fill(g, '#C9785A', `M${x - 15 * s} ${FLOOR - 30 * s} L${x + 15 * s} ${FLOOR - 30 * s} L${x + 11 * s} ${FLOOR} L${x - 11 * s} ${FLOOR}Z`);
  rect(g, x - 17 * s, FLOOR - 34 * s, 34 * s, 6 * s, '#B5674B', 2);
  return (t, dt, wind) => {
    const a = p.step(wind * 0.5 + Math.sin(t * 0.8) * 0.15, dt);
    blades.forEach((b, i) => {
      const lean = (i - (n - 1) / 2) * 0.34 + a * (0.5 + 0.12 * i), len = (52 + (i % 3) * 14) * s, bx = x, by = FLOOR - 32 * s;
      const tx = bx + Math.sin(lean) * len, ty = by - Math.cos(lean) * len, nx = Math.cos(lean) * 7 * s, ny = Math.sin(lean) * 7 * s;
      b.setAttribute('d', `M${f(bx)} ${f(by)} Q${f((bx + tx) / 2 + nx)} ${f((by + ty) / 2 + ny)} ${f(tx)} ${f(ty)} Q${f((bx + tx) / 2 - nx)} ${f((by + ty) / 2 - ny)} ${f(bx)} ${f(by)}Z`);
    });
  };
}
function bulb(R, x, y) {
  const g = el('g', {}, R.folk), halo = circ(g, x, y, 22, K.gold, { opacity: 0.4 });
  circ(g, x, y, 11, '#FDB913'); rect(g, x - 5, y + 9, 10, 7, K.woodD, 2);
  const rays = line(g, '#FDB913', 2.2);
  return (t) => {
    const k = 0.5 + 0.5 * Math.sin(t * 2.4);
    halo.setAttribute('r', f(18 + k * 8)); halo.setAttribute('opacity', f(0.25 + k * 0.25));
    rays.setAttribute('d', [0, 1, 2, 3, 4].map((i) => { const a = -Math.PI + (i * Math.PI) / 4, r0 = 17 + k * 2, r1 = 23 + k * 4; return `M${f(x + Math.cos(a) * r0)} ${f(y + Math.sin(a) * r0)} L${f(x + Math.cos(a) * r1)} ${f(y + Math.sin(a) * r1)}`; }).join(' '));
  };
}
function sign(R, x, y, w, text) {
  rect(R.things, x, y, w, 30, K.navy, 5);
  const t = el('text', { x: x + w / 2, y: y + 20, 'text-anchor': 'middle', 'font-size': 12, 'font-weight': 700, 'letter-spacing': 1.2, fill: K.white, 'font-family': '"Public Sans",system-ui,sans-serif' }, R.things);
  t.textContent = text;
}
function counter(R, x, w, g = R.things) {
  shadow(R, x + w / 2, w / 2 + 8);
  rect(g, x, 184, w, 86, K.wood, 4); rect(g, x - 6, 176, w + 12, 10, K.woodD, 4);
  for (let i = 0; i < Math.floor(w / 46); i++) rect(g, x + 10 + i * 46, 198, 36, 60, '#DCC69E', 3);
  rect(g, x + w - 40, 160, 22, 16, K.white, 2); rect(g, x + w - 37, 164, 16, 2, K.line); rect(g, x + w - 37, 169, 12, 2, K.line);
}
function clock(R, x, y, r) {
  const g = R.things;
  circ(g, x, y, r + 3, K.navy); circ(g, x, y, r, K.white);
  for (let i = 0; i < 12; i++) { const a = (i * Math.PI) / 6; rect(g, f(x + Math.cos(a) * (r - 4) - 0.8), f(y + Math.sin(a) * (r - 4) - 0.8), 1.6, 1.6, K.navy); }
  const hands = [line(g, K.navy, 2.4), line(g, K.navy, 1.8), line(g, '#B3261E', 1)];
  return () => {
    const d = new Date(), s = d.getSeconds(), m = d.getMinutes() + s / 60, h = (d.getHours() % 12) + m / 60;
    [[h / 12, r * 0.5], [m / 60, r * 0.74], [s / 60, r * 0.82]].forEach(([u, len], i) => { const a = u * 2 * Math.PI - Math.PI / 2; hands[i].setAttribute('d', `M${x} ${y} L${f(x + Math.cos(a) * len)} ${f(y + Math.sin(a) * len)}`); });
  };
}
function pendant(R, x, len) {
  const g = el('g', {}, R.things), p = pendulum(6, 0.8);
  rect(g, x - 0.75, -FAR, 1.5, len + FAR, K.woodD); fill(g, K.gold, `M${x - 16} ${len + 14} L${x + 16} ${len + 14} L${x + 8} ${len} L${x - 8} ${len}Z`);
  const a = oval(R.under, x, len + 40, 60, 50, R.warm, { opacity: 0.4 });
  return (t, dt, wind) => { const ang = p.step(wind * 0.25, dt) * 5; g.setAttribute('transform', `rotate(${f(ang)} ${x} 0)`); a.setAttribute('cx', f(x - ang * 1.6)); };
}
function desk(R, x, w, g = R.things) {
  shadow(R, x + w / 2, w / 2 + 6);
  rect(g, x - 6, 200, w + 12, 9, K.woodD, 3); rect(g, x + 4, 209, 7, 61, K.wood, 2); rect(g, x + w - 11, 209, 7, 61, K.wood, 2);
  rect(g, x + 12, 209, w - 24, 26, '#DCC69E', 2);
  [0, 1, 2].forEach((i) => rect(g, x + 14 + i * 2, 191 - i * 7, 40 - i * 4, 7, LAW[i], 1.5));
  rect(g, x + w - 46, 172, 2.5, 28, K.navy); fill(g, K.navy, `M${x + w - 60} 176 L${x + w - 34} 176 L${x + w - 40} 164 L${x + w - 54} 164Z`); oval(g, x + w - 45, 200, 9, 2.5, K.navy);
  oval(R.under, x + w - 46, 198, 34, 8, R.warm, { opacity: 0.5 });
}
function tallWindow(R, x) {
  const g = R.things;
  rect(g, x - 3, 27, 62, 156, K.wood, 31); rect(g, x, 30, 56, 150, K.white, 28); rect(g, x + 6, 36, 44, 138, '#CFE4F7', 22); rect(g, x + 26.5, 36, 3, 138, K.white); rect(g, x + 6, 100, 44, 3, K.white);
  const lean = x < LW / 2 ? 70 : -70;
  fill(R.under, R.sun, `M${x + 6} 174 L${x + 50} 174 L${x + 50 + lean + 30} ${FLOOR} L${x + 6 + lean - 30} ${FLOOR}Z`, { opacity: 0.5 });
  const motes = Array.from({ length: 5 }, () => circ(R.under, 0, 0, 1.3, K.white));
  return (t) => motes.forEach((m, i) => {
    const u = ((t * 0.03 + i / 5) % 1);
    m.setAttribute('cx', f(x + 28 + u * lean + Math.sin(t * 0.6 + i) * 9)); m.setAttribute('cy', f(178 + u * (FLOOR - 190)));
    m.setAttribute('opacity', f(0.7 * Math.sin(u * Math.PI)));
  });
}
function scales(R, x, y) {
  const g = el('g', {}, R.things), p = pendulum(5, 0.5);
  rect(R.things, x - 1.5, y - 2, 3, 46, K.woodD); rect(R.things, x - 12, y + 42, 24, 5, K.woodD, 2);
  const beam = line(g, K.woodD, 3), pans = [el('g', {}, g), el('g', {}, g)];
  pans.forEach((q) => { line(q, K.woodD, 1.2, 'M0 0 L-9 20 M0 0 L9 20'); fill(q, K.gold, 'M-11 20 Q0 29 11 20Z'); });
  return (t, dt) => {
    const a = p.step(Math.sin(t * 0.5) * 0.9, dt) * 0.35;
    const dx = Math.cos(a) * 30, dy = Math.sin(a) * 30;
    beam.setAttribute('d', `M${f(x - dx)} ${f(y - dy)} L${f(x + dx)} ${f(y + dy)}`);
    pans[0].setAttribute('transform', `translate(${f(x - dx)} ${f(y - dy)})`); pans[1].setAttribute('transform', `translate(${f(x + dx)} ${f(y + dy)})`);
  };
}
function bench(R, x, w) {
  const g = R.folk;
  rect(g, x - 10, 186, w + 20, 10, K.woodD, 3); rect(g, x, 196, w, 74, K.wood, 3);
  rect(g, x + 14, 208, w - 28, 50, '#DCC69E', 3); circ(g, x + w / 2, 233, 13, K.woodD); circ(g, x + w / 2, 233, 8, K.gold);
  rect(g, x + w / 2 - 20, 176, 40, 10, K.white, 1.5);
}
function wainscot(R) {
  rect(R.things, -FAR, 190, LW + 2 * FAR, 75, '#EADCBD');
  for (let i = -22; i < 32; i++) rect(R.things, 10 + i * 66, 200, 54, 56, '#E1D0AC', 3);
  rect(R.things, -FAR, 186, LW + 2 * FAR, 5, K.woodD);
}

// ---- a person: the head and face of people-kit.js, moved live ----
function face(g, mood) {
  const eyes = [oval(g, -8, -192, 2.4, 2.4, K.ink), oval(g, 8, -192, 2.4, 2.4, K.ink)];
  if (mood < 0) { const t = mood <= -2 ? 2.5 : 1.2; line(g, K.ink, 2.2, `M-13,${f(-202 + t * 0.35)} L-4,${f(-204 - t)} M4,${f(-204 - t)} L13,${f(-202 + t * 0.35)}`); }
  else line(g, K.ink, 2, 'M-13,-204 Q-8,-207 -4,-205 M4,-205 Q8,-207 13,-204');
  if (mood >= 1) { circ(g, -13, -186, 3.5, '#E79A84', { opacity: 0.45 }); circ(g, 13, -186, 3.5, '#E79A84', { opacity: 0.45 }); }
  const mouth = mood >= 2 ? fill(g, K.ink) : line(g, K.ink, 2);
  const shape = (up) => mood <= -2 ? `M-6,${f(-180 + up * 0.5)} Q0,${f(-185 + up * 1.5)} 6,${f(-180 + up * 0.5)}`
    : mood < 0 ? `M-6,${f(-181 + up * 0.5)} Q0,${f(-184 + up * 1.5)} 6,${f(-181 + up * 0.5)}`
    : mood < 1 ? 'M-6,-183 Q0,-180 6,-183' : mood < 2 ? 'M-8,-184 Q0,-176 8,-184' : 'M-8,-185 Q0,-173 8,-185 Z';
  return { eyes, mouth, shape };
}
// Sarah, seated. o: x, mood (-2 to 2), prop ('phone' or 'paper'), gesture ('look', 'nod', 'sigh', 'glad'), sweat.
function sarah(R, o) {
  R.people += 1;
  R.anchors.sarah = [o.x, FLOOR - 196 * SC, FLOOR - 226 * SC];
  const fig = el('g', { transform: `translate(${o.x} ${FLOOR}) scale(${SC})`, style: 'cursor:pointer' }, R.folk);
  rect(fig, -19, -84, 15, 82, K.pants, 6); rect(fig, 4, -84, 15, 82, K.pants, 6);
  oval(fig, -12, -3, 11, 5, K.ink); oval(fig, 12, -3, 11, 5, K.ink);
  const upper = el('g', {}, fig);
  const hairBack = fill(upper, K.hair, 'M-24,-200 Q-30,-232 0,-228 Q30,-232 24,-200 L28,-160 Q16,-162 16,-176 L-16,-176 Q-16,-162 -28,-160 Z');
  rect(upper, -6, -178, 12, 22, K.skinS);
  fill(upper, K.blue, 'M-30,-162 Q0,-172 30,-162 L33,-92 Q0,-86 -33,-92 Z');
  rect(fig, -24, -100, 48, 26, K.pants, 12);
  const headG = el('g', {}, upper);
  circ(headG, 0, -196, 22, K.skin);
  fill(headG, K.hair, 'M-23,-198 Q-22,-224 2,-222 Q22,-221 23,-200 Q12,-214 -2,-212 Q-14,-210 -23,-198Z');
  const fc = face(headG, o.mood);
  const drip = o.sweat ? fill(headG, '#9CC3D5', 'M18,-207 Q22.5,-199 18,-195.5 Q13.5,-199 18,-207Z') : null;
  const arms = [line(upper, K.blue, 11), line(upper, K.blue, 11)];
  const prop = el('g', {}, upper);
  const phone = o.prop === 'phone';
  let screen = null;
  if (phone) { rect(prop, -11, -17, 22, 34, K.ink, 3.5); screen = rect(prop, -8, -13, 16, 25, K.leaf, 1.5); }
  else { rect(prop, -21, -27, 42, 52, K.white, 4, { stroke: K.line, 'stroke-width': 1.5 }); for (let i = 0; i < 5; i++) rect(prop, -14, -18 + i * 8, i === 4 ? 16 : 28, 3, i < (o.lines ?? 3) ? K.blue : K.line, 1.5); }
  const hands = [circ(upper, 0, 0, 6, K.skin), circ(upper, 0, 0, 6, K.skin)];
  const glow = phone ? circ(R.over, 0, 0, 62, R.screen) : null;
  const nod = spring(26, 7, 5), hairLag = spring(18, 5, 0), drop = spring(30, 8, 0);
  const g = o.gesture || 'look', every = g === 'nod' ? 5 : 7;
  let actT = -1, next = 3 + (o.x % 3);
  fig.addEventListener('pointerdown', () => { if (actT < 0) actT = 0; });
  return (t, dt) => {
    if (actT < 0 && t > next) actT = 0;
    let up = 0;
    if (actT >= 0) { actT += dt; up = actT < 0.5 ? ease(actT / 0.5) : actT < 2.4 ? 1 : 1 - ease((actT - 2.4) / 0.6); if (actT > 3) { actT = -1; next = t + every; } }
    const breath = Math.sin(t * 1.4) * 1.1;
    let tiltTo = 5 + wobble(t * 0.5) * 1.2, dropTo = 0, body = 0, headY = 3, eyeY = 0, lean = 0;
    if (g === 'look') { tiltTo -= up * 9; dropTo = up * 16; headY -= up * 5; eyeY = -up * 3.5; }
    else if (g === 'nod') { tiltTo += up * Math.sin(actT * 11) * 7; headY -= 2; eyeY = -1.5; }
    else if (g === 'sigh') { tiltTo += up * 9; body = up * 3.5; dropTo = up * 7; headY += up * 2; eyeY = up * 1.2; }
    else { lean = Math.sin(t * 0.9) * 1.6; tiltTo = 1 + Math.sin(t * 0.9 + 0.6) * 3 - up * 6; headY -= 2 + up * 3; eyeY = -1.5 - up * 2; dropTo = up * 8; }
    upper.setAttribute('transform', `rotate(${f(lean)} 0 -92) translate(0 ${f(breath + body - (g === 'look' ? up * 1.5 : 0))})`);
    const tilt = nod.step(tiltTo, dt);
    headG.setAttribute('transform', `rotate(${f(tilt)} 0 -176) translate(0 ${f(headY)})`);
    hairBack.setAttribute('transform', `rotate(${f(hairLag.step(tilt * 0.6, dt))} 0 -200) translate(0 ${f(headY * 0.4)})`);
    const blink = (t % 4.6) < 0.13 ? 0.12 : 1, lid = phone && g !== 'glad' ? 1 - 0.3 * (1 - up) : 1;
    fc.eyes.forEach((e) => { e.setAttribute('cy', f(-192 + eyeY)); e.setAttribute('ry', f(2.4 * blink * lid)); });
    fc.mouth.setAttribute('d', fc.shape(up));
    if (drip) drip.setAttribute('transform', `translate(0 ${f(((t * 5) % 9))})`), drip.setAttribute('opacity', f(1 - ((t * 5) % 9) / 9));
    const d = drop.step(dropTo, dt), busy = phone ? (g === 'sigh' ? 1.5 : 1) : 0.25;
    const tap = (1 - up) * Math.sin(t * 7 * busy) * (phone ? 0.9 : 0.4), py = (phone ? -138 : -146) + d, half = phone ? 12 : 21;
    prop.setAttribute('transform', `translate(0 ${f(py)}) rotate(${f((1 - up) * Math.sin(t * 1.1) * 1.5)})`);
    const hy = py + (phone ? 12 : 10), hL = [-half, hy + tap], hR = [half, hy - tap];
    arms[0].setAttribute('d', `M-27,-154 Q${f(-40 - up * 3)},${f(-112 + d * 0.5)} ${f(hL[0])},${f(hL[1])}`);
    arms[1].setAttribute('d', `M27,-154 Q${f(40 + up * 3)},${f(-112 + d * 0.5)} ${f(hR[0])},${f(hR[1])}`);
    hands[0].setAttribute('cx', f(hL[0])); hands[0].setAttribute('cy', f(hL[1])); hands[1].setAttribute('cx', f(hR[0])); hands[1].setAttribute('cy', f(hR[1]));
    if (glow) {
      screen.setAttribute('opacity', f(0.85 + 0.15 * Math.sin(t * 3.1)));
      glow.setAttribute('cx', o.x); glow.setAttribute('cy', f(FLOOR + SC * (py - 16 + breath)));
      glow.setAttribute('opacity', f((0.82 + 0.1 * Math.sin(t * 3.1) + 0.05 * Math.sin(t * 7.7)) * (1 - up * 0.35) * (R.night ? 1 : 0.45)));
    }
  };
}
// A standing person. o: x, look (skin, skinS, hair, hs 'long' | 'short' | 'bun', top, top2, pants, glasses), mood,
// gesture ('ask' one hand raised, 'explain' both hands moving, 'sorry' a shrug, 'still' arms down).
const SARAH = { hs: 'long', skin: K.skin, skinS: K.skinS, hair: K.hair, top: K.blue, pants: K.pants };
const CLERK = { hs: 'bun', skin: '#A26A48', skinS: '#8B583A', hair: '#2A2321', top: K.green, top2: K.white, pants: K.navy };
const LAWYER = { hs: 'short', skin: '#C99470', skinS: '#B07E5D', hair: '#3B2A20', top: K.navy, top2: K.white, pants: '#1B2A7A', glasses: true };
function person(R, o) {
  R.people += 1;
  R.anchors[o.name || 'person'] = [o.x, FLOOR - 196 * SC, FLOOR - (o.look.hs === 'bun' ? 240 : 226) * SC];
  const L = o.look, fig = el('g', { transform: `translate(${o.x} ${FLOOR}) scale(${SC})`, style: 'cursor:pointer' }, R.folk);
  rect(fig, -17, -92, 14, 88, L.pants, 6); rect(fig, 3, -92, 14, 88, L.pants, 6);
  oval(fig, -12, -4, 10, 5, K.ink); oval(fig, 12, -4, 10, 5, K.ink);
  const upper = el('g', {}, fig);
  const hairBack = L.hs === 'long' ? fill(upper, L.hair, 'M-24,-200 Q-30,-232 0,-228 Q30,-232 24,-200 L28,-160 Q16,-162 16,-176 L-16,-176 Q-16,-162 -28,-160 Z') : null;
  rect(upper, -6, -178, 12, 22, L.skinS);
  fill(upper, L.top, 'M-30,-162 Q0,-172 30,-162 L35,-86 Q0,-80 -35,-86 Z');
  if (L.top2) fill(upper, L.top2, 'M-7,-165 L7,-165 L5,-90 L-5,-90Z');
  const headG = el('g', {}, upper);
  if (L.hs === 'bun') circ(headG, 0, -228, 9, L.hair);
  circ(headG, 0, -196, 22, L.skin);
  fill(headG, L.hair, L.hs === 'long' ? 'M-23,-198 Q-22,-224 2,-222 Q22,-221 23,-200 Q12,-214 -2,-212 Q-14,-210 -23,-198Z' : 'M-23,-196 Q-24,-224 0,-222 Q24,-224 23,-196 Q16,-212 0,-212 Q-16,-212 -23,-196Z');
  const fc = face(headG, o.mood);
  fc.eyes.forEach((e) => e.setAttribute('cy', -194));
  if (L.glasses) { const sp = el('g', { fill: 'none', stroke: K.ink, 'stroke-width': 1.6 }, headG); circ(sp, -8, -194, 6, 'none'); circ(sp, 8, -194, 6, 'none'); line(sp, K.ink, 1.6, 'M-2,-194 H2'); }
  const arms = [line(upper, L.top, 11), line(upper, L.top, 11)], hands = [circ(upper, 0, 0, 6, L.skin), circ(upper, 0, 0, 6, L.skin)];
  const nod = spring(24, 7, 0), hairLag = spring(18, 5, 0), lift = [spring(34, 8, 0), spring(34, 8, 0)];
  const g = o.gesture || 'still';
  let actT = -1, next = 2 + (o.x % 4);
  fig.addEventListener('pointerdown', () => { if (actT < 0) actT = 0; });
  return (t, dt) => {
    if (actT < 0 && t > next) actT = 0;
    let up = 0;
    if (actT >= 0) { actT += dt; up = actT < 0.4 ? ease(actT / 0.4) : actT < 2 ? 1 : 1 - ease((actT - 2) / 0.5); if (actT > 2.5) { actT = -1; next = t + (g === 'explain' ? 3 : 5.5); } }
    const breath = Math.sin(t * 1.4 + o.x) * 1.0;
    // where each hand goes: [x, y] for left and right, and how far the shoulders rise
    let hl = [-34, -92], hr = [34, -92], rise = 0, tiltTo = wobble(t * 0.5 + o.x) * 1.5;
    if (g === 'ask') { hr = [34 + up * 14, -92 - up * 52 + Math.sin(t * 5) * up * 2]; tiltTo += up * 7; }
    else if (g === 'explain') { const s = Math.sin(t * 3.2); hl = [-36 - up * 8, -92 - up * (30 + s * 8)]; hr = [36 + up * 10, -92 - up * (38 - s * 8)]; tiltTo += up * Math.sin(t * 2.2) * 4; }
    else if (g === 'sorry') { hl = [-34 - up * 16, -92 - up * 22]; hr = [34 + up * 16, -92 - up * 22]; rise = up * 3.5; tiltTo += up * 8; }
    else { tiltTo += 4; rise = -1.5; }
    upper.setAttribute('transform', `translate(0 ${f(breath - rise)})`);
    const tilt = nod.step(tiltTo, dt);
    headG.setAttribute('transform', `rotate(${f(tilt)} 0 -176)`);
    if (hairBack) hairBack.setAttribute('transform', `rotate(${f(hairLag.step(tilt * 0.6, dt))} 0 -200)`);
    const blink = ((t + o.x) % 4.4) < 0.13 ? 0.12 : 1;
    fc.eyes.forEach((e) => e.setAttribute('ry', f(2.4 * blink)));
    fc.mouth.setAttribute('d', fc.shape(0));
    [hl, hr].forEach((h, i) => {
      const side = i ? 1 : -1, y = lift[i].step(h[1], dt), x = h[0], raised = (-92 - y) / 52;
      arms[i].setAttribute('d', `M${side * 27},-154 Q${f(side * (38 + raised * 14))},${f(-118 + raised * 6)} ${f(x)},${f(y)}`);
      hands[i].setAttribute('cx', f(x)); hands[i].setAttribute('cy', f(y));
    });
  };
}
// The judge, standing behind the bench, reading and now and then looking up.
function judge(R, x) {
  R.people += 1;
  R.anchors.judge = [x, 262 - 196 * SC, 262 - 226 * SC];
  const fig = el('g', { transform: `translate(${x} 262) scale(${SC})`, style: 'cursor:pointer' }, R.folk);
  const upper = el('g', {}, fig);
  rect(upper, -6, -178, 12, 22, '#B07E5D');
  fill(upper, K.ink, 'M-32,-162 Q0,-172 32,-162 L44,-2 L-44,-2 Z'); fill(upper, K.white, 'M-10,-165 L0,-148 L10,-165Z');
  const headG = el('g', {}, upper);
  circ(headG, 0, -196, 22, '#C99470');
  fill(headG, '#9AA0AE', 'M-23,-196 Q-24,-224 0,-222 Q24,-224 23,-196 Q16,-212 0,-212 Q-16,-212 -23,-196Z');
  const fc = face(headG, 0);
  const specs = el('g', { fill: 'none', stroke: K.ink, 'stroke-width': 1.6 }, headG);
  circ(specs, -8, -193, 6, 'none'); circ(specs, 8, -193, 6, 'none'); line(specs, K.ink, 1.6, 'M-2,-193 H2');
  const nod = spring(22, 7, 8);
  let actT = -1, next = 4;
  fig.addEventListener('pointerdown', () => { if (actT < 0) actT = 0; });
  return (t, dt) => {
    if (actT < 0 && t > next) actT = 0;
    let up = 0;
    if (actT >= 0) { actT += dt; up = actT < 0.5 ? ease(actT / 0.5) : actT < 2.2 ? 1 : 1 - ease((actT - 2.2) / 0.6); if (actT > 2.8) { actT = -1; next = t + 8; } }
    upper.setAttribute('transform', `translate(0 ${f(Math.sin(t * 1.3) * 0.9)})`);
    headG.setAttribute('transform', `rotate(${f(nod.step(8 - up * 10 + wobble(t * 0.4), dt))} 0 -176) translate(0 ${f(3 - up * 4)})`);
    const blink = (t % 5.1) < 0.13 ? 0.12 : 1;
    fc.eyes.forEach((e) => { e.setAttribute('cy', f(-192 - up * 3)); e.setAttribute('ry', f(2.4 * blink * (1 - 0.3 * (1 - up)))); });
    specs.setAttribute('transform', `translate(0 ${f(1 - up * 2)})`);
    fc.mouth.setAttribute('d', fc.shape(up));
  };
}

// ---- the rooms ----
const DAY = { wall: ['#FFF7DF', '#FBEDC6'], floor: '#E6DCC0', skirt: '#FFFFFF' };
const NIGHT = { night: true, wall: ['#1B2A7A', '#0E1A66'], floor: '#000F5D', skirt: '#16236F' };
const SX = 300;
function home(host, id, label, o) {
  const R = frame(host, id, label, o.night ? NIGHT : Object.assign({}, DAY, o.warm ? { wall: ['#FFF1C7', '#F8DE9E'], floor: '#E2CF9E' } : {}));
  [windowPiece(R, 52, 40, 118, 108), curtains(R, 52, 40, 118, 108), picture(R, 350, 54), shelf(R, 486, 62, 104, 208), lamp(R, 456, o.night || o.warm), sideTable(R, 144),
    rug(R, SX), couch(R, SX), sarah(R, Object.assign({ x: SX }, o.sarah)), o.bulb ? bulb(R, SX - 50, 46) : null].forEach((u) => u && R.ups.push(u));
  return R;
}
// The clerk's office with the clerk behind the counter and Sarah in front of it. Both stand near the
// middle, because a caption covers the left of the picture and the panel covers the right.
function hallTalk(host, id, label, clerk, her) {
  const R = frame(host, id, label, { wall: ['#F7F8FB', '#EEF0F6'], floor: '#E3E6EF', skirt: '#FFFFFF' });
  [pendant(R, 110, 46), pendant(R, 490, 46), clock(R, 60, 150, 18), plant(R, 556, 1.15), plant(R, 60, 1.0),
    person(R, Object.assign({ x: 326, look: CLERK, name: 'clerk' }, clerk))].forEach((u) => u && R.ups.push(u));
  counter(R, 270, 112, R.folk);
  const plate = el('g', {}, R.folk);  // the sign is on the counter, so the wall above is free for what people say
  rect(plate, 284, 200, 84, 22, K.navy, 4);
  el('text', { x: 326, y: 215, 'text-anchor': 'middle', 'font-size': 9, 'font-weight': 700, 'letter-spacing': 0.8, fill: K.white, 'font-family': '"Public Sans",system-ui,sans-serif' }, plate).textContent = 'CLERK';
  R.ups.push(person(R, Object.assign({ x: 224, look: SARAH, name: 'sarah' }, her)));
  return R;
}
const ROOMS = {
  hall_ask: (h, id) => hallTalk(h, id, 'At the clerk’s counter, Sarah asks a question and the clerk explains', { mood: 1, gesture: 'explain' }, { mood: -1, gesture: 'ask' }),
  hall_no: (h, id) => hallTalk(h, id, 'At the clerk’s counter, the clerk says sorry and Sarah looks let down', { mood: -1, gesture: 'sorry' }, { mood: -2, gesture: 'still' }),
  office_lawyer: (h, id) => {
    const R = frame(h, id, 'In a law office, Sarah asks a lawyer at a desk, who explains', DAY);
    [windowPiece(R, 60, 40, 118, 108), curtains(R, 60, 40, 118, 108), person(R, { x: 330, look: LAWYER, name: 'lawyer', mood: 1, gesture: 'explain' })].forEach((u) => u && R.ups.push(u));
    shelf(R, 470, 62, 118, 208, LAW, 4); picture(R, 380, 70); desk(R, 272, 130, R.folk);
    R.ups.push(person(R, { x: 222, look: SARAH, name: 'sarah', mood: -1, gesture: 'ask' }));
    return R;
  },
  home_worry: (h, id) => home(h, id, 'Sarah sits on her couch by day, reading the court form, worried', { sarah: { mood: -1, prop: 'paper', gesture: 'look', lines: 1 } }),
  home_glad: (h, id) => home(h, id, 'Sarah sits on her couch by day, reading, and understands', { bulb: true, sarah: { mood: 1, prop: 'paper', gesture: 'nod', lines: 3 } }),
  night_unsure: (h, id) => home(h, id, 'At night, Sarah sits on her couch looking at her phone, unsure', { night: true, sarah: { mood: -1, prop: 'phone', gesture: 'look' } }),
  night_upset: (h, id) => home(h, id, 'At night, Sarah sits on her couch looking at her phone, upset', { night: true, sarah: { mood: -2, prop: 'phone', gesture: 'sigh', sweat: true } }),
  home_end: (h, id) => home(h, id, 'Sarah sits on her couch in warm evening light, at ease', { warm: true, sarah: { mood: 2, prop: 'paper', gesture: 'glad', lines: 5 } }),
  hall: (h, id) => {
    const R = frame(h, id, 'The clerk’s office: a counter, a sign and a clock', { wall: ['#F7F8FB', '#EEF0F6'], floor: '#E3E6EF', skirt: '#FFFFFF' });
    sign(R, 210, 34, 180, 'CLERK OF COURTS'); counter(R, 0, 190);
    rect(R.things, 246, 104, 108, 70, K.woodD, 4); rect(R.things, 251, 109, 98, 60, '#DCC69E', 2);
    [[258, 116, 26, 34, -3], [290, 114, 24, 30, 2], [320, 118, 22, 28, -2], [262, 152, 40, 12, 1], [308, 150, 34, 14, -1]].forEach(([px, py, pw, ph, a]) => {
      rect(R.things, px, py, pw, ph, K.white, 1.5, { transform: `rotate(${a} ${px} ${py})` }); circ(R.things, px + pw / 2, py + 3, 1.6, '#B3261E');
    });
    [pendant(R, 110, 46), pendant(R, 490, 46), clock(R, 420, 70, 20), plant(R, 556, 1.15)].forEach((u) => u && R.ups.push(u));
    return R;
  },
  office: (h, id) => {
    const R = frame(h, id, 'A law office: a desk, law books and a window', DAY);
    [windowPiece(R, 241, 40, 118, 108), curtains(R, 241, 40, 118, 108), plant(R, 44, 1.15)].forEach((u) => u && R.ups.push(u));
    shelf(R, 470, 62, 118, 208, LAW, 4); picture(R, 110, 70); desk(R, 215, 170);
    return R;
  },
  court_ask: (h, id) => {
    const R = frame(h, id, 'In a courtroom, Sarah stands before a judge who reads at the bench', { wall: ['#F7F8FB', '#FFF7DF'], floor: '#E3E6EF', skirt: '#A88F66' });
    wainscot(R);
    [tallWindow(R, 40), tallWindow(R, 504), scales(R, 262, 140), judge(R, 344)].forEach((u) => u && R.ups.push(u));
    bench(R, 244, 200);
    R.ups.push(person(R, { x: 190, look: SARAH, name: 'sarah', mood: -1, gesture: 'still' }));
    return R;
  },
  court: (h, id) => {
    const R = frame(h, id, 'A courtroom: a judge reads at the bench', { wall: ['#F7F8FB', '#FFF7DF'], floor: '#E3E6EF', skirt: '#A88F66' });
    wainscot(R);
    [tallWindow(R, 60), tallWindow(R, 484), scales(R, 216, 140), judge(R, SX)].forEach((u) => u && R.ups.push(u));
    bench(R, 190, 220);
    return R;
  },
};

// ---- draw every room on the page, then move the one that is showing ----
const stageEl = document.querySelector('.stage');
const built = [];
document.querySelectorAll('[data-bg]').forEach((host, n) => {
  const key = host.getAttribute('data-bg');
  if (host === stageEl || !ROOMS[key] || host.classList.contains('step')) return;
  const R = ROOMS[key](host, 'lr' + n);
  R.svg.setAttribute('data-people', R.people);
  R.svg.setAttribute('data-anchors', JSON.stringify(R.anchors));  // where each person's head is, for speech bubbles
  // A host may ask for part of the room (data-view, as a viewBox). The whole of that part is shown,
  // never cropped, and the card around it (the nearest [data-scenecard]) is told the wall's colour
  // at the top of the view, so words placed above the picture sit on the same wall.
  const view = host.getAttribute('data-view');
  if (view) {
    R.svg.setAttribute('viewBox', view);
    R.svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
    const card = host.closest('[data-scenecard]');
    if (card) card.style.setProperty('--wall', R.wallAt(parseFloat(view.split(/\s+/)[1])));
  }
  built.push({ key, host, R });
});
// On a page with no pinned picture, only the rooms in or near the window are moved.
const inView = new Set();
const gated = !stageEl && 'IntersectionObserver' in window;
if (gated) {
  const io = new IntersectionObserver((es) => es.forEach((e) => (e.isIntersecting ? inView.add(e.target) : inView.delete(e.target))), { rootMargin: '120px' });
  built.forEach((b) => io.observe(b.host));
}
let windAim = 0.25, windNow = 0.25, lastX = null, lastT = 0;
window.addEventListener('pointermove', (e) => {
  const now = performance.now();
  if (lastX !== null) windAim = clamp(windAim + ((e.clientX - lastX) / Math.max(8, now - lastT)) * 0.8, -2.4, 2.4);
  lastX = e.clientX; lastT = now;
});
let first = true;
run((t, dt) => {
  windAim = lerp(windAim, 0.25 + 0.25 * Math.sin(t * 0.21) + 0.15 * Math.sin(t * 0.67), 0.012);
  windNow = lerp(windNow, windAim, 0.05);
  const showing = stageEl ? stageEl.getAttribute('data-bg') : null;
  built.forEach((b) => {
    const moving = stageEl && stageEl.contains(b.host) ? b.key === showing : (!gated || inView.has(b.host));
    if (first || moving) b.R.ups.forEach((u) => u(t, dt, windNow));
  });
  first = false;
});
document.documentElement.setAttribute('data-live-rooms', built.length);
