/* The petition's branching, tested without a browser.
       node tests/test_petition.js
   Which steps appear for which answers, what counts as answered, and which requirement is unmet
   for which answers. Every branch is checked in both directions: the answers that trigger it and
   the answers that do not. Exit 1 on any fault. */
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

var STEP = {}; P.STEPS.forEach(function (s) { STEP[s.id] = s; });

/* A petition with nothing missing. Each case below breaks one thing in it. */
function base() {
  return {
    county: "Marion", filedBecause: ["me"], facts: ["hurt", "repeat"], reason: "dv", pfirst: "Ann", plast: "Doe", phomeStreet: "2 Elm St", notify: "no", others: "no", nonProt: "no",
    rfirst: "Bob", rlast: "Doe", rdob: "01/01/1980", raddrStreet: "1 Main St", rel: ["spouse"], hasCases: "no", school: "no", acts: ["caused"],
    inc: [{ date: "1 Jan 2026", place: "home", what: "He hit me", present: "Me" }], relief: [], pubAddrStreet: "PO Box 1", basis: "personal", understand: ["ok"], signName: "Ann Doe", signDate: "01/02/2026"
  };
}
function mod(fn) { var a = base(); fn(a); return a; }
function fieldsOf(a) { var R = P.reqs(a); return Object.keys(R).sort(); }

eq(P.reqs(base()), {}, "the baseline petition has no unmet requirement");

/* ---- requirements: [name, answers, field, level, mentions] ---- */
var CASES = [
  ["no respondent name", mod(function (a) { a.rfirst = " "; a.rlast = " "; }), "rname", "block"],
  ["no county", mod(function (a) { a.county = "  "; }), "county", "block"],
  ["stalking with no repeated conduct", mod(function (a) { a.reason = "stalking"; a.facts = ["hurt"]; }), "reason", undefined, "course of conduct", ["inc"]], // one incident also fails the two-incident rule
  ["harassment with no repeated contact", mod(function (a) { a.reason = "harassment"; a.facts = ["hurt"]; }), "reason", undefined, "repeated or continuing"],
  ["domestic violence with no listed act", mod(function (a) { a.facts = ["repeat"]; }), "reason", undefined, "listed acts"],
  ["no petitioner name", mod(function (a) { a.pfirst = ""; a.plast = ""; }), "pname", "block"],
  ["petitioner first name only", mod(function (a) { a.plast = ""; }), "pname", "block"],
  ["petitioner last name only", mod(function (a) { a.pfirst = ""; }), "pname", "block"],
  ["chose email notice, no private email", mod(function (a) { a.notify = "yes"; a.notifyMethod = "email"; a.privEmail = ""; }), "notifyMethod"],
  ["chose text notice, no cell number", mod(function (a) { a.notify = "yes"; a.notifyMethod = "text"; a.pcell = ""; }), "notifyMethod"],
  ["others to protect, none named", mod(function (a) { a.others = "yes"; a.hhPeople = [{}]; }), "hhPeople"],
  ["people named to protect, their relief option not chosen", mod(function (a) { a.others = "yes"; a.hhPeople = [{ first: "Kim", last: "Doe" }]; }), "relief", undefined, "didn't choose the option that protects them"],
  ["relief chosen for household members, nobody named", mod(function (a) { a.relief = ["noviolenceHH"]; }), "relief", undefined, "didn't name anyone to protect"],
  ["relief chosen for household members, said yes but left the names blank", mod(function (a) { a.others = "yes"; a.hhPeople = [{ first: " ", last: "", age: "6" }]; a.relief = ["noviolenceHH"]; }), "relief", undefined, "didn't name anyone to protect"],
  ["no respondent name", mod(function (a) { a.rfirst = ""; a.rlast = ""; }), "rname", "block"],
  ["no date of birth or Social Security number", mod(function (a) { a.rdob = ""; a.rssn = ""; }), "rssn", "narrow"],
  ["no respondent address", mod(function (a) { a.raddrStreet = ""; }), "raddr", "narrow"],
  /* Raised on the kind-of-order question since 7 December 2026 (it comes after the relationship question now). */
  ["domestic violence, no qualifying relationship", mod(function (a) { a.rel = ["none"]; }), "reason"],
  ["a conviction with no cause number", mod(function (a) { a.rel = ["spouse", "conviction"]; a.convDate = "2020"; }), "conv"],
  ["other cases said to exist, none listed", mod(function (a) { a.hasCases = "yes"; a.caseRecords = [{}]; }), "caseRecords"],
  ["same school, no school corporation", mod(function (a) { a.school = "yes"; a.schoolName = "Lincoln"; }), "schoolInfo"],
  ["an incident with no date", mod(function (a) { a.inc = [{ date: "", place: "home", what: "x", present: "Me" }]; }), "inc"],
  ["an incident with no one present", mod(function (a) { a.inc = [{ date: "d", place: "home", what: "x", present: "" }]; }), "inc"],
  ["no incident described", mod(function (a) { a.inc = [{ date: "", place: "", what: "", present: "" }]; }), "inc"],
  ["stalking with one incident", mod(function (a) { a.reason = "stalking"; a.facts = ["repeat"]; }), "inc"],
  ["asked to evict, no respondent address", mod(function (a) { a.relief = ["evict"]; a.raddrStreet = ""; }), "relief", "narrow", undefined, ["raddr"]], // the blank address is also its own requirement
  ["asked for an indefinite order, no conviction", mod(function (a) { a.relief = ["indefinite"]; }), "relief"],
  ["asked for repayment, no amounts", mod(function (a) { a.relief = ["reimburse"]; }), "expenses"],
  ["asked for surrender of firearms, none listed", mod(function (a) { a.relief = ["firearmsSurrender"]; a.firearms = [{}]; }), "firearms"],
  ["more than five places for the order", mod(function (a) { a.agencies = []; for (var i = 0; i < 6; i++) a.agencies.push({ place: "C" + i }); }), "agencies", "narrow"],
  ["no public mailing address", mod(function (a) { a.pubAddrStreet = ""; }), "pubAddr", "block"],
  ["told by others, no affidavits", mod(function (a) { a.basis = "belief"; a.affiants = [{}]; }), "affiants", "block"],
  ["not signed", mod(function (a) { a.signDate = ""; }), "signature", "block"],
  ["no reason for filing in this county", mod(function (a) { a.filedBecause = []; }), "filedBecause"],
  ["no kind of order chosen", mod(function (a) { a.reason = ""; }), "reason", undefined, "No kind of order"],
  ["no home address", mod(function (a) { a.phomeStreet = "  "; }), "phome"],
  ["asked to be notified, no method chosen", mod(function (a) { a.notify = "yes"; }), "notifyMethod", undefined, "no method"],
  ["no relationship answer", mod(function (a) { a.rel = []; }), "rel", undefined, "None of these"],
  ["no act chosen", mod(function (a) { a.acts = []; }), "acts"],
  ["how you know is not answered", mod(function (a) { a.basis = ""; }), "basis"],
  ["the confirmation is not ticked", mod(function (a) { delete a.understand; }), "understand"],
  ["a second incident with a date but no description", mod(function (a) { a.inc.push({ date: "3 Jan 2026", place: "", what: "", present: "" }); }), "inc", undefined, "“What happened” is blank"],
  ["a second incident with a place but no description", mod(function (a) { a.inc.push({ date: "", place: "his car", what: " ", present: "" }); }), "inc", undefined, "“What happened” is blank"]
];
check((P.reqs(mod(function (a) { a.inc.push({ date: "3 Jan 2026", what: "" }); })).inc || []).every(function (r) { return r.idx === 1 && r.quote === "vague"; }),
  "an incident with a date and no description: the message sits on that incident and quotes the vague-allegations reason");
eq(P.reqs(mod(function (a) { a.rel = []; })).rel.length, 1, "no relationship answer on a domestic violence petition: one message, not also the qualifying-relationship one");
CASES.forEach(function (c) {
  var R = P.reqs(c[1]), got = R[c[2]];
  check(!!got, c[0] + ": raises a requirement on " + c[2] + " (got " + JSON.stringify(Object.keys(R)) + ")");
  if (got && c[3]) check(got.some(function (r) { return r.level === c[3]; }), c[0] + ": it is a '" + c[3] + "' requirement");
  if (got && c[4]) check(got.some(function (r) { return r.text.indexOf(c[4]) >= 0; }), c[0] + ": its text mentions '" + c[4] + "'");
  var extra = Object.keys(R).filter(function (k) { return k !== c[2] && (c[5] || []).indexOf(k) < 0; });
  check(extra.length === 0, c[0] + ": breaks only its own requirement (also raised " + JSON.stringify(extra) + ")");
});

/* The same rules, the other way: answers that avoid each one. */
function none(label, a, field) { check(!P.reqs(a)[field], label + ": no requirement on " + field); }
none("notify yes by email with a private email", mod(function (a) { a.notify = "yes"; a.notifyMethod = "email"; a.privEmail = "x@example.com"; }), "notifyMethod");
none("notify yes by text with a cell number", mod(function (a) { a.notify = "yes"; a.notifyMethod = "text"; a.pcell = "555"; }), "notifyMethod");
none("notify no", mod(function (a) { a.notify = "no"; }), "notifyMethod");
none("respondent first name only", mod(function (a) { a.rlast = ""; }), "rname");
none("respondent last name only", mod(function (a) { a.rfirst = ""; }), "rname");
none("exactly nine others", mod(function (a) { a.others = "yes"; a.hhPeople = []; for (var i = 0; i < 9; i++) a.hhPeople.push({ first: "P" + i }); }), "hhPeople");
none("people named and their relief option chosen", mod(function (a) { a.others = "yes"; a.hhPeople = [{ first: "Kim", last: "Doe" }]; a.relief = ["noviolenceHH"]; }), "relief");
none("nobody named and the option not chosen", base(), "relief");
none("names left over from an earlier Yes, now No, option not chosen", mod(function (a) { a.others = "no"; a.hhPeople = [{ first: "Kim", last: "Doe" }]; }), "relief");
check(load("src/petition-data.js").slice(src0(), src1()).indexOf("> 9") < 0, "no requirement counts past nine: the list itself stops at nine");
function src0() { return load("src/petition-data.js").indexOf("function reqs(a)"); }
function src1() { return load("src/petition-data.js").indexOf("const REFUSAL"); }
none("stalking with repeated conduct", mod(function (a) { a.reason = "stalking"; a.facts = ["repeat"]; a.inc.push({ date: "d", place: "p", what: "again", present: "Me" }); }), "reason");
none("stalking with two incidents", mod(function (a) { a.reason = "stalking"; a.facts = ["repeat"]; a.inc.push({ date: "d", place: "p", what: "again", present: "Me" }); }), "inc");
none("a date of birth given in place of a Social Security number", mod(function (a) { a.rssn = ""; }), "rssn");
none("a Social Security number given in place of a date of birth", mod(function (a) { a.rdob = ""; a.rssn = "123"; }), "rssn");
none("exactly five places", mod(function (a) { a.agencies = []; for (var i = 0; i < 5; i++) a.agencies.push({ place: "C" + i }); }), "agencies");
none("an indefinite order with a conviction", mod(function (a) { a.relief = ["indefinite"]; a.rel = ["spouse", "conviction"]; a.convCause = "49D01"; a.convDate = "2019"; }), "relief");
none("harassment with repeated contact", mod(function (a) { a.reason = "harassment"; a.facts = ["repeat"]; }), "reason");
none("domestic violence through a relationship that qualifies", mod(function (a) { a.rel = ["dating"]; }), "rel");
none("notify yes with a method chosen", mod(function (a) { a.notify = "yes"; a.notifyMethod = "text"; a.pcell = "555"; }), "notifyMethod");
none("notify no and no method", mod(function (a) { a.notify = "no"; delete a.notifyMethod; }), "notifyMethod");
none("only None of these chosen on a stalking petition", mod(function (a) { a.reason = "stalking"; a.facts = ["repeat"]; a.rel = ["none"]; }), "rel");
none("told by others, with an affidavit", mod(function (a) { a.basis = "belief"; a.affiants = [{ first: "Kim", last: "Doe" }]; }), "basis");
none("one reason for filing in this county is enough", mod(function (a) { a.filedBecause = ["incident"]; }), "filedBecause");
none("an empty extra incident (no date, place or description)", mod(function (a) { a.inc.push({ date: "", place: "", what: "", present: "" }); }), "inc");
none("one act is enough", mod(function (a) { a.acts = ["harass"]; }), "acts");
none("a stalking petition needs no family relationship", mod(function (a) { a.reason = "stalking"; a.facts = ["repeat"]; a.rel = ["none"]; a.inc.push({ date: "d", place: "p", what: "x", present: "Me" }); }), "rel");

/* A requirement may name only a step that exists, and only a quotation the page holds. */
var stepIds = {}; P.STEPS.forEach(function (s) { stepIds[s.id] = 1; });
var seenFields = {};
CASES.forEach(function (c) { Object.keys(P.reqs(c[1])).forEach(function (k) { seenFields[k] = 1; }); });
Object.keys(seenFields).forEach(function (k) { check(!!stepIds[k], "a requirement is attached to a step that exists: " + k); });
var src = load("src/petition-data.js"), body = src.slice(src.indexOf("function reqs(a)"), src.indexOf("const REFUSAL"));
(body.match(/quote: '(\w+)'/g) || []).forEach(function (m) { var k = /'(\w+)'/.exec(m)[1]; check(!!P.QUOTES[k], "requirement quotation " + k + " is in the quotation table"); });

/* ---- which steps appear ---- */
function shown(a) { return P.STEPS.filter(function (s) { return !s.show || s.show(a); }).map(function (s) { return s.id; }); }
var SHOW = [
  ["notifyMethod", { notify: "yes" }, { notify: "no" }],
  ["hhPeople", { others: "yes" }, { others: "no" }],
  ["npPeople", { nonProt: "yes" }, { nonProt: "no" }],
  ["rage", { rdob: "" }, { rdob: "01/01/1980" }],
  ["conv", { rel: ["conviction"] }, { rel: ["spouse"] }],
  ["caseRecords", { hasCases: "yes" }, { hasCases: "no" }],
  ["schoolInfo", { school: "yes" }, { school: "no" }],
  ["stayPlace", { relief: ["stayaway"] }, { relief: ["nocontact"] }],
  ["stayHH", { relief: ["stayawayHH"] }, { relief: ["stayaway"] }],
  ["owners", { relief: ["nocontact"] }, { relief: [] }],
  ["evictAddr", { relief: ["evict"] }, { relief: ["possess"] }],
  ["possess", { relief: ["possess"] }, { relief: ["evict"] }],
  ["animals", { relief: ["animalProtect"] }, { relief: ["evict"] }],
  ["otherReliefText", { relief: ["otherRelief"] }, { relief: ["evict"] }],
  ["parenting", { relief: ["parentSup"] }, { relief: ["parentDeny"] }],
  ["expenses", { relief: ["reimburse"] }, { relief: ["rent"] }],
  ["firearms", { relief: ["firearmsSurrender"] }, { relief: ["firearmsBan"] }],
  ["phones", { relief: ["phone"] }, { relief: ["evict"] }],
  ["affiants", { basis: "belief" }, { basis: "personal" }]
];
SHOW.forEach(function (c) {
  check(shown(c[1]).indexOf(c[0]) >= 0, c[0] + " appears for " + JSON.stringify(c[1]));
  check(shown(c[2]).indexOf(c[0]) < 0, c[0] + " is hidden for " + JSON.stringify(c[2]));
});
check(shown({ relief: ["animalCustody"] }).indexOf("animals") >= 0, "animals appears for the custody choice too");
check(shown({ relief: ["parentArr"] }).indexOf("parenting") >= 0, "parenting appears for the arrangements choice too");
var withShow = P.STEPS.filter(function (s) { return s.show; }).map(function (s) { return s.id; });
SHOW.forEach(function (c) { var i = withShow.indexOf(c[0]); if (i >= 0) withShow.splice(i, 1); });
eq(withShow, [], "every conditional step has a test above (untested: " + withShow.join(", ") + ")");
eq(shown({}).length, P.STEPS.filter(function (s) { return !s.show || s.show({}); }).length, "an empty petition shows only the unconditional steps and the ones that hide on blank answers");

/* ---- the shape of the step table ---- */
var ids = P.STEPS.map(function (s) { return s.id; });
eq(ids.filter(function (id, i) { return ids.indexOf(id) !== i; }), [], "step ids are unique");
var last = -1;
P.STEPS.forEach(function (s) { check(s.section >= last && s.section < P.SECTIONS.length, s.id + " sits in a real section, in order"); last = s.section; });
eq(ids.slice(-3), ["review", "documents", "submitted"], "the last three steps are review, documents and submitted");
P.STEPS.forEach(function (s) {
  if (s.helpQuote) check(!!P.QUOTES[s.helpQuote], s.id + " helpQuote is a stored quotation");
  (s.explain || []).forEach(function (k) { check(!!P.QUOTES[k], s.id + " explain quotation " + k + " exists"); });
  if (s.notice) check(!!P.QUOTES[s.notice.quote], s.id + " notice quotation exists");
  var opts = [];
  if (s.field.options) opts = opts.concat(s.field.options);
  (s.field.tiers || []).forEach(function (t) { check(!!P.QUOTES[t.quote], s.id + " tier quotation " + t.quote + " exists"); opts = opts.concat(t.options); });
  opts.forEach(function (o) { if (o.cost) check(!!P.QUOTES[o.cost], s.id + " option " + o.v + " cost quotation exists"); });
});

/* Every "Explain" button asks a question the page actually stores, or the button silently disappears. */
var asked = {}; P.PANELS.forEach(function (panel) { panel.forEach(function (x) { asked[x.q] = 1; }); });
Object.keys(PREP.OPTION_HELP).forEach(function (fid) {
  Object.keys(PREP.OPTION_HELP[fid]).forEach(function (v) {
    check(!!asked[PREP.OPTION_HELP[fid][v]], "Explain on " + fid + ":" + v + " asks a stored question");
    var step = STEP[fid], opts = [];
    if (step) { opts = (step.field.options || []).slice(); (step.field.tiers || []).forEach(function (t) { opts = opts.concat(t.options); }); }
    var known = !step || opts.some(function (o) { return o.v === v; });
    check(known, "Explain on " + fid + ":" + v + " belongs to a real option");
  });
});
eq(P.PANELS.length, P.SECTIONS.length, "there is one question panel per section");

/* ---- what counts as answered ---- */
function ans(type, value, extra) { var st = { id: "x", field: Object.assign({ type: type }, extra || {}) }; var a = {}; if (value !== undefined) a.x = value; return PREP.answeredIn(st, Object.assign(a, (extra && extra.answers) || {})); }
check(!ans("text", ""), "text: empty is unanswered");
check(!ans("text", "   "), "text: spaces are unanswered");
check(ans("text", "Marion"), "text: a value is answered");
check(!ans("textarea", undefined), "textarea: missing is unanswered");
check(!ans("multi", []), "multi: none ticked is unanswered");
check(ans("multi", ["a"]), "multi: one ticked is answered");
check(!ans("tiers", []), "tiers: none ticked is unanswered");
check(ans("tiers", ["a"]), "tiers: one ticked is answered");
check(!ans("choice", ""), "choice: none chosen is unanswered");
check(ans("choice", "yes"), "choice: one chosen is answered");
check(!ans("group", undefined, { items: [{ id: "g1" }, { id: "g2" }] }), "group: nothing filled is unanswered");
check(ans("group", undefined, { items: [{ id: "g1" }, { id: "g2" }], answers: { g2: "x" } }), "group: any item filled is answered");
check(!ans("records", [{ name: "" }, {}]), "records: blank rows are unanswered");
check(ans("records", [{}, { name: "x" }]), "records: any filled row is answered");
check(!ans("incidents", [{ what: "" , date: "d"}]), "incidents: a date alone is unanswered");
check(ans("incidents", [{ what: "He hit me" }]), "incidents: a description is answered");
["review", "documents", "submitted"].forEach(function (t) { check(ans(t, undefined), t + " is always passable"); });
check(ans("text", 0), "a zero value counts as an answer");

/* ---- the help list, "What the judge looks for" and the four kinds of order side by side ---- */
/* Every quotation these show is one the build has matched in the court's text, so each key must be in QUOTES. */
function hasQuote(k, label) { check(!!P.QUOTES[k], label + ": quotation " + k + " is in QUOTES"); }
eq(P.HELP.contacts.map(function (c) { return c.name.split(" ")[0]; }), ["Indiana", "Indiana", "Indiana", "Indiana"], "help list has four contacts");
check(/ICADV/.test(P.HELP.contacts[0].name) && P.HELP.contacts[0].phone === "1-800-332-7385", "help list starts with the ICADV 24-hour line");
check(/Legal Services/.test(P.HELP.contacts[1].name), "Indiana Legal Services is second");
check(P.HELP.contacts[1].phone === "1-844-243-8570" && (P.HELP.contacts[1].links || []).some(function (l) { return l.url === "https://www.indianalegalservices.org/applyonline/"; }),
  "Indiana Legal Services: intake number and ILS's own application page");
check(/Getting Legal Help/.test(P.HELP.contacts[2].name), "the courts' Getting Legal Help page is third");
check(/Free Legal Answers/.test(P.HELP.contacts[3].name) && /Not for emergencies/.test(P.HELP.contacts[3].text), "Free Legal Answers is last, marked not for emergencies");
check(/legal-info-guide/.test(P.HELP.guide.url), "the Legal Information vs. Legal Advice guide is linked");
P.HELP.contacts.forEach(function (c) {
  (c.links || []).concat(c.src ? [{ url: c.src.url }] : []).forEach(function (l) { check(/^https:\/\//.test(l.url), c.name + ": link is https"); });
});
check(!/pending from client/i.test(load("src/petition-data.js")), "no placeholder contact is left");
check(load("src/app.js").indexOf("CONTACTS") < 0, "app.js draws contacts only from HELP");
P.LOOKFOR.quotes.forEach(function (k) { hasQuote(k, "looks for"); });
P.LOOKFOR.items.forEach(function (it) { if (it.q) hasQuote(it.q, "looks for " + it.l); else check(/^https:\/\//.test(it.url) && !!it.src, "looks for " + it.l + ": names its source"); });
eq(P.COMPARE.types.map(function (t) { return t.v; }), STEP.reason.field.options.map(function (o) { return o.v; }), "the comparison has one column per kind of order, in the question's order");
P.COMPARE.types.forEach(function (t) {
  P.COMPARE.rows.forEach(function (r) { var c = t[r.k]; if (c) (c.q || []).forEach(function (k) { hasQuote(k, "compare " + t.v + " " + r.k); }); });
  ["def", "family", "count", "hearing"].forEach(function (k) { check(!!t[k], "compare " + t.v + " answers " + k); });
});
check(P.COMPARE.types.filter(function (t) { return t.crimes; }).map(function (t) { return t.v; }).join() === "sex", "only the sex offense column lists crimes");
eq(P.SEX_OFFENSES.length, 14, "the fourteen crimes the instructions list");

/* ---- the household-member steps, drawn in Node with a stand-in for the page element ---- */
new Function(load("src/terms.js"))();
global.scrollTo = function () {};
function page() {
  var handlers = {};
  var root = { innerHTML: "", addEventListener: function (t, f) { (handlers[t] = handlers[t] || []).push(f); }, querySelector: function () { return null; }, querySelectorAll: function () { return []; } };
  var prep = PREP.create({ P: P, root: root, urls: {}, icons: {}, onAsk: function () {} });
  return {
    a: prep.answers(),
    go: function (id) { var btn = { dataset: { go: id } }; (handlers.click || []).forEach(function (f) { f({ target: { closest: function () { return btn; } }, preventDefault: function () {} }); }); },
    text: function () { return root.innerHTML.replace(/<[^>]+>/g, "").replace(/&quot;/g, '"').replace(/\s+/g, " "); },
    html: function () { return root.innerHTML; }
  };
}
var pg = page();
pg.a.others = "yes"; pg.a.hhPeople = [];
for (var n = 0; n < 8; n++) pg.a.hhPeople.push({ first: "Person", last: String(n) });
pg.go("hhPeople");
check(/data-add="hhPeople"/.test(pg.html()) && !/max-note/.test(pg.html()), "eight people listed: Add a person is offered, no limit note");
check(pg.text().indexOf(P.QUOTES.judgeDecides.text) >= 0, "the hhPeople step shows that the judicial officer decides who is protected");
check(/go on both the petition and the confidential form/.test(pg.text()) && /confidential form only/.test(pg.text()), "the hhPeople help says names go on both forms, the details on the confidential form only");
pg.a.hhPeople.push({ first: "Person", last: "8" });
pg.go("hhPeople");
check(!/data-add="hhPeople"/.test(pg.html()), "nine people listed: Add a person is gone");
check(/max-note/.test(pg.html()) && /You have listed 9 people/.test(pg.text()), "nine people listed: a note says why the list stops");
check(pg.text().indexOf(P.QUOTES.nine.text) >= 0 && pg.text().indexOf(P.QUOTES.secondPetition.text) >= 0, "the note quotes the IDACS/NCIC limit and the second-petition sentence in full");
pg.go("review");
check(/didn't choose the option that protects them/.test(pg.text()) && /data-go="relief"/.test(pg.html()), "the review page lists the missing relief choice, with a way to the relief step");
pg.go("others");
check(/family or household members protected\?/.test(pg.text()), "the others question uses the court's term");
check(/class="help"[^>]*>[\s\S]*?family or household member/.test(pg.html()), "the others question offers the court's definition of family or household member");

/* ---- the acts step: an Explain on every option, and "What this choice means" boxes from court text ---- */
/* Every quotation the page holds is in the saved court text, word for word (the same test build.py applies,
   repeated here so this file fails on its own). Saved texts may be UTF-8 or Windows-1252. */
function readDoc(p) { var raw = fs.readFileSync(path.join(root, p)); try { return new TextDecoder("utf-8", { fatal: true }).decode(raw); } catch (e) { return new TextDecoder("windows-1252").decode(raw); } }
function normT(s) { return String(s).replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, " ").trim(); }
var SAVED = { po0100: "sources/court-forms/PO-0100-petition.txt", po0102: "sources/court-forms/PO-0102-instructions.txt", po0104: "sources/court-forms/PO-0104-confidential-form.txt", pnw0102: "sources/court-forms/PNW-0102.txt", glossary: "sources/indiana-glossary.txt" };
var BODY = {}; Object.keys(SAVED).forEach(function (d) { BODY[d] = normT(readDoc(SAVED[d])); });
Object.keys(P.QUOTES).forEach(function (k) { var q = P.QUOTES[k]; check(BODY[q.doc].indexOf(normT(q.text)) >= 0, "quotation " + k + " is word for word in the saved " + q.doc + " text"); });

var ACTS = STEP.acts.field.options;
eq(ACTS.length, 9, "the acts step has nine options");
ACTS.forEach(function (o) {
  var q = PREP.OPTION_HELP.acts[o.v];
  check(!!q && !!asked[q], "acts: " + o.v + " has an Explain that asks a stored question");
  check(Array.isArray(o.means) && o.means.length > 0, "acts: " + o.v + " has a What this choice means box");
  (o.means || []).forEach(function (b) {
    b.q.forEach(function (it) { check(!!P.QUOTES[it.k], "acts: " + o.v + " box quotes " + it.k + ", a stored quotation"); });
    (b.list || []).forEach(function (k) { check(!!P.QUOTES[k], "acts: " + o.v + " box lists " + k + ", a stored quotation"); });
  });
});
check(STEP.acts.field.options.filter(function (o) { return o.v === "harass"; })[0].cost === "harassAlone", "acts: the harassment hearing box is kept");
var keysOf = function (v) { var o = ACTS.filter(function (x) { return x.v === v; })[0]; return [].concat.apply([], o.means.map(function (b) { return b.q.map(function (it) { return it.k; }).concat(b.list || []); })); };
eq(keysOf("sex").slice(1), P.SEX_OFFENSES, "acts: the sex offense box lists the fourteen crimes");
["stalk", "harass"].forEach(function (v) {
  var ks = keysOf(v);
  check(ks.indexOf("harassment") >= 0 && ks.indexOf("impermLead") < ks.indexOf("impermissible") && ks.indexOf("harassment") < ks.indexOf("impermLead"), "acts: " + v + " shows the harassment definition, then the impermissible-contact list with its lead line");
});
check(/includes \(but is not limited to\)/.test(P.QUOTES.impermLead.text) && /includes but is not limited to/.test(P.QUOTES.harassment.text), "both 'not limited to' wordings are in the quotations shown");

var pa = page();
pa.go("acts");
check(!/class="cost means"/.test(pa.html()), "acts, nothing ticked: no definition boxes");
check(/What this choice means/.test(pa.html()) && pa.text().indexOf(P.QUOTES.harassAlone.text) >= 0, "acts: the harassment hearing box still shows");
var askrow = (/<div class="askrow">([\s\S]*?)<\/div>/.exec(pa.html()) || [])[1] || "";
check(askrow.indexOf("What is impermissible contact?") < 0, "acts: the impermissible-contact question is not in the chip row");
check(/stalking/i.test(askrow) && /sex offense/i.test(askrow), "acts: the chip row keeps the stalking and sex offense definition chips");
check((pa.html().match(/data-explain="acts:/g) || []).length === 9, "acts: nine Explain buttons on the page");
pa.a.acts = ["stalk", "harass", "sex"]; pa.go("acts");
var boxes = pa.html().match(/class="cost means"/g) || [];
eq(boxes.length, 5, "acts, three ticked: stalking (2), harassment (2) and sex offense (1) boxes");
var at = pa.text();
check(at.indexOf(normT(P.QUOTES.impermLead.text).replace(/"/g, "")) >= 0 || /Impermissible contact.? includes \(but is not limited to\):/.test(at), "acts: the impermissible-contact lead line is visible");
check(at.indexOf("Serious sex offender entering school property") >= 0, "acts: the sex offense box shows the list of crimes");
check(/<\/label><div class="means-set">/.test(pa.html()), "acts: boxes sit after the option's label, not inside it");

/* Who was there: quick choices from names already typed. */
eq(PREP.presentNames({}), ["Me"], "who was there: with no names typed, only Me is offered");
eq(PREP.presentNames({ rfirst: "Bob", rlast: "Doe", hhPeople: [{ first: "Cy", last: "Doe" }, {}, { first: "Bob", last: "Doe" }] }), ["Me", "Bob Doe", "Cy Doe"], "who was there: Me, the respondent, then each named household person, with no repeats or blanks");
eq(PREP.presentNames({ rfirst: "Bob" }), ["Me", "Bob"], "who was there: a respondent with only a first name is still offered");
/* The petition says "You must include your own name if you were present": once the filer's name is typed, it replaces Me. */
eq(PREP.presentNames({ pfirst: "Ann", plast: "Lee", rfirst: "Bob", rlast: "Doe" }), ["Ann Lee", "Bob Doe"], "who was there: the filer's own name is offered in place of Me once it is typed");

/* ---- the stay-away places: a list of places, each with a kind and the five address boxes ---- */
var sp = STEP.stayPlace, spIds = sp.field.items.map(function (it) { return it.id; });
eq(sp.title, "Which places should they stay away from?", "the stay-away step is titled in the plural");
check(sp.field.type === "records" && sp.field.itemLabel === "Place" && sp.field.addLabel === "Add another place", "the stay-away step is a list of places with an Add another place button");
eq(spIds, ["stayKind", "stayAddrStreet", "stayAddrUnit", "stayAddrCity", "stayAddrState", "stayAddrZip"], "each place keeps the old ids: a kind and the five address boxes");
eq(sp.field.items.filter(function (it) { return it.as; }).map(function (it) { return it.id + ":" + it.as; }), ["stayAddrState:state", "stayAddrZip:zip"], "each place's State and ZIP boxes keep their kinds");
check(shown({ relief: ["stayaway"] }).indexOf("stayPlace") >= 0 && shown({ relief: ["nocontact"] }).indexOf("stayPlace") < 0, "the stay-away step is shown only when stay-away relief is chosen");
var twoPlaces = [{ stayKind: "residence", stayAddrStreet: "1 Elm St", stayAddrCity: "Carmel", stayAddrState: "Indiana", stayAddrZip: "46032" }, { stayKind: "school", stayAddrStreet: "9 Oak Ave", stayAddrCity: "Fishers", stayAddrState: "Indiana", stayAddrZip: "46037" }];
check(twoPlaces[0].stayKind !== twoPlaces[1].stayKind && twoPlaces.length === 2, "two places hold different kinds");
/* The single-place step imposed no requirement; two places must not add one, filled or not. */
check(!P.reqs(mod(function (a) { a.relief = ["stayaway"]; a.stayPlace = twoPlaces; })).stayPlace && !P.reqs(mod(function (a) { a.relief = ["stayaway"]; a.stayPlace = [{}]; })).stayPlace, "the stay-away step imposes no requirement, for one blank place or two filled");
var pg2 = page();
pg2.a.relief = ["stayaway"]; pg2.a.stayPlace = [{}];
pg2.go("stayPlace");
check((pg2.html().match(/<fieldset class="rec">/g) || []).length === 1 && /data-add="stayPlace"/.test(pg2.html()) && pg2.text().indexOf("Add another place") >= 0, "the first place is shown ready to fill, with Add another place offered");
pg2.a.stayPlace = twoPlaces;
pg2.go("stayPlace");
check((pg2.html().match(/<fieldset class="rec">/g) || []).length === 2 && /Place 2/.test(pg2.text()) && /data-f="stayPlace.stayAddrZip"[^>]*data-rec="1"/.test(pg2.html()) && /data-f="stayPlace.stayAddrState"[^>]*data-rec="1"/.test(pg2.html()), "two places are drawn, the second with its own address boxes");
pg2.go("review");
check(pg2.text().indexOf("Which places should they stay away from?") < 0, "a filled stay-away list is not on the review page's blank list");
pg2.a.stayPlace = [{}];
pg2.go("review");
check(pg2.text().indexOf("Which places should they stay away from?") >= 0, "an empty stay-away list is on the review page's blank list");

/* ---- the order of the questions: six parts, the people and what happened first, where to file near the end ---- */
eq(P.PHASES.map(function (p) { return p.name; }), ["The people", "What happened", "What you are asking for", "How the court reaches you", "Where you are filing", "Sign and review"], "the six parts, in order");
eq(P.SECTIONS.length, 17, "seventeen sections");
eq(P.SECTIONS.filter(function (n) { return n === "Protected person" || n === "Your contact details"; }), ["Protected person", "Your contact details"], "Protected person is split: who the petitioner is, and Your contact details");
var ORDER = ("have pname pident others hhPeople nonProt npPeople rname rdob rage rssn raddr rdesc rcontact rplaces rel conv hasCases caseRecords school schoolInfo " +
  "facts reason acts inc relief stayPlace stayHH owners evictAddr possess animals otherReliefText parenting expenses firearms phones " +
  "phome pubEmail privEmail pphones notify notifyMethod agencies pubAddr county court filedBecause basis affiants understand signature review documents submitted").split(" ");
eq(ids, ORDER, "the steps are in the order the magistrates' redesign asks for");
var PARTS = [
  "have pname pident others hhPeople nonProt npPeople rname rdob rage rssn raddr rdesc rcontact rplaces rel conv hasCases caseRecords school schoolInfo",
  "facts reason acts inc",
  "relief stayPlace stayHH owners evictAddr possess animals otherReliefText parenting expenses firearms phones",
  "phome pubEmail privEmail pphones notify notifyMethod agencies pubAddr",
  "county court filedBecause",
  "basis affiants understand signature review documents submitted"];
P.PHASES.forEach(function (ph, k) {
  eq(P.STEPS.filter(function (s) { return ph.sections.indexOf(s.section) >= 0; }).map(function (s) { return s.id; }).join(" "), PARTS[k], "part " + (k + 1) + " (" + ph.name + ") holds these steps");
});
eq([].concat.apply([], P.PHASES.map(function (p) { return p.sections; })), P.SECTIONS.map(function (n, i) { return i; }), "every section is in exactly one part, in order");
eq(P.STEPS.filter(function (s) { return s.section === P.SECTIONS.indexOf("Your contact details"); }).map(function (s) { return s.id; }), ["phome", "pubEmail", "privEmail", "pphones", "notify", "notifyMethod"], "Your contact details holds the six ways to reach the petitioner");
eq(P.STEPS.filter(function (s) { return s.section === P.SECTIONS.indexOf("Protected person"); }).map(function (s) { return s.id; }), ["pname", "pident"], "Protected person keeps the petitioner's name and identity");
var pos = function (id) { return ids.indexOf(id); };
[["rage", "rdob"], ["notifyMethod", "notify"], ["hhPeople", "others"], ["npPeople", "nonProt"], ["conv", "rel"], ["caseRecords", "hasCases"], ["schoolInfo", "school"],
  ["reason", "facts"], ["reason", "rel"], ["court", "county"], ["affiants", "basis"], ["stayHH", "hhPeople"],
  ["stayPlace", "relief"], ["stayHH", "relief"], ["owners", "relief"], ["evictAddr", "relief"], ["possess", "relief"], ["animals", "relief"], ["otherReliefText", "relief"], ["parenting", "relief"], ["expenses", "relief"], ["firearms", "relief"], ["phones", "relief"]
].forEach(function (p) { check(pos(p[0]) > pos(p[1]) && pos(p[1]) >= 0, p[0] + " comes after " + p[1]); });
/* Which answer belongs to which step: a step's own id, and each box of a group. */
var OWNER = {};
P.STEPS.forEach(function (s, i) { OWNER[s.id] = i; (s.field.items || []).forEach(function (it) { if (s.field.type === "group") OWNER[it.id] = i; }); });
/* Each step's show() is called with answers that record what it reads. None may read the answer of a step after it. */
P.STEPS.forEach(function (s, i) {
  if (!s.show) return;
  var read = [], proxy = new Proxy({}, { get: function (t, k) { if (typeof k === "string") read.push(k); return undefined; } });
  s.show(proxy);
  check(read.length > 0, s.id + ": its show() reads at least one answer (so this check can see it)");
  read.forEach(function (k) { check(OWNER[k] !== undefined && OWNER[k] < i, s.id + ": show() reads " + k + ", the answer of a step before it"); });
});
/* reqs() is one function for every step, so each add('step', ...) statement is read from its source: the answers named on that
   statement's line (a.x, t('x'), hasA('x', ...), filledRecs('x')) and the variables built from answers (reason, hh, hhNamed, hhRelief, rel, inc, filled). */
var VARS = { reason: ["reason"], hh: ["hhPeople"], hhNamed: ["others", "hhPeople"], hhRelief: ["relief"], rel: ["rel"], inc: ["inc"], filled: ["inc"] };
var later = [], seenAdds = 0;
body.split("\n").forEach(function (line) {
  var tgt = /\badd\('(\w+)'/.exec(line); if (!tgt) return;
  seenAdds++;
  var keys = [], m, re;
  [/\bt\('(\w+)'\)/g, /\bhasA\('(\w+)'/g, /\bfilledRecs\('(\w+)'\)/g, /'(ex[A-Z]\w+)'/g].forEach(function (r) { while ((m = r.exec(line))) keys.push(m[1]); });
  var bare = line.replace(/'(?:[^'\\]|\\.)*'/g, "''");
  re = /\ba\.(\w+)/g; while ((m = re.exec(bare))) keys.push(m[1]);
  re = /(?:^|[^.\w'])(reason|hh|hhNamed|hhRelief|rel|inc|filled)\b/g; while ((m = re.exec(bare))) keys = keys.concat(VARS[m[1]]);
  keys.forEach(function (k) { check(OWNER[k] !== undefined || k === "inc" || k === "relief" || k === "rel", "requirement on " + tgt[1] + " reads " + k + ", an answer the petition holds"); });
  keys.forEach(function (k) { var o = k === "inc" ? pos("inc") : OWNER[k] !== undefined ? OWNER[k] : pos(k); if (o > pos(tgt[1]) && later.indexOf(tgt[1] + "<-" + k) < 0) later.push(tgt[1] + "<-" + k); });
});
check(seenAdds >= 35, "the requirement check read " + seenAdds + " add() statements from reqs()");
/* No requirement reads a later answer. Until 7 December 2026 one did: the one saying domestic or family violence needs a qualifying
   relationship sat on Relationship and read the kind of order, which the reorder put after it, so it could only show on the review.
   It now sits on the kind-of-order question, where both answers it reads have been given.
   If this list is ever not empty, a requirement reads an answer the filer has not given yet. */
eq(later, [], "no requirement reads an answer from a later step");
/* The "you can stop and take a break" notice is on the first question that asks what happened, and nowhere else. */
(function () {
  var part = P.PHASES.filter(function (p) { return p.name === "What happened"; })[0];
  var first = P.STEPS.filter(function (s) { return part.sections.indexOf(s.section) >= 0; })[0];
  eq(P.STEPS.filter(function (s) { return s.care; }).map(function (s) { return s.id; }), [first.id], "the take-a-break notice is on the first question of What happened, and only there");
  check(/take a break/.test(first.care || ""), "the notice still says a person can stop and take a break");
})();
P.STEPS.forEach(function (s) { /* the text of a requirement that points back must point at a step that is still before it */
  if (s.id === "reason") check(pos("facts") === pos("reason") - 1, "the previous question the kind-of-order messages point at (facts) is the step just before reason");
});

console.log((fails ? "FAIL  " : "ok    ") + fails + " failing check(s), " + passed + " passing");
process.exit(fails ? 1 : 0);
