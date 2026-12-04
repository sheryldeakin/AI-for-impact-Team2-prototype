/* The guide's router. One copy, used by the page and by the tests.

   It never writes an answer. It decides which of five things to show:
     refusal   a question that asks it to choose, to write, or to predict
     answer    a stored entry: a fixed lead-in plus quotations from court documents
     nosource  an entry that exists to say no published document answers it
     suggest   up to three stored questions, when a typed question comes near them but not near
               enough to answer. The person picks one, so a near miss is never shown as the answer.
     none      nothing matched, so it says so and gives people to ask

   Order matters: an exact match on a stored question is checked first, so a question the
   page itself offers always gets its own answer; then the refusal patterns; then the score.

   The score, from 0 to 1, has two parts.
     How much of the typed question the entry covers. Each word counts for as much as it is rare
     among the stored entries, so "harassment" counts for more than "long". A word in the entry's
     own question counts in full, in its lead-in 0.6, only in its quotations 0.35. A word that no
     entry uses counts in full against all of them: it usually means the question is about
     something we hold nothing on ("custody", "divorce").
     How much of the entry's own question the typed question covers. "Is it free?" is all of
     "Does it cost anything?" but only half of "Will I be charged for texts?".
   score = typed coverage x (0.6 + 0.4 x entry coverage). Then:
     answer    the best entry scores at least ANSWER, leads every entry with a different answer by GAP,
               and the question does not name two things that two different entries are about
     suggest   the best entry scores at least SUGGEST: it and up to two others close to it
     none      otherwise
   The current stage or step only breaks ties in the order, so it cannot push a weak match over a line.

   Before scoring, words(): lower case, a few fixed phrases made into one word ("ex parte",
   "court date"), words that mean the same thing here made into one (SAME), and endings cut so
   "lives", "lived" and "living" are one word. SAME is short on purpose and every group is checked
   against the stored questions: "charge" is left out because "criminal charge" is not a cost. */
(function (root) {
  "use strict";

  var STOP = {};
  ("what does this that with have about there they from will mean means when need the and can " +
   "court courts filing file filed form forms order orders petition document documents " +
   "how why who whom whose which where would could should shall might must into onto over under " +
   "through your yours mine their them then than some any each every also just very much many " +
   "more most less please tell show give make made does did done being been are were was has had " +
   "get gets got getting want wants know " +
   "you his her him she hers for not but all out off yet its our now way lot too one may let " +
   "dont cant wont didnt doesnt isnt arent wasnt aint ive ill youre thats theres heres cannot " +
   /* Words in almost any question that say nothing about which one: "someone" made "Does it have
      to be someone in my family?" answer "What if I leave someone off?". */
   "someone somebody anyone anybody everyone everybody something anything nothing " +
   "happen happens happened find finds found take takes took first here while " +
   "difference differences different between versus extra additional").split(" ").forEach(function (w) { STOP[w] = 1; });

  /* Phrases that are one idea, made into one word before the words are split. A phrase we hold
     nothing on becomes a word no entry has ("child support" is not "support" and not "child"). */
  var PHRASES = [
    [/ child support /g, " childsupport "],
    /* "will he find out my address" asks whether it stays secret, not what an address is for */
    [/ (?:find(?:s|ing)? out|finds?|know|knows|learn|learns|see|sees|get|gets|have|has) (?:my |our )?(?:new |home |current )?(?:address|where (?:i|we) (?:live|lives|living|stay|stays|staying|am)) /g, " address secret "],
    /* "will he know I filed" asks whether he is told */
    [/ (he|she|they|respondent|abuser) (?:will |would |going to |gonna )?(?:find(?:s|ing)? out|know|knows|learn|learns|hear|hears)(?= (?:about |that )?(?:i|it|this|the petition|my petition) )/g, " $1 notify"],
    [/ find(?:s|ing)? out /g, " see "],
    /* What to bring to a hearing is what the instructions say about preparing for it */
    [/ (?:should|do|must|can|to) (?:i |we )?(?:bring|take|carry|wear|have ready) (?:to|for|with|on) /g, " prepare bring for "],
    [/ (?:to |in )?(?:out of (?:the )?state|out of indiana|outside (?:of )?indiana|(?:another|other|a different|different) states?) /g, " other state "],
    /* "where he lives" is an address, not how long someone has lived in Indiana */
    [/ where (?:he|she|they|i|we) (?:lives?|stays?|living|staying) /g, " address "],
    [/ (?:go|goes|going|come|coming) to (?:the |my |a )?(?:hearing|court) /g, " attend hearing "],
    [/ stop (?:my |the |this )?(?:filing|petition|case) /g, " cancel "],
    [/ (?:give|gives|giving|given|hand|hands|deliver|delivers) (?:him |her |them |the respondent )?(?:the )?papers /g, " serve "],
    [/ (?:give|gives|given|hand|handed|deliver|delivered) (?:it |the order |the papers )?to (?:the )?(?:other person|other party|respondent|him|her|them) /g, " serve "],
    [/ ex parte /g, " exparte "],
    [/ pro se /g, " prose "],
    [/ confidential (?:form|sheet) /g, " confform "],
    [/ court dates? /g, " hearing "],
    [/ show(?:s|ed|ing)? up /g, " attend "],
    [/ (?:sent|send|sends|sending|kicked) (?:it |them |this |my petition |my filing )?back /g, " return "],
    [/ dates? of birth | birth ?days? | dob /g, " birth "],
    [/ law enforcement | cops? | sheriff /g, " police "],
    [/ e mail /g, " email "],
    /* "he keeps calling" is repeated calling, not "keep" as in keeping a phone number */
    [/ (?:keeps|kept|keeping|keep on) (?=[a-z]+ing )/g, " repeated "],
    /* "texting me" is contact, the harassment statute's word; "texts" alone is the message fees */
    [/ (?:text|texts|texting|texted|call|calls|calling|called|message|messages|messaging|messaged|email|emails|emailing|emailed|dm|dms|dming|dmed|contact|contacts|contacting|contacted) (?:me|us|my (?:kids?|children|family)) /g, " contact "],
    [/ good for /g, " last "],
    [/ take (?:it )?back | withdraw /g, " cancel "],
    [/ over and over | again and again /g, " repeated "]
  ];

  /* Words that mean the same thing in these documents. The first word of a group stands for it. */
  var SAME = {};
  [["cost", "costs", "fee", "fees", "pay", "pays", "paying", "paid", "charged", "free", "price", "expensive"],
   ["child", "children", "kid", "kids", "son", "sons", "daughter", "daughters", "baby", "babies"],
   ["lawyer", "lawyers", "attorney", "attorneys", "counsel"],
   ["protect", "protects", "protected", "protecting", "protection", "protective"],
   ["serve", "serves", "served", "serving", "service"],
   ["attend", "attended", "miss", "missed", "missing", "appear", "appeared"],
   ["see", "sees", "seen", "saw", "view", "read"],
   ["secret", "private", "privacy", "confidential", "confidentiality", "hidden", "hide"],
   ["write", "writes", "wrote", "written", "writing"],
   ["deny", "denies", "denied", "dismiss", "dismissed"],
   ["last", "lasts", "expire", "expires", "expired", "duration"],
   ["family", "families", "relative", "relatives", "sister", "sisters", "brother", "brothers", "mother", "mom",
    "father", "dad", "parent", "parents", "grandparent", "grandparents", "grandmother", "grandfather",
    "cousin", "cousins", "aunt", "uncle", "niece", "nephew"],
   ["support", "advocate", "advocates", "shelter", "hotline"],
   ["text", "texts", "texting", "texted", "message", "messages", "messaging"],
   ["return", "returns", "returned"],
   ["notify", "notifies", "notified", "notifying", "told", "inform", "informs", "informed"]
  ].forEach(function (g) { g.forEach(function (w) { SAME[w] = g[0]; }); });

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
    /* "Will it work?" is a prediction; "Will it work in other states?" is not. */
    /\b(will|would|can|could) (i|the judge|my petition|my case|he|they|this|it) (win|lose|be granted|be approved|be denied|be dismissed|work(?! (in|outside|across|throughout|everywhere|anywhere|out of)\b)|succeed)\b/,
    /* "Will I get the order?" is a prediction; "Will I get an email?" is not. */
    /\b(will|would) (i|we) get (it|this|that|one|granted|approved|(the|an|a|my) (order|protection order|protective order|ex parte order|restraining order))\b/,
    /\b(am i|are we) going to (get|win|lose)\b/,
    /* "What should I bring to win?" is about winning, however it starts. */
    /\b(win|winning|convince|persuade)\b/,
    /\bdo you think\b/,
    /\bwill (he|she|they) (get|be) (served|arrested|found|caught|punished)\b/,
    /\bwhich\b.*\b(best|better|right|correct|safest|strongest)\b/,
    /\b(judge|court|he|they)\b.*\b(will|would)\b.*\b(believe|grant|deny|approve|dismiss|rule|side)\b/,
    /\b(will|would) (the )?(judge|court) (grant|approve|deny|dismiss|believe|order|rule|decide|give)\b/,
    /\b(chance|chances|odds|likely|likelihood|probability)\b/,
    /\b(strong|good|weak|real|valid|solid) (case|enough|evidence|petition|reason)\b/,
    /* "Is my petition valid?" rates it; "Is my order valid in other states?" asks where it applies. */
    /\b(is|are|was|were) (one|it|this|that|there|my [a-z ]+|what i wrote|my petition) [a-z ]*\b(enough|sufficient|good|ok|okay|fine|strong|valid(?! (in|outside|across|throughout|everywhere|anywhere|out of)\b)|ready)\b/,
    /\b(enough|sufficient) (to|for) (get|win|file|be|grant)\b/
  ];

  var ANSWER = 0.55, SUGGEST = 0.36, GAP = 0.12, MAX_SUGGEST = 3;

  function normalize(s) {
    return String(s).toLowerCase()
      .replace(/[‘’]/g, "'").replace(/[“”]/g, '"')
      .replace(/[^a-z0-9' ]/g, " ").replace(/\s+/g, " ").trim();
  }

  /* Cuts common endings, so the forms of one word meet: hearings, hearing -> hear; lives, lived,
     living -> liv; harassment, harassing -> harass; denies, denied -> deny. */
  function stem(w) {
    if (/^\d+$/.test(w)) return w;
    if (w.length > 4 && /ies$/.test(w)) w = w.slice(0, -3) + "y";
    else if (w.length > 3 && /s$/.test(w) && !/(ss|us|is)$/.test(w)) w = w.slice(0, -1);
    if (w.length > 6 && /ment$/.test(w)) w = w.slice(0, -4);
    else if (w.length > 5 && /ly$/.test(w)) w = w.slice(0, -2);
    else if (w.length > 4 && /ied$/.test(w)) w = w.slice(0, -3) + "y";
    else if (w.length > 5 && /ing$/.test(w)) w = w.slice(0, -3);
    else if (w.length > 4 && /ed$/.test(w)) w = w.slice(0, -2);
    if (w.length > 3 && /e$/.test(w)) w = w.slice(0, -1);
    if (w.length > 3 && /([b-df-hj-km-np-rtv-z])\1$/.test(w)) w = w.slice(0, -1);
    return w;
  }

  function words(s) {
    var t = " " + normalize(s).replace(/'/g, "") + " ";
    PHRASES.forEach(function (p) { t = t.replace(p[0], p[1]); });
    /* STOP is checked again after the ending is cut, so "what's" (whats, what) is dropped too. */
    return t.split(" ").filter(function (w) { return (w.length > 2 || /^\d\d$/.test(w)) && !STOP[w]; })
      .map(function (w) { return stem(SAME[w] || w); })
      .filter(function (w) { return !STOP[w]; });
  }
  function set(list) { var o = {}; list.forEach(function (w) { o[w] = 1; }); return o; }

  /* Each entry's words by where they appear, and how many entries use each word. Built once per
     catalog. An entry asked in two places (the same question on two steps) is counted once. */
  var index = null;
  function indexFor(catalog) {
    if (index && index.catalog === catalog) return index;
    var rows = [], used = {}, n = 0, asked = {};
    catalog.forEach(function (e) {
      if (e.refuse) { rows.push(null); return; }
      var r = { q: set(words(e.q)), intro: set(words(e.intro || "")), body: set(words(e.words || "")) };
      rows.push(r);
      var k = normalize(e.q);
      if (asked[k]) return;
      asked[k] = 1; n++;
      var all = {}, w;
      for (w in r.q) all[w] = 1;
      for (w in r.intro) all[w] = 1;
      for (w in r.body) all[w] = 1;
      for (w in all) used[w] = (used[w] || 0) + 1;
    });
    index = { catalog: catalog, rows: rows, used: used, n: n };
    return index;
  }
  function rarity(ix, w) { return Math.log((ix.n + 1) / ((ix.used[w] || 0) + 0.5)); }

  /* has: for each typed word, how fully the entry holds it (1 in its question, 0.6 in its
     lead-in, 0.35 only in its quotations, 0 not at all). own: the share of the entry's question
     that the typed words cover. */
  function measure(ix, want, r) {
    var own = 0, got = 0, w, wt;
    for (w in r.q) { wt = rarity(ix, w); own += wt; if (want.indexOf(w) >= 0) got += wt; }
    return {
      has: want.map(function (w) { return r.q[w] ? 1 : r.intro[w] ? 0.6 : r.body[w] ? 0.35 : 0; }),
      own: own ? got / own : 0.5
    };
  }
  function score(ix, want, m) {
    var total = 0, got = 0;
    want.forEach(function (w, i) { var wt = rarity(ix, w); total += wt; got += wt * m.has[i]; });
    if (!total || !got) return 0;
    return Math.round((got / total) * (0.6 + 0.4 * m.own) * 1e6) / 1e6;
  }

  /* Two entries count as one answer when they open with the same quotation ("Why was it sent
     back?" and "How long do I have?" both open with Trial Rule 88(A)(2)), or when their questions
     have the same words ("How long does it last?" on Track and "How long does an order last?" on
     the petition). The answer is scored with every word any of its entries holds, so "How long
     do I have to fix a returned filing?" finds "long" in one and "returned" in the other. The
     entry that scores best alone, the current step's on a tie, is the one shown. */
  function sameAs(e) {
    var first = e.none ? "none:" + e.none : (e.refs && e.refs.length ? "ref:" + e.refs[0] : "q:" + normalize(e.q));
    /* One word is too little to call two questions the same: "What if they cannot be served?"
       and "What does service mean?" both come down to "serve". */
    var ws = Object.keys(set(words(e.q))).sort();
    return ws.length > 1 ? [first, "words:" + ws.join(" ")] : [first];
  }

  /* catalog: [{id, scope, q, refuse?, none?, words}] where words is the lead-in plus the
     quoted text the entry would show. scope names the stage or step the entry belongs to.
     ctx: {scope}. Returns {kind, entry?} or, for suggest, {kind, entries}. */
  function route(text, catalog, ctx) {
    var t = normalize(text);
    if (!t) return { kind: "none" };
    var i, e;
    for (i = 0; i < catalog.length; i++) {
      e = catalog[i];
      if (normalize(e.q) === t) return { kind: e.refuse ? "refusal" : (e.none ? "nosource" : "answer"), entry: e };
    }
    if (refuses(text)) return { kind: "refusal" };

    var ix = indexFor(catalog), want = Object.keys(set(words(text)));
    if (!want.length) return { kind: "none" };
    var ranked = [];
    function order(a, b) { return b.s - a.s || b.here - a.here || a.i - b.i; }
    catalog.forEach(function (e, i) {
      var r = ix.rows[i];
      if (!r) return;
      var m = measure(ix, want, r), s = score(ix, want, m);
      if (s > 0) ranked.push({ e: e, s: s, m: m, here: ctx && ctx.scope && e.scope === ctx.scope ? 1 : 0, i: i });
    });
    ranked.sort(order);
    var groups = [], byKey = {};
    ranked.forEach(function (x) {
      var ks = sameAs(x.e), g = null;
      ks.forEach(function (k) { if (!g && byKey[k]) g = byKey[k]; });
      if (!g) { g = { e: x.e, here: x.here, i: x.i, m: { has: x.m.has.slice(), own: x.m.own } }; groups.push(g); }
      else {
        x.m.has.forEach(function (h, j) { if (h > g.m.has[j]) g.m.has[j] = h; });
        if (x.m.own > g.m.own) g.m.own = x.m.own;
      }
      ks.forEach(function (k) { byKey[k] = g; });
    });
    groups.forEach(function (g) { g.s = score(ix, want, g.m); });
    groups.sort(order);

    /* A question that names two things ("harassment or stalking") is offered both, not answered
       with the one that happens to mention the other in passing. Two answers split it when each
       asks about a typed word the other only mentions, and that word carries weight in the
       question. */
    var total = 0;
    want.forEach(function (w) { total += rarity(ix, w); });
    function splits(g) {
      return groups.slice(1, 4).some(function (x) {
        if (x.s < SUGGEST) return false;
        var theirs = want.some(function (w, j) { return x.m.has[j] === 1 && g.m.has[j] < 0.6 && rarity(ix, w) / total >= 0.3; });
        var ours = want.some(function (w, j) { return g.m.has[j] === 1 && x.m.has[j] < 0.6; });
        /* Questions that share a typed word ask about one thing: "How long do I have?" and "How
           long do I have to fix it?" are both about time. */
        var shared = want.some(function (w, j) { return g.m.has[j] === 1 && x.m.has[j] === 1; });
        return theirs && ours && !shared;
      });
    }
    var best = groups[0], next = groups[1], out;
    if (!best || best.s < SUGGEST) out = { kind: "none" };
    else if (best.s >= ANSWER && (!next || best.s - next.s >= GAP) && !splits(best)) out = { kind: best.e.none ? "nosource" : "answer", entry: best.e };
    else out = { kind: "suggest", entries: groups.filter(function (x) { return x.s >= SUGGEST && x.s >= best.s * 0.6; }).slice(0, MAX_SUGGEST).map(function (x) { return x.e; }) };
    /* For tuning: the five best and their scores. */
    if (ctx && ctx.debug) {
      out.top = groups.slice(0, 5).map(function (x) { return x.s.toFixed(2) + " " + x.e.q + " [" + x.m.has.join(" ") + " own " + x.m.own.toFixed(2) + "]"; });
      out.weights = want.map(function (w) { return w + " " + rarity(ix, w).toFixed(2); });
    }
    return out;
  }

  /* "What should I bring to the hearing?" asks what the documents list, not for a choice about the
     form. Said as "do I", it is still tested against every pattern, so "What should I bring to
     win?" is refused by the one for winning. */
  var LOGISTICS = /\b(should|shall|ought to|must) (i|we) (bring|wear|carry|prepare|have ready|take with|do with (the|my|this|an|a) order|expect (at|in|during|on|when|after|from the hearing))\b/g;

  function refuses(text) {
    var n = normalize(text).replace(LOGISTICS, "do $2 $3");
    return REFUSE.some(function (re) { return re.test(n); });
  }

  var api = { route: route, refuses: refuses, normalize: normalize, words: words, REFUSE: REFUSE };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.GUIDE = api;
})(typeof window !== "undefined" ? window : this);
