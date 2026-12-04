"""Build the scrolling version (explainer/ai-tools-story.html).

usage: python -I explainer/build_scroll.py      (needs node, which draws the rooms and people)
A room fills the window and stays in place while short caption cards scroll over it. Each
step says which picture it shows (scene), which room is behind it (bg) and what the panel
over the room holds (layer): one of Sarah's thoughts, one defined term, the court's sentence,
one swap, a question and an answer, the line from information to advice, the two sides, the
timeline, or three things to remember. One thought per step: it starts with a person and a
word and reaches the long sentence only after that.

The moving picture is for a reader who can see it. Every step also carries, as text, what
its picture shows, so nothing is only in the animation.

The sentence, the definition and the swaps come from story.json and the court's text through
explainer/build.py's context(), so the same checks and refusals apply here. A step over the
word limit in scroll.json is refused, as is a step that names a room or a layer that does not
exist. The rooms and people are the journey map's character kit (people-kit.js).
"""
import datetime
import importlib.util
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# --live writes a second page whose rooms are drawn flat and moved live by live-rooms.js (the
# motion helpers in live-lib.js are from an MIT-licensed library; see vendor_live_lib.js).
LIVE = "--live" in sys.argv
OUT = os.path.join(HERE, "ai-tools-story-live.html" if LIVE else "ai-tools-story.html")
spec = importlib.util.spec_from_file_location("explainer_build", os.path.join(HERE, "build.py"))
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)
esc, LQ, RQ = ex.esc, ex.LQ, ex.RQ
LAYERS = ("think", "term", "sent", "swap", "ask", "line", "sides", "time", "rem")


def main():
    c = ex.context()
    story, court, used, found = c["story"], c["court"], c["used"], c["found"]
    S = json.load(io.open(os.path.join(HERE, "scroll.json"), encoding="utf-8"))
    T, R = story["terms"], story["rewrite"]

    # ---- the court's sentence, marked once for the defining and the rewriting pictures ----
    sent, put = esc(court[R["court"]]), {}
    order = sorted(range(len(R["changes"])), key=lambda n: -len(R["changes"][n]["from"]))
    for n in order:
        f = esc(R["changes"][n]["from"])
        if f not in sent:
            sys.exit("build refused: '%s' is not in the court's sentence" % R["changes"][n]["from"])
        sent = sent.replace(f, "@@c%d@@" % n, 1)
    for n, ch in enumerate(R["changes"]):
        to = "" if ch["to"].startswith("(") else '<ins>%s</ins>' % esc(ch["to"])
        put["@@c%d@@" % n] = '<span class="chg" style="--i:%d"><s>%s</s>%s</span>' % (n, esc(ch["from"]), to)
    for n, it in enumerate(T["list"]):
        if sent.count(esc(it["term"])) != 1:
            sys.exit("build refused: the term '%s' is not in the court's sentence exactly once" % it["term"])
        sent = sent.replace(esc(it["term"]), "@@t%d@@" % n)
        put["@@t%d@@" % n] = '<span class="term" style="--i:%d">%s</span>' % (n, esc(it["term"]))
    for k, v in put.items():
        sent = sent.replace(k, v)
    term = T["list"][S["term"]["index"]]
    if term["term"] not in S["thoughts"][0]:
        sys.exit("build refused: her first thought does not name the term the next step defines")
    swap = R["changes"][S["swap"]["change"]]
    adv = next(s for s in S["steps"] if s.get("bubble"))
    line_step = next(s for s in S["steps"] if s.get("line"))
    if [int(y) for y, _, _ in S["timeline"]] != sorted(int(y) for y, _, _ in S["timeline"]):
        sys.exit("build refused: the timeline is not in date order")

    # ---- the rooms and the people, drawn by the journey map's kit through node ----
    lawyer = {"hs": "short", "hair": "#3B2A20", "skin": "#C99470", "skinS": "#B07E5D", "top": "#000F5D", "top2": "#FFFFFF", "pants": "#1B2A7A", "glasses": True}
    critic = {"hs": "bun", "hair": "#2A2321", "skin": "#A26A48", "skinS": "#8B583A", "top": "#F6D98A", "top2": "#FFFFFF", "pants": "#000F5D"}
    people = {  # these stand inside the panel, beside their labels
        "clerk": ["clerk", {"pose": "give", "mood": 1, "holding": True}],
        "tool": ["sarah", {"pose": "hold", "mood": 0}],
        "lawyer": ["person", dict(lawyer, pose="point", mood=1)],
        "objector": ["person", dict(lawyer, pose="point", mood=-1)],
        "critic": ["person", dict(critic, pose="give", mood=0, flip=True)],
    }
    SX, FY = 300, 292  # Sarah stands in the middle of each room, so she is in view at any width
    home = [["room", ["C.sand2", "C.mint2"]], ["win", [56, 50, 110, 90, "C.mint2"]], ["lamp", [530, 100, True]], ["couch", [20, 176, 170]], ["plant", [470, 258, 1.0]]]
    night = [["room", ["#1B2A7A", "#000F5D"]], ["win", [56, 50, 110, 90, "#0B1445", True]], ["lamp", [530, 100, True, True]], ["couch", [20, 176, 170]]]
    rooms = {
        "home_worry": home + [["sarah", [{"x": SX, "y": FY, "pose": "read", "mood": -1}]]],
        "home_glad": home + [["sarah", [{"x": SX, "y": FY, "pose": "read", "mood": 1}]], ["bulb", [SX + 46, 70]]],
        "night_unsure": night + [["sarah", [{"x": SX, "y": FY, "pose": "hold", "mood": -1}]]],
        "night_upset": night + [["sarah", [{"x": SX, "y": FY, "pose": "hold", "mood": -2, "strain": 2}]]],
        "hall": [["room", ["C.mint", "C.sand2"]], ["sign", [210, 30, 180, "CLERK OF COURTS"]], ["counter", [0, 176, 190]], ["plant", [560, 258, 1.1]]],
        "office": [["room", ["C.sand2", "C.mint2"]], ["win", [245, 46, 110, 90, "C.mint2"]], ["table", [225, 200, 150, 292]], ["plant", [40, 258, 1.1]]],
        "court": [["room", ["C.mint", "C.sand2"]], ["judge", [{"x": SX, "y": 262, "mood": 0}]], ["bench", [210, 176, 180]]],
        "home_end": [["room", ["C.sand2", "C.sand"]], ["lamp", [70, 100, True]], ["win", [150, 50, 120, 96, "C.mint2"]], ["plant", [540, 258, 1.2]],
                     ["sarah", [{"x": SX, "y": FY, "pose": "read", "mood": 2, "lines": 4}]]],
    }
    drawn = subprocess.run(["node", os.path.join(HERE, "draw_people.js")], input=json.dumps({"people": people, "scenes": rooms}), capture_output=True, text=True, encoding="utf-8", cwd=HERE)
    if drawn.returncode != 0:
        sys.exit("build refused: the rooms and people could not be drawn: " + drawn.stderr.strip()[-200:])
    art = json.loads(drawn.stdout)
    fig = art["people"]
    # A figure is at least 1,500 characters of drawing; a room with no one in it is much less.
    if set(fig) != set(people) or set(art["scenes"]) != set(rooms) or any(len(v) < 1500 for v in fig.values()) or any(len(v) < 400 for v in art["scenes"].values()):
        sys.exit("build refused: a room or a figure is missing or empty")

    def who(key):
        return '<span class="who">%s</span>' % fig[key]

    # ---- the steps ----
    steps, counts, scenes_seen = "", [], []
    for n, st in enumerate(S["steps"]):
        if st["bg"] not in rooms or (st["layer"] and st["layer"] not in LAYERS):
            sys.exit("build refused: step %d names a room or a layer that does not exist (%s, %s)" % (n + 1, st["bg"], st["layer"]))
        if st["scene"] in scenes_seen:
            sys.exit("build refused: two steps show the scene '%s'" % st["scene"])
        scenes_seen.append(st["scene"])
        for cid in st.get("rests", []):
            if not found.get(cid) or not found[cid]["ok"]:
                sys.exit("build refused: step '%s' rests on '%s', which was not found on its source" % (st["h"], cid))
            used.add(cid)
        n_words = len(st["p"].split()) + len(st.get("watch", "").split())
        counts.append(n_words)
        if n_words > S["limit"]:
            sys.exit("build refused: step %d (%s) has %d words; the limit is %d" % (n + 1, st["h"], n_words, S["limit"]))
        body = ""
        if st.get("tag"):
            body += '<span class="v %s">%s</span>' % (st.get("v", "unknown"), esc(st["tag"]))
        body += "<h2>%s</h2><p>%s</p>" % (esc(st["h"]), esc(st["p"]))
        if st.get("tools"):
            body += '<p class="eg-h">Examples</p><ul class="chips">%s</ul>' % "".join("<li>%s</li>" % esc(t) for t in st["tools"])
        if st.get("watch"):
            body += '<p class="watch"><b>Watch for:</b> %s</p>' % esc(st["watch"])
        # What the picture shows at this step, as text, for a reader who does not see it.
        sc, said = st["scene"], ""
        if sc.startswith("think"):
            said = "<p>She thinks: %s%s%s</p>" % (LQ, esc(S["thoughts"][int(sc[-1]) - 1]), RQ)
        elif sc == "define":
            said = "<p>The court defines %s: %s%s%s (%s)</p>" % (esc(term["term"]), LQ, esc(court[term["key"]]), RQ, esc(S["term"]["from"]))
        elif sc == "sentence":
            said = "<p>The sentence: %s%s%s</p>" % (LQ, esc(court[R["court"]]), RQ)
        elif sc == "swap":
            said = "<p>%s%s%s became %s%s%s. %s %s</p>" % (LQ, esc(swap["from"]), RQ, LQ, esc(swap["to"]), RQ, esc(S["swap"]["ask"]), esc(S["swap"]["answer"]))
        elif sc == "rewrite":
            said = "<p>The rewritten sentence: %s%s%s</p><ul>%s</ul>" % (LQ, esc(R["simple"]), RQ, "".join(
                "<li>%s became %s. %s</li>" % (esc(ch["from"]), esc(ch["to"]), esc(ch["why"])) for ch in R["changes"]))
        elif sc == "advise":
            said = "<p>She asks: %s%s%s</p><p>%s %s%s%s</p>" % (LQ, esc(S["thoughts"][2]), RQ, esc(st["bubbleNote"]), LQ, esc(st["bubble"]), RQ)
        elif sc == "line":
            said = "<ul>%s</ul>" % "".join("<li>%s: %s</li>" % (esc(a), esc(b)) for a, b, _ in st["line"])
        elif sc in ("object", "reply"):
            side = S["sides"]["left" if sc == "object" else "right"]
            said = "<p>%s:</p><ul>%s</ul>" % (esc(side["h"]), "".join("<li>%s</li>" % esc(x) for x in side["cards"]))
        elif sc == "time":
            said = "<ul>%s</ul>" % "".join("<li>%s, %s a tool: %s</li>" % (esc(y), "for" if d == "for" else "against", esc(t)) for y, d, t in S["timeline"])
        elif sc == "rem":
            said = "<ol>%s</ol>" % "".join("<li>%s</li>" % esc(x) for x in S["remember"])
        steps += ('<section class="step" data-scene="%s" data-bg="%s" data-layer="%s"><div class="step-in">%s<div class="said">%s</div></div></section>'
                  % (sc, st["bg"], st["layer"], body, said))

    # ---- the picture: the rooms, then the panel and what it can hold ----
    dots = "".join('<li class="%s" style="--i:%d"><i></i><span><b>%s</b>%s</span></li>' % (d, n, esc(y), esc(t)) for n, (y, d, t) in enumerate(S["timeline"]))
    L, Rt = S["sides"]["left"], S["sides"]["right"]
    stage = "".join('<div class="bg" data-bg="%s">%s</div>' % (k, "" if LIVE else art["scenes"][k]) for k in rooms) + '<div class="panel">' + (
        '<div class="layer l-think">%s</div>' % "".join('<p class="thought" data-t="%d">%s%s%s</p>' % (i + 1, LQ, esc(t), RQ) for i, t in enumerate(S["thoughts"]))
        + '<div class="layer l-term"><p class="paper-h">The court\'s own definition</p><p class="bigterm">%s</p><p class="bigdef">%s%s%s</p><p class="from">%s</p></div>'
        % (esc(term["term"]), LQ, esc(court[term["key"]]), RQ, esc(S["term"]["from"]))
        + '<div class="layer l-sent"><p class="paper-h">From the court\'s instructions for the petition</p><p class="paper">%s%s%s</p>'
          '<p class="nocheck"><b>4</b> things changed. Who checked them? <b>Nobody.</b></p></div>' % (LQ, sent, RQ)
        + '<div class="layer l-swap"><p class="paper-h">One swap</p><p class="was">%s%s%s</p><p class="arrow" aria-hidden="true">↓</p><p class="now">%s%s%s</p>'
          '<p class="ask">%s</p><p class="answer">%s</p></div>' % (LQ, esc(swap["from"]), RQ, LQ, esc(swap["to"]), RQ, esc(S["swap"]["ask"]), esc(S["swap"]["answer"]))
        + '<div class="layer l-ask"><p class="mine">%s</p><div class="bubble"><span>%s</span><em>%s</em></div><div class="stamp">%s</div></div>'
        % (esc(S["thoughts"][2]), esc(adv["bubble"]), esc(adv["bubbleNote"]), esc(adv["stamp"]))
        + '<div class="layer l-line"><div class="cast3">%s%s%s</div><ol class="track">%s</ol></div>' % (who("clerk"), who("tool"), who("lawyer"), "".join(
            '<li class="%s"><b>%s</b><span>%s</span></li>' % (v, esc(a), esc(b)) for a, b, v in line_step["line"]))
        + '<div class="layer l-sides"><div class="col left">%s<h3>%s</h3>%s</div><div class="col right">%s<h3>%s</h3>%s</div></div>' % (
            who("objector"), esc(L["h"]), "".join('<p style="--i:%d">%s</p>' % (i, esc(x)) for i, x in enumerate(L["cards"])),
            who("critic"), esc(Rt["h"]), "".join('<p style="--i:%d">%s</p>' % (i, esc(x)) for i, x in enumerate(Rt["cards"])))
        + '<div class="layer l-time"><p class="key"><span class="for">For a tool</span><span class="against">Against a tool</span></p><ol class="tl">%s</ol></div>' % dots
        + '<div class="layer l-rem"><ol>%s</ol></div>' % "".join('<li style="--i:%d">%s</li>' % (i, esc(x)) for i, x in enumerate(S["remember"]))) + "</div>"
    # Which room and which layer show is one rule each, written here so a new room or layer cannot be left out of the stylesheet.
    show = "".join('.stage[data-bg="%s"] .bg[data-bg="%s"]{opacity:1}' % (k, k) for k in rooms)
    show += "".join('.stage[data-layer="%s"] .l-%s{opacity:1;visibility:visible;transition:opacity .45s ease,visibility 0s}' % (k, k) for k in LAYERS)

    more = "".join('<a class="next-card" href="%s"><b>%s</b><span>%s</span></a>' % (esc(u), esc(t), esc(d)) for u, t, d in S["more"])
    d = datetime.date.fromisoformat(max(found[k]["checked"] for k in used))
    first = S["steps"][0]
    page = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700;800&family=Source+Serif+4:opsz,wght@8..60,600&display=swap" rel="stylesheet">
<style>__CSS__ __SHOW__ .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}</style>
</head>
<body class="scrolly">
<a class="skip" href="#main">Skip to the story</a>
<header class="bar"><div class="wrap"><b>Protection order e-filing</b><span>A class demonstration. Not a court service.</span></div></header>
<main id="main">
<div class="hero"><div class="wrap">
  <p class="eyebrow">AI tools and legal text</p>
  <h1 class="serif">__TITLE__</h1>
  <p class="lead">__LEAD__</p>
  <p class="note">__NOTE__</p>
  <p class="scroll-cue" aria-hidden="true">Scroll <span>↓</span></p>
</div></div>
<div class="scrolly-grid">
  <div class="stage-col"><div class="stage" data-scene="__S0__" data-bg="__B0__" data-layer="__L0__" aria-hidden="true">__STAGE__<span class="count"><b data-count>1</b> of __N__</span></div></div>
  <div class="steps-col">__STEPS__</div>
</div>
<section class="after"><div class="wrap">
  <h2>Where to go next</h2>
  <p class="sub">For advice about your own case, a lawyer can do what a tool cannot.</p>
  <div class="next-cards">__MORE__</div>
</div></section>
</main>
<footer><div class="wrap">This page is a class demonstration. It gives legal information, not legal advice. Its sources were checked on __CHECKED__ and are listed on the full page. If you are in danger now, call 911.</div></footer>
<script>__JS__</script><!--live-rooms-->
</body>
</html>
"""
    css = "\n".join(io.open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("page.css", "learn.css", "scroll.css", "people.css"))
    rep = {"__CSS__": css, "__SHOW__": show, "__JS__": io.open(os.path.join(HERE, "scroll.js"), encoding="utf-8").read().replace("</script", "<\\/script"),
           "__TITLE__": esc(S["title"]), "__LEAD__": esc(S["lead"]), "__NOTE__": esc(S["note"]), "__STEPS__": steps, "__STAGE__": stage,
           "__S0__": first["scene"], "__B0__": first["bg"], "__L0__": first["layer"],
           "__N__": str(len(S["steps"])), "__MORE__": more, "__CHECKED__": "%d %s %d" % (d.day, d.strftime("%B"), d.year)}
    for k, v in rep.items():
        page = page.replace(k, v)
    text = re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", page))
    banned = sorted(set(m.group(0).lower() for m in re.finditer(r"chat ?bot|virtual assistant|\bhelpers?\b", text, re.I)))
    if banned:
        sys.exit("build refused: the page says " + ", ".join(banned))
    ours = text.replace(court[R["court"]], "").replace(court[term["key"]], "")
    if "—" in ours or "–" in ours:
        sys.exit("build refused: a long dash in our own text")
    left = sorted(set(re.findall(r"__[A-Z0-9]{2,}__|\[\[[^\]]*\]\]|\{[A-Z]+\}|@@\w+@@", page)))
    if left:
        sys.exit("build refused: unfilled marks " + ", ".join(left))
    live = ""
    if LIVE:  # added after the checks above, which read the page's words and would trip on script text
        code = "\n".join(io.open(os.path.join(HERE, name), encoding="utf-8").read() for name in ("live-lib.js", "live-rooms.js"))
        missing = [k for k in rooms if ("\n  %s: " % k) not in code]
        if missing or "</script" in code:
            sys.exit("build refused: live-rooms.js has no room for %s, or would close its own script tag" % ", ".join(missing))
        live = '<script type="module">\n%s\n</script>' % code
    page = page.replace("<!--live-rooms-->", live)
    if LIVE:  # on this page the captions stay in place and fade (scroll.css, "captions that stay in one place")
        if page.count('<body class="scrolly">') != 1:
            sys.exit("build refused: the body tag was not found to mark the live page")
        page = page.replace('<body class="scrolly">', '<body class="scrolly fade">')
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    print("wrote %s, %d bytes: %d steps, %d rooms, words per step %s (limit %d)" % (os.path.basename(OUT), len(page), len(S["steps"]), len(rooms), counts, S["limit"]))


if __name__ == "__main__":
    main()
