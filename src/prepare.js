/* Prepare view: the guided petition, drawn from the petition's own step table (petition-data.js).

   What the original petition prototype did is kept: the sentence the court's form or instructions
   use, inline, with its document and page (a step's help, a choice's consequence, a "read this
   first" box, the harassment banner, a requirement that is not met, what happens next); the two
   question chips under a step's title; "Explain" on the options that have a definition; Next
   only once a question is answered, with "Skip for now"; requirements shown as soon as a step is
   touched; sections you can jump between with a count of what is unmet; a review grouped by
   section with "Go to question"; a progress bar; the step and option illustrations; "Start
   over". Each quotation is checked against the court's own text at build time.

   Answers live in memory only. They are never written to the browser's storage, because the
   person using this may share a device with the person they are filing against; the original
   petition prototype kept them in local storage so a filer could come back, and that choice is
   listed as a question for the team. The guide has no hold on this object: it receives a question
   and the ids of quotations from here and returns nothing to it. */
(function (root) {
  "use strict";

  function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
  /* The kinds of answer (inputs.js). A test that loads this file alone gets fields with no kind. */
  var IN = root.INPUTS || { attrs: function () { return {}; }, note: function () { return ""; }, format: function (k, v) { return v; }, hasPick: function () { return false; }, togglePick: function (v) { return v; } };

  /* Which options carry an "Explain" button, and the stored question each one asks. */
  var OPTION_HELP = {
    reason: { dv: "What counts as domestic or family violence?", stalking: "What counts as stalking?", sex: "What counts as a sex offense?", harassment: "What counts as harassment?" },
    facts: { repeat: "What is impermissible contact?" },
    acts: {
      attempted: "What counts as attempting, threatening or causing physical harm?", threatened: "What counts as attempting, threatening or causing physical harm?",
      caused: "What counts as attempting, threatening or causing physical harm?", fear: "What counts as domestic or family violence?",
      sexual: "What counts as forced sexual activity?", stalk: "What counts as stalking?", sex: "What counts as a sex offense?",
      animal: "What counts as harming an animal?", harass: "What counts as harassment?"
    },
    rel: { spouse: "What counts as a family or household member?", dating: "What counts as a family or household member?", child: "What counts as a family or household member?", conviction: "What if they were convicted?", none: "Do they have to be family?" },
    basis: { belief: "What if I only know from someone else?" },
    relief: { nocontact: "What is impermissible contact?", reimburse: "Do I need receipts?", phone: "Can I keep my phone number?", indefinite: "What if they were convicted?" }
  };
  var REL_ORDER = [["spouse", "The respondent is or used to be my spouse"], ["lived", "We resided together in an intimate relationship"], ["sexual", "We are or have been in a sexual relationship"], ["dating", "We are dating, or have dated"], ["child", "We have a child in common"], ["adopted", "I have adopted the respondent's child"], ["marriage", "Related by marriage"], ["blood", "Related by blood or adoption"], ["guardian", "Guardian, ward, custodian, or foster parent"]];
  var LEVEL = { narrow: "Narrower protection", block: "Required to file" };
  var NEXT_QUOTES = ["notAuto", "service", "askHearing", "failAppear"];
  var SPECIAL = ["review", "documents", "submitted"];

  /* The original's own test for whether a step has been answered, kept free of the page so it can be tested. */
  function filled(v) { return String(v == null ? "" : v).trim() !== ""; }
  function answeredIn(st, a) {
    var f = st.field, v = a[st.id];
    switch (f.type) {
      case "multi": case "tiers": return (v || []).length > 0;
      case "choice": return !!v;
      case "group": return f.items.some(function (it) { return filled(a[it.id]); });
      case "records": return (v || []).some(function (r) { return Object.keys(r || {}).some(function (k) { return filled(r[k]); }); });
      case "incidents": return (v || []).some(function (i) { return filled(i.what); });
      case "ready": case "review": case "documents": case "submitted": return true;
      default: return filled(v);
    }
  }

  /* The quick choices under "Who was there": the filer, then the respondent and the household people already named.
     The petition says "You must include your own name if you were present", so the filer's choice is their own
     name once they have typed it, and "Me" only before that. */
  function presentNames(a) {
    var out = [];
    function add(first, last) {
      var n = (String(first || "") + " " + String(last || "")).replace(/\s+/g, " ").trim();
      if (n && out.indexOf(n) < 0) out.push(n);
    }
    add(a.pfirst, a.plast);
    if (!out.length) out.push("Me");
    add(a.rfirst, a.rlast);
    (Array.isArray(a.hhPeople) ? a.hhPeople : []).forEach(function (r) { add((r || {}).first, (r || {}).last); });
    return out;
  }

  /* The answers as one plain object for download: one entry per stored answer that is not empty, in the order of the steps. */
  function hasContent(v) {
    if (v == null) return false;
    if (Array.isArray(v)) return v.some(hasContent);
    if (typeof v === "object") return Object.keys(v).some(function (k) { return hasContent(v[k]); });
    return String(v).trim() !== "";
  }
  function answersFile(a, steps, now) {
    var out = [];
    steps.forEach(function (s) {
      if (SPECIAL.indexOf(s.field.type) >= 0 || s.field.type === "ready") return;
      var ids = s.field.type === "group" ? s.field.items.map(function (it) { return it.id; }) : [s.id];
      ids.forEach(function (id) {
        if (hasContent(a[id])) out.push({ step: s.id, question: s.title, section: s.section, id: id, value: a[id] });
      });
    });
    return { made: (now || new Date()).toISOString(), note: "Made in your browser. Nothing was sent.", answers: out };
  }

  function create(opts) {
    var P = opts.P, el = opts.root, urls = opts.urls || {}, icons = opts.icons || {}, ask = opts.onAsk, sectionHook = opts.onSection, submitHook = opts.onSubmit, openGuide = opts.onOpenGuide || function () {};
    /* Three different things can be true of a question with no firm answer, and the review keeps them apart:
       unknown  the person pressed "I don't know yet" (no answer, and they said so);
       unsure   the person answered and ticked "I'm not sure about this answer";
       neither  left blank, which may be on purpose or may be a question they missed. */
    var a, stepId, attempted, touched, submitted, unknown, unsure, skipped, incAt, paused;
    function reset() { a = { inc: [{ date: "", place: "", what: "", present: "" }] }; stepId = P.STEPS[0].id; attempted = {}; touched = {}; unknown = {}; unsure = {}; skipped = {}; submitted = false; incAt = { i: 0, j: 0 }; paused = false; }
    reset();

    /* The incidents step asks about one incident at a time, in four short questions. The petition has one
       blank for "Date of Incident", so the three ways of answering "when" are written into that one field. */
    var SUBS = ["When", "Where", "What happened", "Who was there"];
    var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
    function incDate(r) {
      if (r.mode === "unsure") return "";
      if (r.mode === "about") { var my = [r.month, r.year].filter(filled).join(" "); return my ? "About " + my + (filled(r.dnote) ? " (" + String(r.dnote).trim() + ")" : "") : ""; }
      return r.exact != null ? r.exact : (r.date || "");
    }

    function visible() { return P.STEPS.filter(function (s) { return !s.show || s.show(a); }); }
    function idx() { var v = visible(); for (var i = 0; i < v.length; i++) if (v[i].id === stepId) return i; return 0; }
    function cur() { return visible()[idx()]; }
    function answered(st) { return answeredIn(st, a); }
    function findSugg(q) { for (var i = 0; i < P.PANELS.length; i++) { var s = P.PANELS[i].filter(function (x) { return x.q === q; })[0]; if (s) return s; } return null; }
    /* as: a label to show in place of "PO-0100, p. 3" (for example "PO-0100, item 8"); the link still opens the page. */
    function cite(key, as) {
      var q = P.QUOTES[key], d = P.DOCS[q.doc];
      if (q.page == null) return '<a href="' + esc(urls[q.doc] || "#") + '" target="_blank" rel="noopener">' + esc(as || d.name + ", " + d.title) + "</a>";
      return '<a href="' + esc((urls[q.doc] || "#") + "#page=" + q.page) + '" target="_blank" rel="noopener">' + esc(as ? as + ", p. " + q.page : d.name + ", p. " + q.page) + "</a>";
    }
    function ext(url, text) { return '<a href="' + esc(url) + '" target="_blank" rel="noopener">' + esc(text) + "</a>"; }

    /* "What the judge looks for", beside the What happened box (petition-data.js, LOOKFOR): the court's own two
       sentences in full, then the topics a description covers, each with its source. No wording is suggested. */
    function lookForHtml() {
      var L = P.LOOKFOR;
      return '<div class="explain lookfor"><span class="ql-t">What the judge looks for</span>' + L.quotes.map(function (k) { return qline(k); }).join("") +
        '<span class="lf-h">For each incident, the petition and other sources ask about:</span><ul class="lf-list">' + L.items.map(function (it) {
          return "<li><span>" + esc(it.l) + '</span> <span class="ql-c">' + (it.q ? cite(it.q, it.as) : ext(it.url, it.src)) + "</span></li>";
        }).join("") + "</ul></div>";
    }

    /* The four kinds of order side by side on the "Which kind" question (petition-data.js, COMPARE). Every cell
       is quotations with their page; the short answer above them repeats only what they say. Closed until
       opened, and kept open across redraws (choosing an option redraws the step). */
    var cmpOpen = false;
    /* The same for the folded "good to have" list on the first page. */
    var readyMoreOpen = false;
    function compareHtml(s) {
      var C = P.COMPARE, label = {};
      s.field.options.forEach(function (o) { label[o.v] = o.l; });
      function quotes(keys) { return (keys || []).map(function (k) { return '<span class="cmp-q">' + two(k, "<span>“" + esc(P.QUOTES[k].text) + "”</span>") + '<span class="ql-c">' + cite(k) + "</span></span>"; }).join(""); }
      function crimes(keys) { return quoteList(keys, "cmp-list"); }
      var head = '<tr><th scope="col"><span class="sr">Question</span></th>' + C.types.map(function (t) { return '<th scope="col">' + esc(label[t.v]) + "</th>"; }).join("") + "</tr>";
      var body = C.rows.map(function (r) {
        return '<tr><th scope="row">' + esc(r.l) + "</th>" + C.types.map(function (t) {
          var c = t[r.k];
          if (!c) return '<td><span class="cmp-na" aria-hidden="true">—</span><span class="sr">Does not apply</span></td>';
          if (r.k === "crimes") return "<td>" + crimes(c.q) + "</td>";
          return "<td>" + (c.a ? '<b class="cmp-a">' + esc(c.a) + "</b>" : "") + quotes(c.q) + "</td>";
        }).join("") + "</tr>";
      }).join("");
      return '<details class="compare"' + (cmpOpen ? " open" : "") + '><summary>Compare the four kinds side by side</summary>' +
        '<p class="cmp-note">Each cell quotes the court’s instructions, with the page. The site does not choose for you.</p>' +
        '<div class="cmp-wrap" tabindex="0" role="region" aria-label="The four kinds of order, side by side"><table class="cmp"><thead>' + head + "</thead><tbody>" + body + "</tbody></table></div></details>";
    }
    /* Quotations shown as a list (the crimes that count as a sex offense), cited once per page they come from. */
    function quoteList(keys, cls) {
      var pages = [];
      keys.forEach(function (k) { if (!pages.some(function (p) { return P.QUOTES[p].page === P.QUOTES[k].page; })) pages.push(k); });
      return '<ul class="' + cls + '">' + keys.map(function (k) { return "<li>" + esc(P.QUOTES[k].text) + "</li>"; }).join("") + '</ul><span class="ql-c">' + pages.map(function (k) { return cite(k); }).join(" · ") + "</span>";
    }
    /* "What this choice means" boxes under a ticked option (petition-data.js, an option's means): court text only,
       each quotation with its page. Drawn after the option's label, not inside it, so tapping the text or a
       citation does not untick the option. */
    function meansHtml(list) {
      return '<div class="means-set">' + list.map(function (b) {
        return '<div class="cost means"><span class="ql-t">' + esc(b.t) + "</span>" + b.q.map(function (it) {
          /* Both wordings, where a simpler one exists; the switch in the section bar shows one (twoways.js). */
          var m = root.TWOWAYS ? root.TWOWAYS.marked(it.k, P.QUOTES[it.k].text, termSeen, function (t, seen) { return TERMS.mark(t, esc, seen); }) : { exact: TERMS.mark(P.QUOTES[it.k].text, esc, termSeen), plain: "" };
          return (it.l ? '<span class="m-l">' + esc(it.l) + "</span>" : "") + two(it.k, '<span class="m-q">“' + m.exact + "”</span>", m.plain ? '<span class="m-q">' + m.plain + "</span>" : "") + '<span class="ql-c">' + cite(it.k) + "</span>";
        }).join("") + (b.list ? quoteList(b.list, "m-list") : "") + "</div>";
      }).join("") + "</div>";
    }
    /* A defined word gets its ? once per screen, however many quotations name it. render() clears this. */
    var termSeen = {};
    function qline(key, title) {
      if (!key || !P.QUOTES[key]) return "";
      var m = root.TWOWAYS ? root.TWOWAYS.marked(key, P.QUOTES[key].text, termSeen, function (t, seen) { return TERMS.mark(t, esc, seen); }) : { exact: TERMS.mark(P.QUOTES[key].text, esc, termSeen), plain: "" };
      return '<div class="qline">' + (title ? '<span class="ql-t">' + esc(title) + "</span>" : "") + two(key, "<span>“" + m.exact + "”</span>", m.plain) + "<span class=\"ql-c\">" + cite(key) + "</span></div>";
    }
    /* A quotation that has a simpler version carries both wordings; the switch in the section bar shows one (src/twoways.js). */
    function two(key, exactHtml, plainHtml) { return root.TWOWAYS ? root.TWOWAYS.block(key, exactHtml, plainHtml) : exactHtml; }
    function chip(label, attrs) { return '<button type="button" class="help" ' + attrs + '><i aria-hidden="true">?</i>' + esc(label) + "</button>"; }
    function icon(key, cls) { return icons[key] ? '<img class="' + cls + '" src="' + icons[key] + '" alt="">' : ""; }

    function optRow(fid, o, selected, onlyOne, tag) {
      var helpQ = OPTION_HELP[fid] && OPTION_HELP[fid][o.v], helpOk = helpQ && findSugg(helpQ);
      return '<label class="opt' + (selected ? " on" : "") + '"><input type="' + (onlyOne ? "radio" : "checkbox") + '" name="' + esc(fid) + '" data-pick="' + esc(o.v) + '"' + (selected ? " checked" : "") + tag + ">" + icon("ic-" + fid + "-" + o.v, "opt-ic") + "<span><b>" + esc(o.l) + "</b>" +
        (o.note ? "<small>" + esc(o.note) + "</small>" : "") +
        (o.cost && !o.__short ? '<span class="cost"><span class="ql-t">What this choice means</span>' + two(o.cost, "<span>“" + esc(P.QUOTES[o.cost].text) + "”</span>") + "<span class=\"ql-c\">" + cite(o.cost) + "</span></span>" : "") +
        "</span>" + (helpOk ? chip("Explain", 'data-explain="' + esc(fid + ":" + o.v) + '" aria-label="Explain ' + esc(o.l) + '"') : "") + "</label>" +
        (selected && o.means ? meansHtml(o.means) : "");
    }
    function optionList(fid, options, val, onlyOne, tag) {
      return '<div class="opts" role="group">' + options.map(function (o) {
        var on = onlyOne ? val === o.v : (val || []).indexOf(o.v) >= 0;
        return optRow(fid, o, on, onlyOne, tag);
      }).join("") + "</div>";
    }
    function isShort(f) { return f.type === "choice" && f.options.every(function (o) { return o.l.length <= 24 && !o.note; }); }
    function shortCosts(f) {
      return f.options.filter(function (o) { return o.cost; }).map(function (o) {
        return '<div class="qline"><span class="ql-t">If you choose “' + esc(o.l) + "”</span>" + two(o.cost, "<span>“" + esc(P.QUOTES[o.cost].text) + "”</span>") + "<span class=\"ql-c\">" + cite(o.cost) + "</span></div>";
      }).join("");
    }

    /* A field that names its kind (`as`, see inputs.js) carries that kind's keyboard, its list to pick
       from, and a line under it for a note about the answer's shape. The note never blocks. */
    function noteFor(kind, value, spec) {
      var ctx = spec && spec.notSameAs ? { other: a[spec.notSameAs], same: spec.same } : null;
      return IN.note(kind, value, ctx);
    }
    function textInput(label, value, attrs, area) {
      var id = "f" + Math.random().toString(36).slice(2, 8), kind = attrs.as, K = kind ? IN.attrs(kind) : {}, extra = "", after = "";
      if (kind) {
        /* A list can depend on an earlier answer: the courts offered are the ones in the county already given. */
        var list = typeof K.list === "function" ? K.list(a) : K.list;
        if (list && !list.length) list = null;
        extra = ' data-as="' + esc(kind) + '" autocomplete="off"' + (K.inputmode ? ' inputmode="' + K.inputmode + '"' : "") + (K.maxlength ? ' maxlength="' + K.maxlength + '"' : "") +
          (list ? ' list="' + id + 'l"' : "") + (attrs.spec && attrs.spec.notSameAs ? ' data-other="' + esc(attrs.spec.notSameAs) + '"' : "") + ' aria-describedby="' + id + 'n"';
        if (list) after += '<datalist id="' + id + 'l">' + list.map(function (o) { return '<option value="' + esc(o) + '">'; }).join("") + "</datalist>";
        if (K.picks) after += '<div class="picks" role="group" aria-label="Quick choices">' + K.picks.map(function (p) {
          return '<button type="button" class="pick' + (IN.hasPick(value, p) ? " on" : "") + '" data-timepick="' + esc(p) + '" aria-pressed="' + (IN.hasPick(value, p) ? "true" : "false") + '">' + esc(p) + "</button>";
        }).join("") + "</div>";
        after += '<p class="fmt" id="' + id + 'n" aria-live="polite">' + esc(noteFor(kind, value, attrs.spec)) + "</p>";
      }
      if (attrs.picks) after += '<div class="picks" role="group" aria-label="Quick choices">' + attrs.picks.map(function (p) {
        return '<button type="button" class="pick' + (IN.hasPick(value, p) ? " on" : "") + '" data-timepick="' + esc(p) + '" aria-pressed="' + (IN.hasPick(value, p) ? "true" : "false") + '">' + esc(p) + "</button>";
      }).join("") + "</div>";
      var ph = attrs.placeholder || K.placeholder || "";
      return '<div class="fld' + (attrs.wide ? " wide" : "") + '"><label for="' + id + '">' + esc(label) + '</label>' +
        (area ? '<textarea id="' + id + '" rows="4"' : '<input id="' + id + '" type="text"') + ' placeholder="' + esc(ph) + '" data-f="' + esc(attrs.f) + '"' + extra +
        (attrs.rec != null ? ' data-rec="' + attrs.rec + '"' : "") + (attrs.k ? ' data-k="' + esc(attrs.k) + '"' : "") + (area ? ">" + esc(value) + "</textarea>" : ' value="' + esc(value) + '">') + after + "</div>";
    }
    function groupItems(items, get, prefix, rec) {
      return '<div class="grid">' + items.map(function (it) {
        if (it.kind === "choice") {
          var tag = ' data-f="' + esc(prefix + it.id) + '"' + (rec != null ? ' data-rec="' + rec + '"' : "") + ' data-single="1"';
          return '<div class="fld' + (it.wide ? " wide" : "") + '"><span class="lbl">' + esc(it.label) + "</span>" + optionList((rec != null ? "r" + rec : "g") + it.id, it.options, get(it.id), true, tag) + "</div>";
        }
        return textInput(it.label, get(it.id) || "", { f: prefix + it.id, k: rec != null ? it.id : "", rec: rec, wide: it.wide, placeholder: it.placeholder, as: it.as, spec: it });
      }).join("") + "</div>";
    }

    function reqList(list) {
      if (!list.length) return "";
      return '<ul class="reqs">' + list.map(function (r) {
        return '<li class="' + esc(r.level || "warn") + '"><span class="lv">' + esc(LEVEL[r.level] || "Not yet met") + "</span><span>" + esc(r.text) + "</span>" + (r.quote ? qline(r.quote) : "") + "</li>";
      }).join("") + "</ul>";
    }
    /* Requirements show as soon as a step has been touched, as the original did by default. */
    function seen(s) { return !!(touched[s.id] || attempted[s.id]); }
    function stepReqs(s, idxOnly) {
      if (!seen(s) || SPECIAL.indexOf(s.field.type) >= 0) return [];
      return (P.reqs(a)[s.id] || []).filter(function (r) { return idxOnly == null ? r.idx == null : r.idx === idxOnly; });
    }
    function unmetInSection(sec) {
      var R = P.reqs(a), n = 0;
      visible().forEach(function (s) { if (s.section === sec && seen(s) && R[s.id]) n += R[s.id].length; });
      return n;
    }

    function field(s) {
      var f = s.field, v = a[s.id];
      switch (f.type) {
        case "text": return textInput(s.title, v || "", { f: s.id, placeholder: f.placeholder, as: f.as, spec: f }, false).replace("<label for", '<label class="sr" for');
        case "textarea": return textInput(s.title, v || "", { f: s.id, as: f.as, spec: f }, true).replace("<label for", '<label class="sr" for');
        case "choice": {
          var short = isShort(f);
          var html = optionList(s.id, f.options.map(function (o) { return short ? Object.assign({}, o, { __short: true }) : o; }), v, true, ' data-f="' + s.id + '" data-single="1"');
          return html + (short ? shortCosts(f) : "");
        }
        /* A list to read, not to fill in: each thing the petition will ask for, with a button for the court's reason. */
        case "ready": {
          function readyRow(it) {
            return '<li><span class="rd-t"><b>' + esc(it.l) + '</b><span class="rd-tag' + (it.need ? " need" : "") + '">' + esc(it.tag) + "</span></span>" + chip("Why?", 'data-q="' + register(it.why) + '" aria-label="' + esc(it.why.q) + '"') + "</li>";
          }
          var must = f.items.filter(function (it) { return it.need; }), rest = f.items.filter(function (it) { return !it.need; });
          /* What is needed to start stays in view. The rest folds into one closed details, kept open across redraws. */
          return '<ul class="ready">' + must.map(readyRow).join("") + "</ul>" +
            (rest.length ? '<details class="ready-more"' + (readyMoreOpen ? " open" : "") + "><summary>Good to have, if you can get them (" + rest.length + ')</summary><ul class="ready-rest">' + rest.map(readyRow).join("") + "</ul></details>" : "");
        }
        case "multi": return optionList(s.id, f.options, v || [], false, ' data-f="' + s.id + '" data-multi="1"');
        case "group": return groupItems(f.items, function (k) { return a[k]; }, "", null);
        case "records": {
          var list = a[s.id] && a[s.id].length ? a[s.id] : [{}];
          return list.map(function (r, i) {
            return '<fieldset class="rec"><legend>' + esc(f.itemLabel) + " " + (i + 1) + "</legend>" + groupItems(f.items, function (k) { return r[k]; }, s.id + ".", i) +
              (list.length > 1 ? '<button type="button" class="link" data-remove="' + s.id + '" data-i="' + i + '">Remove</button>' : "") + "</fieldset>";
          }).join("") + (!f.max || list.length < f.max ? '<button type="button" class="btn ghost" data-add="' + s.id + '">' + esc(f.addLabel) + "</button>"
            /* At the limit, say why the list stops, in the court's words (hhPeople: PO-0102 p.4). */
            : f.maxNote ? '<div class="callout max-note" role="note"><span>You have listed ' + list.length + " people. The instructions say:</span>" + f.maxNote.map(function (k) { return qline(k); }).join("") + "</div>" : "");
        }
        case "incidents": return incidentsHtml(s);
        case "tiers":
          return f.tiers.map(function (t) {
            return '<div class="tier"><div class="tier-h"><b>' + esc(t.label) + "</b>" + chip("When can these be granted?", 'data-tier="' + esc(t.quote) + '" data-label="' + esc(t.label) + '"') + "</div>" +
              optionList(s.id, t.options, a[s.id] || [], false, ' data-f="' + s.id + '" data-multi="1"') + "</div>";
          }).join("");
        case "review": return reviewHtml() + '<p class="rv-dl"><button type="button" class="btn ghost" data-answers-file="1">Download your answers as data</button></p><p class="note">A file for a court’s computer system. Made in your browser; nothing is sent.</p>';
        case "documents": return '<p class="note">The preview of the generated forms is not in this version. In the portal, each form says who will see it.</p>';
        case "submitted":
          return '<p>This is where the prototype ends. In the portal, the clerk receives the filing and assigns a case number. <b>Track your filing</b> shows what the court would report from here, using made-up events.</p>' +
            '<ul class="docs">' + [["PO-0100", "Petition for an Order for Protection"], ["PO-0104", "Confidential Form"], ["PNW-0102", "Notice of Exclusion"]].map(function (d) { return "<li><b>" + d[0] + "</b> " + esc(d[1]) + " <span class=\"ql-c\">Submitted</span></li>"; }).join("") + "</ul>" +
            '<h3 class="next-h">What the court documents say happens next</h3>' + NEXT_QUOTES.map(function (k) { return qline(k); }).join("");
      }
      return "";
    }

    /* One incident, one of its four questions. Each question names the blank on the petition it fills,
       in the petition's own words, and gives no advice about what to put there. */
    function incidentsHtml(s) {
      incAt.i = Math.max(0, Math.min(incAt.i, a.inc.length - 1));
      var i = incAt.i, j = incAt.j, r = a.inc[i], h;
      function pick(v, label, more) {
        var on = r.mode === v;
        return '<div class="opt-box' + (on ? " on" : "") + '"><label class="opt-l"><input type="radio" name="incmode" data-f="inc.mode" data-rec="' + i + '" data-pick="' + v + '"' + (on ? " checked" : "") + "><b>" + label + "</b></label>" + (on && more ? '<div class="opt-more">' + more + "</div>" : "") + "</div>";
      }
      function sel(label, k, list) {
        var id = "f" + Math.random().toString(36).slice(2, 8);
        return '<div class="fld"><label for="' + id + '">' + label + '</label><select id="' + id + '" data-f="inc.' + k + '" data-rec="' + i + '" data-k="' + k + '"><option value="">Choose</option>' + list.map(function (o) { return '<option' + (String(r[k] || "") === String(o) ? " selected" : "") + ">" + o + "</option>"; }).join("") + "</select></div>";
      }
      var top = '<div class="inc-top"><p class="eyebrow">Incident ' + (i + 1) + " · " + (j + 1) + " of 4</p>" + (a.inc.length > 1 ? '<button type="button" class="link" data-remove="inc" data-i="' + i + '">Remove this incident</button>' : "") + "</div>" +
        '<ol class="subs" aria-label="Questions about this incident">' + SUBS.map(function (n, k) {
          return '<li class="' + (k < j ? "done" : k === j ? "now" : "") + '"' + (k === j ? ' aria-current="step"' : "") + '><span class="sb" aria-hidden="true"></span><span class="sb-n">' + (k < j ? "✓ " : "") + n + "</span></li>";
        }).join("") + "</ol>";
      if (j === 0) {
        var years = [], y0 = new Date().getFullYear(); for (var y = y0; y > y0 - 30; y--) years.push(y);
        h = '<div class="sub-h"><h3>When was it?</h3><p>The petition asks for the “Date of Incident”.</p></div><div class="opts" role="radiogroup" aria-label="When was it?">' +
          pick("exact", "I know the exact date", textInput("Date", r.exact != null ? r.exact : (r.mode ? "" : r.date), { f: "inc.exact", rec: i, k: "exact", as: "date" })) +
          pick("about", "I know about when", sel("Month", "month", MONTHS) + sel("Year", "year", years) + textInput("Anything else about when (optional)", r.dnote || "", { f: "inc.dnote", rec: i, k: "dnote" })) +
          pick("unsure", "I’m not sure yet", "") + '</div><p class="sub-note">“I’m not sure yet” is listed on the review page so you can come back to it.</p>';
      } else if (j === 1) {
        h = '<div class="sub-h"><h3>Where did it happen?</h3><p>The petition asks for the “Place of Incident”.</p></div>' + textInput("Place", r.place, { f: "inc.place", rec: i, k: "place" });
      } else if (j === 2) {
        h = '<div class="sub-h"><h3>What happened?</h3><p>The petition asks for a “Description of Incident”.</p></div>' +
          lookForHtml() +
          (s.notice ? '<div class="callout"><span class="ql-t">Before you write</span><span>' + esc(s.notice.text.replace(/^Before you attach anything: t/, "T")) + "</span>" + qline(s.notice.quote) + "</div>" : "") +
          textInput("What happened", r.what, { f: "inc.what", rec: i, k: "what", wide: true }, true) +
          '<p class="sub-note">There is no length limit. You can stop here: “Take a break” keeps what you have written while this page stays open.</p>';
      } else {
        h = '<div class="sub-h"><h3>Who was there?</h3></div>' + qline("present", "The petition says") + textInput("Who was there", r.present, { f: "inc.present", rec: i, k: "present", wide: true, picks: presentNames(a) }) +
          (i === a.inc.length - 1 ? '<div class="inc-more"><b>Is there another incident to tell the court about?</b><span>Give each incident its own date, place, and the people who were there.</span><button type="button" class="btn ghost" data-add="inc">Add another incident</button></div>' : "");
      }
      return top + h + '<div data-increqs="' + i + '">' + reqList(stepReqs(s, i)) + "</div>";
    }

    /* The review lists every unmet requirement, grouped by section, with a way back to the question. */
    /* The tick that says an answer may be wrong. It is offered on every question a person answers, and never
       on the opening page or the review, documents and submitted pages. */
    function asksSomething(s, i) { return i > 0 && SPECIAL.indexOf(s.field.type) < 0 && s.field.type !== "ready"; }
    function unsureHtml(s, i) {
      if (!asksSomething(s, i)) return "";
      /* A press-on, press-off button, not a checkbox: on this page a checkbox is always one of the answers. */
      return '<button type="button" class="unsure' + (unsure[s.id] ? " on" : "") + '" data-unsure="1" aria-pressed="' + (unsure[s.id] ? "true" : "false") + '"><i aria-hidden="true"></i><span>I’m not sure about this answer</span></button>';
    }
    function pointerList(list) {
      return '<ul class="reqs">' + list.map(function (s) {
        return '<li class="warn"><b>' + esc(s.title) + '</b><button type="button" class="link" data-go="' + esc(s.id) + '">Go to question</button></li>';
      }).join("") + "</ul>";
    }
    function reviewHtml() {
      var R = P.reqs(a), steps = visible(), groups = [];
      var asked = steps.filter(function (s, i) { return asksSomething(s, i); });
      var us = asked.filter(function (s) { return unsure[s.id] && answered(s); });
      var bl = asked.filter(function (s) { return !answered(s) && !unknown[s.id]; });
      var usHtml = us.length ? '<div class="rv-g" data-rv="unsure"><div class="rv-h"><b>Answers you marked “not sure”</b></div>' + pointerList(us) + "</div>" : "";
      var blHtml = bl.length ? '<div class="rv-g" data-rv="blank"><div class="rv-h"><b>Questions left blank</b></div><p class="note">You may have skipped these on purpose, or missed them.</p>' + pointerList(bl) + "</div>" : "";
      var dk = steps.filter(function (s) { return unknown[s.id] && !answered(s); });
      var dkHtml = dk.length ? '<div class="rv-g" data-rv="unknown"><div class="rv-h"><b>Questions you marked “I don’t know yet”</b></div><p class="note">Find these out before you file. The court’s requirement for each, where the forms give one, is listed below.</p><ul class="reqs">' + dk.map(function (s) {
        return '<li class="warn"><b>' + esc(s.title) + '</b><button type="button" class="link" data-go="' + esc(s.id) + '">Go to question</button></li>';
      }).join("") + "</ul></div>" : "";
      P.SECTIONS.forEach(function (name, sec) {
        var items = [];
        steps.forEach(function (s) { if (s.section === sec && R[s.id]) R[s.id].forEach(function (r) { items.push({ s: s, r: r }); }); });
        if (items.length) groups.push({ name: name, items: items });
      });
      dkHtml = usHtml + dkHtml + blHtml;
      if (!groups.length) return dkHtml + '<p class="note">Every requirement this flow checks is met.</p>';
      var total = groups.reduce(function (n, g) { return n + g.items.length; }, 0);
      var sum = '<p class="rv-sum"><b>' + total + "</b><span>" + (total === 1 ? "requirement not met" : "requirements not met") + " in " + esc(groups.map(function (g) { return g.name; }).join(", ")) + ".</span></p>";
      return sum + dkHtml + groups.map(function (g) {
        return '<div class="rv-g"><div class="rv-h"><b>' + esc(g.name) + "</b><span>" + g.items.length + (g.items.length === 1 ? " item" : " items") + "</span></div>" + g.items.map(function (it) {
          return '<ul class="reqs"><li class="' + esc(it.r.level || "warn") + '"><span class="lv">' + esc(LEVEL[it.r.level] || "Not yet met") + "</span><b>" + esc(it.s.title) + "</b><span>" + esc(it.r.text) + "</span>" + (it.r.quote ? qline(it.r.quote) : "") +
            '<button type="button" class="link" data-go="' + esc(it.s.id) + '">Go to question</button></li></ul>';
        }).join("") + "</div>";
      }).join("");
    }

    function derivedBox(s) {
      if (s.id !== "rel" || !(a.rel || []).length) return "";
      var cat = REL_ORDER.filter(function (h) { return (a.rel || []).indexOf(h[0]) >= 0; }).map(function (h) { return h[1]; });
      if (cat.length) return '<div class="derived"><span class="ql-t">Category we derived for the petition</span><b>' + esc(cat[0]) + "</b><span>Family or household member. The court’s tutorial asks for the closest or most intimate relationship when several apply" + (cat.length > 1 ? "; also true: " + esc(cat.slice(1).map(function (c) { return c.toLowerCase(); }).join("; ")) + "." : ".") + "</span></div>";
      return '<div class="derived"><span class="ql-t">Category we derived for the petition</span><b>Not a family or household member</b><span>Stalking, sex offense, and harassment orders do not require one.</span>' + qline("notHousehold") + "</div>";
    }

    /* The two question chips under a step's title, as the original built them. */
    function questionChips(s, isIntro) {
      if (SPECIAL.indexOf(s.field.type) >= 0) return [];
      var list = [], panel = P.PANELS[s.section] || [];
      if (!isIntro) {
        if (s.helpQuote) list.push({ q: s.helpLabel || "Why does the form ask this?", intro: "The court documents say:", quotes: [s.helpQuote] });
        else if (s.explain) list.push({ q: "Why does this matter?", intro: "The court documents say:", quotes: s.explain });
        var first = panel.filter(function (x) { return !x.refuse && !list.some(function (h) { return h.quotes.join() === x.quotes.join(); }); })[0];
        if (first && !s.noPanelChip) list.push(first);
        list = list.slice(0, 2);
      }
      /* Words this step uses that the court defines: one chip each, up to two. */
      var text = [s.title, s.help].concat((s.field.options || []).map(function (o) { return o.l + " " + (o.note || ""); })).join(" ");
      TERMS.find(text).filter(function (t) { return !list.some(function (x) { return x.q.toLowerCase().indexOf(t.label) >= 0; }); }).slice(0, 2).forEach(function (t) { list.push(TERMS.ask(t)); });
      return list;
    }

    var ASKS = [];
    function register(o) { ASKS.push(o); return ASKS.length - 1; }
    function firstStepOf(sec) { var v = visible(); for (var i = 0; i < v.length; i++) if (v[i].section === sec) return v[i].id; return null; }

    function navHtml(s, i, v) {
      var last = i === v.length - 1, special = SPECIAL.indexOf(s.field.type) >= 0, ok = answered(s) || i === 0 || !!unknown[s.id], nextId = v[i + 1] ? v[i + 1].id : "";
      var label = i === 0 ? "Start" : nextId === "review" ? "Review" : s.field.type === "review" ? "Continue to documents" : s.field.type === "documents" ? "Submit to the court" : "Next question";
      var canSkip = !last && i > 0 && !answered(s) && !special && !!s.optional;
      if (s.field.type === "incidents") {
        var j = incAt.j, r = a.inc[incAt.i] || {}, can = j < 2 || (j === 2 ? filled(r.what) || !!unknown[s.id] : ok);
        return '<div class="nav"><button type="button" class="btn ghost" data-nav="back">Back</button><button type="button" class="link" data-pause="1">Take a break</button>' +
          '<span class="nav-r">' + (j >= 2 && !answered(s) && !unknown[s.id] ? '<button type="button" class="link" data-nav="unknown">I don’t know yet</button>' : "") +
          '<button type="button" class="btn" data-nav="next"' + (can ? "" : " disabled") + ">" + (j < 3 ? "Next: " + SUBS[j + 1] : "I’ve finished adding incidents") + "</button></span></div>";
      }
      return '<div class="nav"><button type="button" class="btn ghost" data-nav="back"' + (i === 0 ? " disabled" : "") + ">Back</button>" +
        '<span class="nav-r">' + (canSkip ? '<button type="button" class="link" data-nav="skip">Skip for now</button>' : "") +
        (!last && i > 0 && !answered(s) && !special && !unknown[s.id] ? '<button type="button" class="link" data-nav="unknown">I don’t know yet</button>' : "") +
        (s.field.type === "submitted" || last ? "" : '<button type="button" class="btn" data-nav="' + (s.field.type === "documents" ? "submit" : "next") + '"' + (ok ? "" : " disabled") + ">" + label + "</button>") + "</span></div>";
    }

    /* The six parts shown at the top. A part is done when every required question in it is answered and
       every optional one has been answered or passed; started when anything in it has been opened,
       answered or skipped; otherwise not started. */
    function phaseOf(sec) { for (var k = 0; k < P.PHASES.length; k++) if (P.PHASES[k].sections.indexOf(sec) >= 0) return k; return 0; }
    function phaseInfo(k) {
      var ph = P.PHASES[k], steps = visible().filter(function (s) { return ph.sections.indexOf(s.section) >= 0; });
      var content = steps.filter(function (s) { return SPECIAL.indexOf(s.field.type) < 0; });
      /* A question marked "I don't know yet" is passed but not credited: it never fills the marker or earns the tick. */
      function passed(s) { return answered(s) || (!!attempted[s.id] && !unknown[s.id]); }
      var left = content.filter(function (s) { return !s.optional && !answered(s) && !unknown[s.id]; }).length;
      var notKnown = content.filter(function (s) { return unknown[s.id] && !answered(s); }).length;
      var visited = steps.some(function (s) { return s.id === stepId || seen(s) || (SPECIAL.indexOf(s.field.type) < 0 && answered(s)); });
      var state, pct;
      if (!content.length) { state = submitted ? "done" : (visited ? "started" : "todo"); pct = submitted ? 100 : 0; }
      else {
        pct = Math.round(100 * content.filter(passed).length / content.length);
        state = left === 0 && pct === 100 ? "done" : (visited ? "started" : "todo");
      }
      var unmet = 0; ph.sections.forEach(function (sec) { unmet += unmetInSection(sec); });
      return { state: state, left: left, unmet: unmet, steps: steps, pct: pct, notKnown: notKnown };
    }
    function phaseTarget(k) {
      var info = phaseInfo(k), pick = info.steps.filter(function (s) { return SPECIAL.indexOf(s.field.type) < 0 && !s.optional && !answered(s); })[0] || info.steps[0];
      return pick ? pick.id : null;
    }
    var TICK = '<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="M3 8.5l3.2 3.2L13 4.8" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    /* One pill per part, filled by the share of its questions answered. The name carries a tick when the
       part is done, and a short count when something in it still needs a look. */
    function phaseBar(curSection) {
      var now = phaseOf(curSection);
      return P.PHASES.map(function (ph, k) {
        var info = phaseInfo(k), check = info.notKnown + info.unmet;
        var word = info.state === "done" ? "done" : info.state === "started" ? "in progress" : "not started";
        return '<li class="ph ' + info.state + (k === now ? " now" : "") + '"' + (k === now ? ' aria-current="step"' : "") + '><button type="button" data-phase="' + k + '" aria-label="Part ' + (k + 1) + ", " + esc(ph.name) + ", " + word + (check ? ", " + check + " to check" : "") + '">' +
          '<span class="mk" style="--p:' + info.pct + '" aria-hidden="true"></span>' +
          '<span class="ph-n" aria-hidden="true"><span class="ph-num">' + (info.state === "done" ? TICK : k + 1) + "</span> " + esc(ph.name) +
          (check ? '<span class="unm"> · ' + check + "</span>" : "") + "</span></button></li>";
      }).join("");
    }
    /* The current part's counts, as short labels under the bar. */
    function partChips(k) {
      var info = phaseInfo(k), out = [];
      if (info.left) out.push('<span class="st-chip">' + info.left + " required left</span>");
      if (info.notKnown) out.push('<span class="st-chip warn">' + info.notKnown + " marked “I don’t know yet”</span>");
      if (info.unmet) out.push('<span class="st-chip warn">' + info.unmet + (info.unmet === 1 ? " requirement not met" : " requirements not met") + "</span>");
      if (!out.length && info.state === "done") out.push('<span class="st-chip ok">All answered</span>');
      return out.join("");
    }

    function render() {
      ASKS = []; termSeen = {};
      var v = visible(), i = idx(), s = v[i], isIntro = s.id === "have";
      var secs = phaseBar(s.section), pk = phaseOf(s.section);
      var chips = questionChips(s, isIntro).map(function (q) { return chip(q.q, 'data-q="' + register(q) + '"'); }).join(" ");
      var isInc = s.field.type === "incidents";
      var top = '<div class="card parts prep-top"><div class="parts-h"><p class="kicker eyebrow">Part ' + (pk + 1) + " of " + P.PHASES.length + '</p><p class="parts-n">' + esc(P.PHASES[pk].name) + '</p><button type="button" class="link" data-restart="1">Start over</button></div>' +
        '<ol class="phases" aria-label="Parts of the petition">' + secs + "</ol></div>";
      if (paused) {
        var H = P.SUPPORT.hotline;
        el.innerHTML = top + '<section class="card step pause" aria-labelledby="st-t"><h2 id="st-t">Take a break</h2>' +
          '<p class="help-t">Take the time you need. What you have written is kept while this page stays open. Closing the page clears it.</p>' +
          '<div class="callout"><span>If you want to talk to someone: call the ' + esc(H.name) + ' at <a href="tel:' + esc(H.tel) + '">' + esc(H.phone) + "</a>, or " + esc(H.text) + ". If you are in danger now, call 911.</span></div>" +
          '<div class="nav"><span></span><span class="nav-r"><button type="button" class="btn" data-resume="1">Continue where I stopped</button></span></div></section>';
        return;
      }
      var explain = s.explain ? '<div class="explain"><span class="ql-t">' + esc(s.explainTitle || "Read this before you answer") + "</span>" + s.explain.map(function (k) { return qline(k); }).join("") +
        (s.acp ? '<div class="acp"><span class="ql-t">Contacting the Address Confidentiality Program</span><div class="acp-g"><div><b>(317) 232-4747</b><span>Phone, from PO-0102, p. 9</span></div><div><b>confidential@atg.state.in.us</b><span>Email, from PO-0100, p. 3</span></div></div><span>The portal and the court’s tutorial also give two different mailing addresses. Waiting on the client to confirm one verified contact.</span></div>' : "") + "</div>" : "";
      var banner = s.id === "relief" && a.reason === "harassment" ? '<div class="banner"><span class="ql-t">You chose harassment as the basis for this petition</span><span>“' + esc(P.QUOTES.harassAlone.text) + "”</span><span class=\"ql-c\">" + cite("harassAlone") + "</span></div>" : "";
      var help = isIntro ? "This asks the court for an order for protection for you. It goes one question at a time. " + (s.help || "") : (s.help || "");
      var big = !isShort(s.field) && s.icon ? icon("ic-step-" + s.icon, "step-ic") : "";
      el.innerHTML = top +
        '<section class="card step' + (isInc ? " inc" : "") + '" aria-labelledby="st-t"><div class="step-head' + (big ? " has-ic" : "") + '">' + (big ? '<span class="step-tile">' + big + "</span>" : "") + '<div class="step-hd">' +
        (SPECIAL.indexOf(s.field.type) >= 0 || s.field.type === "ready" ? "" : '<p class="reqrow"><span class="req-tag ' + (s.optional ? "opt" : "req") + '">' + (s.optional ? "Optional" : "Required") + "</span><span>" + (isInc ? "Four short questions for each incident." : s.optional ? "You can skip this one." : "Answer it, or choose “I don’t know yet”.") + "</span></p>") +
        '<h2 id="st-t">' + esc(s.title) + "</h2>" +
        (help && !isInc ? '<p class="help-t">' + esc(help) + (s.helpQuote && !isIntro ? " " + cite(s.helpQuote) : "") + "</p>" : "") + "</div></div>" +
        (s.care ? '<div class="care" role="note">' + esc(s.care) + "</div>" : "") +
        (unknown[s.id] && !answered(s) ? '<p class="unk-note">You marked this as not known yet. You can answer it now, or leave it and find out before you file.</p>' : "") +
        (chips ? '<div class="askrow"><span class="ask-l">Ask the guide:</span>' + chips + "</div>" : "") +
        (s.notice && !isInc ? '<div class="callout"><span>' + esc(s.notice.text) + "</span>" + qline(s.notice.quote) + "</div>" : "") +
        explain + banner + (s.id === "reason" ? compareHtml(s) : "") +
        '<div class="body">' + field(s) + "</div>" + unsureHtml(s, i) + derivedBox(s) + '<div id="reqs-slot">' + reqList(stepReqs(s, null)) + "</div>" +
        '<div id="nav-slot">' + navHtml(s, i, v) + "</div>" +
        '<p class="ask-foot">Questions? <button type="button" class="link" data-openguide="1">Ask about this step</button>, or contact your county clerk’s office about where and how to file. Court staff cannot give legal advice.</p></section>';
      if (sectionHook) sectionHook(s.section, s);
    }

    /* Typing or choosing changes what is answered and what is unmet, so the requirements and the
       buttons are refreshed without redrawing the fields (which would drop focus). */
    function refreshDynamic() {
      var v = visible(), i = idx(), s = v[i];
      var slot = el.querySelector("#reqs-slot"); if (slot) slot.innerHTML = reqList(stepReqs(s, null));
      if (s.field.type === "incidents") (a.inc || []).forEach(function (r, k) { var d = el.querySelector('[data-increqs="' + k + '"]'); if (d) d.innerHTML = reqList(stepReqs(s, k)); });
      var nav = el.querySelector("#nav-slot"); if (nav) nav.innerHTML = navHtml(s, i, v);
      var bar = el.querySelector(".phases"); if (bar) bar.innerHTML = phaseBar(s.section);
      var lt = el.querySelector("#left-t"); if (lt) lt.innerHTML = partChips(phaseOf(s.section));
    }

    function setRec(list, i, k, val) { list[i] = list[i] || {}; list[i][k] = val; }
    function touch() { touched[stepId] = true; }

    /* What a typed field holds goes into the answers, whichever kind of step it sits in. */
    function store(t) {
      var f = t.dataset.f;
      if (f.indexOf("inc.") === 0) { var ir = a.inc[+t.dataset.rec]; ir[t.dataset.k] = t.value; if (/^(exact|month|year|dnote)$/.test(t.dataset.k)) ir.date = incDate(ir); }
      else if (t.dataset.rec != null && f.indexOf(".") > 0) { var sid = f.split(".")[0]; a[sid] = a[sid] || []; setRec(a[sid], +t.dataset.rec, t.dataset.k, t.value); }
      else a[f] = t.value;
    }
    el.addEventListener("input", function (e) {
      var t = e.target; if (!t.dataset || !t.dataset.f || t.type === "radio" || t.type === "checkbox") return;
      store(t);
      /* A note about the answer's shape goes away as soon as the answer is being changed. */
      if (t.dataset.as) { var n = t.closest(".fld").querySelector(".fmt"); if (n && n.firstChild) n.textContent = ""; }
      touch(); refreshDynamic();
    });

    /* Leaving a field of a known kind: the answer is tidied (a phone number's brackets, a date's
       slashes, a county's capital letter), and a note is shown if it does not look like that kind
       of answer. */
    function settle(t) {
      var kind = t.dataset.as, slot = t.closest(".fld").querySelector(".fmt"); if (!kind || !slot) return;
      var spec = t.dataset.other ? { notSameAs: t.dataset.other, same: (P.STEPS.filter(function (s) { return s.id === t.dataset.f; })[0] || { field: {} }).field.same } : null;
      var tidied = IN.format(kind, t.value);
      if (tidied !== t.value) { t.value = tidied; store(t); refreshDynamic(); }
      slot.textContent = noteFor(kind, t.value, spec);
    }
    el.addEventListener("focusout", function (e) {
      var t = e.target; if (!t.dataset || !t.dataset.as) return;
      settle(t);
    });
    el.addEventListener("change", function (e) {
      var t = e.target; if (!t.dataset || !t.dataset.f || (t.type !== "radio" && t.type !== "checkbox")) return;
      var f = t.dataset.f, val = t.dataset.pick;
      if (t.dataset.rec != null && f.indexOf(".") > 0) { var sid = f.split(".")[0], key = f.split(".")[1]; a[sid] = a[sid] || []; setRec(a[sid], +t.dataset.rec, key, val); if (sid === "inc") a.inc[+t.dataset.rec].date = incDate(a.inc[+t.dataset.rec]); }
      else if (t.dataset.multi) { var list = a[f] || []; a[f] = t.checked ? list.concat(val) : list.filter(function (x) { return x !== val; }); }
      else a[f] = val;
      touch(); render();
    });
    /* toggle does not bubble, so listen in the capture phase. */
    el.addEventListener("toggle", function (e) {
      if (!e.target.classList) return;
      if (e.target.classList.contains("compare")) cmpOpen = e.target.open;
      if (e.target.classList.contains("ready-more")) readyMoreOpen = e.target.open;
    }, true);
    function go(id) { stepId = id; render(); window.scrollTo(0, 0); }
    el.addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return;
      if (b.dataset.answersFile) {
        var blob = new Blob([JSON.stringify(answersFile(a, visible()), null, 2)], { type: "application/json" });
        var link = document.createElement("a"), href = URL.createObjectURL(blob);
        link.href = href; link.download = "petition-answers.json"; document.body.appendChild(link); link.click(); document.body.removeChild(link);
        setTimeout(function () { URL.revokeObjectURL(href); }, 0);
        return;
      }
      if (b.dataset.unsure) {
        unsure[stepId] = !unsure[stepId];
        b.classList.toggle("on", !!unsure[stepId]); b.setAttribute("aria-pressed", unsure[stepId] ? "true" : "false");
        return;
      }
      if (b.dataset.q != null) { ask(ASKS[+b.dataset.q]); return; }
      if (b.dataset.timepick) {
        var tf = b.closest(".fld").querySelector("[data-as],[data-f]");
        tf.value = IN.togglePick(tf.value, b.dataset.timepick); store(tf); touch();
        [].forEach.call(b.parentNode.children, function (x) { var on = IN.hasPick(tf.value, x.dataset.timepick); x.classList.toggle("on", on); x.setAttribute("aria-pressed", on ? "true" : "false"); });
        refreshDynamic(); return;
      }
      if (b.dataset.explain) { e.preventDefault(); var p = b.dataset.explain.split(":"); var sg = findSugg(OPTION_HELP[p[0]][p[1]]); if (sg) ask(sg); return; }
      if (b.dataset.tier) {
        var quotes = a.reason === "harassment" ? [b.dataset.tier, "harassAlone"] : [b.dataset.tier];
        ask({ q: "When can these be granted?", intro: "The instructions group relief by when the judge can grant it. For this group:", quotes: quotes }); return;
      }
      if (b.dataset.openguide) { openGuide(); return; }
      if (b.dataset.restart) { reset(); render(); window.scrollTo(0, 0); return; }
      if (b.dataset.phase) { var pt = phaseTarget(+b.dataset.phase); if (pt) go(pt); return; }
      if (b.dataset.section) { var first = firstStepOf(+b.dataset.section); if (first) go(first); return; }
      if (b.dataset.go) { go(b.dataset.go); return; }
      if (b.dataset.add) { var id = b.dataset.add; if (id === "inc") { a.inc.push({ date: "", place: "", what: "", present: "" }); incAt = { i: a.inc.length - 1, j: 0 }; } else { a[id] = a[id] && a[id].length ? a[id] : [{}]; a[id].push({}); } touch(); render(); if (id === "inc") window.scrollTo(0, 0); return; }
      if (b.dataset.remove) { var rid = b.dataset.remove; a[rid].splice(+b.dataset.i, 1); if (rid === "inc") incAt = { i: Math.max(0, Math.min(+b.dataset.i, a.inc.length - 1)), j: 0 }; touch(); render(); return; }
      if (b.dataset.pause) { paused = true; render(); window.scrollTo(0, 0); return; }
      if (b.dataset.resume) { paused = false; render(); window.scrollTo(0, 0); return; }
      var n = b.dataset.nav; if (!n || b.disabled) return;
      var v = visible(), i = idx();
      /* Inside the incidents step, Back and Next move between its four questions and between incidents first. */
      if (cur().field.type === "incidents" && (n === "back" || n === "next")) {
        if (n === "next" && incAt.j < 3) { incAt.j++; touch(); render(); window.scrollTo(0, 0); return; }
        if (n === "next" && incAt.i < a.inc.length - 1) { incAt = { i: incAt.i + 1, j: 0 }; render(); window.scrollTo(0, 0); return; }
        if (n === "back" && incAt.j > 0) { incAt.j--; render(); window.scrollTo(0, 0); return; }
        if (n === "back" && incAt.i > 0) { incAt = { i: incAt.i - 1, j: 3 }; render(); window.scrollTo(0, 0); return; }
      }
      if (n === "back" && i > 0) go(v[i - 1].id);
      else if (n === "unknown") { unknown[stepId] = true; attempted[stepId] = true; go(v[Math.min(i + 1, v.length - 1)].id); }
      else if (n === "next" || n === "skip") { attempted[stepId] = true; if (n === "skip") skipped[stepId] = true; go(v[Math.min(i + 1, v.length - 1)].id); }
      else if (n === "submit" && !submitted) { submitted = true; if (i < v.length - 1) stepId = v[i + 1].id; render(); if (submitHook) submitHook(); }
    });

    /* What is missing from the petition as submitted: each unmet requirement the flow checks, and each
       required question left unanswered. The clerk page lists these and lets the clerk choose which go
       in the correction notice. */
    function flags() {
      var R = P.reqs(a), out = [];
      visible().forEach(function (s) {
        if (SPECIAL.indexOf(s.field.type) >= 0) return;
        var rs = R[s.id] || [];
        rs.forEach(function (r, k) { out.push({ id: s.id + ":" + k, title: s.title, text: r.text, level: r.level || "warn" }); });
        if (!rs.length && !s.optional && !answered(s)) out.push({ id: s.id, title: s.title, text: unknown[s.id] ? "The filer marked this “I don’t know yet”." : "Not answered.", level: "warn" });
        else if (!rs.length && s.optional && !answered(s) && unknown[s.id]) out.push({ id: s.id, title: s.title, text: "The filer marked this “I don’t know yet”.", level: "warn" });
        if (unsure[s.id] && answered(s)) out.push({ id: s.id + ":unsure", title: s.title, text: "The filer answered this and marked the answer “not sure”.", level: "warn" });
      });
      return out;
    }

    /* What happened on each page, with nothing a person typed or chose: one word per page. This is what
       the database's form_quality table holds (db/schema.sql) and what results.js sends.
         not_shown  the question did not apply, so it was never offered
         answered   answered
         not_sure   answered, and marked "I'm not sure about this answer"
         dont_know  not answered, and marked "I don't know yet"
         skipped    not answered, and passed with "Skip for now"
         blank      not answered and nothing said: jumped past, so it may have been missed */
    function results() {
      var R = P.reqs(a), on = {};
      visible().forEach(function (s) { on[s.id] = 1; });
      return P.STEPS.filter(function (s) { return SPECIAL.indexOf(s.field.type) < 0 && s.field.type !== "ready"; }).map(function (s) {
        var r = !on[s.id] ? "not_shown" : answered(s) ? (unsure[s.id] ? "not_sure" : "answered") : unknown[s.id] ? "dont_know" : skipped[s.id] ? "skipped" : "blank";
        return { step_id: s.id, result: r, failed_check: !!(on[s.id] && R[s.id] && R[s.id].length) };
      });
    }

    render();
    return { flags: flags, results: results, render: render, current: cur, answers: function () { return a; }, restart: function () { reset(); render(); } };
  }

  root.PREPARE = { create: create, OPTION_HELP: OPTION_HELP, answeredIn: answeredIn, presentNames: presentNames, answersFile: answersFile };
})(typeof window !== "undefined" ? window : this);
