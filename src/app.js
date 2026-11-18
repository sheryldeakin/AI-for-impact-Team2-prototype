/* The page: three views of one filing, and one guide.

   Prepare is the filer's petition. Track is where the filing is. Clerk review is the court
   staff side. Submitting a petition creates the filing; what the clerk does appears on Track.

   The guide is the only thing here that talks. It reads stored questions and stored quotations
   (catalog.js), decides what to show with the router (guide.js), and draws it. It receives the
   current view and stage or step as a label and nothing else: it is never handed the filer's
   answers, and it holds no reference to the form or the filing. */
(function () {
  "use strict";
  var REG = JSON.parse(document.getElementById("register").textContent);
  var URLS = JSON.parse(document.getElementById("petition-urls").textContent);
  var D = window.TRACKER_DATA, PET = window.PETITION3, esc = TRACKER.esc, LOOKUP = window.TRACKER_LOOKUP;
  var built = CATALOG.build({ register: REG, trackerAsk: window.TRACKER_ASK, clerkAsk: window.CLERK_ASK, petition: PET, petitionUrls: URLS, terms: TERMS });
  var SRC = built.sources, CAT = built.catalog;

  var BYROW = {}; REG.entries.forEach(function (e) { e.rows.forEach(function (r) { (BYROW[r] = BYROW[r] || []).push(e); }); });
  var NONE = {}; REG.no_published_source.forEach(function (n) { NONE[n.row] = n.note; });

  var REFUSAL = "I can’t choose for you, tell you what to write, or say how the judge will decide. That choice is yours, and the clerk can’t make it for you either. I can show you what the documents say about each option.";
  var NOANS = "The court documents I can quote don’t answer that question. These people can:";
  var CONTACTS = PET.CONTACTS;
  var LEAD = { "E-filing user guide": "The e-filing guide says:", "Trial Rule 88": "Trial Rule 88 says:", "Deskbook": "The deskbook says:" };

  function smart(s) { return s.replace(/(^|[\s(\[—-])"/g, "$1“").replace(/"/g, "”").replace(/(^|[\s(\[])'/g, "$1‘").replace(/'/g, "’"); }
  function norm(s) { return String(s).replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, " ").trim(); }
  function isTrackerId(id) { return id.indexOf("P:") !== 0; }

  /* ---- views ---- */
  var view = "prep", prep, trk, filing, clerk, dash, wired = false, LOG = {};
  var VIEWS = ["prep", "track", "clerk", "dash"];
  var metrics = METRICS.create();
  var layout = document.querySelector(".layout"), logEl = document.getElementById("log"), suggEl = document.getElementById("sugg"), draft = document.getElementById("draft");
  var mobile = window.matchMedia("(max-width:1000px)");
  function setOpen(open) { layout.classList.toggle("collapsed", !open); if (open && mobile.matches) draft.focus(); }
  setOpen(!mobile.matches);
  if (mobile.addEventListener) mobile.addEventListener("change", function () { setOpen(!mobile.matches); });

  function scope() {
    if (view === "prep") return "prep:" + prep.current().section;
    if (view === "clerk" || view === "dash") return "clerk:1";
    return "track:" + trk.stage();
  }
  function label() {
    if (view === "prep") return "Petition · " + PET.SECTIONS[prep.current().section];
    if (view === "clerk") return "Court staff · Clerk review";
    if (view === "dash") return "Court staff · Dashboard";
    return "Stage " + trk.stage() + " of 9 · " + D.STAGES[trk.stage() - 1].n;
  }
  function show(which) {
    view = which;
    VIEWS.forEach(function (v) {
      document.getElementById("view-" + v).hidden = v !== which;
      document.getElementById("tab-" + v).setAttribute("aria-selected", String(v === which));
    });
    if (which === "clerk") clerk.render();
    if (which === "prep") countPart(); else metrics.pause();
    if (which === "dash") dash.render();
    if (which === "track") drawExtras();
    drawLog();
    window.scrollTo(0, 0);
  }
  VIEWS.forEach(function (v) { document.getElementById("tab-" + v).addEventListener("click", function () { show(v); }); });

  /* ---- counts for the dashboard (metrics.js). Which part the filer is on, and presses of the help,
     Back and "I don't know yet" buttons. Nothing typed is read. ---- */
  var prepRoot = document.getElementById("prep-root");
  function countPart() {
    var k = prepRoot.querySelector(".kicker"), m = k && /Part (\d+) of/.exec(k.textContent);
    if (m && view === "prep" && !document.documentElement.classList.contains("at-home")) metrics.part(+m[1] - 1);
  }
  new MutationObserver(countPart).observe(prepRoot, { childList: true, subtree: true });
  prepRoot.addEventListener("click", function (e) {
    var t = e.target.closest ? e.target.closest("[data-nav], .help") : null;
    if (!t) return;
    var nav = t.getAttribute("data-nav"), title = document.getElementById("st-t");
    if (nav === "unknown") metrics.unknown(title ? title.textContent.trim() : "A question");
    else if (nav === "back") metrics.back();
    else if (!nav) metrics.help();
  }, true);

  /* ---- drawing answers ---- */
  function bubble(inner) { return '<div class="msg"><div class="ava" aria-hidden="true">?</div><div class="bub">' + inner + "</div></div>"; }
  function cite(id) { var s = SRC[id]; return '<span class="cite"><a href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(s.doc) + ", " + esc(s.where) + "</a></span>"; }
  /* Words the court defines get a ? button the first time they appear in an answer (terms.js). */
  var SEEN = {};
  function quoteCard(id, text) { return '<div class="qc"><span>“' + TERMS.mark(smart(text), esc, SEEN) + "”</span>" + cite(id) + "</div>"; }
  /* A word with no definition in the documents we hold: say so, and name who can answer. */
  function noDefinition() {
    return "<span>" + TERMS.NODEF + "</span>" + CONTACTS.map(function (c) { return '<div class="contact"><b>' + esc(c.l) + "</b><span>" + esc(c.d) + "</span></div>"; }).join("");
  }
  /* The petition's answers show every quotation they hold, as they always did. */
  function cards(ids) {
    return ids.map(function (id) { return SRC[id].quotes.map(function (q) { return quoteCard(id, q); }).join(""); }).join("");
  }
  function lead(id) { return LEAD[SRC[id].doc] || "The court documents say:"; }

  /* Quotations for these sources other than the ones already shown. */
  function restOf(ids, shown) {
    var out = [], seen = shown.map(norm);
    ids.forEach(function (id) {
      SRC[id].quotes.forEach(function (q) {
        var n = norm(q);
        if (seen.some(function (s) { return n.indexOf(s) >= 0; })) return;
        out.push({ id: id, text: q });
      });
    });
    return out;
  }
  function limitLines(ids) {
    return ids.filter(function (id) { return SRC[id].limits; }).map(function (id) { return smart(SRC[id].limits).replace(/\s*\(see S\d{2}\)/g, ""); });
  }
  /* Follow-up questions offered under a short answer, in place of extra material in it. */
  function followChips(ids, shown, shownId) {
    var rest = restOf(ids, shown), lim = limitLines([shownId]), h = "";
    if (rest.length) h += '<button class="chip" type="button" data-follow="more" data-ids="' + esc(JSON.stringify(ids)) + '" data-shown="' + esc(JSON.stringify(shown)) + '">More from the documents (' + rest.length + ")</button>";
    if (lim.length) h += '<button class="chip" type="button" data-follow="limits" data-ids="' + esc(JSON.stringify([shownId])) + '">What does this not say?</button>';
    return h ? '<div class="chips">' + h + "</div>" : "";
  }

  function rowAnswer(en) {
    var ents = BYROW[en.row] || [], items = LOOKUP.answers[en.row] || [];
    if (!ents.length || !items.length) return '<span class="flag">No published document we hold explains this</span><span>' + esc(smart(NONE[en.row] || "")) + "</span>";
    var it = items[0];
    return "<span>" + lead(it.id) + "</span>" + quoteCard(it.id, it.quote) + followChips(ents.map(function (e) { return e.id; }), [it.quote], it.id);
  }
  function entryAnswer(entry) {
    if (entry.nodef) return noDefinition();
    if (!isTrackerId(entry.refs[0])) return "<span>" + esc(entry.intro) + "</span>" + cards(entry.refs);
    var first = entry.refs[0], text = SRC[first].quotes[0];
    return "<span>" + lead(first) + "</span>" + quoteCard(first, text) + followChips(entry.refs, [text], first);
  }
  function chips(list) {
    return '<div class="chips">' + list.map(function (a) { return '<button class="chip" type="button" data-ask="' + esc(a.id) + '">' + esc(a.q) + "</button>"; }).join("") + "</div>";
  }
  function offered() { var sc = scope(); return CAT.filter(function (e) { return e.scope === sc; }); }

  function drawLog() {
    var sc = scope(), log = LOG[sc] || [], here = offered();
    document.getElementById("g-sub").textContent = "Helping with: " + label();
    var intro = view === "prep"
      ? "Tap a <b>?</b> button under a question, or <b>Explain</b> next to an option, and I’ll show the sentence the court’s form or instructions use, with the page. I can’t see your answers, fill anything in, or tell you what to choose."
      : (view === "clerk" || view === "dash")
        ? "Ask what the rules say about reviewing a filing. I quote the rule or the deskbook and name the page. I can’t tell you whether to return a filing."
        : "Tap <b>What is this?</b> next to anything on the tracker and I’ll show the sentence in the court’s own documents that explains it. I can’t see your case, and I can’t tell you what will happen.";
    var h = '<span class="ctx">' + esc(label()) + "</span>" + bubble("<span>" + intro + "</span>");
    log.forEach(function (en) {
      SEEN = {};
      h += '<div class="me">' + esc(en.q) + "</div>";
      if (en.pending) { h += '<div class="msg"><div class="ava" aria-hidden="true">?</div><div class="dots" role="status" aria-label="Looking it up"><span></span><span></span><span></span></div></div>'; return; }
      if (en.kind === "row") h += bubble(rowAnswer(en));
      else if (en.kind === "quote") h += bubble("<span>The form says:</span>" + cards(["P:" + en.key]));
      else if (en.kind === "answer") h += bubble(entryAnswer(en.entry));
      else if (en.kind === "more") h += bubble("<span>More from the documents:</span>" + restOf(en.ids, en.shown).map(function (r) { return quoteCard(r.id, r.text); }).join(""));
      else if (en.kind === "limits") h += bubble("<span>What this source does not say:</span>" + limitLines(en.ids).map(function (l) { return "<span>" + esc(l) + "</span>"; }).join(""));
      else if (en.kind === "nosource") h += bubble('<span class="flag">No published document we hold explains this</span><span>' + esc(smart(NONE[en.entry.none] || "The passages we hold set no time for this.")) + "</span><span>Your county clerk’s office can tell you where your filing is.</span>");
      else if (en.kind === "refusal") h += bubble("<span>" + REFUSAL + "</span>" + (view === "prep" ? cards(["P:clerk"]) : "") + chips(here.filter(function (a) { return !a.refuse; })));
      else h += bubble("<span>" + NOANS + "</span>" + CONTACTS.map(function (c) { return '<div class="contact"><b>' + esc(c.l) + "</b><span>" + esc(c.d) + "</span></div>"; }).join(""));
    });
    logEl.innerHTML = h; logEl.scrollTop = logEl.scrollHeight;
    var unasked = here.filter(function (a) { return !log.some(function (e) { return e.q === a.q; }); });
    suggEl.innerHTML = unasked.map(function (a) { return '<button class="chip" type="button" data-ask="' + esc(a.id) + '">' + esc(a.q) + "</button>"; }).join("");
    suggEl.hidden = !unasked.length;
  }
  function push(entry) {
    var sc = scope(); entry.pending = true;
    (LOG[sc] = LOG[sc] || []).push(entry); drawLog();
    setTimeout(function () { entry.pending = false; drawLog(); }, 650);
  }
  function kindOf(e) { return e.refuse ? "refusal" : (e.none ? "nosource" : "answer"); }
  /* A tapped ? or a typed "what does ... mean": the court's own sentence for the word, or the plain statement that there is none. */
  function askTerm(t) {
    var o = TERMS.ask(t);
    push({ q: o.q, kind: "answer", entry: o.nodef ? { q: o.q, nodef: true, refs: [] } : { q: o.q, intro: o.intro, refs: o.quotes.map(function (k) { return "P:" + k; }) } });
    setOpen(true);
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-term]");
    if (b) { e.preventDefault(); var t = TERMS.byId(b.dataset.term); if (t) askTerm(t); }
  });

  function sendTyped() {
    var t = draft.value.trim(); if (!t) return; draft.value = "";
    var r = GUIDE.route(t, CAT, { scope: scope() });
    if (r.kind === "none") { var tm = TERMS.typed(t); if (tm) { askTerm(tm); return; } }
    push({ q: t, kind: r.kind, entry: r.entry });
  }
  document.getElementById("sendbtn").addEventListener("click", sendTyped);
  draft.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); sendTyped(); } });
  document.getElementById("g-close").addEventListener("click", function () { setOpen(false); });
  document.getElementById("rail").addEventListener("click", function () { setOpen(true); });
  document.getElementById("fab").addEventListener("click", function () { setOpen(true); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && mobile.matches && !layout.classList.contains("collapsed")) setOpen(false); });
  document.addEventListener("click", function (e) {
    var f = e.target.closest("[data-follow]");
    if (f) {
      var ids = JSON.parse(f.dataset.ids);
      push({ q: f.textContent.replace(/\s*\(\d+\)$/, ""), kind: f.dataset.follow, ids: ids, shown: f.dataset.shown ? JSON.parse(f.dataset.shown) : [] });
      return;
    }
    var c = e.target.closest("[data-ask]");
    if (c) { var en = CAT.filter(function (x) { return x.id === c.dataset.ask; })[0]; if (en) push({ q: en.q, kind: kindOf(en), entry: en }); }
  });

  /* ---- the filing, shared by Track and Clerk review ---- */
  function chosenChannels() {
    var a = prep.answers();
    return { email: a.notify === "yes" && a.notifyMethod === "email", text: a.notify === "yes" && a.notifyMethod === "text", call: false };
  }
  /* The sample filing has two gaps for the clerk page to find, the two the petition checks for the other person's details. */
  var SAMPLE_FLAGS = [
    { id: "s-id", title: "What is their date of birth?", text: "Without their date of birth or Social Security number, the order cannot be entered into the national registry.", level: "narrow" },
    { id: "s-addr", title: "What is their current address?", text: "Without their current address they may not be served.", level: "narrow" }
  ];
  function startFiling(prefs, flags) {
    wired = false;
    var scen = filing.start(prefs, flags);
    trk.addScenario("mine", scen);
    var sel = document.getElementById("scenario");
    if (!sel.querySelector("option[value='mine']")) {
      var opt = document.createElement("option"); opt.value = "mine"; opt.textContent = "Your filing";
      sel.insertBefore(opt, sel.firstChild);
    }
    wired = true;
    trk.show("mine");
  }
  function onFilingChange(uid) {
    if (uid === "U07") metrics.returned();
    if (!wired) return;
    trk.show("mine");
    drawExtras();
    if (view === "clerk") clerk.render();
    drawLog();
  }

  /* What the filer can do on Track once there is a filing: choose channels, fix a return, read what was sent. */
  var extras = document.getElementById("filer-extras");
  function fmtT(iso) { var d = new Date(iso); return d.toLocaleDateString("en-GB", { day: "numeric", month: "short" }) + ", " + d.toLocaleTimeString("en-GB", { hour: "numeric", minute: "2-digit" }); }
  function drawExtras() {
    var mine = filing && filing.exists() && document.getElementById("scenario").value === "mine";
    extras.hidden = !mine;
    if (!mine) { extras.innerHTML = ""; return; }
    var pr = filing.prefs(), u = filing.lastUid(), h = "";
    h += '<section class="card" aria-labelledby="ex-ch"><h2 id="ex-ch">How you hear about updates</h2>' +
      '<p class="note">The tracker page always shows every update. You can also be told by:</p><div class="opts">' +
      [["email", "Email", "to the private email you gave"], ["text", "Text message", "to the cell number you gave"], ["call", "Phone call", "an automated message to the cell number you gave"]].map(function (c) {
        return '<label class="opt' + (pr[c[0]] ? " on" : "") + '"><input type="checkbox" data-pref="' + c[0] + '"' + (pr[c[0]] ? " checked" : "") + "><span><b>" + c[1] + "</b><small>" + c[2] + "</small></span></label>";
      }).join("") + '</div><p class="note">Messages never say what your filing is about. A text or a call only says there is an update and where to see it.</p></section>';
    if (u === "U07" || u === "U08") {
      h += '<section class="card" aria-labelledby="ex-fix"><h2 id="ex-fix">What you can do now</h2><p>Fix what the clerk listed, then send the filing again. A filing fixed by the date on the notice keeps its original filing date.</p>' +
        '<button type="button" class="btn" data-fix="1">Send the fixed document</button></section>';
    }
    var box = filing.outbox();
    h += '<section class="card" aria-labelledby="ex-box"><h2 id="ex-box">Messages sent to you</h2>' + (box.length
      ? '<ol class="ob">' + box.slice().reverse().map(function (m) {
        return '<li><span class="ob-h"><b>' + (m.channel === "call" ? "Phone call" : m.channel === "text" ? "Text" : "Email") + "</b> · " + fmtT(m.t) + "</span>" + (m.subject ? "<i>Subject: " + esc(m.subject) + "</i>" : "") + "<span>" + esc(m.body) + "</span></li>";
      }).join("") + "</ol>"
      : '<p class="note">Nothing yet. Choose email, text or a phone call above and messages appear here as the court updates your filing.</p>') + "</section>";
    extras.innerHTML = h;
  }
  extras.addEventListener("change", function (e) {
    var p = e.target.dataset && e.target.dataset.pref; if (!p) return;
    filing.setPref(p, e.target.checked);
  });
  extras.addEventListener("click", function (e) {
    var b = e.target.closest("[data-fix]"); if (!b) return;
    var first = filing.scenario().events[0][1].slice(0, 10);
    filing.add("U09", { detail: "Counted as filed on the original date, " + esc(filing.fmtDate(first)) + "." });
  });
  document.getElementById("scenario").addEventListener("change", function () { drawExtras(); drawLog(); });

  /* ---- build the three views ---- */
  filing = FILING.create({ D: D, M: window.MESSAGES, onChange: onFilingChange });
  prep = PREPARE.create({
    P: PET,
    urls: URLS,
    icons: window.ICONS,
    onOpenGuide: function () { setOpen(true); draft.focus(); },
    root: document.getElementById("prep-root"),
    onAsk: function (o) { push({ q: o.q, kind: "answer", entry: o.nodef ? { q: o.q, nodef: true, refs: [] } : { q: o.q, intro: o.intro || "The court documents say:", refs: (o.quotes || []).map(function (k) { return "P:" + k; }) } }); setOpen(true); },
    onSection: function () { if (prep && view === "prep") drawLog(); },
    onSubmit: function () { var fl = prep.flags(), ch = chosenChannels(); metrics.sent(fl, ch); startFiling(ch, fl); show("track"); }
  });
  trk = TRACKER.create({
    D: D,
    onLookup: function (row, lbl, isTime) { push({ kind: "row", row: row, isTime: isTime, label: lbl, q: "What is this? " + (isTime ? "The time for “" + lbl + "”" : "“" + lbl + "”") }); setOpen(true); },
    onStage: function () { if (view === "track") drawLog(); }
  });
  clerk = CLERK.create({
    root: document.getElementById("clerk-root"),
    filing: filing,
    D: D,
    onSample: function () { startFiling({ email: true, text: true, call: false }, SAMPLE_FLAGS); clerk.render(); },
    onChange: function () {}
  });
  dash = DASHBOARD.create({ root: document.getElementById("dash-root"), metrics: metrics, sample: window.DASH_SAMPLE, parts: PET.PHASES });
  trk.reset();
  show("prep");

  /* ---- home page, sign-in and log out. There are no real accounts: the button on the sign-in
     page lets the demo in. Signing out returns to the home page and keeps the filing in memory,
     so a filing sent as the petitioner can be opened as the clerk and followed again afterward. ---- */
  var rootEl = document.documentElement, pendingRole = null;
  var ROLES = {
    filer: { who: "demo petitioner", title: "Sign in to your filing", sub: "Prepare a petition, or follow one you have sent.", go: "Continue as demo petitioner" },
    clerk: { who: "demo clerk", title: "Court staff sign in", sub: "Review filings and return them for correction.", go: "Continue as demo clerk" }
  };
  function part(id, on) { document.getElementById(id).hidden = !on; }
  function goHome() {
    rootEl.classList.remove("role-filer", "role-clerk");
    rootEl.classList.add("at-home");
    part("home", true); part("signin", false); part("bg", false);
    metrics.pause();
    window.scrollTo(0, 0);
  }
  /* The Background pages are public: reached from the home page, with no sign-in. */
  function showBackground(n) {
    part("home", false); part("signin", false); part("bg", true);
    Array.prototype.forEach.call(document.querySelectorAll(".bg-page"), function (p) { p.hidden = p.id !== "bg-" + n; });
    Array.prototype.forEach.call(document.querySelectorAll("#bg-nav [data-bg]"), function (b) {
      if (b.getAttribute("data-bg") === String(n)) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
    });
    window.scrollTo(0, 0);
    var h = document.querySelector("#bg-" + n + " h1");
    h.setAttribute("tabindex", "-1"); h.focus();
  }
  Array.prototype.forEach.call(document.querySelectorAll("[data-bg]"), function (b) {
    b.addEventListener("click", function () { showBackground(b.getAttribute("data-bg")); });
  });
  document.getElementById("bg-back").addEventListener("click", goHome);
  function askSignIn(r) {
    pendingRole = r;
    document.getElementById("si-t").textContent = ROLES[r].title;
    document.getElementById("si-sub").textContent = ROLES[r].sub;
    document.getElementById("si-go").textContent = ROLES[r].go;
    part("home", false); part("signin", true);
    window.scrollTo(0, 0);
    document.getElementById("si-go").focus();
  }
  function enter(r) {
    rootEl.classList.remove("at-home", "role-filer", "role-clerk");
    rootEl.classList.add("role-" + r);
    document.getElementById("who").textContent = "Signed in as " + ROLES[r].who;
    show(r === "clerk" ? "clerk" : (wired ? "track" : "prep"));
  }
  Array.prototype.forEach.call(document.querySelectorAll("[data-enter]"), function (b) {
    b.addEventListener("click", function () { askSignIn(b.getAttribute("data-enter")); });
  });
  document.getElementById("si-go").addEventListener("click", function () { enter(pendingRole); });
  document.getElementById("si-back").addEventListener("click", goHome);
  document.getElementById("logout").addEventListener("click", goHome);
  if (rootEl.classList.contains("at-home")) goHome();
  else document.getElementById("who").textContent = "Demo controls on";
})();
