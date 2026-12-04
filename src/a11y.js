/* The accessibility panel and read aloud.

   The panel is the <dialog> in shell.html, opened from the Accessibility button in the masthead
   or the link in the footer. Every change goes to A11Y_PREFS (a11y-prefs.js), which puts it on
   the page at once and keeps it for this tab, or on this device if the person asks.

   Read aloud uses the browser's own speech (the Web Speech API). It reads:
     * the page that is showing, one block at a time, with the block being read marked; or the
       words the person selected, if they selected some before pressing the button;
     * with "Read what I click or tab to" on, whatever is clicked, and the name of each control
       reached with the Tab key.
   It never reads what someone has typed into a box, so a person nearby cannot hear the answers.
   Voices that run on this device are listed first and used unless another is chosen; a voice
   marked "online" sends the words to the company that runs it. Speech stops at once on Quick
   exit and when the page is left. */
(function () {
  "use strict";
  var P = window.A11Y_PREFS;
  var rootEl = document.documentElement;
  var panel = document.getElementById("a11y-panel"), opener = document.getElementById("a11y-open");
  var readBtn = document.getElementById("a11y-read"), readNote = document.getElementById("a11y-read-note");
  var voiceSel = document.getElementById("a11y-voice");
  var bar = document.getElementById("a11y-reader"), barN = document.getElementById("a11y-reader-n"), pauseBtn = document.getElementById("a11y-pause");
  var synth = window.speechSynthesis, canSpeak = !!(synth && window.SpeechSynthesisUtterance);
  var selWords = "";

  function squash(s) { return String(s || "").replace(/\s+/g, " ").trim(); }

  /* ---- the panel ---- */
  function fill() {
    var p = P.get();
    Array.prototype.forEach.call(panel.querySelectorAll("[data-pref]"), function (el) {
      var k = el.getAttribute("data-pref");
      if (el.type === "checkbox") el.checked = !!p[k];
      else if (el.type === "radio") el.checked = el.value === String(p[k]);
      else el.value = p[k];
    });
    if (voiceSel.value !== p.voice) voiceSel.value = "";
  }
  function selectedWords() {
    var s = window.getSelection && window.getSelection();
    if (!s || s.isCollapsed || !s.anchorNode || panel.contains(s.anchorNode)) return "";
    return squash(String(s));
  }
  function open() {
    selWords = selWords || selectedWords();
    readBtn.querySelector("span").textContent = selWords ? "Read the words you selected" : "Read this page aloud";
    fill();
    if (panel.showModal) panel.showModal(); else panel.setAttribute("open", "");
  }
  function close() { if (panel.open) panel.close(); }
  panel.addEventListener("close", function () { selWords = ""; });
  /* A selection is lost when the mouse goes down on a button, so it is kept just before. */
  document.addEventListener("mousedown", function (e) {
    if (e.target.closest && e.target.closest("#a11y-open, [data-a11y='open']")) selWords = selectedWords();
  }, true);
  document.addEventListener("click", function (e) {
    if (e.target.closest && e.target.closest("#a11y-open, [data-a11y='open']")) open();
  });
  document.getElementById("a11y-close").addEventListener("click", close);
  document.getElementById("a11y-done").addEventListener("click", close);
  /* A click on the dimmed page beside the panel closes it. */
  panel.addEventListener("click", function (e) {
    if (e.target !== panel) return;
    var r = panel.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) close();
  });
  panel.addEventListener("change", function (e) {
    var el = e.target, k = el.getAttribute && el.getAttribute("data-pref");
    if (!k) return;
    var p = P.get();
    p[k] = el.type === "checkbox" ? el.checked : el.value;
    P.set(p);
    if ((k === "rate" || k === "voice") && canSpeak) {
      if (reading()) speakAt(); else sayOnce("This is how the voice will sound.");
    }
  });
  document.getElementById("a11y-reset").addEventListener("click", function () { P.reset(); fill(); });

  /* ---- voices ---- */
  var voices = [];
  function english(v) { return /^en(-|_|$)/i.test(v.lang); }
  function loadVoices() {
    var all = synth.getVoices(), en = all.filter(english);
    voices = (en.length ? en : all).slice().sort(function (a, b) {
      return (b.localService - a.localService) || (/en-US/i.test(b.lang) - /en-US/i.test(a.lang)) || a.name.localeCompare(b.name);
    });
    var want = P.get().voice;
    voiceSel.innerHTML = '<option value="">This device’s usual voice</option>' + voices.map(function (v) {
      var label = v.name + (v.localService ? "" : " (online)");
      return '<option value="' + v.name.replace(/&/g, "&amp;").replace(/"/g, "&quot;") + '">' + label.replace(/&/g, "&amp;").replace(/</g, "&lt;") + "</option>";
    }).join("");
    voiceSel.value = voices.some(function (v) { return v.name === want; }) ? want : "";
  }
  /* The chosen voice, else the first that runs on this device, else whatever the browser picks. */
  function pickVoice() {
    var want = P.get().voice, i;
    for (i = 0; i < voices.length; i++) if (voices[i].name === want) return voices[i];
    for (i = 0; i < voices.length; i++) if (voices[i].localService) return voices[i];
    return null;
  }

  /* ---- speaking ---- */
  var queue = [], at = -1, playing = false, lit = null, token = 0;
  function utter(text, onend) {
    var u = new SpeechSynthesisUtterance(text), v = pickVoice(), my = ++token;
    if (v) { u.voice = v; u.lang = v.lang; } else u.lang = "en-US";
    u.rate = parseFloat(P.get().rate) || 1;
    u.onend = u.onerror = function () { if (my === token && onend) onend(); };
    synth.speak(u);
  }
  function light(el) {
    if (lit) lit.classList.remove("a11y-reading");
    lit = el || null;
    if (!lit) return;
    lit.classList.add("a11y-reading");
    var r = lit.getBoundingClientRect();
    if (r.top < 60 || r.bottom > window.innerHeight - 90) lit.scrollIntoView({ block: "center", behavior: P.get().motion ? "auto" : "smooth" });
  }
  function reading() { return at >= 0 && queue.length > 0; }
  function stop() {
    token++;
    if (canSpeak) synth.cancel();
    queue = []; at = -1; playing = false;
    light(null);
    bar.hidden = true;
  }
  /* One short thing, said once: a control's name, a sample of the voice. */
  function sayOnce(text) {
    stop();
    if (text) utter(text);
  }
  function drawBar() {
    bar.hidden = false;
    barN.textContent = queue.length > 1 ? (at + 1) + " of " + queue.length : "";
    pauseBtn.textContent = playing ? "Pause" : "Resume";
    document.getElementById("a11y-prev").disabled = at <= 0;
    document.getElementById("a11y-next").disabled = at >= queue.length - 1;
  }
  function speakAt() {
    if (!reading()) return;
    if (at >= queue.length) { stop(); return; }
    var c = queue[at];
    /* The page moved on (another tab, another step): stop rather than read what is no longer there. */
    if (c.el && (!c.el.isConnected || !shown(c.el))) { stop(); return; }
    playing = true;
    light(c.el);
    drawBar();
    token++;
    synth.cancel();
    utter(c.text, function () { at++; speakAt(); });
  }
  function readList(list) {
    stop();
    if (!canSpeak) return;
    if (!list.length) { utter("There are no words to read here."); return; }
    queue = list; at = 0;
    speakAt();
  }
  /* Pause cancels and remembers the place; Resume starts that block again. Browsers' own pause
     is unreliable with some voices. */
  pauseBtn.addEventListener("click", function () {
    if (!reading()) return;
    if (playing) { playing = false; token++; synth.cancel(); drawBar(); } else speakAt();
  });
  document.getElementById("a11y-stop").addEventListener("click", stop);
  document.getElementById("a11y-prev").addEventListener("click", function () { if (at > 0) { at--; speakAt(); } });
  document.getElementById("a11y-next").addEventListener("click", function () { if (at < queue.length - 1) { at++; speakAt(); } });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && reading() && !panel.open) stop(); });
  document.getElementById("quick-exit").addEventListener("click", stop, true);
  window.addEventListener("pagehide", function () { if (canSpeak) synth.cancel(); });

  /* ---- what to read: the words on screen, in page order, in blocks ---- */
  var SKIP = "script,style,noscript,template,svg,[aria-hidden='true'],#a11y-reader,#a11y-panel,.proto";
  function shown(el) {
    if (el.checkVisibility) return el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true });
    return !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length);
  }
  function blockOf(el, top) {
    while (el && el !== top) {
      var d = getComputedStyle(el).display;
      if (d !== "inline" && d !== "contents") return el;
      el = el.parentElement;
    }
    return top;
  }
  /* Long blocks are cut at sentence ends, so no one piece runs long (some voices stop after about 15 seconds). */
  function sentences(t) {
    if (t.length <= 220) return [t];
    var parts = t.match(/[^.!?;:]+[.!?;:]+["”’)\]]*\s*|[^.!?;:]+$/g) || [t], out = [], cur = "";
    parts.forEach(function (s) {
      if (cur && (cur + s).length > 220) { out.push(cur.trim()); cur = ""; }
      cur += s;
    });
    if (cur.trim()) out.push(cur.trim());
    return out;
  }
  function chunksIn(top) {
    var raw = [], last = null, n;
    var walker = document.createTreeWalker(top, NodeFilter.SHOW_TEXT, {
      acceptNode: function (t) {
        var p = t.parentElement;
        if (!/\S/.test(t.nodeValue) || !p || p.closest(SKIP) || !shown(p)) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    while ((n = walker.nextNode())) {
      var b = blockOf(n.parentElement, top);
      if (last && last.el === b) last.text += n.nodeValue;
      else { last = { el: b, text: n.nodeValue }; raw.push(last); }
    }
    var out = [];
    raw.forEach(function (c) { var t = squash(c.text); if (t) sentences(t).forEach(function (s) { out.push({ el: c.el, text: s }); }); });
    return out;
  }
  /* The page showing now: the public page, or the signed-in view. The guide is read by clicking it. */
  function pageRoot() {
    if (rootEl.classList.contains("at-home")) return document.querySelector("#front > section:not([hidden])") || document.getElementById("front");
    return document.querySelector(".layout .view:not([hidden])") || document.querySelector(".layout main");
  }
  function readPage() {
    var words = selWords;
    close();
    if (words) readList(sentences(words).map(function (s) { return { el: null, text: s }; }));
    else readList(chunksIn(pageRoot()));
    if (reading()) pauseBtn.focus();
  }
  readBtn.addEventListener("click", readPage);

  /* ---- read what I click or tab to ---- */
  var ROLE = { A: "link", BUTTON: "button", SELECT: "list", TEXTAREA: "text box", SUMMARY: "button" };
  var INPUT = { checkbox: "check box", radio: "choice", date: "date", password: "password box" };
  var CONTROL = "a[href],button,input,select,textarea,summary,[role='tab'],[role='button'],[tabindex]:not([tabindex='-1'])";
  function nameOf(el) {
    var n = el.getAttribute("aria-label") || "", by = el.getAttribute("aria-labelledby");
    if (!n && by) n = by.split(/\s+/).map(function (id) { var x = document.getElementById(id); return x ? x.textContent : ""; }).join(" ");
    if (!n && el.labels && el.labels.length) n = el.labels[0].innerText;
    if (!n && el.tagName !== "INPUT" && el.tagName !== "TEXTAREA") n = el.innerText;
    if (!n) n = el.getAttribute("placeholder") || el.title || "";
    n = squash(n);
    var role = el.getAttribute("role") || ROLE[el.tagName] || "";
    if (el.tagName === "INPUT") role = INPUT[el.type] || "text box";
    if (el.type === "checkbox" || el.type === "radio") role += el.checked ? ", chosen" : ", not chosen";
    if (el.getAttribute("aria-selected") === "true") role += ", selected";
    if (el.tagName === "SELECT" && el.selectedIndex >= 0) n += ", " + squash(el.options[el.selectedIndex].text);
    return n + (role ? ", " + role : "");
  }
  function onFor() { return canSpeak && P.get().clickRead; }
  var lastSaid = "", lastAt = 0;
  function sayFresh(text) {
    var now = Date.now();
    if (text === lastSaid && now - lastAt < 600) return;
    lastSaid = text; lastAt = now;
    sayOnce(text);
  }
  document.addEventListener("click", function (e) {
    if (!onFor() || !(e.target instanceof Element)) return;
    var t = e.target;
    if (t.closest("#a11y-panel, #a11y-reader, #a11y-open, [data-a11y], #quick-exit")) return;
    /* A label passes its click on to its box; the box is read then, with its new state. */
    if (t.closest("label") && t.closest("label").control && t.tagName !== "INPUT") return;
    var sel = selectedWords();
    if (sel) { readList(sentences(sel).map(function (s) { return { el: null, text: s }; })); return; }
    var ctl = t.closest(CONTROL);
    if (ctl) { sayFresh(nameOf(ctl)); return; }
    var list = chunksIn(blockOf(t, document.body));
    /* A click on empty space in a big container is not a request to hear the whole page. */
    if (list.length && list.length <= 8) readList(list);
  });
  document.addEventListener("focusin", function (e) {
    var t = e.target;
    if (!onFor() || !(t instanceof Element) || t.closest("#a11y-reader")) return;
    var vis = false;
    try { vis = t.matches(":focus-visible"); } catch (err) { vis = true; }
    if (vis && t.matches(CONTROL)) sayFresh(nameOf(t));
  });

  /* ---- a browser that cannot speak ---- */
  if (canSpeak) {
    loadVoices();
    if (synth.addEventListener) synth.addEventListener("voiceschanged", loadVoices);
    else synth.onvoiceschanged = loadVoices;
  } else {
    readBtn.disabled = true;
    readNote.textContent = "This browser cannot read aloud. Your device’s own screen reader or read-aloud tool can.";
    Array.prototype.forEach.call(panel.querySelectorAll("[data-pref='clickRead'], [data-pref='rate'], #a11y-voice"), function (el) { el.disabled = true; });
  }

  window.A11Y = { open: open, close: close, readPage: readPage, stop: stop, chunks: function () { return chunksIn(pageRoot()); }, reading: reading };
})();
