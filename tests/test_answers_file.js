/* The petition's answers as a downloadable file, built without a browser.
       node tests/test_answers_file.js
   PREPARE.answersFile(answers, steps, now) returns the object that the review step downloads as
   petition-answers.json: one entry per stored answer that is not empty, in the order of the steps.
   Exit 1 on any fault. */
"use strict";
var fs = require("fs"), path = require("path");
var root = path.join(__dirname, "..");
function load(p) { return fs.readFileSync(path.join(root, p), "utf8"); }

global.window = global;
new Function(load("src/petition-data.js"))();
new Function(load("src/prepare.js"))();
var P = global.PETITION3, PREP = global.PREPARE;

var fails = 0, passed = 0;
function check(ok, label) { if (ok) passed++; else { fails++; console.log("FAIL  " + label); } }
function eq(a, b, label) { check(JSON.stringify(a) === JSON.stringify(b), label + " (got " + JSON.stringify(a) + ", want " + JSON.stringify(b) + ")"); }

var NOW = new Date("2026-12-04T12:00:00Z");
function make(a) { return PREP.answersFile(a, P.STEPS, NOW); }

var empty = make({});
eq(empty.answers, [], "no answers: no entries");
eq(empty.made, "2026-12-04T12:00:00.000Z", "made is an ISO date");
eq(empty.note, "Made in your browser. Nothing was sent.", "the note says nothing was sent");

var a = {
  rlast: "Doe", pfirst: "Ann", plast: "", pmiddle: "   ", county: "Marion", facts: ["hurt", "repeat"], reason: "dv", filedBecause: [],
  hhPeople: [{ first: "Cy", last: "Doe" }, {}], rplaces: "Work\nGym",
  inc: [{ date: "1 Jan 2026", place: "home", what: "He hit me", present: "Me" }], unrelated: "not a question"
};
var f = make(a), ids = f.answers.map(function (e) { return e.id; });
eq(ids, P.STEPS.reduce(function (acc, s) {
  var want = s.field.type === "group" ? s.field.items.map(function (i) { return i.id; }) : [s.id];
  return acc.concat(want.filter(function (id) { return id in a && id !== "plast" && id !== "pmiddle" && id !== "filedBecause"; }));
}, []), "entries follow the order of the steps, skip empty text and empty lists, and skip keys that are not questions");
check(ids.indexOf("pfirst") >= 0 && ids.indexOf("plast") < 0 && ids.indexOf("pmiddle") < 0, "a blank or spaces-only answer is left out");
check(ids.indexOf("filedBecause") < 0, "an empty list is left out");
check(ids.indexOf("unrelated") < 0, "an answer that no step asks for is left out");

var by = {}; f.answers.forEach(function (e) { by[e.id] = e; });
var st = {}; P.STEPS.forEach(function (s) { st[s.id] = s; });
eq(by.pfirst, { step: "pname", question: st.pname.title, section: st.pname.section, id: "pfirst", value: "Ann" }, "a group answer carries its step id, the step's title and section, its own id and value");
eq(by.facts.value, ["hurt", "repeat"], "a multiple choice keeps its stored list");
eq(by.hhPeople.value, [{ first: "Cy", last: "Doe" }, {}], "a list of records keeps its stored value");
eq(by.inc.step, "inc", "the incidents are one entry under their step");
eq(by.rplaces.value, "Work\nGym", "a text answer with two lines keeps both");

var steps = P.STEPS.filter(function (s) { return s.id === "county"; });
eq(PREP.answersFile(a, steps, NOW).answers.map(function (e) { return e.id; }), ["county"], "only the steps it is given are read");
check(!/^\d+$/.test(f.made) && !isNaN(Date.parse(f.made)), "made parses as a date");
check(JSON.stringify(f).indexOf("undefined") < 0, "the file serializes with no undefined");

console.log((fails ? "FAIL  " : "ok    ") + fails + " failing check(s), " + passed + " passing");
process.exit(fails ? 1 : 0);
