"""One switch in the section bar shows court quotations in simpler language or in the court's exact language.

    python -I tests/twoways_page.py [chrome path]

On the county question, types a county, asks the guide "Do I have to have lived here a while?" and checks: the
switch sits at the right end of the section bar with two buttons; simpler language shows first and says it is
the site's wording; pressing "Court's exact language" shows the court's sentence and hides the simpler one, on
every quotation at once; the court's own citation shows under both; pressing the switch redraws nothing (the
petition's markup, the typed answer and the step are the same before and after); the choice holds on the next
step; the switch works from the keyboard; each button is at least 24 pixels tall; and at a phone's width the
quotations stay on the screen. Exit 1 on any fault.
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(HERE, "..", "indiana-filing.html").replace("\\", "/"))
PAGE += ("&" if "?" in PAGE else "?") + "controls=1"
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
NEXT = "#prep-root [data-nav='next']"
COUNTY = "#prep-root input[data-as='county']"
PLAIN, EXACT = ".words button[data-words='plain']", ".words button[data-words='exact']"
SHOWING = """() => Array.from(document.querySelectorAll('[data-tw]')).filter(b => b.getBoundingClientRect().height > 0).map(b =>
  Array.from(b.querySelectorAll('[data-twpane]')).filter(p => p.getBoundingClientRect().height > 0).map(p => p.getAttribute('data-twpane')).join('+'))"""
faults = []


def check(cond, good, bad):
    print(("ok    " if cond else "FAIL  ") + (good if cond else bad))
    if not cond:
        faults.append(bad)


def get_past(pg):
    """Get past any question the way the other page tests do: Next, else skip, else tick the first choice, else type into the first box.
    The county is now the last part but one, so the walk to it passes the people and what happened first."""
    skip = pg.locator("#prep-root [data-nav='skip']")
    if pg.locator(NEXT).is_enabled():
        pg.locator(NEXT).click()
    elif skip.count():
        skip.click()
    elif pg.locator("#prep-root input[data-pick]").count():
        pg.locator("#prep-root input[data-pick]").first.check()
    else:
        pg.locator("#prep-root textarea, #prep-root input[type=text]").first.fill("x")
    pg.wait_for_timeout(50)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(PAGE)
    pg.wait_for_timeout(500)
    pg.locator(NEXT).click()
    for _ in range(120):
        if "Which Indiana county" in pg.locator("#st-t").inner_text():
            break
        get_past(pg)

    # the switch itself
    sw = pg.locator(".navrow .words")
    names = sw.locator("button").all_inner_texts()
    check(sw.count() == 1 and sw.is_visible() and names == ["Simpler language", "Court\u2019s exact language", "Simpler, with draft definitions"], "the section bar has one switch: Simpler language, Court's exact language, and since 18 December 2026 a third setting for the draft definitions (tests/draft_defs_page.py)", "the section bar's switch is %s" % names)
    bar, box = pg.locator(".navrow").bounding_box(), sw.bounding_box()
    tabs = pg.locator("#tab-track").bounding_box()
    last = pg.locator(".navrow .words-why").bounding_box()
    check(box["x"] > tabs["x"] + tabs["width"] and bar["x"] + bar["width"] - (last["x"] + last["width"]) < 120, "the switch and its link are at the right end of the bar, after the section names", "the switch is not at the right end of the bar: %s, %s in %s" % (box, last, bar))
    check(pg.locator(PLAIN).get_attribute("aria-pressed") == "true" and pg.locator(EXACT).get_attribute("aria-pressed") == "false", "Simpler language is the one pressed at the start", "the switch does not start on Simpler language")
    heights = [round(h) for h in sw.locator("button").evaluate_all("function (t) { return t.map(function (x) { return x.getBoundingClientRect().height; }); }")]
    check(min(heights) >= 24, "each button of the switch is at least 24 pixels tall (%d)" % min(heights), "a button of the switch is %d pixels tall" % min(heights))

    # a quotation in the guide
    pg.fill(COUNTY, "Allen")
    pg.keyboard.press("Tab")
    pg.get_by_role("button", name="Do I have to have lived here a while?").first.click()
    card = pg.locator("#guide .qc:has([data-tw])").last
    card.wait_for(state="visible", timeout=8000)
    pg.wait_for_timeout(400)
    plain, exact = card.locator("[data-twpane='plain']"), card.locator("[data-twpane='exact']")
    check(plain.is_visible() and not exact.is_visible() and "no matter how long" in plain.inner_text(), "the simpler version shows first", "the simpler version is not the one showing")
    check("The site\u2019s wording, not the court\u2019s." in plain.inner_text(), "the simpler version says it is the site's wording", "the simpler version does not say whose wording it is")
    check("PO-0102" in card.inner_text(), "the court's citation shows under the simpler version", "no citation under the simpler version")

    # pressing the switch redraws nothing
    before = pg.evaluate("[document.getElementById('prep-root').innerHTML, document.getElementById('guide').innerHTML, document.querySelector(\"%s\").value, document.getElementById('st-t').textContent]" % COUNTY)
    pg.locator(EXACT).click()
    after = pg.evaluate("[document.getElementById('prep-root').innerHTML, document.getElementById('guide').innerHTML, document.querySelector(\"%s\").value, document.getElementById('st-t').textContent]" % COUNTY)
    check(before == after and after[2], "pressing the switch redraws nothing: the petition, the guide, the typed county and the step are unchanged", "pressing the switch changed the page beyond what shows")
    check(exact.is_visible() and not plain.is_visible() and "no minimum residency requirement" in exact.inner_text(), "the court's exact sentence is one press away, and the simpler one hides", "pressing the switch did not show the court's sentence")
    check("PO-0102" in card.inner_text() and "The site\u2019s wording" not in card.inner_text(), "the citation stays, and the line about the site's wording goes with the simpler version", "the court's wording still carries the site's-wording line, or lost its citation")
    check(pg.locator(EXACT).get_attribute("aria-pressed") == "true" and pg.locator(PLAIN).get_attribute("aria-pressed") == "false" and pg.evaluate("document.documentElement.getAttribute('data-words')") == "exact", "the pressed button is marked as pressed", "the pressed button is not marked")
    shown = pg.evaluate(SHOWING)
    check(shown and all(s == "exact" for s in shown), "all %d quotations on the screen show the court's words" % len(shown), "quotations show %s after choosing the court's words" % shown)

    # the choice holds on the next step, which is drawn fresh
    pg.locator(NEXT).click()
    pg.wait_for_timeout(200)
    shown = pg.evaluate(SHOWING)
    check(all(s == "exact" for s in shown), "the choice holds on the next step (%d quotations)" % len(shown), "the next step shows %s" % shown)

    # keyboard
    pg.locator(PLAIN).focus()
    pg.keyboard.press("Enter")
    shown = pg.evaluate(SHOWING)
    check(pg.locator(PLAIN).get_attribute("aria-pressed") == "true" and all(s == "plain" for s in shown), "the switch works from the keyboard", "Enter on the switch did not change the wording: %s" % shown)

    # other sections: the switch stays, and Track still opens
    pg.locator("#tab-track").click()
    pg.wait_for_timeout(200)
    check(sw.is_visible() and pg.locator("#view-track").is_visible(), "the switch stays on Track your filing", "the switch or the Track section is missing")
    pg.locator("#tab-prep").click()

    # the page that explains the simpler wording, one press from the switch
    why = pg.locator(".navrow .words-why")
    wb, sb = why.bounding_box(), sw.bounding_box()
    check(why.is_visible() and why.inner_text() == "How we simplify" and abs(wb["y"] + wb["height"] / 2 - sb["y"] - sb["height"] / 2) < 6 and 0 <= wb["x"] - sb["x"] - sb["width"] < 60, "the link \"How we simplify\" sits beside the switch", "the link beside the switch is missing or out of line: %s, %s" % (wb, sb))
    why.click()
    pg.wait_for_timeout(300)
    page4 = pg.locator("#gd-3")
    text = page4.inner_text() if page4.is_visible() else ""
    check("How the simpler language is written and checked" in text and "Why we did not use a ready-made rewriting tool" in text and "It is not a legal review" in text, "the link opens the page on how the simpler language is written and checked", "the link did not open the page on the simpler language")
    figures = pg.evaluate("Array.from(document.querySelectorAll('#gd-3 > .bg-table td:last-child, #gd-3 :not(details) > .bg-table td:last-child')).map(function (c) { return c.textContent.trim(); })")
    check(len(figures) == 8 and all(f and "{" not in f for f in figures), "every figure on that page is filled in by the build (%s)" % "; ".join(figures), "a figure on that page is missing: %s" % figures)
    # the sentences a reader marked: closed until asked for, then one row each, in a box that scrolls
    more = pg.locator("#gd-3 details.bg-more").first
    said = more.locator("summary").inner_text()
    closed = not more.locator("table").is_visible()
    more.locator("summary").click()
    pg.wait_for_timeout(200)
    rows = more.locator("tbody tr").count()
    marked = sum(int(n) for f in figures[6:8] for n in f.split(", ")[1:])
    check(closed and more.locator("table").is_visible() and rows > 0 and str(rows) in said and rows <= marked, "the %d sentences a reader marked are closed at first and open as a table, one row each" % rows, "the table of marked sentences is wrong: summary %r, %d rows, closed at first %s, %d marks in the figures" % (said, rows, closed, marked))
    cells = more.locator("tbody tr").first.locator("th, td").all_inner_texts()
    heads = more.locator("thead th").all_inner_texts()
    check(len(cells) == 4 and len(heads) == 4 and all(c.strip() for c in cells) and "A different meaning" in " ".join(cells), "each row has the court's sentence, the simpler one and both readers' words, the different-meaning rows first", "a row of the marked sentences is incomplete: %s" % cells)
    box2 = more.locator(".bg-table").evaluate("function (e) { return [e.scrollHeight > e.clientHeight, e.clientHeight <= window.innerHeight]; }")
    check(all(box2), "the table scrolls inside its own box", "the table of marked sentences does not scroll in its own box: %s" % box2)

    pg.goto(PAGE)
    pg.wait_for_timeout(400)
    pg.locator(NEXT).click()
    pg.set_viewport_size({"width": 390, "height": 800})
    pg.wait_for_timeout(200)
    over = pg.evaluate("Array.from(document.querySelectorAll('[data-tw], [data-tw] *')).filter(function (e) { var r = e.getBoundingClientRect(); return r.width && r.right > window.innerWidth + 1; }).length")
    side = pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    check(over == 0 and side <= 1, "at a phone's width the quotations stay on the screen and the page does not scroll sideways", "%d parts of a quotation run past a phone's width; the page is %d pixels too wide" % (over, side))
    reach = pg.evaluate("(() => { const n = document.querySelector('.navrow'), w = document.querySelector('.words'); n.scrollLeft = n.scrollWidth; const r = w.getBoundingClientRect(); return r.width > 0 && r.right <= window.innerWidth + 1; })()")
    check(reach, "at a phone's width the switch can be reached in the section bar", "at a phone's width the switch cannot be brought onto the screen")
    # The boxes added on 3 December (the four kinds of order side by side) follow the switch too.
    pg.set_viewport_size({"width": 1400, "height": 1000})
    pg.goto(PAGE)
    pg.wait_for_timeout(400)
    for _ in range(120):  # the kind of order now comes after the people, so it is further in than it was
        if pg.locator("#prep-root details.compare").count():
            break
        if pg.locator(COUNTY).count():
            pg.fill(COUNTY, "Allen")
            pg.keyboard.press("Tab")
        get_past(pg)
        pg.wait_for_timeout(100)
    cmp_box = pg.locator("#prep-root details.compare")
    if cmp_box.count():
        cmp_box.locator("summary").click()
        pg.wait_for_timeout(150)
        inside = "Array.from(document.querySelectorAll('#prep-root details.compare [data-tw]')).map(b => Array.from(b.querySelectorAll('[data-twpane]')).filter(p => p.getBoundingClientRect().height > 0).map(p => p.getAttribute('data-twpane')).join('+'))"
        first = pg.evaluate(inside)
        pg.locator(EXACT).click()
        second = pg.evaluate(inside)
        check(len(first) > 0 and all(s == "plain" for s in first) and all(s == "exact" for s in second), "the side-by-side table of orders follows the switch (%d quotations with a simpler version)" % len(first), "the side-by-side table does not follow the switch: %s then %s" % (first, second))
    else:
        check(False, "", "never reached the question with the side-by-side table of orders")
    check(not errors, "no script errors", "script errors: " + "; ".join(errors[:3]))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
