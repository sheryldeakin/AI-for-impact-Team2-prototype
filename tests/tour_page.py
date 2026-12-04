"""The walkthrough (src/tour.js): every stop of both walkthroughs, at desktop and phone width.

usage: python -I tests/tour_page.py [path to chrome]
At each stop: the lit part is on the screen and inside the window, the card is inside the window
and does not cover the lit part (desktop), the page behind cannot be pressed, and focus is on the
card. Also: Back across a screen change lands on the stop before, Tab stays in the card, Escape
ends it, the end leaves no made-up answers behind, and the entry links are where the page says.
Set PAGE_URL to run against a deployed copy.
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.environ.get("PAGE_URL") or "file:///" + os.path.join(HERE, "indiana-filing.html").replace("\\", "/")
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
EXPECT = {"filer": 18, "clerk": 11}
fails = []


def check(ok, good, bad):
    print(("ok    " if ok else "FAIL  ") + (good if ok else bad))
    if not ok:
        fails.append(bad)


STATE = """() => {
  const sel = window.TOUR.sel(), t = document.querySelector(sel), c = document.getElementById('tour-card'), h = document.querySelector('.tour-hole');
  const r = t.getBoundingClientRect(), k = c.getBoundingClientRect(), o = h.getBoundingClientRect();
  const vw = document.documentElement.clientWidth, vh = window.innerHeight;
  const top = Math.max(r.top, 0), bot = Math.min(r.bottom, vh);
  const behind = document.querySelector('header.bar');
  return {
    at: window.TOUR.at(), sel: sel, title: document.getElementById('tour-t').textContent, words: document.getElementById('tour-b').textContent.length,
    shown: r.width > 0 && r.height > 0, inView: bot - top >= Math.min(r.height, 60) && r.left >= -1 && r.right <= vw + 1,
    holeOn: Math.abs(o.left - Math.max(4, r.left - 6)) < 3 && Math.abs(o.top - Math.max(4, r.top - 6)) < 3 && o.width > 10 && o.height > 10,
    cardIn: k.left >= 0 && k.top >= 0 && k.right <= vw + 1 && k.bottom <= vh + 1,
    covers: !(k.right <= o.left || k.left >= o.right || k.bottom <= o.top || k.top >= o.bottom),
    clear: !c.classList.contains('sheet') || Math.min(r.bottom, k.top) - Math.max(r.top, 0) >= Math.min(r.height, 60),
    sheet: c.classList.contains('sheet'), focus: document.activeElement === c || c.contains(document.activeElement),
    inert: behind.hasAttribute('inert'), scrollX: document.documentElement.scrollWidth > vw + 1,
    count: document.getElementById('tour-n').textContent
  };
}"""


def walk(pg, role, width):
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(PAGE + "?tour=" + role)
    pg.wait_for_timeout(500)
    n = pg.evaluate("window.TOUR ? window.TOUR.count : 0")
    check(n == EXPECT[role], "%s at %dpx: %d stops" % (role, width, n), "%s at %dpx: %d stops, expected %d" % (role, width, n, EXPECT[role]))
    seen, bad = [], []
    for _ in range(n + 2):
        pg.wait_for_timeout(320)
        if not pg.locator("#tour-card").count():
            break
        s = pg.evaluate(STATE)
        seen.append(s["at"])
        for key, want in (("shown", True), ("inView", True), ("holeOn", True), ("cardIn", True), ("clear", True), ("focus", True), ("inert", True), ("scrollX", False)):
            if s[key] != want:
                bad.append("stop %d (%s, %s): %s is %s" % (s["at"] + 1, s["title"], s["sel"], key, s[key]))
        if s["covers"] and not s["sheet"] and s["sel"] != "#guide":
            bad.append("stop %d (%s): the card covers the lit part" % (s["at"] + 1, s["title"]))
        if s["words"] < 30:
            bad.append("stop %d: no text" % (s["at"] + 1))
        pg.locator("#tour-card [data-tour='next']").click()
    for b in bad:
        check(False, "", "%s at %dpx: %s" % (role, width, b))
    wide = width >= 1001
    check(not bad and (seen == list(range(n)) if wide else len(seen) >= n - 2 and seen[-1] == n - 1),
          "%s at %dpx: %d stops shown in order, each with its part lit, in view and the card clear of it" % (role, width, len(seen)),
          "%s at %dpx: stops shown were %s" % (role, width, seen))
    pg.wait_for_timeout(500)
    check("tour=" not in pg.url and pg.locator("#home").is_visible() and not pg.locator("#tour-card").count(),
          "%s at %dpx: Finish returns to the first page with the walkthrough gone" % (role, width), "%s at %dpx: Finish did not return to the first page (%s)" % (role, width, pg.url))
    check(not errors, "%s at %dpx: no script errors" % (role, width), "%s at %dpx: script errors: %s" % (role, width, errors[:2]))


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME)
        for width, height in ((1280, 760), (1600, 900), (390, 780)):
            for role in ("filer", "clerk"):
                pg = b.new_page(viewport={"width": width, "height": height})
                walk(pg, role, width)
                pg.close()

        pg = b.new_page(viewport={"width": 1280, "height": 760})
        # Back across a screen change: stop 6 was reached by pressing through the petition.
        pg.goto(PAGE + "?tour=filer")
        pg.wait_for_timeout(400)
        for _ in range(5):
            pg.locator("#tour-card [data-tour='next']").click()
        pg.wait_for_timeout(300)
        at = pg.evaluate("window.TOUR.at()")
        pg.locator("#tour-card [data-tour='back']").click()
        pg.wait_for_timeout(700)
        s = pg.evaluate(STATE)
        check(at == 5 and s["at"] == 4 and s["shown"] and s["holeOn"] and pg.locator("#prep-root ul.ready").is_visible(),
              "Back across a screen change shows the stop before, on its own screen", "Back from stop 6 landed on stop %d (%s)" % (s["at"] + 1, s["title"]))
        # Back on the same screen does not load the page again.
        pg.evaluate("window.__same = 1")
        pg.locator("#tour-card [data-tour='back']").click()
        pg.wait_for_timeout(300)
        check(pg.evaluate("window.__same === 1 && window.TOUR.at()") == 3, "Back on the same screen moves the light without loading the page again", "Back on the same screen loaded the page again or missed the stop")
        check(pg.locator("#tour-card [data-tour='back']").is_enabled(), "Back is available after the first stop", "Back is switched off after the first stop")
        # Keyboard: Tab stays in the card, Escape ends.
        inside = []
        for _ in range(5):
            pg.keyboard.press("Tab")
            inside.append(pg.evaluate("document.getElementById('tour-card').contains(document.activeElement)"))
        check(all(inside), "Tab stays inside the card", "Tab left the card")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(200)
        # A press on the page behind does nothing while a stop is showing.
        before = pg.evaluate("window.TOUR.at()")
        pg.mouse.click(640, 400)
        check(pg.evaluate("window.TOUR.at()") == before and pg.locator("#tour-card").count() == 1, "a press on the dimmed page does nothing", "a press on the dimmed page changed something")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(500)
        check("tour=" not in pg.url and not pg.locator("#tour-card").count(), "Escape ends the walkthrough", "Escape did not end the walkthrough")
        # Nothing made up is left: signing in opens the first petition page, with no filing.
        pg.locator("#home [data-page='start']").click()
        pg.locator("#start [data-enter='filer']").click()
        pg.locator("#si-go").click()
        check(pg.locator("#prep-root ul.ready").is_visible() and not pg.locator("#tab-track[aria-selected='true']").count(),
              "after the walkthrough the petition is empty and at its first page", "the walkthrough left answers or a filing behind")
        # The entry links.
        pg.goto(PAGE)
        pg.locator(".hero-link[data-page='info']").click()
        ways = pg.evaluate("Array.from(document.querySelectorAll('#info .info-steps .way')).map(w => [w.querySelector('h3').textContent, w.querySelector('p:not(.eyebrow)').textContent.length > 40, Array.from(w.querySelectorAll('.bg-links > *')).filter(e => e.getBoundingClientRect().height > 20).map(e => e.tagName + ' ' + (e.getAttribute('href') || ''))])")
        check(ways == [["Step-by-step guide, with pictures", True, ["BUTTON ", "BUTTON "]], ["Interactive walkthrough", True, ["A ?tour=filer", "A ?tour=clerk"]]],
              "How this site works shows two ways to learn the site, each named, described and linked for both roles", "the two ways are %s" % ways)
        tops = pg.evaluate("Array.from(document.querySelectorAll('#info .info-steps .way')).map(w => Math.round(w.getBoundingClientRect().top))")
        check(len(tops) == 2 and tops[0] == tops[1], "the two ways sit side by side", "the two ways are not side by side: %s" % tops)
        check(pg.locator("#info .bg-links a[href='?tour=filer']").count() == 1 and pg.locator("#info .bg-links a[href='?tour=clerk']").count() == 1,
              "How this site works links both walkthroughs", "How this site works does not link both walkthroughs")
        pg.locator("#info [data-doc='st'][data-n='0']").click()
        check(pg.locator("#st-0 .bg-tour a[href='?tour=filer']").is_visible(), "the petitioner's step-by-step guide opens its walkthrough", "the petitioner's guide has no walkthrough button")
        pg.locator("#st-nav [data-doc='st'][data-n='1']").click()
        check(pg.locator("#st-1 .bg-tour a[href='?tour=clerk']").is_visible(), "the court staff step-by-step guide opens its walkthrough", "the court staff guide has no walkthrough button")
        pg.locator("#st-1 .bg-tour a").click()
        pg.wait_for_timeout(500)
        check(pg.locator("#tour-card").is_visible() and "Court staff walkthrough" in pg.locator("#tour-n").text_content(), "the button starts the walkthrough", "the button did not start the walkthrough")
        # Accessibility: axe-core against WCAG 2.1 A and AA with a stop showing, in both themes.
        axe = os.path.join(HERE, "tests", "vendor", "axe.min.js")
        faults = []
        for role, at in (("filer", 0), ("filer", 5), ("filer", 7), ("filer", 15), ("clerk", 4), ("clerk", 7), ("clerk", 10)):
            for theme in ("light", "dark"):
                pg.goto(PAGE + "?tour=%s&at=%d" % (role, at))
                pg.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
                pg.wait_for_timeout(350)
                pg.add_script_tag(path=axe)
                res = pg.evaluate("() => axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}})")
                for v in res["violations"]:
                    faults.append("%s stop %d, %s: %s (%s)" % (role, at + 1, theme, v["help"], v["nodes"][0]["target"][0] if v["nodes"] else ""))
        for f in faults[:8]:
            print("      " + f)
        check(not faults, "accessibility: no WCAG 2.1 A or AA fault with a stop showing, 7 stops in both themes", "accessibility: %d fault(s) with a stop showing" % len(faults))
        # A page opened without ?tour has no walkthrough on it.
        pg.goto(PAGE)
        check(not pg.locator("#tour-card").count() and pg.evaluate("typeof window.TOUR") == "undefined", "the walkthrough is absent unless it is asked for", "the walkthrough is on a page that did not ask for it")
        b.close()
    print("%d failing" % len(fails))
    sys.exit(1 if fails else 0)


main()
