// A court quotation in two wordings: simpler language, and the court's exact language.
// Both wordings are written into the page together. One switch in the section bar (shell.html, .words) picks
// which one shows, for every quotation at once, by setting data-words on <html>; the style sheet hides the
// other. Nothing is redrawn and no answer is touched, so the switch cannot change how the petition behaves.
// The simpler version is written ahead of time (src/plain.json) and says under it that it is the
// site's wording; nothing is rewritten while someone reads. A quotation with no simpler version is shown as it
// always was, whichever way the switch is set.
(function (root) {
  "use strict";
  var PLAIN = root.PLAIN || {}, chosen = "plain";
  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  // PLAIN._hold lists quotations whose simpler version is drafted but not shown: definitions whose words are set
  // by law, where a plainer word can change what the law covers. They show the court's words alone until court
  // staff approve a simpler version. The switch's third setting ("all") shows the draft instead, marked as a
  // draft the court has not reviewed; under the two other settings a held definition is the court's words.
  var HOLD = PLAIN._hold || [];
  function has(key) { return !!(key && typeof PLAIN[key] === "string" && key.charAt(0) !== "_" && HOLD.indexOf(key) < 0); }
  function draft(key) { return !!(key && typeof PLAIN[key] === "string" && key.charAt(0) !== "_" && HOLD.indexOf(key) >= 0); }
  function text(key) { return has(key) ? PLAIN[key] : ""; }
  // Draw the same text twice with a caller's marker that remembers which defined words it has marked on this
  // screen: both wordings must mark the same words, so each starts from the same memory and the memory ends merged.
  function marked(key, exactText, seen, mark) {
    var forPlain = {}, k;
    for (k in seen) forPlain[k] = seen[k];
    var exact = mark(exactText, seen), plain = has(key) || draft(key) ? mark(PLAIN[key], forPlain) : "";
    for (k in forPlain) seen[k] = forPlain[k];
    return { exact: exact, plain: plain };
  }
  // exactHtml is the quotation already drawn the way the caller draws it (quotation marks, marked terms).
  // plainHtml, when given, is the simpler version already drawn by the caller (so defined words get their ? there too).
  function block(key, exactHtml, plainHtml) {
    /* A held definition: the court's words, and its draft for the third setting. Its panes carry their own
       attribute, so "every quotation shows the simpler pane" stays true of the ones that have a checked version. */
    if (draft(key)) return '<span class="tw" data-twd><span class="tw-pane" data-twdpane="draft"><span>' + (plainHtml || esc(PLAIN[key])) +
      '</span><span class="tw-ours tw-draft">The site’s draft of a legal definition. The court has not reviewed it.</span></span>' +
      '<span class="tw-pane" data-twdpane="exact">' + exactHtml + "</span></span>";
    if (!has(key)) return exactHtml;
    return '<span class="tw" data-tw><span class="tw-pane" data-twpane="plain"><span>' + (plainHtml || esc(PLAIN[key])) +
      '</span><span class="tw-ours">The site’s wording, not the court’s.</span></span>' +
      '<span class="tw-pane" data-twpane="exact">' + exactHtml + "</span></span>";
  }
  function show(which) {
    chosen = which === "exact" ? "exact" : (which === "all" ? "all" : "plain");
    if (typeof document === "undefined") return;
    document.documentElement.setAttribute("data-words", chosen);
    [].forEach.call(document.querySelectorAll("button[data-words]"), function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-words") === chosen ? "true" : "false");
    });
  }
  if (typeof document !== "undefined") {
    document.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("button[data-words]") : null;
      if (b) show(b.getAttribute("data-words"));
    });
  }
  var api = { block: block, marked: marked, text: text, has: has, draft: draft, show: show, chosen: function () { return chosen; } };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.TWOWAYS = api;
})(typeof window !== "undefined" ? window : globalThis);
