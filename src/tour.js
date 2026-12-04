/* The walkthrough: the page is dimmed, one part is lit, and a card says what that part is for.
   It opens when the address carries ?tour=filer or ?tour=clerk, and it works on the real pages:
   between stops it presses the page's own buttons and gives made-up answers, the way a person
   following the step-by-step guide would. Nothing is sent anywhere, and ending the walkthrough
   loads the site again so none of the made-up answers stay.

   A stop is { sel, t, b, go }. `sel` is the part to light, `t` and `b` the card's title and text,
   and `go` is what has to be pressed to get there from the stop before. Going back past a stop
   that has a `go` loads the page again and replays every `go` up to the stop wanted (&at=N), so
   Back never has to undo anything. A stop whose part is not on the screen (a phone has no side
   panel) is passed over, and its `go` still runs. */
(function () {
  "use strict";
  var m = /[?&]tour=(filer|clerk)\b/.exec(location.search);
  if (!m) return;
  var role = m[1], at = +((/[?&]at=(\d+)/.exec(location.search) || [])[1] || 0);

  function $(s) { return document.querySelector(s); }
  function press(s) { var e = $(s); if (!e) throw new Error("walkthrough: nothing to press at " + s); e.click(); }
  function type(s, v) {
    var e = $(s); if (!e) throw new Error("walkthrough: nothing to fill at " + s);
    e.value = v;
    e.dispatchEvent(new Event("input", { bubbles: true }));
    e.dispatchEvent(new Event("change", { bubbles: true }));
  }
  function pickOption(s, n) { var e = $(s); if (!e) throw new Error("walkthrough: no list at " + s); e.selectedIndex = n; e.dispatchEvent(new Event("change", { bubbles: true })); }
  function inDays(n) { var d = new Date(Date.now() + n * 864e5); return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); }

  /* ---- moving through the petition with made-up answers ---- */
  var NEXT = "#prep-root [data-nav='next']", SAMPLE = "Example";
  function title() { var t = $("#st-t"); return t ? t.textContent : ""; }
  function onward() {
    var n = $(NEXT);
    if (n && !n.disabled) { n.click(); return; }
    var alt = $("#prep-root [data-nav='skip'], #prep-root [data-nav='unknown']");
    if (alt) { alt.click(); return; }
    var r = $("#prep-root input[type=radio], #prep-root input[type=checkbox]");
    if (r) r.click(); else type("#prep-root textarea, #prep-root input[type=text]", SAMPLE);
    press(NEXT);
  }
  function until(test, what) {
    for (var k = 0; k < 120; k++) { if (test()) return; onward(); }
    throw new Error("walkthrough: never reached " + what);
  }
  function phone() { return window.matchMedia("(max-width:1000px)").matches; }

  var FILER = [
    { sel: "#home [data-enter='filer']", t: "Start from the first page",
      b: "<b>Sign in to start</b> is the way in for a person asking for a protection order. This walkthrough presses each button for you. Choose <b>Next</b> to move on." },
    { go: function () { press("#home [data-enter='filer']"); }, sel: "#si-go", t: "Sign in",
      b: "Accounts are not set up in this demonstration, so the two boxes are switched off. <b>Continue as demo petitioner</b> lets you in." },
    { go: function () { press("#si-go"); }, sel: "#prep-root ul.ready", t: "See what it helps to have ready",
      b: "The first page lists what the petition will ask for. There is nothing to fill in on it." },
    { sel: "#prep-root ul.ready [data-q]", t: "Why the petition asks",
      b: "<b>Why?</b> beside a line opens the interactive guide, which shows the court’s sentence that explains it." },
    { go: function () { press(NEXT); until(function () { return title().indexOf("kind of protection order") >= 0; }, "the first question with choices"); },
      sel: "#prep-root .card.parts", t: "The six parts",
      b: "The bar at the top shows which of the six parts you are in." },
    { sel: "#prep-root .card.step", t: "One question at a time",
      b: "Each page asks one thing. <b>Required</b> questions need an answer, or you can choose <b>I don’t know yet</b> and come back. <b>Optional</b> questions have <b>Skip for now</b>." },
    { sel: "#prep-root [data-explain]", t: "Explain",
      b: "<b>Explain</b> beside a choice shows what the court’s documents say about it." },
    { go: function () { press("#prep-root [data-explain]"); }, sel: "#guide", t: "The interactive guide",
      b: "The interactive guide sits beside every page. It shows what the court’s documents say and names the document." },
    { go: function () {
        if (phone()) press("#g-close");
        until(function () { return !!$("#prep-root .subs"); }, "the incident questions");
        press("#prep-root input[data-pick='about']");
        pickOption("#prep-root select[data-k='month']", 3);
        pickOption("#prep-root select[data-k='year']", 1);
      },
      sel: "#prep-root .card.step", t: "Tell the court what happened",
      b: "The petition asks for each incident’s date, place, description and who was present. The site asks these as four short questions, one incident at a time." },
    { sel: "#prep-root [data-pause]", t: "Take a break",
      b: "<b>Take a break</b> keeps what you have written while the page stays open." },
    { go: function () {
        press(NEXT); type("#prep-root input[data-k='place']", SAMPLE);
        press(NEXT); type("#prep-root textarea[data-k='what']", SAMPLE);
        press(NEXT); type("#prep-root input[data-k='present']", SAMPLE);
        press(NEXT);
        until(function () { return title().indexOf("Requirements not yet met") >= 0 || !!$("#prep-root [data-nav='submit']"); }, "the review page");
      },
      sel: "#prep-root .card.step", t: "Check what is missing",
      b: "Before you send, the review page lists anything the court’s forms require that is not there yet. The site does not say whether a petition is good enough. It lists what is missing." },
    { sel: "#prep-root [data-go]", t: "Go back to a question",
      b: "<b>Go to question</b> takes you back to fix one." },
    { go: function () { until(function () { return !!$("#prep-root [data-nav='submit']"); }, "the page that sends the petition"); press("#prep-root [data-nav='submit']"); },
      sel: "#segs", t: "Follow your filing",
      b: "After you send the petition, <b>Track your filing</b> shows where it is across nine stages." },
    { sel: "#view-track button.help", t: "What is this?",
      b: "<b>What is this?</b> beside any line opens the interactive guide with the court’s sentence about it." },
    { sel: "#filer-extras .chans", t: "How you hear about updates",
      b: "Under the stages you choose how to hear about updates: email, text message or a phone call. Messages by email or text say only that there is an update. They never say what the filing is about." },
    { go: function () {
        press("#logout"); press("#staff-entry"); press("#si-go");
        press("#clerk-root [data-act='open']"); press("#clerk-root [data-act='return']");
        type("#rf-date", inDays(7)); press("#clerk-root [data-act='send-return']");
        press("#logout"); press("#home [data-enter='filer']"); press("#si-go");
      },
      sel: "#view-track .tk-top, #tk-fix", t: "If the clerk sends it back",
      b: "For this stop the walkthrough returned the filing as a clerk would. If the clerk returns the filing, the tracker shows what to fix and the date on the notice." },
    { sel: "#filer-extras .tk-sec.hl", t: "Send it again",
      b: "<b>Send the fixed document</b> sends it again. That is every step for a petitioner. Choose <b>Finish</b> to go back to the first page." }
  ];

  var CLERK = [
    { sel: "#staff-entry", t: "Start from the bottom of the page",
      b: "<b>Court staff sign in</b>, at the bottom of every page, is the way in for a clerk. It is kept off the front page, which is for petitioners. This walkthrough presses each button for you. Choose <b>Next</b> to move on." },
    { go: function () { press("#staff-entry"); }, sel: "#si-go", t: "Sign in",
      b: "Accounts are not set up in this demonstration. <b>Continue as demo clerk</b> lets you in. Court staff see two tabs: <b>Clerk review</b> and <b>Dashboard</b>." },
    { go: function () { press("#si-go"); }, sel: "#clerk-root [data-act='sample']", t: "The queue",
      b: "A petition appears in Clerk review when a petitioner sends one. If there is none, <b>Load a sample filing</b> adds one." },
    { go: function () { press("#clerk-root [data-act='sample']"); }, sel: "#clerk-root [data-act='open']", t: "Open a filing",
      b: "<b>Open for review</b> tells the filer it is being reviewed." },
    { go: function () { press("#clerk-root [data-act='open']"); }, sel: "#clerk-root .chk", t: "What the automatic check found",
      b: "The page then shows what an automatic check found missing." },
    { sel: "#clerk-root .acts", t: "Accept it, or return it",
      b: "<b>Accept and pass to the judge</b> moves the filing on. <b>Return for correction</b> opens a form." },
    { go: function () { press("#clerk-root [data-act='return']"); type("#rf-date", inDays(7)); }, sel: "#clerk-root fieldset.rf", t: "The return form",
      b: "Tick what goes in the notice and enter the date the notice states." },
    { sel: "#clerk-root .pv", t: "What the filer will see",
      b: "The page previews what the filer will see on the tracker and what the email or text will say. The list of what to fix appears on the tracker page after the filer signs in. The email and the text do not carry it, because a filer may share a phone or an email with the other person." },
    { go: function () { press("#clerk-root [data-act='cancel']"); press("#clerk-root [data-act='pass']"); }, sel: "#clerk-root .acts", t: "Record each step",
      b: "For this stop the walkthrough accepted the filing. After a filing is accepted, one button records each court event in the order the court’s deskbook describes. The filer’s tracker moves on as you do." },
    { go: function () { press("#tab-dash"); }, sel: "#dash-root [role='tablist']", t: "See the counts",
      b: "The <b>Dashboard</b> shows counts: how filings fare at the automatic check, what is most often missing, and where filers stop." },
    { sel: "#dash-switch", t: "Sample figures and this browser tab",
      b: "<b>Sample figures</b> are made up and labeled. <b>This browser tab</b> shows what was counted in this tab since it was opened. No answer, name or typed text reaches the dashboard. That is every step for court staff. Choose <b>Finish</b> to go back to the first page." }
  ];

  var STOPS = role === "clerk" ? CLERK : FILER, NAME = role === "clerk" ? "Court staff walkthrough" : "Petitioner walkthrough";
  var i = -1, target = null, queued = false;

  /* ---- the dimmed page, the lit part and the card ---- */
  var block = document.createElement("div"); block.className = "tour-block";
  var hole = document.createElement("div"); hole.className = "tour-hole"; hole.setAttribute("aria-hidden", "true");
  var card = document.createElement("div");
  card.className = "tour-card"; card.id = "tour-card"; card.tabIndex = -1;
  card.setAttribute("role", "dialog"); card.setAttribute("aria-modal", "true");
  card.setAttribute("aria-labelledby", "tour-t"); card.setAttribute("aria-describedby", "tour-b");
  card.innerHTML = '<p class="tour-n eyebrow" id="tour-n"></p><h2 id="tour-t"></h2><p id="tour-b"></p>' +
    '<div class="tour-nav"><button type="button" class="link" data-tour="end">End walkthrough</button>' +
    '<span><button type="button" class="btn ghost" data-tour="back">Back</button><button type="button" class="btn" data-tour="next">Next</button></span></div>';
  var kept = Array.prototype.slice.call(document.body.children).filter(function (e) { return e.tagName !== "SCRIPT"; });
  document.body.appendChild(block); document.body.appendChild(hole); document.body.appendChild(card);
  document.documentElement.classList.add("touring");
  /* While a stop is showing, the page behind cannot be pressed or tabbed into. */
  function hold(on) { kept.forEach(function (e) { if (on) e.setAttribute("inert", ""); else e.removeAttribute("inert"); }); }

  function seen(e) { if (!e) return false; var r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== "hidden"; }

  function place() {
    queued = false;
    if (!target) return;
    var vw = document.documentElement.clientWidth, vh = window.innerHeight, r = target.getBoundingClientRect(), pad = 6;
    var x = Math.max(4, r.left - pad), y = Math.max(4, r.top - pad);
    var w = Math.min(vw - 4, r.right + pad) - x, h = Math.min(vh - 4, r.bottom + pad) - y;
    hole.style.left = x + "px"; hole.style.top = y + "px"; hole.style.width = Math.max(0, w) + "px"; hole.style.height = Math.max(0, h) + "px";
    if (vw < 760) { card.style.left = card.style.top = ""; card.classList.add("sheet"); return; }
    card.classList.remove("sheet");
    var cw = card.offsetWidth, ch = card.offsetHeight, gap = 14, cx, cy;
    var mid = Math.min(Math.max(12, x + w / 2 - cw / 2), vw - cw - 12);
    if (y + h + gap + ch <= vh - 8) { cx = mid; cy = y + h + gap; }
    else if (y - gap - ch >= 8) { cx = mid; cy = y - gap - ch; }
    else if (x + w + gap + cw <= vw - 8) { cx = x + w + gap; cy = Math.min(Math.max(12, y), vh - ch - 12); }
    else if (x - gap - cw >= 8) { cx = x - gap - cw; cy = Math.min(Math.max(12, y), vh - ch - 12); }
    else { cx = vw - cw - 16; cy = vh - ch - 16; }
    card.style.left = cx + "px"; card.style.top = cy + "px";
  }
  function queue() { if (!queued) { queued = true; window.requestAnimationFrame(place); } }
  window.addEventListener("resize", queue);
  window.addEventListener("scroll", queue, true);
  /* A font arriving or a picture loading moves the page without a resize or a scroll. */
  window.addEventListener("load", queue);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(queue);
  if (window.ResizeObserver) new ResizeObserver(queue).observe(document.body);

  function bring() {
    var vh = window.innerHeight, sheet = document.documentElement.clientWidth < 760, r = target.getBoundingClientRect();
    /* On a phone the card sits along the bottom, so the part is brought to the top of what is left. */
    var room = sheet ? vh * 0.5 : vh, want = r.height >= room - 120 ? 90 : (room - r.height) / 2;
    /* A part at the very bottom of the page (the footer's Court staff sign in) cannot scroll above a phone's
       card, so room is made under the page while the walkthrough is on. */
    document.body.style.paddingBottom = sheet ? Math.round(vh * 0.6) + "px" : "";
    if (r.top < 70 || r.bottom > room - 10) window.scrollBy(0, r.top - Math.max(70, want));
  }

  function draw() {
    var s = STOPS[i], last = i === STOPS.length - 1;
    document.getElementById("tour-n").textContent = NAME + " · " + (i + 1) + " of " + STOPS.length;
    document.getElementById("tour-t").textContent = s.t;
    document.getElementById("tour-b").innerHTML = s.b;
    card.querySelector("[data-tour='back']").disabled = i === 0;
    card.querySelector("[data-tour='next']").textContent = last ? "Finish" : "Next";
    card.setAttribute("data-stop", i);
    bring(); place();
    card.focus({ preventScroll: true });
  }

  /* Run the presses that lead to stop n, then show it. A stop with nothing on the screen is passed over. */
  function arrive(n, dir) {
    hold(false);
    while (n >= 0 && n < STOPS.length) {
      if (dir > 0 && STOPS[n].go) STOPS[n].go();
      target = $(STOPS[n].sel);
      if (seen(target)) break;
      n += dir;
    }
    if (n < 0 || n >= STOPS.length) { end(); return; }
    i = n;
    hold(true);
    draw();
  }
  function end() { location.href = location.pathname; }
  function next() { if (i >= STOPS.length - 1) end(); else arrive(i + 1, 1); }
  function back() {
    if (i <= 0) return;
    /* Nothing was pressed to reach this stop, so the one before is on the same screen. */
    if (!STOPS[i].go) { hold(false); var n = i - 1; target = $(STOPS[n].sel); if (seen(target)) { i = n; hold(true); draw(); return; } }
    location.search = "?tour=" + role + "&at=" + (i - 1);
  }

  card.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest("[data-tour]") : null; if (!b) return;
    var k = b.getAttribute("data-tour");
    if (k === "next") next(); else if (k === "back") back(); else end();
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { end(); return; }
    if (e.key !== "Tab") return;
    var f = Array.prototype.filter.call(card.querySelectorAll("button"), function (b) { return !b.disabled; });
    var k = f.indexOf(document.activeElement);
    e.preventDefault();
    f[(k + (e.shiftKey ? -1 : 1) + f.length) % f.length].focus();
  });

  /* Opening part of the way through (after Back): replay every press up to that stop, then show it. */
  var start = Math.min(at, STOPS.length - 1);
  for (var k = 0; k < start; k++) if (STOPS[k].go) STOPS[k].go();
  arrive(start, 1);
  window.TOUR = { count: STOPS.length, at: function () { return i; }, sel: function () { return STOPS[i].sel; } };
})();
