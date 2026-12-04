/* Checks the sample filings in data/synthetic/*.csv against db/schema.sql and db/codebook.csv before
   they are loaded. Each CSV is named after the table it fills (filings.csv -> filings). Changes nothing.

   What it checks
     columns      every CSV column exists in its table; every required column (not null, no default) is there
     types        uuid, smallint, integer, boolean, timestamptz and date values parse; required values are not empty
     allowed      values allowed by a check constraint (filings.status, filings.route, filings.stage ...)
     keys         no duplicate primary keys; every filing_id points at a row of filings.csv
     codebook     question_id and option_id exist, the option belongs to the question, a choice question
                  is stored as an option and a typed question as text
     confidential answers to PO-0104 questions are in confidential_text or confidential_choices and nothing else
                  is (schema.sql's right_table trigger refuses them anywhere else)
     records      record numbers above 0 only on repeatable questions; one option per single-choice answer
     branches     no answer to a page the petition would not have shown, given the filing's other answers
     leaks        a confidential address, phone, email or SSN typed again into a public answer
     incidents    a name or place in inc.what or inc.place that none of the filing's other answers has, and
                  that the data ties to something else: a name from another filing's name fields, a city
                  found only in addresses from other counties, or another county ("Lake County"). Made for
                  generated copies, where a name or place changed elsewhere can survive in the story.
                  Accents and case are ignored, so "Hector" matches "Héctor".

   Run: node tools/validate_synthetic.js [folder] [--all]
        (default data/synthetic; --all lists every example, not three; exit 1 if any error) */
"use strict";
const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..");
const ARGS = process.argv.slice(2);
const ALL = ARGS.includes("--all");
const DIR = path.resolve(ARGS.find((a) => !a.startsWith("--")) || path.join(ROOT, "data/synthetic"));

/* ---------------------------------------------------------------- reading files */

function parseCsv(text) {
  const rows = [];
  let row = [], field = "", quoted = false, i = 0;
  text = text.replace(/^﻿/, "");
  while (i < text.length) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"' && text[i + 1] === '"') { field += '"'; i += 2; continue; }
      if (ch === '"') { quoted = false; i++; continue; }
      field += ch; i++; continue;
    }
    if (ch === '"') { quoted = true; i++; continue; }
    if (ch === ",") { row.push(field); field = ""; i++; continue; }
    if (ch === "\r") { i++; continue; }
    if (ch === "\n") { row.push(field); rows.push(row); row = []; field = ""; i++; continue; }
    field += ch; i++;
  }
  if (field !== "" || row.length) { row.push(field); rows.push(row); }
  const header = rows.shift() || [];
  /* line: the line number in the file, for messages (the header is line 1). */
  return { header, rows: rows.filter((r) => r.some((v) => v !== "")).map((r, k) => {
    const o = { _line: k + 2 };
    header.forEach((h, j) => { o[h] = r[j] === undefined ? "" : r[j]; });
    if (r.length !== header.length) o._width = r.length;
    return o;
  }) };
}

/* Tables, columns, types, not-null, defaults, check-in lists, ranges, references and primary keys,
   read from the create table statements in schema.sql. */
function parseSchema(sql) {
  sql = sql.replace(/--[^\n]*/g, "");
  const tables = {};
  const re = /create table (\w+)\s*\(/gi;
  let m;
  while ((m = re.exec(sql))) {
    let i = re.lastIndex, depth = 1;
    const start = i;
    while (depth && i < sql.length) { const ch = sql[i++]; if (ch === "(") depth++; else if (ch === ")") depth--; }
    const parts = [];
    let d = 0, cur = "";
    for (const ch of sql.slice(start, i - 1)) {
      if (ch === "(") d++;
      if (ch === ")") d--;
      if (ch === "," && d === 0) { parts.push(cur); cur = ""; } else cur += ch;
    }
    parts.push(cur);
    const t = { name: m[1], columns: {}, order: [], pk: [] };
    for (let p of parts) {
      p = p.trim().replace(/\s+/g, " ");
      if (!p) continue;
      const pk = p.match(/^primary key \(([^)]*)\)/i);
      if (pk) { t.pk = pk[1].split(",").map((s) => s.trim()); continue; }
      if (/^(unique|check|foreign key|constraint)\b/i.test(p)) continue;
      const c = p.match(/^(\w+) (\w+)/);
      if (!c) continue;
      const inList = p.match(/check \(\s*\w+ in \(([^)]*)\)\s*\)/i);
      const range = p.match(/check \(\s*\w+ between (-?\d+) and (-?\d+)\s*\)/i);
      const ref = p.match(/references (\w+)\s*\((\w+)\)/i);
      const col = {
        name: c[1], type: c[2].toLowerCase(),
        notNull: /\bnot null\b/i.test(p) || /\bprimary key\b/i.test(p),
        hasDefault: /\bdefault\b/i.test(p) || /serial$/i.test(c[2]),
        allowed: inList ? inList[1].split(",").map((s) => s.trim().replace(/^'|'$/g, "")) : null,
        range: range ? [Number(range[1]), Number(range[2])] : null,
        ref: ref ? { table: ref[1], column: ref[2] } : null
      };
      if (/\bprimary key\b/i.test(p)) t.pk = [col.name];
      t.columns[col.name] = col;
      t.order.push(col.name);
    }
    tables[t.name] = t;
  }
  return tables;
}

function loadCodebook() {
  const { rows } = parseCsv(fs.readFileSync(path.join(ROOT, "db/codebook.csv"), "utf8"));
  const questions = {}, options = {};
  rows.forEach((r) => {
    if (!questions[r.question_id]) {
      questions[r.question_id] = {
        id: r.question_id, type: r.answer_type, repeatable: r.repeatable === "true",
        confidential: r.confidential === "true", redact: r.redact_as || null, free: r.free_text === "true"
      };
    }
    if (r.option_id) options[r.option_id] = { id: r.option_id, question: r.question_id, code: r.option_code };
  });
  return { questions, options };
}

/* Which page each question is on, and that page's show rule, from the petition itself (the same
   walk as tools/make_db.js). */
function loadPages() {
  global.window = global;
  require(path.join(ROOT, "src/petition-data.js"));
  const P = Object.values(global).find((v) => v && v.STEPS && v.SECTIONS);
  const pageOf = {};
  P.STEPS.forEach((s) => {
    const f = s.field || {};
    if (["text", "textarea", "choice", "multi", "tiers"].includes(f.type)) pageOf[s.id] = s;
    else if (f.type === "group") f.items.forEach((it) => { pageOf[it.id] = s; });
    else if (f.type === "records") f.items.forEach((it) => { pageOf[(f.bareIds ? "" : s.id + ".") + it.id] = s; });
    else if (f.type === "incidents") ["date", "place", "what", "present"].forEach((k) => { pageOf["inc." + k] = s; });
  });
  return pageOf;
}

/* ---------------------------------------------------------------- types */

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const INT = /^-?\d+$/;
function typeProblem(type, v) {
  switch (type) {
    case "uuid": return UUID.test(v) ? null : "not a uuid";
    case "smallint": return INT.test(v) && Math.abs(Number(v)) <= 32767 ? null : "not a smallint";
    case "integer": return INT.test(v) && Math.abs(Number(v)) <= 2147483647 ? null : "not an integer";
    case "bigint": case "bigserial": return INT.test(v) ? null : "not an integer";
    case "boolean": return /^(true|false|t|f|yes|no|on|off|1|0)$/i.test(v) ? null : "not a boolean";
    case "timestamptz": return /^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?)?(Z|[+-]\d{2}(:?\d{2})?)?$/.test(v) && !isNaN(Date.parse(v)) ? null : "not a timestamp";
    case "date": return /^\d{4}-\d{2}-\d{2}$/.test(v) && !isNaN(Date.parse(v)) ? null : "not a date";
    default: return null;
  }
}

/* ---------------------------------------------------------------- findings */

const findings = new Map();
function report(level, file, check, message, line, example) {
  const key = level + "|" + file + "|" + check + "|" + message;
  if (!findings.has(key)) findings.set(key, { level, file, check, message, lines: [], examples: [] });
  const f = findings.get(key);
  if (line != null) f.lines.push(line);
  if (example != null && (ALL || f.examples.length < 3) && !f.examples.includes(example)) f.examples.push(example);
}

/* ---------------------------------------------------------------- the checks */

const tables = parseSchema(fs.readFileSync(path.join(ROOT, "db/schema.sql"), "utf8"));
const book = loadCodebook();
const pageOf = loadPages();

if (!fs.existsSync(DIR)) { console.log("FAIL no folder " + DIR); process.exit(1); }
const files = fs.readdirSync(DIR).filter((f) => f.endsWith(".csv")).sort();
if (!files.length) { console.log("FAIL no CSV files in " + DIR); process.exit(1); }
const data = {};
files.forEach((f) => { data[f] = parseCsv(fs.readFileSync(path.join(DIR, f), "utf8")); });

/* A column the schema calls record_no may have been written under another name; the content checks
   still run on it, and the name itself is reported under "columns". */
const RECORD = ["record_no", "row_index"];
const pick = (header, names) => names.find((n) => header.includes(n)) || null;

/* Filing ids: filings.id, or filings.filing_id when the CSV uses that name. */
const filingsCsv = data["filings.csv"];
const filingKey = filingsCsv ? pick(filingsCsv.header, ["id", "filing_id"]) : null;
const filingIds = new Set(filingsCsv && filingKey ? filingsCsv.rows.map((r) => r[filingKey]) : []);

for (const file of files) {
  const { header, rows } = data[file];
  const table = tables[file.replace(/\.csv$/, "")];
  if (!table) { report("error", file, "columns", "no table of this name in db/schema.sql"); continue; }

  /* columns */
  header.forEach((h) => {
    if (!table.columns[h]) report("error", file, "columns", "column \"" + h + "\" is not in " + table.name + " (its columns: " + table.order.join(", ") + ")");
  });
  table.order.forEach((c) => {
    const col = table.columns[c];
    if (col.notNull && !col.hasDefault && !header.includes(c)) report("error", file, "columns", "required column \"" + c + "\" (" + col.type + ", not null, no default) is missing");
  });
  rows.forEach((r) => { if (r._width) report("error", file, "columns", "row has " + r._width + " values, header has " + header.length, r._line); });

  /* types and allowed values */
  header.filter((h) => table.columns[h]).forEach((h) => {
    const col = table.columns[h];
    rows.forEach((r) => {
      const v = r[h];
      if (v === "") { if (col.notNull) report("error", file, "types", h + ": empty, but the column is not null (an empty CSV value loads as null)", r._line); return; }
      const p = typeProblem(col.type, v);
      if (p) report("error", file, "types", h + ": " + p + " (" + col.type + ")", r._line, v);
      if (col.allowed && !col.allowed.includes(v)) report("error", file, "allowed", h + ": \"" + v + "\" is not allowed (allowed: " + col.allowed.join(", ") + ")", r._line);
      if (col.range && INT.test(v) && (Number(v) < col.range[0] || Number(v) > col.range[1])) report("error", file, "allowed", h + ": " + v + " is outside " + col.range.join(" to "), r._line);
    });
  });

  /* primary key */
  const recCol = pick(header, RECORD);
  const pkCols = table.pk.map((c) => (c === "record_no" ? recCol : c === "id" && table.name === "filings" ? filingKey : c));
  if (table.pk.length && pkCols.every((c) => c && header.includes(c))) {
    const seen = new Map();
    rows.forEach((r) => {
      const k = pkCols.map((c) => r[c]).join("|");
      if (seen.has(k)) report("error", file, "keys", "duplicate primary key (" + table.pk.join(", ") + ")", r._line, k + " also on line " + seen.get(k));
      else seen.set(k, r._line);
    });
  }

  /* filing references */
  if (table.name !== "filings" && header.includes("filing_id")) {
    if (!filingsCsv) report("warn", file, "keys", "no filings.csv, so filing_id cannot be checked");
    else rows.forEach((r) => { if (!filingIds.has(r.filing_id)) report("error", file, "keys", "filing_id not in filings.csv", r._line, r.filing_id); });
  }

  /* codebook */
  const hasQ = header.includes("question_id"), hasO = header.includes("option_id");
  rows.forEach((r) => {
    const q = hasQ ? book.questions[r.question_id] : null;
    const o = hasO ? book.options[r.option_id] : null;
    if (hasQ && !q) report("error", file, "codebook", "question_id not in the codebook", r._line, r.question_id);
    if (hasO && !o) report("error", file, "codebook", "option_id not in the codebook", r._line, r.option_id);
    if (hasQ && hasO && q && o && o.question !== r.question_id) report("error", file, "codebook", "option belongs to another question", r._line, "option " + r.option_id + " is " + o.question + ":" + o.code + ", row says " + r.question_id);
    const qq = q || (o && book.questions[o.question]);
    if (!qq) return;
    const choiceTable = table.name === "answer_choices" || table.name === "confidential_choices";
    if (choiceTable && qq.type === "text") report("error", file, "codebook", "typed question stored as a choice", r._line, qq.id);
    if ((table.name === "answer_text" || table.name === "confidential_text") && qq.type !== "text") report("error", file, "codebook", qq.type + "-choice question stored as text (store its option_id in answer_choices or confidential_choices)", r._line, qq.id);

    /* confidential */
    if (table.name === "answer_text" && qq.confidential) report("error", file, "confidential", "confidential (PO-0104) question in the public answer_text table", r._line, qq.id);
    if (table.name === "confidential_text" && !qq.confidential) report("error", file, "confidential", "public question in confidential_text", r._line, qq.id);
    if (table.name === "answer_choices" && qq.confidential) report("error", file, "confidential", "confidential (PO-0104) choice in answer_choices (it belongs in confidential_choices)", r._line, qq.id);
    if (table.name === "confidential_choices" && !qq.confidential) report("error", file, "confidential", "public choice in confidential_choices", r._line, qq.id);

    /* records */
    const rec = recCol ? r[recCol] : "0";
    if (INT.test(rec) && Number(rec) > 0 && !qq.repeatable) report("error", file, "records", "record number above 0 on a question that is not repeatable", r._line, qq.id + " #" + rec);
  });

  /* one option per single-choice answer */
  if ((table.name === "answer_choices" || table.name === "confidential_choices") && hasO) {
    const seen = new Map();
    rows.forEach((r) => {
      const o = book.options[r.option_id];
      if (!o || book.questions[o.question].type !== "single") return;
      const k = r.filing_id + "|" + o.question + "|" + (recCol ? r[recCol] : "0");
      if (seen.has(k)) report("error", file, "records", "two options for one single-choice question", r._line, "filing " + r.filing_id + ", " + o.question + ", also line " + seen.get(k));
      else seen.set(k, r._line);
    });
  }
}

/* ---------------------------------------------------------------- across files, per filing */

const byFiling = new Map();
function filingOf(id) { if (!byFiling.has(id)) byFiling.set(id, { choices: [], texts: [] }); return byFiling.get(id); }
["answer_choices.csv", "confidential_choices.csv"].forEach((file) => {
  const d = data[file];
  if (d) d.rows.forEach((r) => { const o = book.options[r.option_id]; if (o) filingOf(r.filing_id).choices.push({ r, o, file }); });
});
["answer_text.csv", "confidential_text.csv"].forEach((file) => {
  const d = data[file];
  if (d) d.rows.forEach((r) => { if (book.questions[r.question_id]) filingOf(r.filing_id).texts.push({ r, file, q: book.questions[r.question_id] }); });
});

/* filings: status against what was submitted */
if (filingsCsv && filingKey) {
  const statusCol = tables.filings && tables.filings.columns.status;
  filingsCsv.rows.forEach((r) => {
    const id = r[filingKey];
    if (!byFiling.has(id)) report("warn", "filings.csv", "keys", "filing has no answers in any answer file", r._line, id);
    const sub = r.submitted_at, start = r.started_at || r.created_at;
    if (sub && start && Date.parse(sub) < Date.parse(start)) report("error", "filings.csv", "types", "submitted before it was started", r._line, id);
    if (!sub && statusCol && statusCol.allowed && statusCol.allowed.includes(r.status)) report("warn", "filings.csv", "allowed", "status \"" + r.status + "\" is a queue status, but the filing has no submitted_at", r._line, id);
  });
}

/* branches: rebuild the answers the petition's show rules read, then ask each answered page */
for (const [id, f] of byFiling) {
  const a = {};
  f.choices.forEach(({ o }) => {
    const q = book.questions[o.question];
    if (q.repeatable) return;
    if (q.type === "multi") (a[q.id] = a[q.id] || []).push(o.code); else a[q.id] = o.code;
  });
  f.texts.forEach(({ r, q }) => { if (!q.repeatable) a[q.id] = r.value; });
  const asked = f.choices.map((c) => ({ q: c.o.question, line: c.r._line, file: c.file })).concat(f.texts.map((t) => ({ q: t.q.id, line: t.r._line, file: t.file })));
  asked.forEach(({ q, line, file }) => {
    const page = pageOf[q];
    if (!page || !page.show) return;
    let shown = true;
    try { shown = !!page.show(a); } catch (e) { shown = true; }
    if (!shown) report("warn", file, "branches", "answer to a page the petition would not show for this filing (page \"" + page.id + "\")", line, "filing " + id + ", " + q);
  });

  /* leaks: an identifying confidential value typed again into a public answer */
  const secret = f.texts.filter((t) => t.file === "confidential_text.csv" && ["ADDRESS", "PHONE", "EMAIL", "SSN"].includes(t.q.redact) && t.r.value.trim().length >= 6);
  const publicTexts = f.texts.filter((t) => t.file === "answer_text.csv");
  secret.forEach((s) => {
    const needle = s.r.value.trim().toLowerCase().replace(/\s+/g, " ");
    const firstLine = needle.split(/[,\n]/)[0].trim();
    publicTexts.forEach((p) => {
      const hay = p.r.value.toLowerCase().replace(/\s+/g, " ");
      if (hay.includes(needle) || (firstLine.length >= 6 && hay.includes(firstLine))) {
        report("warn", "answer_text.csv", "leaks", "confidential " + s.q.id + " (" + s.q.redact.toLowerCase() + ") appears in a public answer", p.r._line, "filing " + id + ": " + p.q.id + " contains the " + s.q.id + " value");
      }
    });
  });
}

/* ---------------------------------------------------------------- incidents: names and places */

/* Compared without accents or case. */
const fold = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const byLength = (a, b) => b.length - a.length || (a < b ? -1 : 1);
/* Capitalised words that are not names, and name particles. */
const NOT_A_NAME = new Set(["jr", "sr", "mr", "mrs", "ms", "dr", "del", "los", "las", "van", "von", "der",
  "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december",
  "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]);
const nameTokens = (s) => (s.match(/\p{Lu}[\p{L}'’-]*\p{L}/gu) || [])
  .map((t) => ({ shown: t.replace(/['’]s$/, ""), key: fold(t.replace(/['’]s$/, "")) }))
  .filter((t) => t.key.length >= 3 && !NOT_A_NAME.has(t.key));
/* "..., Goshen, IN 46526" -> goshen */
const citiesOf = (s) => [...s.matchAll(/(?:^|,)\s*(\p{Lu}[^,\d]*?)\s*,\s*(?:IN|Indiana)\b/gu)].map((m) => fold(m[1]));
const NAME_FIELDS = new Set(Object.values(book.questions).filter((q) => ["PETITIONER", "RESPONDENT", "PERSON"].includes(q.redact) && !q.free).map((q) => q.id));
const INCIDENT = new Set(["inc.what", "inc.place"]);

const countyOfFiling = new Map(), nameOwners = new Map(), cityCounties = new Map(), countyNames = new Set();
for (const [id, f] of byFiling) {
  const c = f.texts.find((t) => t.q.id === "county");
  const county = c ? fold(c.r.value.trim()) : "";
  countyOfFiling.set(id, county);
  if (county) countyNames.add(county);
  f.texts.forEach(({ r, q }) => {
    if (NAME_FIELDS.has(q.id)) nameTokens(r.value).forEach((t) => { if (!nameOwners.has(t.key)) nameOwners.set(t.key, new Set()); nameOwners.get(t.key).add(id); });
    if (q.redact === "ADDRESS") citiesOf(r.value).forEach((city) => { if (!cityCounties.has(city)) cityCounties.set(city, new Set()); cityCounties.get(city).add(county); });
  });
}
/* Longest first, so "west lafayette" is taken before "lafayette" and "marion county" before "marion". */
const COUNTY_RE = countyNames.size ? new RegExp("(?<!\\p{L})(" + [...countyNames].sort(byLength).map(escRe).join("|") + ") county(?!\\p{L})", "gu") : null;
const CITY_RE = cityCounties.size ? new RegExp("(?<!\\p{L})(" + [...cityCounties.keys()].sort(byLength).map(escRe).join("|") + ")(?!\\p{L})", "gu") : null;
const PLACE_WORDS = new Set([...countyNames, ...cityCounties.keys()].flatMap((p) => p.split(/\s+/)));
/* Street names that contain a city's name and are not that city. */
const KNOWN_STREETS = [
  "indianapolis blvd"                                       /* Indianapolis Boulevard, a street in East Chicago */
];
const STREET_RE = new RegExp("(?<!\\p{L})(" + KNOWN_STREETS.map(escRe).join("|") + ")(?!\\p{L})", "gu");
function placesIn(text) {
  let t = fold(text).replace(STREET_RE, (m) => " ".repeat(m.length));
  const counties = [], cities = [];
  if (COUNTY_RE) t = t.replace(COUNTY_RE, (m, c) => { counties.push(c); return " ".repeat(m.length); });
  if (CITY_RE) t.replace(CITY_RE, (m) => { cities.push(m); return m; });
  return { counties, cities };
}

for (const [id, f] of byFiling) {
  const own = f.texts.filter((t) => !INCIDENT.has(t.q.id));
  const ownNames = new Set(own.flatMap((t) => nameTokens(t.r.value).map((x) => x.key)));
  const ownCities = new Set(), ownCounties = new Set([countyOfFiling.get(id)]);
  own.forEach((t) => { const p = placesIn(t.r.value); p.cities.forEach((c) => ownCities.add(c)); p.counties.forEach((c) => ownCounties.add(c)); });
  f.texts.filter((t) => INCIDENT.has(t.q.id)).forEach(({ r, q }) => {
    const where = "filing " + id + ", " + q.id + (r.record_no && r.record_no !== "0" ? " #" + r.record_no : "") + ": ";
    const seen = new Set();
    nameTokens(r.value).forEach((t) => {
      if (seen.has(t.key) || ownNames.has(t.key) || PLACE_WORDS.has(t.key) || !nameOwners.has(t.key)) return;
      seen.add(t.key);
      report("warn", "answer_text.csv", "incidents", "a name in an incident is in no other answer of this filing, and is a name in another filing", r._line, where + "\"" + t.shown + "\"");
    });
    const p = placesIn(r.value);
    [...new Set(p.cities)].forEach((c) => {
      if (ownCities.has(c) || (cityCounties.get(c) || new Set()).has(countyOfFiling.get(id))) return;
      report("warn", "answer_text.csv", "incidents", "a city in an incident is in no other answer of this filing, and its addresses are in other counties", r._line, where + c);
    });
    [...new Set(p.counties)].forEach((c) => {
      if (ownCounties.has(c)) return;
      report("warn", "answer_text.csv", "incidents", "another county is named in an incident and nowhere else in this filing", r._line, where + c + " county (filed in " + (countyOfFiling.get(id) || "no county") + ")");
    });
  });
}

/* ---------------------------------------------------------------- copies: every name accounted for */

/* copies.json (written by tools/make_synthetic_v3.js) names each generated copy's source filing and the words the
   copy step can write. In a copy, every capitalised word must be accounted for:
     name fields and "who was there"   a name from the generator's pools, or a word it keeps (Jr, Neighbor ...)
     every other answer                one of those names, a place or word the generator writes, or a word of
                                       the source filing that is not a name (street names, shops, "Walmart")
   A word still matching a name in the source filing was left behind; anything else, "Omarán", was garbled.
   Initials and other all-capital words are not checked. Compared without accents or case. */
const COPY_NAME_FIELDS = new Set([...NAME_FIELDS, "phones.holder", "animals.name", "inc.present"]);
const capWords = (s) => (s.match(/\p{Lu}[\p{L}\p{M}'’-]*[\p{L}\p{M}]/gu) || []).map((t) => t.replace(/['’]s$/, ""))
  .filter((t) => t.length >= 2 && t !== t.toUpperCase()).map((t) => ({ shown: t, key: fold(t) }));
const manifestFile = path.join(DIR, "copies.json");
if (fs.existsSync(manifestFile)) {
  const man = JSON.parse(fs.readFileSync(manifestFile, "utf8"));
  const V = (k) => new Set(((man.vocabulary || {})[k] || []).map(fold));
  const vNames = V("names"), vSafe = new Set([...V("places"), ...V("words"), ...V("kept")]);
  for (const [copy, src] of Object.entries(man.copies || {})) {
    const C = byFiling.get(copy), S = byFiling.get(src);
    if (!C || !S) { report("error", "copies.json", "copies", "a copy or its source filing has no answers", null, copy + " from " + src); continue; }
    const keysOf = (texts) => new Set(texts.flatMap((t) => capWords(t.r.value).map((x) => x.key)));
    const sName = keysOf(S.texts.filter((t) => COPY_NAME_FIELDS.has(t.q.id)));
    const sOther = new Set([...keysOf(S.texts)].filter((k) => !sName.has(k)));
    const own = keysOf(C.texts.filter((t) => COPY_NAME_FIELDS.has(t.q.id)));
    C.texts.forEach(({ r, q, file }) => {
      const nameField = COPY_NAME_FIELDS.has(q.id);
      const where = "copy " + copy + ", " + q.id + (r.record_no && r.record_no !== "0" ? " #" + r.record_no : "") + ": ";
      const seen = new Set();
      capWords(r.value).forEach(({ shown, key }) => {
        if (seen.has(key) || vSafe.has(key)) return;
        seen.add(key);
        if (nameField ? vNames.has(key) && !sName.has(key) : own.has(key) || sOther.has(key)) return;
        if (sName.has(key)) report("error", file, "copies", "a name in a copy is left over from its source filing", r._line, where + "\"" + shown + "\"");
        else if (!nameField && vNames.has(key)) report("error", file, "copies", "a name in a copy's answer is not one of the copy's own names", r._line, where + "\"" + shown + "\"");
        else report("error", file, "copies", "a word in a copy is not from its own names, its source filing or the generator's lists (garbled?)", r._line, where + "\"" + shown + "\"");
      });
    });
  }
}

/* ---------------------------------------------------------------- report */

const order = ["columns", "types", "allowed", "keys", "codebook", "confidential", "records", "copies", "branches", "leaks", "incidents"];
const all = [...findings.values()].sort((x, y) => (x.level === y.level ? 0 : x.level === "error" ? -1 : 1) || order.indexOf(x.check) - order.indexOf(y.check) || (x.file < y.file ? -1 : 1));
const span = (ls) => { const u = [...new Set(ls)].sort((p, q) => p - q); return u.length > 8 ? u.slice(0, 8).join(", ") + " ... (" + u.length + " rows)" : u.join(", "); };
console.log("Checked " + files.join(", ") + " in " + path.relative(ROOT, DIR) + " against db/schema.sql and db/codebook.csv\n");
all.forEach((f) => {
  console.log((f.level === "error" ? "ERROR " : "warn  ") + f.file + " [" + f.check + "] " + f.message + (f.lines.length > 1 ? "  x" + f.lines.length : ""));
  if (f.lines.length) console.log("        lines " + span(f.lines));
  f.examples.forEach((e) => console.log("        e.g. " + e));
});
const errors = all.filter((f) => f.level === "error").length, warns = all.length - errors;
console.log("\n" + (errors ? errors + " kind(s) of error" : "no errors") + ", " + warns + " kind(s) of warning");
process.exit(errors ? 1 : 0);
