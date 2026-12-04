/* Builds data/synthetic_v3/ from hand-written sample filings so they load into db/schema.sql.

   Run from the repo root:
     node tools/make_synthetic_v3.js                     (the source filings, plus 4 abandoned sessions)
     node tools/make_synthetic_v3.js --count 60          (plus 60 more filings varied from the sources)
     node tools/make_synthetic_v3.js --src DIR [DIR ...] (source folders; default data/synthetic_filings_mahaveer
                                                          data/synthetic_filings_daymian data/synthetic_filings_daymian_v4)
     node tools/make_synthetic_v3.js --abandoned N       (petitions started and not sent; default 4)
     node tools/make_synthetic_v3.js --out DIR           (default data/synthetic_v3)
   Then: node tools/validate_synthetic.js data/synthetic_v3   and   node tools/load_synthetic.js

   Source folders are only read. Each holds filings.csv (filing_id, created_at, submitted_at, status),
   answer_choices.csv (filing_id, question_id, row_index, option_id), answer_text.csv and
   confidential_text.csv (filing_id, question_id, row_index, value). Ids may be anything; an id used in
   two folders is kept apart by prefixing the folder name. Also accepted: started_at for created_at,
   record_no for row_index, an optional route column in filings.csv (guided or pdf_upload; a filled one is
   kept, e.g. so a planted fault gets page rows), and an optional confidential_choices.csv (same columns as answer_choices.csv),
   whose rows join answer_choices. A timestamp with no zone is read as UTC. Other files in a source
   folder (scenarios_key.csv) are not read. The CSVs in a source folder are its source of truth: edit them
   directly (see CHANGELOG.md on data/synthetic_filings_daymian_v4).

   Deterministic: the same sources and flags give the same files (uuids are name-based, randomness seeded).
     filings          uuid ids (a source id that is already a uuid is kept); filing numbers like 49D02-2611-PO-004201, numbered in submission order
                      (county code 00 where the county was left blank; county is then empty);
                      about 15% pdf_upload; about 10% returned (a filing the petition's own checks would
                      block, e.g. unsigned, is 4x as likely to be picked) and 15% reviewing, never in the
                      last day before the newest filing; the rest queued
     answers          row_index -> record_no, no question_id in answer_choices, rage dropped where rdob is
                      given, empty values dropped. Confidential choices go in confidential_choices.csv; typed
                      leaks of confidential addresses and phones are kept: they are test cases.
     form_quality     one row per filing per page the petition would show (guided route only), with
                      failed_check from the petition's own reqs() and word_count from the typed text
     copies           --count and --abandoned make copies of the source filings with another county (and its
                      cities, ZIP codes, area code), names that fit each person's recorded race and sex,
                      shifted dates, a changed relief choice and reworded incident narratives. A value that
                      repeats inside a filing changes the same way everywhere, so the leaks survive. Names are
                      matched whole with accents ("María") and without ("Maria"), and before 's; places in any
                      case ("muncie"), written as the county table spells them.
     copies.json      not a table: each copy's source filing and the words the copy step can write, read by
                      tools/validate_synthetic.js to check every name in every copy
     abandoned        each abandoned copy stops on one page (more often a hard one: incidents, relief, the
                      respondent's details, the public address); its answers are not kept */
"use strict";
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const ROOT = path.join(__dirname, "..");

/* The petition now asks a name as first, middle and last, an address as street, unit, city, state and
   ZIP, and a height as feet and inches. Source files written before that keep one box each (pname,
   phome, rheight ...); each such answer is split into the new boxes here, as it is read, so the rest of
   this script and its output use only the new ones. Done the way db/samples/ was converted: the part
   holding the house number (or a PO box) is the street, any other part before the city (an apartment,
   a suite, "c/o ...") is the unit, and a description with no city ("my house") stays whole in the street. */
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
const argOne = (name) => { const v = argList(name); return v && v.length ? v[0] : null; };
const SRCS = (argList("--src") || ["data/synthetic_filings_mahaveer", "data/synthetic_filings_daymian", "data/synthetic_filings_daymian_v4"]).map((d) => path.resolve(ROOT, d));
const COUNT = Number(argOne("--count") || 0), ABANDONED = Number(argOne("--abandoned") ?? 4);
for (const [k, v] of [["--count", COUNT], ["--abandoned", ABANDONED]]) if (!Number.isInteger(v) || v < 0) { console.log(k + " needs a whole number"); process.exit(1); }
const OUT = argOne("--out") ? path.resolve(argOne("--out")) : path.join(ROOT, "data/synthetic_v3");
if (SRCS.some((d) => path.resolve(d) === path.resolve(OUT))) { console.log("--out must not be a source folder"); process.exit(1); }

/* ---------------------------------------------------------------- helpers */
function parseCsv(text) {
  const rows = []; let row = [], f = "", q = false;
  text = text.replace(/^﻿/, "");
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"' && text[i + 1] === '"') { f += '"'; i++; } else if (c === '"') q = false; else f += c; continue; }
    if (c === '"') q = true; else if (c === ",") { row.push(f); f = ""; } else if (c === "\r") {} else if (c === "\n") { row.push(f); rows.push(row); row = []; f = ""; } else f += c;
  }
  if (f !== "" || row.length) { row.push(f); rows.push(row); }
  const h = rows.shift();
  return rows.filter((r) => r.some((v) => v !== "")).map((r) => Object.fromEntries(h.map((k, j) => [k, r[j] ?? ""])));
}
const cell = (v) => { v = v == null ? "" : String(v); return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
function write(file, cols, rows) {
  fs.writeFileSync(path.join(OUT, file), cols.join(",") + "\n" + rows.map((r) => cols.map((c) => cell(r[c])).join(",")).join("\n") + "\n");
  console.log("  " + file + ": " + rows.length + " rows");
}
/* Name-based (version 5 style) uuid. */
function uuid(name) {
  const h = crypto.createHash("sha1").update("ai-for-impact/synthetic_v3/" + name).digest();
  h[6] = (h[6] & 0x0f) | 0x50; h[8] = (h[8] & 0x3f) | 0x80;
  const x = h.subarray(0, 16).toString("hex");
  return x.slice(0, 8) + "-" + x.slice(8, 12) + "-" + x.slice(12, 16) + "-" + x.slice(16, 20) + "-" + x.slice(20, 32);
}
function rng(seed) { /* FNV-1a into mulberry32 */
  let s = 2166136261; for (const ch of seed) { s ^= ch.charCodeAt(0); s = Math.imul(s, 16777619); }
  return () => { s |= 0; s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const between = (r, lo, hi) => lo + Math.floor(r() * (hi - lo + 1));
const pickFrom = (r, list) => list[Math.floor(r() * list.length)];
const words = (s) => (s || "").trim().split(/\s+/).filter(Boolean).length;
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
/* n items without replacement, each item's chance in proportion to weight(item); seeded by item key. */
const weightedPick = (items, n, weight, seed) => items
  .map((it) => ({ it, k: Math.pow(rng(seed + ":" + it.key)(), 1 / weight(it)) }))
  .sort((a, b) => b.k - a.k).slice(0, n).map((x) => x.it);

/* ---------------------------------------------------------------- the petition and the codebook */
global.window = global;
require(path.join(ROOT, "src/petition-data.js"));
const P = Object.values(global).find((v) => v && v.STEPS && v.SECTIONS);
const pageOf = {}, stepIndex = {};
P.STEPS.forEach((s, i) => {
  stepIndex[s.id] = i;
  const f = s.field || {};
  if (["text", "textarea", "choice", "multi", "tiers"].includes(f.type)) pageOf[s.id] = s;
  else if (f.type === "group") f.items.forEach((it) => { pageOf[it.id] = s; });
  else if (f.type === "records") f.items.forEach((it) => { pageOf[(f.bareIds ? "" : s.id + ".") + it.id] = s; });
  else if (f.type === "incidents") ["date", "place", "what", "present"].forEach((k) => { pageOf["inc." + k] = s; });
});
const book = parseCsv(fs.readFileSync(path.join(ROOT, "db/codebook.csv"), "utf8"));
const Q = {}, OPT = {}, OPT_ID = {};
book.forEach((r) => {
  Q[r.question_id] = Q[r.question_id] || { id: r.question_id, type: r.answer_type, free: r.free_text === "true", confidential: r.confidential === "true" };
  if (r.option_id) { OPT[r.option_id] = { q: r.question_id, code: r.option_code }; OPT_ID[r.question_id + ":" + r.option_code] = r.option_id; }
});
/* Step ids in catalog.sql, so every step_id written is one the database has. */
const catalogSteps = new Set([...fs.readFileSync(path.join(ROOT, "db/catalog.sql"), "utf8")
  .split("insert into steps")[1].split(";")[0].matchAll(/^\s*\('([^']+)'/gm)].map((m) => m[1]));

/* ---------------------------------------------------------------- sources (read only) */
const filings = [], choices = [], texts = [], conf = [];
const seenIds = new Set(), keysBySource = {};
for (const dir of SRCS) {
  const name = path.basename(dir);
  const read = (f) => { const p = path.join(dir, f); if (!fs.existsSync(p)) throw new Error("missing " + path.relative(ROOT, p)); return parseCsv(fs.readFileSync(p, "utf8")); };
  /* A timestamp with no zone is read as UTC, so the output does not depend on this machine's zone. */
  const utc = (t) => (t && !/(Z|[+-]\d{2}:?\d{2})$/.test(t) ? t + "Z" : t);
  const fl = read("filings.csv").map((f) => Object.assign({}, f, { created_at: utc(f.created_at || f.started_at), submitted_at: utc(f.submitted_at) }));
  const clash = fl.some((f) => seenIds.has(f.filing_id));
  const key = (id) => (clash ? name + "/" + id : id);
  fl.forEach((f) => { seenIds.add(f.filing_id); filings.push(Object.assign({}, f, { filing_id: key(f.filing_id) })); });
  keysBySource[name] = fl.map((f) => key(f.filing_id));
  const known = new Set(fl.map((f) => f.filing_id));
  for (const [file, into, optional] of [["answer_choices.csv", choices], ["confidential_choices.csv", choices, true], ["answer_text.csv", texts], ["confidential_text.csv", conf]]) {
    if (optional && !fs.existsSync(path.join(dir, file))) continue;
    read(file).forEach((r) => {
      if (!known.has(r.filing_id)) throw new Error(name + "/" + file + ": filing_id " + r.filing_id + " is not in its filings.csv");
      const rec = r.row_index !== undefined ? r.row_index : r.record_no;
      if (rec === undefined) throw new Error(name + "/" + file + ": no row_index or record_no column");
      splitOld(Object.assign({}, r, { filing_id: key(r.filing_id), row_index: rec })).forEach((x) => into.push(x));
    });
  }
}
const SOURCE_KEYS = new Set(filings.map((f) => f.filing_id));
const NOT_FILINGS = new Set(filings.filter((f) => ["in_progress", "abandoned"].includes(f.status)).map((f) => f.filing_id));
const copySource = new Map();                               /* copy key -> the source filing it was made from */
const templates = filings.filter((f) => !NOT_FILINGS.has(f.filing_id)).sort((a, b) => Date.parse(a.submitted_at) - Date.parse(b.submitted_at) || (a.filing_id < b.filing_id ? -1 : 1));
if (!templates.length) throw new Error("no submitted filings in " + SRCS.join(", "));

/* ---------------------------------------------------------------- counties */
/* Indiana county numbers (the first two digits of a cause number), a main and a second city, the
   first three ZIP digits and the area code. */
const COUNTIES = {
  Adams: [1, "Decatur", "Berne", "467", "260"], Allen: [2, "Fort Wayne", "New Haven", "468", "260"],
  Bartholomew: [3, "Columbus", "Hope", "472", "812"], Cass: [9, "Logansport", "Royal Center", "469", "574"],
  Clark: [10, "Jeffersonville", "Clarksville", "471", "812"], Clinton: [12, "Frankfort", "Rossville", "460", "765"],
  Delaware: [18, "Muncie", "Yorktown", "473", "765"], Dubois: [19, "Jasper", "Huntingburg", "475", "812"],
  Elkhart: [20, "Elkhart", "Goshen", "465", "574"], Floyd: [22, "New Albany", "Georgetown", "471", "812"],
  Grant: [27, "Marion", "Gas City", "469", "765"], Hamilton: [29, "Carmel", "Fishers", "460", "317"],
  Hancock: [30, "Greenfield", "McCordsville", "461", "317"], Hendricks: [32, "Plainfield", "Avon", "461", "317"],
  Howard: [34, "Kokomo", "Russiaville", "469", "765"], Johnson: [41, "Greenwood", "Franklin", "461", "317"],
  Kosciusko: [43, "Warsaw", "Winona Lake", "465", "574"], Lake: [45, "Merrillville", "Crown Point", "464", "219"],
  LaPorte: [46, "Michigan City", "La Porte", "463", "219"], Madison: [48, "Anderson", "Elwood", "460", "765"],
  Marion: [49, "Indianapolis", "Beech Grove", "462", "317"], Monroe: [53, "Bloomington", "Ellettsville", "474", "812"],
  Morgan: [55, "Martinsville", "Mooresville", "461", "765"], Noble: [57, "Kendallville", "Ligonier", "467", "260"],
  Porter: [64, "Valparaiso", "Portage", "463", "219"], "St. Joseph": [71, "South Bend", "Mishawaka", "466", "574"],
  Tippecanoe: [79, "Lafayette", "West Lafayette", "479", "765"], Vanderburgh: [82, "Evansville", "Darmstadt", "477", "812"],
  Vigo: [84, "Terre Haute", "West Terre Haute", "478", "812"], Wayne: [89, "Richmond", "Cambridge City", "473", "765"]
};
const COUNTY_NO = Object.fromEntries(Object.entries(COUNTIES).map(([k, v]) => [k, v[0]]));
/* Places the sources name beyond a county's two cities, and what each becomes in a copy. */
const EXTRA_PLACES = {
  Tippecanoe: [["Purdue University", (c) => "Ivy Tech " + c[0]], ["Purdue", (c) => c[0]]],
  Porter: [["Valparaiso University", (c) => "Ivy Tech " + c[0]]],
  Elkhart: [["Bristol", (c) => c[1]]]
};

/* ---------------------------------------------------------------- names, by recorded race and sex */
const POOLS = {
  white: {
    f: ["Heather", "Lauren", "Megan", "Emily", "Sarah", "Rebecca", "Kristen", "Amanda", "Hannah", "Claire", "Erin", "Allison", "Brooke", "Jennifer", "Molly", "Katie"],
    m: ["Bradley", "Cody", "Kyle", "Matthew", "Ryan", "Travis", "Dustin", "Garrett", "Brett", "Ethan", "Logan", "Nathan", "Derek", "Shawn", "Wyatt", "Connor"],
    s: ["Abbott", "Fletcher", "Hargrove", "Kaminski", "Lindqvist", "Pemberton", "Rasmussen", "Thornton", "Underwood", "Whitaker", "Zielinski", "Yoder", "Novak", "Schneider", "Stroud", "Galloway", "Ellison", "Prescott", "Bishop", "Donovan"]
  },
  black: {
    f: ["Imani", "Keisha", "Aaliyah", "Tasha", "Monique", "Ebony", "Jasmine", "Nia", "Tamika", "Destiny", "Kiara", "Latoya", "Shanice", "Ayanna"],
    m: ["Jamal", "Terrell", "Darnell", "Malik", "Andre", "DeShawn", "Marcus", "Tyrone", "Jalen", "Darius", "Lamar", "Isaiah", "Khalil", "Reggie"],
    s: ["Jackson", "Robinson", "Coleman", "Banks", "Freeman", "Gaines", "Mosley", "Booker", "Dawson", "Hayes", "Bryant", "Pryor", "Toussaint", "Okafor"]
  },
  hispanic: {
    f: ["Guadalupe", "Ximena", "Valeria", "Camila", "Rosa", "Yesenia", "Lucia", "Mariana", "Daniela", "Paola", "Alejandra", "Gabriela", "Marisol", "Itzel"],
    m: ["Javier", "Carlos", "Luis", "Mateo", "Diego", "Alejandro", "Miguel", "Jorge", "Rafael", "Eduardo", "Andres", "Hector", "Ramon", "Emilio"],
    s: ["Ramirez", "Gutierrez", "Castillo", "Mendoza", "Vasquez", "Sandoval", "Herrera", "Ibarra", "Quintero", "Espinoza", "Zamora", "Flores", "Rios", "Navarro"]
  },
  asian: {
    f: ["Priya", "Anjali", "Mei", "Lan", "Hana", "Aiko", "Sunita", "Linh", "Kavya", "Yuna", "Mai", "Shreya", "Eun-ji", "Thao"],
    m: ["Arjun", "Rahul", "Wei", "Kenji", "Minh", "Hiroshi", "Sanjay", "Jin", "Vikram", "Tuan", "Hyun", "Dev", "Rohit", "Bao"],
    s: ["Patel", "Nguyen", "Kim", "Chen", "Shah", "Tanaka", "Park", "Singh", "Tran", "Wong", "Iyer", "Le", "Yamamoto", "Reddy"]
  },
  mideast: {
    f: ["Layla", "Yasmin", "Nour", "Fatima", "Rania", "Leila", "Amira", "Dina", "Samira", "Huda"],
    m: ["Omar", "Karim", "Tariq", "Yusuf", "Sami", "Rami", "Khalid", "Faris", "Ziad", "Nabil"],
    s: ["Haddad", "Khoury", "Nasser", "Saleh", "Mansour", "Farah", "Aziz", "Hamdan", "Rahman", "Qasim"]
  }
};
const raceKey = (v) => {
  v = (v || "").toLowerCase();
  if (/hispanic|latin/.test(v)) return "hispanic";
  if (/black|african/.test(v)) return "black";
  if (/middle eastern|arab/.test(v)) return "mideast";
  if (/asian/.test(v)) return "asian";
  if (/white|caucasian/.test(v)) return "white";
  return null;                                              /* multiracial, other, not given: any pool */
};
const poolOf = (race, part) => (race ? POOLS[race][part] : Object.values(POOLS).flatMap((p) => p[part]));
const firstPool = (race, sex) => (sex === "female" ? poolOf(race, "f") : sex === "male" ? poolOf(race, "m") : poolOf(race, "f").concat(poolOf(race, "m")));
const PETS = ["Biscuit", "Pepper", "Rocky", "Luna", "Bear", "Daisy", "Ziggy", "Scout", "Mocha", "Bandit"];
/* Capitalised words in "who was there" that are not names. */
const NOT_NAMES = new Set(["A", "I", "N", "No", "None", "Nobody", "My", "Her", "His", "The", "Jr", "Sr", "PM", "AM", "Police", "Officer", "Officers",
  "Coworker", "Classmate", "Building", "Security", "Store", "Home", "Neighbor", "Roommate", "Friend", "Friends", "Manager", "Mechanic", "Guard",
  "Witnesses", "Son", "Daughter", "Mom", "Dad", "Sister", "Brother", "Aunt", "Uncle", "Community", "Hospital", "University", "College", "County",
  "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December",
  "Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep", "Sept", "Oct", "Nov", "Dec",
  "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
  "Our", "Other", "Coworkers", "Minor", "Apt", "Kroger", "Petitioner", "Mi", "Mis", "Nadie"]);
/* Unicode-aware, so "María" and "Héctor" are one token each, not "Mar" and nothing. */
const NAME_TOKEN = /\p{Lu}[\p{L}\p{M}'’-]+/gu;
/* Not part of a name on either side; a following 's or ’s (possessive) still counts as the name's end. */
const NAME_BEFORE = "(?<![\\p{L}\\p{M}\\p{N}'’-])", NAME_AFTER = "(?=['’]s(?![\\p{L}\\p{M}])|(?![\\p{L}\\p{M}\\p{N}'’-]))";
/* Without accents, for e-mail addresses ("maria.gomez@...") and comparisons. */
const fold = (s) => s.normalize("NFD").replace(/\p{M}/gu, "");
/* Places that are also ordinary words: matched only when capitalised ("I hope" is not Hope, Indiana). */
const PLACE_ALSO_A_WORD = new Set(["hope", "fishers", "portage", "franklin"]);

/* ---------------------------------------------------------------- dates */
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const ABBR = { Jan: 1, Feb: 2, Mar: 3, Apr: 4, Jun: 6, Jul: 7, Aug: 8, Sep: 9, Sept: 9, Oct: 10, Nov: 11, Dec: 12 };
const ABBR_OUT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DATE_RE = new RegExp(
  "\\b(\\d{4})-(\\d{2})-(\\d{2})\\b" +                                     /* 2026-11-16 */
  "|\\bto (\\d{2})-(\\d{2})\\b" +                                          /* ... to 11-24 */
  "|\\b(\\d{1,2})\\/(\\d{1,2})(?:\\/(\\d{4}|\\d{2}))?\\b(?!\\/)" +           /* 11/15/26, 11/10 */
  "|\\b(" + MONTHS.join("|") + ")\\b(?: (\\d{1,2})(st|nd|rd|th)?\\b)?" +   /* November 14th, early November (not "Maya") */
  "|\\b(" + Object.keys(ABBR).join("|") + ")\\.? (\\d{1,2})\\b", "g");     /* Nov 3 */
/* Moves every date in a text by `days` (and `years`); a date with no year is taken to be in `year`. */
function shiftDates(text, days, years, year) {
  const mv = (y, m, d) => { const t = new Date(Date.UTC(y + years, m - 1, d)); t.setUTCDate(t.getUTCDate() + days); return t; };
  const p2 = (n) => String(n).padStart(2, "0");
  return text.replace(DATE_RE, (all, iy, im, id, ty, td, sm, sd, sy, mon, md, suf, ab, abd) => {
    if (iy) { const t = mv(+iy, +im, +id); return t.getUTCFullYear() + "-" + p2(t.getUTCMonth() + 1) + "-" + p2(t.getUTCDate()); }
    if (ty) { const t = mv(year, +ty, +td); return "to " + p2(t.getUTCMonth() + 1) + "-" + p2(t.getUTCDate()); }
    if (sm) {
      if (+sm < 1 || +sm > 12 || +sd < 1 || +sd > 31) return all;
      const y = sy ? (sy.length === 2 ? 2000 + +sy : +sy) : year, t = mv(y, +sm, +sd);
      return (t.getUTCMonth() + 1) + "/" + t.getUTCDate() + (sy ? "/" + (sy.length === 2 ? String(t.getUTCFullYear()).slice(2) : t.getUTCFullYear()) : "");
    }
    if (ab) { const t = mv(year, ABBR[ab], +abd); return ABBR_OUT[t.getUTCMonth()] + all.slice(ab.length).replace(/\d+$/, "") + t.getUTCDate(); }
    const m = MONTHS.indexOf(mon) + 1;
    if (md) { const t = mv(year, m, +md); return MONTHS[t.getUTCMonth()] + " " + t.getUTCDate() + (suf || ""); }
    return MONTHS[mv(year, m, 15).getUTCMonth()];
  });
}

/* ---------------------------------------------------------------- narratives */
const SWAPS = {
  "came to": "showed up at", "showed up": "came over", "yelled": "screamed", "screamed": "yelled", "pushed": "shoved",
  "shoved": "pushed", "grabbed": "seized", "scared": "frightened", "afraid": "scared", "he said": "he told me",
  "she said": "she told me", "called 911": "dialed 911", "called the police": "called police", "texted me": "messaged me",
  "threw": "hurled", "hit me": "struck me", "punched": "hit", "followed me": "was following me", "the next day": "the following day",
  "after that": "afterwards", "every day": "daily", "kids": "children", "my car": "my vehicle", "a few": "several",
  "outside my": "outside of my", "started": "began", "told me": "said to me", "I think": "I believe"
};
const OPENINGS = ["This is what happened. ", "I will try to explain. ", "To the best of my memory, ", "I am writing this down the way I remember it. "];
const CLOSINGS = [" I was shaking for hours after.", " I did not feel safe in my own home.", " I have not slept well since.", " I am scared it will happen again.", " I still think about it every night."];
function reword(text, r, swaps) {
  const keys = Object.keys(swaps).sort((a, b) => b.length - a.length);
  let t = keys.length ? text.replace(new RegExp("\\b(" + keys.map(esc).join("|") + ")\\b", "gi"), (m) => {
    const to = swaps[m.toLowerCase()];
    return to && m[0] !== m[0].toLowerCase() ? to[0].toUpperCase() + to.slice(1) : to || m;
  }) : text;
  const sentences = t.split(/(?<=[.!?])\s+/);
  if (sentences.length >= 4 && r() < 0.3) { sentences.splice(between(r, 1, sentences.length - 2), 1); t = sentences.join(" "); }
  if (r() < 0.3) t = pickFrom(r, OPENINGS) + (/^I\b/.test(t) ? t : t[0].toLowerCase() + t.slice(1));
  if (r() < 0.4) t = t.replace(/\s*$/, (/[.!?]$/.test(t.trim()) ? "" : ".") + pickFrom(r, CLOSINGS));
  return t;
}

/* ---------------------------------------------------------------- copies of the source filings */
const SAFE_RELIEF = ["noviolence", "notrack", "nocontact", "attorney", "firearmsBan", "maintenance"]; /* no follow-up page */
const DAY = 86400000;
/* The boxes that hold a person's name (first, middle and last are separate answers). */
const NAME_FIELDS = ["pfirst", "pmiddle", "plast", "rfirst", "rmiddle", "rlast", "hhPeople.first", "hhPeople.middle", "hhPeople.last",
  "npPeople.first", "npPeople.middle", "npPeople.last", "affiants.first", "affiants.last", "phones.holder"];
function makeCopy(vid, seed, tpl) {
  const src = tpl.filing_id, r = rng(seed);
  copySource.set(vid, src);
  const tch = choices.filter((x) => x.filing_id === src), ttx = texts.filter((x) => x.filing_id === src), tcf = conf.filter((x) => x.filing_id === src);
  const all = ttx.concat(tcf);
  const val = (q, rec) => (all.find((x) => x.question_id === q && (rec == null || x.row_index === String(rec))) || {}).value || "";
  const sexOf = (q, rec) => { const c = tch.find((x) => OPT[x.option_id].q === q && x.row_index === String(rec)); return c ? OPT[c.option_id].code : null; };

  /* when: a day from 1 September to 1 December 2026, the source's time of day give or take 90 minutes */
  const tSub = Date.parse(tpl.submitted_at), tDur = tSub - Date.parse(tpl.created_at);
  const day0 = Date.UTC(2026, 8, 1), dayN = Date.UTC(2026, 11, 1);
  const newDay = day0 + between(r, 0, (dayN - day0) / DAY) * DAY;
  const tod = Math.min(Math.max(tSub % DAY + between(r, -90, 90) * 60000, 7 * 3600000), 23 * 3600000);
  const sub = newDay + tod, dur = Math.round(tDur * (0.8 + r() * 0.45) / 60000) * 60000;
  const days = Math.round((newDay - (tSub - tSub % DAY)) / DAY);
  const srcYear = new Date(tSub).getUTCFullYear();
  const iso = (t) => new Date(t).toISOString().replace(".000Z", "Z");
  const age = (dob) => { const d = new Date(dob + "T00:00:00Z"), s = new Date(sub); return s.getUTCFullYear() - d.getUTCFullYear() - (s.getUTCMonth() * 100 + s.getUTCDate() < d.getUTCMonth() * 100 + d.getUTCDate() ? 1 : 0); };
  const adultYears = (q) => { const dob = val(q); if (!/^\d{4}-\d{2}-\d{2}$/.test(dob)) return 0; for (let k = 0; k < 20; k++) { const y = between(r, -6, 4); if (age(shiftDates(dob, days, y, srcYear)) >= 18) return y; } return 0; };
  const pYears = adultYears("pdob"), rYears = adultYears("rdob");

  /* where */
  const fromCounty = val("county");
  if (!COUNTIES[fromCounty]) throw new Error("filing " + src + ": no county table entry for \"" + fromCounty + "\"");
  const toCounty = pickFrom(r, Object.keys(COUNTIES).filter((c) => c !== fromCounty));
  const [toNo, c0, c1, zip3, area] = COUNTIES[toCounty], [fromNo, f0, f1] = COUNTIES[fromCounty];
  const places = [[f0, c0], [f1, c1], [fromCounty + " County", toCounty + " County"]]
    .concat((EXTRA_PLACES[fromCounty] || []).map(([from, to]) => [from, to([c0, c1])]));

  /* who: name tokens from the name fields and from "who was there", each given a name from the pool
     for that person's recorded race and sex. A word that ends any full name is a family name everywhere. */
  const used = new Set(all.flatMap((x) => (x.value.match(NAME_TOKEN) || []).map((n) => fold(n).toLowerCase())));
  const nameMap = new Map(), surnameRace = new Map();
  /* Compared without accents or case, so "Hector" is never picked to replace a source's "Héctor". */
  const usedKey = (n) => fold(n).toLowerCase();
  const fresh = (pool) => { const free = pool.filter((n) => !used.has(usedKey(n))); const n = pickFrom(r, free.length ? free : pool); used.add(usedKey(n)); return n; };
  const tokensOf = (value) => (value.match(NAME_TOKEN) || []).map((t) => t.replace(/['’]s$/, "").replace(/['’-]+$/, ""))
    .filter((t) => !NOT_NAMES.has(t) && t.length > 1 && t !== t.toUpperCase());
  /* A person's whole name, put back together from its boxes: "pfirst pmiddle plast", or one row of a list. */
  const whole = (b, rec) => ["first", "middle", "last"].map((k) => val(b + k, rec)).filter(Boolean).join(" ");
  const rowsOf = (b) => [...new Set(all.filter((x) => x.question_id.startsWith(b) && /\.(first|middle|last)$/.test(x.question_id)).map((x) => x.row_index))];
  const wholeNames = [whole("p"), whole("r")].concat(["hhPeople.", "npPeople.", "affiants."].flatMap((b) => rowsOf(b).map((k) => whole(b, k))),
    all.filter((x) => x.question_id === "phones.holder").map((x) => x.value.replace(/\(.*\)/, "")));
  const familyNames = new Set(wholeNames.map((v) => tokensOf(v)).filter((t) => t.length > 1).map((t) => t[t.length - 1]));
  const petRace = raceKey(val("prace"));
  const addName = (value, sex, race) => {
    const toks = tokensOf(value);
    toks.forEach((t, k) => {
      if (nameMap.has(t)) return;
      const family = familyNames.has(t) || (k === toks.length - 1 && toks.length > 1);
      if (family) { if (!surnameRace.has(t)) surnameRace.set(t, race); nameMap.set(t, fresh(poolOf(surnameRace.get(t), "s"))); }
      else nameMap.set(t, fresh(firstPool(race, sex)));
    });
  };
  addName(whole("p"), sexOf("psex", 0), petRace);
  addName(whole("r"), sexOf("rsex", 0), raceKey(val("rrace")));
  rowsOf("hhPeople.").forEach((k) => addName(whole("hhPeople.", k), sexOf("hhPeople.sex", k), raceKey(val("hhPeople.race", k)) || petRace));
  rowsOf("npPeople.").forEach((k) => addName(whole("npPeople.", k), sexOf("npPeople.sex", k), raceKey(val("npPeople.race", k))));
  rowsOf("affiants.").forEach((k) => addName(whole("affiants.", k), null, null));
  all.filter((x) => x.question_id === "phones.holder").forEach((x) => addName(x.value.replace(/\(.*\)/, ""), null, null));
  /* "Who was there" lists several people: one name per piece between commas, semicolons, "and" and "y". */
  all.filter((x) => x.question_id === "inc.present").forEach((x) => x.value.replace(/\([^)]*\)/g, "").split(/[,;.]|\band\b|\by\b/).forEach((p) => addName(p, null, null)));
  all.filter((x) => x.question_id === "animals.name").forEach((x) => { if (!nameMap.has(x.value)) nameMap.set(x.value, fresh(PETS)); });
  places.flatMap(([f]) => f.split(" ")).forEach((w) => nameMap.delete(w));
  /* The same name typed without its accents ("Lucia Chavez" under "Lucía Chávez") changes the same way. */
  [...nameMap].forEach(([from, to]) => { const bare = fold(from); if (bare !== from && !nameMap.has(bare)) nameMap.set(bare, to); });

  /* numbers that identify: house numbers, phone suffixes, SSNs, each changed the same way everywhere in the filing */
  const numMap = new Map(), once = (k, make) => { if (!numMap.has(k)) numMap.set(k, make()); return numMap.get(k); };
  const swaps = Object.fromEntries(Object.entries(SWAPS).filter(() => r() < 0.5));

  const transform = (q, v) => {
    if (q === "county") return toCounty;
    let t = shiftDates(v, days, q === "pdob" ? pYears : q === "rdob" ? rYears : 0, srcYear);
    /* places and names through placeholders, so a new value is never replaced again */
    const hold = [];
    const put = (s) => { hold.push(s); return "\u0000" + (hold.length - 1) + "\u0000"; };
    /* Places in any case ("muncie" too); the replacement is written as the table spells it. */
    places.slice().sort((a, b) => b[0].length - a[0].length).forEach(([from, to]) => {
      t = t.replace(new RegExp("(?<![\\p{L}\\p{N}])" + esc(from) + "(?![\\p{L}\\p{N}])", "giu"), (m) => (m !== from && PLACE_ALSO_A_WORD.has(m) ? m : put(to)));
    });
    [...nameMap.keys()].sort((a, b) => b.length - a.length).forEach((from) => {
      t = t.replace(new RegExp(NAME_BEFORE + esc(from) + NAME_AFTER, "gu"), () => put(nameMap.get(from)));
      if (t.includes("@")) t = t.replace(new RegExp("(?<![a-z])" + esc(fold(from).toLowerCase()) + "(?![a-z])", "g"), () => put(fold(nameMap.get(from)).toLowerCase().replace(/[^a-z]/g, "")));
    });
    t = t.replace(/\u0000(\d+)\u0000/g, (m, k) => hold[+k]);
    t = t.replace(/\bIN (\d{3})(\d{2})\b/g, (m, a, b) => "IN " + zip3 + b);
    if (/Zip$/.test(q)) t = t.replace(/^(\d{3})(\d{2})$/, (m, a, b) => zip3 + b);
    t = t.replace(/\b\d{3}-555-(\d{4})\b/g, (m, last) => area + "-555-" + once("ph" + last, () => String(between(r, 100, 9999)).padStart(4, "0")));
    t = t.replace(/\b9\d\d-\d\d-\d{4}\b/g, (m) => once("ssn" + m, () => between(r, 900, 999) + "-" + String(between(r, 1, 99)).padStart(2, "0") + "-" + String(between(r, 1, 9999)).padStart(4, "0")));
    t = t.replace(/\b(\d{3,5})(?= [A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)? (?:St|Ave|Blvd|Rd|Dr|Ln|Ct|Way|Pl|Pkwy|Cir|Trl|Street|Avenue|Road|Drive|Lane|Court)\b)/g, (m) => once("hn" + m, () => String(between(r, 100, 9899))));
    /* cause numbers: the county moves, and the year-month moves with the dates (02D05-2611-CM-...) */
    t = t.replace(new RegExp("\\b" + String(fromNo).padStart(2, "0") + "([A-Z]\\d\\d)-(\\d\\d)(\\d\\d)-", "g"), (m, c, yy, mm) => {
      const d = new Date(Date.UTC(2000 + +yy, +mm - 1, 15)); d.setUTCDate(d.getUTCDate() + days);
      return String(toNo).padStart(2, "0") + c + "-" + String(d.getUTCFullYear()).slice(2) + String(d.getUTCMonth() + 1).padStart(2, "0") + "-";
    });
    if (q === "inc.what") t = reword(t, r, swaps);
    return t;
  };

  filings.push({ filing_id: vid, created_at: iso(sub - dur), submitted_at: iso(sub), status: "submitted" });
  /* relief: add or remove one or two choices that have no follow-up page */
  const had = new Set(tch.filter((x) => OPT[x.option_id].q === "relief").map((x) => OPT[x.option_id].code));
  const relief = new Set(had);
  for (let k = between(r, 1, 2); k > 0; k--) {
    const c = pickFrom(r, SAFE_RELIEF);
    if (relief.has(c)) { if (relief.size > 1) relief.delete(c); } else relief.add(c);
  }
  tch.filter((x) => OPT[x.option_id].q !== "relief" || relief.has(OPT[x.option_id].code)).forEach((x) => choices.push({ filing_id: vid, question_id: x.question_id, row_index: x.row_index, option_id: x.option_id }));
  if (had.size) [...relief].filter((c) => !had.has(c)).forEach((c) => choices.push({ filing_id: vid, question_id: "relief", row_index: "0", option_id: OPT_ID["relief:" + c] }));
  ttx.forEach((x) => texts.push({ filing_id: vid, question_id: x.question_id, row_index: x.row_index, value: transform(x.question_id, x.value) }));
  tcf.forEach((x) => conf.push({ filing_id: vid, question_id: x.question_id, row_index: x.row_index, value: transform(x.question_id, x.value) }));
  return r;
}
/* A copy moves to another county, so a source filing whose county was left blank is not copied. */
const withCounty = new Set(texts.filter((x) => x.question_id === "county" && x.value.trim()).map((x) => x.filing_id));
const copyable = templates.filter((t) => withCounty.has(t.filing_id));
if ((COUNT || ABANDONED) && !copyable.length) throw new Error("no source filing with a county to copy");
for (let i = 1; i <= COUNT; i++) makeCopy("x" + String(i).padStart(4, "0"), "variant:" + i, copyable[(i - 1) % copyable.length]);
/* Abandoned petitions: copies from the other end of the list, so they differ from the first copies. */
const STOP_WEIGHT = { inc: 5, relief: 3, rname: 2, raddr: 2, rdesc: 2, rcontact: 2, pubAddr: 2, phome: 2, hhPeople: 2, caseRecords: 2, acts: 2 };
const abandonedCopies = [];
for (let i = 1; i <= ABANDONED; i++) {
  const vid = "a" + String(i).padStart(4, "0");
  const r = makeCopy(vid, "abandoned:" + i, copyable[copyable.length - 1 - ((i - 1) % copyable.length)]);
  NOT_FILINGS.add(vid);
  abandonedCopies.push({ vid, r });
}

/* Rebuild the answers object the petition uses, from one filing's rows. */
function answersOf(id, ch, tx) {
  const a = {};
  const put = (qid, rec, v, multi) => {
    if (qid.includes(".")) {
      const [step, item] = qid.split(".");
      a[step] = a[step] || [];
      a[step][rec] = a[step][rec] || {};
      a[step][rec][item] = v;
    } else if (multi) (a[qid] = a[qid] || []).push(v);
    else a[qid] = v;
  };
  ch.filter((r) => r.filing_id === id).forEach((r) => { const o = OPT[r.option_id]; put(o.q, Number(r.row_index), o.code, Q[o.q].type === "multi"); });
  tx.filter((r) => r.filing_id === id).forEach((r) => put(r.question_id, Number(r.row_index), r.value, false));
  Object.keys(a).forEach((k) => { if (Array.isArray(a[k]) && a[k].some((x) => x && typeof x === "object")) a[k] = Array.from(a[k], (x) => x || {}); });
  return a;
}

/* ---------------------------------------------------------------- drops */
const rdobFilled = new Set(conf.filter((r) => r.question_id === "rdob" && r.value.trim()).map((r) => r.filing_id));
const dropped = { rage: 0, empty: 0 };
const keep = (r) => !NOT_FILINGS.has(r.filing_id) && r.value.trim() !== "" && !(r.question_id === "rage" && rdobFilled.has(r.filing_id));
[...texts, ...conf].forEach((r) => {
  if (NOT_FILINGS.has(r.filing_id)) return;
  if (!r.value.trim()) dropped.empty++; else if (r.question_id === "rage" && rdobFilled.has(r.filing_id)) dropped.rage++;
});
const keptTexts = texts.filter(keep), keptConf = conf.filter(keep);

/* ---------------------------------------------------------------- filings */
const countyOf = Object.fromEntries(texts.filter((r) => r.question_id === "county").map((r) => [r.filing_id, r.value]));
/* Numbered in submission order, originals and copies together. */
const real = filings.filter((f) => !NOT_FILINGS.has(f.filing_id))
  .sort((x, y) => Date.parse(x.submitted_at) - Date.parse(y.submitted_at) || (x.filing_id < y.filing_id ? -1 : 1))
  .map((f) => Object.assign({ key: f.filing_id }, f));
const newest = Math.max(...real.map((f) => Date.parse(f.submitted_at)));
const STAGE = { queued: 2, reviewing: 3, returned: 4 };    /* tracker-data.js STAGES: T2 waiting, T3 reviewing, T4 needs something */
/* Problems the petition's own checks call blocking (no signature, no public address, no name ...). */
const blocked = new Set(real.filter((f) => Object.values(P.reqs(answersOf(f.key, choices, keptConf.concat(keptTexts)))).some((list) => list.some((x) => x.level === "block"))).map((f) => f.key));
const settled = real.filter((f) => newest - Date.parse(f.submitted_at) >= DAY);   /* a clerk has had a day */
const returned = new Set(weightedPick(settled, Math.round(real.length * 0.10), (f) => (blocked.has(f.key) ? 4 : 1), "returned").map((f) => f.key));
const reviewing = new Set(weightedPick(settled.filter((f) => !returned.has(f.key)), Math.round(real.length * 0.15), () => 1, "reviewing").map((f) => f.key));
/* A route given in a source's filings.csv is kept; the rest of the 15% is drawn from the filings without one. */
real.forEach((f) => { if (f.route && !["guided", "pdf_upload"].includes(f.route)) throw new Error("filing " + f.key + ": route must be guided or pdf_upload, not " + f.route); });
const pinnedPdf = real.filter((f) => f.route === "pdf_upload").map((f) => f.key);
const pdf = new Set(pinnedPdf.concat(weightedPick(real.filter((f) => !f.route), Math.max(0, Math.round(real.length * 0.15) - pinnedPdf.length), () => 1, "route").map((f) => f.key)));
function addBusinessDays(iso, n) {
  const d = new Date(iso); d.setUTCHours(12, 0, 0, 0);
  while (n > 0) { d.setUTCDate(d.getUTCDate() + 1); if (d.getUTCDay() % 6 !== 0) n--; }
  return d.toISOString().slice(0, 10);
}
const idOf = {};
const outFilings = real.map((f, k) => {
  /* A source id that is already a uuid is kept, so a source's own answer key still matches. */
  const id = SOURCE_KEYS.has(f.key) && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(f.key) ? f.key : uuid("filing:" + f.key); idOf[f.key] = id;
  const county = countyOf[f.key];
  if (county && !COUNTY_NO[county]) throw new Error("no county number for " + county);
  const sub = f.submitted_at;
  const num = String(county ? COUNTY_NO[county] : 0).padStart(2, "0") + "D02-" + sub.slice(2, 4) + sub.slice(5, 7) + "-PO-" + String(4201 + k).padStart(6, "0");
  const status = returned.has(f.key) ? "returned" : reviewing.has(f.key) ? "reviewing" : "queued";
  const a = answersOf(f.key, choices, conf.concat(texts));
  return {
    id, filing_number: num, county, route: pdf.has(f.key) ? "pdf_upload" : "guided", stage: STAGE[status], status,
    started_at: f.created_at, submitted_at: sub, fix_by: status === "returned" ? addBusinessDays(sub, 3) : "",
    update_email: a.notify === "yes" && a.notifyMethod === "email", update_text: a.notify === "yes" && a.notifyMethod === "text", is_sample: true,
    _src: f.key
  };
});

/* ---------------------------------------------------------------- answers */
/* Choices on the confidential form (sex, notification) go in confidential_choices; schema.sql refuses them anywhere else. */
const allChoices = choices.filter((r) => !NOT_FILINGS.has(r.filing_id)).map((r) => ({ filing_id: idOf[r.filing_id], option_id: r.option_id, record_no: r.row_index }));
const isConfChoice = (r) => Q[OPT[r.option_id].q].confidential;
const outChoices = allChoices.filter((r) => !isConfChoice(r)), outConfChoices = allChoices.filter(isConfChoice);
const mapText = (rows) => rows.map((r) => ({ filing_id: idOf[r.filing_id], question_id: r.question_id, record_no: r.row_index, value: r.value }));
const outTexts = mapText(keptTexts), outConf = mapText(keptConf);

/* ---------------------------------------------------------------- page timing model */
const NO_ANSWER = new Set(["ready", "review", "documents", "submitted"]);
const HELP_HEAVY = new Set(["reason", "facts", "rel", "relief", "acts", "basis", "notify", "pubAddr", "filedBecause"]);
function pagesFor(srcId, ch, tx, upTo) {
  const a = answersOf(srcId, ch, tx);
  const R = P.reqs(a);
  const answered = new Set();
  ch.filter((r) => r.filing_id === srcId).forEach((r) => answered.add(pageOf[OPT[r.option_id].q].id));
  tx.filter((r) => r.filing_id === srcId).forEach((r) => answered.add(pageOf[r.question_id].id));
  const rows = [];
  for (const s of P.STEPS) {
    if (s.field.type === "submitted") continue;               /* shown only after the petition is sent */
    if (upTo != null && stepIndex[s.id] > upTo) break;
    if (s.show && !s.show(a)) continue;
    const r = rng(srcId + ":" + s.id), t = s.field.type;
    const has = answered.has(s.id);
    const result = NO_ANSWER.has(t) || has ? "answered" : s.optional ? "skipped" : "dont_know";
    /* Raw seconds before scaling to the filing's real duration. */
    let sec;
    const pageText = tx.filter((x) => x.filing_id === srcId && pageOf[x.question_id] && pageOf[x.question_id].id === s.id);
    if (t === "ready") sec = between(r, 30, 110);
    else if (t === "review") sec = between(r, 40, 150);
    else if (t === "documents") sec = between(r, 60, 200);
    else if (result !== "answered") sec = between(r, 12, 45);
    else if (t === "incidents") sec = (a.inc || []).reduce((n, i) => n + 45 + Math.round(words(i.what) * (2.2 + r())) + 8 * words(i.place) + 4 * words(i.present), 0);
    else if (t === "tiers") sec = 70 + 9 * (a.relief || []).length + between(r, 0, 60);
    else if (t === "multi") sec = 18 + 5 * (a[s.id] || []).length + between(r, 0, 25);
    else if (t === "choice") sec = between(r, 7, 26);
    else if (t === "records" || t === "group") sec = 14 + pageText.reduce((n, x) => n + 6 + 2 * words(x.value), 0) + ch.filter((x) => x.filing_id === srcId && pageOf[OPT[x.option_id].q].id === s.id).length * 4 + between(r, 0, 20);
    else sec = 15 + pageText.reduce((n, x) => n + 2 * words(x.value), 0) + between(r, 0, 30);
    if (HELP_HEAVY.has(s.id)) sec += 15;
    const typed = pageText.filter((x) => Q[x.question_id].free);
    const wc = !typed.length ? "" : s.id === "inc" ? typed.filter((x) => x.question_id === "inc.what").reduce((n, x) => n + words(x.value), 0) : typed.reduce((n, x) => n + words(x.value), 0);
    const choicePage = ["choice", "multi", "tiers"].includes(t);
    rows.push({
      step_id: s.id, result, failed_check: !!R[s.id],
      times_changed: result !== "answered" || NO_ANSWER.has(t) ? 0 : r() < (choicePage ? 0.18 : 0.25) ? between(r, 1, choicePage ? 2 : 3) : 0,
      times_back: r() < 0.09 ? between(r, 1, 2) : 0,
      raw: sec,
      help_opened: r() < (HELP_HEAVY.has(s.id) ? 0.45 : result === "dont_know" ? 0.4 : s.helpQuote ? 0.15 : 0.04) ? between(r, 1, HELP_HEAVY.has(s.id) ? 3 : 1) : 0,
      word_count: wc
    });
  }
  return rows;
}
const scale = (rows, total) => {
  const raw = rows.reduce((n, x) => n + x.raw, 0);
  rows.forEach((x) => { x.seconds_spent = Math.max(4, Math.round(x.raw * total / raw)); });
};

const allTexts = keptConf.concat(keptTexts);
const outQuality = [];
for (const f of outFilings) {
  if (f.route !== "guided") continue;                       /* an uploaded PDF has no guided pages */
  const rows = pagesFor(f._src, choices, allTexts);
  const span = (Date.parse(f.submitted_at) - Date.parse(f.started_at)) / 1000;
  scale(rows, Math.round(span * (0.84 + rng(f._src + ":idle")() * 0.1)));  /* the rest is idle time */
  rows.forEach((x) => outQuality.push(Object.assign({ filing_id: f.id }, x)));
}

/* ---------------------------------------------------------------- abandoned sessions */
const abandonedOf = (f, last) => {
  const all = conf.concat(texts).filter((r) => r.value.trim());
  const rows = pagesFor(f.filing_id, choices, all, stepIndex[last]);
  const secs = rows.reduce((n, x) => n + x.raw, 0);
  return { id: uuid("abandoned:" + f.filing_id), last_step_id: last, seconds_spent: secs, route: "guided",
    at: new Date(Math.round((Date.parse(f.created_at) + secs * 1000 / 0.9) / 1000) * 1000).toISOString().replace(".000Z", "Z"), _src: f.filing_id, _pages: rows.length };
};
const outAbandoned = [];
/* Source filings marked in_progress or abandoned stop on the furthest page they answered. */
filings.filter((f) => NOT_FILINGS.has(f.filing_id) && SOURCE_KEYS.has(f.filing_id)).forEach((f) => {
  const pages = conf.concat(texts).filter((r) => r.filing_id === f.filing_id && r.value.trim()).map((r) => pageOf[r.question_id].id)
    .concat(choices.filter((r) => r.filing_id === f.filing_id).map((r) => pageOf[OPT[r.option_id].q].id));
  if (pages.length) outAbandoned.push(abandonedOf(f, pages.reduce((m, p) => (stepIndex[p] > stepIndex[m] ? p : m), pages[0])));
});
/* Abandoned copies stop on one page, weighted towards the hard ones. */
abandonedCopies.forEach(({ vid, r }) => {
  const f = filings.find((x) => x.filing_id === vid);
  const shown = pagesFor(vid, choices, conf.concat(texts)).map((x) => x.step_id).filter((s) => !["have", "review", "documents"].includes(s));
  const total = shown.reduce((n, s) => n + (STOP_WEIGHT[s] || 1), 0);
  let u = r() * total, stop = shown[shown.length - 1];
  for (const s of shown) { u -= STOP_WEIGHT[s] || 1; if (u < 0) { stop = s; break; } }
  outAbandoned.push(abandonedOf(f, stop));
});

/* ---------------------------------------------------------------- checks and output */
outQuality.concat(outAbandoned.map((x) => ({ step_id: x.last_step_id }))).forEach((x) => { if (!catalogSteps.has(x.step_id)) throw new Error("step not in catalog.sql: " + x.step_id); });
fs.mkdirSync(OUT, { recursive: true });
console.log("Sources: " + SRCS.map((d) => path.relative(ROOT, d) + " (" + keysBySource[path.basename(d)].length + " filings)").join(", "));
console.log("Wrote " + path.relative(ROOT, OUT) + ":");
write("filings.csv", ["id", "filing_number", "county", "route", "stage", "status", "started_at", "submitted_at", "fix_by", "update_email", "update_text", "is_sample"], outFilings);
write("answer_choices.csv", ["filing_id", "option_id", "record_no"], outChoices);
write("confidential_choices.csv", ["filing_id", "option_id", "record_no"], outConfChoices);
write("answer_text.csv", ["filing_id", "question_id", "record_no", "value"], outTexts);
write("confidential_text.csv", ["filing_id", "question_id", "record_no", "value"], outConf);
write("form_quality.csv", ["filing_id", "step_id", "result", "failed_check", "times_changed", "times_back", "seconds_spent", "help_opened", "word_count"], outQuality);
write("abandoned_sessions.csv", ["id", "last_step_id", "seconds_spent", "route", "at"], outAbandoned);
/* copies.json: not a table (the loader and validator read only .csv). Which filing each copy was made from,
   and every word the copy step can write, so tools/validate_synthetic.js can tell a name the copy step chose
   from one it garbled or left behind. */
const vocabWords = (s) => s.split(/[^\p{L}\p{M}'’-]+/u).filter(Boolean).map((w) => w[0].toUpperCase() + w.slice(1));
const uniq = (list) => [...new Set(list)].sort();
const copyMap = Object.fromEntries([...copySource].filter(([vid]) => !NOT_FILINGS.has(vid)).map(([vid, src]) => [idOf[vid], idOf[src]]));
const vocabulary = {
  names: uniq(Object.values(POOLS).flatMap((p) => p.f.concat(p.m, p.s)).concat(PETS)),
  places: uniq(Object.entries(COUNTIES).flatMap(([k, v]) => vocabWords(k + " " + v[1] + " " + v[2])).concat(["County"],
    Object.values(EXTRA_PLACES).flatMap((list) => list.flatMap(([, to]) => vocabWords(to(["", ""])))))),
  kept: uniq([...NOT_NAMES]),
  words: uniq(MONTHS.concat(ABBR_OUT, Object.values(SWAPS).flatMap(vocabWords), OPENINGS.flatMap(vocabWords), CLOSINGS.flatMap(vocabWords)))
};
fs.writeFileSync(path.join(OUT, "copies.json"), JSON.stringify({
  about: "Written by tools/make_synthetic_v3.js; not a table. copies: copy filing id -> the source filing it was made from. " +
    "vocabulary: the names, places and other words the copy step can write.",
  copies: copyMap, vocabulary
}, null, 1) + "\n");
console.log("  copies.json: " + Object.keys(copyMap).length + " copies");

const tally = (rows, k) => { const t = {}; rows.forEach((f) => { t[f[k]] = (t[f[k]] || 0) + 1; }); return JSON.stringify(t); };
const orig = outFilings.filter((f) => SOURCE_KEYS.has(f._src));
console.log("\nFilings: " + outFilings.length + " (" + orig.length + " from the sources, " + (outFilings.length - orig.length) + " copies), " + new Set(outFilings.map((f) => f.county)).size + " counties");
console.log("  status " + tally(outFilings, "status") + "; route " + tally(outFilings, "route") + "; blocked by the petition's checks: " + blocked.size + " (" + [...blocked].filter((k) => returned.has(k)).length + " of them returned)");
console.log("  dropped answers: " + dropped.rage + " rage where rdob is given, " + dropped.empty + " empty");
console.log("Abandoned sessions: " + outAbandoned.map((x) => x.last_step_id + " after " + x.seconds_spent + " s").join("; "));
