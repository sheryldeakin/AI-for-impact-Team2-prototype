/* Confidential values in public answers, tested without a browser.
       node tests/test_confidential.js
   Each case is checked both ways: what must be flagged, and what must not be. No flag may contain the
   confidential value itself. Exit 1 on any fault. */
"use strict";
var fs = require("fs"), path = require("path");
var root = path.join(__dirname, "..");
global.window = global;
new Function(fs.readFileSync(path.join(root, "src/confidential.js"), "utf8"))();
var C = global.CONFIDENTIAL;

var fails = 0, passed = 0;
function check(ok, label) { if (ok) passed++; else { fails++; console.log("FAIL  " + label); } }
function eq(a, b, label) { check(JSON.stringify(a) === JSON.stringify(b), label + " (got " + JSON.stringify(a) + ", want " + JSON.stringify(b) + ")"); }
function R(q, v, i) { return { question_id: q, row_index: i || 0, value: v }; }
function kinds(f) { return f.map(function (x) { return x.public_field + ":" + x.kind; }).sort(); }

/* ---- rows, in the database's shape ---- */
eq(kinds(C.check({ public: [R("inc.place", "1420 Maple Crest Ln, Fort Wayne, IN")], confidential: [R("phomeStreet", "1420 Maple Crest Ln, Fort Wayne, IN 46805")] })),
  ["inc.place:address"], "home address as the incident place");
eq(C.check({ public: [R("stayAddrStreet", "5410 north college avenue apt 2c indianapolis")], confidential: [R("phomeStreet", "5410 N College Ave, Apt 2C, Indianapolis, IN 46220")] }).length,
  1, "same address spelled differently (North/N, Avenue/Ave, no commas)");
eq(C.check({ public: [R("stayAddrStreet", "6818 Harrison St, Merrillville, IN 46410")], confidential: [R("phomeStreet", "6814 Harrison St, Merrillville, IN 46410")] }).length,
  0, "a neighbouring house number is not a match");
eq(C.check({ public: [R("inc.place", "Parking lot at Walmart")], confidential: [R("phomeStreet", "Walmart")] }).length,
  0, "a place with no house number is never matched");
eq(kinds(C.check({ public: [R("evictAddrStreet", "5510 Oakridge Blvd, Fort Wayne")], confidential: [R("raddrStreet", "5510 Oakridge Boulevard, Fort Wayne, IN 46835")] })),
  ["evictAddrStreet:address"], "the respondent's address in a public answer");
eq(kinds(C.check({ public: [R("inc.what", "He said my birthday 1994-03-15 was cursed")], confidential: [R("pdob", "03/15/1994")] })),
  ["inc.what:dob"], "date of birth written 1994-03-15");
eq(C.check({ public: [R("inc.what", "on March 15, 1994 I was born")], confidential: [R("pdob", "1994-03-15")] }).length, 1, "date of birth written in words");
eq(kinds(C.check({ public: [R("inc.what", "he called (260) 555-0142 forty times")], confidential: [R("pcell", "260-555-0142")] })),
  ["inc.what:phone"], "a private phone number in any format");
eq(kinds(C.check({ public: [R("inc.what", "He emailed maya.private01@example.com")], confidential: [R("privEmail", "Maya.Private01@example.com")] })),
  ["inc.what:email"], "the private email");
eq(kinds(C.check({ public: [R("inc.what", "his number is 123-45-6789")], confidential: [] })), ["inc.what:ssn"], "anything shaped like a Social Security number");
eq(C.check({ public: [R("stayAddrStreet", "2904 Cedarbrook Dr"), R("pubAddrStreet", "2904 Cedarbrook Drive, New Haven, IN 46774")], confidential: [] })
  .map(function (x) { return x.kind + "/" + x.confidence; }), ["possible_home/check"], "home left blank, mailing address = stay-away address");
eq(C.check({ public: [R("pubAddrStreet", "PO Box 4021, Fort Wayne, IN 46801")], confidential: [R("phomeStreet", "1420 Maple Crest Ln")] }).length, 0, "a PO box mailing address");
eq(C.check({ public: [R("pfirst", "1420 Maple Crest Ln")], confidential: [R("phomeStreet", "1420 Maple Crest Ln")] }).length, 0, "answers outside the checked list are ignored");
eq(kinds(C.check({ public: [R("rplaces", "He is usually at 1420 Maple Crest Ln")], confidential: [R("phomeStreet", "1420 Maple Crest Ln")] })),
  ["rplaces:address"], "the home address in a free-text answer (where they are usually found)");
eq(C.check({ public: [R("inc.place", "1420 Maple Crest Ln"), R("inc.place", "1420 Maple Crest Ln")], confidential: [R("phomeStreet", "1420 Maple Crest Ln")] }).length,
  1, "the same answer and row is flagged once");

/* ---- the petition's own answers, as the clerk view gets them ---- */
var a = { phomeStreet: "1420 Maple Crest Ln", phomeCity: "Fort Wayne", pcell: "(260) 555-0142", stayAddrStreet: "1420 Maple Crest Lane", pubAddrStreet: "PO Box 1",
  inc: [{ date: "1 Jan 2026", place: "home", what: "He hit me", present: "Me" }, { place: "1420 maple crest ln", what: "called me at 260 555 0142", present: "" }] };
var all = function () { return true; };
var f = C.flags(a, all);
eq(f.map(function (x) { return x.id; }).sort(),
  ["conf:inc.place:1", "conf:inc.what:1", "conf:stayAddrStreet:0"], "flags from the petition's answers, one per answer");
check(f.every(function (x) { return x.title && x.text && x.level === "warn"; }), "every flag has a title, text and level");
check(f[0].title.indexOf("Incident 2") >= 0 || f.some(function (x) { return x.title.indexOf("Incident 2") >= 0; }), "incidents are numbered from 1");
check(!/maple|555|0142/i.test(JSON.stringify(f)), "no flag repeats the confidential value");
eq(C.flags(a, function (id) { return id !== "stayPlace"; }).map(function (x) { return x.id; }).sort(),
  ["conf:inc.place:1", "conf:inc.what:1"], "an answer on a step the filer no longer sees is not checked");
var clean = { county: "Marion", pfirst: "Ann", plast: "Doe", raddrStreet: "1 Main St", rdob: "01/01/1980", pubAddrStreet: "PO Box 1",
  inc: [{ date: "1 Jan 2026", place: "home", what: "He hit me", present: "Me" }] };
eq(C.flags(clean, all), [], "the test_petition baseline has no flag");
eq(C.flags({}, all), [], "an empty petition has no flag");
var two = C.flags({ phomeStreet: "9 Oak St", raddrStreet: "9 Oak Street", inc: [{ place: "9 Oak St" }] }, all);
eq(two.length, 1, "one answer matching two confidential values is one item");
check(two.length === 1 && /home address and the respondent/.test(two[0].text), "that item names both");
var xs = { phomeStreet: "x", privEmail: "x", pcell: "x", pdob: "x", rssn: "x", raddrStreet: "x", stayAddrStreet: "x", pubAddrStreet: "x", inc: [{ place: "x", what: "x", present: "x" }] };
eq(C.flags(xs, all), [], "every answer \"x\" (the browser tests' quick fill) has no flag");

console.log((fails ? "FAIL" : "ok") + "  " + passed + " passed, " + fails + " failed");
process.exit(fails ? 1 : 0);
