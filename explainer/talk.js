/* talk.js: fit the scene and its words to the window, whatever its size.
   A step has two pieces of text: the question (.say.q) and the answer (.say.a). The panel on the
   right has a fixed share of the window. live-rooms.js writes where each person's head is onto
   its drawing (data-anchors, in the drawing's own units; the room is 600 by 320, floor at 270).

   For the step that is showing, place() works out three things in this order:
     1. How big the room can be drawn. Never bigger than the window's height allows, and small
        enough that, side by side, the question bubble, Sarah, anyone she is talking to and the
        panel all fit across the window, and that the answer fits above the tallest head.
     2. Where the room sits: the floor stays at the same height on every step, and the group
        (bubble and people) is centred in the space left of the panel.
     3. Where the words go: the question beside Sarah's head with its tail toward her; an answer
        from a person above that person with its tail pointing down; an answer in the page's own
        voice as a caption box across the top.
   It sets the drawing's viewBox for 1 and 2 and left, top and width on the two pieces for 3.
   It runs when the step changes, when the page scrolls or the window changes size, and once the
   rooms are drawn. On a phone-width window, or with scripts off, it does nothing: the stylesheet
   shows the room as a band and the same words as an ordinary caption. */
(function () {
  "use strict";
  var stage = document.querySelector(".stage"), wide = window.matchMedia("(min-width:901px) and (min-height:560px)");
  if (!stage || !document.body.classList.contains("talk")) return;
  var panel = stage.querySelector(".panel"), FLOOR = 270, BODY = 46, HEAD = 20, MARGIN = 24, GAP = 30;

  function place() {
    document.documentElement.classList.toggle("talking", wide.matches);
    var step = document.querySelector(".step.on"), i;
    if (!wide.matches) {  // back to the stylesheet's own framing
      var all = stage.querySelectorAll(".bg svg[data-fitted]");
      for (i = 0; i < all.length; i++) { all[i].setAttribute("viewBox", "0 0 600 320"); all[i].setAttribute("preserveAspectRatio", "xMidYMid slice"); all[i].removeAttribute("data-fitted"); }
      return;
    }
    if (!step) return;
    var room = stage.querySelector('.bg[data-bg="' + stage.getAttribute("data-bg") + '"] svg');
    if (!room || !room.getAttribute("data-anchors")) return;
    var at = JSON.parse(room.getAttribute("data-anchors")), q = step.querySelector(".say.q"), a = step.querySelector(".say.a");
    if (!at.sarah || !q || !a) return;
    var sr = stage.getBoundingClientRect(), W = sr.width, H = sr.height;
    var panelOn = step.getAttribute("data-layer") !== "", freeR = panelOn ? panel.getBoundingClientRect().left - sr.left - 18 : W - MARGIN;
    var who = a.getAttribute("data-who"), speaker = who && at[who] ? at[who] : null, k, span = 0, top = at.sarah[2];
    for (k in at) { span = Math.max(span, at[k][0] - at.sarah[0]); top = Math.min(top, at[k][2]); }

    // 1. how big
    var aw = Math.min(speaker ? 360 : 520, freeR - 2 * MARGIN);
    a.style.width = aw + "px";
    var ah = a.offsetHeight, s0 = H / 320, qw = 300;
    var fit = function () { return (freeR - MARGIN - qw - GAP) / (HEAD + span + BODY); };
    if (fit() < 0.75 * s0) qw = 220;
    var s = Math.max(0.45 * s0, Math.min(s0, fit(), (H * 0.84 - (22 + ah + 44)) / (FLOOR - top)));

    // 2. where
    var group = qw + GAP + (HEAD + span + BODY) * s, slack = Math.max(0, freeR - MARGIN - group);
    var herX = MARGIN + slack / 2 + qw + GAP + HEAD * s, ox = herX - s * at.sarah[0], oy = H * 0.84 - s * FLOOR;
    room.setAttribute("viewBox", (-ox / s) + " " + (-oy / s) + " " + (W / s) + " " + (H / s));
    room.setAttribute("preserveAspectRatio", "none");
    room.setAttribute("data-fitted", "1");
    var px = function (p) { return { x: sr.left + ox + s * p[0], mid: sr.top + oy + s * p[1], top: sr.top + oy + s * p[2] }; };
    var her = px(at.sarah), from = speaker ? px(speaker) : null, edge = sr.left + freeR;

    // 3. the words
    var ax, ay;
    if (from) {
      ax = Math.max(sr.left + MARGIN, Math.min(from.x - aw / 2, edge - aw));
      ay = Math.max(sr.top + 12, from.top - 26 - ah);
      a.style.setProperty("--tail", Math.max(24, Math.min(aw - 24, from.x - ax)) + "px");
    } else {
      ax = Math.max(sr.left + MARGIN, Math.min(her.x - aw / 2, edge - aw));
      ay = Math.max(0, sr.top) + 22;
    }
    a.style.left = ax + "px"; a.style.top = ay + "px";
    q.style.width = qw + "px";
    var qx = her.x - HEAD * s - GAP - qw, qy = her.mid - q.offsetHeight / 2;
    if (qx < ax + aw + 10 && ax < qx + qw + 10) qy = Math.max(qy, ay + ah + 12);
    q.style.left = qx + "px"; q.style.top = qy + "px";
    q.style.setProperty("--tail", Math.max(18, Math.min(q.offsetHeight - 18, her.mid - qy)) + "px");
  }

  new MutationObserver(place).observe(stage, { attributes: true, attributeFilter: ["data-scene", "data-bg"] });
  new MutationObserver(place).observe(document.documentElement, { attributes: true, attributeFilter: ["data-live-rooms"] });
  var steps = document.querySelector(".steps-col");
  if (steps) new MutationObserver(place).observe(steps, { attributes: true, attributeFilter: ["class"], subtree: true });
  /* Until the picture is pinned to the top of the window it moves with the page, and so must the words. */
  var queued = false;
  window.addEventListener("scroll", function () { if (!queued) { queued = true; window.requestAnimationFrame(function () { queued = false; place(); }); } }, { passive: true });
  window.addEventListener("resize", place);
  window.addEventListener("load", place);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(place);
  place();
})();
