"""Drive the built page end to end and print one line per fault.

    python -I tests/smoke_page.py [chrome path]

Walks every petition step, submits, checks the tracker shows the new filing, asks the guide a
refused, an unanswerable and an answerable question in each view, and checks that nothing
scrolls sideways at desktop and phone widths. Exit 1 on any fault.
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(HERE, "..", "indiana-filing.html").replace("\\", "/"))
PAGE_PLAIN = PAGE
PAGE += ("&" if "?" in PAGE else "?") + "controls=1"  # the tests use the demo controls, which are hidden without this
CHROME = sys.argv[1] if len(sys.argv) > 1 else (os.environ.get("CHROME_PATH") or ("C:/Program Files/Google/Chrome/Application/chrome.exe" if os.name == "nt" else None))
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


def ok(msg):
    print("ok    " + msg)


def guide_says(pg, q):
    box = pg.locator("#draft")
    box.fill(q)
    box.press("Enter")
    pg.wait_for_timeout(900)
    return pg.locator("#log .bub").last.inner_text()


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" and "fonts.g" not in m.text else None)
    # In test mode (?controls=1) no usability run may be saved: it would be counted as a person's run.
    usability_calls = []
    pg.on("request", lambda r: usability_calls.append(r.url) if "record_usability_run" in r.url else None)
    pg.goto(PAGE)
    pg.wait_for_timeout(800)

    # Prepare view
    if "Petition for an order for protection" not in pg.inner_text("#view-prep"):
        fault("prepare view did not render")
    steps = 0
    while steps < 80:
        nxt = pg.locator("#prep-root [data-nav='next']")
        if not nxt.count():
            break
        steps += 1
        _next(pg, nxt)
    ok("walked %d petition steps to the end of the form" % steps)
    if pg.locator("#prep-root [data-nav='submit']").count():
        pass
    else:
        fault("no Submit button on the documents step")

    # Guide in Prepare
    r = guide_says(pg, "Will the judge grant my petition?")
    ok("prepare refusal") if "can’t choose for you" in r else fault("prepare refusal missing: " + r[:80])
    r = guide_says(pg, "How do I evict my landlord?")
    ok("prepare no-answer") if "don’t answer that question" in r else fault("prepare no-answer missing: " + r[:80])
    r = guide_says(pg, "What counts as stalking?")
    ok("prepare answer with source") if "Indiana Code" in r or "stalking" in r.lower() else fault("prepare answer missing: " + r[:80])

    # Quote button on a step
    pg.locator("#prep-root [data-nav='back']").click()
    pg.locator("#prep-root [data-nav='back']").click()

    # Submit, then Track
    pg.locator("#prep-root [data-nav='next'], #prep-root [data-nav='submit']").last.click() if False else None
    while pg.locator("#prep-root [data-nav='next']").count():
        _next(pg, pg.locator("#prep-root [data-nav='next']"))
    pg.locator("#prep-root [data-nav='submit']").click()
    pg.wait_for_timeout(500)
    if pg.locator("#view-track").is_visible() and "Stage 2 of 9" in pg.text_content("#tk-step"):
        ok("submitting opened Track on stage 2 of 9 (waiting for the clerk)")
    else:
        fault("after Submit, Track did not show stage 2: " + pg.text_content("#tk-step"))
    if pg.locator("#scenario").input_value() != "mine":
        fault("the new filing is not the selected one")

    # Guide in Track
    r = guide_says(pg, "Will the judge grant it?")
    ok("track refusal") if "can’t choose for you" in r else fault("track refusal missing: " + r[:80])
    r = guide_says(pg, "What is the capital of France?")
    ok("track no-answer") if "don’t answer that question" in r else fault("track no-answer missing: " + r[:80])
    pg.locator("#detail .help").first.click()
    pg.wait_for_timeout(900)
    if " says:" in pg.locator("#log .bub").last.inner_text() or "No published document" in pg.locator("#log .bub").last.inner_text():
        ok("What is this? lookup answered from the register")
    else:
        fault("What is this? gave: " + pg.locator("#log .bub").last.inner_text()[:80])
    for scen in ("returned", "judge", "inforce"):
        pg.select_option("#scenario", scen)
        pg.wait_for_timeout(200)
        for n in range(1, 10):
            pg.locator("#view-track [data-seg='%d']" % n).click()
            if not pg.locator("#detail").inner_text().strip():
                fault("stage %d empty under %s" % (n, scen))
    ok("all nine stages render under all three synthetic filings")

    # A second walk with answers, so the conditional steps and every field type are drawn
    pg.goto(PAGE)
    pg.wait_for_timeout(500)
    seen = set()
    for _ in range(120):
        title = pg.locator("#st-t").inner_text()
        seen.add(title)
        for t in pg.locator("#prep-root input[type=text], #prep-root textarea").all():
            t.fill("x")
        for rd in pg.locator("#prep-root input[type=checkbox]").all():
            if not rd.is_checked():
                rd.check()
        first_radios = pg.locator("#prep-root input[type=radio]")
        if first_radios.count():
            first_radios.first.check()
        nxt = pg.locator("#prep-root [data-nav='next']")
        if not nxt.count():
            break
        _next(pg, nxt)
    ok("answered walk drew %d distinct steps" % len(seen)) if len(seen) > 40 else fault("answered walk drew only %d steps" % len(seen))
    if errors:
        fault("errors during the answered walk: " + " | ".join(sorted(set(errors))[:3]))

    # Sideways scroll
    for w in (1400, 390):
        pg.set_viewport_size({"width": w, "height": 900})
        for tab in ("#tab-prep", "#tab-track", "#tab-clerk"):
            pg.locator(tab).click()
            pg.wait_for_timeout(200)
            sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
            if sw > cw + 1:
                fault("sideways scroll at %dpx on %s (%d > %d)" % (w, tab, sw, cw))
    ok("no sideways scroll at 1400 and 390 px") if not [f for f in faults if "sideways" in f] else None

    if errors:
        fault("console or page errors: " + " | ".join(sorted(set(errors))[:4]))
    else:
        ok("no console or page errors")

    pg.goto("about:blank")  # leaving the page also tries to save an unfinished run
    pg.wait_for_timeout(300)
    if usability_calls:
        fault("test mode saved %d usability run(s) to the database" % len(usability_calls))
    else:
        ok("test mode saved no usability runs")
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
