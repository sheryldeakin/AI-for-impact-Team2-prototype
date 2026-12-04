"""Check the storyboard version (explainer/legal-help-storyboard.html) in a browser, as text.

usage: python -I explainer/check_board.py [path to chrome.exe]
At a phone, a tablet, a laptop and a wide width it scrolls to each section in turn and reads it:
the section has faded in; its room is drawn, with the people it should hold, and is not cropped;
the question and the answer both show, do not overlap, and sit above the picture, not over it;
on a wide window each bubble's tail lies under its bubble and within reach of its speaker's
head; the example beside the picture is complete and nothing in it overflows its card; the
number at the top is marked for the section being read; the page does not scroll sideways;
nothing is pinned over the content except the row of numbers; and there are no script errors.
Then: with scripts off every section and every example is simply there; and in the light and
the dark theme every line stands out from what is behind it, with no WCAG 2.1 A or AA fault.
Exit 1 on any fault.
"""
import importlib.util
import io
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("check_scroll", os.path.join(HERE, "check_scroll.py"))
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)  # for the contrast measurement and where Chrome and axe are
PAGE = "file:///" + os.path.join(HERE, "legal-help-storyboard.html").replace("\\", "/")
STEPS = json.load(io.open(os.path.join(HERE, "ask.json"), encoding="utf-8"))["steps"]
PEOPLE = {"hall_ask": 2, "hall_no": 2, "office_lawyer": 2, "court_ask": 2}
fails = []


def check(ok, good, bad):
    print(("ok    " if ok else "FAIL  ") + (good if ok else bad))
    if not ok:
        fails.append(bad)


STATE = """n => {
  const sec = document.getElementById('q' + n), vw = document.documentElement.clientWidth;
  const main = sec.querySelector('.sb-main'), pic = sec.querySelector('.sb-pic'), svg = pic.querySelector('svg'), board = sec.querySelector('.sb-board');
  const R = e => { const r = e.getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height }; };
  const cross = (x, y) => x.l < y.r - 2 && y.l < x.r - 2 && x.t < y.b - 2 && y.t < x.b - 2;
  const q = sec.querySelector('.say.q'), a = sec.querySelector('.say.a'), rq = R(q), ra = R(a), rp = R(pic);
  const at = svg && svg.getAttribute('data-anchors') ? JSON.parse(svg.getAttribute('data-anchors')) : {}, m = svg ? svg.getScreenCTM() : null;
  const headX = k => at[k] && m ? at[k][0] * m.a + m.e : null;
  const tail = (e, r) => parseFloat(getComputedStyle(e).getPropertyValue('--tail')) + r.l;
  const who = a.getAttribute('data-who');
  const pieces = board ? Array.from(board.querySelectorAll('.rv')) : [];
  const spill = [];
  if (board) { const rb = R(board); for (const e of board.querySelectorAll('*')) { const r = e.getBoundingClientRect(); if (r.width > 1 && (r.right > rb.r + 1 || r.left < rb.l - 1 || r.bottom > rb.b + 1)) spill.push(e.className || e.tagName); } }
  const clash = [];
  for (let i = 0; i < pieces.length; i++) for (let j = i + 1; j < pieces.length; j++) { if (pieces[i].contains(pieces[j]) || pieces[j].contains(pieces[i])) continue; if (cross(R(pieces[i]), R(pieces[j]))) clash.push(pieces[i].className + ' / ' + pieces[j].className); }
  const pinned = Array.from(document.querySelectorAll('body *')).filter(e => ['fixed', 'sticky'].includes(getComputedStyle(e).position) && !e.closest('.sb-nav') && !e.closest('.skip')).map(e => e.className || e.tagName);
  const cur = document.querySelector('.sb-nav a.cur');
  return { faded: sec.classList.contains('in') && +getComputedStyle(main).opacity > 0.95,
    drawn: svg ? svg.querySelectorAll('path[d], rect, circle, ellipse').length : 0, people: svg ? +(svg.getAttribute('data-people') || 0) : -1,
    picFits: !!svg && Math.abs(svg.getBoundingClientRect().width - rp.w) < 2 && rp.h > 100 && rp.r <= vw + 1,
    wall: getComputedStyle(sec.querySelector('.sb-scene')).backgroundColor,
    words: rq.h > 20 && ra.h > 20, cross: cross(rq, ra), overPic: rq.b > rp.t + 40 || ra.b > rp.t + 40,
    qTail: vw > 900 && headX('sarah') !== null ? Math.round(Math.abs(tail(q, rq) - headX('sarah'))) : 0,
    qUnder: vw > 900 ? tail(q, rq) > rq.l + 10 && tail(q, rq) < rq.r - 10 : true,
    aTail: who && headX(who) !== null ? Math.round(Math.abs(tail(a, ra) - headX(who))) : 0,
    aUnder: who ? tail(a, ra) > ra.l + 10 && tail(a, ra) < ra.r - 10 : true, who,
    board: !!board, pieces: pieces.length, piecesShown: pieces.filter(e => +getComputedStyle(e).opacity > 0.95).length,
    spill: spill.slice(0, 4), clash: clash.slice(0, 4), scroll: document.documentElement.scrollWidth > vw + 1, pinned: pinned.slice(0, 3), cur: cur ? cur.getAttribute('data-n') : '' }; }"""


# The parts on the page right now, by number.
SHOWN = "Array.from(document.querySelectorAll('.sb')).filter(s => getComputedStyle(s).display !== 'none').map(s => +s.getAttribute('data-n'))"
# Bring one part up the way a reader does when only one shows: by its number at the top.
GO = "n => { if (document.documentElement.classList.contains('paged')) document.querySelector('.sb-nav a[data-n=\"' + n + '\"]').click(); }"


def main():
    n_steps = len(STEPS)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=cs.CHROME)
        for w, h in ((390, 780), (820, 1100), (1280, 800), (1680, 1000)):
            pg = b.new_page(viewport={"width": w, "height": h})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(PAGE)
            pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
            pg.wait_for_timeout(500)
            got = pg.evaluate("document.querySelectorAll('.sb').length")
            check(got == n_steps, "%dpx: %d sections, one for each question" % (w, got), "%dpx: %d sections on the page, %d questions in ask.json" % (w, got, n_steps))
            bad = []
            shown = pg.evaluate(SHOWN)
            check(shown == [1], "%dpx: the page opens on part 1 alone" % w, "%dpx: the page opens showing parts %s" % (w, shown))
            check(pg.locator(".pg-back").is_disabled(), "%dpx: Back is off on part 1" % w, "%dpx: Back can be pressed on part 1" % w)
            for i, st in enumerate(STEPS):
                if i:
                    pg.locator(".pg-next").click()  # the way a reader moves on
                    if pg.evaluate(SHOWN) != [i + 1]:
                        bad.append("question %d: Next showed parts %s" % (i + 1, pg.evaluate(SHOWN)))
                    if pg.evaluate("document.activeElement && document.activeElement.classList.contains('sb-title')") is not True:
                        bad.append("question %d: after Next the part's heading does not have the focus" % (i + 1))
                pg.evaluate("n => { const r = document.getElementById('q' + n).getBoundingClientRect(); window.scrollBy(0, r.top + r.height / 2 - innerHeight / 2); }", i + 1)
                pg.wait_for_timeout(3600)
                s = pg.evaluate(STATE, i + 1)
                where = "question %d (%s)" % (i + 1, st["q"][:28])
                if not s["faded"]:
                    bad.append("%s: the section has not faded in" % where)
                if s["drawn"] < 40 or s["people"] != PEOPLE.get(st["bg"], 1) or not s["picFits"] or s["wall"] in ("rgba(0, 0, 0, 0)", ""):
                    bad.append("%s: %d shapes drawn, %d people (expected %d), picture whole: %s, wall colour %s" % (where, s["drawn"], s["people"], PEOPLE.get(st["bg"], 1), s["picFits"], s["wall"]))
                if not s["words"] or s["cross"] or s["overPic"]:
                    bad.append("%s: question and answer showing: %s, overlapping: %s, over the picture: %s" % (where, s["words"], s["cross"], s["overPic"]))
                if (s["who"] or "") != st.get("by", ""):
                    bad.append("%s: the answer is marked as from '%s', ask.json says '%s'" % (where, s["who"], st.get("by", "")))
                if not s["qUnder"] or not s["aUnder"] or s["qTail"] > 150 or s["aTail"] > 150:
                    bad.append("%s: a tail is off its bubble or far from its speaker (question %s, %dpx; answer %s, %dpx)" % (where, s["qUnder"], s["qTail"], s["aUnder"], s["aTail"]))
                has = bool(st.get("panel"))
                if s["board"] != has or (has and (s["pieces"] < 1 or s["piecesShown"] != s["pieces"])):
                    bad.append("%s: example present: %s, wanted %s; %d of %d pieces showing" % (where, s["board"], has, s["piecesShown"], s["pieces"]))
                for k, label in (("spill", "outside the example's card:"), ("clash", "overlapping in the example:"), ("pinned", "pinned over the page:")):
                    if s[k]:
                        bad.append("%s: %s %s" % (where, label, s[k]))
                if s["scroll"]:
                    bad.append("%s: the page scrolls sideways" % where)
                if s["cur"] != str(i + 1):
                    bad.append("%s: the number marked at the top is %s" % (where, s["cur"] or "none"))
            for x in bad:
                check(False, "", "%dpx: %s" % (w, x))
            check(not bad, "%dpx: all %d sections fade in with their room and people, the words above the picture and clear of each other, tails by their speakers, and a complete example" % (w, n_steps), "%dpx: %d faults" % (w, len(bad)))
            # One part at a time: the end, going back, jumping by number, and the whole page on request.
            end = pg.evaluate("[document.querySelector('.pg-next').hidden, getComputedStyle(document.querySelector('.after')).display !== 'none', document.querySelector('.pg-at').textContent]")
            check(end == [True, True, "Part %d of %d" % (n_steps, n_steps)], "%dpx: the last part has no Next, says where it is, and shows where to go next" % w, "%dpx: on the last part: Next hidden, next cards shown, label = %s" % (w, end))
            pg.locator(".pg-back").click()
            check(pg.evaluate(SHOWN) == [n_steps - 1] and pg.evaluate("getComputedStyle(document.querySelector('.after')).display") == "none", "%dpx: Back goes to the part before, and the next cards go" % w, "%dpx: Back showed parts %s" % (w, pg.evaluate(SHOWN)))
            pg.locator(".sb-nav a[data-n='3']").click()
            check(pg.evaluate(SHOWN) == [3] and pg.evaluate("location.hash") == "#q3", "%dpx: a number at the top jumps to its part" % w, "%dpx: number 3 showed parts %s" % (w, pg.evaluate(SHOWN)))
            pg.locator(".pg-all").click()
            pg.wait_for_timeout(300)
            check(len(pg.evaluate(SHOWN)) == n_steps and not pg.locator(".pg-next").is_visible(), "%dpx: “Show all parts” puts every part on the page" % w, "%dpx: “Show all parts” showed %s" % (w, pg.evaluate(SHOWN)))
            pg.locator(".pg-all").click()
            check(pg.evaluate(SHOWN) == [3], "%dpx: and one part at a time comes back to the same part" % w, "%dpx: back in one-part mode, showing %s" % (w, pg.evaluate(SHOWN)))
            pg.goto(PAGE + "#q5")
            pg.wait_for_timeout(400)
            check(pg.evaluate(SHOWN) == [5], "%dpx: an address ending in #q5 opens part 5" % w, "%dpx: #q5 opened parts %s" % (w, pg.evaluate(SHOWN)))
            check(not errs, "%dpx: no script errors" % w, "%dpx: script errors %s" % (w, errs[:2]))
            pg.close()

        ctx = b.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 800})
        pg = ctx.new_page()
        pg.goto(PAGE)
        plain = pg.evaluate("Array.from(document.querySelectorAll('.sb')).map(s => [+getComputedStyle(s.querySelector('.sb-main')).opacity, s.querySelector('h2').getBoundingClientRect().height > 10, Array.from(s.querySelectorAll('.rv')).every(e => +getComputedStyle(e).opacity > 0.95)])")
        hidden = [i + 1 for i, (op, head, rv) in enumerate(plain) if op < 0.95 or not head or not rv]
        check(not hidden and len(plain) == n_steps, "with scripts off every question, answer and example is on the page and visible", "with scripts off, hidden in sections %s" % hidden)
        ctx.close()

        pg = b.new_page(viewport={"width": 1280, "height": 800})
        for theme in ("light", "dark"):
            low, viol = [], []
            pg.goto(PAGE)
            pg.evaluate("t => { document.documentElement.setAttribute('data-theme', t); document.documentElement.style.scrollBehavior = 'auto'; }", theme)
            pg.add_script_tag(path=cs.AXE)
            for i in range(n_steps):
                pg.evaluate(GO, i + 1)
                pg.evaluate("n => { const r = document.getElementById('q' + n).getBoundingClientRect(); window.scrollBy(0, r.top + r.height / 2 - innerHeight / 2); }", i + 1)
                pg.wait_for_timeout(3000)
                low += ["question %d %s" % (i + 1, x) for x in pg.evaluate(cs.CONTRAST)]
            res = pg.evaluate("() => axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}})")
            viol += ["%s (%s)" % (x["help"], x["nodes"][0]["target"][0]) for x in res["violations"]]
            check(not low, "%s: every line stands out from what is behind it" % theme, "%s: low contrast: %s" % (theme, sorted(set(low))[:6]))
            check(not viol, "%s: no WCAG 2.1 A or AA fault" % theme, "%s: %s" % (theme, sorted(set(viol))[:4]))
        b.close()
    print("%d failing" % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
