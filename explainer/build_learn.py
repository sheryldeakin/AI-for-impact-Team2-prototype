"""Build the lesson (explainer/legal-help-lesson.html): teaching material, one idea per part.

usage: python -I explainer/build_learn.py
Each part has the same five pieces in the same order: the idea in one sentence, a short
explanation, one example, one thing to try, one line to remember. The build refuses a part whose
own text (idea, explanation and example, quotations not counted) runs past WORDS_MAX words, so
the lesson cannot grow back into a reference page; the reference is who-can-tell-you-what.html.

Everything quoted comes through explainer/build.py's context(), so the same checked quotations
and court sentences, and the same refusals, apply here.
"""
import datetime
import importlib.util
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "legal-help-lesson.html")
WORDS_MAX = 110
# Facts stated in our own words, by part heading, and the checked claim each one rests on.
RESTS_ON = {
    "Who is a non-lawyer?": ["who-nonlawyers", "intermediaries", "process", "terminology", "completeness"],
    "Why non-lawyers are careful": ["misdemeanor"],
    "AI tools: no rules yet": ["courtroom5", "alaska", "tr11-date"],
    "Where AI goes right, and where it goes wrong": ["vals-split", "vals-top", "fourteen", "heppner"],
}
spec = importlib.util.spec_from_file_location("explainer_build", os.path.join(HERE, "build.py"))
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)
esc, LQ, RQ, VERDICT = ex.esc, ex.LQ, ex.RQ, ex.VERDICT


def main():
    c = ex.context()
    story, fill, used, found = c["story"], c["fill"], c["used"], c["found"]
    # No argument builds the first lesson (learn.json). "ai" builds the second (learn-ai.json).
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    L = json.load(io.open(os.path.join(HERE, "learn-%s.json" % which if which else "learn.json"), encoding="utf-8"))
    out, limit = os.path.join(HERE, L.get("out", os.path.basename(OUT))), L.get("limit", WORDS_MAX)
    screens, counts = [], []

    def words(*texts):
        return sum(len(re.sub(r"\[\[[^\]]+\]\]", " ", t).split()) for t in texts)

    def screen(eyebrow, h, body, cls=""):
        screens.append('<section class="screen%s" data-kind="" aria-labelledby="h%d"><div class="wrap narrow"><p class="eyebrow">%s</p><h1 id="h%d" tabindex="-1">%s</h1>%s</div></section>'
                       % ((" " + cls) if cls else "", len(screens), esc(eyebrow), len(screens), h, body))

    def qlist(s, quiz=False):
        valid = [v for v, _ in s["choices"]]
        items = ""
        for it in s["items"]:
            if it["a"] not in valid:
                sys.exit("build refused: the answer to '%s' is not among its choices" % it["t"])
            opts = "".join('<button type="button" data-opt="%s"%s>%s</button>' % (v, ' data-right="1"' if v == it["a"] else "", esc(l)) for v, l in s["choices"])
            items += '<li data-q><b>%s%s%s</b><div class="opts" role="group" aria-label="Choose one">%s</div><p class="fb">%s</p></li>' % (LQ, esc(it["t"]), RQ, opts, fill(it["why"]))
        return '<ul class="qs"%s>%s</ul>' % (" data-quiz" if quiz else "", items)

    # ---- cover ----
    screen("A short lesson", '<span class="serif cover">%s</span>' % esc(L["title"]),
           '<p class="lead">%s</p><div class="will"><h3>You will learn</h3><ul>%s</ul></div><p class="note">%s %s</p>'
           % (esc(L["lead"]), "".join("<li>%s</li>" % esc(x) for x in L["learn"]), esc(L["time"]), esc(L["eg"])), "start")

    # ---- the parts ----
    total = len(L["parts"])
    for n, p in enumerate(L["parts"]):
        own = [p["idea"], p.get("eg", "")] + p.get("body", [])
        body = '<p class="idea">%s</p>' % esc(p["idea"])
        for cid in RESTS_ON.get(p["h"], []) + p.get("rests", []):
            if not found.get(cid) or not found[cid]["ok"]:
                sys.exit("build refused: part '%s' rests on '%s', which was not found on its source" % (p["h"], cid))
            used.add(cid)
        if p.get("chips"):
            own += p["chips"]
            body += '<ul class="chips">%s</ul>' % "".join("<li>%s</li>" % esc(x) for x in p["chips"])
        if p.get("cards"):
            cards = ""
            for cd in p["cards"]:
                own += [cd["p"], cd["who"], cd.get("label", "")]
                said = '<p class="said">%s %s</p>' % (esc(cd["label"]), fill("[[%s]]" % cd["q"])) if cd.get("q") else ""
                cards += ('<div class="half %s"><h3>%s</h3><p>%s</p>%s<p class="who">%s</p></div>'
                          % (cd["kind"], esc(cd["h"]), esc(cd["p"]), said, esc(cd["who"])))
            pair = '<div class="pair">%s</div>' % cards
            # Where a part lists things and then weighs them, the list comes first.
            if not p.get("rows"):
                body += pair
        for para in p.get("body", []):
            body += "<p>%s</p>" % fill(para)
        if p.get("ladder"):
            rungs = ""
            for r in p["ladder"]:
                own += [r["who"], r["gives"], r["note"]]
                rungs += '<li><b>%s</b><span class="v %s">%s</span><p>%s</p></li>' % (esc(r["who"]), r["v"], esc(r["gives"]), esc(r["note"]))
            body += '<ol class="ladder">%s</ol>' % rungs
        if p.get("rows"):
            for a, b in p["rows"]:
                own += [a, b]
            body += '<ul class="does">%s</ul>' % "".join("<li><b>%s</b> %s</li>" % (esc(a), fill(b)) for a, b in p["rows"])
            if p.get("cards"):
                body += pair
        if p.get("eg"):
            body += '<p class="eg"><span>For example</span>%s</p>' % fill(p["eg"])
        n_words = words(*own)
        counts.append(n_words)
        if n_words > limit:
            sys.exit("build refused: part %d (%s) has %d words of its own before the thing to try; the limit is %d" % (n + 1, p["h"], n_words, limit))
        if p.get("pick"):
            k = p["pick"]
            if len([o for o in k["options"] if o["right"]]) != 1:
                sys.exit("build refused: a pick needs exactly one right option")
            body += '<div class="try" data-pick><h3>Try it</h3><p>%s</p><div class="opts">%s</div>%s</div>' % (
                esc(k["q"]),
                "".join('<button type="button" data-pickopt="%d"%s>%s</button>' % (i, ' data-right="1"' if o["right"] else "", esc(o["t"])) for i, o in enumerate(k["options"])),
                "".join('<p class="fb" data-fb="%d">%s</p>' % (i, fill(o["why"])) for i, o in enumerate(k["options"])))
        if p.get("sort"):
            body += '<div class="try"><h3>Try it</h3><p>%s</p>%s</div>' % (esc(p["sort"]["q"]), qlist(p["sort"]))
        if p.get("quiz"):
            done = esc(p["quiz"]["done"]).replace("{T}", str(len(p["quiz"]["items"]))).replace("{N}", '<span data-score>0</span>')
            body += '%s<p class="done" data-done hidden>%s</p>' % (qlist(p["quiz"], True), done)
        body += '<p class="remember"><span>Remember</span>%s</p>' % esc(p["remember"])
        screen("Part %d of %d" % (n + 1, total), esc(p["h"]), body, "part")
    tries = [bool(p.get("pick") or p.get("sort") or p.get("quiz")) for p in L["parts"]]

    # ---- where to go next ----
    e = L["end"]
    advice = "".join('<li><a href="%s" target="_blank" rel="noopener">%s</a>. %s</li>' % (esc(u), esc(nm), esc(t)) for nm, t, u in story["stand"]["advice"])
    more = "".join('<a class="next-card" href="%s"><b>%s</b><span>%s</span></a>' % (esc(u), esc(t), esc(d)) for u, t, d in e["more"])
    screen("The end of the lesson", esc(e["h"]),
           '<p class="lead">%s</p><ul class="plain">%s</ul><div class="next-cards">%s</div><p class="ends"><button type="button" class="go ghost" data-restart>%s</button></p>'
           % (esc(e["lead"]), advice, more, esc(e["again"])), "end")

    d = datetime.date.fromisoformat(max(found[k]["checked"] for k in used))
    page = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700;800&family=Source+Serif+4:opsz,wght@8..60,600&display=swap" rel="stylesheet">
<style>__CSS__ .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}</style>
</head>
<body class="walk lesson">
<a class="skip" href="#main">Skip to the lesson</a>
<header class="bar"><div class="wrap"><a class="home" href="index.html" aria-label="Protection order e-filing: go to the first page"><b>Protection order e-filing</b></a><span>A class demonstration. Not a court service.</span></div></header>
<main id="main">
__SCREENS__
</main>
<nav class="steps" aria-label="Parts of the lesson"><div class="wrap narrow">
  <button type="button" class="go ghost" data-back>Back</button>
  <span class="where" aria-live="polite"><span data-where>Step 1 of __COUNT__</span><span class="track" aria-hidden="true"><i data-fill></i></span></span>
  <button type="button" class="go" data-next>Next</button>
</div></nav>
<footer><div class="wrap narrow">This page is a class demonstration. It gives legal information, not legal advice. Quotations were matched against their sources on __CHECKED__. If you are in danger now, call 911.</div></footer>
<script>__JS__</script>
</body>
</html>
"""
    css = "\n".join(io.open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("page.css", "walk.css", "learn.css"))
    js = "\n".join(io.open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("page.js", "walk.js"))
    rep = {"__CSS__": css, "__JS__": js.replace("</script", "<\\/script"), "__TITLE__": esc(L["title"]), "__SCREENS__": "\n".join(screens), "__COUNT__": str(len(screens)),
           "__CHECKED__": "%d %s %d" % (d.day, d.strftime("%B"), d.year)}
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
    with io.open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    print("wrote %s, %d bytes: %d parts, words of our own per part %s (limit %d), a thing to try on %d of %d"
          % (os.path.basename(out), len(page), total, counts, limit, sum(tries), total))


if __name__ == "__main__":
    main()
