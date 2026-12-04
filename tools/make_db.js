/* Writes db/catalog.sql: the sections, steps, questions and options of the petition, read from
   src/petition-data.js, so the database can never disagree with the form.

   Option ids are kept in db/option-ids.json. An option keeps its id for good; a new option gets
   the next free number, and a removed option's id is never reused. That keeps every stored
   answer and every statistic pointing at the same choice.

   Run: node tools/make_db.js          (rewrites the files)
        node tools/make_db.js --check  (changes nothing; fails if the files are out of date) */
"use strict";
const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..");
global.window = global;
require(path.join(ROOT, "src/petition-data.js"));
const P = Object.values(global).find((v) => v && v.STEPS && v.SECTIONS);

/* Fields printed on the confidential form (PO-0104) only. Their typed answers go to confidential_text. */
const CONFIDENTIAL = new Set([
  "pdob", "psex", "prace", "phomeStreet", "phomeUnit", "phomeCity", "phomeState", "phomeZip", "privEmail", "pcell", "phomePh", "pwork", "preach", "notify", "notifyMethod",
  "hhPeople.dob", "hhPeople.age", "hhPeople.sex", "hhPeople.race",
  "npPeople.first", "npPeople.middle", "npPeople.last", "npPeople.age", "npPeople.sex", "npPeople.race",
  "rdob", "rssn", "raddrStreet", "raddrUnit", "raddrCity", "raddrState", "raddrZip", "rsex", "rrace", "rhair", "reyes", "rheightFt", "rheightIn", "rweight", "rscars",
  "rcell", "rhomePh", "rworkPh", "remail", "rplaces", "agencies.place"
]);
/* Fields that identify someone, and the label that replaces their value wherever it turns up in
   free text when a hidden-name example is made (db/schema.sql, make_redacted_samples). */
const REDACT_AS = {
  pfirst: "PETITIONER", pmiddle: "PETITIONER", plast: "PETITIONER", signName: "PETITIONER",
  rfirst: "RESPONDENT", rmiddle: "RESPONDENT", rlast: "RESPONDENT",
  "hhPeople.first": "PERSON", "hhPeople.middle": "PERSON", "hhPeople.last": "PERSON",
  "npPeople.first": "PERSON", "npPeople.middle": "PERSON", "npPeople.last": "PERSON", "affiants.first": "PERSON", "affiants.last": "PERSON", owners: "PERSON", "animals.name": "ANIMAL",
  /* Street, unit and ZIP code of each address hide as ADDRESS. City and state get no label: alone they identify nobody and turn up in ordinary sentences. */
  phomeStreet: "ADDRESS", phomeUnit: "ADDRESS", phomeZip: "ADDRESS", raddrStreet: "ADDRESS", raddrUnit: "ADDRESS", raddrZip: "ADDRESS",
  pubAddrStreet: "ADDRESS", pubAddrUnit: "ADDRESS", pubAddrZip: "ADDRESS", stayAddrStreet: "ADDRESS", stayAddrUnit: "ADDRESS", stayAddrZip: "ADDRESS",
  evictAddrStreet: "ADDRESS", evictAddrUnit: "ADDRESS", evictAddrZip: "ADDRESS", possHomeStreet: "ADDRESS", possHomeUnit: "ADDRESS", possHomeZip: "ADDRESS",
  rplaces: "PLACE",
  pubEmail: "EMAIL", privEmail: "EMAIL", remail: "EMAIL",
  pcell: "PHONE", phomePh: "PHONE", pwork: "PHONE", rcell: "PHONE", rhomePh: "PHONE", rworkPh: "PHONE", "phones.num": "PHONE",
  rssn: "SSN", pdob: "DATE OF BIRTH", rdob: "DATE OF BIRTH", "hhPeople.dob": "DATE OF BIRTH", "inc.date": "DATE",
  "caseRecords.name": "CASE NAME", "caseRecords.no": "CASE NUMBER", convCause: "CASE NUMBER",
  schoolName: "SCHOOL", schoolCorp: "SCHOOL", possCar: "VEHICLE"
};
/* Pages with nothing to answer. */
const NO_ANSWER = new Set(["ready", "review", "documents", "submitted"]);
const INCIDENT = [["date", "Date"], ["place", "Place"], ["what", "What happened"], ["present", "Who was there"]];

function q(s) { return s == null ? "null" : "'" + String(s).replace(/'/g, "''") + "'"; }

const steps = [], questions = [], options = [];
P.STEPS.forEach((s, i) => {
  steps.push({ id: s.id, section: s.section, title: s.title, optional: !!s.optional, sort: i });
  const f = s.field || {};
  if (NO_ANSWER.has(f.type)) return;
  const add = (id, label, type, opts, repeatable, tierOf) => {
    const free = type === "text" && (f.type === "textarea" || f.type === "incidents");
    questions.push({ id, step: s.id, label, type, repeatable: !!repeatable, conf: CONFIDENTIAL.has(id), redact: REDACT_AS[id] || null, free });
    (opts || []).forEach((o, k) => options.push({ question: id, code: o.v, label: o.l, tier: tierOf ? tierOf(o) : null, sort: k }));
  };
  switch (f.type) {
    case "text": case "textarea": add(s.id, s.title, "text"); break;
    case "choice": add(s.id, s.title, "single", f.options); break;
    case "multi": add(s.id, s.title, "multi", f.options); break;
    case "group":
      f.items.forEach((it) => add(it.id, it.label, it.kind === "choice" ? "single" : "text", it.options)); break;
    case "records":
      f.items.forEach((it) => add((f.bareIds ? "" : s.id + ".") + it.id, it.label, it.kind === "choice" ? "single" : "text", it.options, true)); break;
    case "incidents":
      INCIDENT.forEach((p) => add("inc." + p[0], p[1], "text", null, true)); break;
    case "tiers": {
      const all = [], tier = new Map();
      f.tiers.forEach((t, n) => t.options.forEach((o) => { all.push(o); tier.set(o.v, n + 1); }));
      add(s.id, s.title, "multi", all, false, (o) => tier.get(o.v));
      break;
    }
    default: throw new Error("Unknown field type " + f.type + " on step " + s.id);
  }
});

/* Stable option ids. */
const lockPath = path.join(ROOT, "db/option-ids.json");
const lock = fs.existsSync(lockPath) ? JSON.parse(fs.readFileSync(lockPath, "utf8")) : { next: 1, ids: {} };
options.forEach((o) => {
  const key = o.question + ":" + o.code;
  if (!lock.ids[key]) lock.ids[key] = lock.next++;
  o.id = lock.ids[key];
});
const seen = new Set();
questions.forEach((x) => { if (seen.has(x.id)) throw new Error("Two questions share the id " + x.id); seen.add(x.id); });
Object.keys(REDACT_AS).forEach((k) => { if (!seen.has(k)) throw new Error("REDACT_AS names a question that does not exist: " + k); });
CONFIDENTIAL.forEach((k) => { if (!seen.has(k)) throw new Error("CONFIDENTIAL names a question that does not exist: " + k); });

let sql = "-- Generated by tools/make_db.js from src/petition-data.js. Do not edit by hand.\n\n";
sql += "insert into sections (id, name) values\n" + P.SECTIONS.map((n, i) => "  (" + i + ", " + q(n) + ")").join(",\n") + ";\n\n";
sql += "insert into steps (id, section_id, title, optional, sort) values\n" +
  steps.map((s) => "  (" + [q(s.id), s.section, q(s.title), s.optional, s.sort].join(", ") + ")").join(",\n") + ";\n\n";
sql += "insert into questions (id, step_id, label, answer_type, repeatable, confidential, free_text, redact_as, sort) values\n" +
  questions.map((x, i) => "  (" + [q(x.id), q(x.step), q(x.label), q(x.type), x.repeatable, x.conf, x.free, q(x.redact), i].join(", ") + ")").join(",\n") + ";\n\n";
sql += "insert into options (id, question_id, code, label, tier, sort) values\n" +
  options.map((o) => "  (" + [o.id, q(o.question), q(o.code), q(o.label), o.tier == null ? "null" : o.tier, o.sort].join(", ") + ")").join(",\n") + ";\n";

const out = { "db/catalog.sql": sql, "db/option-ids.json": JSON.stringify(lock, null, 2) + "\n" };
/* One row per question, and one more per option, for whoever writes sample filings. */
function c(v) { v = v == null ? "" : String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }
const secOf = new Map(steps.map((s) => [s.id, s.section]));
let csv = "section_no,section,question_id,question,answer_type,repeatable,confidential,free_text,redact_as,option_id,option_code,option_label,tier\n";
questions.forEach((x) => {
  const row = [secOf.get(x.step), P.SECTIONS[secOf.get(x.step)], x.id, x.label, x.type, x.repeatable, x.conf, x.free, x.redact || ""];
  const os = options.filter((o) => o.question === x.id);
  if (!os.length) csv += row.concat(["", "", "", ""]).map(c).join(",") + "\n";
  os.forEach((o) => { csv += row.concat([o.id, o.code, o.label, o.tier == null ? "" : o.tier]).map(c).join(",") + "\n"; });
});
out["db/codebook.csv"] = csv;

/* --check: change nothing, and fail if any file is not what the petition would generate now. */
if (process.argv.includes("--check")) {
  const stale = Object.keys(out).filter((f) => !fs.existsSync(path.join(ROOT, f)) || fs.readFileSync(path.join(ROOT, f), "utf8") !== out[f]);
  if (stale.length) {
    console.log("FAIL the database catalog does not match src/petition-data.js: " + stale.join(", ") + ". Run node tools/make_db.js and commit the result.");
    process.exit(1);
  }
  console.log("ok   db/catalog.sql, db/codebook.csv and db/option-ids.json match src/petition-data.js");
  process.exit(0);
}
fs.mkdirSync(path.join(ROOT, "db"), { recursive: true });
Object.keys(out).forEach((f) => fs.writeFileSync(path.join(ROOT, f), out[f]));
console.log("db/catalog.sql: " + P.SECTIONS.length + " sections, " + steps.length + " steps, " + questions.length + " questions, " + options.length + " options");
