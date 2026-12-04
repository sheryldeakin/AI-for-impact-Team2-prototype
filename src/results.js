/* Sends what happened on each page of a finished petition to the class database (db/schema.sql,
   table form_quality): for each page, whether it was answered, answered and marked "not sure",
   marked "I don't know yet", skipped, left blank, or never shown, and whether a requirement on it
   was unmet. Nothing a person typed or chose is in what is sent: a row is a page's id and one of
   those words. The statistics the court staff see are counts of these rows.

   The database lets a signed-in petitioner write to a filing of their own that has not been sent
   yet. This page has no accounts, so it asks the database for a sign-in with no name, email or
   password (Supabase's anonymous sign-in), opens a filing with a made-up number, writes the rows,
   marks the filing sent, and signs out. If any step fails the person sees nothing and loses
   nothing: send() never throws, it reports. */
(function (root) {
  "use strict";
  var RESULTS = ["answered", "not_sure", "blank", "dont_know", "skipped", "not_shown"];

  /* Only these three things about a page may leave: its id, one word from RESULTS, and yes or no. */
  function clean(rows) {
    return (rows || []).filter(function (r) { return r && typeof r.step_id === "string" && RESULTS.indexOf(r.result) >= 0; })
      .map(function (r) { return { step_id: r.step_id, result: r.result, failed_check: !!r.failed_check }; });
  }
  function number(now) {
    var t = (now || new Date()).toISOString().replace(/[^0-9]/g, "").slice(2, 14);
    return "WEB-" + t + "-" + Math.random().toString(36).slice(2, 8).toUpperCase();
  }
  function fail(r, what) { if (r && r.error) throw new Error(what + ": " + (r.error.message || r.error)); return r; }

  function send(opts) {
    var cfg = opts.config || {}, lib = opts.lib, rows = clean(opts.rows), now = opts.now || new Date();
    if (!opts.on) return Promise.resolve({ sent: false, why: "sending is switched off" });
    if (!lib || !lib.createClient || !cfg.url || !cfg.anonKey) return Promise.resolve({ sent: false, why: "no database is set up for this page" });
    if (!rows.length) return Promise.resolve({ sent: false, why: "there is nothing to send" });
    var c, id;
    try { c = lib.createClient(cfg.url, cfg.anonKey, { auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false } }); }
    catch (e) { return Promise.resolve({ sent: false, why: String(e.message || e) }); }
    return Promise.resolve()
      .then(function () { return c.auth.signInAnonymously(); })
      .then(function (r) { fail(r, "could not sign in without an account"); return c.from("filings").insert({ filing_number: number(now), route: "guided" }).select("id").single(); })
      .then(function (r) { fail(r, "could not open a filing"); id = r.data.id; return c.from("form_quality").insert(rows.map(function (x) { return { filing_id: id, step_id: x.step_id, result: x.result, failed_check: x.failed_check }; })); })
      .then(function (r) { fail(r, "could not write the page results"); return c.from("filings").update({ submitted_at: now.toISOString() }).eq("id", id); })
      .then(function (r) { fail(r, "could not mark the filing sent"); return c.auth.signOut(); })
      .then(function () { return { sent: true, pages: rows.length }; })
      .catch(function (e) { return { sent: false, why: String(e && e.message || e) }; });
  }

  var api = { send: send, clean: clean, RESULTS: RESULTS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.RESULTS = api;
})(typeof window !== "undefined" ? window : globalThis);
