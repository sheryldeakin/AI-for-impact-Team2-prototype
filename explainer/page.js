/* Who can tell you what: the kind of help in view is lit in the bar at the top, the worked
   examples switch, and the list of places to turn filters by family. Everything on the page is
   readable with this script switched off; it only adds the lighting and the switches. */
(function () {
  "use strict";
  function all(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  /* Light the kind of help the section in view is about. */
  var pills = {}; all(".line li[data-kind]").forEach(function (li) { pills[li.getAttribute("data-kind")] = li; });
  function light(kind) {
    Object.keys(pills).forEach(function (k) {
      pills[k].classList.toggle("on", k === kind);
      var a = pills[k].querySelector("a");
      if (k === kind) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
    });
  }
  /* The section that crosses a line two fifths of the way down the window is the one in view. */
  /* The step-by-step version lights its own bar (walk.js), so this part stands down there. */
  var lit = document.body.classList.contains("walk") ? [] : all("[data-lights]"), queued = false;
  function which() {
    queued = false;
    if (!lit.length) return;
    var y = window.innerHeight * 0.4, kind = "";
    lit.forEach(function (s) { var r = s.getBoundingClientRect(); if (r.top <= y && r.bottom > y) kind = s.getAttribute("data-lights"); });
    light(kind);
  }
  window.addEventListener("scroll", function () { if (!queued) { queued = true; window.requestAnimationFrame(which); } }, { passive: true });
  window.addEventListener("resize", which);
  which();

  /* The court's definitions: one term open at a time. */
  all("[data-terms]").forEach(function (box) {
    var out = box.querySelector(".def");
    function show(b) {
      all("button[data-def]", box).forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      out.innerHTML = '<span class="from">' + b.getAttribute("data-from") + '</span><span class="q">“' + b.getAttribute("data-def") + "”</span>";
    }
    box.addEventListener("click", function (e) { var b = e.target.closest ? e.target.closest("button[data-def]") : null; if (b) show(b); });
  });

  /* The court's words against a simpler version. */
  all("[data-rewrite]").forEach(function (box) {
    var views = { court: box.querySelector("[data-view='court']"), simple: box.querySelector("[data-view='simple']") };
    box.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("button[data-show]") : null; if (!b) return;
      var w = b.getAttribute("data-show");
      all("button[data-show]", box).forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      views.court.hidden = w !== "court"; views.simple.hidden = w !== "simple";
    });
  });

  /* Filter the places to turn by family. */
  var fl = document.querySelector(".filters");
  if (fl) fl.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest("button[data-fam]") : null; if (!b) return;
    var f = b.getAttribute("data-fam");
    all("button[data-fam]", fl).forEach(function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
    all("[data-family]").forEach(function (g) { g.hidden = f !== "all" && g.getAttribute("data-family") !== f; });
    document.getElementById("shown").textContent = all("[data-family]:not([hidden]) .card").length;
  });
})();
