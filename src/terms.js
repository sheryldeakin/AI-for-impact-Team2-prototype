/* Words the court itself defines.

   A term is a word or phrase that appears in the court's text, and the keys of the court's own
   sentences that define it (the keys are entries in the petition's QUOTES table, which the build
   checks word for word against the saved court document). Nothing here writes a definition.
   A term with no keys is one the documents we hold do not define; the guide says so.

   mark() turns the first appearance of each term in a block of court text into a bold, underlined
   button (the word itself is the thing to tap). find() lists the terms a piece of our own text uses, for the question chips on the form.
   Both are pure: they read the table and the text they are given and nothing else. */
(function (root) {
  "use strict";

  var SAYS = "The instructions say:", GSAYS = "The Indiana Judicial Branch glossary says:";

  /* id, label shown in the question, pattern, quote keys, intro, chip (offer a question chip on the form) */
  var TERMS = [
    { id: "respondent", label: "respondent", re: /\brespondents?(?:['’]s)?\b/gi, keys: ["defRespondent"], intro: SAYS, chip: true },
    { id: "petitioner", label: "petitioner", re: /\bpetitioners?(?:['’]s)?\b/gi, keys: ["defPetitioner"], intro: SAYS, chip: true },
    { id: "order for protection", label: "order for protection", re: /\borders? (?:for|of) protection\b|\bprotection orders?\b(?! registry)|\bprotective orders?\b(?! registry)/gi, keys: ["defOrders"], intro: SAYS, chip: true },
    { id: "ex parte", label: "ex parte", re: /\bex parte\b/gi, keys: ["defExParte", "defExParte2"], intro: SAYS, chip: true },
    { id: "domestic or family violence", label: "domestic or family violence", re: /\bdomestic or family violence\b/gi, keys: ["dvDef", "dvActs", "dvFear"], intro: "The instructions define it as acts by a family or household member, including:", chip: true },
    { id: "family or household member", label: "family or household member", re: /\bfamily or household members?\b/gi, keys: ["famLead", "spouse", "dating", "child"], intro: "The instructions list several relationships, including:", chip: true },
    { id: "stalking", label: "stalking", re: /\bstalking\b/gi, keys: ["stalking", "course"], intro: "Indiana Code 35-45-10-1, as quoted in the instructions:", chip: true },
    { id: "course of conduct", label: "course of conduct", re: /\bcourse of conduct\b/gi, keys: ["course"], intro: SAYS, chip: true },
    { id: "harassment", label: "harassment", re: /\bharassment\b/gi, keys: ["harassment", "impermissible"], intro: "Indiana Code 34-6-2-51.5, as quoted in the instructions:", chip: true },
    { id: "impermissible contact", label: "impermissible contact", re: /\bimpermissible contact\b/gi, keys: ["impermissible"], intro: "The instructions list examples, including:", chip: true },
    { id: "sex offense", label: "sex offense", re: /\bsex offenses?\b/gi, keys: ["defSexOffense"], intro: "The instructions list the crimes that count. They begin:", chip: true },
    { id: "petition", label: "petition", re: /\bpetition\b/gi, keys: ["defPetition", "gPetition"], intro: SAYS, chip: false },
    { id: "confidential form", label: "confidential form", re: /\bconfidential form\b/gi, keys: ["defConfidential"], intro: SAYS, chip: true },
    { id: "notice of exclusion", label: "notice of exclusion", re: /\bnotice of exclusion\b/gi, keys: ["exclusion"], intro: SAYS, chip: true },
    { id: "service", label: "service", re: /(?<!filing )\bservice\b(?! provider)|\bserved\b/gi, keys: ["defService"], intro: SAYS, chip: true },
    { id: "affidavit", label: "affidavit", re: /\baffidavits?\b/gi, keys: ["gAffidavit"], intro: GSAYS, chip: true },
    { id: "evidence", label: "evidence", re: /\bevidence\b/gi, keys: ["gEvidence"], intro: GSAYS, chip: true },
    { id: "witness", label: "witness", re: /\bwitness(?:es)?\b/gi, keys: ["gWitness"], intro: GSAYS, chip: true },
    { id: "testimony", label: "testimony", re: /\btestimony\b/gi, keys: ["gTestimony"], intro: GSAYS, chip: false },
    { id: "file-stamped", label: "file-stamped", re: /\bfile[- ]stamped\b/gi, keys: ["gFileStamped"], intro: GSAYS, chip: false },
    { id: "deposition", label: "deposition", re: /\bdepositions?\b/gi, keys: ["gDeposition"], intro: GSAYS, chip: false },
    /* Added 3 December 2026 after a sweep of the glossary against every court sentence and plain version shown. */
    { id: "appellate court", label: "appellate court", re: /\bappellate courts?\b|\bappeals courts?\b/gi, keys: ["gAppellate"], intro: GSAYS, chip: false },
    { id: "defendant", label: "defendant", re: /\bdefendants?\b/gi, keys: ["gDefendant"], intro: GSAYS, chip: false },
    { id: "prosecutor", label: "prosecutor", re: /\bprosecutors?\b|\bprosecuting attorney\b/gi, keys: ["gProsecutor"], intro: GSAYS, chip: false },
    { id: "trial", label: "trial", re: /\btrial\b/gi, keys: ["gTrial"], intro: GSAYS, chip: false },
    { id: "right", label: "right", re: /(?<=\b(?:the|a|your) )right\b(?! (?:instruction|away|one|form|court|booklet|petition))|^right$/gi, keys: ["gRight"], intro: GSAYS, chip: false },
    /* The thing a court issues, not the verb: "the judge can order these" is left alone. */
    { id: "order", label: "order", re: /(?<!can )(?<!to )(?<!may )\borders?\b(?! (?:the|a|that|him|her|them)\b)/gi, keys: ["gOrder"], intro: GSAYS, chip: false },
    { id: "clerk", label: "clerk", re: /\bclerk(?:['’]s)?\b/gi, keys: ["gClerk"], intro: GSAYS, chip: false },
    { id: "pro se", label: "pro se", re: /\bpro se\b/gi, keys: ["gProSe"], intro: GSAYS, chip: true },
    { id: "attorney", label: "attorney", re: /\battorneys?\b/gi, keys: ["gAttorney"], intro: GSAYS, chip: false },
    { id: "hearing", label: "hearing", re: /\bhearings?\b/gi, keys: [], intro: "", chip: false },
    { id: "registry", label: "protection order registry", re: /\b(?:protection|protective) order registry\b|\bregistry\b/gi, keys: [], intro: "", chip: false }
  ];

  var NODEF = "The court documents I can quote don’t define this word. The Indiana Judicial Branch publishes a glossary of legal terms, and these people can answer questions about it:";

  function question(t) { return "What does “" + t.label + "” mean?"; }
  function byId(id) { for (var i = 0; i < TERMS.length; i++) if (TERMS[i].id === id) return TERMS[i]; return null; }

  /* Every match of every term in text, as {term, start, end}. */
  function matches(text) {
    var out = [];
    TERMS.forEach(function (t) {
      var re = new RegExp(t.re.source, "gi"), m;
      while ((m = re.exec(text))) { out.push({ term: t, start: m.index, end: m.index + m[0].length }); if (m[0].length === 0) re.lastIndex++; }
    });
    return out;
  }

  /* The first usable match of each term, longest phrases winning an overlap. seen holds terms
     already marked earlier in the same block, so a block marks each word once. */
  function pick(text, seen) {
    var all = matches(text).sort(function (a, b) { return (b.end - b.start) - (a.end - a.start) || a.start - b.start; });
    var taken = [], used = {};
    all.forEach(function (m) {
      if (used[m.term.id] || (seen && seen[m.term.id])) return;
      if (taken.some(function (t) { return m.start < t.end && m.end > t.start; })) return;
      used[m.term.id] = 1; taken.push(m);
    });
    return taken.sort(function (a, b) { return a.start - b.start; });
  }

  /* Escaped html for text with a ? button after the first appearance of each term. */
  function mark(text, esc, seen) {
    var hits = pick(text, seen), h = "", at = 0;
    hits.forEach(function (m) {
      if (seen) seen[m.term.id] = 1;
      h += esc(text.slice(at, m.start)) + '<button type="button" class="tq" data-term="' + esc(m.term.id) + '" aria-label="' + esc(question(m.term)) + '" title="' + esc(question(m.term)) + '">' + esc(text.slice(m.start, m.end)) + "</button>";
      at = m.end;
    });
    return h + esc(text.slice(at));
  }

  /* Terms a piece of our own text uses, in order of first appearance. Only terms marked chip. */
  function find(text) {
    return pick(text, null).map(function (m) { return m.term; }).filter(function (t) { return t.chip; });
  }

  /* A typed "what does ... mean" question that names one term. Null if it is anything else. */
  function typed(text) {
    var n = String(text).toLowerCase().replace(/[‘’]/g, "'").replace(/[^a-z' ]/g, " ").replace(/\s+/g, " ").trim();
    var m = /^(?:what(?:'s| is| does| are| do)?|define|meaning of|explain)\s+(?:a |an |the |is |by )?(.+?)(?: mean| means| meaning)?$/.exec(n);
    if (!m) return null;
    var w = m[1].replace(/^(?:a |an |the )/, "").replace(/s$/, "");
    for (var i = 0; i < TERMS.length; i++) {
      var t = TERMS[i];
      if (t.id === w || t.id === w + "s" || t.label === w) return t;
      if (new RegExp("^(?:" + t.re.source + ")$", "i").test(m[1])) return t;
    }
    return null;
  }

  /* The ask object the page already understands: a question, a lead-in and quote keys. */
  function ask(t) { return t.keys.length ? { q: question(t), intro: t.intro, quotes: t.keys } : { q: question(t), nodef: true }; }

  var api = { TERMS: TERMS, NODEF: NODEF, question: question, byId: byId, mark: mark, find: find, typed: typed, ask: ask, pick: pick };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.TERMS = api;
})(typeof window !== "undefined" ? window : this);
