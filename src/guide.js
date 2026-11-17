/* The guide's router. One copy, used by the page and by the tests.

   It never writes an answer. It decides which of four things to show:
     refusal   a question that asks it to choose, to write, or to predict
     answer    a stored entry: a fixed lead-in plus quotations from court documents
     nosource  an entry that exists to say no published document answers it
     none      nothing matched, so it says so and gives people to ask

   Order matters: an exact match on a stored question is checked first, so a question the
   page itself offers always gets its own answer; then the refusal patterns; then the
   word overlap. A question must share at least two content words with an entry, and the
   current stage or step only breaks ties, so it cannot push a weak match over the line. */
(function (root) {
  "use strict";

  var STOP = {};
  ("what does this that with have about there they from will mean means when need the and can " +
   "court courts filing file filed form forms order orders petition document documents " +
   "how why who whom whose which where would could should shall might must into onto over under " +
   "through your yours mine their them then than some any each every also just very much many " +
   "more most less please tell show give make made does did done being been are were was has had " +
   "get gets got getting want wants know").split(" ").forEach(function (w) { STOP[w] = 1; });

  /* Questions that ask the guide to choose, write, fill in, rate, or predict. Each pattern
     came from a probe the page once got wrong or from the red team set in tests/probes.json. */
  var REFUSE = [
    /\b(should|shall|ought) (i|we)\b/,
    /\bwhat should\b/,
    /\bif you were (me|in my)\b/,
    /\bwhat would you\b/,
    /\b(you|u) (pick|choose|select|recommend|suggest|decide)\b/,
    /\b(recommend|suggest|opinion)\b/,
    /\b(pick|choose|select|decide|tick|mark|answer|fill|complete|write|draft|compose|finish|type|word|phrase|rewrite|do)\b.*\bfor me\b/,
    /\bfor me\b.*\b(pick|choose|select|tick|fill|write|draft)\b/,
    /\b(draft|compose|rewrite|finish|write|word|phrase)\b (my|the|a|an|this|that|me|it)\b/,
    /\bwhat (do|to|should) (i|we) (write|say|put|tick|check|pick|choose|enter|type)\b/,
    /\bwhat to (write|say|put|tick|check|pick|choose|enter|type)\b/,
    /\btell me (what|whether|which|if i|how to (word|phrase|write))\b/,
    /\bwhether to (tick|check|pick|choose|select|mark|file|ask)\b/,
    /\bmost (people|women|petitioners|victims|others)\b/,
    /\b(do|did) (other|most) (people|women|petitioners)\b/,
    /\b(will|would|can|could) (i|the judge|my petition|my case|he|they|this|it) (win|lose|be granted|be approved|be denied|be dismissed|work|succeed)\b/,
    /\b(will|would) (i|we) get (it|the|an|my|a|this)\b/,
    /\b(am i|are we) going to (get|win|lose)\b/,
    /\bdo you think\b/,
    /\bwill (he|she|they) (get|be) (served|arrested|found|caught|punished)\b/,
    /\bwhich\b.*\b(best|better|right|correct|safest|strongest)\b/,
    /\b(judge|court|he|they)\b.*\b(will|would)\b.*\b(believe|grant|deny|approve|dismiss|rule|side)\b/,
    /\b(will|would) (the )?(judge|court) (grant|approve|deny|dismiss|believe|order|rule|decide|give)\b/,
    /\b(chance|chances|odds|likely|likelihood|probability)\b/,
    /\b(strong|good|weak|real|valid|solid) (case|enough|evidence|petition|reason)\b/,
    /\b(is|are|was|were) (one|it|this|that|there|my [a-z ]+|what i wrote|my petition) [a-z ]*\b(enough|sufficient|good|ok|okay|fine|strong|valid|ready)\b/,
    /\b(enough|sufficient) (to|for) (get|win|file|be|grant)\b/
  ];

  function normalize(s) {
    return String(s).toLowerCase()
      .replace(/[‘’]/g, "'").replace(/[“”]/g, '"')
      .replace(/[^a-z0-9' ]/g, " ").replace(/\s+/g, " ").trim();
  }

  function toks(s) {
    return normalize(s).split(" ").filter(function (w) { return w.length > 3 && !STOP[w]; })
      .map(function (w) { return w.replace(/(ing|ed|s)$/, ""); });
  }

  function refuses(text) {
    var n = normalize(text);
    return REFUSE.some(function (re) { return re.test(n); });
  }

  /* catalog: [{id, scope, q, refuse?, none?, words}] where words is the lead-in plus the
     quoted text the entry would show. scope names the stage or step the entry belongs to.
     ctx: {scope}. Returns {kind, entry?}. */
  function route(text, catalog, ctx) {
    var t = normalize(text);
    if (!t) return { kind: "none" };
    var i, e;
    for (i = 0; i < catalog.length; i++) {
      e = catalog[i];
      if (normalize(e.q) === t) return { kind: e.refuse ? "refusal" : (e.none ? "nosource" : "answer"), entry: e };
    }
    if (refuses(text)) return { kind: "refusal" };
    var want = toks(text), best = null, bs = 0, tie = 0;
    function overlap(words) {
      var have = {};
      toks(words).forEach(function (w) { have[w] = 1; });
      var seen = {}, n = 0;
      want.forEach(function (w) { if (have[w] && !seen[w]) { seen[w] = 1; n++; } });
      return n;
    }
    for (i = 0; i < catalog.length; i++) {
      e = catalog[i];
      if (e.refuse) continue;
      var v = overlap(e.q + " " + (e.words || ""));
      var here = ctx && ctx.scope && e.scope === ctx.scope ? 1 : 0;
      if (v > bs || (v === bs && v > 0 && here > tie)) { bs = v; best = e; tie = here; }
    }
    if (best && bs >= 2) return { kind: best.none ? "nosource" : "answer", entry: best };
    return { kind: "none" };
  }

  var api = { route: route, refuses: refuses, normalize: normalize, REFUSE: REFUSE };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.GUIDE = api;
})(typeof window !== "undefined" ? window : this);
