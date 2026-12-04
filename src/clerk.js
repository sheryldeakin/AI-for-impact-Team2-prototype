/* Clerk review: the court staff side of the same filing the filer is tracking.

   A clerk opens the filing, then passes it on or returns it for correction with a reason. A
   return writes two events on the tracker and sends the filer's chosen messages from fixed
   wording, so nobody types an email. Reject is shown but limited to the grounds Trial Rule 88
   and the deskbook give, and is not part of this demonstration. The fix-by date is typed by
   the clerk from the notice; nothing here counts business days. Later court-system events
   (Odyssey) are simulated with one button each, in order. */
(function (root) {
  "use strict";
  var esc = root.TRACKER.esc;

  var REASONS = [
    "One page could not be opened",
    "A document is not in a format the system can read",
    "A page is missing, upside down or unreadable",
    "Other, written by the clerk"
  ];

  /* What a court-system event can come next, keyed by the last event on the filing. */
  var DECISION = [
    { label: "Judge granted without a hearing", uids: ["U17", "U18"] },
    { label: "Judge denied the petition", uids: ["U17", "U20"] }
  ];
  var NEXT = {
    U12: [{ label: "Judge's staff checked the contact details", uids: ["U13"] }].concat(DECISION),
    U13: DECISION,
    U18: [{ label: "Order sent to the petitioner", uids: ["U21"] }],
    U21: [{ label: "Recorded in the state registry, law enforcement notified", uids: ["U22"] }],
    U22: [{ label: "Waiting for law enforcement to deliver it", uids: ["U23"] }],
    U23: [{ label: "Delivered to the other person", uids: ["U24", "U25"] }]
  };

  /* Which part of the review the filing is in, from its last event. Kept free of the page so it can be tested. */
  function phaseOf(exists, lastUid) {
    if (!exists) return "none";
    if (lastUid === "U01" || lastUid === "U03") return "queued";
    if (lastUid === "U04") return "reviewing";
    if (lastUid === "U07" || lastUid === "U08") return "returned";
    if (lastUid === "U09") return "fixed";
    return "court";
  }
  /* A return can be sent once there is a typed fix-by date and something to fix: a ticked item from the
     automatic check, a ticked manual check (the first three reasons), or the clerk's own note. */
  function canReturn(form) { return !!(form.date && ((form.items || []).length || (form.manual || []).length || (form.note || "").trim())); }

  function fmtT(iso) {
    var d = new Date(iso);
    return d.toLocaleDateString("en-GB", { day: "numeric", month: "short" }) + ", " + d.toLocaleTimeString("en-GB", { hour: "numeric", minute: "2-digit" });
  }

  function create(opts) {
    var el = opts.root, filing = opts.filing, D = opts.D, onSample = opts.onSample, changed = opts.onChange || function () {};
    /* off: automatic-check items the clerk unticked; manual: manual checks the clerk ticked. */
    var form = { open: false, off: {}, manual: {}, note: "", date: "" };

    function phase() { return phaseOf(filing.exists(), filing.exists() ? filing.lastUid() : null); }
    function chosenItems() { return filing.flags().filter(function (f) { return !form.off[f.id]; }); }
    function chosenManual() { return REASONS.slice(0, 3).filter(function (r, i) { return form.manual[i]; }); }
    function formState() { return { items: chosenItems().map(function (f) { return f.id; }), manual: chosenManual(), note: form.note, date: form.date }; }
    /* One line of HTML per thing the filer is asked to fix. */
    function noticeLines() {
      return chosenItems().map(function (f) { return "<b>" + esc(f.title) + "</b> " + esc(f.text); })
        .concat(chosenManual().map(function (r) { return esc(r); }))
        .concat(form.note.trim() ? [esc(form.note.trim())] : []);
    }
    function noticePreview() {
      var lines = noticeLines();
      return '<div class="np"><div class="pv-h"><b>On the tracker page, after the filer signs in</b></div>' + (lines.length
        ? '<ul class="fixl">' + lines.map(function (l) { return "<li>" + l + "</li>"; }).join("") + "</ul>"
        : '<p class="note">Nothing ticked yet.</p>') + "</div>";
    }
    function checkHtml() {
      var fl = filing.flags(), h = '<div class="chk"><div class="chk-h"><h3>Automatic check</h3>';
      if (fl.length) {
        h += '<p class="note">' + fl.length + (fl.length === 1 ? " item is" : " items are") + " missing or not met in this filing. Tick the ones to put in the correction notice.</p></div><ul class=\"flags\">" + fl.map(function (f) {
          var on = !form.off[f.id];
          return '<li><label class="opt hl' + (on ? " on" : "") + '"><input type="checkbox" data-flag="' + esc(f.id) + '"' + (on ? " checked" : "") + "><span><b>" + esc(f.title) + "</b><small>" + esc(f.text) + "</small></span></label></li>";
        }).join("") + "</ul>";
      } else h += '<p class="note">The automatic check found nothing missing.</p></div>';
      h += "<div class=\"chk-h\"><h3>Also check by eye</h3></div><div class=\"opts eye\">" + REASONS.slice(0, 3).map(function (r, i) {
        return '<label class="opt' + (form.manual[i] ? " on" : "") + '"><input type="checkbox" data-manual="' + i + '"' + (form.manual[i] ? " checked" : "") + "><span><b>" + esc(r) + "</b></span></label>";
      }).join("") + '</div><p class="note">The by-eye list is a placeholder. The court sets the real one, and none may be about what the petition alleges.</p></div>';
      return h;
    }

    function chip(ch, on) { return '<span class="ch' + (on ? " on" : "") + '">' + ch + (on ? "" : '<span class="sr"> (not chosen)</span>') + "</span>"; }

    function previewHtml(kind, extra) {
      return '<div class="pv">' + filing.preview(kind, extra).map(function (p) {
        var status = p.willSend ? "Will be sent" : (!p.chosen ? "Not chosen by the filer" : "Turned off by the court");
        return '<div class="pv-row' + (p.willSend ? " go" : "") + '"><div class="pv-h"><b>' + (p.channel === "call" ? "Phone call (script)" : p.channel === "text" ? "Text message" : "Email") + "</b><span>" + status + "</span></div>" +
          (p.subject ? '<div class="pv-s">Subject: ' + esc(p.subject) + "</div>" : "") + '<div class="pv-b">' + esc(p.body) + "</div></div>";
      }).join("") + "</div>";
    }

    function returnForm() {
      var dateText = filing.fmtDate(form.date) || "[the fix-by date]";
      var ok = canReturn(formState());
      return '<fieldset class="rf"><legend>Return for correction</legend>' +
        '<p class="note">Trial Rule 88(A)(2): the filer has three business days from the return, as the notice of return sets out. Enter the date the notice states. This page does not count days.</p>' +
        '<div class="grid"><div class="fld"><label for="rf-date">Fix by (from the notice)</label><input id="rf-date" type="date" value="' + esc(form.date) + '"></div>' +
        '<div class="fld wide"><label for="rf-note">Your own note to the filer (optional)</label><textarea id="rf-note" rows="2" maxlength="200">' + esc(form.note) + "</textarea></div></div>" +
        "<h3>What the filer will see and be sent</h3>" + noticePreview() + previewHtml("returned", { dateText: dateText }) +
        '<div class="nav"><button type="button" class="btn ghost" data-act="cancel">Cancel</button><button type="button" class="btn" data-act="send-return"' + (ok ? "" : " disabled") + ">Send return notice</button></div></fieldset>";
    }

    function actions(ph) {
      var u = filing.lastUid(), h = "";
      if (ph === "queued") {
        h += '<p>This filing is in the clerk’s line. Opening it tells the filer it is being reviewed.</p><button type="button" class="btn" data-act="open">Open for review</button>';
      } else if (ph === "reviewing" || ph === "fixed") {
        h += (ph === "fixed" ? '<p class="callout">The filer sent a fixed document. It keeps its original filing date because it came in within the time the notice gave.</p>' : "<p>The system checked the filing against the rules. Review what it found, then choose one.</p>") + checkHtml();
        if (!form.open) {
          h += '<div class="acts"><button type="button" class="btn" data-act="pass">Accept and pass to the judge</button>' +
            '<button type="button" class="btn ghost" data-act="return">Return for correction</button>' +
            '<button type="button" class="btn ghost rej" disabled title="Rule 88(A)(1) and the deskbook limit rejection to a wrong case management system or the filer’s own request. Not part of this demonstration.">Reject (limited by Rule 88)</button></div>' +
            '<label class="sw off"><input type="checkbox" disabled> Note for the judge <small>Off until the court says whether it wants this. A gap the clerk may not return goes to the judge as a note.</small></label>';
        } else h += returnForm();
      } else if (ph === "returned") {
        h += '<p>Returned. Waiting for the filer to fix it. The tracker shows them the reason and the fix-by date.</p>';
      } else if (ph === "court") {
        var next = NEXT[u];
        h += '<p>The filing is with the judge. The buttons below stand in for events the county case system (Odyssey) would report. They are in the order the deskbook describes.</p>';
        if (next) h += '<div class="acts">' + next.map(function (n, i) { return '<button type="button" class="btn' + (i ? " ghost" : "") + '" data-next="' + esc(JSON.stringify(n.uids)) + '">' + esc(n.label) + "</button>"; }).join("") + "</div>";
        else h += '<p class="callout">Nothing further in this demonstration.</p>';
      }
      return h;
    }

    function outboxHtml() {
      var box = filing.outbox();
      if (!box.length) return '<p class="note">Nothing has been sent yet.</p>';
      return '<ol class="ob">' + box.slice().reverse().map(function (m) {
        return "<li><span class=\"ob-h\"><b>" + (m.channel === "call" ? "Call script" : m.channel === "text" ? "Text" : "Email") + "</b> · " + esc(m.label) + " · " + fmtT(m.t) + "</span>" + (m.subject ? "<i>Subject: " + esc(m.subject) + "</i>" : "") + "<span>" + esc(m.body) + "</span></li>";
      }).join("") + "</ol>";
    }

    function settingsHtml() {
      var kinds = filing.kinds(), s = filing.settings();
      return '<table class="set"><thead><tr><th>Message</th><th>Email</th><th>Text</th><th>Call script</th></tr></thead><tbody>' + Object.keys(kinds).map(function (k) {
        return "<tr><th scope=\"row\">" + esc(kinds[k].label) + "</th>" + filing.channels().map(function (ch) {
          return '<td><input type="checkbox" data-set="' + k + "|" + ch + '" aria-label="' + esc(kinds[k].label + " by " + ch) + '"' + (s[k][ch] ? " checked" : "") + "></td>";
        }).join("") + "</tr>";
      }).join("") + "</tbody></table>" + '<p class="note">Each message is a setting the court turns on or off. Calls are off because the court has not agreed to automated calls.</p>';
    }

    function render() {
      var ph = phase();
      if (ph === "none") {
        el.innerHTML = '<section class="card"><h2>No filings in the queue</h2><p>A petition appears here when a petitioner sends one. To try this page on its own, load a sample filing.</p><button type="button" class="btn" data-act="sample">Load a sample filing</button></section>';
        return;
      }
      var stage = filing.stage(), st = D.SHOWN_STAGES[D.shownStage(stage) - 1], pr = filing.prefs();
      el.innerHTML =
        '<section class="card strip" aria-label="This filing"><div><span class="micro">Filing</span><b class="strip-n">' + esc(filing.num()) + '</b></div>' +
        '<div><span class="micro">Stage</span><span class="strip-st"><i aria-hidden="true"></i>' + esc(st.n) + "</span></div>" +
        '<div><span class="micro">Filer’s chosen updates</span><span class="strip-ch">' + chip("Email", pr.email) + chip("Text", pr.text) + chip("Phone call", pr.call) + chip("Tracker page", true) + "</span></div></section>" +
        '<section class="card"><h2>Review</h2>' + actions(ph) + "</section>" +
        '<section class="card"><h2>Sent to the filer</h2><p class="note">The filer chooses how to be told, on their Track page. Email and text say only that there is an update and where to see it. The list of what to fix appears on the tracker page after they sign in, because a filer may share a phone or email with the other person.</p>' + outboxHtml() + "</section>";
    }

    function addUids(list) { list.forEach(function (u) { filing.add(u); }); }

    el.addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b || b.disabled) return;
      var act = b.dataset.act;
      if (act === "sample") { onSample(); return; }
      if (act === "open") filing.add("U04");
      else if (act === "pass") { filing.add("U11"); filing.add("U12"); }
      else if (act === "return") { form.open = true; render(); changed(); return; }
      else if (act === "cancel") { form.open = false; render(); return; }
      else if (act === "send-return") {
        var dateText = filing.fmtDate(form.date);
        filing.add("U07", { detail: "What to fix:<br>• " + noticeLines().join("<br>• ") });
        filing.add("U08", { label: "Fix by " + dateText, detail: "The notice says: fix by <b>" + esc(dateText) + "</b>.", dateText: dateText });
        form = { open: false, off: {}, manual: {}, note: "", date: "" };
      } else if (b.dataset.next) addUids(JSON.parse(b.dataset.next));
      else return;
      render(); changed();
    });
    el.addEventListener("input", function (e) {
      var t = e.target;
      if (t.id === "rf-note") { form.note = t.value; refreshForm(); }
      else if (t.id === "rf-date") { form.date = t.value; refreshForm(); }
    });
    el.addEventListener("change", function (e) {
      var t = e.target;
      if (t.dataset && t.dataset.flag != null) { form.off[t.dataset.flag] = !t.checked; render(); }
      else if (t.dataset && t.dataset.manual != null) { form.manual[+t.dataset.manual] = t.checked; render(); }
    });
    /* Typing in the form updates the preview and the Send button without redrawing the fields. */
    function refreshForm() {
      var rf = el.querySelector(".rf"); if (!rf) return;
      var dateText = filing.fmtDate(form.date) || "[the fix-by date]";
      var pv = rf.querySelector(".pv"); if (pv) pv.outerHTML = previewHtml("returned", { dateText: dateText });
      var np = rf.querySelector(".np"); if (np) np.outerHTML = noticePreview();
      var ok = canReturn(formState());
      var send = rf.querySelector("[data-act='send-return']"); if (send) send.disabled = !ok;
    }

    return { render: render, phase: phase };
  }

  root.CLERK = { create: create, REASONS: REASONS, NEXT: NEXT, phaseOf: phaseOf, canReturn: canReturn };
})(typeof window !== "undefined" ? window : this);
