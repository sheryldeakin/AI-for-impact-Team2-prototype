/* Scores the petition's own checks (reqs() in src/petition-data.js) against the 30 filings in
   data/synthetic_filings_daymian_v4/, each of which leaves out one required answer on purpose
   (scenarios_key.csv, column missing_required).

       node tools/score_planted_gaps.js

   For each filing it prints the planted gap, whether a check flagged it, and every other flag.
   Old one-box answers (pname, phome ...) are split into the petition's current boxes the same way
   tools/make_synthetic_v3.js does, so the checks see what the generated set holds. Changes nothing. */
"use strict";
const fs = require("fs");
const path = require("path");
const ROOT = path.join(__dirname, "..");
const DIR = path.join(ROOT, "data/synthetic_filings_daymian_v4");

function parseCsv(text) {
  const rows = []; let row = [], f = "", q = false;
  text = text.replace(/^\ufeff/, "");
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"' && text[i + 1] === '"') { f += '"'; i++; } else if (c === '"') q = false; else f += c; continue; }
    if (c === '"') q = true; else if (c === ",") { row.push(f); f = ""; } else if (c === "\r") {} else if (c === "\n") { row.push(f); rows.push(row); row = []; f = ""; } else f += c;
  }
  if (f !== "" || row.length) { row.push(f); rows.push(row); }
  const h = rows.shift();
  return rows.filter((r) => r.some((v) => v !== "")).map((r) => Object.fromEntries(h.map((k, j) => [k, r[j] ?? ""])));
}

/* Copied from tools/make_synthetic_v3.js (that file runs on load, so it cannot be required). */
const NAME_PARTS = { pname: "p", rname: "r", "hhPeople.name": "hhPeople.", "npPeople.name": "npPeople.", "affiants.name": "affiants." };
const ADDR_BOXES = ["phome", "raddr", "pubAddr", "stayAddr", "evictAddr", "possHome"];
const STATE_NAMES = { IN: "Indiana", IL: "Illinois", OH: "Ohio", MI: "Michigan", KY: "Kentucky", WI: "Wisconsin" };
function splitName(v) {
  const t = v.replace(/\s*\([^)]*\)\s*/g, " ").trim().split(/\s+/).filter(Boolean);
  if (!t.length) return {};
  if (t.length === 1) return { first: t[0] };
  return { first: t[0], middle: t.slice(1, -1).join(" "), last: t[t.length - 1] };
}
function splitAddr(v) {
  const parts = v.split(/\s*,\s*/).map((x) => x.trim()).filter(Boolean), out = {};
  const sz = parts.length > 1 && parts[parts.length - 1].match(/^([A-Z]{2}|Indiana|Illinois|Ohio|Michigan|Kentucky)\.?(?:\s+(\d{5}))?$/);
  if (sz) { parts.pop(); out.State = STATE_NAMES[sz[1]] || sz[1]; if (sz[2]) out.Zip = sz[2]; }
  if (parts.length > 1 && (sz || /^[A-Z][a-z]+(?: [A-Z][a-z]+)*$/.test(parts[parts.length - 1]))) out.City = parts.pop();
  let k = parts.findIndex((x) => /^(\d|PO Box|P\.O\.)/i.test(x));
  if (k < 0) k = 0;
  if (parts.length) { out.Street = parts[k]; const rest = parts.filter((_, j) => j !== k); if (rest.length) out.Unit = rest.join(", "); }
  return out;
}
function splitOld(r) {
  const q = r.question_id, v = String(r.value || "");
  const row = (qid, value) => Object.assign({}, r, { question_id: qid, value });
  if (NAME_PARTS[q]) {
    const n = splitName(v), b = NAME_PARTS[q];
    /* A person giving an affidavit has first and last name boxes only: a middle name joins the first. */
    if (q === "affiants.name" && n.middle) { n.first += " " + n.middle; delete n.middle; }
    return ["first", "middle", "last"].filter((k) => n[k]).map((k) => row(b + k, n[k]));
  }
  if (ADDR_BOXES.includes(q)) {
    const a = splitAddr(v);
    return ["Street", "Unit", "City", "State", "Zip"].filter((k) => a[k]).map((k) => row(q + k, a[k]));
  }
  if (q === "rheight") {
    const m = v.match(/(\d)\s*(?:'|ft|feet)\s*(\d{1,2})?/i);
    if (!m) return [row("rheightFt", v)];
    return [row("rheightFt", m[1])].concat(m[2] ? [row("rheightIn", m[2])] : []);
  }
  return [r];
}
const FLAGS = ["--src", "--count", "--abandoned", "--out"];
const argList = (name) => { const i = process.argv.indexOf(name); if (i < 0) return null; const out = []; for (let k = i + 1; k < process.argv.length && !FLAGS.includes(process.argv[k]); k++) out.push(process.argv[k]); return out; };

global.window = global;
require(path.join(ROOT, "src/petition-data.js"));
const P = global.PETITION3;
const Q = {}, OPT = {};
parseCsv(fs.readFileSync(path.join(ROOT, "db/codebook.csv"), "utf8")).forEach((r) => {
  Q[r.question_id] = Q[r.question_id] || { type: r.answer_type };
  if (r.option_id) OPT[r.option_id] = { q: r.question_id, code: r.option_code };
});
const read = (f) => parseCsv(fs.readFileSync(path.join(DIR, f), "utf8"));
const choices = read("answer_choices.csv").concat(read("confidential_choices.csv"));
const texts = read("answer_text.csv").concat(read("confidential_text.csv")).filter((r) => r.value.trim() !== "").flatMap(splitOld);
const key = read("scenarios_key.csv");

function answersOf(id) {
  const a = {};
  const put = (qid, rec, v, multi) => {
    if (qid.includes(".")) { const [s, it] = qid.split("."); a[s] = a[s] || []; a[s][rec] = a[s][rec] || {}; a[s][rec][it] = v; }
    else if (multi) (a[qid] = a[qid] || []).push(v);
    else a[qid] = v;
  };
  choices.filter((r) => r.filing_id === id).forEach((r) => { const o = OPT[r.option_id]; put(o.q, Number(r.record_no), o.code, Q[o.q].type === "multi"); });
  texts.filter((r) => r.filing_id === id).forEach((r) => put(r.question_id, Number(r.record_no), r.value, false));
  Object.keys(a).forEach((k) => { if (Array.isArray(a[k]) && a[k].some((x) => x && typeof x === "object")) a[k] = Array.from(a[k], (x) => x || {}); });
  return a;
}

/* Which flag counts as catching each planted gap. pdob and psex have no check yet (see CHANGELOG). */
const CATCHES = { signDate: ["signature"], signName: ["signature"], "inc.date": ["inc"], "inc.what": ["inc"], "inc.place": ["inc"],
  "affiants.name": ["affiants"], "hhPeople.name": ["hhPeople"], convCause: ["conv"] };

let caught = 0, other = 0;
const missed = [];
for (const s of key) {
  const R = P.reqs(answersOf(s.filing_id));
  const want = CATCHES[s.missing_required] || [s.missing_required];
  const hit = want.find((f) => R[f]);
  if (hit) caught++; else missed.push("#" + s.scenario_no + " " + s.missing_required);
  console.log("#" + s.scenario_no + "  planted " + s.missing_required + ": " + (hit ? "flagged" : "NOT flagged") + "   (" + s.notes + ")");
  Object.entries(R).forEach(([f, list]) => list.forEach((x, k) => {
    if (f === hit && k === 0) return;
    other++;
    console.log("      other flag  " + f + (x.idx != null ? "[" + x.idx + "]" : "") + (x.level ? " (" + x.level + ")" : "") + ": " + x.text);
  }));
}
console.log("\n" + caught + " of " + key.length + " planted gaps flagged. Not flagged: " + missed.join(", "));
console.log(other + " other flags, listed above. Each needs a person to say whether the answer is really missing.");
