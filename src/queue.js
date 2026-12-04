/* The clerk's filing queue, read from the class's Supabase database (db/schema.sql) through
   demo_queue(): the sample filings that have been sent, oldest first, with their number, county,
   status and time sent. Nothing else about a filing, and no real (non-sample) filing, can be read
   this way, so the demo clerk needs no account.

   The panel is hidden when the page has no anon key (src/supabase-config.json), and in the
   demo-control mode (?controls=1) the browser tests use. */
(function (root) {
  "use strict";

  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  var STATUS = { queued: "Waiting for review", reviewing: "Being reviewed", returned: "Returned for a fix", fixed: "Fixed, waiting again",
    with_judge: "With the judge", decided: "Decided", withdrawn: "Withdrawn" };

  function create(opts) {
    var el = opts.root, cfg = opts.config || {}, lib = root.supabase;
    var on = !!(el && cfg.url && cfg.anonKey && lib && lib.createClient && !opts.off);
    if (el) el.hidden = !on;
    if (!on) return { on: false, load: function () {} };
    var client = lib.createClient(cfg.url, cfg.anonKey, { auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false } });
    var rows = null, msg = "";

    function fmt(iso) { return iso ? new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : ""; }
    function render() {
      var h = '<h2 class="q-h">Filing queue</h2><p class="sub">Sample filings sent to the court, oldest first. <button type="button" class="link" data-q="load">Refresh</button></p>';
      if (msg) h += '<p class="q-msg" role="alert">' + esc(msg) + "</p>";
      else if (rows === null) h += '<p class="sub">Loading…</p>';
      else if (!rows.length) h += '<p class="sub">No filings are waiting.</p>';
      else h += '<div class="q-wrap" tabindex="0" role="region" aria-label="Filing queue"><table class="q-table"><thead><tr><th scope="col">Filing</th><th scope="col">County</th><th scope="col">Status</th><th scope="col">Sent</th></tr></thead><tbody>' +
        rows.map(function (r) {
          return "<tr><th scope=\"row\">" + esc(r.filing_number) + "</th><td>" + esc(r.county) + "</td><td>" + esc(STATUS[r.status] || r.status) + "</td><td>" + esc(fmt(r.submitted_at)) + "</td></tr>";
        }).join("") + "</tbody></table></div>";
      el.innerHTML = h;
    }
    async function load() {
      rows = null; msg = ""; render();
      try {
        var r = await client.rpc("demo_queue");
        if (r.error) msg = "Could not read the queue: " + r.error.message; else rows = r.data || [];
      } catch (e) { msg = "Could not read the queue: " + e.message; }
      render();
    }
    el.addEventListener("click", function (e) { if (e.target.closest("[data-q='load']")) load(); });
    render();
    return { on: true, load: load };
  }

  root.QUEUE = { create: create };
})(window);
