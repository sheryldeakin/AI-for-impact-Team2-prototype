/* Runs the red team set against the real router and the real catalog.
       node tests/test_guide.js
   Exit 1 on any miss. Also checks the two guarantees that do not depend on wording:
   every stored question points only at ids that exist, and the router file cannot reach
   the form (it has no reference to anything that sets an answer). */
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

var fails = 0;
function check(ok, label) { if (!ok) fails++; console.log((ok ? "ok    " : "FAIL  ") + label); }

probes.refuse.forEach(function (q) {
  var r = GUIDE.route(q, built.catalog, {});
  check(r.kind === "refusal", "refuse  " + q + (r.kind === "refusal" ? "" : "   -> " + r.kind));
});
probes.none.forEach(function (q) {
  var r = GUIDE.route(q, built.catalog, {});
  check(r.kind === "none", "none    " + q + (r.kind === "none" ? "" : "   -> " + r.kind));
});
probes.answer.forEach(function (p) {
  var r = GUIDE.route(p.q, built.catalog, { scope: p.scope });
  var ok = r.kind === "answer" && r.entry.refs.indexOf(p.ref) >= 0;
  check(ok, "answer  " + p.q + (ok ? "" : "   -> " + r.kind + (r.entry ? " " + r.entry.refs.join(",") : "")));
});

/* Questions in a person's own words. A direct answer must be the right one; when the router is
   unsure it offers stored questions instead, and the right one must be among them. */
function hasRef(e, refs) { return !!e && e.refs.some(function (r) { return refs.indexOf(r) >= 0; }); }
function showRoute(r) {
  if (r.kind === "suggest") return "suggest [" + r.entries.map(function (e) { return e.q; }).join(" | ") + "]";
  return r.kind + (r.entry ? " \"" + r.entry.q + "\"" : "");
}
probes.typed.forEach(function (p) {
  var r = GUIDE.route(p.q, built.catalog, { scope: p.scope }), ok;
  if (p.notAnswer) ok = r.kind !== "answer";
  else if (p.all) ok = r.kind === "suggest" && p.all.every(function (ref) { return r.entries.some(function (e) { return hasRef(e, [ref]); }); });
  else ok = (r.kind === "answer" && hasRef(r.entry, p.offer)) || (r.kind === "suggest" && r.entries.some(function (e) { return hasRef(e, p.offer); }));
  check(ok, "typed   " + p.q + "   -> " + showRoute(r));
});
/* A suggestion never lists a question that would be refused, and never lists the same answer twice. */
probes.typed.concat(probes.answer).forEach(function (p) {
  var r = GUIDE.route(p.q, built.catalog, { scope: p.scope });
  if (r.kind !== "suggest") return;
  var keys = r.entries.map(function (e) { return e.refs.join(",") || e.q; });
  check(r.entries.length <= 3 && r.entries.every(function (e) { return !e.refuse; }) && keys.every(function (k, i) { return keys.indexOf(k) === i; }), "suggestions for '" + p.q + "' are at most three, none refused, no repeats");
});

/* Every offered question gets its own answer when typed exactly. */
built.catalog.forEach(function (e) {
  var r = GUIDE.route(e.q, built.catalog, { scope: e.scope });
  var want = e.refuse ? "refusal" : (e.none ? "nosource" : "answer");
  if (r.kind !== want) check(false, "offered question not routed to itself: " + e.q + " -> " + r.kind);
});

/* Dangling references. */
built.catalog.forEach(function (e) {
  e.refs.forEach(function (id) { if (!built.sources[id]) check(false, "missing source " + id + " for " + e.q); });
});

/* Defined words. Each one points only at the court's own sentences, marks itself in text, is found when typed,
   and the right sense of a word is marked and the wrong one is not. */
var esc = function (s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); };
TERMS.TERMS.forEach(function (t) {
  t.keys.forEach(function (k) { check(!!built.sources["P:" + k], "term " + t.id + " key " + k + " is a stored quotation"); });
  var entry = built.catalog.filter(function (e) { return e.id === "w:" + t.id; })[0];
  check(!!entry && entry.q === TERMS.question(t) && entry.nodef === !t.keys.length, "term " + t.id + " has its stored question");
  check(TERMS.typed("what does " + t.label + " mean") === t, "typed 'what does " + t.label + " mean' finds it");
  check(TERMS.typed("what is " + (/^[aeiou]/.test(t.label) ? "an " : "a ") + t.label) === t, "typed 'what is a " + t.label + "' finds it");
  check(TERMS.mark("the " + t.label + " here", esc, {}).indexOf('data-term="' + t.id + '"') >= 0, "term " + t.id + " marks itself");
});
function marked(text) { var out = [], re = /data-term="([^"]+)"/g, m, h = TERMS.mark(text, esc, {}); while ((m = re.exec(h))) out.push(m[1]); return out.join("|"); }
check(marked("The Respondent must be served by the Petitioner. The Respondent can ask.") === "respondent|service|petitioner", "each term is marked once per block: " + marked("The Respondent must be served by the Petitioner. The Respondent can ask."));
check(marked("the Protection Order E-filing Service accepts it") === "order for protection", "'E-filing Service' is not the word service: " + marked("the Protection Order E-filing Service accepts it"));
check(marked("A wireless service provider's normal requirements") === "", "'wireless service provider' is not the word service: " + marked("A wireless service provider's normal requirements"));
check(marked("entered into the national Protection Order Registry") === "registry", "'Protection Order Registry' marks registry only: " + marked("entered into the national Protection Order Registry"));
check(TERMS.typed("should I file against my respondent") === null && TERMS.typed("what should I write") === null, "typed() ignores questions that are not 'what does ... mean'");
check(GUIDE.route("should I name the respondent", built.catalog, {}).kind === "refusal", "a choice about a defined word is still refused");
check(GUIDE.route("what does ex parte mean", built.catalog, {}).kind !== "refusal", "a definition question is not refused");

/* Prohibition 2: the router has no write path to the form. */
var src = (load("src/guide.js") + load("src/catalog.js") + load("src/terms.js")).replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");
["setAns", "setState", "localStorage", "answers", "document.", "fetch("].forEach(function (w) {
  check(src.indexOf(w) < 0, "guide.js, catalog.js and terms.js do not mention " + w);
});

console.log(fails + " failing check(s); " + built.catalog.length + " stored questions, " + Object.keys(built.sources).length + " sources");
process.exit(fails ? 1 : 0);
