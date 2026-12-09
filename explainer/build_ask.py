"""Build the question story (explainer/legal-help-questions.html).

usage: python -I explainer/build_ask.py
Twelve plain questions about legal information and legal advice, each answer raising the next
(ask.json). A room fills the window; the question and its answer fade in at one fixed spot; a
panel over the room shows the example for that step: an official quotation, a short list, the
two ideas side by side, one topic asked two ways, one swap of words, the court's sentence, an
AI tool's answer, or three things to remember.

Every quotation comes through explainer/build.py's context(), so it has been matched on its
source by check_quotes.py within 30 days or the build refuses. The court's own sentences come
from the site's checked text. The build also refuses an answer over the word limit, a room that
live-rooms.js does not draw, a panel type that does not exist, the words the site does not use,
a long dash in our own text, and unfilled marks. Each step also carries, as text, what its panel
shows, so nothing is only in the picture.

The rooms are drawn and moved by live-rooms.js with the motion helpers in live-lib.js.
"""
import datetime
import importlib.util
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# --board writes the storyboard version: one long page read by scrolling down it, each question a
# section (board.html is its frame, board.css and board.js its layout and its three small scripts).
BOARD = "--board" in sys.argv
OUT = os.path.join(HERE, "legal-help-storyboard.html" if BOARD else "legal-help-questions.html")
spec = importlib.util.spec_from_file_location("explainer_build", os.path.join(HERE, "build.py"))
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)
esc, LQ, RQ = ex.esc, ex.LQ, ex.RQ
TYPES = ("quote", "list", "two", "pairs", "swap", "sent", "simpler", "reasons", "ladder", "debate", "lists", "fold", "bubble", "rem")


def board_page(A, items, more, rep):
    """The storyboard version: the same steps as sections down one page. Returns its frame and what
    fills it; main() then runs the same refusals on it as on the pinned version."""
    last = len(items)
    nav = "".join('<li><a href="#q%d" data-n="%d" aria-label="Part %d: %s">%d</a></li>' % (it["n"], it["n"], it["n"], esc(it["t"]), it["n"]) for it in items)
    secs = ""
    for it in items:
        who = '<p class="who">%s</p>' % esc(A["speakers"][it["by"]]) if it["by"] else ""
        frame = "phone" if it["type"] == "bubble" else "wood" if it["bg"].split("_")[0] in ("hall", "office", "court") else ""
        board = '<div class="sb-board l-%s %s">%s</div>' % (it["type"], frame, it["body"]) if it["type"] else ""
        nxt = '<a class="sb-next" href="#q%d">Next <span aria-hidden="true">↓</span></a>' % (it["n"] + 1) if it["n"] < last else ""
        # beside the number, a heading for what this part teaches; the question itself is the heading under it
        secs += ('<section class="sb" id="q%d" data-n="%d"><div class="sb-rail"><span class="sb-num" aria-hidden="true">%d</span><h2 class="sb-title">%s</h2></div>'
                 '<div class="sb-main%s"><div class="sb-scene" data-scenecard><div class="sb-talk">'
                 '<div class="say q %s"><p class="asks">%s</p><h3>%s</h3></div>'
                 '<div class="say a %s" data-who="%s">%s<p>%s</p></div></div>'
                 '<div class="sb-pic" data-bg="%s" data-view="100 60 400 250" aria-hidden="true"></div></div>%s</div>%s</section>'
                 % (it["n"], it["n"], it["n"], esc(it["t"]), "" if board else " solo", "think" if it["alone"] else "speak", esc(A["asks"]), esc(it["q"]),
                    "speak" if it["by"] else "tell", it["by"], who, it["answer"], it["bg"], board, nxt))
    read = lambda name: io.open(os.path.join(HERE, name), encoding="utf-8").read()
    script = read("board.js")
    if "</script" in script:
        sys.exit("build refused: board.js would close its own script tag")
    fill = {"__CSS__": " ".join(read(name) for name in ("page.css", "learn.css", "ask.css", "board.css")), "__BOARDJS__": script,
            "__TITLE__": rep["__TITLE__"], "__EYEBROW__": rep["__EYEBROW__"], "__BOARDLEAD__": esc(A["boardLead"]), "__NOTE__": rep["__NOTE__"],
            "__NAV__": nav, "__SECS__": secs, "__MORE__": more, "__CHECKED__": rep["__CHECKED__"]}
    return read("board.html"), fill


def main():
    c = ex.context()
    story, court, used, found, fill = c["story"], c["court"], c["used"], c["found"], c["fill"]
    needle = {cl["id"]: cl["needles"][0] for cl in c["claims"]}
    A = json.load(io.open(os.path.join(HERE, "ask.json"), encoding="utf-8"))
    code = "\n".join(io.open(os.path.join(HERE, name), encoding="utf-8").read() for name in ("live-lib.js", "live-rooms.js"))
    if "</script" in code:
        sys.exit("build refused: the room script would close its own tag")

    def quote(cid):
        """A checked quotation, in quotation marks, recorded as used."""
        st = found.get(cid)
        if cid not in needle or not st or not st["ok"]:
            sys.exit("build refused: the quotation '%s' was not found on its source" % cid)
        if (datetime.date.today() - datetime.date.fromisoformat(st["checked"])).days > 30:
            sys.exit("build refused: the quotation '%s' was last checked %s; run check_quotes.py" % (cid, st["checked"]))
        used.add(cid)
        return LQ + esc(needle[cid]) + RQ

    def plain(text):
        return re.sub(r"<[^>]+>", "", text)

    steps, layers, show, counts, rooms, items = "", "", "", [], [], []
    for n, st in enumerate(A["steps"]):
        scene, bg, pn = "a%d" % (n + 1), st["bg"], st.get("panel")
        if ("\n  %s: " % bg) not in code:
            sys.exit("build refused: step %d names the room '%s', which live-rooms.js does not draw" % (n + 1, bg))
        if bg not in rooms:
            rooms.append(bg)
        for cid in st.get("rests", []):
            if not found.get(cid) or not found[cid]["ok"]:
                sys.exit("build refused: step %d rests on '%s', which was not found on its source" % (n + 1, cid))
            used.add(cid)
        answer = fill(st["a"])
        words = len(plain(answer).split())
        counts.append(words)
        if words > A["limit"]:
            sys.exit("build refused: the answer to step %d (%s) has %d words; the limit is %d" % (n + 1, st["q"], words, A["limit"]))

        # ---- the panel for this step, and the same thing as text ----
        inner, said, extra, body = [], "", "", ""
        if pn:
            t = pn["type"]
            if t not in TYPES:
                sys.exit("build refused: step %d asks for a panel of type '%s'" % (n + 1, t))
            if t == "quote":
                more = fill(pn["plain"]) if pn.get("plain") else ""
                inner = ['<p class="paper-h">%s</p>' % esc(pn["lead"]), '<blockquote class="qa-quote">%s</blockquote>' % quote(pn["id"]), '<p class="qa-from">%s</p>' % esc(pn["from"])]
                if more:
                    inner.append('<p class="qa-plain">%s</p>' % more)
                said = "<p>%s %s (%s)</p>%s" % (esc(pn["lead"]), quote(pn["id"]), esc(pn["from"]), "<p>%s</p>" % more if more else "")
            elif t == "list":
                # an item is a name, or a name and one sentence on what that place can do
                pairs_ = [(x, "") if isinstance(x, str) else (x[0], x[1]) for x in pn["items"]]
                lis = "".join('<li class="rv%s" style="--i:%d"><b>%s</b>%s</li>' % (" two" if what else "", i + 1, esc(name), "<span>%s</span>" % esc(what) if what else "")
                              for i, (name, what) in enumerate(pairs_))
                inner = ['<p class="paper-h">%s</p>' % esc(pn["h"]), '<ul class="qa-list">%s</ul>' % lis]
                said = "<p>%s:</p><ul>%s</ul>" % (esc(pn["h"]), "".join("<li>%s%s</li>" % (esc(name), ": " + esc(what) if what else "") for name, what in pairs_))
            elif t == "two":
                # each card: the guide's own definition, then the same thing in plain words, then a test
                easy = lambda cd: '<p class="qa-easy">%s</p>' % esc(cd["plain"]) if cd.get("plain") else ""
                cards = "".join('<div class="qa-card %s rv" style="--i:%d"><span class="v %s">%s</span><p class="qa-def">%s</p>%s<p class="qa-test">%s</p></div>'
                                % (cd["v"], i, cd["v"], esc(cd["tag"]), quote(cd["id"]), easy(cd), esc(cd["test"])) for i, cd in enumerate(pn["cards"]))
                inner = ['<p class="paper-h">In the words of Indiana\'s guide</p>', '<div class="qa-two">%s</div>' % cards]
                said = "<ul>%s</ul>" % "".join("<li>%s: %s %s %s</li>" % (esc(cd["tag"]), quote(cd["id"]), esc(cd.get("plain", "")), esc(cd["test"])) for cd in pn["cards"])
            elif t == "pairs":
                cells = '<span class="v may rv" style="--i:0">%s</span><span class="v maynot rv" style="--i:0">%s</span>' % (esc(pn["heads"][0]), esc(pn["heads"][1]))
                for i, (a, b) in enumerate(pn["rows"]):
                    cells += '<p class="qa-ask may rv" style="--i:%d">%s</p><p class="qa-ask maynot rv" style="--i:%d">%s</p>' % (i * 2 + 1, esc(a), i * 2 + 2, esc(b))
                inner = ['<div class="qa-pairs">%s</div>' % cells]
                said = "<ul>%s</ul>" % "".join("<li>%s: %s%s%s %s: %s%s%s</li>" % (esc(pn["heads"][0]), LQ, esc(a), RQ, esc(pn["heads"][1]), LQ, esc(b), RQ) for a, b in pn["rows"])
            elif t == "swap":
                if "change" in pn:  # one of the swaps in story.json, which the other pages use too
                    ch = story["rewrite"]["changes"][pn["change"]]
                    was, now = ch["from"], ch["to"]
                    if was not in court[story["rewrite"]["court"]]:
                        sys.exit("build refused: '%s' is not in the court's sentence" % was)
                    src = esc(pn["from"])
                else:
                    was, now = pn["was"], pn["now"]
                    if now not in court[pn["court"]] or was.replace("the ", "") not in court[pn["court"]]:
                        sys.exit("build refused: the court's sentence '%s' does not hold both '%s' and '%s'" % (pn["court"], was, now))
                    src = "%s %s%s%s" % (esc(pn["from"]), LQ, esc(court[pn["court"]]), RQ)
                inner = ['<p class="paper-h">One swap</p>', '<p class="qa-was">%s%s%s</p>' % (LQ, esc(was), RQ), '<p class="qa-arrow" aria-hidden="true">↓</p>',
                         '<p class="qa-now">%s%s%s</p>' % (LQ, esc(now), RQ), '<p class="qa-q">%s</p>' % esc(pn["ask"]),
                         '<p class="qa-ans %s">%s</p>' % ("good" if pn["ok"] else "stop", esc(pn["answer"])), '<p class="qa-src">%s</p>' % src]
                said = "<p>%s%s%s became %s%s%s. %s %s</p><p>%s</p>" % (LQ, esc(was), RQ, LQ, esc(now), RQ, esc(pn["ask"]), esc(pn["answer"]), src)
            elif t == "sent":
                term = story["terms"]["list"][pn["term"]]
                text = court[story["terms"]["sentence"]]
                if text.count(term["term"]) != 1:
                    sys.exit("build refused: the term '%s' is not in the court's sentence exactly once" % term["term"])
                note = esc(pn["plain"].replace("{WORDS}", str(len(text.split()))))
                marked = esc(text).replace(esc(term["term"]), '<span class="qa-term">%s</span>' % esc(term["term"]))
                inner = ['<p class="paper-h">%s</p>' % esc(pn["h"]), '<p class="paper">%s%s%s</p>' % (LQ, marked, RQ),
                         '<p class="qa-defn">%s%s%s</p>' % (LQ, esc(court[term["key"]]), RQ), '<p class="qa-plain">%s</p>' % note]
                said = "<p>%s: %s%s%s</p><p>%s%s%s</p><p>%s</p>" % (esc(pn["h"]), LQ, esc(text), RQ, LQ, esc(court[term["key"]]), RQ, note)
            elif t == "simpler":
                # The start of the court's sentence beside a simpler version of ours, then what each swap changed.
                # Every phrase said to be the court's must be in the court's sentence, and every swap in ours.
                text = court[pn["court"]]
                head = text[:text.index(pn["upto"]) + len(pn["upto"])]
                theirs, mine, rows, told = esc(head), esc(pn["simple"]), "", ""
                # Each swap is named for the kind of change it is (an interpretation, a simplification that can mislead).
                for k, (frm, to, kind, v, note) in enumerate(pn["rows"]):
                    if head.count(frm) != 1 or pn["simple"].count(to) != 1:
                        sys.exit("build refused: step %d says '%s' became '%s', and one of them is not in its sentence exactly once" % (n + 1, frm, to))
                    theirs = theirs.replace(esc(frm), '<span class="qa-term">%s</span>' % esc(frm))
                    mine = mine.replace(esc(to), '<span class="qa-new">%s</span>' % esc(to))
                    rows += '<div class="qa-chg rv" style="--i:%d"><span class="v %s">%s</span><p>%s%s%s became %s%s%s. %s</p></div>' % (
                        4 + k, v, esc(kind), LQ, esc(frm), RQ, LQ, esc(to), RQ, esc(note))
                    told += "<li>%s: %s%s%s became %s%s%s. %s</li>" % (esc(kind), LQ, esc(frm), RQ, LQ, esc(to), RQ, esc(note))
                last = fill(pn["lawyers"])
                inner = ['<p class="paper-h">The court\'s words</p>', '<p class="qa-sent">%s%s …%s</p>' % (LQ, theirs, RQ),
                         '<p class="paper-h">%s</p>' % esc(pn["label"]), '<p class="qa-sent">%s%s%s</p>' % (LQ, mine, RQ),
                         '<div class="qa-chgs">%s</div>' % rows, '<p class="qa-plain rv" style="--i:%d">%s</p>' % (4 + len(pn["rows"]), last)]
                said = "<p>The court's words: %s%s …%s</p><p>%s: %s%s%s</p><ul>%s</ul><p>%s</p>" % (
                    LQ, esc(head), RQ, esc(pn["label"]), LQ, esc(pn["simple"]), RQ, told, last)
            elif t == "reasons":
                # Numbered reasons, each a few words in bold and a sentence with its source, then what follows from them.
                lis = told = ""
                for k, (head, why) in enumerate(pn["items"]):
                    why = fill(why)
                    lis += '<li class="rv" style="--i:%d"><b>%s</b><span>%s</span></li>' % (k + 1, esc(head), why)
                    told += "<li>%s. %s</li>" % (esc(head), why)
                so = fill(pn["so"])
                inner = ['<p class="paper-h">%s</p>' % esc(pn["h"]), '<ol class="qa-reasons">%s</ol>' % lis, '<p class="qa-plain rv" style="--i:%d">%s</p>' % (len(pn["items"]) + 1, so)]
                said = "<p>%s:</p><ol>%s</ol><p>%s</p>" % (esc(pn["h"]), told, so)
            elif t == "ladder":
                # Kinds of tool, from the most settled to the least, each with examples and a verdict.
                rungs = told = ""
                for k, r in enumerate(pn["rungs"]):
                    note = fill(r["note"]) if r.get("note") else ""
                    rungs += '<li class="rv" style="--i:%d"><span class="v %s">%s</span><b>%s</b><span class="qa-eg">%s</span>%s</li>' % (
                        k + 1, r["v"], esc(r["tag"]), esc(r["what"]), esc(r["eg"]), '<span class="qa-note">%s</span>' % note if note else "")
                    told += "<li>%s (%s): %s. %s</li>" % (esc(r["what"]), esc(r["tag"]), esc(r["eg"]), note)
                inner = ['<p class="paper-h">%s</p>' % esc(pn["h"]), '<ol class="qa-ladder">%s</ol>' % rungs]
                said = "<p>%s:</p><ol>%s</ol>" % (esc(pn["h"]), told)
            elif t == "debate":
                # The two sides of an argument in two columns, then what studies found.
                cols = told = ""
                for side in ("left", "right"):
                    cards = "".join('<p class="qa-pt rv" style="--i:%d">%s</p>' % (k * 2 + (side == "right") + 1, esc(x)) for k, x in enumerate(pn[side]["cards"]))
                    cols += '<div class="qa-side %s"><p class="qa-sh rv" style="--i:0">%s</p>%s</div>' % (side, esc(pn[side]["h"]), cards)
                    told += "<p>%s:</p><ul>%s</ul>" % (esc(pn[side]["h"]), "".join("<li>%s</li>" % esc(x) for x in pn[side]["cards"]))
                found_out = [fill(x) for x in pn.get("evidence", [])]
                base = 2 * max(len(pn["left"]["cards"]), len(pn["right"]["cards"])) + 1
                inner = ['<div class="qa-sides">%s</div>' % cols] + ['<p class="qa-evid rv" style="--i:%d">%s</p>' % (base + k, x) for k, x in enumerate(found_out)]
                said = told + "".join("<p>%s</p>" % x for x in found_out)
            elif t == "lists":
                # Two short lists side by side: what to ask one kind of place, and what to ask the other.
                cards = "".join('<div class="qa-card rv" style="--i:%d"><span class="v %s">%s</span><ul class="qa-items">%s</ul></div>' % (
                    k, cd["v"], esc(cd["tag"]), "".join("<li>%s</li>" % esc(x) for x in cd["items"])) for k, cd in enumerate(pn["cards"]))
                inner = ['<div class="qa-two qa-lists">%s</div>' % cards]
                said = "".join("<p>%s:</p><ul>%s</ul>" % (esc(cd["tag"]), "".join("<li>%s</li>" % esc(x) for x in cd["items"])) for cd in pn["cards"])
            elif t == "fold":
                # The start of the court's sentence, then the same words with a definition put into them.
                # Only the marked opening may differ: the rest of our sentence must be the court's, word for word.
                text = court[pn["court"]]
                head = text[:text.index(pn["upto"]) + len(pn["upto"])]
                if not head.startswith(pn["mark"]) or pn["now"] != pn["nowMark"] + head[len(pn["mark"]):]:
                    sys.exit("build refused: step %d's folded sentence differs from the court's beyond its marked opening" % (n + 1))
                rest = esc(head[len(pn["mark"]):])
                inner = ['<p class="paper-h">The court\'s sentence begins</p>',
                         '<p class="qa-sent">%s<span class="qa-term">%s</span>%s …%s</p>' % (LQ, esc(pn["mark"]), rest, RQ),
                         '<p class="paper-h">With the definition put in</p>',
                         '<p class="qa-sent">%s<span class="qa-new">%s</span>%s …%s</p>' % (LQ, esc(pn["nowMark"]), rest, RQ),
                         '<p class="qa-q">%s</p>' % esc(pn["ask"]), '<p class="qa-ans stop">%s</p>' % esc(pn["answer"]), '<p class="qa-src">%s</p>' % esc(pn["from"])]
                said = "<p>The court's sentence begins: %s%s …%s</p><p>With the definition put in: %s%s …%s</p><p>%s %s</p><p>%s</p>" % (
                    LQ, esc(head), RQ, LQ, esc(pn["now"]), RQ, esc(pn["ask"]), esc(pn["answer"]), esc(pn["from"]))
            elif t == "bubble":
                inner = ['<p class="qa-mine">%s</p>' % esc(pn["mine"]), '<div class="qa-bubble"><span>%s</span><em>%s</em></div>' % (esc(pn["bubble"]), esc(pn["note"])),
                         '<div class="qa-stamp">%s</div>' % esc(pn["stamp"])]
                said = "<p>She asks: %s%s%s</p><p>%s %s%s%s</p><p>%s</p>" % (LQ, esc(pn["mine"]), RQ, esc(pn["note"]), LQ, esc(pn["bubble"]), RQ, esc(pn["stamp"]))
                extra = '.stage[data-scene="%s"] .panel{border:10px solid #000F5D;border-radius:34px;background:var(--off)}' % scene
            elif t == "rem":
                inner = ['<ol class="qa-rem">%s</ol>' % "".join('<li class="rv" style="--i:%d">%s</li>' % (i, esc(x)) for i, x in enumerate(pn["items"]))]
                said = "<ol>%s</ol>" % "".join("<li>%s</li>" % esc(x) for x in pn["items"])
            # a panel may name the kind of thing it shows ("Same meaning", "A definition"), as step 8 names its two changes
            if pn.get("tag"):
                inner.insert(0, '<span class="v %s qa-kind">%s</span>' % (pn.get("v", "unknown"), esc(pn["tag"])))
                said = "<p>%s.</p>%s" % (esc(pn["tag"]), said)
            # every direct piece of the layer appears in turn, unless its own children already do
            body = ""
            for i, piece in enumerate(inner):
                if 'class="rv' in piece or ' rv"' in piece:
                    body += piece
                else:
                    body += re.sub(r'^<(\w+)( class="([^"]*)")?', lambda m: '<%s class="%s rv" style="--i:%d"' % (m.group(1), m.group(3) or "", i), piece, count=1)
            layers += '<div class="layer l-%s%s" data-for="%s">%s</div>' % (t, "q" if t == "swap" else "", scene, body)
            show += ('.stage[data-scene="%s"] .layer[data-for="%s"]{opacity:1;visibility:visible;transition:opacity .45s ease,visibility 0s}'
                     '.stage[data-scene="%s"] .layer[data-for="%s"] .rv{opacity:1}' % (scene, scene, scene, scene)) + extra
            if pn["type"] != "bubble" and bg.split("_")[0] in ("hall", "office", "court"):
                # in a public room the panel is a board on the wall, framed in wood, not a loose card
                show += '.stage[data-scene="%s"] .panel{border:10px solid #A88F66;border-radius:8px}' % scene
        # Who says what. Sarah thinks her question when she is alone and says it when someone is there.
        # An answer with "by" is that person's speech; without it, it is the page's own voice.
        by = st.get("by", "")
        if by and by not in A["speakers"]:
            sys.exit("build refused: step %d is answered by '%s', who is not in speakers" % (n + 1, by))
        if by and ("name: '%s'" % by) not in code:
            sys.exit("build refused: step %d is answered by '%s', and no room draws a person of that name" % (n + 1, by))
        alone = bg.split("_")[0] in ("home", "night")
        items.append({"n": n + 1, "bg": bg, "t": st["t"], "q": st["q"], "answer": answer, "by": by, "alone": alone, "type": pn["type"] if pn else "", "body": body})
        who = '<p class="who">%s</p>' % esc(A["speakers"][by]) if by else ""
        # data-title is what this part teaches; scroll.js shows it beside the count while the part is on
        steps += ('<section class="step" data-scene="%s" data-bg="%s" data-layer="%s" data-title="%s"><div class="step-in">'
                  '<div class="say q %s"><p class="asks">%s</p><h2>%s</h2></div><div class="say a %s" data-who="%s">%s<p>%s</p></div>'
                  '<div class="said">%s</div></div></section>'
                  % (scene, bg, "p" if pn else "", esc(st["t"]), "think" if alone else "speak", esc(A["asks"]), esc(st["q"]), "speak" if by else "tell", by, who, answer, said))

    stage = "".join('<div class="bg" data-bg="%s"></div>' % k for k in rooms) + '<div class="panel">%s</div>' % layers
    show += "".join('.stage[data-bg="%s"] .bg[data-bg="%s"]{opacity:1}' % (k, k) for k in rooms)
    more = "".join('<a class="next-card" href="%s"><b>%s</b><span>%s</span></a>' % (esc(u), esc(t), esc(d)) for u, t, d in A["more"])
    d = datetime.date.fromisoformat(max(found[k]["checked"] for k in used))
    first = A["steps"][0]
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
<body class="scrolly fade qstory talk">
<a class="skip" href="#main">Skip to the questions</a>
<header class="bar"><div class="wrap"><a class="home" href="index.html" aria-label="Protection order e-filing: go to the first page"><b>Protection order e-filing</b></a><span>A class demonstration. Not a court service.</span></div></header>
<main id="main">
<div class="hero"><div class="wrap">
  <p class="eyebrow">__EYEBROW__</p>
  <h1 class="serif">__TITLE__</h1>
  <p class="lead">__LEAD__</p>
  <p class="note">__NOTE__</p>
  <p class="scroll-cue" aria-hidden="true">Scroll <span>↓</span></p>
</div></div>
<div class="scrolly-grid">
  <div class="stage-col"><div class="stage" data-scene="a1" data-bg="__B0__" data-layer="__L0__" aria-hidden="true">__STAGE__<span class="count"><b data-count>1</b> of __N__<span class="count-t" data-title-out></span></span></div></div>
  <div class="steps-col">__STEPS__</div>
</div>
<section class="after"><div class="wrap">
  <h2>Where to go next</h2>
  <p class="sub">For advice about your own case, a lawyer can do what this page cannot.</p>
  <div class="next-cards">__MORE__</div>
</div></section>
</main>
<footer><div class="wrap">This page is a class demonstration. It gives legal information, not legal advice. Its sources were checked on __CHECKED__ and are listed on the full page. If you are in danger now, call 911.</div></footer>
<script>__JS__</script><script>__TALK__</script><!--live-rooms-->
</body>
</html>
"""
    css = "\n".join(io.open(os.path.join(HERE, name), encoding="utf-8").read() for name in ("page.css", "learn.css", "scroll.css", "ask.css"))
    rep = {"__CSS__": css, "__SHOW__": show, "__JS__": io.open(os.path.join(HERE, "scroll.js"), encoding="utf-8").read().replace("</script", "<\\/script"),
           "__TALK__": io.open(os.path.join(HERE, "talk.js"), encoding="utf-8").read().replace("</script", "<\\/script"), "__TITLE__": esc(A["title"]), "__EYEBROW__": esc(A["eyebrow"]), "__LEAD__": esc(A["lead"]), "__NOTE__": esc(A["note"]), "__STEPS__": steps, "__STAGE__": stage,
           "__B0__": first["bg"], "__L0__": "p" if first.get("panel") else "", "__N__": str(len(A["steps"])), "__MORE__": more,
           "__CHECKED__": "%d %s %d" % (d.day, d.strftime("%B"), d.year)}
    if BOARD:
        page, rep = board_page(A, items, more, rep)
    for k, v in rep.items():
        page = page.replace(k, v)
    text = re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", page))
    banned = sorted(set(m.group(0).lower() for m in re.finditer(r"chat ?bot|virtual assistant|\bhelpers?\b", text, re.I)))
    if banned:
        sys.exit("build refused: the page says " + ", ".join(banned))
    ours = text
    for k in court.values():
        ours = ours.replace(k, "")
    for cid in used:
        ours = ours.replace(needle[cid], "")
    if "—" in ours or "–" in ours:
        sys.exit("build refused: a long dash in our own text")
    left = sorted(set(re.findall(r"__[A-Z0-9]{2,}__|\[\[[^\]]*\]\]|\{[A-Z]+\}|@@\w+@@", page)))
    if left:
        sys.exit("build refused: unfilled marks " + ", ".join(left))
    page = page.replace("<!--live-rooms-->", '<script type="module">\n%s\n</script>' % code)
    page = ex.frame(page)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    print("wrote %s, %d bytes: %d questions, %d rooms, %d quotations, words per answer %s (limit %d)" % (os.path.basename(OUT), len(page), len(A["steps"]), len(rooms), len(used), counts, A["limit"]))


if __name__ == "__main__":
    main()
