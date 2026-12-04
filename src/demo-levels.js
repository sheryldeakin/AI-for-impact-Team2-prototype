/* The security levels demo, at the top of Clerk review. Made-up data: the ten sample filings in the
   class's Supabase database (db/demo.sql).

   A field belongs to a level (1 form stats, 2 hidden-name examples, 3 the full petition). With a
   level picked, every field at that level or below is fetched from the database and shown at once,
   with an open-eye button that hides it again, like a password field. A field above the level shows
   only dots and a crossed-out, blurred eye that cannot be clicked. Its value is never fetched, and
   lowering the level removes every value above it from the page, not just from view. So nothing
   the level may not see is ever in the page. The dots are fixed, not the length of the value.

   The panel is hidden when the page has no anon key, and in the modes the browser tests use. */
(function (root) {
  "use strict";

  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  var GROUPS = [
    { id: "stats", title: "Form stats", note: "Counts across all the sample filings. No answers." },
    { id: "examples", title: "Hidden-name examples", note: "Typed answers with names, addresses and dates replaced by labels." },
    { id: "petition", title: "Full petition", note: "Every answer on the chosen filing, the confidential form included." }
  ];
  var MASK = '<span class="dl-mask" aria-hidden="true">••••••••</span>';
  var EYE = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><circle cx="12" cy="12" r="3" fill="none" stroke="currentColor" stroke-width="2"/></svg>';
  var EYE_OFF = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><circle cx="12" cy="12" r="3" fill="none" stroke="currentColor" stroke-width="2"/><line x1="3" y1="3" x2="21" y2="21" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';

  function create(opts) {
    var el = opts.root, cfg = opts.config || {}, lib = root.supabase;
    var on = !!(el && cfg.url && cfg.anonKey && lib && lib.createClient && !opts.off);
    if (el) el.hidden = !on;
    if (!on) return { on: false, load: function () {} };
    var client = lib.createClient(cfg.url, cfg.anonKey, { auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false } });
    var fields = null, filings = [], level = 1, filing = "", msg = "", loaded = false;
    var open = {};     /* field id -> true while its value is shown */
    var ask = 0;       /* bumped when the filing changes, so a late answer for the old filing is dropped */

    function petitionTitle() { return "Full petition" + (filing ? ": " + filing : ""); }
    function render() {
      var h = '<div class="dl-bar">' +
        '<label class="dl-pick">Security level <select data-dl="level">' +
        [1, 2, 3].map(function (n) { return '<option value="' + n + '"' + (n === level ? " selected" : "") + ">Level " + n + " Security</option>"; }).join("") +
        "</select></label>";
      if (filings.length) h += '<label class="dl-pick">Sample filing <select data-dl="filing">' +
        filings.map(function (f) { return '<option' + (f === filing ? " selected" : "") + ">" + esc(f) + "</option>"; }).join("") + "</select></label>";
      h += "</div>";
      if (msg) h += '<p class="q-msg" role="alert">' + esc(msg) + "</p>";
      else if (!fields) h += '<p class="sub">Loading…</p>';
      else GROUPS.forEach(function (g) {
        var fs = fields.filter(function (f) { return f.grp === g.id; });
        if (!fs.length) return;
        h += '<section class="dl-group"><h3 class="dl-gh">' + esc(g.id === "petition" ? petitionTitle() : g.title) + "</h3>" +
          '<p class="sub dl-note">' + esc(g.note) + '</p><ul class="dl-list">';
        fs.forEach(function (f) {
          h += '<li class="dl-row" data-field="' + esc(f.id) + '"><div class="dl-line"><span class="dl-label">' + esc(f.label) +
            (f.confidential ? ' <span class="dl-conf">Confidential form</span>' : "") + "</span>" +
            '<span class="dl-lv">Level ' + f.level + "</span>" +
            '<button type="button" class="dl-eye" data-dl="eye"></button></div>' +
            '<div class="dl-val" aria-live="polite">' + MASK + "</div></li>";
        });
        h += "</ul></section>";
      });
      el.innerHTML = h;
      if (fields) fields.forEach(paint);
    }

    function row(id) { return el.querySelector('.dl-row[data-field="' + id + '"]'); }
    /* The eye button of one field: open eye (shown, click to hide), crossed eye (hidden, click to
       show), or crossed and blurred (above the level, cannot be clicked). */
    function paint(f) {
      var r = row(f.id);
      if (!r) return;
      var b = r.querySelector(".dl-eye"), ok = f.level <= level, shown = !!open[f.id];
      b.innerHTML = ok && shown ? EYE : EYE_OFF;
      b.disabled = !ok;
      b.classList.toggle("is-locked", !ok);
      if (ok) {
        b.removeAttribute("aria-disabled"); b.removeAttribute("title");
        b.setAttribute("aria-pressed", shown ? "true" : "false");
        b.setAttribute("aria-label", (shown ? "Hide " : "Show ") + f.label);
      } else {
        b.setAttribute("aria-disabled", "true"); b.removeAttribute("aria-pressed");
        b.title = "Level " + f.level + " only";
        b.setAttribute("aria-label", f.label + ": hidden, Level " + f.level + " only");
      }
    }
    function hide(f) {
      delete open[f.id];
      var r = row(f.id);
      if (r) r.querySelector(".dl-val").innerHTML = MASK;
      paint(f);
    }
    async function show(f) {
      var r = row(f.id), mine = ask;
      if (!r || f.level > level) return;
      open[f.id] = true;
      paint(f);
      var box = r.querySelector(".dl-val");
      box.innerHTML = '<span class="sub">Loading…</span>';
      var lines, err = "";
      try {
        var res = await client.rpc("demo_field", { p_field: f.id, p_level: level, p_filing: f.grp === "petition" ? filing : null });
        if (res.error) err = res.error.message; else lines = res.data || [];
      } catch (e) { err = e.message; }
      /* The filing changed, the field was hidden, or the level went below it while loading: show nothing. */
      if (mine !== ask || !open[f.id] || f.level > level) return;
      box.innerHTML = err ? '<p class="q-msg">' + esc(err) + "</p>" :
        (lines.length ? '<ul class="dl-lines">' + lines.map(function (l) { return "<li>" + esc(l) + "</li>"; }).join("") + "</ul>" : '<p class="sub">Nothing to show.</p>');
    }
    /* Show every field the level allows that is not already shown. */
    function showAllowed(only) {
      fields.forEach(function (f) { if (f.level <= level && !open[f.id] && (!only || only(f))) show(f); });
    }

    async function load() {
      if (loaded) return;
      loaded = true; msg = ""; render();
      try {
        var a = await client.from("demo_fields").select("id, grp, level, label, confidential").order("sort");
        var b = await client.rpc("demo_queue");
        if (a.error) throw a.error;
        if (b.error) throw b.error;
        fields = a.data || [];
        filings = (b.data || []).map(function (r) { return r.filing_number; });
        filing = filings[0] || "";
      } catch (e) { msg = "Could not load the demo: " + e.message; loaded = false; }
      render();
      if (fields) showAllowed();
    }

    el.addEventListener("change", function (e) {
      var t = e.target.closest("[data-dl]");
      if (!t || !fields) return;
      if (t.getAttribute("data-dl") === "level") {
        level = Number(t.value);
        /* Values above the new level leave the page; everything the new level allows is shown. */
        fields.forEach(function (f) { if (f.level > level) hide(f); else paint(f); });
        showAllowed();
      } else {
        filing = t.value;
        ask++;
        el.querySelectorAll(".dl-gh").forEach(function (h) { if (h.textContent.indexOf("Full petition") === 0) h.textContent = petitionTitle(); });
        /* Answers from the previous filing leave the page; the new filing's are shown if allowed. */
        fields.forEach(function (f) { if (f.grp === "petition") hide(f); });
        showAllowed(function (f) { return f.grp === "petition"; });
      }
    });
    el.addEventListener("click", function (e) {
      var b = e.target.closest("[data-dl='eye']");
      if (!b || b.disabled || !fields) return;
      var id = b.closest(".dl-row").getAttribute("data-field");
      var f = fields.filter(function (x) { return x.id === id; })[0];
      if (!f || f.level > level) return;
      if (open[id]) hide(f); else show(f);
    });
    render();
    return { on: true, load: load };
  }

  root.DEMO_LEVELS = { create: create };
})(window);
