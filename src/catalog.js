/* Turns the two stored guides into one catalog the router can search.

   sources: every quotation the guide may show, keyed by id. Tracker ids are the register's
            (S01 to S31). Petition ids are "P:" plus the key in the petition's QUOTES table.
   catalog: every stored question, each tagged with the stage or step it belongs to.

   Nothing here writes text. A catalog entry holds a fixed lead-in and the ids of the
   quotations it shows, and the build checks that each of those quotations is in the court's
   own document. */
(function (root) {
  "use strict";

  function build(input) {
    var REG = input.register, TRK = input.trackerAsk, PET = input.petition, URLS = input.petitionUrls;
    var sources = {}, catalog = [];

    REG.entries.forEach(function (e) {
      var d = REG.documents[e.doc];
      sources[e.id] = { doc: TRK.SHORTDOC[e.doc], where: e.where, url: d.url, quotes: e.quotes, limits: e.limits, topic: e.topic, rows: e.rows };
    });
    Object.keys(PET.QUOTES).forEach(function (k) {
      var q = PET.QUOTES[k], d = PET.DOCS[q.doc];
      sources["P:" + k] = { doc: q.page == null ? d.name + " glossary" : d.name + ", " + d.title, where: q.page == null ? "Glossary of Legal Terms" : "page " + q.page, url: URLS[q.doc], quotes: [q.text], limits: "", topic: k, rows: [] };
    });

    function words(refs) {
      return refs.map(function (id) { return sources[id].topic + " " + sources[id].quotes.join(" "); }).join(" ");
    }
    Object.keys(TRK.ASK).forEach(function (n) {
      TRK.ASK[n].forEach(function (a, i) {
        var refs = a.ids || [];
        catalog.push({ id: "t" + n + "." + i, scope: "track:" + n, q: a.q, intro: a.intro || "", refs: refs, refuse: !!a.refuse, none: a.none || null, words: (a.intro || "") + " " + words(refs) });
      });
    });
    var CLK = input.clerkAsk || {};
    Object.keys(CLK).forEach(function (n) {
      CLK[n].forEach(function (a, i) {
        var refs = a.ids || [];
        catalog.push({ id: "c" + n + "." + i, scope: "clerk:" + n, q: a.q, intro: a.intro || "", refs: refs, refuse: !!a.refuse, none: null, words: (a.intro || "") + " " + words(refs) });
      });
    });
    PET.PANELS.forEach(function (panel, sec) {
      panel.forEach(function (a, i) {
        var refs = (a.quotes || []).map(function (k) { return "P:" + k; });
        catalog.push({ id: "p" + sec + "." + i, scope: "prep:" + sec, q: a.q, intro: a.intro || "", refs: refs, refuse: !!a.refuse, none: null, words: (a.intro || "") + " " + words(refs) });
      });
    });
    /* One stored question per defined word, so a typed question and a tapped ? get the same answer.
       A term with no quotation key is one the documents do not define: the entry says so. */
    ((input.terms && input.terms.TERMS) || []).forEach(function (t) {
      var refs = t.keys.map(function (k) { return "P:" + k; });
      catalog.push({ id: "w:" + t.id, scope: "terms", q: input.terms.question(t), intro: t.intro, refs: refs, refuse: false, none: null, nodef: !refs.length, words: t.intro + " " + words(refs) });
    });
    return { sources: sources, catalog: catalog };
  }

  var api = { build: build };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.CATALOG = api;
})(typeof window !== "undefined" ? window : this);
