/* Database checks. Loads db/schema.sql and db/catalog.sql into an in-memory Postgres (PGlite),
   fills it with made-up filings, and checks what the statistics views give out:

   1. No name, address or other typed answer reaches option_counts or step_quality, and neither
      view reads the answer tables or the hidden-name examples.
   2. Fewer than 10: a count from 1 to 9 comes out empty and marked, and a page seen by fewer than
      10 filings shows no figures.
   3. Hidden-name examples stay unreadable until reviewed, and carry no filing id.
   4. Confidential answers: each answer table takes only its own questions, and the statistics
      leave the confidential form out.
   5. Access rules, tried as the website would: not signed in, two petitioners, a clerk and an
      analyst. Nobody changes the catalog, a petitioner sees only their own filing, an analyst sees
      figures but no answers, and every table has row-level security on.
   6. The sample filings (db/samples.sql) load into a fresh database, every answer lands in the
      right table, and their hidden-name examples keep none of the filing's own identifying values.
   7. db/reset.sql clears it all, and everything loads again on top.
   8. The petitions storage bucket: who may read, upload and remove which PDF.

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
  pfirst: "Zelphira", plast: "Quandt", rfirst: "Orlando", rlast: "Vexmoor", "hhPeople.first": "Tamsin", "hhPeople.last": "Ostrander",
  pubAddrStreet: "4417 Brindlewood Court", pubAddrZip: "46802", pubEmail: "zq.public@example.org"
};
const CONF = { phomeStreet: "88 Larkspur Hollow", raddrStreet: "902 Fennimore Way", rssn: "555-12-3456", privEmail: "zq.private@example.org" };
const STORY = "Orlando Vexmoor came to 4417 Brindlewood Court and shouted at Zelphira and Tamsin.";

/* What every Supabase project has, made up here: the website's two roles, and auth.uid() / auth.jwt()
   reading the sign-in token the way Supabase does (from request.jwt.claims). */
const SUPABASE = `
  create role anon nologin; create role authenticated nologin;
  create schema auth; grant usage on schema auth to anon, authenticated;
  create function auth.jwt() returns jsonb language sql stable as
    $$ select coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb $$;
  create function auth.uid() returns uuid language sql stable as $$ select nullif(auth.jwt() ->> 'sub', '')::uuid $$;
  create schema storage; grant usage on schema storage to anon, authenticated;
  create table storage.buckets (id text primary key, name text, public boolean, file_size_limit bigint, allowed_mime_types text[]);
  create table storage.objects (id uuid primary key default gen_random_uuid(), bucket_id text references storage.buckets(id),
                                name text not null, owner uuid default auth.uid(), unique (bucket_id, name));
  alter table storage.objects enable row level security;
  grant all on storage.objects to anon, authenticated; grant select on storage.buckets to anon, authenticated;`;

(async () => {
  const db = new PGlite();
  await db.exec(SUPABASE);
  await db.exec(fs.readFileSync(path.join(DB, "schema.sql"), "utf8"));
  await db.exec(fs.readFileSync(path.join(DB, "catalog.sql"), "utf8"));
  await db.exec(fs.readFileSync(path.join(DB, "words.sql"), "utf8"));
  await db.exec(fs.readFileSync(path.join(DB, "storage.sql"), "utf8"));
  await db.exec(fs.readFileSync(path.join(DB, "storage.sql"), "utf8"));   /* safe to run twice */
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
    // the respondent's name: answered by all 12, and 5 of them marked the answer "not sure"
    await db.query("insert into form_quality (filing_id, step_id, result, seconds_spent) values ($1, 'rname', $2, 30)", [f, i < 5 ? "not_sure" : "answered"]);
  }

  /* The statistics show figures only to staff: read them as an analyst. */
  const claims = (c) => db.query("select set_config('request.jwt.claims', $1, false)", [JSON.stringify(c)]);
  const ANALYST = { sub: "00000000-0000-0000-0000-0000000000a1", app_metadata: { role: "analyst" } };
  await claims(ANALYST);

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
    step_quality: ["step_id", "section_id", "title", "shown", "fewer_than_10", "blank", "dont_know", "not_sure", "failed_check", "median_seconds", "avg_words"]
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
  const rnm = await sq("rname");
  check(Number(rnm.shown) === 12 && Number(rnm.not_sure) === 5 && Number(rnm.dont_know) === 0 && Number(rnm.blank) === 0, "an answer marked \"not sure\" is counted apart from \"I don't know\" and from blank (got: " + JSON.stringify([rnm.shown, rnm.not_sure, rnm.dont_know, rnm.blank]) + ")");
  check(rdob.not_sure === null, "a page seen by fewer than 10 filings shows no \"not sure\" count either");
  let tookBad = true;
  try { await db.query("insert into form_quality (filing_id, step_id, result) values ($1, 'county', 'maybe')", [ids[0]]); } catch (e) { tookBad = false; }
  check(!tookBad, "a page result outside the list is refused");

  /* 3. Hidden-name examples. */
  await db.query("select make_redacted_samples($1)", [ids[0]]);
  const sample = (await db.query("select * from redacted_samples")).rows[0];
  check(!!sample && !Object.keys(sample).some((k) => /filing/.test(k)), "hidden-name example carries no filing id");
  const leftover = words.filter((w) => sample && sample.value.includes(w));
  check(sample && !leftover.length, "hidden-name example has the petition's names and addresses replaced" + (leftover.length ? " (left: " + leftover.join(", ") + ")" : ""));
  check(Number((await db.query("select count(*) from redacted_for_review")).rows[0].count) === 0, "unreviewed examples cannot be read");
  /* What the patterns catch in a story, whatever the filing gave elsewhere. */
  const red = async (t) => (await db.query("select redact_text($1, $2) as v", [ids[0], t])).rows[0].v;
  {
    /* a person's name is three answers (first, middle, last); a full name in a story is one label, not one per part */
    const v = await red("Orlando Vexmoor told Zelphira to leave. Tamsin Ostrander agreed.");
    const want = "[RESPONDENT] told [PETITIONER] to leave. [PERSON] agreed.";
    check(v === want, "a full name in a story becomes one label, not one per name part" + (v === want ? "" : " (got: " + v + ")"));
  }
  for (const d of ["1994-03-15", "03-15-1994", "3/15/94", "3.15.94", "March 15, 1994", "15 March 1994", "Mar. 15", "november 2026"]) {
    const v = await red("On " + d + " it began.");
    check(v === "On [DATE] it began.", "a date written " + d + " is hidden" + (v === "On [DATE] it began." ? "" : " (got: " + v + ")"));
  }
  for (const [t, gone, what] of [
    ["Coworker Denise Hall saw it.", ["Denise", "Hall"], "a witness the petition never named"],
    ["We met at Broad Ripple Kroger.", ["Broad", "Ripple", "Kroger"], "a shop"],
    ["Fort Wayne, IN 46825", ["46825"], "a ZIP code"],
    ["See case 02D01-2408-DC-000912.", ["02D01", "000912"], "an Indiana case number"]
  ]) {
    const v = await red(t), left = gone.filter((g) => v.includes(g));
    check(!left.length, what + " is hidden" + (left.length ? " (got: " + v + ")" : ""));
  }
  for (const [t, want] of [
    ["My brother Mike came over.", "My brother [NAME OR PLACE] came over."],
    ["I told Mike to leave.", "I told [NAME OR PLACE] to leave."],
    ["A man named Joe yelled at us.", "A man named [NAME OR PLACE] yelled at us."],
    ["Dr. Patel saw my wrist.", "Dr. [NAME OR PLACE] saw my wrist."],
    ["He works nights with Franklin, his cousin.", "He works nights with [NAME OR PLACE], his cousin."],
    ["Jasper Hale followed me.", "[NAME OR PLACE] followed me."],
    ["Mike came over. Then Tobias called.", "[NAME OR PLACE] came over. Then [NAME OR PLACE] called."],
    ["Grace was there too.", "[NAME OR PLACE] was there too."],
    ["Marion came over. We live in Marion.", "[NAME OR PLACE] came over. We live in Marion."]
  ]) {
    const v = await red(t);
    check(v === want, "a single name is hidden: " + t + (v === want ? "" : " (got: " + v + ")"));
  }
  for (const t of [
    "We drove to Fort Wayne and then to Carmel on Friday.",
    "Fort Wayne Police took me to the Allen County Courthouse.",
    "He moved from Franklin in May and posted it on Facebook.",
    "It happened downtown, Indianapolis, IN.",
    "Indianapolis, IN is where it happened.",
    "Unfortunately the police came late. Yesterday he called again and I'm scared.",
    "My co-worker saw it. Co-workers saw it too. Respondent's truck was there on Friday."
  ]) {
    const v = await red(t);
    check(v === t, "a public place or ordinary word is kept: " + t + (v === t ? "" : " (got: " + v + ")"));
  }
  const plain = "He marked 5 boxes and left at 9:45 PM.";
  check(await red(plain) === plain, "ordinary words, small numbers and times are kept (got: " + (await red(plain)) + ")");

  /* 4. Confidential answers. */
  const PSEX = await opt("psex", "female"), NOTIFY = await opt("notify", "yes");
  const refused = async (sql, args) => { try { await db.query(sql, args); return false; } catch (e) { return true; } };
  check(await refused("insert into answer_choices (filing_id, option_id) values ($1, $2)", [ids[0], PSEX]), "answer_choices refuses a confidential choice (sex)");
  check(await refused("insert into answer_choices (filing_id, option_id) values ($1, $2)", [ids[0], NOTIFY]), "answer_choices refuses a confidential choice (notification)");
  check(await refused("insert into confidential_choices (filing_id, option_id) values ($1, $2)", [ids[0], STALK]), "confidential_choices refuses a public choice");
  check(await refused("insert into answer_text values ($1, 'phomeStreet', 0, 'x')", [ids[0]]), "answer_text refuses a confidential typed answer (home address)");
  check(await refused("insert into confidential_text values ($1, 'pfirst', 1, 'x')", [ids[0]]), "confidential_text refuses a public typed answer");
  for (let i = 0; i < 12; i++) await db.query("insert into confidential_choices (filing_id, option_id) values ($1, $2)", [ids[i], PSEX]);
  const confInCounts = (await db.query("select o.question_id from option_counts o join questions q on q.id = o.question_id where q.confidential")).rows;
  check(!confInCounts.length, "option_counts leaves out every question on the confidential form" + (confInCounts.length ? " (found: " + [...new Set(confInCounts.map((r) => r.question_id))].join(", ") + ")" : ""));

  /* 5. Access rules. */
  const PET_A = { sub: "00000000-0000-0000-0000-00000000000a" }, PET_B = { sub: "00000000-0000-0000-0000-00000000000b" };
  const CLERK = { sub: "00000000-0000-0000-0000-0000000000c1", app_metadata: { role: "clerk" } };
  /* Runs fn as a website role; returns its result, or "denied" with the reason if Postgres refuses. */
  async function as(role, who, fn) {
    await db.exec("reset role"); await claims(who || {}); await db.exec("set role " + role);
    try { return await fn(); } catch (e) { return { denied: e.message }; } finally { await db.exec("reset role"); }
  }
  const rows = async (sql, args) => (await db.query(sql, args)).rows;
  const denied = (r) => !!(r && r.denied);
  const count = async (t) => Number((await rows("select count(*) from " + t))[0].count);

  const tables = (await rows("select c.relname, c.relrowsecurity from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'public' and c.relkind = 'r'"));
  const open = tables.filter((t) => !t.relrowsecurity).map((t) => t.relname);
  check(!open.length, "row-level security is on for every table" + (open.length ? " (off: " + open.join(", ") + ")" : ""));
  const writes = await rows("select distinct table_name, grantee, privilege_type from information_schema.role_table_grants where table_name in ('sections', 'steps', 'questions', 'options') and grantee in ('anon', 'authenticated') and privilege_type <> 'SELECT'");
  check(!writes.length, "the website's roles hold no write grant on the catalog" + (writes.length ? " (" + writes.map((w) => w.grantee + " " + w.privilege_type + " " + w.table_name).join(", ") + ")" : ""));

  /* Not signed in. */
  check(await as("anon", null, () => count("questions")) > 0, "not signed in: can read the questions");
  check(denied(await as("anon", null, () => db.query("update questions set confidential = false where id = 'psex'"))), "not signed in: cannot switch off questions.confidential");
  check(denied(await as("anon", null, () => db.query("insert into options (id, question_id, code, label, sort) values (9999, 'psex', 'x', 'x', 9)"))), "not signed in: cannot add an option");
  for (const t of ["filings", "answer_choices", "answer_text", "confidential_choices", "confidential_text", "option_counts", "step_quality", "redacted_for_review"])
    check(denied(await as("anon", null, () => count(t))), "not signed in: cannot read " + t);

  /* Petitioner A starts a filing; petitioner B cannot see or touch it. */
  const mine = await as("authenticated", PET_A, async () => (await rows("insert into filings (filing_number, county, route) values ('T-A', 'Marion', 'guided') returning id"))[0].id);
  check(typeof mine === "string", "petitioner: can start a filing" + (mine && mine.denied ? " (" + mine.denied + ")" : ""));
  check(denied(await as("authenticated", PET_A, () => db.query("update questions set confidential = false where id = 'psex'"))), "petitioner: cannot switch off questions.confidential");
  check(await as("authenticated", PET_A, () => count("filings")) === 1, "petitioner: sees only their own filing, not the other 12");
  check(!denied(await as("authenticated", PET_A, () => db.query("insert into answer_choices (filing_id, option_id) values ($1, $2)", [mine, STALK]))), "petitioner: can answer on their own filing");
  // What the page sends when a petition is finished (src/results.js): one word per page, on the petitioner's own filing.
  check(!denied(await as("authenticated", PET_A, () => db.query("insert into form_quality (filing_id, step_id, result, failed_check) values ($1, 'county', 'not_sure', false), ($1, 'court', 'dont_know', false), ($1, 'pubEmail', 'skipped', false), ($1, 'rdesc', 'blank', false)", [mine]))), "petitioner: can record a page as not sure, don't know, skipped or blank on their own filing");
  check(denied(await as("authenticated", PET_B, () => db.query("insert into form_quality (filing_id, step_id, result) values ($1, 'phome', 'not_sure')", [mine]))), "petitioner: cannot record a page result on someone else's filing");
  check(denied(await as("anon", null, () => db.query("insert into form_quality (filing_id, step_id, result) values ($1, 'phome', 'not_sure')", [mine]))), "a visitor who is not signed in cannot record a page result");  check(!denied(await as("authenticated", PET_A, () => db.query("insert into confidential_choices (filing_id, option_id) values ($1, $2)", [mine, PSEX]))), "petitioner: can give a confidential answer on their own filing");
  check(denied(await as("authenticated", PET_A, () => db.query("insert into answer_choices (filing_id, option_id) values ($1, $2)", [ids[0], DV]))), "petitioner: cannot answer on someone else's filing");
  check(await as("authenticated", PET_A, () => count("confidential_text")) === 0, "petitioner: cannot read anyone else's confidential answers");
  check(denied(await as("authenticated", PET_A, () => db.query("update filings set stage = 9 where id = $1", [mine]))), "petitioner: cannot move their filing to another stage");
  check(denied(await as("authenticated", PET_A, () => db.query("update filings set status = 'decided' where id = $1", [mine]))), "petitioner: cannot mark their filing decided");
  check(await as("authenticated", PET_A, () => count("option_counts")) === 0, "petitioner: gets no statistics");
  await as("authenticated", PET_A, () => db.query("update filings set submitted_at = now() where id = $1", [mine]));
  check(denied(await as("authenticated", PET_A, () => db.query("insert into answer_choices (filing_id, option_id) values ($1, $2)", [mine, DV]))), "petitioner: cannot change answers once the filing is sent");
  check(await as("authenticated", PET_A, () => count("answer_choices")) === 1, "petitioner: still reads their own answers once sent");
  check(await as("authenticated", PET_B, () => count("filings")) === 0, "another petitioner: cannot see that filing");
  const bDel = await as("authenticated", PET_B, async () => (await db.query("delete from answer_choices where filing_id = $1", [mine])).affectedRows);
  check(bDel === 0 || denied(bDel), "another petitioner: cannot delete its answers");
  const selfRole = await as("authenticated", { sub: PET_B.sub, user_metadata: { role: "clerk" } }, () => count("filings"));
  check(selfRole === 0, "a role in user_metadata (which users can set) gives no staff access");

  /* The demo clerk's queue: open to the public key, sample filings only, four columns only. */
  await db.query("update filings set is_sample = false where filing_number = 'T-11'");
  const dq = await as("anon", null, () => rows("select * from demo_queue()"));
  const want = (await rows("select filing_number from filings where is_sample and submitted_at is not null order by submitted_at, filing_number")).map((r) => r.filing_number);
  const got = denied(dq) ? [] : dq.map((r) => r.filing_number);
  check(!denied(dq) && got.length === want.length && got.every((n) => want.includes(n)) && !got.includes("T-11") && got.length > 0,
    "demo queue: not signed in, lists every sent sample filing and no other" + (denied(dq) ? " (" + dq.denied + ")" : " (" + got.length + " of " + want.length + ")"));
  check(!denied(dq) && Object.keys(dq[0]).sort().join() === "county,filing_number,status,submitted_at", "demo queue: only number, county, status and time sent");
  check(denied(await as("anon", null, () => count("filings"))), "demo queue: the filings table itself stays closed to the public key");

  /* Usability testing: the page saves a run with the public key; nobody reads runs back with it. */
  const run = (args) => as("anon", null, () => db.query("select record_usability_run($1, $2, $3, $4, $5, $6, $7, $8)", args.concat(args.length < 8 ? [0] : [])));
  check(!denied(await run([true, "county", "submitted", 600, 2, 150, "automated", 800])), "usability: not signed in, can save a finished run");
  check(!denied(await run([true, "county", "submitted", 300, 1, 90, "person", 400])), "usability: not signed in, can save a tester's run");
  check(!denied(await run([false, "county", "inc", 200, 0, 0, "person"])), "usability: not signed in, can save a run that stopped early");
  check(!denied(await run([false, "pname", "inc", 100, 0, 0, "person"])), "usability: a run that resumed part-way is saved");
  check(denied(await run([true, "county", "submitted", -5, 0, 0, "person"])), "usability: a negative time is refused");
  check(denied(await run([true, "county", "no-such-step", 60, 0, 0, "person"])), "usability: a step that does not exist is refused");
  check(denied(await run([true, "county", "submitted", 60, 0, 0, "Maya Carter"])), "usability: text in the source is refused");
  for (const t of ["usability_runs", "usability_summary", "usability_steps"]) {
    check(denied(await as("anon", null, () => count(t))), "usability: not signed in, cannot read " + t);
    check(denied(await as("authenticated", PET_A, () => count(t))), "usability: a petitioner cannot read " + t);
  }
  const sumAll = (await rows("select * from usability_summary where source = 'all'"))[0];
  check(Number(sumAll.runs) === 4 && Number(sumAll.completed) === 2 && Number(sumAll.completion_rate_pct) === 50,
    "usability summary: 4 runs, 2 finished, 50% (got " + sumAll.runs + ", " + sumAll.completed + ", " + sumAll.completion_rate_pct + "%)");
  check(Number(sumAll.avg_seconds_to_complete) === 450, "usability summary: average time to finish counts finished runs only (450 s, got " + sumAll.avg_seconds_to_complete + ")");
  check(Number(sumAll.avg_words_per_incident) === 80, "usability summary: average words per incident description (240 / 3 = 80, got " + sumAll.avg_words_per_incident + ")");
  check(Number(sumAll.avg_chars_per_incident) === 400, "usability summary: average characters per incident description (1200 / 3 = 400, got " + sumAll.avg_chars_per_incident + ")");
  const sumBy = await rows("select source, runs from usability_summary order by source");
  check(sumBy.map((r) => r.source + ":" + r.runs).join() === "all:4,automated:1,person:3", "usability summary: one row per source and one for all");
  const steps = Object.fromEntries((await rows("select step_id, started, stopped from usability_steps")).map((r) => [r.step_id, r]));
  check(Number(steps.county.started) === 3 && Number(steps.pname.started) === 1, "usability steps: where runs started");
  check(Number(steps.inc.stopped) === 2 && Number(steps.submitted.stopped) === 0, "usability steps: where runs stopped early (finished runs not counted)");

  /* Clerk. */
  check(await as("authenticated", CLERK, () => count("filings")) === 13, "clerk: sees every filing");
  check(await as("authenticated", CLERK, () => count("confidential_text")) > 0, "clerk: can read the confidential form");
  check(!denied(await as("authenticated", CLERK, () => db.query("update filings set stage = 3 where id = $1", [mine]))), "clerk: can move a filing to another stage");
  check(denied(await as("authenticated", CLERK, () => db.query("update questions set label = 'x' where id = 'psex'"))), "clerk: cannot change the catalog");
  check(denied(await as("authenticated", CLERK, () => db.query("insert into answer_text values ($1, 'pfirst', 5, 'x')", [mine]))), "clerk: cannot write a petitioner's answers");

  /* Analyst. */
  check(await as("authenticated", ANALYST, () => count("option_counts")) > 0, "analyst: reads the statistics");
  for (const t of ["filings", "answer_choices", "answer_text", "confidential_choices", "confidential_text", "form_quality"])
    check(await as("authenticated", ANALYST, () => count(t)) === 0, "analyst: reads no row of " + t);
  check(denied(await as("authenticated", ANALYST, () => db.query("select redact_text($1, 'x')", [ids[0]]))), "analyst: cannot call the redaction functions");
  await db.query("update redacted_samples set reviewed = true");
  check(await as("authenticated", ANALYST, () => count("redacted_for_review")) > 0, "analyst: reads checked hidden-name examples");
  check(await as("authenticated", CLERK, () => count("redacted_for_review")) === 0, "clerk: does not read hidden-name examples");

  /* 8. The petitions bucket. */
  const open2 = await as("authenticated", PET_A, async () => (await rows("insert into filings (filing_number, county, route) values ('T-A2', 'Marion', 'guided') returning id"))[0].id);
  const put = (who, name) => as("authenticated", who, () => db.query("insert into storage.objects (bucket_id, name) values ('petitions', $1)", [name]));
  const seen = (role, who) => as(role, who, () => count("storage.objects"));
  await db.query("insert into storage.objects (bucket_id, name, owner) values ('petitions', $1, null), ('petitions', $2, null)", [ids[0] + "/PO-0104.pdf", open2 + "/PO-0100.pdf"]);
  check(!denied(await put(PET_A, open2 + "/upload-1.pdf")), "storage: a petitioner can upload to their open filing");
  check(denied(await put(PET_A, open2 + "/PO-0104.pdf")), "storage: a petitioner cannot write a court form");
  check(denied(await put(PET_A, open2 + "/upload.exe")), "storage: an upload must be named upload….pdf");
  check(denied(await put(PET_A, open2 + "/sub/upload.pdf")), "storage: an upload cannot go into a subfolder");
  check(denied(await put(PET_A, mine + "/upload-2.pdf")), "storage: a petitioner cannot upload once the filing is sent");
  check(denied(await put(PET_A, ids[0] + "/upload.pdf")), "storage: a petitioner cannot upload to someone else's filing");
  check(denied(await put(PET_A, "not-a-filing/upload.pdf")), "storage: a path that is not a filing is refused");
  check(denied(await put(PET_A, "../" + open2 + "/upload.pdf")), "storage: a path that climbs out of the folder is refused");
  check(denied(await as("anon", null, () => db.query("insert into storage.objects (bucket_id, name) values ('petitions', $1)", [open2 + "/upload-9.pdf"]))), "storage: not signed in, cannot upload");
  check(await seen("anon", null) === 0, "storage: not signed in, sees no file");
  check(await seen("authenticated", PET_A) === 2, "storage: a petitioner sees their own filing's files (their upload and the court's form)");
  check(await seen("authenticated", PET_B) === 0, "storage: another petitioner sees none of them");
  const rmForm = await as("authenticated", PET_A, async () => (await db.query("delete from storage.objects where name = $1", [open2 + "/PO-0100.pdf"])).affectedRows);
  check(rmForm === 0, "storage: a petitioner cannot remove the court's form");
  const rmMine = await as("authenticated", PET_A, async () => (await db.query("delete from storage.objects where name = $1", [open2 + "/upload-1.pdf"])).affectedRows);
  check(rmMine === 1, "storage: a petitioner can remove their own upload while the filing is open");
  const total = Number((await rows("select count(*) from storage.objects"))[0].count);
  check(await seen("authenticated", CLERK) === total, "storage: a clerk sees every file");
  check(await seen("authenticated", ANALYST) === 0, "storage: an analyst sees no file");
  check(denied(await as("authenticated", PET_A, () => db.query("insert into documents (filing_id, form, file_path) values ($1, 'upload', $2)", [open2, ids[0] + "/upload.pdf"]))), "documents: a petitioner cannot point their upload at another filing's file");
  check(!denied(await as("authenticated", PET_A, () => db.query("insert into documents (filing_id, form, file_path) values ($1, 'upload', $2)", [open2, open2 + "/upload-1.pdf"]))), "documents: a petitioner can record their own upload");

  /* 6. Sample filings, in a database of their own so the counts above are not disturbed. */
  const sdb = new PGlite();
  await sdb.exec(SUPABASE);
  await sdb.exec(fs.readFileSync(path.join(DB, "schema.sql"), "utf8"));
  await sdb.exec(fs.readFileSync(path.join(DB, "catalog.sql"), "utf8"));
  await sdb.exec(fs.readFileSync(path.join(DB, "words.sql"), "utf8"));
  await sdb.exec(fs.readFileSync(path.join(DB, "storage.sql"), "utf8"));
  let loaded = true;
  try { await sdb.exec(fs.readFileSync(path.join(DB, "samples.sql"), "utf8")); } catch (e) { loaded = false; check(false, "sample filings load (" + e.message + ")"); }
  if (loaded) {
    check(true, "sample filings load, every answer accepted by its table");
    const n = async (t) => Number((await sdb.query("select count(*) from " + t)).rows[0].count);
    const got = { filings: await n("filings"), answer_choices: await n("answer_choices"), confidential_choices: await n("confidential_choices"), answer_text: await n("answer_text"), confidential_text: await n("confidential_text") };
    const csvRows = (f) => fs.readFileSync(path.join(DB, "samples", f), "utf8").split("\n").filter((l) => /^\d+,/.test(l)).length;
    check(got.filings === csvRows("filings.csv"), "samples: every filing loaded (" + got.filings + ")");
    check(got.answer_choices + got.confidential_choices === csvRows("answer_choices.csv"), "samples: every choice loaded (" + got.answer_choices + " public, " + got.confidential_choices + " confidential)");
    check(got.confidential_choices > 0, "samples: sex and notification choices went to confidential_choices");
    check(got.answer_text > 0 && got.confidential_text > 0, "samples: typed answers loaded (" + got.answer_text + " public, " + got.confidential_text + " confidential)");
    await sdb.query("select set_config('request.jwt.claims', $1, false)", [JSON.stringify(ANALYST)]);
    const fig = async (q, code) => (await sdb.query("select filings, fewer_than_10 from option_counts where question_id = $1 and code = $2", [q, code])).rows[0];
    const all10 = (await sdb.query("select o.question_id, o.code from options o join answer_choices c on c.option_id = o.id group by o.question_id, o.code having count(distinct c.filing_id) = 10 limit 1")).rows[0];
    check(!!all10 && Number((await fig(all10.question_id, all10.code)).filings) === 10, "samples: an option all 10 filings ticked shows 10");
    const few = await fig("reason", "dv");
    check(few.filings === null && few.fewer_than_10 === true, "samples: an option fewer than 10 ticked shows nothing, marked fewer than 10");
    /* Hidden-name examples: none may keep a value the same filing gave to an identifying question. */
    const sids = (await sdb.query("select id from filings order by filing_number")).rows.map((r) => r.id);
    let made = 0; const kept = [], texts = [];
    for (const f of sids) {
      await sdb.query("delete from redacted_samples");
      made += (await sdb.query("select make_redacted_samples($1) as n", [f])).rows[0].n;
      const ident = (await sdb.query("select a.value from (select question_id, value from answer_text where filing_id = $1 union all select question_id, value from confidential_text where filing_id = $1) a join questions q on q.id = a.question_id where q.redact_as is not null and length(trim(a.value)) > 3", [f])).rows.map((r) => r.value.trim());
      for (const s of (await sdb.query("select value from redacted_samples")).rows) texts.push(s.value);
      for (const s of (await sdb.query("select value from redacted_samples")).rows)
        ident.filter((v) => s.value.toLowerCase().includes(v.toLowerCase())).forEach((v) => kept.push(v));
    }
    const all = texts.join("\n");
    const strangers = ["Denise Hall", "Sam Patel", "Grace Kim", "Kroger", "Hicks Undergraduate", "Northcrest", "46825"].filter((x) => all.includes(x));
    const cities = ["Fort Wayne", "Indianapolis", "West Lafayette", "New Haven", "South Bend", "Bloomington", "Merrillville"].filter((x) => !all.includes(x));
    check(!cities.length, "samples: city names are kept" + (cities.length ? " (hidden: " + cities.join(", ") + ")" : ""));
    check(!strangers.length, "samples: names, places and ZIP codes the petition never gave are hidden" + (strangers.length ? " (left: " + strangers.join(", ") + ")" : ""));
    const gun = texts.find((x) => x.includes("handgun")) || "";
    check(gun.startsWith("[RESPONDENT] pulled") && gun.includes("argument and threatened") && gun.includes("responded and arrested"),
      "samples: a list of owners does not turn \"and\" into a name, and the respondent stays [RESPONDENT] (got: " + gun + ")");
    check(made > 0 && !kept.length, "samples: " + made + " hidden-name examples keep none of their filing's identifying values" + (kept.length ? " (kept: " + [...new Set(kept)].join(", ") + ")" : ""));
  }

  /* 9. The security levels demo (db/demo.sql), on the sample filings, as the page calls it: not signed in. */
  if (loaded) {
    await sdb.exec("reset role"); await sdb.query("select set_config('request.jwt.claims', '', false)");
    /* An example not made by demo.sql, and a filing that is not one of the ten, must never come out. */
    await sdb.query("insert into redacted_samples (question_id, route, week, value, reviewed, reviewed_by) values ('inc.what', 'guided', '2026-11-02', 'NOT-A-DEMO-EXAMPLE', true, 'someone')");
    const other = (await sdb.query("insert into filings (filing_number, county, route, status, submitted_at, is_sample) values ('49D01-2611-PO-123456', 'Marion', 'guided', 'queued', now(), true) returning id")).rows[0].id;
    await sdb.query("insert into answer_text (filing_id, question_id, record_no, value) values ($1, 'pfirst', 0, 'Notademo')", [other]);
    let demoOk = true;
    try { await sdb.exec(fs.readFileSync(path.join(DB, "demo.sql"), "utf8")); await sdb.exec(fs.readFileSync(path.join(DB, "demo.sql"), "utf8")); }
    catch (e) { demoOk = false; check(false, "demo.sql loads, and again on top (" + e.message + ")"); }
    if (demoOk) {
      check(true, "demo.sql loads, and again on top");
      const anon = async (sql, args) => {
        await sdb.exec("set role anon");
        try { return (await sdb.query(sql, args)).rows; } catch (e) { return { denied: e.message }; } finally { await sdb.exec("reset role"); }
      };
      const field = async (f, lv, filing) => {
        const r = await anon("select * from demo_field($1, $2, $3) as line", [f, lv, filing || null]);
        return denied(r) ? r : r.map((x) => x.line);
      };
      const F1 = "02D01-2611-PO-900001";
      const fl = await anon("select id, level from demo_fields order by sort");
      check(!denied(fl) && fl.length > 0 && ["1", "2", "3"].every((n) => fl.some((x) => String(x.level) === n)), "demo: anyone reads the field list, with fields at every level");
      check(!denied(fl) && Object.keys(fl[0]).sort().join() === "id,level", "demo: the field list itself holds no values");
      /* Each level refuses fields above it. */
      for (const [f, lv] of [["ex_what", 1], ["pname", 1], ["pname", 2], ["phome", 2]])
        check(denied(await field(f, lv, F1)) && /Level \d only/.test((await field(f, lv, F1)).denied), "demo: level " + lv + " cannot read " + f);
      check(denied(await field("filings", 0)) && denied(await field("filings", 4)), "demo: only levels 1 to 3");
      check(denied(await anon("select count(*) from redacted_samples")) && denied(await anon("select count(*) from answer_text")), "demo: the tables themselves stay closed");
      /* Level 1: counts. No runs yet, until usability_runs has some. */
      check((await field("filings", 1)).join() === "10", "demo level 1: 10 sample filings (the extra filing is not counted)");
      check((await field("completion", 1)).join() === "No runs yet" && (await field("stops", 3)).join() === "No runs yet", "demo level 1: 'No runs yet' when usability_runs is empty");
      const orders = await field("orders", 1);
      check(!denied(orders) && orders.length === 4 && orders.every((l) => /: (fewer than 10, hidden|0 of 10|10 of 10)$/.test(l)), "demo level 1: kind of order keeps the fewer-than-10 rule (" + orders.join(" | ") + ")");
      const relief = await field("relief", 1);
      check(!denied(relief) && relief[0] === "No harassing, contacting, or communicating with me: 10 of 10" && /other orders: fewer than 10 filings each, hidden$/.test(relief[relief.length - 1]), "demo level 1: most-requested orders shows only counts of 10 or more");
      await sdb.query("select record_usability_run(true, 'county', 'submitted', 540, 2, 160, 'automated', 900)");
      await sdb.query("select record_usability_run(false, 'county', 'inc', 200, 0, 0, 'person', 0)");
      check((await field("completion", 1)).join() === "50% (1 of 2 runs finished)", "demo level 1: completion rate from Monal's runs (" + (await field("completion", 1)).join() + ")");
      check((await field("avg_time", 1)).join() === "9.0 minutes (540 seconds)" && (await field("avg_words", 1)).join() === "80 words", "demo level 1: average time and words from the runs");
      check((await field("stops", 1)).join() === "Tell the court what happened, one incident at a time.: 1", "demo level 1: where unfinished runs stopped (" + (await field("stops", 1)).join() + ")");
      await sdb.query("delete from usability_runs");
      /* Level 2: only examples demo.sql made and checked; none keeps a sample filing's names. */
      const ex = await field("ex_what", 2);
      check(!denied(ex) && ex.length >= 10 && !ex.includes("NOT-A-DEMO-EXAMPLE"), "demo level 2: shows the demo's checked examples only (" + (denied(ex) ? ex.denied : ex.length) + ")");
      const names = (await sdb.query("select value from answer_text where question_id in ('pfirst', 'plast', 'rfirst', 'rlast') union select value from confidential_text where question_id in ('npPeople.name')")).rows.map((r) => r.value);
      const leaked = names.filter((n) => ex.some((l) => l.includes(n)));
      check(!leaked.length && ex.some((l) => l.includes("[RESPONDENT]")), "demo level 2: no full name of a sample filing appears" + (leaked.length ? " (" + leaked.join(", ") + ")" : ""));
      /* Level 3: one sample filing, the confidential form included; no other filing. */
      check((await field("pname", 3, F1)).join() === "Maya Lin Carter" && (await field("phome", 3, F1)).join() === "1420 Maple Crest Ln, Fort Wayne, Indiana, 46805" && (await field("raddr", 3, F1)).join() === "815 Birchwood Ct, Apt 3B, Fort Wayne, Indiana, 46815", "demo level 3: the full petition, confidential answers included");
      check((await field("inc_what", 3, F1)).length === 2 && (await field("inc_what", 3, F1))[0].startsWith("Incident 1: "), "demo level 3: incidents numbered");
      check(denied(await field("pname", 3, "49D01-2611-PO-123456")), "demo level 3: a filing that is not one of the ten is refused, even marked as a sample");
      check((await field("filings", 3)).join() === "10", "demo: a higher level also reads the fields below it");
    }
  }

  /* 7. Reset and load again, as on a Supabase project that already has the schema. */
  if (loaded) {
    await sdb.exec("reset role"); await sdb.query("select set_config('request.jwt.claims', '', false)");
    await sdb.exec(fs.readFileSync(path.join(DB, "reset.sql"), "utf8"));
    const left = (await sdb.query("select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname in ('public', 'private')")).rows.map((r) => r.relname);
    check(!left.length, "reset.sql leaves no table, view or index behind" + (left.length ? " (left: " + left.join(", ") + ")" : ""));
    let again = true;
    try { for (const f of ["schema.sql", "catalog.sql", "words.sql", "storage.sql", "samples.sql", "demo.sql"]) await sdb.exec(fs.readFileSync(path.join(DB, f), "utf8")); }
    catch (e) { again = false; check(false, "everything loads again after reset.sql (" + e.message + ")"); }
    if (again) check(Number((await sdb.query("select count(*) from filings")).rows[0].count) === 10, "everything loads again after reset.sql");
  }

  console.log(fails ? fails + " database check(s) failed" : "all database checks pass");
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.log("FAIL " + e.message); process.exit(1); });
