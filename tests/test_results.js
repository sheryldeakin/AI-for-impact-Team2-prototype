// What results.js sends to the database, checked against a stand-in for the database library.
//   node tests/test_results.js     exits 1 on any fault
// It never sends when switched off or when no database is set up; when on it signs in without an account,
// opens a filing, writes one row per page, marks the filing sent and signs out, in that order; a row carries
// a page id, one of six words and yes or no, and nothing else whatever it was handed; a failure at any step
// is reported and never thrown; and the six words are the ones db/schema.sql accepts.
const fs = require("fs"), path = require("path");
const R = require("../src/results.js");
let faults = 0;
function check(ok, what) { console.log((ok ? "ok    " : "FAIL  ") + what); if (!ok) faults++; }

function fake(failAt) {
  const log = [];
  const res = (name, data) => (failAt === name ? { error: { message: name + " refused" } } : { data: data || null, error: null });
  const client = {
    auth: { signInAnonymously: async () => { log.push(["signin"]); return res("signin"); }, signOut: async () => { log.push(["signout"]); return {}; } },
    from: (table) => ({
      insert: (rows) => {
        log.push(["insert", table, rows]);
        if (table === "filings") return { select: () => ({ single: async () => res("filing", { id: "F1" }) }) };
        return Promise.resolve(res("rows"));
      },
      update: (v) => ({ eq: async (k, id) => { log.push(["update", table, v, k, id]); return res("mark"); } })
    })
  };
  return { log, lib: { createClient: (url, key, o) => { log.push(["client", url, key, o]); return client; } } };
}
const cfg = { url: "https://example.invalid", anonKey: "sb_publishable_test" };
const rows = [
  { step_id: "county", result: "not_sure", failed_check: false, typed: "Allen", answer: "SECRET-ANSWER" },
  { step_id: "court", result: "dont_know", failed_check: 0 },
  { step_id: "pubEmail", result: "skipped", failed_check: false },
  { step_id: "rname", result: "blank", failed_check: true },
  { step_id: "conv", result: "not_shown", failed_check: false },
  { step_id: "pname", result: "answered", failed_check: false },
  { step_id: "bad", result: "maybe", failed_check: false },
  { result: "answered" }
];

(async () => {
  let f = fake();
  let out = await R.send({ on: false, lib: f.lib, config: cfg, rows });
  check(out.sent === false && f.log.length === 0, "switched off: nothing is sent and the database is not contacted");
  f = fake();
  out = await R.send({ on: true, lib: f.lib, config: {}, rows });
  check(out.sent === false && f.log.length === 0, "no database set up: nothing is sent");
  f = fake();
  out = await R.send({ on: true, lib: f.lib, config: cfg, rows: [] });
  check(out.sent === false && f.log.length === 0, "nothing to send: the database is not contacted");

  f = fake();
  out = await R.send({ on: true, lib: f.lib, config: cfg, rows, now: new Date("2026-12-03T20:00:00Z") });
  const order = f.log.map((x) => x[0] + (x[1] && typeof x[1] === "string" && x[0] !== "client" ? ":" + x[1] : ""));
  check(out.sent === true && out.pages === 6, "switched on: reports 6 pages sent (the two malformed rows are dropped)");
  check(JSON.stringify(order) === JSON.stringify(["client", "signin", "insert:filings", "insert:form_quality", "update:filings", "signout"]), "order: sign in, open a filing, write the rows, mark it sent, sign out (got " + order.join(", ") + ")");
  const filing = f.log.find((x) => x[0] === "insert" && x[1] === "filings")[2];
  check(JSON.stringify(Object.keys(filing).sort()) === JSON.stringify(["filing_number", "route"]) && filing.route === "guided" && /^WEB-\d{12}-[A-Z0-9]+$/.test(filing.filing_number), "the filing carries a made-up number and its route, and nothing else");
  const sent = f.log.find((x) => x[0] === "insert" && x[1] === "form_quality")[2];
  check(sent.every((r) => JSON.stringify(Object.keys(r).sort()) === JSON.stringify(["failed_check", "filing_id", "result", "step_id"])), "each row is a filing id, a page id, a result and yes or no, and nothing else");
  check(!JSON.stringify(f.log).includes("Allen") && !JSON.stringify(f.log).includes("SECRET-ANSWER"), "nothing typed leaves, even when it is handed in beside a row");
  check(sent.map((r) => r.result).join(",") === "not_sure,dont_know,skipped,blank,not_shown,answered", "not sure, don't know, skipped, blank, not shown and answered each go as their own word");
  check(sent.every((r) => typeof r.failed_check === "boolean") && sent[3].failed_check === true, "the unmet-requirement mark is yes or no");
  const mark = f.log.find((x) => x[0] === "update");
  check(mark[2].submitted_at === "2026-12-03T20:00:00.000Z" && mark[4] === "F1", "the filing is marked sent after its rows are written");
  const o = f.log[0][3];
  check(o.auth.persistSession === false, "the sign-in is not kept in the browser");

  for (const step of ["signin", "filing", "rows", "mark"]) {
    f = fake(step);
    let threw = false, r;
    try { r = await R.send({ on: true, lib: f.lib, config: cfg, rows }); } catch (e) { threw = true; }
    check(!threw && r.sent === false && /refused/.test(r.why), "a failure at \"" + step + "\" is reported, not thrown (" + (r && r.why) + ")");
  }
  f = fake("signin");
  await R.send({ on: true, lib: f.lib, config: cfg, rows });
  check(!f.log.some((x) => x[0] === "insert"), "if the sign-in is refused, nothing is written");

  const schema = fs.readFileSync(path.join(__dirname, "..", "db", "schema.sql"), "utf8");
  const m = /result\s+text not null check \(result in \(([^)]*)\)\)/.exec(schema);
  const allowed = m ? m[1].split(",").map((s) => s.trim().replace(/'/g, "")).sort() : [];
  check(JSON.stringify(allowed) === JSON.stringify(R.RESULTS.slice().sort()), "the six words are exactly the ones the database accepts (" + allowed.join(", ") + ")");

  console.log(faults + " fault(s)");
  process.exit(faults ? 1 : 0);
})();
