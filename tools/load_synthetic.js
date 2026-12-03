/* Loads db/schema.sql, db/catalog.sql and a folder of sample-filing CSVs into an in-memory Postgres
   (PGlite), using Postgres's own CSV import, so every type, check constraint and foreign key is
   enforced exactly as a real load would. Then prints what the statistics views give out.

   Run from the repo root:
     node tools/load_synthetic.js                       (data/synthetic_v3)
     node tools/load_synthetic.js data/some_other_set
   Needs `npm install` once (PGlite, in package.json). Exit 1 if any file fails to load.
   Each CSV is named after its table; tables are loaded parents first. Changes no files. */
"use strict";
const fs = require("fs");
const path = require("path");

let PGlite;
try { ({ PGlite } = require("@electric-sql/pglite")); } catch (e) {
  console.log("FAIL PGlite is not installed. Run npm install in the project folder.");
  process.exit(1);
}

const ROOT = path.join(__dirname, "..");
const DIR = path.resolve(process.argv[2] || path.join(ROOT, "data/synthetic_v3"));
/* Parents before children, so foreign keys are checked as rows arrive. */
const ORDER = ["filings", "answer_choices", "answer_text", "confidential_text", "form_quality", "abandoned_sessions",
  "events", "documents", "access_log", "redacted_samples", "redacted_access_log"];

(async () => {
  if (!fs.existsSync(DIR)) throw new Error("no folder " + DIR);
  const present = fs.readdirSync(DIR).filter((f) => f.endsWith(".csv")).map((f) => f.slice(0, -4));
  const unknown = present.filter((t) => !ORDER.includes(t));
  if (unknown.length) throw new Error("no load step for " + unknown.join(", ") + ".csv");

  const db = new PGlite();
  await db.exec(fs.readFileSync(path.join(ROOT, "db/schema.sql"), "utf8"));
  await db.exec(fs.readFileSync(path.join(ROOT, "db/catalog.sql"), "utf8"));
  console.log("Loading " + path.relative(ROOT, DIR) + " into db/schema.sql + db/catalog.sql");
  for (const t of ORDER.filter((x) => present.includes(x))) {
    const text = fs.readFileSync(path.join(DIR, t + ".csv"), "utf8");
    const header = text.slice(0, text.indexOf("\n")).replace(/\r$/, "");
    try {
      await db.query("copy " + t + " (" + header + ") from '/dev/blob' with (format csv, header true)", [], { blob: new Blob([text]) });
    } catch (e) { throw new Error(t + ".csv: " + e.message); }
    console.log("  ok   " + t + ": " + (await db.query("select count(*)::int n from " + t)).rows[0].n + " rows");
  }

  const show = async (label, q) => { console.log("\n" + label); console.table((await db.query(q)).rows); };
  await show("filings by status and route", "select status, stage, route, count(*)::int as filings from filings group by 1, 2, 3 order by 1, 3");
  await show("step_quality (figures hidden where fewer than 10 filings saw the page)",
    "select q.step_id, s.section_id as section, q.shown, q.fewer_than_10, q.blank, q.dont_know, q.failed_check, round(q.median_seconds) as median_s, q.avg_words " +
    "from step_quality q join steps s on s.id = q.step_id order by s.sort");
  await show("time from start to submit, guided route",
    "select count(*)::int as filings, round(avg(extract(epoch from submitted_at - started_at)) / 60, 1) as avg_minutes, " +
    "round((percentile_cont(0.5) within group (order by extract(epoch from submitted_at - started_at)) / 60)::numeric, 1) as median_minutes " +
    "from filings where route = 'guided'");
})().catch((e) => { console.log("FAIL " + e.message); process.exit(1); });
