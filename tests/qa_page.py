"""Click everything a visitor can click and print one line per fault.

    python -I tests/qa_page.py [chrome path]

Covers what smoke_page.py does not: every "What does the form say?" button on every
petition step, every "What is this?" button on every stage under every synthetic filing and
every level, every offered question in the guide, light and dark themes, the phone layout's
guide button, and keyboard use of the tabs. Exit 1 on any fault.
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(HERE, "..", "indiana-filing.html").replace("\\", "/"))
PAGE_PLAIN = PAGE
PAGE += ("&" if "?" in PAGE else "?") + "controls=1"  # the tests use the demo controls, which are hidden without this
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
faults = []


def _next(pg, nxt):
    """Next is disabled until a question is answered; Skip for now is the way past an empty one."""
    if nxt.is_enabled():
        nxt.click()
        return
    sk = pg.locator("#prep-root [data-nav='skip']")
    if sk.count():
        sk.click()
        return
    r = pg.locator("#prep-root input[type=radio], #prep-root input[type=checkbox]")
    if r.count():
        r.first.check()
    else:
        f = (pg.locator("#prep-root textarea") if pg.locator("#prep-root textarea").count() else pg.locator("#prep-root input[type=text], #prep-root input[type=date], #prep-root input:not([type])")).first
        try:
            f.fill("x")
        except Exception:
            f.fill("2026-01-01")
    nxt.click()


def fault(msg):
    faults.append(msg)
    print("FAIL  " + msg)


def last_bubble(pg):
    pg.wait_for_timeout(750)
    b = pg.locator("#log .bub")
    return b.last.inner_text() if b.count() else ""


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(PAGE)
    pg.wait_for_timeout(600)

    # 1. Every form-says button on every petition step, with answers filled so every step shows
    asked = empty = steps = 0
    for _ in range(120):
        steps += 1
        for t in pg.locator("#prep-root input[type=text], #prep-root textarea").all():
            t.fill("x")
        for c in pg.locator("#prep-root input[type=checkbox]").all():
            if not c.is_checked():
                c.check()
        if pg.locator("#prep-root input[type=radio]").count():
            pg.locator("#prep-root input[type=radio]").first.check()
        # The first page folds its good-to-have rows: open them so every button can be pressed.
        if pg.locator("#prep-root details.ready-more:not([open]) > summary").count():
            pg.locator("#prep-root details.ready-more > summary").click()
        for btn in pg.locator("#prep-root button.help").all():
            btn.click()
            asked += 1
            last_bubble(pg)
            if pg.locator("#log .bub").last.locator(".qc").count() < 1:
                empty += 1
                fault("help button gave no quotation on: " + pg.locator("#st-t").inner_text()[:60])
        nxt = pg.locator("#prep-root [data-nav='next']")
        if not nxt.count():
            break
        _next(pg, nxt)
    print("ok    %d form-says buttons clicked over %d steps, %d empty" % (asked, steps, empty))

    # 2. Every offered question in the guide, in both views, each step and stage
    offered = 0
    pg.goto(PAGE)
    pg.wait_for_timeout(500)
    for _ in range(60):
        while pg.locator("#sugg .chip").count():
            chip = pg.locator("#sugg .chip").first
            name = chip.inner_text()
            chip.click()
            offered += 1
            if len(last_bubble(pg)) < 20:
                fault("offered question answered with nothing: " + name)
        nxt = pg.locator("#prep-root [data-nav='next']")
        if not nxt.count():
            break
        _next(pg, nxt)
    pg.locator("#tab-track").click()
    for scen in ("returned", "judge", "inforce"):
        for lvl in ("A", "B", "C"):
            pg.select_option("#scenario", scen)
            pg.select_option("#level", lvl)
            for n in range(1, 10):
                pg.locator("#view-track [data-seg='%d']" % n).click()
                for h in pg.locator("#detail button.help").all():
                    h.click()
                    offered += 1
                    if len(last_bubble(pg)) < 20:
                        fault("What is this? gave nothing: %s/%s stage %d" % (scen, lvl, n))
                for _k in range(3):
                    if pg.locator("#sugg .chip").count():
                        pg.locator("#sugg .chip").first.click()
                        offered += 1
    print("ok    %d guide answers drawn" % offered)

    # 3. Themes
    for theme in ("light", "dark"):
        pg.evaluate("document.documentElement.setAttribute('data-theme','%s')" % theme)
        for tab in ("#tab-prep", "#tab-track"):
            pg.locator(tab).click()
            if not pg.locator(".layout main").inner_text().strip():  # the home page is a second main, hidden here
                fault("blank page in %s theme on %s" % (theme, tab))
    print("ok    both themes draw both views")

    # 4. Phone layout: the guide starts hidden and a button brings it up
    pg.set_viewport_size({"width": 390, "height": 800})
    pg.goto(PAGE)
    pg.wait_for_timeout(500)
    if pg.locator("#guide").is_visible():
        fault("guide covers the page on a phone at first load")
    if not pg.locator("#fab").is_visible():
        fault("no button to open the guide on a phone")
    else:
        pg.locator("#fab").click()
        if not pg.locator("#guide").is_visible():
            fault("guide button did nothing on a phone")
    pg.keyboard.press("Escape")
    if pg.locator("#guide").is_visible():
        fault("Escape did not close the guide on a phone")
    print("ok    phone layout checked")

    # 5. Keyboard: the tabs and the Continue button can be reached and used
    pg.set_viewport_size({"width": 1400, "height": 900})
    pg.goto(PAGE)
    pg.wait_for_timeout(500)
    pg.locator("#tab-track").focus()
    pg.keyboard.press("Enter")
    if not pg.locator("#view-track").is_visible():
        fault("Track tab cannot be opened from the keyboard")
    pg.locator("#tab-prep").focus()
    pg.keyboard.press("Enter")
    before = pg.locator("#st-t").inner_text()
    pg.locator("#prep-root [data-nav='next']").focus()
    pg.keyboard.press("Enter")
    if pg.locator("#st-t").inner_text() == before:
        fault("Continue does nothing from the keyboard")
    print("ok    keyboard checked")

    if errors:
        fault("page errors: " + " | ".join(sorted(set(errors))[:4]))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
