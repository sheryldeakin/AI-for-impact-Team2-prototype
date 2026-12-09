"""Build "Who can tell you what" (explainer/who-can-tell-you-what.html), a standalone page.

usage: python -I explainer/build.py
Reads story.json (the five questions), help.json (every kind of help found), claims.json and
quotes.json (each outside quotation and whether check_quotes.py found it on its live source),
and the court's own sentences from src/petition-data.js through the site's build, which checks
them word for word against the saved court documents.

Refuses to write the page if: a quotation it uses was not found on its source, or was last
checked more than 30 days ago; a court sentence is not in the court's text; a marked phrase is
not in the sentence it marks; the page says chatbot or virtual assistant, or carries a long dash
of our own; or a mark is left unfilled. Counts on the page are worked out here, never typed.
"""
import datetime
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "who-can-tell-you-what.html")
sys.path.insert(0, ROOT)
import build as site  # noqa: E402  the site's build: check_petition() matches the court's sentences

WORDS = ["none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
VERDICT = {"may": "May answer", "maynot": "May not", "norule": "No rule of its own", "site": "This site", "unknown": "No rule found", "doesnot": "Does not"}
LEVEL = {"info": "Legal information", "defs": "Information and definitions", "advice": "Legal advice", "none": "No rule of its own",
         "none-allowed": "No legal help", "unread": "Not read"}
LQ, RQ = "“", "”"


def load(name):
    return json.load(io.open(os.path.join(HERE, name), encoding="utf-8"))


def esc(s):
    return html.escape(s, quote=True)


def context():
    """Everything both pages are built from: the data, the checked quotations, fill() and the two
    worked examples. build_walk.py uses it too, so the step-by-step version cannot say anything
    the reference page's checks have not passed."""
    story, helpd, found, debate = load("story.json"), load("help.json"), load("quotes.json"), load("debate.json")
    claims = load("claims.json")["claims"] + load("claims-debate.json")["claims"] + load("claims-tools.json")["claims"]
    court_list, faults = site.check_petition()
    if faults:
        sys.exit("build refused: the site's court quotations have faults: " + "; ".join(faults[:3]))
    court = {k: t for k, _, t in court_list}
    needle = {c["id"]: c["needles"][0] for c in claims}
    today, used = datetime.date.today(), set()

    def fill(s):
        """Our own sentence, with [[id]] and [[k:key]] replaced by checked quotations."""
        def one(m):
            key = m.group(1)
            if key.startswith("k:"):
                if key[2:] not in court:
                    sys.exit("build refused: no court sentence named " + key[2:])
                text = court[key[2:]]
            else:
                if key not in needle:
                    sys.exit("build refused: no claim named " + key)
                st = found.get(key)
                if not st or not st["ok"]:
                    sys.exit("build refused: the quotation '%s' was not found on its source (%s)" % (key, st["why"] if st else "never checked"))
                if (today - datetime.date.fromisoformat(st["checked"])).days > 30:
                    sys.exit("build refused: the quotation '%s' was last checked %s; run check_quotes.py" % (key, st["checked"]))
                used.add(key)
                text = needle[key]
            return '<span class="q">' + LQ + esc(text) + RQ + "</span>"
        parts = re.split(r"(\[\[[^\]]+\]\])", s)
        out = "".join(one(re.match(r"\[\[([^\]]+)\]\]", p)) if p.startswith("[[") else esc(p) for p in parts)
        if out.endswith("</span>") and not re.search(r"[.?!]" + RQ + "</span>$", out):
            out += "."
        return out

    kinds = {k["id"]: k for k in helpd["kinds"]}
    kind_name = {k["id"]: k["name"] for k in story["kinds"]}

    # ---- the four kinds ----
    line = "".join('<li data-kind="%s"><a href="#kinds"><span>%s</span><small>%s</small></a></li>' % (k["id"], esc(k["name"]), esc(k["who"])) for k in story["kinds"])
    kind_cards = "".join(
        '<li class="kind"><h3>%s</h3><p>%s</p><p class="eg">%s</p><p>%s</p><p class="who"><span>Who may give it</span>%s</p></li>'
        % (esc(k["name"]), esc(k["what"]), esc(k["eg"]), fill(k["why"]), esc(k["who"])) for k in story["kinds"])

    # ---- the two worked examples ----
    def terms_demo():
        t = story["terms"]
        sent, put = esc(court[t["sentence"]]), {}
        # Each phrase is swapped for a token first and the markup put in at the end, so a phrase
        # that also appears inside a definition (held in an attribute) is never touched twice.
        for n, it in enumerate(t["list"]):
            if sent.count(esc(it["term"])) != 1:
                sys.exit("build refused: the term '%s' is not in the court's sentence exactly once" % it["term"])
            sent = sent.replace(esc(it["term"]), "@@d%d@@" % n)
            put["@@d%d@@" % n] = ('<button type="button" data-def="%s" data-from="%s" aria-pressed="%s">%s</button>'
                                  % (esc(court[it["key"]]), esc(it["from"]), "true" if n == 0 else "false", esc(it["term"])))
        for n, u in enumerate(t["undefined"]):
            if sent.count(esc(u)) < 1:
                sys.exit("build refused: '%s' is not in the court's sentence" % u)
            sent = sent.replace(esc(u), "@@u%d@@" % n, 1)
            put["@@u%d@@" % n] = '<span class="undef">%s</span>' % esc(u)
        for k, v in put.items():
            sent = sent.replace(k, v)
        first = t["list"][0]
        after = t["after"].replace("{DEFINED}", WORDS[len(t["list"])]).replace("{UNDEFINED}", WORDS[len(t["undefined"])])
        return ('<div class="demo" data-terms><h3>%s</h3><p class="court">%s%s%s</p>'
                '<p class="def" aria-live="polite"><span class="from">%s</span><span class="q">%s%s%s</span></p><p class="after">%s</p><p class="after">%s</p></div>'
                % (esc(t["intro"]), LQ, sent, RQ, esc(first["from"]), LQ, esc(court[first["key"]]), RQ, esc(t["hint"]), esc(after)))

    def rewrite_demo():
        r = story["rewrite"]
        sent, simple = esc(court[r["court"]]), esc(r["simple"])
        order = sorted(range(len(r["changes"])), key=lambda n: -len(r["changes"][n]["from"]))
        for n in order:
            f = esc(r["changes"][n]["from"])
            if f not in sent:
                sys.exit("build refused: '%s' is not in the court's sentence" % r["changes"][n]["from"])
            sent = sent.replace(f, "@@%d@@" % n, 1)
        for n, c in enumerate(r["changes"]):
            sent = sent.replace("@@%d@@" % n, "<mark>%s<sup>%d</sup></mark>" % (esc(c["from"]), n + 1))
            to = esc(c["to"])
            if not to.startswith("("):
                if simple.count(to) != 1:
                    sys.exit("build refused: '%s' is not in the simpler version exactly once" % c["to"])
                simple = simple.replace(to, "<mark>%s<sup>%d</sup></mark>" % (to, n + 1))
        changes = "".join("<li><span><b>%s</b> became <b>%s</b>. %s</span></li>" % (esc(c["from"]), esc(c["to"]), esc(c["why"])) for c in r["changes"])
        return ('<div class="demo" data-rewrite><h3>The same sentence, two ways</h3>'
                '<div class="switch" role="group" aria-label="Which version to show"><button type="button" data-show="court" aria-pressed="true">The court\'s words</button>'
                '<button type="button" data-show="simple" aria-pressed="false">A simpler version</button></div>'
                '<div data-view="court"><p class="court">%s%s%s</p></div>'
                '<div data-view="simple" hidden><p class="court">%s%s%s</p><p class="after">%s</p></div>'
                '<ol class="changes">%s</ol><p class="after">%s</p><p class="after">%s</p></div>'
                % (LQ, sent, RQ, LQ, simple, RQ, esc(r["simpleNote"]), changes, esc(r["after"]), fill(r["keeps"])))

    return dict(story=story, helpd=helpd, debate=debate, claims=claims, found=found, court=court, fill=fill, used=used, kinds=kinds,
                kind_name=kind_name, line=line, kind_cards=kind_cards, terms_demo=terms_demo, rewrite_demo=rewrite_demo)


SITE_NAME = "Protection order e-filing"
MASTHEAD = ('<header class="bar"><div class="wrap"><a class="home" href="index.html" aria-label="Indiana Judicial Branch, Protection order e-filing: go to the first page">'
            '<img class="bar-mark" src="__LOGOSRC__" alt="" width="147" height="208"><span class="names"><span class="t1">Indiana Judicial Branch</span><span class="t2">Protection order e-filing</span></span></a>'
            '<span class="bar-note">A class demonstration. Not a court service.</span></div></header>')
FOOT = ('<footer class="site-foot"><div class="wrap"><div class="sf-l"><p class="sf-line serif">You deserve to feel safe. You do not have to do this alone.</p>'
        '<p class="sf-911">If you are in danger now, <b>call 911</b>.</p><button type="button" class="sf-exit" id="quick-exit">Quick exit</button>'
        '<p class="sf-exit-note">Quick exit opens a weather page in place of this one. It does not clear your browsing history.</p></div>'
        '<div class="sf-bot"><b>Indiana Judicial Branch · Protection order e-filing</b><span class="demo-note">__NOTE__</span></div></div></footer>'
        '<script>document.getElementById("quick-exit").addEventListener("click", function () { window.location.replace("https://weather.com/"); });</script>')
DANGER = " If you are in danger now, call 911."


def frame(page):
    """Give a story or lesson page the site's own frame: its masthead (logo and name, which go to the
    first page), its footer (the safety lines and Quick exit, worded as on the site) and the site's name
    after the page's name in the browser tab. The page's own footer note is kept under the safety lines.
    Every builder here calls this just before writing, so the four pages cannot drift apart."""
    import base64
    logo = "data:image/png;base64," + base64.b64encode(open(os.path.join(ROOT, "src", "logo.png"), "rb").read()).decode("ascii")
    a, b = page.find('<header class="bar">'), page.find("</header>")
    if a < 0 or b < a or page.count('<header class="bar">') != 1:
        sys.exit("build refused: the page's masthead was not found once")
    page = page[:a] + MASTHEAD.replace("__LOGOSRC__", logo) + page[b + len("</header>"):]
    a, b = page.find("<footer>"), page.find("</footer>")
    if a < 0 or b < a or page.count("<footer>") != 1:
        sys.exit("build refused: the page's footer was not found once")
    note = re.sub(r"<[^>]+>", "", page[a:b]).strip()
    if not note.endswith(DANGER.strip()):
        sys.exit("build refused: the footer note no longer ends with the 911 line the site's footer replaces")
    note = note[:-len(DANGER.strip())].strip()
    page = page[:a] + FOOT.replace("__NOTE__", note) + page[b + len("</footer>"):]
    a, b = page.find("<title>"), page.find("</title>")
    if a < 0 or b < a:
        sys.exit("build refused: the page has no title")
    if SITE_NAME not in page[a:b]:
        page = page[:b] + " | " + SITE_NAME + page[b:]
    return page


def main():
    c = context()
    story, helpd, debate, claims, found, fill, used = c["story"], c["helpd"], c["debate"], c["claims"], c["found"], c["fill"], c["used"]
    kinds, kind_name, line, kind_cards, terms_demo, rewrite_demo = c["kinds"], c["kind_name"], c["line"], c["kind_cards"], c["terms_demo"], c["rewrite_demo"]

    def three_demo():
        return '<div class="demo"><h3>Three questions in one</h3><ul class="three">%s</ul></div>' % "".join(
            "<li><b>%s</b><span>%s</span></li>" % (esc(x["q"]), esc(x["a"])) for x in story["three"])

    demos = {"terms": terms_demo, "rewrite": rewrite_demo, "three": three_demo}

    # ---- the five questions ----
    scenes = []
    for n, sc in enumerate(story["scenes"]):
        answers = []
        for a in sc["askers"]:
            k = kinds[a["who"]]
            src = ('<a class="more" href="%s" target="_blank" rel="noopener">Source: %s</a>' % (esc(k["src"][0][1]), esc(k["src"][0][0]))) if k["src"] else ""
            answers.append('<li class="ans%s"><div class="ans-h"><b>%s</b><span class="v %s">%s</span></div><p>%s</p>%s</li>'
                           % (" site" if a["verdict"] == "site" else "", esc(k["name"]), a["verdict"], VERDICT[a["verdict"]], fill(a["says"]), src))
        scenes.append(
            '<section class="scene" id="q%d" data-lights="%s"><div class="wrap"><div class="ask"><p class="n">Question %d of %d</p><h2>%s</h2>'
            '<p class="moment">%s</p><span class="tag">%s</span><p class="point">%s</p></div>'
            '<div>%s<h3 class="eyebrow">Who she could ask</h3><ul class="answers">%s</ul></div></div></section>'
            % (n + 1, sc["kind"], n + 1, len(story["scenes"]), esc(sc["q"]), esc(sc["moment"]), esc(kind_name[sc["kind"]]), esc(sc["point"]),
               demos[sc["demo"]]() if sc.get("demo") else "", "".join(answers)))

    # ---- at a glance ----
    mx = story["matrix"]
    rows = ""
    for r in mx["rows"]:
        cells = ""
        for c, v in enumerate(r[1:]):
            if c == len(r) - 2 and v == "maynot":
                v = "doesnot"
            cells += '<td><span class="v %s">%s</span></td>' % (v, VERDICT[v] if v != "may" else "May")
        rows += '<tr><th scope="row">%s%s%s</th>%s</tr>' % (LQ, esc(r[0]), RQ, cells)
    matrix = ('<div class="tbl" tabindex="0" role="region" aria-label="Who may answer which question, scrolls sideways on a small screen"><table><thead><tr><th scope="col">Her question</th>%s</tr></thead><tbody>%s</tbody></table></div>'
              % ("".join('<th scope="col">%s</th>' % esc(c) for c in mx["cols"]), rows))

    # ---- where AI tools stand ----
    FORCE = {"rule": "Rule in force", "policy": "Policy in force", "proposed": "Proposed", "lawsuit": "Lawsuit, undecided", "view": "A view, no legal force"}
    by_kind = "".join(
        '<li class="kind"><h3>%s</h3><span class="v %s">%s</span><p>%s</p></li>' % (esc(kind_name[b["kind"]]), b["v"], esc(b["stance"]), fill(b["text"]))
        for b in debate["byKind"])
    if [b["kind"] for b in debate["byKind"]] != [k["id"] for k in story["kinds"]]:
        sys.exit("build refused: the debate section does not cover the four kinds in order")
    sides = ""
    for s in debate["sides"]:
        voices = ""
        for v in s["voices"]:
            more = ' · <a href="%s" target="_blank" rel="noopener">second source</a>' % esc(v["url2"]) if v.get("url2") else ""
            voices += ('<li class="voice"><b>%s</b><span class="vw">%s · %s</span><p>%s</p><span class="vf"><span class="force %s">%s</span> <a href="%s" target="_blank" rel="noopener">Source</a>%s</span></li>'
                       % (esc(v["who"]), esc(v["what"]), esc(v["when"]), fill(v["says"]), v["force"], FORCE[v["force"]], esc(v["url"]), more))
        sides += '<div class="side"><h3>%s</h3><p class="why">%s</p><ul>%s</ul></div>' % (esc(s["h"]), esc(s["why"]), voices)
    tiles = ""
    for e in debate["evidence"]:
        for cid in e["ids"]:
            st_ = found.get(cid)
            if not st_ or not st_["ok"]:
                sys.exit("build refused: the figure '%s' was not found on its source" % cid)
            used.add(cid)
        tiles += '<li class="tile"><b>%s</b><p>%s</p><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (esc(e["n"]), esc(e["t"]), esc(e["url"]), esc(e["src"]))
    n_voices = sum(len(s["voices"]) for s in debate["sides"])
    ai = ('<section id="ai" data-lights=""><div class="wrap"><h2>%s</h2><p class="sub">%s</p><p class="sub">%s</p>'
          '<ul class="kinds bykind">%s</ul>'
          '<h3 class="h3">The argument over advice: %s positions, %d voices</h3><div class="sides">%s</div><p class="note">%s</p>'
          '<h3 class="h3">%s</h3><ul class="tiles">%s</ul>'
          '<h3 class="h3">%s</h3><ul class="plain">%s</ul><p class="note">%s</p></div></section>'
          % (esc(debate["h"]), esc(debate["lead"]), fill(debate["example"]), by_kind, WORDS[len(debate["sides"])], n_voices, sides, fill(debate["shared"]),
             esc(debate["evidenceH"]), tiles, esc(debate["indianaH"]), "".join("<li>%s</li>" % fill(x) for x in debate["indiana"]), esc(debate["notFound"])))

    # ---- every place to turn ----
    groups, total = "", len(helpd["kinds"])
    for fid, fname in helpd["families"]:
        members = [k for k in helpd["kinds"] if k["family"] == fid]
        if not members:
            sys.exit("build refused: no kind of help in the family " + fid)
        cards = ""
        for k in members:
            srcs = "".join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(u), esc(l)) for l, u in k["src"])
            if k["level"] == "unread":
                body = "<p>%s</p>" % esc(k["may"])
            else:
                body = ('<p>%s</p><dl><dt>Cost</dt><dd>%s</dd><dt>Private</dt><dd>%s</dd><dt>When</dt><dd>%s</dd></dl>'
                        '<div class="pm"><i class="p" aria-hidden="true">+</i><span><span class="sr">Good for: </span>%s</span><i class="m" aria-hidden="true">−</i><span><span class="sr">Watch for: </span>%s</span></div>'
                        % (esc(k["may"]), esc(k["cost"]), esc(k["private"]), esc(k["hours"]), esc(k["good"]), esc(k["watch"])))
            cards += ('<li class="card%s%s"><span class="lv %s">%s</span><h4>%s</h4><p class="runs">%s</p>%s%s</li>'
                      % (" mine" if k["id"] == "thissite" else "", " unread" if k["level"] == "unread" else "", k["level"], LEVEL[k["level"]],
                         esc(k["name"]), esc(k["runs"]), body, '<div class="srcs">%s</div>' % srcs if srcs else ""))
        groups += '<div data-family="%s"><h3 class="fam">%s<small>%d</small></h3><ul class="cards">%s</ul></div>' % (fid, esc(fname), len(members), cards)
    filters = '<button type="button" data-fam="all" aria-pressed="true">All</button>' + "".join(
        '<button type="button" data-fam="%s" aria-pressed="false">%s</button>' % (fid, esc(fname)) for fid, fname in helpd["families"])
    n_else = len([k for k in helpd["kinds"] if k["family"] == "elsewhere"])
    n_unread = len([k for k in helpd["kinds"] if k["level"] == "unread"])
    how = ("A search on 25 November 2026 looked for every kind of help a person filing alone might turn to, people and technology, free and paid, official and not. "
           "It found %d kinds. This site's own guide is added, which makes %d. %s of them exist in other states and not in Indiana. "
           "For %s we could not read the source, or found nothing to read, and the card says so in place of guessing."
           % (total - 1, total, WORDS[n_else].capitalize(), WORDS[n_unread]))

    # ---- where this site stands, and the sources ----
    st = story["stand"]
    stand = "".join("<p>%s</p>" % fill(p) for p in st["p"])
    unknown = "".join("<li>%s</li>" % esc(u) for u in st["unknown"])
    advice = "".join('<li><a href="%s" target="_blank" rel="noopener">%s</a>. %s</li>' % (esc(u), esc(n), esc(t)) for n, t, u in st["advice"])
    seen, src_items = set(), ""
    labels = {u: l for k in helpd["kinds"] for l, u in k["src"]}
    for s in debate["sides"]:
        for v in s["voices"]:
            labels.setdefault(v["url"], "%s, %s" % (v["who"], v["when"]))
    for e in debate["evidence"]:
        labels.setdefault(e["url"], e["src"].rstrip("."))
    host = lambda u: re.sub(r"^https?://(www\.)?([^/]+).*$", r"\2", u)  # a source with no name of its own is listed by its site
    for c in claims:
        if c["id"] in used and c["url"] not in seen:
            seen.add(c["url"])
            src_items += '<li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (esc(c["url"]), esc(labels.get(c["url"], host(c["url"]))))
    for u, l in labels.items():
        if u not in seen:
            seen.add(u)
            src_items += '<li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (esc(u), esc(l))
    checked = max(found[k]["checked"] for k in used)
    d = datetime.date.fromisoformat(checked)
    checked_words = "%d %s %d" % (d.day, d.strftime("%B"), d.year)

    page = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Who can tell you what</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700;800&family=Source+Serif+4:opsz,wght@8..60,600&display=swap" rel="stylesheet">
<style>__CSS__ .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}</style>
</head>
<body>
<a class="skip" href="#main">Skip to the page</a>
<header class="bar"><div class="wrap"><a class="home" href="index.html" aria-label="Protection order e-filing: go to the first page"><b>Protection order e-filing</b></a><span>A class demonstration. Not a court service.</span></div></header>
<nav class="line" aria-label="The four kinds of help"><ol>__LINE__<li class="ends" aria-hidden="true"><span>About the law in general</span><span>About you</span></li></ol></nav>
<main id="main">
<div class="hero"><div class="wrap">
  <p class="eyebrow">Legal information and legal advice</p>
  <h1 class="serif">__TITLE__</h1>
  <p class="lead">__LEAD__</p>
  <p class="sarah">__SARAH__</p>
  <a class="go" href="#kinds">Start with the four kinds of help</a>
  <a class="go alt" href="legal-help-storyboard.html">Or follow it as a story, one question at a time</a>
</div></div>
<section id="kinds"><div class="wrap">
  <h2>Four kinds of help</h2>
  <p class="sub">They run from help about the law in general to help about you. The further along, the fewer people may give it.</p>
  <div class="arrow" aria-hidden="true"><span>About the law in general</span><i></i><span>About you</span></div>
  <ul class="kinds">__KINDS__</ul>
  <p class="note">__KINDSNOTE__</p>
</div></section>
__SCENES__
<section id="glance"><div class="wrap">
  <h2>At a glance</h2>
  <p class="sub">Each row is one of her questions. Each column is somewhere she could take it.</p>
  __MATRIX__
  <p class="note">__MATRIXNOTE__</p>
</div></section>
__AI__
<section id="places"><div class="wrap">
  <h2>Every place to turn</h2>
  <p class="sub">__HOW__</p>
  <div class="filters" role="group" aria-label="Show one group">__FILTERS__</div>
  <p class="note" style="margin:0 0 8px">Showing <span id="shown">__TOTAL__</span> of __TOTAL__. Each card says the furthest kind of help its own rule or terms let it give, what it costs, whether it is private, and one thing to watch for.</p>
  __GROUPS__
</div></section>
<section id="stand" class="stand"><div class="wrap">
  <h2>__STANDH__</h2>
  __STAND__
  <div class="two" style="margin-top:32px">
    <div><h3>What we do not know</h3><ul>__UNKNOWN__</ul></div>
    <div><h3>Where to get advice about your own case</h3><ul>__ADVICE__</ul></div>
  </div>
</div></section>
<section id="sources"><div class="wrap">
  <h2>Sources</h2>
  <p class="sub">Every quotation on this page was matched against its source on __CHECKED__. Sentences from the court's forms are matched against saved copies of the forms each time the site is built.</p>
  <ol class="sources">__SOURCES__</ol>
</div></section>
</main>
<footer><div class="wrap">This page is a class demonstration. It gives legal information, not legal advice. If you are in danger now, call 911.</div></footer>
<script>__JS__</script>
</body>
</html>
"""
    rep = {
        "__CSS__": io.open(os.path.join(HERE, "page.css"), encoding="utf-8").read(),
        "__JS__": io.open(os.path.join(HERE, "page.js"), encoding="utf-8").read().replace("</script", "<\\/script"),
        "__LINE__": line, "__TITLE__": esc(story["title"]), "__LEAD__": esc(story["lead"]), "__SARAH__": esc(story["sarah"]),
        "__KINDS__": kind_cards, "__KINDSNOTE__": esc(story["kindsNote"]), "__SCENES__": "".join(scenes),
        "__MATRIX__": matrix, "__MATRIXNOTE__": esc(mx["note"]), "__HOW__": esc(how), "__FILTERS__": filters, "__TOTAL__": str(total),
        "__AI__": ai, "__GROUPS__": groups, "__STANDH__": esc(st["h"]), "__STAND__": stand, "__UNKNOWN__": unknown, "__ADVICE__": advice,
        "__CHECKED__": checked_words, "__SOURCES__": src_items,
    }
    for k, v in rep.items():
        page = page.replace(k, v)
    # What a reader sees: scripts, styles and tags (with their link addresses) taken out.
    text = re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", re.sub(r'<span class="q">.*?</span>', " @Q@ ", page)))
    banned = sorted(set(m.group(0).lower() for m in re.finditer(r"chat ?bot|virtual assistant|\bhelpers?\b", text, re.I)))
    if banned:
        sys.exit("build refused: the page says " + ", ".join(banned))
    if "—" in text or "–" in text:
        sys.exit("build refused: a long dash in our own text")
    left = sorted(set(re.findall(r"__[A-Z]{3,}__|\[\[[^\]]*\]\]|\{[A-Z]+\}|@@\d+@@", page)))
    if left:
        sys.exit("build refused: unfilled marks " + ", ".join(left))
    page = frame(page)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    print("wrote %s, %d bytes: %d questions, %d kinds of help, %d quotations matched on %s"
          % (os.path.basename(OUT), len(page), len(story["scenes"]), total, len(used), checked))


if __name__ == "__main__":
    main()
