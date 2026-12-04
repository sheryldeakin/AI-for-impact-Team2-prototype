"""Check the step-by-step version (explainer/walk-with-sarah.html) in a browser, as text.

usage: python -I explainer/check_walk.py [path to chrome]
Walks every screen at 390 and 1280 pixels wide: exactly one screen shows, nothing is wider than
the window, Back and Next are inside the window, no script error. Then the things to press:
choosing who she asks opens that answer and then the lesson, and ticks that kind of help in the
bar; the wording check marks right and wrong and says why; a sorted question shows the right
answer and the reason; the six-question check ends with a score. Keyboard arrows move between
screens. With scripts off every screen and every answer shows. axe-core and a contrast
measurement run on every screen in both themes. Exit 1 on any fault.
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = "file:///" + os.path.join(HERE, "walk-with-sarah.html").replace("\\", "/")
AXE = os.path.join(os.path.dirname(HERE), "tests", "vendor", "axe.min.js")
CHROME = sys.argv[1] if len(sys.argv) > 1 else (os.environ.get("CHROME_PATH") or ("C:/Program Files/Google/Chrome/Application/chrome.exe" if os.name == "nt" else None))
fails = []


def check(ok, good, bad):
    print(("ok    " if ok else "FAIL  ") + (good if ok else bad))
    if not ok:
        fails.append(bad)


STATE = """() => { const vw = document.documentElement.clientWidth, vh = window.innerHeight;
  const on = Array.from(document.querySelectorAll('.screen')).filter(s => s.getBoundingClientRect().height > 0);
  const wide = [];
  for (const e of document.querySelectorAll('body *')) { const r = e.getBoundingClientRect();
    if (r.width > 0 && (r.right > vw + 1 || r.left < -1) && !e.closest('.skip') && !e.closest('.sr')) wide.push(e.tagName.toLowerCase() + '.' + e.className); }
  const nav = document.querySelector('.steps').getBoundingClientRect();
  return { shown: on.length, title: on.length ? on[0].querySelector('h2').textContent.slice(0, 40) : '', kind: on.length ? on[0].getAttribute('data-kind') : '',
    lit: (document.querySelector('.meter li.on') || { getAttribute: () => '' }).getAttribute('data-kind') || '',
    wide: wide.slice(0, 4), scroll: document.documentElement.scrollWidth > vw + 1, navIn: nav.bottom <= vh + 1 && nav.top >= 0,
    where: document.querySelector('[data-where]').textContent, focus: document.activeElement && document.activeElement.tagName }; }"""

CONTRAST = """() => {
  const rgb = s => { const m = s.match(/[\\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1 }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const out = [];
  for (const e of document.querySelectorAll('a, button, .v, .tag, h2, h3, p, dd, dt, li, li > span, small, b')) {
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (r.width < 2 || r.height < 2 || cs.visibility === 'hidden' || e.disabled || e.closest('[hidden], [aria-hidden="true"]')) continue;
    if (!Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    let bg = null;
    for (let p = e; p; p = p.parentElement) { const c = rgb(getComputedStyle(p).backgroundColor); if (c.a === 1) { bg = c; break; } }
    if (!bg) continue;
    const fg = rgb(cs.color), a = lum(fg), b = lum(bg), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const px = parseFloat(cs.fontSize), big = px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700);
    if (ratio < (big ? 3 : 4.5)) out.push(e.tagName.toLowerCase() + '.' + e.className + ' "' + e.textContent.trim().slice(0, 28) + '" ' + (Math.round(ratio * 100) / 100));
  }
  return out;
}"""


def press_everything(pg):
    """On the screen showing, press every choice so its answers and feedback are on the page."""
    pg.evaluate("""() => { const s = document.querySelector('.screen.on');
      s.querySelectorAll('button[data-ask]').forEach(b => b.click());
      s.querySelectorAll('[data-pick] button[data-pickopt]').forEach(b => b.click());
      s.querySelectorAll('li[data-q]').forEach((li, i) => li.querySelectorAll('button[data-opt]')[i % 2].click()); }""")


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
            bad, titles = [], []
            for i in range(n):
                press_everything(pg)
                pg.wait_for_timeout(120)
                s = pg.evaluate(STATE)
                titles.append(s["title"])
                if s["shown"] != 1:
                    bad.append("step %d: %d screens showing" % (i + 1, s["shown"]))
                if s["wide"] or s["scroll"]:
                    bad.append("step %d (%s): too wide %s" % (i + 1, s["title"], s["wide"]))
                if not s["navIn"]:
                    bad.append("step %d: Back and Next are outside the window" % (i + 1))
                if s["where"] != "Step %d of %d" % (i + 1, n):
                    bad.append("step %d says '%s'" % (i + 1, s["where"]))
                if s["lit"] != s["kind"]:
                    bad.append("step %d (%s): the bar lit '%s', the step is about '%s'" % (i + 1, s["title"], s["lit"], s["kind"]))
                if i < n - 1:
                    pg.locator("[data-next]").click()
            for x in bad:
                check(False, "", "%dpx: %s" % (w, x))
            check(not bad and n == 13, "%dpx: all %d steps show one at a time, fit the window and light the right kind of help" % (w, n), "%dpx: %d faults over %d steps" % (w, len(bad), n))
            check(not errs, "%dpx: no script errors" % w, "%dpx: script errors %s" % (w, errs[:2]))
            check(pg.locator("[data-next]").is_disabled() and pg.locator(".screen.on [data-restart]").count() == 1, "%dpx: the last step ends the walk" % w, "%dpx: the last step is not the end" % w)
            pg.close()

        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.goto(PAGE)
        pg.wait_for_timeout(300)
        check(pg.locator("[data-back]").is_disabled() and pg.locator("[data-next]").text_content() == "Begin", "the first step offers Begin and no Back", "the first step's buttons are wrong")
        pg.locator("[data-next]").click()
        pass  # moment 1 is one screen: her thought, then who she could ask
        scr = pg.locator(".screen.on")
        check(scr.locator(".ans.on").count() == 0 and not scr.locator("[data-after]").is_visible() and pg.locator(".meter li.learned").count() == 0,
              "before a choice, no answer and no lesson is showing", "an answer or the lesson shows before any choice")
        scr.locator("button[data-ask]").nth(0).click()
        check(scr.locator(".ans.on").count() == 1 and scr.locator("[data-after]").is_visible() and scr.locator(".lesson h3").text_content() == "That was legal information",
              "choosing who she asks opens that answer, then what happens and the lesson", "choosing did not open the answer and the lesson")
        check(pg.locator(".meter li.learned").count() == 1 and pg.locator(".meter li.learned").get_attribute("data-kind") == "info", "the lesson ticks legal information in the bar", "the bar did not tick the kind learned")
        scr.locator("button[data-ask]").nth(3).click()
        check(scr.locator(".ans.on").count() == 2 and scr.locator("[data-opened]").text_content() == "2" and "general AI tool" in scr.locator(".ans.on").first.text_content(),
              "a second choice opens above the first and the count says 2", "the second choice did not open or the count is wrong")
        check(scr.locator(".ans.on .q").count() >= 1 and scr.locator(".ans.on a.more").count() >= 1, "an answer carries the source's own words and a link to it", "an answer has no quotation or no source")

        pg.goto(PAGE + "#step-5")  # moment 3: the wording check and the two versions
        pg.wait_for_timeout(200)
        scr = pg.locator(".screen.on")
        scr.locator("[data-pick] button").nth(1).click()
        wrong = scr.locator("[data-pick] button.wrong").count() == 1 and "changes the meaning" in scr.locator("[data-pick] .fb.on").text_content()
        scr.locator("[data-pick] button").nth(0).click()
        right = scr.locator("[data-pick] button.right").count() == 1 and scr.locator("[data-pick] button.wrong").count() == 0 and "the other person" in scr.locator("[data-pick] .fb.on").text_content()
        check(wrong and right, "the wording check marks the wrong choice, then the right one, and says why each time", "the wording check is wrong (%s, %s)" % (wrong, right))
        scr.locator("[data-rewrite] button[data-show='simple']").click()
        check(scr.locator("[data-view='simple']").is_visible() and scr.locator("[data-view='simple'] mark").count() == 3, "the two versions of the sentence switch on this step", "the two versions did not switch")

        pg.goto(PAGE + "#step-8")  # moment 5: three questions in one
        pg.wait_for_timeout(200)
        scr = pg.locator(".screen.on")
        first = scr.locator("li[data-q]").nth(0)
        first.locator("button[data-opt='advice']").click()
        check(first.locator("button.wrong").count() == 1 and first.locator("button.right").get_attribute("data-opt") == "info" and "Not quite" in first.locator(".fb.on").text_content(),
              "a wrong sort is marked, the right kind is shown and the reason given", "a wrong sort was not handled")
        first.locator("button[data-opt='nobody']").click(force=True)  # the choices are marked as locked once answered
        check(first.locator("button.wrong").count() == 1, "a sorted question cannot be changed after the answer is shown", "a sorted question changed after it was answered")

        pg.goto(PAGE + "#step-10")  # check yourself
        pg.wait_for_timeout(200)
        scr = pg.locator(".screen.on")
        items = scr.locator("li[data-q]")
        check(items.count() == 6 and not scr.locator("[data-done]").is_visible(), "the check has six questions and no score yet", "the check starts wrong")
        for i in range(6):
            items.nth(i).locator("button[data-right]" if i != 2 else "button:not([data-right])").first.click()
        check(scr.locator("[data-done]").is_visible() and scr.locator("[data-score]").text_content() == "5" and scr.locator(".fb.on").count() == 6,
              "after six answers, five right, the check says 5 of 6 and every reason shows", "the score is %s" % scr.locator("[data-score]").text_content())

        # Keyboard.
        pg.goto(PAGE)
        pg.wait_for_timeout(200)
        pg.keyboard.press("ArrowRight")
        pg.keyboard.press("ArrowRight")
        two = pg.evaluate(STATE)
        pg.keyboard.press("ArrowLeft")
        one = pg.evaluate(STATE)
        check(two["where"].startswith("Step 3 ") and one["where"].startswith("Step 2 ") and one["focus"] == "H2", "the arrow keys move between steps and focus lands on the step's heading", "the arrow keys gave %s then %s" % (two["where"], one["where"]))
        pg.close()

        # With scripts off.
        ctx = b.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 800})
        pg = ctx.new_page()
        pg.goto(PAGE)
        shown = pg.locator(".screen >> visible=true").count()
        ans = pg.locator(".ans >> visible=true").count()
        check(shown == n and ans == pg.locator(".ans").count() and not pg.locator(".steps").is_visible() and pg.locator(".fb >> visible=true").count() == pg.locator(".fb").count(),
              "with scripts off, all %d steps, every answer and every reason show" % n, "with scripts off, %d of %d steps and %d answers show" % (shown, n, ans))
        ctx.close()

        # Accessibility and contrast, every step, both themes, with everything on it pressed.
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        for theme in ("light", "dark"):
            low, viol = [], []
            pg.goto(PAGE)
            pg.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
            pg.add_script_tag(path=AXE)
            for i in range(n):
                press_everything(pg)
                pg.wait_for_timeout(100)
                low += ["step %d %s" % (i + 1, x) for x in pg.evaluate(CONTRAST)]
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
