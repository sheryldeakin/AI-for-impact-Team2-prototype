/* Walk with Sarah: shows one screen at a time, opens the answer for whoever the reader chooses,
   marks a choice right or not and says why, and ticks each kind of help once its lesson has
   been seen. Nothing is stored and nothing is sent. With this script off the page shows every
   screen and every answer in order (see walk.css). */
(function () {
  "use strict";
  function all(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  var root = document.documentElement, screens = all(".screen"), at = 0, learned = {};
  if (!screens.length) return;
  root.classList.add("js");
  var back = document.querySelector("[data-back]"), next = document.querySelector("[data-next]");
  var where = document.querySelector("[data-where]"), bar = document.querySelector("[data-fill]");
  var meter = {}; all(".meter li[data-kind]").forEach(function (li) { meter[li.getAttribute("data-kind")] = li; });

  function paint() {
    var kind = screens[at].getAttribute("data-kind");
    Object.keys(meter).forEach(function (k) {
      meter[k].classList.toggle("on", k === kind);
      meter[k].classList.toggle("learned", !!learned[k]);
      if (k === kind) meter[k].setAttribute("aria-current", "step"); else meter[k].removeAttribute("aria-current");
    });
  }
  function show(n, quiet) {
    at = Math.max(0, Math.min(screens.length - 1, n));
    screens.forEach(function (s, i) { s.classList.toggle("on", i === at); });
    back.disabled = at === 0;
    next.disabled = at === screens.length - 1;
    next.textContent = at === 0 ? "Begin" : "Next";
    where.textContent = "Step " + (at + 1) + " of " + screens.length;
    bar.style.width = (100 * at / (screens.length - 1)) + "%";
    paint();
    if (!quiet) {
      window.scrollTo(0, 0);
      var h = screens[at].querySelector("h1, h2"); if (h) h.focus({ preventScroll: true });
      try { history.replaceState(null, "", "#step-" + (at + 1)); } catch (e) { /* a file opened from disk may refuse */ }
    }
  }
  back.addEventListener("click", function () { show(at - 1); });
  next.addEventListener("click", function () { show(at + 1); });
  document.addEventListener("keydown", function (e) {
    var t = e.target.tagName;
    if (t === "INPUT" || t === "TEXTAREA" || t === "SELECT" || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "ArrowRight") show(at + 1); else if (e.key === "ArrowLeft") show(at - 1);
  });

  /* Who she could ask: each choice opens that answer and leaves the earlier ones open. */
  all("[data-asking]").forEach(function (box) {
    var after = box.parentNode.querySelector("[data-after]"), opened = box.querySelector("[data-opened]");
    box.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("button[data-ask]") : null; if (!b) return;
      b.setAttribute("aria-pressed", "true");
      var a = box.querySelector("[data-answer='" + b.getAttribute("data-ask") + "']");
      a.classList.add("on");
      a.parentNode.insertBefore(a, a.parentNode.firstChild);
      opened.textContent = all("button[aria-pressed='true']", box).length;
      if (after && !after.classList.contains("on")) {
        after.classList.add("on");
        var L = after.querySelector("[data-learn]");
        if (L) { learned[L.getAttribute("data-learn")] = true; paint(); }
      }
    });
  });

  /* Which wording keeps the meaning. */
  all("[data-pick]").forEach(function (box) {
    box.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("button[data-pickopt]") : null; if (!b) return;
      all("button[data-pickopt]", box).forEach(function (x) { x.classList.remove("right", "wrong"); x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      b.classList.add(b.hasAttribute("data-right") ? "right" : "wrong");
      all(".fb", box).forEach(function (f) { f.classList.toggle("on", f.getAttribute("data-fb") === b.getAttribute("data-pickopt")); });
    });
  });

  /* Sorting a question into a kind of help: the first choice is marked, the right one shown, the reason given. */
  var score = 0;
  all("li[data-q]").forEach(function (li) {
    li.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("button[data-opt]") : null; if (!b || li.hasAttribute("data-answered")) return;
      li.setAttribute("data-answered", "1");
      var ok = b.hasAttribute("data-right");
      b.classList.add(ok ? "right" : "wrong");
      b.setAttribute("aria-pressed", "true");
      all("button[data-opt]", li).forEach(function (x) { if (x.hasAttribute("data-right")) x.classList.add("right"); x.setAttribute("aria-disabled", "true"); });
      var fb = li.querySelector(".fb");
      fb.classList.add("on");
      if (!fb.querySelector(".verdict")) fb.insertAdjacentHTML("afterbegin", '<b class="verdict">' + (ok ? "Yes. " : "Not quite. ") + "</b>");
      var quiz = li.closest("[data-quiz]");
      if (quiz) {
        if (ok) score++;
        var left = all("li[data-q]:not([data-answered])", quiz).length, done = document.querySelector("[data-done]");
        if (!left && done) { done.querySelector("[data-score]").textContent = score; done.hidden = false; }
      }
    });
  });

  var restart = document.querySelector("[data-restart]");
  if (restart) restart.addEventListener("click", function () { window.location.href = window.location.pathname; });

  /* A link to a step (…#step-6) opens on that step, and so does changing the address by hand. */
  function fromAddress(quiet) { var m = /#step-(\d+)/.exec(window.location.hash); show(m ? +m[1] - 1 : 0, quiet); }
  window.addEventListener("hashchange", function () { fromAddress(false); });
  fromAddress(true);
})();
