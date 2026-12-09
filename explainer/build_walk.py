"""Build "Walk with Sarah" (explainer/walk-with-sarah.html), the step-by-step version.

usage: python -I explainer/build_walk.py
One screen at a time: a moment (how she feels, what she thinks, what she expects), something to
try, who she could ask, what happens, and what that moment teaches about one kind of help. Then
a short check, why the site works the way it does, AI tools, and where to get advice.

Everything it says comes through explainer/build.py's context(): the same story, the same
answers, the same checked quotations and court sentences as the reference page, and the same
refusals. walk.json adds only the order, the prompts and the lessons.
"""
import importlib.util
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "walk-with-sarah.html")
spec = importlib.util.spec_from_file_location("explainer_build", os.path.join(HERE, "build.py"))
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)
esc, LQ, RQ, VERDICT, WORDS = ex.esc, ex.LQ, ex.RQ, ex.VERDICT, ex.WORDS


def main():
    c = ex.context()
    story, kinds, kind_name, fill, used, found, debate = c["story"], c["kinds"], c["kind_name"], c["fill"], c["used"], c["found"], c["debate"]
    walk = json.load(io.open(os.path.join(HERE, "walk.json"), encoding="utf-8"))
    demos = {"terms": c["terms_demo"], "rewrite": c["rewrite_demo"]}
    order = [k["id"] for k in story["kinds"]]
    screens = []

    def screen(kind, eyebrow, h, body, cls=""):
        screens.append('<section class="screen%s" data-kind="%s" aria-labelledby="h%d"><div class="wrap narrow"><p class="eyebrow">%s</p><h2 id="h%d" tabindex="-1">%s</h2>%s</div></section>'
                       % ((" " + cls) if cls else "", kind, len(screens), esc(eyebrow), len(screens), h, body))

    def choices(group, opts, answer):
        return '<div class="opts" role="group" aria-label="Choose one">%s</div>' % "".join(
            '<button type="button" data-opt="%s"%s>%s</button>' % (v, ' data-right="1"' if v == answer else "", esc(l)) for v, l in opts)

    def askers(sc):
        btns, panels = "", ""
        for n, a in enumerate(sc["askers"]):
            k = kinds[a["who"]]
            src = ('<a class="more" href="%s" target="_blank" rel="noopener">Source: %s</a>' % (esc(k["src"][0][1]), esc(k["src"][0][0]))) if k["src"] else ""
            btns += '<button type="button" data-ask="%d">%s</button>' % (n, esc(k["name"]))
            panels += ('<li class="ans%s" data-answer="%d"><div class="ans-h"><b>%s</b><span class="v %s">%s</span></div><p>%s</p>%s</li>'
                       % (" site" if a["verdict"] == "site" else "", n, esc(k["name"]), a["verdict"], VERDICT[a["verdict"]], fill(a["says"]), src))
        return ('<div class="asking" data-asking><div class="opts who" role="group" aria-label="Who she could ask">%s</div>'
                '<p class="count" aria-live="polite"><span data-opened>0</span> of %d opened</p><ul class="answers" aria-live="polite">%s</ul></div>' % (btns, len(sc["askers"]), panels))

    # ---- start ----
    screen("", "Legal information and legal advice", '<span class="serif big">%s</span>' % esc(walk["title"]),
           '<p class="lead">%s</p><p class="sarah">%s</p><p class="note">%s %s</p>' % (esc(walk["lead"]), esc(walk["sarah"]), esc(walk["howto"]), esc(walk["ours"])), "start")

    # ---- the five moments, two screens each ----
    total = len(walk["moments"])
    if total != len(story["scenes"]):
        sys.exit("build refused: walk.json has %d moments and story.json has %d questions" % (total, len(story["scenes"])))
    for n, m in enumerate(walk["moments"]):
        sc = story["scenes"][m["scene"]]
        kind = m["lesson"]["kind"] if m.get("lesson") else sc["kind"]
        feel = ('<dl class="feel"><div><dt>How she feels</dt><dd>%s</dd></div><div><dt>What she expects</dt><dd>%s</dd></div></dl>' % (esc(m["feel"]), esc(m["expect"])))
        body = '<p class="stage">%s</p><p class="think">%s%s%s</p>%s' % (esc(m["stage"]), LQ, esc(m["thought"]), RQ, feel)
        tryit = ""
        if m.get("pick"):
            p = m["pick"]
            if len([o for o in p["options"] if o["right"]]) != 1:
                sys.exit("build refused: a pick needs exactly one right option")
            tryit += '<div class="try" data-pick><h3>Try it</h3><p>%s</p><div class="opts">%s</div>%s</div>' % (
                esc(p["q"]),
                "".join('<button type="button" data-pickopt="%d"%s>%s</button>' % (i, ' data-right="1"' if o["right"] else "", esc(o["t"])) for i, o in enumerate(p["options"])),
                "".join('<p class="fb" data-fb="%d">%s</p>' % (i, fill(o["why"])) for i, o in enumerate(p["options"])))
        if m.get("demo"):
            tryit += demos[m["demo"]]()
        if m.get("sort"):
            s = m["sort"]
            valid = [v for v, _ in s["choices"]]
            items = ""
            for it in s["items"]:
                if it["a"] not in valid:
                    sys.exit("build refused: a sort answer is not among its choices")
                items += '<li data-q><b>%s%s%s</b>%s<p class="fb">%s</p></li>' % (LQ, esc(it["t"]), RQ, choices("s", s["choices"], it["a"]), fill(it["why"]))
            tryit += '<div class="try"><h3>Try it</h3><p>%s</p><ul class="qs">%s</ul></div>' % (esc(s["q"]), items)
        # A moment with something to try gets a screen for that, then one for who she could ask.
        # A moment with nothing to try is one screen, so no screen is only a heading and two lines.
        if tryit:
            screen(kind, "Moment %d of %d" % (n + 1, total), "%s%s%s" % (LQ, esc(sc["q"]), RQ), body + tryit, "moment")

        after ='<div class="after-ask" data-after><div class="real"><span>What she expected</span><p>%s</p><span>What happens</span><p>%s</p></div>' % (esc(m["expect"]), esc(m["reality"]))
        if m.get("lesson"):
            L = m["lesson"]
            after += ('<div class="lesson" data-learn="%s"><p class="eyebrow">What this moment teaches</p><h3>%s</h3><p>%s</p><p class="so">%s</p></div>'
                      % (L["kind"], esc(L["h"]), fill(L["body"]), esc(L["so"])))
        else:
            after += '<div class="lesson"><p class="eyebrow">What this moment teaches</p><p>%s</p></div>' % esc(sc["point"])
        after += "</div>"
        screen(kind, ("Moment %d of %d · who she could ask" if tryit else "Moment %d of %d") % (n + 1, total), "%s%s%s" % (LQ, esc(sc["q"]), RQ),
               ("" if tryit else body) + '<p class="lead">%s</p>%s%s' % (esc(m["prompt"]), askers(sc), after), "who")

    # ---- check yourself ----
    q = walk["quiz"]
    valid = [v for v, _ in q["choices"]]
    items = ""
    for it in q["items"]:
        if it["a"] not in valid:
            sys.exit("build refused: a quiz answer is not among its choices")
        items += '<li data-q><b>%s%s%s</b>%s<p class="fb">%s</p></li>' % (LQ, esc(it["t"]), RQ, choices("q", q["choices"], it["a"]), fill(it["why"]))
    done = esc(q["done"]).replace("{T}", str(len(q["items"]))).replace("{N}", '<span data-score>0</span>')
    screen("", "Check yourself", esc(q["h"]), '<p class="lead">%s</p><ul class="qs" data-quiz>%s</ul><p class="done" data-done hidden>%s</p>' % (esc(q["lead"]), items, done), "quiz")

    # ---- why this site works the way it does ----
    s = walk["site"]
    if [r[0] for r in s["rows"]] != order:
        sys.exit("build refused: the site screen does not cover the four kinds in order")
    rows = "".join('<li><span class="tag">%s</span><p>%s</p></li>' % (esc(kind_name[k]), esc(t)) for k, t in s["rows"])
    screen("", "This site", esc(s["h"]), '<p class="lead">%s</p><ul class="rows">%s</ul><p class="point">%s</p>' % (esc(s["lead"]), rows, esc(s["cost"])))

    # ---- AI tools ----
    a = walk["ai"]
    sides = "".join("<li><b>%s.</b> %s</li>" % (esc(x["h"]), esc(x["why"])) for x in debate["sides"])
    screen("", "AI tools", esc(a["h"]),
           '<p class="lead">%s</p><ul class="plain">%s</ul><h3 class="h3">The %s positions on advice</h3><ul class="plain">%s</ul><p class="note">%s <a href="who-can-tell-you-what.html#ai">Where AI tools stand</a></p>'
           % (esc(a["lead"]), "".join("<li>%s</li>" % fill(p) for p in a["points"]), WORDS[len(debate["sides"])], sides, esc(a["more"])))

    # ---- where to get advice ----
    e = walk["end"]
    advice = "".join('<li><a href="%s" target="_blank" rel="noopener">%s</a>. %s</li>' % (esc(u), esc(nm), esc(t)) for nm, t, u in story["stand"]["advice"])
    screen("", "The end of the walk", esc(e["h"]),
           '<p class="lead">%s</p><ul class="plain">%s</ul><p class="ends"><button type="button" class="go ghost" data-restart>%s</button><a class="go" href="who-can-tell-you-what.html">%s</a></p>'
           % (esc(e["lead"]), advice, esc(e["again"]), esc(e["full"])), "end")

    meter = "".join('<li data-kind="%s"><span>%s</span><small>%s</small></li>' % (k["id"], esc(k["name"]), esc(k["who"])) for k in story["kinds"])
    checked = max(found[k]["checked"] for k in used)
    page = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Walk with Sarah</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700;800&family=Source+Serif+4:opsz,wght@8..60,600&display=swap" rel="stylesheet">
<style>__CSS__ .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}</style>
</head>
<body class="walk">
<a class="skip" href="#main">Skip to the page</a>
<header class="bar"><div class="wrap"><a class="home" href="index.html" aria-label="Protection order e-filing: go to the first page"><b>Protection order e-filing</b></a><span>A class demonstration. Not a court service.</span></div></header>
<div class="line meter" role="group" aria-label="The four kinds of help. The one this step is about is highlighted."><ol>__METER__<li class="ends" aria-hidden="true"><span>About the law in general</span><span>About you</span></li></ol></div>
<main id="main">
__SCREENS__
</main>
<nav class="steps" aria-label="Steps"><div class="wrap narrow">
  <button type="button" class="go ghost" data-back>Back</button>
  <span class="where" aria-live="polite"><span data-where>Step 1 of __COUNT__</span><span class="track" aria-hidden="true"><i data-fill></i></span></span>
  <button type="button" class="go" data-next>Next</button>
</div></nav>
<footer><div class="wrap narrow">This page is a class demonstration. It gives legal information, not legal advice. Quotations were matched against their sources on __CHECKED__. If you are in danger now, call 911.</div></footer>
<script>__JS__</script>
</body>
</html>
"""
    import datetime
    d = datetime.date.fromisoformat(checked)
    rep = {
        "__CSS__": io.open(os.path.join(HERE, "page.css"), encoding="utf-8").read() + "\n" + io.open(os.path.join(HERE, "walk.css"), encoding="utf-8").read(),
        "__JS__": (io.open(os.path.join(HERE, "page.js"), encoding="utf-8").read() + "\n" + io.open(os.path.join(HERE, "walk.js"), encoding="utf-8").read()).replace("</script", "<\\/script"),
        "__METER__": meter, "__SCREENS__": "\n".join(screens), "__COUNT__": str(len(screens)),
        "__CHECKED__": "%d %s %d" % (d.day, d.strftime("%B"), d.year),
    }
    for k, v in rep.items():
        page = page.replace(k, v)
    text = re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", re.sub(r'<span class="q">.*?</span>', " @Q@ ", page)))
    banned = sorted(set(m.group(0).lower() for m in re.finditer(r"chat ?bot|virtual assistant|\bhelpers?\b", text, re.I)))
    if banned:
        sys.exit("build refused: the page says " + ", ".join(banned))
    if "—" in text or "–" in text:
        sys.exit("build refused: a long dash in our own text")
    left = sorted(set(re.findall(r"__[A-Z]{3,}__|\[\[[^\]]*\]\]|\{[A-Z]+\}|@@\w+@@", page)))
    if left:
        sys.exit("build refused: unfilled marks " + ", ".join(left))
    page = ex.frame(page)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    print("wrote %s, %d bytes: %d screens, %d moments, %d things to try" % (os.path.basename(OUT), len(page), len(screens), total, page.count("data-pick>") + page.count("data-q>") + page.count("data-terms") + page.count("data-rewrite")))


if __name__ == "__main__":
    main()
