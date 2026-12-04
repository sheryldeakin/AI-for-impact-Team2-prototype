/* board.js: the storyboard version. None of this is needed for the page to be read: with scripts
   off every part is simply there, one under the other.
   1. One part at a time. The page opens on part 1 with Back and Next under it and the row of
      numbers to jump with; "Show all parts on one page" puts every part back in one long page.
      (Asked for by the group, 1 December 2026: the long page felt like too much at once.)
   2. A part is marked "in" the first time it is seen, so it fades in and its example appears.
   3. The number at the top is marked for the part being read.
   4. Each speech bubble's tail points at the head of whoever says it. live-rooms.js writes where
      each head is onto its drawing (data-anchors, in the drawing's units); this turns that into a
      distance along the bubble and sets it as --tail. It runs once the rooms are drawn, when the
      window changes size, and each time a part is shown. */
(function () {
  "use strict";
  var sections = Array.prototype.slice.call(document.querySelectorAll(".sb"));
  if (!sections.length) return;
  var root = document.documentElement;
  root.classList.add("js");
  var links = Array.prototype.slice.call(document.querySelectorAll(".sb-nav a"));
  var pager = document.querySelector(".sb-pager"), back = pager.querySelector(".pg-back"), next = pager.querySelector(".pg-next"), where = pager.querySelector(".pg-at"), all = pager.querySelector(".pg-all");
  var at = 1, paged = true, total = sections.length;

  function tails() {
    sections.forEach(function (sec) {
      var svg = sec.querySelector(".sb-pic svg");
      if (!svg || !svg.getAttribute("data-anchors") || !svg.getScreenCTM()) return;
      var pts = JSON.parse(svg.getAttribute("data-anchors")), m = svg.getScreenCTM();
      Array.prototype.forEach.call(sec.querySelectorAll(".say"), function (b) {
        var who = b.classList.contains("q") ? "sarah" : b.getAttribute("data-who");
        if (!who || !pts[who]) return;
        var r = b.getBoundingClientRect(), x = pts[who][0] * m.a + m.e - r.left;
        b.style.setProperty("--tail", Math.max(22, Math.min(r.width - 22, x)) + "px");
      });
    });
  }
  function mark(n) {
    links.forEach(function (a) { var on = +a.getAttribute("data-n") === n; a.classList.toggle("cur", on); if (on) a.setAttribute("aria-current", "step"); else a.removeAttribute("aria-current"); });
  }

  /* Show one part. byHand is true when the reader asked for it: then the top of the part is brought
     into view and its heading takes the focus, so a screen reader starts reading the new part. */
  function show(n, byHand) {
    at = Math.max(1, Math.min(total, n));
    sections.forEach(function (s, i) { var on = i === at - 1; s.classList.toggle("now", on); if (on) s.classList.add("in"); });
    root.classList.toggle("last", at === total);
    mark(at);
    back.disabled = at === 1;
    next.hidden = at === total;
    where.textContent = "Part " + at + " of " + total;
    if (window.history && history.replaceState) history.replaceState(null, "", "#q" + at);
    [0, 200, 700].forEach(function (ms) { setTimeout(tails, ms); });
    if (byHand) {
      var head = sections[at - 1].querySelector(".sb-title");
      var top = document.querySelector(".sb-nav").getBoundingClientRect().top + window.pageYOffset;
      window.scrollTo(0, top);
      head.setAttribute("tabindex", "-1");
      head.focus({ preventScroll: true });
    }
  }
  function mode(one) {
    paged = one;
    root.classList.toggle("paged", one);
    all.textContent = one ? "Show all " + total + " parts on one page" : "Show one part at a time";
    all.setAttribute("aria-pressed", one ? "false" : "true");
    if (one) show(at, false); else { sections.forEach(function (s) { s.classList.remove("now"); }); setTimeout(tails, 50); }
  }

  back.addEventListener("click", function () { show(at - 1, true); });
  next.addEventListener("click", function () { show(at + 1, true); });
  all.addEventListener("click", function () {
    mode(!paged);
    if (!paged) sections[at - 1].scrollIntoView();
  });
  links.forEach(function (a) {
    a.addEventListener("click", function (e) { if (!paged) return; e.preventDefault(); show(+a.getAttribute("data-n"), true); });
  });
  function fromHash() { var m = /^#q(\d+)$/.exec(location.hash); return m ? +m[1] : 0; }
  window.addEventListener("hashchange", function () { var n = fromHash(); if (paged && n && n !== at) show(n, true); });

  if ("IntersectionObserver" in window) {
    var seen = new IntersectionObserver(function (es) { es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); seen.unobserve(e.target); } }); }, { threshold: 0.2 });
    sections.forEach(function (s) { seen.observe(s); });
    var cur = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting && !paged) { at = +e.target.getAttribute("data-n"); mark(at); } });
    }, { rootMargin: "-45% 0px -45% 0px" });
    sections.forEach(function (s) { cur.observe(s); });
  } else {
    sections.forEach(function (s) { s.classList.add("in"); });
  }
  new MutationObserver(tails).observe(root, { attributes: true, attributeFilter: ["data-live-rooms"] });
  window.addEventListener("resize", tails);
  window.addEventListener("load", tails);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(tails);

  pager.hidden = false;
  at = fromHash() || 1;
  mode(true);
})();
