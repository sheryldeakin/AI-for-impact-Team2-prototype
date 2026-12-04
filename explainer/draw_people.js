/* Draw the people and the rooms for a page, at build time.

   usage: node explainer/draw_people.js < cast.json
   cast.json is { people: { id: [who, options, extra] }, scenes: { id: [[piece, [args]], ...] } }.
   A person: `who` is sarah, clerk, judge or person; options are the kit's (pose, mood, hs,
   colours and so on); `extra` is "bulb" for the idea lamp. Each stands on y = 0 in a box 140
   wide and 250 tall.
   A scene: a list of the kit's pieces in drawing order (room, win, lamp, couch, table, bench,
   plant, sign, a person ...), each with its arguments, in a room 600 wide and 320 tall with the
   floor at 258. An argument written "C.name" is a colour from the kit's palette. A scene is
   sized to cover its box, so its sides are cropped on a narrow screen: keep what matters near
   x = 300.
   Prints { people: { id: svg }, scenes: { id: svg } }. The kit (people-kit.js) is the journey
   map's, so the people and rooms match it. */
"use strict";
global.window = {};
require("./people-kit.js");
require("./parts.js");  // our own parts for this story, added to the kit
const K = global.window.PeopleKit;
const colour = v => (typeof v === "string" && v.indexOf("C.") === 0 ? K.C[v.slice(2)] : v);
const deep = v => (v && typeof v === "object" && !Array.isArray(v) ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, colour(x)])) : colour(v));
let raw = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", d => { raw += d; });
process.stdin.on("end", () => {
  const cast = JSON.parse(raw), out = { people: {}, scenes: {} };
  for (const id of Object.keys(cast.people || {})) {
    const [who, opt, extra] = cast.people[id];
    if (!K[who]) throw new Error("no such figure: " + who);
    let inner = K[who](Object.assign({ x: 0, y: 0 }, deep(opt)));
    if (extra === "bulb") inner += K.bulb(46, -222);
    out.people[id] = '<svg viewBox="-70 -246 140 250" width="100%" height="100%" preserveAspectRatio="xMidYMax meet" focusable="false">' + inner + "</svg>";
  }
  for (const id of Object.keys(cast.scenes || {})) {
    let inner = "";
    for (const [piece, args] of cast.scenes[id]) {
      if (typeof K[piece] !== "function") throw new Error("no such piece: " + piece);
      inner += K[piece].apply(null, args.map(deep));
    }
    out.scenes[id] = '<svg viewBox="0 0 600 320" width="100%" height="100%" preserveAspectRatio="xMidYMid slice" focusable="false">' + inner + "</svg>";
  }
  process.stdout.write(JSON.stringify(out));
});
