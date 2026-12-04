/* The people. This is the character kit from the team's journey map (one function draws a person
   from a pose, a mood and a few colours; sarah, clerk and judge are presets), with its palette
   changed to this site's navy and gold. The people, the presets and the room pieces are used here; the
   journey map's own scenes are left in so the kit stays in one piece. Its movement is the ja-*
   keyframes in people.css. */
(function () {
  const C = { ink: '#000F5D', sage: '#2b3a8a', sage2: '#8794D6', deep: '#1B2A7A', mint: '#F7F8FB', mint2: '#E3E6EF', leaf: '#FFF1C7', sand: '#F6D98A', sand2: '#FFF7DF', wood: '#CDB48A', woodD: '#A88F66', white: '#FFFFFF', line: '#D9DDE8', grey: '#5C6685', red: '#B3261E', skin: '#E8B793', skinS: '#D39C77', hair: '#5B3A29', pants: '#1B2A7A' };
  const F = 'font-family="-apple-system,BlinkMacSystemFont,system-ui,sans-serif"';
  const P = (d, f, x = '') => `<path d="${d}" fill="${f}" ${x}/>`;
  const S = (d, c, w = 2, x = '') => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${x}/>`;
  const R = (x, y, w, h, f, rx = 0, e = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}" fill="${f}" ${e}/>`;
  const O = (x, y, r, f, e = '') => `<circle cx="${x}" cy="${y}" r="${r}" fill="${f}" ${e}/>`;
  const E = (x, y, rx, ry, f, e = '') => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${f}" ${e}/>`;
  const T = (x, y, t, size, f, w = 600, a = 'middle', ls = 0) => `<text x="${x}" y="${y}" font-size="${size}" fill="${f}" font-weight="${w}" text-anchor="${a}" letter-spacing="${ls}" ${F}>${t}</text>`;
  const G = (tr, inner) => `<g transform="${tr}">${inner}</g>`;
  let K = 0; const dl = () => ((K++ * 0.73) % 4).toFixed(2);
  const AN = (name, dur, inner, extra = '', tf = 'ease-in-out') => `<g style="animation:${name} ${dur}s ${tf} ${dl()}s infinite;${extra}">${inner}</g>`;
  const rain = (x, y, w, h) => Array.from({ length: 6 }, (_, i) => AN('ja-rain', 1.5 + (i % 3) * .3, S(`M${x + 10 + i * (w - 20) / 5},${y + 8 + (i % 2) * 14} l-3,14`, '#8E9C94', 1.5), '', 'linear')).join('');
  const ST = `stroke="${C.line}" stroke-width="1.5"`;

  function paper(x, y, w, h, n, o = {}) {
    let s = R(x, y, w, h, C.white, 3, ST);
    const gap = Math.min(9, (h - 14) / Math.max(n, 1));
    for (let i = 0; i < n; i++) { const ln = R(x + 6, y + 8 + i * gap, (w - 12) * (i % 3 === 2 ? 0.6 : 1), 3, i < (o.filled || 0) ? C.sage2 : C.line, 1.5); s += o.type && i === (o.filled || 0) - 1 ? AN('ja-type', 4, ln, 'transform-box:fill-box;transform-origin:0 50%', 'ease-out') : ln; }
    return o.rot ? G(`rotate(${o.rot} ${x + w / 2} ${y + h / 2})`, s) : s;
  }

  const ARMS = {
    down: ['M-27,-154 Q-38,-122 -34,-94', -34, -92, 'M27,-154 Q38,-122 34,-94', 34, -92],
    phone: ['M-27,-154 Q-38,-122 -34,-94', -34, -92, 'M27,-154 Q52,-150 20,-184', 20, -184],
    hold: ['M-27,-154 Q-38,-116 -6,-124', -6, -124, 'M27,-154 Q38,-116 6,-124', 6, -124],
    hug: ['M-27,-154 Q-42,-116 16,-128', 16, -128, 'M27,-154 Q42,-112 -16,-124', -16, -124],
    give: ['M-27,-154 Q-38,-122 -34,-94', -34, -92, 'M27,-154 Q46,-126 70,-134', 70, -134],
    point: ['M-27,-154 Q-38,-122 -34,-94', -34, -92, 'M27,-154 Q50,-166 74,-184', 74, -184],
    write: ['M-27,-154 Q-12,-108 44,-110', 44, -110, 'M27,-154 Q42,-110 64,-114', 64, -114],
    read: ['M-27,-154 Q-36,-120 -14,-132', -14, -132, 'M27,-154 Q36,-120 14,-132', 14, -132],
    knees: ['M-27,-154 Q-30,-108 14,-100', 14, -100, 'M27,-154 Q36,-112 36,-98', 36, -98]
  };

  function face(m, o) {
    const k = C.ink; let s = '';
    if (o.down) s += S('M-11,-191 Q-8,-188 -5,-191', k, 2) + S('M5,-191 Q8,-188 11,-191', k, 2);
    else s += AN('ja-blink', 5.5, O(-8, -194, 2.4, k) + O(8, -194, 2.4, k), 'transform-box:fill-box;transform-origin:center');
    if (m < 0) { const t = (m <= -2 ? 2.5 : 1) + (o.strain || 0) * 1.1, oy = (-202 + t * 0.35).toFixed(1), iy = (-204 - t).toFixed(1); s += S(`M-13,${oy} L-4,${iy} M4,${iy} L13,${oy}`, k, 2.2); }
    else s += S('M-13,-204 Q-8,-207 -4,-205 M4,-205 Q8,-207 13,-204', k, 2);
    if (o.strain >= 2 && m < 0) s += o.strain >= 3 ? P('M19,-212 Q25,-201 19,-196 Q13,-201 19,-212Z', '#9CC3D5') : P('M18,-207 Q22.5,-199 18,-195.5 Q13.5,-199 18,-207Z', '#9CC3D5');
    if (o.fear) s += E(0, -182, 3.5, 4.5, k);
    else if (m <= -2.5) s += S('M-7,-179 Q0,-186 7,-179', k, 2);
    else if (m <= -1.5) s += S('M-6,-181 Q0,-184 6,-181', k, 2);
    else if (m < 0) s += S('M-5,-182 L6,-183', k, 2);
    else if (m < 1) s += S('M-6,-183 Q0,-180 6,-183', k, 2);
    else if (m < 2) s += S('M-8,-184 Q0,-176 8,-184', k, 2);
    else s += P('M-8,-185 Q0,-173 8,-185 Z', k);
    if (m >= 1) s += O(-13, -186, 3.5, '#E79A84', 'opacity=".45"') + O(13, -186, 3.5, '#E79A84', 'opacity=".45"');
    if (o.tear) s += AN('ja-tear', 2.6, P('M14,-190 Q16.5,-185 14,-182 Q11.5,-185 14,-190Z', '#9CC3D5'), '', 'ease-in');
    return s;
  }

  function person(o) {
    const sil = o.sil, f = c => sil || c;
    const sk = f(o.skin || C.skin), sks = f(o.skinS || C.skinS), hair = f(o.hair || C.hair), top = f(o.robe || o.top || C.sage2), pants = f(o.pants || C.pants);
    const hs = o.hs || 'long', dy = o.slump ? 8 : 0;
    let g = '';
    if (hs === 'long') g += P('M-24,-200 Q-30,-232 0,-228 Q30,-232 24,-200 L28,-160 Q16,-162 16,-176 L-16,-176 Q-16,-162 -28,-160 Z', hair, `transform="translate(0,${dy})"`);
    if (hs === 'bun') g += O(0, -228 + dy, 9, hair);
    g += R(-6, -178, 12, 22, sks);
    if (o.robe) g += P('M-32,-162 L32,-162 L44,-2 L-44,-2 Z', top);
    else if (o.sit) g += R(-18, -94, 60, 18, pants, 9) + R(22, -84, 14, 82, pants, 6) + R(32, -84, 14, 82, pants, 6) + E(32, -4, 10, 5, f(C.ink)) + E(44, -4, 10, 5, f(C.ink));
    else g += R(-17, -92, 14, 88, pants, 6) + R(3, -92, 14, 88, pants, 6) + E(-12, -4, 10, 5, f(C.ink)) + E(12, -4, 10, 5, f(C.ink));
    if (!o.robe) g += P('M-30,-162 Q0,-172 30,-162 L35,-86 Q0,-80 -35,-86 Z', top);
    if (o.top2 && !sil) g += o.robe ? P('M-10,-163 L0,-146 L10,-163Z', o.top2) : P('M-7,-165 L7,-165 L5,-90 L-5,-90Z', o.top2);
    let h = O(0, -196, 22, sk);
    if (hs === 'long') h += P('M-23,-198 Q-22,-224 2,-222 Q22,-221 23,-200 Q12,-214 -2,-212 Q-14,-210 -23,-198Z', hair);
    else h += P('M-23,-196 Q-24,-224 0,-222 Q24,-224 23,-196 Q16,-212 0,-212 Q-16,-212 -23,-196Z', hair);
    if (hs === 'cap') h += P('M-24,-204 Q0,-234 24,-204 Z', f(o.cap || C.ink)) + P('M14,-208 L40,-205 L14,-200Z', f(o.cap || C.ink));
    if (!sil) h += face(o.mood ?? 0, o);
    if (o.glasses && !sil) h += `<g fill="none" stroke="${C.ink}" stroke-width="1.6"><circle cx="-8" cy="-194" r="6"/><circle cx="8" cy="-194" r="6"/><path d="M-2,-194 H2"/></g>`;
    g += G(`translate(0,${dy})`, sil ? h : AN('ja-tilt', 7, h, 'transform-box:fill-box;transform-origin:50% 100%'));
    const pose = o.pose || 'down', a = ARMS[pose];
    let props = '';
    if (!sil && pose === 'phone') props += R(12, -206, 11, 22, C.ink, 2.5);
    if (!sil && pose === 'hold') props += R(-11, -152, 22, 34, C.ink, 3.5) + AN('ja-glow', 3, R(-8, -148, 16, 25, C.leaf, 1.5));
    if (!sil && pose === 'read') props += paper(-21, -176, 42, 52, 4, { filled: o.lines ?? 2 }) + (o.letter || '');
    if (!sil && pose === 'give' && o.holding) props += paper(60, -162, 30, 38, 3, { filled: 3 });
    if (sil || ['hold', 'read', 'hug', 'write', 'knees'].includes(pose)) {
      const arms = S(a[0], top, 11) + S(a[3], top, 11) + props + O(a[1], a[2], 6, sk) + O(a[4], a[5], 6, sk);
      const am = sil ? null : pose === 'hold' ? ['ja-tap', 1.4] : pose === 'write' ? ['ja-write', 1] : pose === 'read' && (o.mood ?? 0) <= -2 ? ['ja-tremble', .5] : null;
      g += am ? AN(am[0], am[1], arms) : arms;
    } else {
      g += S(a[0], top, 11) + O(a[1], a[2], 6, sk);
      const right = S(a[3], top, 11) + props + O(a[4], a[5], 6, sk);
      const am = pose === 'phone' ? ['ja-arm-a', 3] : pose === 'give' ? ['ja-arm-a', 3.6] : pose === 'point' ? ['ja-arm-b', 2.6] : null;
      g += am ? `<g transform="translate(27,-154)">${AN(am[0], am[1], G('translate(-27,154)', right), 'transform-origin:0 0')}</g>` : right;
    }
    const s = o.s || 1;
    return G(`translate(${o.x},${o.y}) scale(${o.flip ? -s : s},${s})`, (() => { let b = sil ? g : AN(o.slump ? 'ja-sigh' : 'ja-breathe', o.slump ? 6 : 4.6, g, 'transform-box:fill-box;transform-origin:50% 100%'); if (!sil && pose === 'hug') b = AN('ja-body', 5, b, 'transform-box:fill-box;transform-origin:50% 100%'); if (o.walk) b = AN('ja-walk', .9, b); return b; })());
  }
  let CUR = null;
  const sarah = o => person(Object.assign({ hs: 'long', top: C.sage2, top2: C.sand2 }, o, CUR || {}));
  const clerk = o => person(Object.assign({ hs: 'bun', skin: '#A26A48', skinS: '#8B583A', hair: '#2A2321', top: C.sand, top2: C.white, pants: C.ink }, o));
  const judge = o => person(Object.assign({ hs: 'short', hair: '#C3C8C4', skin: '#EFC9A6', skinS: '#D9AE8A', robe: C.ink, top2: C.white, glasses: true }, o));
  const DENIED = G('rotate(-12 0 -150)', R(-18, -159, 36, 15, C.white, 2, `stroke="${C.red}" stroke-width="2"`) + T(0, -148, 'DENIED', 8, C.red, 800));
  const SEAL = O(11, -134, 6, C.sage) + O(11, -134, 3.5, 'none', `stroke="${C.sand}" stroke-width="1.2"`);

  const room = (wall, floor, w = 600, fy = 258) => R(0, 0, w, 320, wall) + R(0, fy, w, 320 - fy, floor) + R(0, fy, w, 3, 'rgba(34,55,43,0.08)');
  const win = (x, y, w, h, sky, night) => R(x - 7, y - 7, w + 14, h + 14, C.white, 5) + R(x, y, w, h, sky, 2) + (night ? O(x + w * .7, y + h * .32, 13, C.sand2) + O(x + w * .7 + 6, y + h * .32 - 4, 11, sky) + O(x + w * .25, y + h * .2, 1.5, C.sand2) + O(x + w * .4, y + h * .7, 1.2, C.sand2) : O(x + w * .25, y + h * .3, 10, 'rgba(255,255,255,0.7)')) + R(x + w / 2 - 2.5, y, 5, h, C.white) + R(x, y + h / 2 - 2.5, w, 5, C.white) + R(x - 14, y + h + 5, w + 28, 8, C.white, 3);
  const door = (x, y, w, h, col, open, inside = '') => R(x - 7, y - 7, w + 14, h + 7, C.white, 3) + (open
    ? R(x, y, w, h, open) + inside + AN('ja-swing', 5, P(`M${x},${y} L${x - w * .42},${y + 12} L${x - w * .42},${y + h - 2} L${x},${y + h}Z`, col) + O(x - w * .34, y + h * .55, 3.5, C.woodD), 'transform-box:fill-box;transform-origin:100% 50%')
    : R(x, y, w, h, col) + R(x + 10, y + 12, w - 20, h * .36, 'rgba(34,55,43,0.05)', 3) + R(x + 10, y + h * .5, w - 20, h * .42, 'rgba(34,55,43,0.05)', 3) + O(x + 14, y + h * .55, 4, C.woodD));
  const plant = (x, y, s = 1) => G(`translate(${x},${y}) scale(${s})`, AN('ja-sway', 6, E(-10, -44, 8, 22, '#52796F', 'transform="rotate(-28 -10 -44)"') + E(10, -46, 8, 22, '#84A98C', 'transform="rotate(26 10 -46)"') + E(0, -54, 8, 26, '#3E5D53'), 'transform-box:fill-box;transform-origin:50% 100%') + P('M-15,0 L15,0 L18,-26 L-18,-26Z', C.wood));
  const table = (x, y, w, b) => R(x, y, w, 9, C.wood, 3) + R(x + 10, y + 9, 7, b - y - 9, C.woodD) + R(x + w - 17, y + 9, 7, b - y - 9, C.woodD);
  const chair = (x, y, b) => R(x - 30, y - 74, 8, 74, C.woodD, 3) + R(x - 30, y - 4, 56, 8, C.woodD, 3) + R(x - 26, y + 4, 6, b - y - 4, C.woodD) + R(x + 16, y + 4, 6, b - y - 4, C.woodD);
  const counter = (x, y, w) => R(x, y + 10, w, 320 - y, C.mint2) + R(x - 6, y, w + 12, 12, C.white, 4, ST) + R(x + 20, y + 44, w - 40, 3, 'rgba(34,55,43,0.06)');
  const sign = (x, y, w, t, f = C.ink, c = C.white) => R(x, y, w, 24, f, 6) + T(x + w / 2, y + 16, t, 10, c, 700, 'middle', 1.2);
  const clock = (x, y, r, sp = 40) => O(x, y, r, C.white, `stroke="${C.ink}" stroke-width="${Math.max(1.5, r / 8)}"`) + S(`M${x},${y} L${x + r * .45},${y + r * .2}`, C.ink, Math.max(1.5, r / 9)) + `<g style="animation:ja-spin ${sp}s linear infinite;transform-box:fill-box;transform-origin:center">` + S(`M${x},${y + r * .6} L${x},${y - r * .6}`, C.ink, Math.max(1.5, r / 9), `stroke-dasharray="0 ${r * .6} ${r * .6}"`) + '</g>';
  const bubble = (x, y, w, h, inner, tx) => AN('ja-float', 5, R(x, y, w, h, C.white, Math.min(h / 2, 16), ST) + P(`M${tx - 7},${y + h - 1} L${tx},${y + h + 11} L${tx + 7},${y + h - 1}Z`, C.white) + inner);
  const mag = (x, y, s = 1) => G(`translate(${x},${y}) scale(${s})`, O(0, 0, 7, 'none', `stroke="${C.sage}" stroke-width="3"`) + S('M5,5 L11,11', C.sage, 3.5));
  const bulb = (x, y) => O(x, y - 2, 9, C.sand) + R(x - 4, y + 7, 8, 5, C.woodD, 1.5) + S(`M${x},${y - 17} V${y - 20} M${x - 13},${y - 10} L${x - 16},${y - 12} M${x + 13},${y - 10} L${x + 16},${y - 12}`, C.woodD, 2);
  const phoneBig = (x, y, w, h, inner) => R(x, y, w, h, C.ink, 16) + R(x + 6, y + 14, w - 12, h - 28, C.white, 6) + R(x + w / 2 - 12, y + 6, 24, 3, C.deep, 1.5) + inner;
  const check = (x, y, r) => O(x, y, r, C.sage) + S(`M${x - r * .42},${y + r * .02} L${x - r * .1},${y + r * .32} L${x + r * .45},${y - r * .32}`, C.white, r * .2);
  const bench = (x, y, w) => R(x, y, w, 320 - y, C.deep, 6) + R(x - 10, y - 10, w + 20, 14, C.sage, 4) + O(x + w / 2, y + 50, 22, C.sage) + O(x + w / 2, y + 50, 15, 'none', `stroke="${C.sand}" stroke-width="2"`);
  const scales = (x, y) => S(`M${x},${y} V${y + 52} M${x - 30},${y + 8} H${x + 30} M${x - 14},${y + 52} H${x + 14}`, C.woodD, 3) + S(`M${x - 30},${y + 8} L${x - 40},${y + 30} M${x - 30},${y + 8} L${x - 20},${y + 30} M${x + 30},${y + 8} L${x + 20},${y + 30} M${x + 30},${y + 8} L${x + 40},${y + 30}`, C.woodD, 1.6) + P(`M${x - 42},${y + 30} Q${x - 30},${y + 42} ${x - 18},${y + 30}Z`, C.woodD) + P(`M${x + 18},${y + 30} Q${x + 30},${y + 42} ${x + 42},${y + 30}Z`, C.woodD);
  const lamp = (x, y, on, fl) => (on ? AN(fl ? 'ja-flicker' : 'ja-glow', fl ? 3 : 4, O(x, y + 10, 80, C.sand, 'opacity=".16"')) : '') + R(x - 2, y + 20, 4, 236 - y, C.woodD) + P(`M${x - 22},${y + 22} L${x - 14},${y} L${x + 14},${y} L${x + 22},${y + 22}Z`, on ? C.sand : '#B9C0BB') + R(x - 16, 254, 32, 6, C.woodD, 3);
  const couch = (x, y, w) => R(x, y, w, 70, C.sage, 20) + R(x - 12, y + 36, w + 24, 50, C.deep, 16) + R(x - 16, y + 24, 30, 62, C.sage, 14) + R(x + w - 14, y + 24, 30, 62, C.sage, 14);
  const cal = (x, y) => { let s = R(x, y, 74, 70, C.white, 6, ST) + R(x, y, 74, 16, C.sage, 6) + R(x, y + 10, 74, 6, C.sage); for (let i = 0; i < 12; i++) { const cx = x + 10 + (i % 4) * 18, cy = y + 28 + Math.floor(i / 4) * 14; s += i < 9 ? S(`M${cx - 4},${cy - 4} L${cx + 4},${cy + 4} M${cx + 4},${cy - 4} L${cx - 4},${cy + 4}`, C.grey, 1.6) : O(cx, cy, 2, C.line); } return s; };
  const trash = (x, y) => P(`M${x - 22},${y - 50} L${x + 22},${y - 50} L${x + 17},${y} L${x - 17},${y}Z`, '#A3AFA8') + O(x - 8, y - 54, 10, C.white, ST) + O(x + 9, y - 58, 9, C.white, ST) + O(x + 34, y - 7, 8, C.white, ST);
  const tree = (x, y) => R(x - 5, y - 70, 10, 70, C.woodD, 3) + AN('ja-sway', 7, O(x, y - 110, 46, C.sage2) + O(x - 26, y - 84, 30, C.sage) + O(x + 24, y - 90, 28, C.deep), 'transform-box:fill-box;transform-origin:50% 100%');
  const court = (x, w) => { let s = P(`M${x - 16},96 L${x + w / 2},40 L${x + w + 16},96Z`, C.white, `stroke="${C.line}" stroke-width="2"`) + R(x - 16, 96, w + 32, 10, C.white, 0, ST) + R(x, 106, w, 146, C.mint) + R(x + w / 2 - 24, 170, 48, 82, C.deep, 3); for (let i = 0; i < 6; i++) s += R(x + 10 + i * (w - 32) / 5, 112, 12, 138, C.white, 3); return s + R(x - 24, 250, w + 48, 8, C.white, 0, ST) + R(x - 36, 258, w + 72, 8, C.white, 0, ST) + O(x + w / 2, 72, 10, 'none', `stroke="${C.line}" stroke-width="2"`); };
  const card = (x, y, w, h, rot, n, hi) => AN('ja-float', 4 + Math.abs(rot) % 3, G(`rotate(${rot} ${x + w / 2} ${y + h / 2})`, R(x, y, w, h, C.white, 8, ST) + R(x, y, w, 16, C.line, 8) + R(x, y + 8, w, 8, C.line) + O(x + 10, y + 8, 2.5, C.white) + O(x + 18, y + 8, 2.5, C.white) + Array.from({ length: n }, (_, i) => R(x + 10, y + 26 + i * 11, (w - 20) * (i % 2 ? .7 : 1), 4, i === hi ? C.sage2 : C.line, 2)).join('')));
  const rack = (x, y) => { let s = R(x, y, 92, 112, C.white, 6, ST); const cs = [C.sage2, C.sand, C.leaf, C.sand2]; for (let r = 0; r < 3; r++) { s += R(x + 6, y + 34 + r * 34, 80, 3, C.line); for (let i = 0; i < 4; i++) s += R(x + 9 + i * 19, y + 10 + r * 34, 15, 24, cs[(i + r) % 4], 2); } return s; };
  const petition = (x, y, w, h, filled, total, extra = '') => R(x, y, w, h, C.white, 8, ST) + T(x + 14, y + 22, 'PETITION FOR ORDER OF PROTECTION', 7, C.grey, 700, 'start', .6) + T(x + 14, y + 42, 'Describe what happened', 10, C.ink, 600, 'start') + Array.from({ length: total }, (_, i) => { const ln = R(x + 14, y + 54 + i * 12, (w - 28) * (i % 3 === 2 ? .65 : 1), 5, i < filled ? C.sage2 : C.line, 2.5); return i === filled - 1 ? AN('ja-type', 4, ln, 'transform-box:fill-box;transform-origin:0 50%', 'ease-out') : ln; }).join('') + extra;
  const courtroom = () => room(C.sand2, '#E6D9BB') + Array.from({ length: 7 }, (_, i) => R(20 + i * 84, 20, 70, 226, '#EEE3C9', 6)).join('');

  const SC = {
    1: () => room('#2E463B', '#22372B', 1200) + win(150, 58, 150, 120, '#1A2A22', true) + lamp(400, 100, true, true) + E(600, 292, 230, 18, C.deep) + R(1010, 70, 70, 54, C.deep, 4) + R(1018, 78, 54, 38, C.sage, 2) + door(860, 70, 110, 188, C.white, '#5E7F73', AN('ja-lurk', 6, person({ x: 905, y: 262, s: .86, hs: 'short', sil: '#16241D' }))) + plant(1110, 258, 1.1) + sarah({ x: 600, y: 290, pose: 'phone', mood: -3, fear: true }) + [0, 1].map(i => `<g style="animation:ja-ring 2s ease-out ${i}s infinite;transform-box:fill-box;transform-origin:center">${O(634, 92, 10, 'none', `stroke="${C.sand}" stroke-width="2"`)}</g>`).join('') + bubble(640, 46, 128, 34, T(704, 68, 'Calling police', 12, C.ink, 600), 652),
    '2a': () => room(C.mint, C.sand2) + win(70, 50, 110, 90, C.mint2) + couch(70, 176, 220) + sarah({ x: 160, y: 296, sit: true, pose: 'hold', mood: -2 }) + bubble(130, 22, 210, 34, mag(152, 37, .9) + T(170, 43, 'restraining order indiana', 11, C.ink, 500, 'start') + AN('ja-caret', 1, R(310, 33, 1.5, 13, C.ink), '', 'linear'), 170) + door(470, 66, 100, 192, C.white) + O(484, 160, 6, C.sand) + R(366, 268, 48, 24, C.woodD, 4) + person({ x: 400, y: 292, hs: 'cap', skin: '#C99470', skinS: '#B07E5D', hair: '#3B2A20', top: C.deep, cap: C.sage, pants: C.ink, pose: 'give' }),
    '2b': () => R(0, 0, 600, 320, C.sand2) + AN('ja-cloud', 14, E(150, 46, 34, 12, C.white) + E(176, 40, 24, 12, C.white)) + AN('ja-cloud', 18, E(480, 30, 30, 10, C.white) + E(502, 25, 20, 10, C.white)) + R(0, 258, 600, 62, C.line) + tree(90, 262) + court(250, 290) + sign(325, 116, 140, 'CLERK OF COURTS') + sarah({ x: 190, y: 300, mood: -2, walk: true }),
    '3a': () => room(C.mint, C.sand2) + card(250, 26, 120, 80, -10, 4, -1) + card(400, 36, 160, 110, 8, 6, -1) + card(440, 156, 140, 90, -6, 5, -1) + phoneBig(300, 66, 130, 204, R(314, 92, 102, 16, C.mint, 8) + mag(326, 100, .6) + [0, 1, 2, 3].map(i => (i === 1 ? AN('ja-glow', 2.4, R(314, 120 + i * 30, 102, 22, C.leaf, 5)) : R(314, 120 + i * 30, 102, 22, C.mint, 5))).join('') + T(365, 165, 'Protection order', 9, C.ink, 700)) + sarah({ x: 170, y: 296, pose: 'hold', mood: -1 }),
    '3b': () => room(C.mint, C.sand2) + rack(70, 60) + sign(330, 34, 180, 'PROTECTION ORDERS', C.sage) + clerk({ x: 420, y: 300, pose: 'give', flip: true, holding: true, mood: 1 }) + counter(300, 176, 300) + sarah({ x: 200, y: 300, pose: 'give', mood: -1 }),
    '4a': () => room(C.sand2, C.mint) + win(60, 46, 110, 90, C.mint2) + chair(190, 216, 292) + sarah({ x: 190, y: 292, sit: true, pose: 'hold', mood: 0 }) + table(230, 200, 140, 292) + petition(390, 28, 180, 214, 3, 9, AN('ja-pulse', 2.4, R(404, 200, 84, 22, C.sand, 11) + T(446, 215, '1 incident', 10.5, C.ink, 700), 'transform-box:fill-box;transform-origin:center')),
    '4b': () => room(C.mint, C.sand2) + R(250, 30, 150, 108, C.white, 8, ST) + T(325, 50, 'REPEATED CONDUCT', 8, C.sage, 800, 'middle', .8) + [0, 1, 2].map(i => O(266, 68 + i * 22, 4, C.sage2) + R(276, 65 + i * 22, 100, 6, C.line, 3)).join('') + chair(170, 216, 292) + sarah({ x: 170, y: 292, sit: true, pose: 'write', mood: 1 }) + bubble(84, 18, 44, 40, AN('ja-glow', 2, bulb(106, 40)), 124) + table(200, 200, 180, 292) + paper(244, 150, 64, 50, 6, { filled: 6, rot: -4, type: true }) + clerk({ x: 470, y: 300, pose: 'point', flip: true, mood: 1 }),
    '5a': () => room(C.mint, C.sand2) + plant(70, 258, 1) + sarah({ x: 180, y: 296, pose: 'hold', mood: 2 }) + phoneBig(300, 50, 130, 210, AN('ja-pop', 3, check(365, 126, 30), 'transform-box:fill-box;transform-origin:center') + T(365, 182, 'Petition filed', 12, C.ink, 700) + R(326, 198, 78, 8, C.line, 4) + R(336, 212, 58, 8, C.line, 4)) + S('M440,160 Q480,130 486,90', C.sage2, 2, 'stroke-dasharray="4 6" style="animation:ja-dash 1.4s linear infinite"') + AN('ja-drift', 4, G('translate(480,84) rotate(-20)', P('M0,0 L44,-14 L20,8 Z', C.white, ST) + P('M20,8 L44,-14 L24,18Z', C.leaf))),
    '5b': () => room(C.mint, C.sand2) + sign(360, 34, 140, 'FILING', C.sage) + clerk({ x: 440, y: 300, pose: 'give', flip: true, mood: 1 }) + counter(300, 176, 300) + paper(300, 128, 56, 48, 4, { filled: 4, rot: -8 }) + AN('ja-stamp', 4, G('rotate(-14 328 156)', R(304, 146, 48, 18, C.white, 3, `stroke="${C.sage}" stroke-width="2"`) + T(328, 159, 'FILED', 10, C.sage, 800)), 'transform-box:fill-box;transform-origin:center', 'ease-out') + sarah({ x: 210, y: 300, pose: 'give', mood: 1 }),
    '6a': () => room('#E7ECE8', C.sand2) + win(50, 50, 120, 100, C.mint2) + clock(310, 70, 24, 6) + cal(370, 40) + table(430, 214, 110, 292) + R(462, 144, 44, 70, C.ink, 8) + R(466, 154, 36, 50, C.white, 3) + AN('ja-wiggle', 3, O(484, 172, 7, 'none', `stroke="${C.grey}" stroke-width="1.6"`), 'transform-box:fill-box;transform-origin:50% 0') + T(484, 196, 'No updates', 6.5, C.grey, 600) + sarah({ x: 220, y: 296, pose: 'hug', mood: -2 }),
    '6b': () => room(C.mint, C.sand2) + clock(540, 60, 22) + clerk({ x: 430, y: 300, flip: true, mood: 0 }) + counter(330, 176, 270) + sarah({ x: 220, y: 300, mood: -1 }) + bubble(150, 22, 92, 34, T(196, 44, 'How long?', 11, C.ink, 600), 204) + bubble(330, 28, 54, 34, clock(357, 45, 9), 376),
    '7a': () => courtroom() + AN('ja-tip', 5, scales(90, 70), 'transform-box:fill-box;transform-origin:50% 0') + judge({ x: 300, y: 276, pose: 'read', lines: 1 }) + bench(160, 160, 280),
    '7b': () => courtroom() + AN('ja-tip', 5, scales(90, 70), 'transform-box:fill-box;transform-origin:50% 0') + judge({ x: 300, y: 276, pose: 'read', lines: 4 }) + paper(388, 108, 46, 44, 4, { filled: 4, rot: 6 }) + paper(394, 104, 46, 44, 4, { filled: 4, rot: -3 }) + bench(160, 160, 280),
    '8a': () => room('#E7ECE8', C.mint) + win(420, 50, 120, 100, C.mint2) + chair(200, 216, 292) + sarah({ x: 200, y: 292, sit: true, pose: 'read', mood: -3, tear: true, slump: true, letter: DENIED, lines: 1 }),
    '8b': () => room(C.mint, C.sand2) + win(60, 50, 120, 100, C.mint2) + plant(520, 258, 1.2) + sarah({ x: 300, y: 296, pose: 'read', mood: 0, letter: SEAL, lines: 3 }),
    '9a': () => room('#CDD6D0', '#B8C3BC') + win(70, 50, 110, 90, '#AEBAB3') + rain(70, 50, 110, 90) + lamp(470, 100, false) + chair(260, 216, 292) + sarah({ x: 260, y: 292, sit: true, pose: 'knees', mood: -3, slump: true, down: true }) + trash(390, 292) + R(140, 282, 30, 9, C.ink, 3),
    '9b': () => room(C.mint, C.sand2) + rack(300, 50) + sign(296, 18, 100, 'REFILING', C.sage) + clerk({ x: 470, y: 300, pose: 'point', flip: true, mood: 1 }) + counter(390, 176, 210) + sarah({ x: 220, y: 300, mood: 1 })
  };

  const wrap = (inner, vb = '0 0 1200 320') => `<svg viewBox="${vb}" width="100%" height="100%" preserveAspectRatio="xMidYMid slice" style="display:block">${inner}</svg>`;
  const halves = (id, a, b) => `<defs><clipPath id="${id}c"><rect width="600" height="320"/></clipPath><linearGradient id="${id}g" x1="0" x2="1"><stop offset="0" stop-color="#FDFDFC" stop-opacity="0"/><stop offset=".5" stop-color="#FDFDFC" stop-opacity="1"/><stop offset="1" stop-color="#FDFDFC" stop-opacity="0"/></linearGradient></defs><g clip-path="url(#${id}c)">${a}</g><g transform="translate(600,0)"><g clip-path="url(#${id}c)">${b}</g></g><rect x="566" y="0" width="68" height="320" fill="url(#${id}g)"/>`;


  const doc = (x, y, w, h, label, o = {}) => G(`rotate(${o.rot || 0} ${x + w / 2} ${y + h / 2})`, (o.dash ? R(x, y, w, h, 'rgba(255,255,255,0.45)', 4, `stroke="${C.grey}" stroke-width="1.5" stroke-dasharray="4 4"`) : R(x, y, w, h, o.fill || C.white, 4, ST) + [0, 1, 2, 3].map(i => R(x + 8, y + 26 + i * 8, (w - 16) * (i % 2 ? .6 : 1), 3, C.line, 1.5)).join('')) + T(x + w / 2, y + 16, label, 9, o.dash ? C.grey : C.ink, 800, 'middle', .3) + (o.dash ? T(x + w / 2, y + h / 2 + 10, '?', 18, C.grey, 700) : ''));
  const lock = (x, y) => S(`M${x - 5},${y} V${y - 5} Q${x - 5},${y - 11} ${x},${y - 11} Q${x + 5},${y - 11} ${x + 5},${y - 5} V${y}`, C.ink, 2) + R(x - 8, y, 16, 12, C.ink, 2);
  const star = (x, y, r) => P(Array.from({ length: 10 }, (_, i) => { const a = Math.PI / 5 * i - Math.PI / 2, rr = i % 2 ? r * .45 : r; return (i ? 'L' : 'M') + (x + rr * Math.cos(a)).toFixed(1) + ',' + (y + rr * Math.sin(a)).toFixed(1); }).join(' ') + 'Z', C.sand);
  Object.assign(SC, {
    r2a: () => room(C.mint, C.sand2) + sarah({ x: 150, y: 296, pose: 'hold', mood: -2 }) + AN('ja-float', 6, R(270, 26, 290, 228, C.white, 10, ST) + T(288, 50, 'Protection order forms', 12, C.ink, 700, 'start') + R(470, 36, 74, 20, C.sand, 10) + T(507, 50, '31 documents', 9, C.ink, 700) + Array.from({ length: 9 }, (_, i) => R(288, 66 + i * 20, 12, 14, C.leaf, 2) + R(308, 70 + i * 20, 150 + (i % 3) * 40, 5, C.line, 2.5)).join('')) + bubble(118, 22, 48, 36, T(142, 47, '?', 20, C.sage, 800), 140),
    r2b: () => room(C.mint, C.sand2) + sign(330, 34, 180, 'FORMS & HELP', C.sage) + clerk({ x: 450, y: 300, pose: 'point', flip: true, mood: 1 }) + counter(300, 176, 300) + doc(316, 116, 50, 62, 'PO', { rot: -6 }) + doc(350, 112, 50, 62, 'PO', { rot: 4 }) + sarah({ x: 210, y: 300, mood: -1 }),
    f3a: () => room(C.sand2, C.mint) + sarah({ x: 140, y: 296, pose: 'hold', mood: -1 }) + AN('ja-float', 5, doc(250, 62, 84, 108, 'PO-0100', { rot: -4 })) + AN('ja-float', 6, doc(350, 70, 84, 108, 'PO-0102', { rot: 5 })) + AN('ja-float', 7, doc(462, 36, 76, 96, 'PO-0104', { dash: true, rot: 3 }) + doc(462, 146, 76, 96, 'PNW-0102', { dash: true, rot: -3 })),
    f3b: () => room(C.mint, C.sand2) + sign(330, 34, 180, 'PROTECTION ORDERS', C.sage) + clerk({ x: 520, y: 300, pose: 'give', flip: true, mood: 1 }) + counter(300, 176, 300) + doc(304, 112, 52, 66, 'PO-0100', { rot: -8 }) + doc(348, 108, 52, 66, 'PO-0102', { rot: -1 }) + doc(392, 112, 52, 66, 'PO-0104', { rot: 7, fill: '#D7E7DB' }) + sarah({ x: 210, y: 300, pose: 'give', mood: 0 }),
    c5a: () => room(C.mint, C.sand2) + sarah({ x: 150, y: 296, pose: 'hold', mood: 0 }) + phoneBig(290, 40, 150, 220, T(365, 78, 'Upload documents', 11, C.ink, 700) + R(304, 92, 122, 30, C.mint, 6) + T(318, 111, 'Petition', 10, C.ink, 600, 'start') + check(410, 107, 8) + R(304, 130, 122, 30, C.white, 6, `stroke="${C.grey}" stroke-dasharray="4 4"`) + T(318, 149, 'PO-0104', 10, C.grey, 600, 'start') + R(330, 210, 70, 24, C.sage, 12) + T(365, 226, 'Submit', 10, C.white, 700)),
    c5b: () => room('#E7ECE8', C.sand2) + R(300, 150, 160, 108, '#D6DBD7', 8) + R(290, 130, 180, 26, C.line, 6) + AN('ja-glow', 1.6, R(318, 120, 124, 12, C.leaf, 3)) + R(320, 176, 120, 8, C.white, 2) + sarah({ x: 210, y: 300, pose: 'give', mood: -0.5 }) + [0, 1, 2, 3].map(i => R(490 + i, 210 - i * 4, 54, 40, C.white, 2, ST)).join('') + T(517, 196, 'Public', 9, C.ink, 700) + [0, 1].map(i => R(490 + i, 132 - i * 4, 54, 40, '#D7E7DB', 2, ST)).join('') + lock(517, 112) + T(517, 162, 'Confidential', 8, C.ink, 700) + T(380, 112, '× 8 copies', 11, C.ink, 700),
    i7a: () => room(C.mint, C.sand2) + sarah({ x: 150, y: 296, pose: 'hold', mood: 1 }) + phoneBig(280, 40, 140, 220, R(300, 74, 100, 64, C.mint, 6) + P('M300,74 L350,112 L400,74', 'none', `stroke="${C.sage}" stroke-width="2"`) + T(350, 164, 'Filing accepted', 11, C.ink, 700) + R(304, 178, 92, 6, C.line, 3) + R(314, 192, 72, 6, C.line, 3)) + [0, 1, 2, 3].map(i => paper(460 + i * 3, 150 - i * 10, 70, 52, 3, {})).join('') + T(500, 226, 'Review queue', 10, C.grey, 700),
    i7b: () => room(C.mint, C.sand2) + sign(360, 34, 140, 'INTAKE', C.sage) + clerk({ x: 480, y: 300, mood: 1, flip: true }) + counter(320, 176, 280) + R(350, 110, 90, 60, C.ink, 5) + R(355, 115, 80, 46, C.leaf, 2) + T(395, 142, 'PO case', 10, C.ink, 700) + R(388, 170, 14, 6, C.ink) + sarah({ x: 210, y: 300, mood: 1 }),
    h8b: () => courtroom() + AN('ja-tip', 5, scales(90, 70), 'transform-box:fill-box;transform-origin:50% 0') + judge({ x: 280, y: 276, pose: 'read', lines: 4 }) + bench(140, 160, 280) + sarah({ x: 520, y: 300, pose: 'point', flip: true, mood: 0 }),
    s10b: () => R(0, 0, 600, 320, C.sand2) + R(0, 258, 600, 62, C.line) + R(300, 92, 280, 166, C.white) + P('M286,96 L440,30 L594,96Z', C.deep) + win(330, 120, 60, 54, C.mint2) + door(470, 110, 80, 148, C.white, '#3E5D53', AN('ja-lurk', 6, person({ x: 510, y: 262, s: .78, hs: 'short', sil: '#16241D' }))) + person({ x: 380, y: 300, hs: 'cap', skin: '#C99470', skinS: '#B07E5D', hair: '#3B2A20', top: C.ink, top2: C.sand, cap: C.ink, pants: C.ink, pose: 'give', holding: true, mood: 0 }) + star(370, 150, 5) + tree(110, 262),
    e11a: () => room('#CDD6D0', '#B8C3BC') + win(60, 50, 110, 90, '#AEBAB3') + rain(60, 50, 110, 90) + door(390, 66, 100, 192, '#EEF1EF') + sarah({ x: 250, y: 296, pose: 'hug', mood: -2 }),
    e11b: () => room(C.sand2, C.sand) + lamp(80, 100, true) + win(170, 50, 120, 96, C.mint2) + plant(530, 258, 1.2) + door(400, 66, 100, 192, C.white) + O(414, 150, 5, C.sage) + AN('ja-glow', 4, O(450, 160, 80, C.sand, 'opacity=".3"')) + sarah({ x: 300, y: 296, pose: 'read', mood: 1, letter: SEAL, lines: 4 })
  });
  const MAP = { 1: ['2a', '2b'], 2: ['r2a', 'r2b'], 3: ['f3a', 'f3b'], 4: ['4a', '4b'], 5: ['c5a', 'c5b'], 6: ['5a', '5b'], 7: ['i7a', 'i7b'], 8: ['7a', 'h8b'], 9: ['8a', '8b'], 10: ['9a', 's10b'], 11: ['e11a', 'e11b'] };
  function stageScene(n, md) { if (n === 0) return wrap(SC[1]()); const [x, y] = MAP[n]; md = md || {}; CUR = md.a != null ? { mood: md.a, strain: md.strainA || 0 } : null; const A = SC[x](); CUR = md.b != null ? { mood: md.b, strain: md.strainB || 0 } : null; const B = SC[y](); CUR = null; return wrap(halves('jb' + n, A, B)); }
  function scene(n) {
    if (n === 1) return wrap(SC[1]());
    return wrap(halves('ja' + n, SC[n + 'a'](), SC[n + 'b']()));
  }
  function ending() {
    const a = room('#CDD6D0', '#B8C3BC') + win(60, 50, 110, 90, '#AEBAB3') + rain(60, 50, 110, 90) + door(390, 66, 100, 192, '#EEF1EF') + sarah({ x: 250, y: 296, pose: 'hug', mood: -2 });
    const b = room(C.sand2, C.sand) + lamp(80, 100, true) + win(170, 50, 120, 96, C.mint2) + plant(530, 258, 1.2) + door(400, 66, 100, 192, C.white) + O(414, 150, 5, C.sage) + AN('ja-glow', 4, O(450, 160, 80, C.sand, 'opacity=".3"')) + sarah({ x: 300, y: 296, pose: 'read', mood: 1, letter: SEAL, lines: 4 });
    return wrap(halves('jaend', a, b));
  }
  function hero() {
    return wrap(`<defs><clipPath id="jahero"><circle cx="200" cy="200" r="196"/></clipPath></defs><g clip-path="url(#jahero)">${R(0, 0, 400, 400, C.sand2)}${room(C.mint, C.sand2, 400, 300)}${R(0, 300, 400, 100, C.sand2)}${win(40, 70, 120, 110, C.mint2)}${plant(338, 300, 1.4)}${sarah({ x: 210, y: 520, s: 1.75, pose: 'hug', mood: -1 })}</g>`, '0 0 400 400');
  }
  function mood(e, ring, on) {
    const fill = on ? ring : e <= -2 ? '#F3E3C8' : e < 0 ? '#F7EFDF' : e < 1 ? '#F1F4F0' : '#D7E7DB';
    const k = on ? '#FFFFFF' : C.ink;
    const c = Math.max(-4, Math.min(4, e * 1.5));
    let s = O(0, 0, 11, fill, `stroke="${ring}" stroke-width="2"`) + O(-4, -2, 1.5, k) + O(4, -2, 1.5, k) + S(`M-5,${4.5 - c / 3} Q0,${4.5 + c * .8} 5,${4.5 - c / 3}`, k, 1.5);
    if (e <= -2) s += S('M-6.5,-5.5 L-2.5,-7 M2.5,-7 L6.5,-5.5', k, 1.2);
    if (e <= -3) s += P('M7,0 Q8.6,3 7,4.6 Q5.4,3 7,0Z', '#9CC3D5');
    return `<svg viewBox="-13 -13 26 26" width="100%" height="100%" style="display:block">${s}</svg>`;
  }
  const ICON = {
    system: (l, d) => P('M3,9 L12,3 L21,9Z', l) + S('M3,9 L12,3 L21,9Z', d, 1.6) + R(6, 11, 2.6, 7.5, l) + R(10.7, 11, 2.6, 7.5, l) + R(15.4, 11, 2.6, 7.5, l) + R(3, 19, 18, 2.4, d, 1),
    touch: (l, d) => O(12, 12, 9.5, l) + O(12, 12, 4.5, d),
    systems: (l, d) => R(2, 5, 14, 10, l, 2) + R(2, 5, 14, 10, 'none', 2, `stroke="${d}" stroke-width="1.6"`) + R(7, 17, 4, 2, d) + R(15, 9, 7, 12, d, 1.5) + R(16.3, 10.6, 4.4, 8, l, .8),
    docs: (l, d) => P('M6,2 H14 L19,7 V22 H6Z', l) + S('M6,2 H14 L19,7 V22 H6Z M14,2 V7 H19', d, 1.5) + R(9, 12, 7, 1.8, d, .9) + R(9, 16, 5, 1.8, d, .9),
    people: (l, d) => O(16, 8.5, 3, l) + P('M12.5,20 Q13.5,13.5 17,13.5 Q21,13.5 21.5,20Z', l) + O(9, 8, 3.5, d) + P('M2.5,20 Q3,12.5 9,12.5 Q15,12.5 15.5,20Z', d),
    time: (l, d) => O(12, 12, 9.5, l) + S('M12,7 V12 L15.5,14.5', d, 2),
    pain: (l, d) => P('M13,2 L5,13 H11 L10,22 L19,10 H13Z', l) + S('M13,2 L5,13 H11 L10,22 L19,10 H13Z', d, 1.5),
    opp: (l, d) => O(12, 10, 7.5, l) + S('M12,5.5 Q8.5,6.5 8.5,10', d, 1.5) + R(9, 17.5, 6, 2, d, 1) + R(10, 20.5, 4, 2, d, 1),
    back: (l, d) => R(3, 4, 18, 16, l, 3) + R(3, 4, 18, 16, 'none', 3, `stroke="${d}" stroke-width="1.5"`) + O(9, 12, 2.6, d) + S('M13,10 H18 M13,14 H17', d, 1.5),
    metric: (l, d) => R(3, 13, 4, 8, l, 1) + R(10, 8, 4, 13, l, 1) + R(17, 4, 4, 17, d, 1) + S('M3,10 L10,5 L15,7 L21,2', d, 1.5),
    open: (l, d) => O(12, 12, 9.5, l) + S('M9.2,9.5 Q9.2,6.5 12,6.5 Q14.8,6.5 14.8,9.2 Q14.8,11 12,12.2 V14', d, 1.8) + O(12, 17.4, 1.3, d),
    fail: (l, d) => P('M12,3 L22,20.5 H2Z', l) + R(11, 9, 2, 6.5, d, 1) + O(12, 17.6, 1.3, d)
  };
  const TONE = { open: ['#F3E3C8', '#A88F66'], back: ['#E7E9E5', '#7C827E'], fail: ['#FFD9D6', '#FF3B30'], pain: ['#F3E3C8', '#22372B'], opp: ['#CFE0D4', '#3E5D53'] };
  function icon(name, size = 18) {
    const [l, d] = TONE[name] || ['#D5E5D9', '#52796F'];
    return `<svg viewBox="0 0 24 24" width="${size}" height="${size}" style="display:block">${ICON[name](l, d)}</svg>`;
  }
  window.PeopleKit = { person, sarah, clerk, judge, bulb, C, room, win, door, plant, table, chair, counter, sign, bubble, phoneBig, lamp, couch, bench, rack, check, R, O, E, P, S, T, G, AN };
})();
