"""Checks the parts of the petition page that the original prototype had and are easy to lose.

    python -I tests/prepare_page.py [chrome path]

Next stays disabled until a question is answered and Skip for now moves on; a requirement shows
as soon as a step is touched; the review groups what is unmet by section with a way back to the
question; the section rail jumps and counts what is unmet; the progress bar moves; the step
and option illustrations are drawn; "Explain" buttons and the two question chips are present;
Start over clears everything. Exit 1 on any fault.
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


def fault(m):
    faults.append(m)
    print("FAIL  " + m)


def ok(m):
    print("ok    " + m)


def check(cond, good, bad):
    ok(good) if cond else fault(bad)


def title(pg):
    return pg.locator("#st-t").inner_text()


def answer(pg):
    """Give the current question a minimal answer (a required question has no Skip)."""
    r = pg.locator("#prep-root input[type=radio], #prep-root input[type=checkbox]")
    if r.count():
        r.first.check()
        return
    f = (pg.locator("#prep-root textarea") if pg.locator("#prep-root textarea").count() else pg.locator("#prep-root input[type=text], #prep-root input[type=date], #prep-root input:not([type])")).first
    try:
        f.fill("x")
    except Exception:
        f.fill("2026-01-01")


def advance(pg):
    """Next if it is enabled, else Skip if the question allows it, else answer it and press Next."""
    nxt = pg.locator("#prep-root [data-nav='next']")
    if nxt.count() and nxt.is_enabled():
        nxt.click()
        return
    sk = pg.locator("#prep-root [data-nav='skip']")
    if sk.count():
        sk.click()
        return
    answer(pg)
    pg.locator("#prep-root [data-nav='next']").click()


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(PAGE)
    pg.wait_for_timeout(500)

    nxt = "#prep-root [data-nav='next']"
    pg.locator(nxt).click()  # the first screen can always be passed
    if pg.locator(nxt).is_disabled():
        ok("Next is disabled until the question is answered")
    else:
        fault("Next is enabled on an unanswered question")
    if pg.locator("#prep-root [data-nav='skip']").count() == 0:
        ok("a required question has no Skip")
    else:
        fault("Skip is offered on a required question")
    if pg.locator(".req-tag.req").count():
        ok("a required question is tagged Required")
    else:
        fault("the question carries no Required tag")
    pg.locator("#prep-root input[type=text], #prep-root textarea").first.fill("x")
    if pg.locator(nxt).is_enabled():
        ok("Next is enabled once the question has an answer")
    else:
        fault("Next stays disabled after typing an answer")

    # Skip is only on an optional question, which is tagged Optional
    pg.locator(nxt).click()
    for _ in range(40):
        if pg.locator(".req-tag.opt").count():
            break
        advance(pg)
    if pg.locator(".req-tag.opt").count() and pg.locator("#prep-root [data-nav='skip']").count():
        t0 = title(pg)
        pg.locator("#prep-root [data-nav='skip']").click()
        if title(pg) != t0:
            ok("an optional question is tagged Optional and Skip moves past it")
        else:
            fault("Skip did nothing on an optional question")
    else:
        fault("no optional question with a Skip was found")
    pg.locator("[data-restart]").click()
    pg.locator(nxt).click()

    # A required question offers "I don't know yet", which moves on and is remembered
    if pg.locator("#prep-root [data-nav='unknown']").count() == 1:
        t0 = title(pg)
        pg.locator("#prep-root [data-nav='unknown']").click()
        check(title(pg) != t0, "I don't know yet moves past a required question", "I don't know yet did nothing")
        pct = pg.locator(".phases .ph.now .mk").get_attribute("style")
        check(pct and "--p:0" not in pct.replace(" ", "") and "--p:100" not in pct.replace(" ", ""), "the marker is partly filled (%s)" % pct, "the marker fill does not follow the questions passed: %s" % pct)
        pg.locator("#prep-root [data-nav='back']").click()
        check(pg.locator(".unk-note").count() == 1 and pg.locator(nxt).is_enabled(), "a question marked I don't know says so and can be passed again", "no note on a question marked I don't know")
    else:
        fault("a required question has no I don't know yet")
    pg.locator("#prep-root input[type=text], #prep-root textarea").first.fill("x")

    # Parts bar: six parts, the current one marked
    if pg.locator(".phases button[data-phase]").count() == 6:
        ok("the top bar has six parts")
    else:
        fault("the top bar does not have six parts")
    if pg.locator(".phases .ph.now").count() == 1:
        ok("the current part is marked")
    else:
        fault("the current part is not marked")
    if "Step " not in pg.locator(".kicker").inner_text() and " of 6" in pg.locator(".kicker").inner_text():
        ok("the page shows the part, not a step count")
    else:
        fault("the page still shows a step count: " + pg.locator(".kicker").inner_text())

    # Walk to the reason step: illustrations and help buttons
    advance(pg)
    for _ in range(5):
        if "kind of protection order" in title(pg):
            break
        advance(pg)
    if "kind of protection order" in title(pg):
        ok("reached the filing reason step")
        if pg.locator("#prep-root .help[data-explain]").count() >= 3:
            ok("Explain buttons on the options (%d)" % pg.locator("#prep-root .help[data-explain]").count())
        else:
            fault("Explain buttons missing on the reason step")
        if pg.locator("#prep-root .help[data-q]").count() >= 1:
            ok("question chips under the title")
        else:
            fault("no question chips under the title")
        if pg.locator("#prep-root .opt-ic").count() or pg.locator("#prep-root .step-ic").count():
            ok("illustrations are drawn")
        else:
            fault("no step or option illustrations on the reason step")
        # A requirement shows once the step is touched: stalking needs repeated conduct
        pg.locator("#prep-root input[data-pick='stalking']").check()
        if pg.locator("#reqs-slot .reqs li").count():
            ok("an unmet requirement shows as soon as the step is touched")
        else:
            fault("no requirement shown after choosing stalking without repeated conduct")
    else:
        fault("could not reach the reason step: " + title(pg))

    # Section rail counts what is unmet, and the review links back
    if pg.locator(".phases .unm").count():
        ok("the top bar counts what is unmet")
    else:
        fault("the top bar shows no unmet count")
    seen_done = seen_started = False
    for _ in range(100):
        if "Requirements not yet met" in title(pg):
            break
        if pg.locator(nxt).count() == 0:
            break
        seen_done = seen_done or pg.locator(".phases .ph.done svg").count() > 0
        seen_started = seen_started or pg.locator(".phases .ph.started").count() > 0
        advance(pg)
    check(seen_done, "a finished part shows a tick", "no part ever showed a tick")
    check(seen_started, "a part in progress shows as started", "no part ever showed as in progress")
    if "Requirements not yet met" in title(pg):
        ok("reached the review")
        n = pg.locator("#prep-root .rv-g").count()
        if n >= 1:
            ok("review is grouped by section (%d groups)" % n)
        else:
            fault("review has no section groups")
        go = pg.locator("#prep-root [data-go]").first
        target = go.get_attribute("data-go")
        go.click()
        if "Requirements not yet met" not in title(pg):
            ok("Go to question jumps back to the question")
        else:
            fault("Go to question did not move (%s)" % target)
    else:
        fault("could not reach the review: " + title(pg))

    # Start over
    pg.locator("[data-restart]").click()
    if "Before you begin" in title(pg) and pg.locator("#prep-root input[type=checkbox]:checked").count() == 0:
        ok("Start over clears the page")
    else:
        fault("Start over left answers or the wrong step")

    # The demo controls show only when the address asks for them
    check(pg.locator(".proto").is_visible(), "the demo controls show with ?controls=1", "the demo controls are missing with ?controls=1")
    plain = b.new_page(viewport={"width": 1400, "height": 1000})
    plain.goto(PAGE_PLAIN)
    plain.wait_for_timeout(300)
    check(not plain.locator(".proto").is_visible(), "the plain page shows no demo controls", "the plain page still shows the demo controls")
    check(plain.locator(".demo-note").is_visible(), "the plain page says it is a demonstration", "the plain page has no demonstration line")
    plain.locator("#tab-track").click()
    check("Stage" in plain.locator("#tk-step").inner_text(), "Track still works without the controls showing", "Track broke without the controls")
    plain.close()

    if errors:
        fault("page errors: " + " | ".join(sorted(set(errors))[:3]))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
