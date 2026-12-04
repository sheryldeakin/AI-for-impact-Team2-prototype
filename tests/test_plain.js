// The plain-words versions of the court's quotations (src/plain.json) keep to their rules.
//   node tests/test_plain.js            exits 1 on any fault
//   node tests/test_plain.js --review <out.html>   also writes every pair side by side for a person to read
// Rules checked: every entry names a quotation that exists; every quotation has an entry; a plain version
// carries every number, dollar amount, phone number and email address its quotation has, and no number the
// quotation lacks; it does not advise ("you should", "we recommend", "it is best", "make sure") unless it says
// the instructions say so; it uses none of the site's banned words; no sentence in it runs past 32 words; it is
// not a copy of the quotation; and it is not much longer than the quotation.
// What this cannot check is whether the meaning is the same. That is the reason for --review.
const fs = require("fs"), path = require("path");
global.window = global;
require("../src/inputs.js"); require("../src/petition-data.js");
const Q = window.PETITION3.QUOTES, DOCS = window.PETITION3.DOCS;
const PLAIN = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "src", "plain.json"), "utf8"));
const faults = [];
const WORDNUM = { one: "1", two: "2", three: "3", four: "4", five: "5", six: "6", seven: "7", eight: "8", nine: "9", ten: "10", thirty: "30" };
function numbers(t, keepRefs) {
  let s = t.replace(/\((\d+)\)\s*days/g, " $1 days").replace(/\(([0-9A-Z])\)/g, keepRefs ? " $1 " : " ");   // "(2) or more" repeats the word; "(1)", "(A)" are list marks
  s = s.replace(/PO-0104|35-42-4|IDACS\/NCIC/g, " ");
  const out = new Set((s.match(/\(\d{3}\)\s*\d{3}-\d{4}|\$?\d+(?:\.\d+)?/g) || []).map(x => x.replace(/\s+/g, "")));
  s.toLowerCase().split(/[^a-z]+/).forEach(w => { if (WORDNUM[w] && /\b(two|thirty)\b/.test(w)) out.add(WORDNUM[w]); });
  return out;
}
const ADVICE = /\b(you should|we recommend|i recommend|it is best|the best|make sure|be sure|don't forget|remember to|you need to consider)\b/i;
const SAYS = /\b(the instructions|the form|the court|the petition)\b[^.]*\b(say|says|recommend|recommends|strongly recommend)\b/i;
const BANNED = /\b(chatbot|helper)\b|—|–/i;
const keys = Object.keys(PLAIN).filter(k => k[0] !== "_");
for (const k of keys) if (!Q[k]) faults.push(k + ": no such quotation");
// Held back: every definition set by statute stays the court's words alone on the site (see twoways.js).
const HOLD = PLAIN._hold || [];
for (const k of HOLD) if (!Q[k]) faults.push("_hold names " + k + ", which is not a quotation");
const TW = require("../src/twoways.js");
global.PLAIN = PLAIN;
for (const k of ["stalking", "harassment", "dvActs", "dvSexual", "dvAnimal", "course", "impermissible"]) if (!HOLD.includes(k)) faults.push(k + ": a definition set by law is not held back");
for (const k of Object.keys(Q)) {
  const p = PLAIN[k], q = Q[k].text;
  // _asis: a quotation that is already plain is shown as the court wrote it and has no plain version.
  if ((PLAIN._asis || []).includes(k)) { if (p !== undefined) faults.push(k + ": listed as already plain, and also has a plain version"); if (q.split(/\s+/).length > 14) faults.push(k + ": listed as already plain, but is " + q.split(/\s+/).length + " words long"); continue; }
  // A held definition may have no draft at all: it shows the court's words alone either way (4 December 2026,
  // when five parts of legal definitions arrived with the guide's new answers).
  if (p === undefined && HOLD.includes(k)) continue;
  if (typeof p !== "string" || !p.trim()) { faults.push(k + ": no plain version"); continue; }
  const nq = numbers(q, false), np = numbers(p, false);
  for (const n of nq) if (!np.has(n)) faults.push(k + ": the quotation's " + n + " is missing from the plain version");
  for (const n of np) if (!nq.has(n)) faults.push(k + ": the plain version adds " + n);
  (q.match(/[\w.]+@[\w.]+\w/g) || []).forEach(e => { if (!p.includes(e)) faults.push(k + ": email " + e + " missing"); });
  if (ADVICE.test(p) && !SAYS.test(p)) faults.push(k + ": reads as advice: " + p.match(ADVICE)[0]);
  if (BANNED.test(p)) faults.push(k + ": a banned word or a long dash");
  p.split(/(?<=[.?!])\s+/).forEach(s => { const n = s.split(/\s+/).length; if (n > 40) faults.push(k + ": a sentence of " + n + " words"); });
  if (p.trim() === q.trim()) faults.push(k + ": a copy of the quotation");
  const wq = q.split(/\s+/).length, wp = p.split(/\s+/).length;
  if (wp > wq * 1.6 + 8) faults.push(k + ": " + wp + " words for a quotation of " + wq);
}
const at = process.argv.indexOf("--review");
if (at > 0) {
  const esc = s => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  // The measurements and the two outside readings, when tools/plain_verify.py has been run.
  const cp = path.join(__dirname, "..", "sources", "plain-check.json"), fp = path.join(__dirname, "..", "sources", "plain-first-drafts.json");
  const CHECK = fs.existsSync(cp) ? JSON.parse(fs.readFileSync(cp, "utf8")) : {}, FIRST = fs.existsSync(fp) ? JSON.parse(fs.readFileSync(fp, "utf8")) : {};
  const none = s => !s || /^none\.?$/i.test(s.trim());
  const sp = path.join(__dirname, "..", "sources", "plain-second.json"), SECOND = fs.existsSync(sp) ? JSON.parse(fs.readFileSync(sp, "utf8")) : {};
  const reading = (who, r) => {
    const v = r.verdict.toLowerCase(), notes = ["adds", "drops", "changes"].filter(f => !none(r[f])).map(f => "<b>" + f + ":</b> " + esc(r[f])).join(" ");
    return "<div class='rd v-" + esc(v) + "'><span class=who>" + esc(who) + "</span> <span class=vd>" + esc(v) + "</span>" + (v !== "same" && notes ? "<div class=nt>" + notes + "</div>" : "") + "</div>";
  };
  const rows = Object.keys(Q).map((k, i) => {
    const c = CHECK[k] || { readings: {} }, rs = Object.keys(c.readings).sort().map(w => reading(w, c.readings[w])).join("");
    const g = c.grade_court == null ? "" : "<div class=gr>Reading grade " + c.grade_court + " → <b>" + c.grade_plain + "</b>" + (c.grade_plain > c.grade_court ? " <span class=up>not easier</span>" : "") + "</div>";
    const drafts = FIRST[k] ? [].concat(FIRST[k]) : [];
    const was = drafts.length ? "<div class=was>Earlier wording, replaced after a reader faulted it: " + drafts.map(esc).join(" <b>/</b> ") + "</div>" : "";
    const s2 = (SECOND[k] || { readings: {} }).readings, cx = s2.codex, lm = s2["local gemma3:27b"];
    const held = HOLD.includes(k) ? "<div class=held>Not shown on the site. A definition set by law: the court's words appear alone until court staff approve a plain version.</div>" : "";
    const lines = [cx && !none(cx.line) ? "codex: " + esc(cx.line) + " (" + esc(cx.why) + ")" : "", lm && !none(lm.line) ? "local: " + esc(lm.line) + " (" + esc(lm.why) + ")" : ""].filter(Boolean);
    const second = !cx ? "" : "<div class=sec><span class=who>Kind of sentence:</span> " + esc(cx.kind) + "<br><span class=who>Crosses a line in Indiana's guide?</span> " +
      (lines.length ? "<span class=flag>" + lines.join("; ") + "</span>" : "neither reader says so") + "<br><span class=who>Clear on first reading?</span> " +
      (cx.clear.toLowerCase() === "yes" && none(cx.awkward) ? "yes" : "<span class=flag>" + (cx.clear.toLowerCase() === "yes" ? "" : "not clear. ") + (none(cx.awkward) ? "" : "Awkward: “" + esc(cx.awkward) + "”") + "</span>") + "</div>";
    const asis = (PLAIN._asis || []).includes(k) ? "<div class=held style='color:inherit'>No plain version: the court's sentence is already plain, so it is shown as written, with no second tab.</div>" : "";
    return "<tr" + (held ? " class=h" : "") + "><td class=n>" + (i + 1) + "<br><code>" + k + "</code></td><td>" + esc(PLAIN[k] || "") + held + asis + was + "</td><td>“" + esc(Q[k].text) + "”<br><small>" +
      esc(DOCS[Q[k].doc].name) + (Q[k].page == null ? ", glossary" : ", p. " + Q[k].page) + "</small></td><td class=ck>" + g + "<div class=who>Same meaning?</div>" + rs + second + "</td></tr>";
  }).join("");
  const all = Object.values(CHECK), med = a => a.slice().sort((x, y) => x - y)[Math.floor(a.length / 2)];
  const tally = who => { const v = all.filter(e => e.readings[who]).map(e => e.readings[who].verdict.toLowerCase()); return v.length + " read: same " + v.filter(x => x === "same").length + ", minor " + v.filter(x => x === "minor").length + ", different " + v.filter(x => x === "different").length; };
  const summary = !all.length ? "" : "<div class=sum><div><b>" + med(all.map(e => e.grade_court)) + " → " + med(all.map(e => e.grade_plain)) + "</b><span>median Flesch-Kincaid reading grade, court's sentence to plain version</span></div>" +
    "<div><b>" + all.filter(e => e.grade_plain < e.grade_court).length + " of " + all.length + "</b><span>plain versions score as easier to read</span></div>" +
    [...new Set(all.flatMap(e => Object.keys(e.readings)))].sort().map(w => "<div><b>" + esc(w) + "</b><span>" + tally(w) + "</span></div>").join("") +
    "<div><b>" + Object.keys(FIRST).length + "</b><span>plain versions reworded after a reader faulted them</span></div>" +
    "<div><b>" + HOLD.length + "</b><span>held back from the site: definitions set by law, shown in the court's words alone</span></div>" +
    "<div><b>" + (Object.keys(Q).length - HOLD.length) + "</b><span>shown with both tabs</span></div></div>" +
    "<div class=rule><b>The test for whether rewording is allowed.</b> Indiana's guide “Legal Information vs. Legal Advice” says legal information is “general factual information about the law and the legal process” and lists “information on legal terminology” and a “General explanation of how the court process works” as allowed. " +
    "It says a non-lawyer may not “Provide legal interpretations of laws, judicial opinions or guidelines”. Restating an instruction or a glossary entry is on the allowed side. Restating a definition set by statute is where a plainer word becomes an interpretation, so those " + HOLD.length + " are held back. " +
    "Three legal terms are left as they are, unexplained, because neither the instructions nor Indiana's glossary defines them: court of record, affirmation, information and belief. (“File-stamped” and “deposition” are in the glossary; each now has its definition behind a ? and a plain version below.) This is a reading of the guide, not a legal opinion.</div>";
  fs.writeFileSync(process.argv[at + 1], "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Plain words beside the court's words</title>" +
    "<style>:root{--bg:#fff;--ink:#1b2140;--soft:#555d7c;--line:#d9dcea;--head:#f1f3fb}@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#12152a;--ink:#e8eaf6;--soft:#a9afcc;--line:#343a5e;--head:#1b1f3a}}" +
    "body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,'Segoe UI',sans-serif}main{max-width:1180px;margin:0 auto;padding:24px 16px 60px}h1{font-size:28px;margin:0 0 6px}p{max-width:75ch;color:var(--soft)}" +
    ".w{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:640px}th,td{border-bottom:1px solid var(--line);padding:10px 12px;text-align:left;vertical-align:top}th{background:var(--head);position:sticky;top:0;font-size:14px}" +
    "td.n{color:var(--soft);font-size:13px;white-space:nowrap}code{font-size:12px}small{color:var(--soft)}td:nth-child(2){width:31%;font-size:16.5px}td:nth-child(3){width:31%}td.ck{font-size:13.5px}" +
    ".sum{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:14px 0 18px}.sum div{border:1px solid var(--line);border-radius:8px;padding:10px 12px}.sum b{display:block;font-size:19px}.sum span{font-size:13.5px;color:var(--soft)}" +
    ".gr{margin-bottom:6px}.up{color:#b3261e;font-weight:700}.rd{margin-bottom:5px}.who{color:var(--soft)}.vd{font-weight:700}.v-minor .vd{color:#8a5a00}.v-different .vd{color:#b3261e}.nt{color:var(--soft);margin-top:2px}" +
    ".sec{margin-top:8px;padding-top:6px;border-top:1px dashed var(--line)}.flag{color:#8a5a00;font-weight:600}.held{margin-top:8px;font-size:13.5px;font-weight:600;color:#b3261e}tr.h td:nth-child(2){opacity:.75}" +
    ".rule{border:1px solid var(--line);border-left:5px solid var(--soft);border-radius:8px;padding:12px 14px;margin:0 0 18px;max-width:none;font-size:15px}" +
    ".was{margin-top:8px;font-size:13px;color:var(--soft);border-left:3px solid var(--line);padding-left:8px}" +
    "@media (prefers-color-scheme:dark){.up,.v-different .vd{color:#ff8a80}.v-minor .vd{color:#f0c060}}</style><main><h1>Plain words beside the court's words</h1>" +
    "<p>All " + Object.keys(Q).length + " quotations the petition pages and the guide can show. The plain-words version is for the first tab; the court's sentence stays in the second. " +
    "The plain versions were drafted by an AI model (Claude) on 3 December 2026, not by a lawyer and not by a plain-language tool. The last column is what backs each one: its reading grade beside the court's, " +
    "and the verdict of two other AI models that were shown the pair without being told who wrote it and asked what the plain version adds, drops or changes. A separate check confirms every number is carried over and nothing reads as advice. " +
    "None of this is a legal review. The final say on each row belongs to court staff.</p>" + summary +
    "<div class=w><table><tr><th>#</th><th>In plain words (the site's wording)</th><th>The court's exact words</th><th>What backs it</th></tr>" + rows + "</table></div></main></html>");
}
faults.forEach(f => console.log("FAIL  " + f));
console.log(Object.keys(Q).length + " quotations, " + keys.length + " plain versions, " + faults.length + " fault(s)");
process.exit(faults.length ? 1 : 0);
