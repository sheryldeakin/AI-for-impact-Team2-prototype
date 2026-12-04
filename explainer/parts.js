/* Our own parts, drawn for this story, added to the journey map's kit (people-kit.js).

   Each part is a function that returns SVG for a room 600 wide and 320 tall with the floor at
   y = 258, built from the kit's own shapes (R rectangle, O circle, E ellipse, P filled path,
   S stroked path, T text, G group, AN animated group) and its palette C, so a new part matches
   the people and rooms already there. To add a part: write it here, add it to the list at the
   bottom, and use its name in a scene (see build_scroll.py and build_gallery.py). */
"use strict";
(function () {
  const K = (typeof window !== "undefined" ? window : global.window).PeopleKit;
  const { R, O, E, P, S, T, G, AN, C } = K;
  const SPINES = ["#FEB903", "#8794D6", "#B3261E", "#52796F", "#F6D98A", "#2b3a8a", "#CDB48A", "#84A98C"];

  /* A bookshelf with rows of books, some leaning. */
  const shelf = (x, y, w, h, wood = C.wood, back = C.woodD) => {
    let s = R(x, y, w, h, back, 4) + R(x - 4, y - 6, w + 8, 8, wood, 3);
    const rows = Math.max(2, Math.round(h / 58)), rh = (h - 8) / rows;
    for (let r = 0; r < rows; r++) {
      const by = y + 4 + r * rh;
      let bx = x + 6, i = r * 3;
      while (bx < x + w - 14) {
        const bw = 7 + ((i * 5) % 6), bh = rh - 12 - ((i * 7) % 9), lean = (i % 7 === 3);
        const book = R(bx, by + rh - 6 - bh, bw, bh, SPINES[i % SPINES.length], 1.5);
        s += lean ? G(`rotate(-9 ${bx} ${by + rh - 6})`, book) : book;
        bx += bw + (lean ? 6 : 2); i++;
      }
      s += R(x, by + rh - 6, w, 6, wood, 2);
    }
    return s;
  };

  /* A rug under the furniture. */
  const rug = (x, y, w, f = C.sage2, edge = C.sand) => E(x, y, w / 2, 14, edge) + E(x, y, w / 2 - 8, 9, f);

  /* A framed picture on the wall. */
  const frame = (x, y, w, h, sky = C.mint2) =>
    R(x - 5, y - 5, w + 10, h + 10, C.wood, 3) + R(x, y, w, h, sky, 1) + P(`M${x},${y + h} L${x + w * .35},${y + h * .45} L${x + w * .6},${y + h * .75} L${x + w * .8},${y + h * .55} L${x + w},${y + h}Z`, C.sage2) + O(x + w * .75, y + h * .28, h * .12, C.sand);

  /* Curtains either side of a window drawn with the kit's win(x, y, w, h). */
  const curtains = (x, y, w, h, f = C.sand) =>
    R(x - 22, y - 16, w + 44, 6, C.woodD, 3) +
    P(`M${x - 20},${y - 10} Q${x - 4},${y + h * .5} ${x - 18},${y + h + 18} L${x - 34},${y + h + 18} Q${x - 26},${y + h * .5} ${x - 30},${y - 10}Z`, f) +
    P(`M${x + w + 20},${y - 10} Q${x + w + 4},${y + h * .5} ${x + w + 18},${y + h + 18} L${x + w + 34},${y + h + 18} Q${x + w + 26},${y + h * .5} ${x + w + 30},${y - 10}Z`, f);

  /* A small table with a mug that steams. */
  const sideTable = (x, y, b = 258) =>
    R(x - 24, y, 48, 7, C.wood, 3) + R(x - 3, y + 7, 6, b - y - 7, C.woodD) + E(x, b, 16, 4, C.woodD) +
    R(x - 8, y - 14, 14, 14, C.white, 3) + S(`M${x + 6},${y - 11} q7,4 0,8`, C.white, 2.5) +
    AN("ja-float", 3.2, S(`M${x - 3},${y - 18} q-3,-5 0,-9 M${x + 2},${y - 19} q3,-5 0,-9`, "#C9CFE0", 1.6));

  /* The light a phone throws on a face at night. */
  const phoneGlow = (x, y, r = 70) => AN("ja-glow", 3, O(x, y, r, "#B9C4F5", 'opacity=".22"') + O(x, y, r * .55, "#DDE3FA", 'opacity=".25"'));

  /* An open book on a stand: the court's glossary. */
  const glossary = (x, y) =>
    R(x - 4, y, 8, 258 - y, C.woodD) + E(x, 258, 22, 5, C.woodD) + P(`M${x - 40},${y - 2} L${x + 40},${y - 2} L${x + 34},${y + 8} L${x - 34},${y + 8}Z`, C.wood) +
    P(`M${x - 38},${y - 30} Q${x - 19},${y - 38} ${x},${y - 30} L${x},${y - 2} Q${x - 19},${y - 10} ${x - 38},${y - 2}Z`, C.white, `stroke="${C.line}" stroke-width="1.5"`) +
    P(`M${x + 38},${y - 30} Q${x + 19},${y - 38} ${x},${y - 30} L${x},${y - 2} Q${x + 19},${y - 10} ${x + 38},${y - 2}Z`, C.white, `stroke="${C.line}" stroke-width="1.5"`) +
    [0, 1, 2].map(i => R(x - 32, y - 26 + i * 6, 24, 2.5, i === 1 ? C.sand : C.line, 1) + R(x + 8, y - 26 + i * 6, 24, 2.5, C.line, 1)).join("") +
    AN("ja-glow", 2.6, R(x - 32, y - 20, 24, 2.5, "#FEB903", 1));

  /* Stars for a night window or wall. */
  const stars = (x, y, w, h, n = 9) => Array.from({ length: n }, (_, i) =>
    AN("ja-glow", 2 + (i % 4) * .7, O(x + ((i * 37) % w), y + ((i * 53) % h), 1 + (i % 3) * .5, "#FFF7DF"))).join("");

  Object.assign(K, { shelf, rug, frame, curtains, sideTable, phoneGlow, glossary, stars });
})();
