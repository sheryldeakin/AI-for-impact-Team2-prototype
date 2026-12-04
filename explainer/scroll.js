/* The scrolling version: the caption nearest the middle of the window decides what the picture
   shows, by copying its scene, room and layer onto the stage. All the movement is CSS, switched
   by those three attributes (see scroll.css). */
(function () {
  "use strict";
  var steps = Array.prototype.slice.call(document.querySelectorAll(".step")), stage = document.querySelector(".stage");
  if (!steps.length || !stage) return;
  document.documentElement.classList.add("js");
  var count = document.querySelector("[data-count]"), title = document.querySelector("[data-title-out]"), queued = false, now = -1, shown = -2;
  var grid = document.querySelector(".scrolly-grid"), fade = !!grid && document.body.classList.contains("fade");
  function pick() {
    queued = false;
    /* On a phone the picture covers the top of the window, so "the middle" is the middle of what is left. */
    var top = window.matchMedia("(max-width:900px)").matches ? stage.getBoundingClientRect().bottom : 0;
    var mid = top + (window.innerHeight - top) / 2, best = 0, gap = Infinity;
    steps.forEach(function (s, i) {
      var r = s.getBoundingClientRect(), d = Math.abs((r.top + r.bottom) / 2 - mid);
      if (r.top <= mid && r.bottom >= mid) d = 0;
      if (d < gap) { gap = d; best = i; }
    });
    /* Where captions stay in place and fade (body.fade), one is lit only while the picture is pinned,
       so a fixed caption never shows over the page's opening or its end. */
    var lit = best;
    if (fade) { var g = grid.getBoundingClientRect(); if (!(g.top < window.innerHeight * 0.4 && g.bottom > window.innerHeight * 0.6)) lit = -1; }
    if (best === now && lit === shown) return;
    now = best; shown = lit;
    steps.forEach(function (s, i) { s.classList.toggle("on", i === lit); });
    ["scene", "bg", "layer"].forEach(function (k) { stage.setAttribute("data-" + k, steps[best].getAttribute("data-" + k)); });
    if (count) count.textContent = best + 1;
    /* a page may give each step a heading (data-title) and a place to show it beside the count */
    if (title) title.textContent = steps[best].getAttribute("data-title") || "";
  }
  function queue() { if (!queued) { queued = true; window.requestAnimationFrame(pick); } }
  window.addEventListener("scroll", queue, { passive: true });
  window.addEventListener("resize", queue);
  pick();
})();
