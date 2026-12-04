/* Writes db/samples.sql: ten made-up filings, from the CSV files in db/samples/, in the shape
   db/schema.sql wants. Load it after schema.sql and catalog.sql. Every name, address and number in
   them is invented (emails at example.com, 555-01xx phones, Social Security numbers starting 900,
   which are never issued).

   The CSVs are kept as written; this script makes them fit:
     - filing_id 1..10 becomes a fixed UUID, so the same sample always has the same id;
     - row_index is record_no;
     - each filing gets a made-up filing number, route 'guided', its county, and status 'queued'
       (sent, waiting for the clerk); created_at is started_at;
     - a choice on a confidential question (sex, notification) goes to confidential_choices;
     - every question and option is checked against db/codebook.csv, so a sample cannot name a
       question that does not exist or put an answer in the wrong table.

   Run: node tools/make_samples.js          (rewrites db/samples.sql)
        node tools/make_samples.js --check  (changes nothing; fails if db/samples.sql is out of date) */
"use strict";
const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..");
const SRC = path.join(ROOT, "db", "samples");
const OUT = path.join(ROOT, "db", "samples.sql");

/* Indiana's county numbers, as they start a cause number (49D02-... is Marion). Add a county here
   before using it in a sample. */
const COUNTY_NO = { Allen: "02", Hamilton: "29", Lake: "45", Marion: "49", Monroe: "53", "St. Joseph": "71", Tippecanoe: "79" };

/* A small CSV reader: quoted fields, doubled quotes, commas and line breaks inside quotes. */
function readCsv(file) {
  const t = fs.readFileSync(file, "utf8").replace(/^﻿/, "");
  const rows = [];
  let row = [], cell = "", quoted = false;
  for (let i = 0; i < t.length; i++) {
    const ch = t[i];
    if (quoted) {
      if (ch === '"' && t[i + 1] === '"') { cell += '"'; i++; }
      else if (ch === '"') quoted = false;
      else cell += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ",") { row.push(cell); cell = ""; }
    else if (ch === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
    else if (ch !== "\r") cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  const head = rows.shift();
  return rows.filter((r) => r.length > 1 || r[0] !== "").map((r, n) => {
    if (r.length !== head.length) throw new Error(path.basename(file) + " line " + (n + 2) + ": " + r.length + " fields, expected " + head.length);
    return Object.fromEntries(head.map((h, i) => [h, r[i]]));
  });
}

const problems = [];
const codebook = readCsv(path.join(ROOT, "db", "codebook.csv"));
const question = new Map(), option = new Map();
codebook.forEach((r) => {
  question.set(r.question_id, { type: r.answer_type, confidential: r.confidential === "true" });
  if (r.option_id) option.set(Number(r.option_id), r.question_id);
});

const filings = readCsv(path.join(SRC, "filings.csv"));
const choices = readCsv(path.join(SRC, "answer_choices.csv"));
const typed = readCsv(path.join(SRC, "answer_text.csv"));
const confTyped = readCsv(path.join(SRC, "confidential_text.csv"));

const uuid = (n) => "5a3e0000-0000-4000-8000-" + String(n).padStart(12, "0");
const q = (s) => (s == null || s === "" ? "null" : "'" + String(s).replace(/'/g, "''") + "'");
const known = new Set(filings.map((f) => f.filing_id));
const where = (file, r) => file + " filing " + r.filing_id + " " + r.question_id + " #" + r.row_index;
const recordNo = (file, r) => {
  if (!/^\d+$/.test(r.row_index)) problems.push(where(file, r) + ": row_index is not a whole number");
  return Number(r.row_index);
};
[["answer_choices.csv", choices], ["answer_text.csv", typed], ["confidential_text.csv", confTyped]].forEach(([file, rows]) =>
  rows.forEach((r) => { if (!known.has(r.filing_id)) problems.push(where(file, r) + ": no such filing in filings.csv"); }));

/* Filings. */
const filingRows = filings.map((f) => {
  const county = (typed.find((r) => r.filing_id === f.filing_id && r.question_id === "county") || {}).value;
  if (!COUNTY_NO[county]) problems.push("filing " + f.filing_id + ": county " + JSON.stringify(county) + " has no number in COUNTY_NO");
  if (f.status !== "submitted") problems.push("filing " + f.filing_id + ": status " + f.status + "; only 'submitted' samples are expected");
  const sent = new Date(f.submitted_at);
  if (isNaN(sent)) problems.push("filing " + f.filing_id + ": submitted_at is not a date");
  const yymm = isNaN(sent) ? "0000" : String(sent.getUTCFullYear()).slice(2) + String(sent.getUTCMonth() + 1).padStart(2, "0");
  const number = (COUNTY_NO[county] || "00") + "D01-" + yymm + "-PO-9" + String(f.filing_id).padStart(5, "0");
  return "  (" + [q(uuid(f.filing_id)), q(number), q(county), "'guided'", "'queued'", q(f.created_at), q(f.submitted_at), "true"].join(", ") + ")";
});

/* Choices, split by whether the question is on the confidential form. */
const pub = [], conf = [];
const single = new Map();
choices.forEach((r) => {
  const id = Number(r.option_id), qid = option.get(id);
  if (!qid) return problems.push(where("answer_choices.csv", r) + ": option " + r.option_id + " is not in the codebook");
  if (qid !== r.question_id) return problems.push(where("answer_choices.csv", r) + ": option " + id + " belongs to " + qid);
  if (question.get(qid).type === "single") {
    const k = r.filing_id + "|" + qid + "|" + r.row_index;
    if (single.has(k)) problems.push(where("answer_choices.csv", r) + ": a one-answer question with two answers");
    single.set(k, true);
  }
  const row = "  (" + [q(uuid(r.filing_id)), id, recordNo("answer_choices.csv", r)].join(", ") + ")";
  (question.get(qid).confidential ? conf : pub).push(row);
});

/* Typed answers: each file must hold only its own kind of question. */
function textRows(file, rows, wantConfidential) {
  return rows.map((r) => {
    const x = question.get(r.question_id);
    if (!x) problems.push(where(file, r) + ": no such question in the codebook");
    else if (x.type !== "text") problems.push(where(file, r) + ": a " + x.type + " question; its answer belongs in answer_choices.csv");
    else if (x.confidential !== wantConfidential) problems.push(where(file, r) + ": " + (x.confidential ? "a confidential question; move it to confidential_text.csv" : "not a confidential question; move it to answer_text.csv"));
    return "  (" + [q(uuid(r.filing_id)), q(r.question_id), recordNo(file, r), q(r.value)].join(", ") + ")";
  });
}
const pubText = textRows("answer_text.csv", typed, false);
const confText = textRows("confidential_text.csv", confTyped, true);

if (problems.length) {
  console.log("FAIL db/samples/ does not fit the codebook:\n  " + problems.join("\n  "));
  process.exit(1);
}

const block = (head, rows) => (rows.length ? head + " values\n" + rows.join(",\n") + ";\n\n" : "");
let sql = "-- Generated by tools/make_samples.js from db/samples/*.csv. Do not edit by hand.\n" +
  "-- Made-up filings for trying the database. Load after schema.sql and catalog.sql, with the service key.\n\n";
sql += block("insert into filings (id, filing_number, county, route, status, started_at, submitted_at, is_sample)", filingRows);
sql += block("insert into answer_choices (filing_id, option_id, record_no)", pub);
sql += block("insert into confidential_choices (filing_id, option_id, record_no)", conf);
sql += block("insert into answer_text (filing_id, question_id, record_no, value)", pubText);
sql += block("insert into confidential_text (filing_id, question_id, record_no, value)", confText);
sql = sql.replace(/\n+$/, "\n");

const counts = filings.length + " filings, " + pub.length + " choices, " + conf.length + " confidential choices, " +
  pubText.length + " typed answers, " + confText.length + " confidential typed answers";
if (process.argv.includes("--check")) {
  if (!fs.existsSync(OUT) || fs.readFileSync(OUT, "utf8") !== sql) {
    console.log("FAIL db/samples.sql does not match db/samples/*.csv. Run node tools/make_samples.js and commit the result.");
    process.exit(1);
  }
  console.log("ok   db/samples.sql matches db/samples/*.csv (" + counts + ")");
  process.exit(0);
}
fs.writeFileSync(OUT, sql);
console.log("db/samples.sql: " + counts);
