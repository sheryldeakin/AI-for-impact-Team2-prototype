/* The page: three views of one filing, and one guide.

   Prepare is the filer's petition. Track is where the filing is. Clerk review is the court
   staff side. Submitting a petition creates the filing; what the clerk does appears on Track.

   The guide is the only thing here that talks. It reads stored questions and stored quotations
   (catalog.js), decides what to show with the router (guide.js), and draws it. It receives the
   current view and stage or step as a label and nothing else: it is never handed the filer's
   answers, and it holds no reference to the form or the filing. */
(function () {
  "use strict";
  /* Whether a finished petition's page results (results.js) are sent to the class database. Off until
     three things are true: the page tells people it happens, the database has been reloaded with the
     current db/schema.sql, and the Supabase project allows sign-in without an account. */
  var SEND_PAGE_RESULTS = false;
  var REG = JSON.parse(document.getElementById("register").textContent);
  var URLS = JSON.parse(document.getElementById("petition-urls").textContent);
  var D = window.TRACKER_DATA, PET = window.PETITION3, esc = TRACKER.esc, LOOKUP = window.TRACKER_LOOKUP;
  var built = CATALOG.build({ register: REG, trackerAsk: window.TRACKER_ASK, clerkAsk: window.CLERK_ASK, petition: PET, petitionUrls: URLS, terms: TERMS });
  var SRC = built.sources, CAT = built.catalog;

  var BYROW = {}; REG.entries.forEach(function (e) { e.rows.forEach(function (r) { (BYROW[r] = BYROW[r] || []).push(e); }); });
  var NONE = {}; REG.no_published_source.forEach(function (n) { NONE[n.row] = n.note; });

  var REFUSAL = "I can’t choose for you, tell you what to write, or say how the judge will decide. That choice is yours, and the clerk can’t make it for you either. I can show you what the documents say about each option.";
  var NOANS = "The court documents I can quote don’t answer that question. These people can:";
  var HELP = PET.HELP;
  var LEAD = { "E-filing user guide": "The e-filing guide says:", "Trial Rule 88": "Trial Rule 88 says:", "Deskbook": "The deskbook says:" };

  function smart(s) { return s.replace(/(^|[\s(\[—-])"/g, "$1“").replace(/"/g, "”").replace(/(^|[\s(\[])'/g, "$1‘").replace(/'/g, "’"); }
  function norm(s) { return String(s).replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, " ").trim(); }
  function isTrackerId(id) { return id.indexOf("P:") !== 0; }

  /* ---- views ---- */
  var view = "prep", prep, trk, filing, clerk, dash, wired = false, LOG = {};
  var VIEWS = ["prep", "track", "clerk", "dash"];
  var metrics = METRICS.create();
  // Usability testing: Supabase integration
  var usabilityClient = null;

  var usabilityParams = new URLSearchParams(
    window.location.search
  );

  var usabilitySource =
  usabilityParams.get("source") === "automated"
  ? "automated"
  : "person";

  function getUsabilityClient() {
    if (!usabilityClient) {
      if (!window.supabase || !window.DB_CONFIG) {
        return null;
      }

      usabilityClient = window.supabase.createClient(
        window.DB_CONFIG.url,
        window.DB_CONFIG.anonKey,
        {
          auth: {
            persistSession: false,
            autoRefreshToken: false,
            detectSessionInUrl: false
          }
        }
      );
    }
    return usabilityClient;
  }

  // Calculate numerical incident statistics for one run.

  function usabilityIncidentStats() {
  var result = {
    incident_count: 0,
    incident_words: 0,
    incident_chars: 0
  };

  if (!prep) return result;

  var incidents = prep.answers().inc || [];

  incidents.forEach(function (incident) {
    var description = String(
      incident.what || ""
    ).trim();

    if (!description.length) return;

    result.incident_count += 1;
    result.incident_words +=
      description.split(/\s+/).length;
    result.incident_chars += description.length;
  });

  return result;
}

// Save one completed or incomplete usability run.
async function saveUsabilityRun(completed) {
  var run = metrics.currentRun();

  if (!run) return;

  // Do not record scripted application walkthroughs.
  if (usabilityParams.has("tour")) return;

  // Do not record the browser tests as people. They open the page in test mode (?controls=1), and until
  // 4 December 2026 each one that logged out, restarted or sent a petition saved a run marked "person".
  // A test that means to save a run says so with source=automated (tests/usability_page.py).
  if (usabilityParams.has("controls") && usabilitySource !== "automated") return;

  var validStep = function (id) {
    return PET.STEPS.some(function (step) {
      return step.id === id;
    });
  };

  if (!validStep(run.first_step_id) ||
      (!completed && !validStep(run.last_step_id))) {
    console.warn("Invalid usability step ID");
    return;
  }

  var incidentStats = usabilityIncidentStats();

  var payload = {
    completed: completed,
    first_step_id: run.first_step_id,
    last_step_id: completed
      ? "submitted"
      : run.last_step_id,
    seconds_spent: run.seconds_spent,
    incident_count: incidentStats.incident_count,
    incident_words: incidentStats.incident_words,
    incident_chars: incidentStats.incident_chars,
    source: usabilitySource
  };

  try {
    var client = getUsabilityClient();

    if (!client) {
      console.error("Supabase client unavailable");
      return;
    }

    var result = await client.rpc(
      "record_usability_run",
      payload
    );

    if (result.error) {
      console.error(
        "USABILITY DATABASE ERROR:",
        result.error.message
      );
      return;
    }

    console.log(
      "USABILITY RUN SAVED:",
      payload
    );

  } catch (error) {
    console.error(
      "USABILITY DATABASE ERROR:",
      error.message
    );
  }
}
  var layout = document.querySelector(".layout"), logEl = document.getElementById("log"), suggEl = document.getElementById("sugg"), draft = document.getElementById("draft");
  var mobile = window.matchMedia("(max-width:1000px)");
  function setOpen(open) { layout.classList.toggle("collapsed", !open); if (open && mobile.matches) draft.focus(); }
  setOpen(!mobile.matches);
  if (mobile.addEventListener) mobile.addEventListener("change", function () { setOpen(!mobile.matches && view !== "dash"); });

  /* The guide sticks to the top of the window, but at the top of the page the masthead and the tab row
     sit above it. Left at the full window height it ran past the bottom edge by their height, so the
     message box was off screen. Its height is the window less what is above it on screen. */
  var guideEl = document.getElementById("guide"), sizing = false;
  function sizeGuide() {
    sizing = false;
    var top = Math.max(0, layout.getBoundingClientRect().top);
    guideEl.style.setProperty("--guide-h", Math.max(320, window.innerHeight - top) + "px");
  }
  function queueSize() { if (!sizing) { sizing = true; window.requestAnimationFrame(sizeGuide); } }
  window.addEventListener("scroll", queueSize, { passive: true });
  window.addEventListener("resize", queueSize);

  function scope() {
    if (view === "prep") return "prep:" + prep.current().section;
    if (view === "clerk" || view === "dash") return "clerk:1";
    return "track:" + trk.innerStage();
  }
  function label() {
    if (view === "prep") return "Petition · " + PET.SECTIONS[prep.current().section];
    if (view === "clerk") return "Court staff · Clerk review";
    if (view === "dash") return "Court staff · Dashboard";
    return "Stage " + trk.stage() + " of " + D.SHOWN_STAGES.length + " · " + D.SHOWN_STAGES[trk.stage() - 1].n;
  }
  function show(which) {
    /* The guide starts closed on the dashboard, so the charts get the full width; its own button opens it. */
    if (which === "dash" && view !== "dash") setOpen(false);
    else if (which !== "dash" && view === "dash" && !mobile.matches) setOpen(true);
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
    sizeGuide();
    pageTitle();
  }
  /* The browser tab, the history list and a screen reader name each page by its heading, with the site's name after it. The first page keeps the site's name alone. */
  var SITE_TITLE = document.title;
  function pageTitle() {
    var hs = document.querySelectorAll("h1"), t = "", i;
    for (i = 0; i < hs.length && !t; i++) if (hs[i].offsetParent !== null) t = hs[i].textContent.trim();
    document.title = t && !document.documentElement.classList.contains("pg-home") ? t + " | " + SITE_TITLE : SITE_TITLE;
    setMenu(false);
  }
  /* The phone's Menu button: it opens and closes the masthead's links. Going to a page closes it, and so does Escape. On wider screens the button is not shown and the links always are. */
  function setMenu(on) {
    document.querySelector(".bar").classList.toggle("open", on);
    document.getElementById("bar-menu").setAttribute("aria-expanded", String(on));
  }
  document.getElementById("bar-menu").addEventListener("click", function () { setMenu(this.getAttribute("aria-expanded") !== "true"); });
  document.addEventListener("keydown", function (e) {
    var m = document.getElementById("bar-menu"), panel = document.getElementById("a11y-panel");
    if (e.key !== "Escape" || m.getAttribute("aria-expanded") !== "true") return;
    if (panel && panel.getBoundingClientRect().height > 0) return;
    setMenu(false); m.focus();
  });
  VIEWS.forEach(function (v) { document.getElementById("tab-" + v).addEventListener("click", function () { show(v); }); });

  /* ---- counts for the dashboard (metrics.js). Which part the filer is on, and presses of the help,
     Back and "I don't know yet" buttons. Nothing typed is read. ---- */
  var prepRoot = document.getElementById("prep-root");
  function countPart() {
  if (
    document.hidden ||
    view !== "prep" ||
    document.documentElement.classList.contains("at-home") ||
    prepRoot.querySelector("[data-resume]")
  ) {
    metrics.pause();
    return;
  }

  if (!prep) return;

  var currentStep = prep.current();

  if (!currentStep ||
      currentStep.id === "submitted") {
    return;
  }

  /* metrics.js keeps its time per part (0 to 5), so the step's section is turned into the part that holds it. */
  var partIndex = 0;
  PET.PHASES.forEach(function (ph, k) { if (ph.sections.indexOf(currentStep.section) >= 0) partIndex = k; });
  metrics.part(
    partIndex,
    currentStep.id
  );
}
  new MutationObserver(countPart).observe(prepRoot, { childList: true, subtree: true });
  // Usability testing: handle restart and browser visibility
prepRoot.addEventListener("click", function (e) {
  if (e.target.closest("[data-restart]")) {
    saveUsabilityRun(false);
    metrics.restartForm();
  }
}, true);

document.addEventListener("visibilitychange", function () {
  if (document.hidden) {
    metrics.pause();
  } else {
    countPart();
  }
});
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
  /* The link reads "Where this comes from"; the form and page stay in it as visually hidden text and as its title. */
  function cite(id) { var s = SRC[id], what = s.doc + ", " + s.where; return '<span class="cite"><a href="' + esc(s.url) + '" target="_blank" rel="noopener" title="' + esc(what) + '">Where this comes from<span class="sr">: ' + esc(what) + "</span></a></span>"; }
  /* Words the court defines get a ? button the first time they appear in an answer (terms.js). */
  var SEEN = {};
  /* A petition quotation ("P:key") that has a simpler version carries both wordings; the switch in the section bar shows one (twoways.js). */
  function quoteCard(id, text) {
    var key = id.indexOf("P:") === 0 ? id.slice(2) : "", TW = window.TWOWAYS;
    var m = TW ? TW.marked(key, smart(text), SEEN, function (t, seen) { return TERMS.mark(t, esc, seen); }) : { exact: TERMS.mark(smart(text), esc, SEEN), plain: "" };
    var exact = "<span>“" + m.exact + "”</span>";
    return '<div class="qc">' + (TW ? TW.block(key, exact, m.plain) : exact) + cite(id) + "</div>";
  }
  /* Free help with the person's own situation (petition-data.js, HELP). The one list drawn under a refusal,
     a question the documents don't answer and a word they don't define, so those cannot drift apart. */
  function ext(url, text) { return '<a href="' + esc(url) + '" target="_blank" rel="noopener">' + esc(text) + "</a>"; }
  function helpHtml() {
    return '<div class="helpout"><span class="ql-t">' + esc(HELP.title) + "</span>" + HELP.contacts.map(function (c) {
      return '<div class="contact"><b>' + esc(c.name) + "</b>" +
        (c.phone ? '<span class="c-ph"><a href="tel:' + esc(c.tel) + '">' + esc(c.phone) + "</a>" + (c.hours ? " · " + esc(c.hours) : "") + "</span>" : "") +
        "<span>" + esc(c.text) + "</span>" +
        (c.links || []).map(function (l) { return '<span class="c-ln">' + ext(l.url, l.l) + "</span>"; }).join("") +
        (c.src ? '<span class="c-src">Source: ' + ext(c.src.url, c.src.l) + "</span>" : "") + "</div>";
    }).join("") + '<span class="c-guide">' + esc(HELP.guide.lead) + " " + ext(HELP.guide.url, HELP.guide.l) + "</span></div>";
  }
  /* A word with no definition in the documents we hold: say so, and name who can answer. */
  function noDefinition() {
    return "<span>" + TERMS.NODEF + "</span>" + helpHtml();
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
  /* A typed question the router matched to a stored one worded differently: name the stored
     question above the answer, so a wrong match shows. A tapped question is its own stored
     question and gets no line. */
  function answering(en) {
    if (!en.entry || GUIDE.normalize(en.q) === GUIDE.normalize(en.entry.q)) return "";
    return '<span class="answering">Answering: <b>' + esc(en.entry.q) + "</b></span>";
  }
  /* A typed question near more than one stored question, or not near enough to one: the guide
     does not pick. It offers them, and "None of these" leads to the people who can answer. */
  var NEAR = "I’m not sure which question you mean. These are the closest ones I can answer:";
  function nearChips(list) {
    return '<div class="chips">' + list.map(function (a) { return '<button class="chip" type="button" data-ask="' + esc(a.id) + '">' + esc(a.q) + "</button>"; }).join("") +
      '<button class="chip chip-none" type="button" data-none="1">None of these</button></div>';
  }
  function offered() { var sc = scope(); return CAT.filter(function (e) { return e.scope === sc; }); }

  function drawLog() {
    var sc = scope(), log = LOG[sc] || [], here = offered();
    document.getElementById("g-sub").textContent = label();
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
      else if (en.kind === "answer") h += bubble(answering(en) + entryAnswer(en.entry));
      else if (en.kind === "suggest") h += bubble("<span>" + NEAR + "</span>" + nearChips(en.entries));
      else if (en.kind === "more") h += bubble("<span>More from the documents:</span>" + restOf(en.ids, en.shown).map(function (r) { return quoteCard(r.id, r.text); }).join(""));
      else if (en.kind === "limits") h += bubble("<span>What this source does not say:</span>" + limitLines(en.ids).map(function (l) { return "<span>" + esc(l) + "</span>"; }).join(""));
      else if (en.kind === "nosource") h += bubble('<span class="flag">No published document we hold explains this</span><span>' + esc(smart(NONE[en.entry.none] || "The passages we hold set no time for this.")) + "</span><span>Your county clerk’s office can tell you where your filing is.</span>");
      /* A refusal on the petitioner's pages (the petition and Track) says where to get help with the person's
         own situation. Clerk review and the dashboard are court staff's pages, so the list is left off there. */
      else if (en.kind === "refusal") h += bubble("<span>" + REFUSAL + "</span>" + (view === "prep" ? cards(["P:clerk"]) : "") + (view === "prep" || view === "track" ? helpHtml() : "") + chips(here.filter(function (a) { return !a.refuse; })));
      else h += bubble("<span>" + NOANS + "</span>" + helpHtml());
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
    /* "What does hearing mean?" names one defined word: its definition (or the plain statement
       that the documents have none) beats any stored question that merely mentions hearings.
       A refusal, or a stored question typed exactly, still comes first. */
    var exact = r.entry && GUIDE.normalize(r.entry.q) === GUIDE.normalize(t);
    if (r.kind !== "refusal" && !exact) { var tm = TERMS.typed(t); if (tm) { askTerm(tm); return; } }
    push({ q: t, kind: r.kind, entry: r.entry, entries: r.entries });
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
    if (c) { var en = CAT.filter(function (x) { return x.id === c.dataset.ask; })[0]; if (en) push({ q: en.q, kind: kindOf(en), entry: en }); return; }
    if (e.target.closest("[data-none]")) push({ q: "None of these", kind: "none" });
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
    h += '<section class="tk-sec chans" aria-labelledby="ex-ch"><h2 id="ex-ch">How you hear about updates</h2>' +
      '<p class="note">The tracker page always shows every update. You can also be told by:</p><div class="opts">' +
      [["email", "Email", "to the private email you gave"], ["text", "Text message", "to the cell number you gave"], ["call", "Phone call", "an automated message to the cell number you gave"]].map(function (c) {
        return '<label class="opt' + (pr[c[0]] ? " on" : "") + '"><input type="checkbox" data-pref="' + c[0] + '"' + (pr[c[0]] ? " checked" : "") + "><span><b>" + c[1] + "</b><small>" + c[2] + "</small></span></label>";
      }).join("") + '</div><p class="note">Messages never say what your filing is about. A text or a call only says there is an update and where to see it.</p></section>';
    if (u === "U07" || u === "U08") {
      h += '<section class="tk-sec hl" aria-labelledby="ex-fix"><h2 id="ex-fix">What you can do now</h2><p>Fix what the clerk listed, then send the filing again. A filing fixed by the date on the notice keeps its original filing date.</p>' +
        '<button type="button" class="btn" data-fix="1">Send the fixed document</button></section>';
    }
    var box = filing.outbox();
    h += '<section class="tk-sec" aria-labelledby="ex-box"><h2 id="ex-box">Messages sent to you</h2>' + (box.length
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
    onSubmit: function () {
      var fl = prep.flags(), ch = chosenChannels();

      // Usability testing: calculate incident description lengths
      var incidents = prep.answers().inc || [];

      incidents.forEach(function (incident) {
        var description = String(incident.what || "").trim();

        if (description.length > 0) {
          var words = description.split(/\s+/).length;
          var chars = description.length;

          metrics.recordIncident(words, chars);
        }
      });

      // Save individual usability run to Supabase.
      saveUsabilityRun(true);

      // Existing petition submission workflow.
      metrics.sent(fl, ch);
      startFiling(ch, fl);
      show("track");

      // Preserve teammates' page-quality reporting.
      var pages = prep.results();
      window.LAST_PAGE_RESULTS = pages;

      RESULTS.send({
        on: SEND_PAGE_RESULTS &&
          !/[?&](controls=1|tour=)/.test(location.search),
        lib: window.supabase,
        config: window.DB_CONFIG,
        rows: pages
      }).then(function (r) {
        window.LAST_PAGE_RESULTS_SENT = r;
      });
    }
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
  dash = DASHBOARD.create({ root: document.getElementById("dash-root"), switchRoot: document.getElementById("dash-switch"), metrics: metrics, sample: window.DASH_SAMPLE, parts: PET.PHASES, onOpenGuide: function () { setOpen(true); draft.focus(); } });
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
  /* The public pages: landing (home), How this site works (info), Background (bg) and sign in.
     One is shown at a time, and the page's name goes on the root as pg-<name> so the header and
     the nav row can show the links that page has. */
  /* Three of the public pages are sets of reading pages with a side menu, all built the same way:
     Background (bg), The guide (gd) and the step-by-step guides (st). */
  var PUBLIC = ["home", "start", "info", "gd", "rs", "st", "bg", "signin"], docPage = { bg: 0, gd: 0, st: 0, rs: 0 }, signedRole = null;
  /* Which nav-row tab and masthead link is marked for each page. The step-by-step guides belong to How this site works. */
  var MARKS = { info: "info", st: "info", gd: "gd", rs: "rs", bg: "bg" }, TABBED = ["info", "gd", "rs", "bg"];
  function publicPage(name) {
    rootEl.classList.remove("role-filer", "role-clerk");
    rootEl.classList.add("at-home");
    PUBLIC.forEach(function (p) {
      document.getElementById(p).hidden = p !== name;
      rootEl.classList.toggle("pg-" + p, p === name);
    });
    TABBED.forEach(function (k) {
      [document.getElementById("it-" + k), document.querySelector(".bl-" + k)].forEach(function (b) {
        if (MARKS[name] === k) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
      });
    });
    /* Someone who is signed in and opens a public page from the masthead gets a way straight back. */
    document.querySelector(".bl-sign").textContent = signedRole ? (signedRole === "clerk" ? "Back to court staff pages" : "Back to your petition") : "Sign in";
    if (name === "start") fillStartHave();
    metrics.pause();
    window.scrollTo(0, 0);
    pageTitle();
  }
  /* The list on the Before you start page is the petition's own "have" step, drawn from the same data: the needed item first, then the rest. */
  function fillStartHave() {
    var items = [];
    PET.STEPS.forEach(function (s) { if (s.id === "have") items = s.field.items; });
    var ordered = items.filter(function (it) { return it.need; }).concat(items.filter(function (it) { return !it.need; }));
    document.getElementById("start-have").innerHTML = ordered.map(function (it) {
      return '<li><b>' + esc(it.l) + '</b><span class="rd-tag' + (it.need ? " need" : "") + '">' + esc(it.tag) + "</span></li>";
    }).join("");
  }
  function goHome() { publicPage("home"); }
  /* The Background pages are public: reached from the information page, with no sign-in. */
  function showDoc(set, n) {
    docPage[set] = +n;
    publicPage(set);
    Array.prototype.forEach.call(document.querySelectorAll("#" + set + " .bg-page"), function (p) { p.hidden = p.id !== set + "-" + n; });
    Array.prototype.forEach.call(document.querySelectorAll("#" + set + "-nav > ul > li > button"), function (b, i) {
      var on = i === +n;
      if (on) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
      b.parentNode.querySelector(".bg-subs").hidden = !on;
    });
    var h = document.querySelector("#" + set + "-" + n + " h1");
    document.getElementById(set + "-crumb").textContent = h.textContent;
    h.setAttribute("tabindex", "-1"); h.focus();
    pageTitle();
  }
  function showBackground(n) { showDoc("bg", n); }
  function go(where) {
    if (docPage.hasOwnProperty(where)) showDoc(where, docPage[where]);
    else if (where === "about") { publicPage("info"); document.getElementById("about-site").scrollIntoView(); }
    else publicPage(where);
  }
  document.addEventListener("click", function (e) {
    var t = e.target.closest ? e.target.closest("[data-page], [data-bg], [data-doc], [data-bgsec], [data-enter], [data-signin]") : null;
    if (!t) return;
    if (t.hasAttribute("data-page")) go(t.getAttribute("data-page"));
    else if (t.hasAttribute("data-bg")) showBackground(t.getAttribute("data-bg"));
    else if (t.hasAttribute("data-doc")) showDoc(t.getAttribute("data-doc"), t.getAttribute("data-n"));
    else if (t.hasAttribute("data-bgsec")) { var sec = document.getElementById(t.getAttribute("data-bgsec")); sec.scrollIntoView(); }
    else if (signedRole && t.classList.contains("bl-sign")) enter(signedRole);
    else askSignIn(t.getAttribute("data-enter") || t.getAttribute("data-signin"));
  });
  function askSignIn(r) {
    pendingRole = r;
    var other = r === "clerk" ? "filer" : "clerk";
    document.getElementById("si-t").textContent = ROLES[r].title;
    document.getElementById("si-sub").textContent = ROLES[r].sub;
    document.getElementById("si-go").textContent = ROLES[r].go;
    document.getElementById("si-other-q").textContent = r === "clerk" ? "Asking for a protection order?" : "Work at a court?";
    var o = document.getElementById("si-other");
    o.textContent = r === "clerk" ? "Petitioner sign in" : "Court staff sign in";
    o.setAttribute("data-signin", other);
    /* A way in without an email is offered to a petitioner only; court staff sign in with their account. */
    document.getElementById("si-noemail").hidden = r !== "filer";
    publicPage("signin");
    document.getElementById("si-go").focus();
  }
  function enter(r) {
    rootEl.classList.remove("at-home", "role-filer", "role-clerk");
    PUBLIC.forEach(function (p) { rootEl.classList.remove("pg-" + p); });
    rootEl.classList.add("role-" + r);
    signedRole = r;
    TABBED.forEach(function (k) { document.querySelector(".bl-" + k).removeAttribute("aria-current"); });
    document.getElementById("who").textContent = "Signed in as " + ROLES[r].who;
    show(r === "clerk" ? "clerk" : (wired ? "track" : "prep"));
    if (r === "clerk") { demoLevels.load(); queue.load(); }
  }
  /* The clerk's filing queue (queue.js): the sample filings in the database, loaded on entering as the clerk.
     Off in the test mode (?controls=1) and during a walkthrough (?tour=), whose stops are placed on the page as it was. */
  var queue = QUEUE.create({ root: document.getElementById("clerk-queue"), config: window.DB_CONFIG, off: /[?&](controls=1|tour=)/.test(location.search) });
  /* The security levels demo (demo-levels.js), above the queue, with the same switches. */
  var demoLevels = DEMO_LEVELS.create({ root: document.getElementById("demo-levels"), config: window.DB_CONFIG, off: /[?&](controls=1|tour=)/.test(location.search) });
  document.getElementById("si-go").addEventListener("click", function () { enter(pendingRole); });
  document.getElementById("si-anon").addEventListener("click", function () { enter("filer"); });
  document.getElementById("si-back").addEventListener("click", goHome);
  document.getElementById("logout").addEventListener("click", function () {

  // Save an incomplete petitioner attempt.
  if (signedRole === "filer") {
    saveUsabilityRun(false);
    metrics.stopForm();
  }

  signedRole = null;
  goHome();
});

// Best-effort saving when the page is closed.
window.addEventListener("pagehide", function (event) {
  if (event.persisted) return;

  if (metrics.currentRun()) {
    saveUsabilityRun(false);
    metrics.stopForm();
  }
});
  /* Quick exit puts a weather page in this page's place, so Back does not return here. */
  document.getElementById("quick-exit").addEventListener("click", function () { window.location.replace("https://weather.com/"); });

  /* The landing page's figures and help lines, from SUPPORT in petition-data.js. */
  (function () {
    var S = PET.SUPPORT, IC = {
      people: '<circle cx="24" cy="20" r="7"/><path d="M11 46c0-8 6-13 13-13s13 5 13 13"/><circle cx="43" cy="24" r="5.5"/><path d="M41 35c7 0 12 4 12 11"/>',
      home: '<path d="M9 30L32 11l23 19"/><path d="M15 26v25h34V26"/><path d="M32 45c-7-5-9.500-8-9.500-11a4.800 4.800 0 0 1 9.500-1 4.800 4.800 0 0 1 9.500 1c0 3-2.500 6-9.500 11z"/>',
      phone: '<path d="M20 9h9l3 12-6 4c2.500 5.500 6.500 9.500 12 12l4-6 12 3v9c0 3-2 5-5 5C29 48 13 32 13 14c0-3 3-5 7-5z"/><path d="M39 9c7 1 12 6 13 13M39 17c3 1 5 3 6 6"/>',
      call: '<path d="M20 9h9l3 12-6 4c2.500 5.500 6.500 9.500 12 12l4-6 12 3v9c0 3-2 5-5 5C29 48 13 32 13 14c0-3 3-5 7-5z"/>',
      text: '<path d="M10 14h44v26H30l-12 10V40h-8z"/><path d="M20 24h24M20 31h16"/>',
      pin: '<path d="M32 54s16-15 16-28a16 16 0 0 0-32 0c0 13 16 28 16 28z"/><circle cx="32" cy="26" r="6"/>',
      chat: '<path d="M8 12h34v22H22l-10 8v-8H8z"/><path d="M46 22h10v20h-4v7l-8-7H30v-4"/>'
    };
    function ic(k, cls) { return '<svg class="' + cls + '" viewBox="0 0 64 60" aria-hidden="true">' + IC[k] + "</svg>"; }
    function boldIn(t, b) { var e = esc(t), eb = esc(b || ""); return eb && e.indexOf(eb) >= 0 ? e.replace(eb, "<b>" + eb + "</b>") : e; }
    document.getElementById("home-support").innerHTML =
      '<section class="alone" aria-labelledby="al-t"><h2 id="al-t"><span>You are </span><b>not alone</b></h2><ul class="figs">' + S.stats.map(function (x) {
        return "<li>" + ic(x.icon, "fig-ic") + '<span class="fig-n">' + (x.pre ? '<span class="fig-pre">' + esc(x.pre) + "</span>" : "") + '<span class="fig-v">' + esc(x.fig) + "</span>" + (x.unit ? '<span class="fig-u">' + esc(x.unit) + "</span>" : "") + "</span>" +
          '<span class="fig-t">' + boldIn(x.t, x.bold) + '</span><a class="fig-src" href="' + esc(x.url) + '" target="_blank" rel="noopener">' + esc(x.src) + "</a></li>";
      }).join("") + "</ul></section>" +
      '<div class="helps"><section class="talk" aria-labelledby="tk-t"><div class="helps-h"><h2 id="tk-t">Talk to someone today</h2><p>' + esc(S.talkSub) + '</p></div><ul class="talk-g">' + S.talk.map(function (x) {
        return "<li>" + ic(x.icon, "talk-ic") + '<span><span class="talk-l">' + esc(x.label) + '</span><a class="talk-n" href="' + esc(x.href) + '">' + esc(x.big) + '</a><span class="talk-d">' + esc(x.note) + "</span></span></li>";
      }).join("") + "</ul></section>" +
      '<section class="near" aria-labelledby="nr-t"><div class="helps-h"><h2 id="nr-t">Find help near you</h2><p>' + esc(S.nearSub) + '</p></div><ul class="near-g">' + S.near.map(function (x) {
        return '<li><a href="' + esc(x.url) + '" target="_blank" rel="noopener"><span class="near-c">' + ic(x.icon, "near-ic") + "</span><b>" + esc(x.title) + "</b><span class=\"near-t\">" + esc(x.text) + '</span><span class="near-s">' + esc(x.src) + " <span aria-hidden=\"true\">→</span></span></a></li>";
      }).join("") + "</ul></section></div>";
  })();

  /* The page before the site (welcome.html) links straight to a page here: ?go=start, ?go=clerk
     (the court staff sign-in), a reading page, or a tab behind the demo sign-in (?go=track as the
     demo petitioner, ?go=dash as the demo clerk). Anything else opens the home page. */
  var goTo = (/[?&]go=(start|info|gd|rs|bg|clerk|track|dash)\b/.exec(location.search) || [])[1];
  if (rootEl.classList.contains("at-home")) {
    if (goTo === "clerk") askSignIn("clerk");
    else if (goTo === "track") { enter("filer"); show("track"); }
    else if (goTo === "dash") { enter("clerk"); show("dash"); }
    else if (goTo) go(goTo);
    else goHome();
  }
  else document.getElementById("who").textContent = "Demo controls on";
})();
