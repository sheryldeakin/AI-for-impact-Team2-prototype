"""Check the lesson (explainer/legal-help-lesson.html) in a browser, as text.

usage: python -I explainer/check_lesson.py [path to chrome]
At 390 and 1280 pixels wide, every step: one screen shows, nothing is wider than the window,
Back and Next are inside it, no script error. Every part has the same five pieces in the same
order (the idea, the explanation, an example where it has one, a thing to try where it has one,
a line to remember) and fits in about two windows of height on a laptop, so it stays a lesson.
The things to try mark right and wrong and give the reason; the last part ends with a score.
With scripts off everything shows. axe-core and a contrast measurement run on every step in
both themes. Exit 1 on any fault.
"""
import importlib.util
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
AI = "--ai" in sys.argv  # check the second lesson (ai-tools-lesson.html); the shared checks are the same
# What each lesson is expected to hold: steps, parts, how tall a part may be in windows, where the
# scored check is and how many questions it has, and where the end's links go.
WANT = ({"file": "ai-tools-lesson.html", "steps": 9, "parts": 7, "tall": 3.0, "quiz": 8, "items": 4, "links": ["legal-help-storyboard.html", "legal-help-lesson.html", "who-can-tell-you-what.html#ai"]} if AI else
        {"file": "legal-help-lesson.html", "steps": 10, "parts": 8, "tall": 2.0, "quiz": 9, "items": 5, "links": ["ai-tools-lesson.html", "legal-help-storyboard.html", "who-can-tell-you-what.html"]})
PAGE = "file:///" + os.path.join(HERE, WANT["file"]).replace("\\", "/")
AXE = os.path.join(os.path.dirname(HERE), "tests", "vendor", "axe.min.js")
CHROME = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else (os.environ.get("CHROME_PATH") or ("C:/Program Files/Google/Chrome/Application/chrome.exe" if os.name == "nt" else None))
spec = importlib.util.spec_from_file_location("check_walk", os.path.join(HERE, "check_walk.py"))
cw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cw)
fails = []


def check(ok, good, bad):
    print(("ok    " if ok else "FAIL  ") + (good if ok else bad))
    if not ok:
        fails.append(bad)


SHAPE = """() => Array.from(document.querySelectorAll('.screen.part')).map(s => {
  const kids = Array.from(s.querySelector('.wrap').children).map(e => e.classList[0] || e.tagName.toLowerCase());
  const pos = k => kids.indexOf(k);
  return { h: s.querySelector('h2').textContent, first: kids[2], last: kids[kids.length - 1],
    order: (pos('eg') < 0 || pos('eg') > pos('idea')) && (pos('try') < 0 || pos('try') > Math.max(pos('idea'), pos('eg'))),
    idea: s.querySelector('.idea').textContent.split(/\\s+/).length, remember: s.querySelector('.remember').textContent.length }; })"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME)
        n = 0
        for w, h in ((390, 780), (1280, 800)):
            pg = b.new_page(viewport={"width": w, "height": h})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(PAGE)
            pg.wait_for_timeout(500)
            n = pg.locator(".screen").count()
            bad, tall = [], []
            for i in range(n):
                height = pg.evaluate("document.querySelector('.screen.on').getBoundingClientRect().height")
                tall.append(round(height / h, 1))
                cw.press_everything(pg)
                pg.wait_for_timeout(100)
                s = pg.evaluate(cw.STATE)
                if s["shown"] != 1:
                    bad.append("step %d: %d screens showing" % (i + 1, s["shown"]))
                if s["wide"] or s["scroll"]:
                    bad.append("step %d (%s): too wide %s" % (i + 1, s["title"], s["wide"]))
                if not s["navIn"]:
                    bad.append("step %d: Back and Next are outside the window" % (i + 1))
                if i < n - 1:
                    pg.locator("[data-next]").click()
            for x in bad:
                check(False, "", "%dpx: %s" % (w, x))
            check(not bad and n == WANT["steps"], "%dpx: all %d steps show one at a time and fit the window's width" % (w, n), "%dpx: %d faults over %d steps" % (w, len(bad), n))
            check(not errs, "%dpx: no script errors" % w, "%dpx: script errors %s" % (w, errs[:2]))
            if w == 1280:
                check(max(tall) <= WANT["tall"], "no part is longer than %.0f windows before anything is pressed (longest %.1f)" % (WANT["tall"], max(tall)), "a part is %.1f windows long: %s" % (max(tall), tall))
            pg.close()

        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.goto(PAGE)
        pg.wait_for_timeout(300)
        shape = pg.evaluate(SHAPE)
        wrong = [s["h"] for s in shape if s["first"] != "idea" or s["last"] != "remember" or not s["order"] or s["idea"] > 28 or s["remember"] < 20]
        check(len(shape) == WANT["parts"] and not wrong, "every part opens with one sentence, end with a line to remember, and keep the same order between", "parts out of shape: %s" % wrong)
        check(pg.locator(".screen.part .answers").count() == 0 and pg.locator(".screen.part .ans").count() == 0, "no part carries the long list of who she could ask", "a part carries the reference page's answer list")

        if not AI:
            pg.goto(PAGE + "#step-2")
            pg.wait_for_timeout(200)
            scr = pg.locator(".screen.on")
            check(scr.locator(".pair .half").count() == 2 and scr.locator(".pair .q").count() == 2, "part 1 sets the two kinds side by side, each with the court's definition", "part 1 does not show the two kinds with their definitions")
            scr.locator("li[data-q] button[data-opt='info']").click()
            check(scr.locator("button.wrong").count() == 1 and scr.locator("button.right").get_attribute("data-opt") == "advice" and "Not quite" in scr.locator(".fb.on").text_content(),
                  "a wrong answer is marked, the right one shown and the reason given", "a wrong answer was not handled")
            pg.goto(PAGE + "#step-4")
            pg.wait_for_timeout(200)
            scr = pg.locator(".screen.on")
            scr.locator("[data-pick] button").nth(0).click()
            check(scr.locator("[data-pick] button.right").count() == 1 and "the other person" in scr.locator("[data-pick] .fb.on").text_content(), "the wording check accepts the court's own swap and says why", "the wording check is wrong")
        else:
            named = pg.evaluate("Array.from(document.querySelectorAll('.screen.part .does li b')).map(b => b.textContent)")
            quoted = pg.evaluate("Array.from(document.querySelectorAll('.screen.part .does li')).filter(li => li.querySelector('.q')).length")
            check(len(named) >= 18 and quoted >= 16, "the lesson names %d tools and arguments, %d of them in the source's own words" % (len(named), quoted), "only %d rows, %d quoted" % (len(named), quoted))
            sides = pg.evaluate("Array.from(document.querySelectorAll('.screen.part .pair')).map(p => Array.from(p.querySelectorAll('h3')).map(h => h.textContent))")
            check(["Good", "Not so good"] in sides and ["Against a tool", "For a tool"] in sides, "the two kinds of tool each show good and not so good, and the rulings show both directions", "the paired cards are %s" % sides)
        pg.goto(PAGE + "#step-%d" % WANT["quiz"])
        pg.wait_for_timeout(200)
        scr = pg.locator(".screen.on")
        items = scr.locator("li[data-q]")
        for i in range(items.count()):
            items.nth(i).locator("button[data-right]" if i else "button:not([data-right])").first.click()
        check(items.count() == WANT["items"] and scr.locator("[data-done]").is_visible() and scr.locator("[data-score]").text_content() == str(WANT["items"] - 1),
              "the last part has %d questions and ends with the score, %d here" % (WANT["items"], WANT["items"] - 1), "the score is %s of %d" % (scr.locator("[data-score]").text_content(), items.count()))
        pg.goto(PAGE + "#step-%d" % WANT["steps"])
        pg.wait_for_timeout(200)
        links = pg.evaluate("Array.from(document.querySelectorAll('.screen.on .next-card')).map(a => a.getAttribute('href'))")
        check(links == WANT["links"] and all(os.path.exists(os.path.join(HERE, x.split("#")[0])) for x in links), "the end links the other pages, and each file exists", "the end links are %s" % links)
        pg.close()

        ctx = b.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 800})
        pg = ctx.new_page()
        pg.goto(PAGE)
        check(pg.locator(".screen >> visible=true").count() == n and pg.locator(".fb >> visible=true").count() == pg.locator(".fb").count(), "with scripts off, every part and every reason shows", "with scripts off something is hidden")
        ctx.close()

        pg = b.new_page(viewport={"width": 1280, "height": 800})
        for theme in ("light", "dark"):
            low, viol = [], []
            pg.goto(PAGE)
            pg.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
            pg.add_script_tag(path=AXE)
            for i in range(n):
                cw.press_everything(pg)
                pg.wait_for_timeout(100)
                low += ["step %d %s" % (i + 1, x) for x in pg.evaluate(cw.CONTRAST)]
                res = pg.evaluate("() => axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}})")
                viol += ["step %d: %s (%s)" % (i + 1, x["help"], x["nodes"][0]["target"][0]) for x in res["violations"]]
                if i < n - 1:
                    pg.locator("[data-next]").click()
            check(not low, "%s: every line and button on all %d steps stands out from what is behind it" % (theme, n), "%s: low contrast: %s" % (theme, low[:5]))
            check(not viol, "%s: no WCAG 2.1 A or AA fault on any step" % theme, "%s: %s" % (theme, viol[:5]))
        b.close()
    print("%d failing" % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
