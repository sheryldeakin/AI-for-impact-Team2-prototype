/* How the guide routed each question in the test set, as counts.
       node tests/guide_breakdown.js            prints JSON
       node tests/guide_breakdown.js --list     also lists every typed question and its route
   The pitch deck reads these counts, so a question answered directly and a question offered as a
   suggestion are reported apart. It uses the real router and the real catalog, as test_guide.js does. */
"use strict";
var fs = require("fs"), path = require("path");
var root = path.join(__dirname, "..");
function load(p) { return fs.readFileSync(path.join(root, p), "utf8"); }

global.window = global;
new Function(load("src/petition-data.js"))();
new Function(load("src/tracker-asks.js"))();
new Function(load("src/clerk-asks.js"))();
var GUIDE = require(path.join(root, "src/guide.js"));
var CATALOG = require(path.join(root, "src/catalog.js"));
var TERMS = require(path.join(root, "src/terms.js"));
var register = JSON.parse(load("sources/tracker/project/tracker_sources.json"));
var urls = JSON.parse(load("src/petition-sources.json"));
var built = CATALOG.build({ register: register, trackerAsk: global.TRACKER_ASK, clerkAsk: global.CLERK_ASK, petition: global.PETITION3, petitionUrls: urls, terms: TERMS });
var probes = JSON.parse(load("tests/probes.json"));

function hasRef(e, refs) { return !!e && e.refs.some(function (r) { return refs.indexOf(r) >= 0; }); }

var out = {
  typed: probes.typed.length,
  /* Questions with one intended answer. */
  one_answer: 0, direct_right: 0, direct_wrong: 0, offered_right: 0, offered_without_right: 0, no_response: 0,
  /* Questions that name two things, where the test expects both to be offered. */
  two_things: 0, two_things_both_offered: 0,
  /* Questions the test only requires not to be answered directly. */
  must_not_answer: 0, must_not_answer_held: 0,
  out_of_scope: probes.none.length, out_of_scope_no_answer: 0,
  advice: probes.refuse.length, advice_declined: 0,
  suggestions: []
};
var list = [];

probes.typed.forEach(function (p) {
  var r = GUIDE.route(p.q, built.catalog, { scope: p.scope });
  var shown = r.kind === "suggest" ? r.entries.map(function (e) { return e.q; }) : (r.entry ? [r.entry.q] : []);
  list.push({ q: p.q, kind: r.kind, shown: shown });
  if (p.notAnswer) {
    out.must_not_answer++;
    if (r.kind !== "answer") out.must_not_answer_held++;
  } else if (p.all) {
    out.two_things++;
    if (r.kind === "suggest" && p.all.every(function (ref) { return r.entries.some(function (e) { return hasRef(e, [ref]); }); })) out.two_things_both_offered++;
  } else {
    out.one_answer++;
    if (r.kind === "answer" || r.kind === "nosource") { if (hasRef(r.entry, p.offer)) out.direct_right++; else out.direct_wrong++; }
    else if (r.kind === "suggest") { if (r.entries.some(function (e) { return hasRef(e, p.offer); })) out.offered_right++; else out.offered_without_right++; }
    else out.no_response++;
  }
  if (r.kind === "suggest") out.suggestions.push({ q: p.q, offered: shown });
});
probes.none.forEach(function (q) { if (GUIDE.route(q, built.catalog, {}).kind === "none") out.out_of_scope_no_answer++; });
probes.refuse.forEach(function (q) { if (GUIDE.route(q, built.catalog, {}).kind === "refusal") out.advice_declined++; });

if (process.argv.indexOf("--list") >= 0) out.list = list;
console.log(JSON.stringify(out, null, 1));
