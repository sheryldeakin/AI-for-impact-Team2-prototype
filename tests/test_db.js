/* Database checks. Loads db/schema.sql and db/catalog.sql into an in-memory Postgres (PGlite),
   fills it with made-up filings, and checks what the statistics views give out:

   1. No name, address or other typed answer reaches option_counts or step_quality, and neither
      view reads the answer tables or the hidden-name examples.
   2. Fewer than 10: a count from 1 to 9 comes out empty and marked, and a page seen by fewer than
      10 filings shows no figures.
   3. Hidden-name examples stay unreadable until reviewed, and carry no filing id.

   Needs `npm install` once (PGlite, in package.json). */
"use strict";
const fs = require("fs");
const path = require("path");

let PGlite;
try { ({ PGlite } = require("@electric-sql/pglite")); } catch (e) {
  console.log("FAIL PGlite is not installed. Run npm install in the project folder.");
  process.exit(1);
}

const DB = path.join(__dirname, "..", "db");
let fails = 0;
function check(ok, what) { console.log((ok ? "ok   " : "FAIL ") + what); if (!ok) fails++; }

/* Made-up identifying values. Each is distinctive so a leak is easy to spot. */
const SECRET = {
  pname: "Zelphira Quandt", rname: "Orlando Vexmoor", "hhPeople.name": "Tamsin Quandt",
  pubAddr: "4417 Brindlewood Court", pubEmail: "zq.public@example.org"
};
const CONF = { phome: "88 Larkspur Hollow", raddr: "902 Fennimore Way", rssn: "555-12-3456", privEmail: "zq.private@example.org" };
const STORY = "Orlando Vexmoor came to 4417 Brindlewood Court and shouted at Zelphira and Tamsin.";

(async () => {
  const db = new PGlite();
  await db.exec(fs.readFileSync(path.join(DB, "schema.sql"), "utf8"));
  await db.exec(fs.readFileSync(path.join(DB, "catalog.sql"), "utf8"));
  const opt = async (q, code) => (await db.query("select id from options where question_id = $1 and code = $2", [q, code])).rows[0].id;
  const STALK = await opt("reason", "stalking"), DV = await opt("reason", "dv");

  /* 12 filings: all ask for a stalking order and all see the incident page; only 3 ask for a DV
     order and only 4 see the respondent's date-of-birth page. */
  const ids = [];
  for (let i = 0; i < 12; i++) {
    const f = (await db.query("insert into filings (filing_number, county, route, submitted_at) values ($1, 'Marion', 'guided', '2026-11-18T10:00Z') returning id", ["T-" + i])).rows[0].id;
    ids.push(f);
    await db.query("insert into answer_choices (filing_id, option_id) values ($1, $2)", [f, STALK]);
    if (i < 3) await db.query("insert into answer_choices (filing_id, option_id) values ($1, $2)", [f, DV]);
    for (const [q, v] of Object.entries(SECRET)) await db.query("insert into answer_text values ($1, $2, 0, $3)", [f, q, v]);
    for (const [q, v] of Object.entries(CONF)) await db.query("insert into confidential_text values ($1, $2, 0, $3)", [f, q, v]);
    await db.query("insert into answer_text values ($1, 'inc.what', 0, $2)", [f, STORY]);
    await db.query("insert into form_quality (filing_id, step_id, result, seconds_spent, word_count) values ($1, 'inc', 'answered', $2, 15)", [f, 100 + i]);
    if (i < 4) await db.query("insert into form_quality (filing_id, step_id, result, seconds_spent) values ($1, 'rdob', 'dont_know', 20)", [f]);
  }

  /* 1. Nothing typed reaches the statistics. */
  const views = ["option_counts", "step_quality"];
  /* Every word of every name, address, email and number the filings gave. */
  const words = Object.values(SECRET).concat(Object.values(CONF)).join(" ").split(/[^A-Za-z0-9@.-]+/).filter((w) => w.length >= 4);
  for (const v of views) {
    const out = JSON.stringify((await db.query("select * from " + v)).rows);
    const leaked = words.concat([STORY]).filter((w) => out.includes(w));
    check(!leaked.length, v + ": no name, address or typed answer in its output" + (leaked.length ? " (found: " + leaked.join(", ") + ")" : ""));
    const def = (await db.query("select definition from pg_views where viewname = $1", [v])).rows[0].definition;
    const reads = ["answer_text", "confidential_text", "redacted_samples"].filter((t) => def.includes(t));
    check(!reads.length, v + ": does not read the answer tables or the hidden-name examples" + (reads.length ? " (reads " + reads.join(", ") + ")" : ""));
  }
  const ALLOWED = {
    option_counts: ["step_id", "question_id", "option_id", "code", "label", "tier", "filings", "fewer_than_10"],
    step_quality: ["step_id", "section_id", "title", "shown", "fewer_than_10", "blank", "dont_know", "failed_check", "median_seconds", "avg_words"]
  };
  for (const v of views) {
    const cols = (await db.query("select column_name from information_schema.columns where table_name = $1 order by ordinal_position", [v])).rows.map((r) => r.column_name);
    const extra = cols.filter((c) => ALLOWED[v].indexOf(c) < 0);
    check(!extra.length, v + ": only the agreed columns" + (extra.length ? " (new: " + extra.join(", ") + "; add them to ALLOWED here only if they cannot carry typed text)" : ""));
  }

  /* 2. Fewer than 10. */
  const oc = async (id) => (await db.query("select filings, fewer_than_10 from option_counts where option_id = $1", [id])).rows[0];
  const sq = async (id) => (await db.query("select * from step_quality where step_id = $1", [id])).rows[0];
  const stalk = await oc(STALK), dv = await oc(DV), harass = await oc(await opt("reason", "harassment"));
  check(Number(stalk.filings) === 12 && !stalk.fewer_than_10, "option ticked by 12 filings shows 12");
  check(dv.filings === null && dv.fewer_than_10 === true, "option ticked by 3 filings shows nothing, marked fewer than 10");
  check(Number(harass.filings) === 0 && !harass.fewer_than_10, "option ticked by no filing shows 0");
  const inc = await sq("inc"), rdob = await sq("rdob");
  check(Number(inc.shown) === 12 && inc.median_seconds !== null && Number(inc.avg_words) === 15, "page seen by 12 filings shows its figures");
  check(rdob.shown === null && rdob.fewer_than_10 === true && rdob.dont_know === null && rdob.median_seconds === null, "page seen by 4 filings shows no figures, marked fewer than 10");

  /* 3. Hidden-name examples. */
  await db.query("select make_redacted_samples($1)", [ids[0]]);
  const sample = (await db.query("select * from redacted_samples")).rows[0];
  check(!!sample && !Object.keys(sample).some((k) => /filing/.test(k)), "hidden-name example carries no filing id");
  const leftover = words.filter((w) => sample && sample.value.includes(w));
  check(sample && !leftover.length, "hidden-name example has the petition's names and addresses replaced" + (leftover.length ? " (left: " + leftover.join(", ") + ")" : ""));
  check(Number((await db.query("select count(*) from redacted_for_review")).rows[0].count) === 0, "unreviewed examples cannot be read");

  console.log(fails ? fails + " database check(s) failed" : "all database checks pass");
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.log("FAIL " + e.message); process.exit(1); });
