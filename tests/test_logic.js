/* The filing and the clerk's rules, tested without a browser.
       node tests/test_logic.js
   filing.js holds the one filing both sides share and decides which message goes to which
   channel; clerk.js holds the rules for when a return can be sent and which court event can
   come next. Exit 1 on any fault. */
"use strict";
var fs = require("fs"), path = require("path");
var root = path.join(__dirname, "..");
function load(p) { return fs.readFileSync(path.join(root, p), "utf8"); }

global.window = global;
global.TRACKER = { esc: function (s) { return String(s); } };
var D = new Function(load("src/tracker-data.js") + "\nreturn {STAGES:STAGES,SHOWN_STAGES:SHOWN_STAGES,SUBHEADS:SUBHEADS,shownStage:shownStage,UPDATES:UPDATES,UP:UP,ROWNAME:ROWNAME};")();
var M = JSON.parse(load("src/messages.json"));
new Function(load("src/filing.js"))();
new Function(load("src/clerk.js"))();

var fails = 0, passed = 0;
function check(ok, label) { if (ok) passed++; else fails++; if (!ok) console.log("FAIL  " + label); }
function eq(a, b, label) { check(JSON.stringify(a) === JSON.stringify(b), label + " (got " + JSON.stringify(a) + ", want " + JSON.stringify(b) + ")"); }

function filing(_unused, onChange) { return FILING.create({ D: D, M: M, onChange: onChange }); }
function started(prefs) { var f = filing(); f.start(prefs); return f; }
var ALL = { email: true, text: true, call: true };
function allOn(f) { Object.keys(f.kinds()).forEach(function (k) { f.channels().forEach(function (ch) { f.setSetting(k, ch, true); }); }); }

/* ---- starting a filing ---- */
var f = started({ email: true, text: true, call: false });
eq(f.scenario().events.map(function (e) { return e[0]; }), ["U01", "U03"], "a new filing records received then waiting for the clerk");
eq(f.stage(), D.UP.U03.stage, "a new filing sits at the stage U03 belongs to");
check(/^49D02-2611-PO-\d{6}$/.test(f.num()), "the case number has the expected shape: " + f.num());
eq(f.outbox().map(function (m) { return m.channel + ":" + m.kind; }), ["email:received", "text:received"], "starting sends the received message to the chosen channels only");

var g = started({ email: false, text: false, call: false });
eq(g.outbox().length, 0, "a filer who chose no channel is sent nothing");

var h = started(ALL);
check(h.outbox().every(function (m) { return m.channel !== "call"; }), "calls stay off even when the filer chose them, because the court has not agreed");
var pv = h.preview("received").filter(function (p) { return p.channel === "call"; })[0];
check(pv.chosen === true && pv.allowed === false && pv.willSend === false, "the preview says a call was chosen but turned off by the court");

var a = started(ALL), b = started(ALL), bLen = b.outbox().length;
a.add("U11");
check(b.outbox().length === bLen && a.outbox().length > bLen, "a message sent on one filing does not appear on another");
check(b.scenario() !== a.scenario() && b.scenario().events.length === 2, "a second filing starts with its own two events, not the first one's");
var n1 = filing(); n1.start({}); var n2 = n1.num(); n1.start({});
check(n1.num() !== n2, "starting again gives a new case number");

/* ---- which event sends which message ---- */
var triggers = M.triggers;
Object.keys(triggers).forEach(function (uid) {
  check(!!D.UP[uid], "trigger " + uid + " is a real update");
  check(!!M.kinds[triggers[uid]], "trigger " + uid + " names a real message kind");
  if (uid === "U01") return; // sent by start()
  var ff = started(ALL); allOn(ff);
  var before = ff.outbox().length;
  ff.add(uid, { dateText: "Thursday 12 November 2026" });
  var sent = ff.outbox().slice(before);
  eq(sent.map(function (m) { return m.channel; }), ["email", "text", "call"], uid + " sends on all three channels when all are chosen and allowed");
  check(sent.every(function (m) { return m.kind === triggers[uid] && m.label === M.kinds[triggers[uid]].label; }), uid + " sends the " + triggers[uid] + " message");
  check(sent.every(function (m) { return !/\{\w+\}/.test(m.body) && !/\{\w+\}/.test(m.subject || ""); }), uid + " leaves no unfilled {placeholder}");
  var mail = sent.filter(function (m) { return m.channel === "email"; })[0];
  check(M.kinds[triggers[uid]].email.body.indexOf("{num}") < 0 || mail.body.indexOf(ff.num()) >= 0, uid + " email names the case number when its template has one");
});
D.UPDATES.forEach(function (u) {
  if (triggers[u.k]) return;
  var ff = started(ALL); allOn(ff);
  var before = ff.outbox().length;
  ff.add(u.k);
  check(ff.outbox().length === before, u.k + " sends nothing (it has no trigger)");
});

var r = started(ALL); allOn(r);
var n0 = r.outbox().length;
r.add("U08", { dateText: "Thursday 12 November 2026" });
var em = r.outbox().slice(n0).filter(function (m) { return m.channel === "email"; })[0];
check(em.body.indexOf("Thursday 12 November 2026") >= 0, "the return email carries the date the clerk typed");
check(r.outbox().slice(n0).filter(function (m) { return m.channel !== "email"; }).every(function (m) { return !/November|Thursday/.test(m.body); }), "the text and the call do not carry the date");

/* ---- the filer's choices and the court's settings ---- */
var s = started({ email: true, text: true, call: false }); allOn(s);
s.setSetting("filed", "text", false);
n0 = s.outbox().length; s.add("U11");
eq(s.outbox().slice(n0).map(function (m) { return m.channel; }), ["email"], "a message turned off by the court is not sent on that channel");
s.setPref("email", false);
n0 = s.outbox().length; s.add("U18");
eq(s.outbox().slice(n0).map(function (m) { return m.channel; }), ["text"], "a channel the filer turned off is not used");
var calls = 0, t = filing(null, function () { calls++; }); t.start({}); calls = 0; t.setPref("text", true); t.setSetting("update", "text", false);
eq(calls, 2, "changing a choice or a setting tells the page to redraw");

/* ---- reading the filing ---- */
var q = started({}); q.add("U04");
eq(q.lastUid(), "U04", "lastUid is the newest event");
check(q.has("U01") && q.has("U04") && !q.has("U09"), "has() answers for events present and absent");
eq(q.stage(), D.UP.U04.stage, "the stage follows the newest event");
var before = q.outbox().length; q.preview("returned", { dateText: "x" }); q.preview("returned");
eq(q.outbox().length, before, "previewing a message sends nothing");
q.outbox().push({ junk: 1 });
eq(q.outbox().length, before, "the outbox returned to the page is a copy");

/* ---- dates are typed by the clerk, never computed ---- */
eq(q.fmtDate("2026-11-12"), "Thursday 12 November 2026", "a typed date is written out");
eq(q.fmtDate(""), "", "no date gives no text");
eq(q.fmtDate("12/11/2026"), "", "a date in the wrong shape gives no text");
var code = (load("src/filing.js") + load("src/clerk.js")).replace(/\/\*[\s\S]*?\*\//g, "");
["setDate", "addDays", "businessDay", "getDay(", "getTime() +"].forEach(function (w) { check(code.indexOf(w) < 0, "filing.js and clerk.js do not count days: " + w); });
["fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "mailto:", "localStorage", "sessionStorage"].forEach(function (w) { check(code.indexOf(w) < 0, "filing.js and clerk.js send and store nothing: " + w); });

/* ---- the clerk's rules ---- */
var C = global.CLERK;
eq(C.REASONS.length, 4, "four placeholder return reasons");
check(/^Other/.test(C.REASONS[3]), "the last reason is the free-text one (the form's note rule keys on its position)");
eq(C.phaseOf(false, null), "none", "no filing: none");
["U01", "U03"].forEach(function (u) { eq(C.phaseOf(true, u), "queued", u + " is queued"); });
eq(C.phaseOf(true, "U04"), "reviewing", "U04 is reviewing");
["U07", "U08"].forEach(function (u) { eq(C.phaseOf(true, u), "returned", u + " is returned"); });
eq(C.phaseOf(true, "U09"), "fixed", "U09 is fixed");
["U11", "U12", "U13", "U17", "U18", "U25"].forEach(function (u) { eq(C.phaseOf(true, u), "court", u + " is with the court"); });

var R = C.REASONS;
function form(items, manual, note, date) { return { items: items, manual: manual, note: note == null ? "" : note, date: date == null ? "2026-11-12" : date }; }
check(!C.canReturn(form([], [], "")), "nothing to fix: cannot send");
check(!C.canReturn(form(["raddr:0"], [], "", "")), "an item but no date: cannot send");
check(C.canReturn(form(["raddr:0"], [], "")), "a ticked item and a typed date: can send");
check(C.canReturn(form([], [R[0]], "")), "a ticked by-eye check and a date: can send");
check(!C.canReturn(form([], [], "   ")), "a blank note alone: cannot send");
check(C.canReturn(form([], [], "Page 3 is cut off")), "the clerk's own note and a date: can send");
check(!C.canReturn(form([], [], "Page 3 is cut off", "")), "a note but no date: cannot send");

/* The automatic check's items come from the submitted petition and are listed for the clerk. */
var fl = [{ id: "a", title: "T", text: "x", level: "narrow" }];
var ff = filing(); ff.start({ email: true }, fl);
eq(ff.flags(), fl, "a filing keeps the items the automatic check found");
fl.push({ id: "b" });
eq(ff.flags().length, 1, "the filing's items are a copy");
eq(started({}).flags(), [], "a filing started with no items has none");

/* The court events a clerk can step through, in the order the deskbook describes. */
var NEXT = C.NEXT;
var lastOf = function (uids) { return uids[uids.length - 1]; };
Object.keys(NEXT).forEach(function (from) {
  check(!!D.UP[from], "NEXT starts from a real update " + from);
  NEXT[from].forEach(function (n) {
    n.uids.forEach(function (u) { check(!!D.UP[u], "NEXT leads to a real update " + u); });
    check(D.UP[lastOf(n.uids)].stage >= D.UP[from].stage, from + " -> " + n.uids.join("+") + " never moves the tracker backwards");
  });
});
var seen = {}, queue = ["U12"], reachedStage = 0;
while (queue.length) {
  var u = queue.shift(); if (seen[u]) continue; seen[u] = 1;
  reachedStage = Math.max(reachedStage, D.UP[u].stage);
  (NEXT[u] || []).forEach(function (n) { queue.push(lastOf(n.uids)); });
}
eq(reachedStage, D.STAGES.length, "stepping the court events from acceptance reaches the last stage");

/* A whole filing through the clerk's actions, phase by phase. */
var w = started({ email: true, text: true });
function ph() { return C.phaseOf(w.exists(), w.lastUid()); }
eq(ph(), "queued", "submitted: queued");
w.add("U04"); eq(ph(), "reviewing", "opened: reviewing");
w.add("U07"); w.add("U08", { dateText: "x" }); eq(ph(), "returned", "returned");
w.add("U09"); eq(ph(), "fixed", "fixed by the filer");
w.add("U11"); w.add("U12"); eq(ph(), "court", "accepted: with the court");
check(w.scenario().events.map(function (e) { return e[1]; }).every(function (iso, i, all) { return i === 0 || iso >= all[i - 1]; }), "events are recorded in time order");

/* ---- the seven shown stages cover the nine internal ones ---- */
var covered = [];
D.SHOWN_STAGES.forEach(function (s) { covered = covered.concat(s.covers); });
eq(covered, [1, 2, 3, 4, 5, 6, 7, 8, 9], "the shown stages cover internal stages 1 to 9, each exactly once, in order");
eq(D.SHOWN_STAGES.length, 7, "there are seven shown stages");
eq(D.STAGES.map(function (s, i) { return D.shownStage(i + 1); }), [1, 1, 2, 3, 4, 4, 5, 6, 7], "shownStage maps each internal stage to its shown number");
eq(D.shownStage(10), 0, "an internal stage that does not exist has no shown stage");
eq(D.SHOWN_STAGES.map(function (s) { return s.n; }), ["Sent to the clerk", "The clerk is checking it", "The clerk needs something from you", "With the court", "The court has decided", "The order is being delivered", "The order is in effect"], "the seven shown names");
check(D.SHOWN_STAGES.every(function (s) { return !/judge/i.test(s.n); }) && Object.keys(D.SUBHEADS).every(function (k) { return !/judge/i.test(D.SUBHEADS[k]); }), "no shown stage name or subheading says judge");
check(D.STAGES.every(function (s) { return s.n === undefined; }), "the internal stages carry no visible name of their own");
eq(D.ROWNAME.T6, "Stage 4: With the court", "the register panel names an internal stage by its shown number and name");
eq(D.ROWNAME.U19, "The court has decided: Hearing set, with the date", "an update row is named by its shown stage");

console.log((fails ? "FAIL  " : "ok    ") + fails + " failing check(s), " + passed + " passing");
process.exit(fails ? 1 : 0);
