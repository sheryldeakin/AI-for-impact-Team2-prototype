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
    check(plain.locator(".front .demo-note").is_visible(), "the plain page says it is a demonstration", "the plain page has no demonstration line")

    # The plain page opens on the home page: two ways in, no tabs, nothing of the petition showing
    shown = lambda sel: plain.locator(sel).is_visible()
    check(shown("#home") and plain.locator("#home [data-enter]").count() == 2, "the plain page opens on a home page with two ways in", "the plain page does not open on the home page")
    check(not shown("#tab-prep") and not shown("#prep-root") and not shown("#logout"), "the home page shows no tabs, no petition and no Log out", "the home page shows part of the signed-in page")

    # Background: three public pages from the home page, no sign-in, and a way back
    check(plain.locator("#home [data-bg]").count() == 3, "the home page links three Background pages", "the home page does not link three Background pages")
    plain.locator("#home [data-bg='0']").click()
    check(shown("#bg-0") and not shown("#home") and not shown("#bg-1") and not shown("#tab-prep"), "a Background page opens without signing in", "the first Background page did not open")
    check("Indiana" in plain.locator("#bg-0 h1").inner_text() and plain.locator("#bg-0 .bg-sec").count() >= 4, "the first page has a section for each system", "the first Background page has too few sections")
    plain.wait_for_timeout(300)
    drawn = plain.evaluate("Array.from(document.querySelectorAll('#bg-0 .bg-shot img')).filter(i => i.complete && i.naturalWidth > 100 && i.alt.length > 10 && i.getBoundingClientRect().height > 50).length")
    check(drawn == 4, "four system pictures are drawn, each with a description", "only %d of 4 system pictures are drawn with a description" % drawn)
    plain.locator("#bg-nav [data-bg='1']").click()
    check(plain.locator("#bg-1 .bg-quote").count() >= 3 and plain.locator("#bg-1 details.bg-more").count() == 1 and plain.locator("#bg-1 .bg-today li").count() >= 8, "the second page uses short points, pulled-out quotations and one part that opens", "the second Background page lost its points, quotations or the part that opens")
    plain.locator("#bg-1 details.bg-more summary").click()
    check("course of conduct" in plain.locator("#bg-1 details.bg-more").inner_text(), "the stalking example opens in full", "the stalking example did not open")
    check(shown("#bg-1") and not shown("#bg-0") and plain.locator("#bg-1 .bg-pair").count() == 3, "the second page sets Today beside What this adds, three times", "the second Background page is not laid out in pairs")
    check(plain.locator("#bg-nav [aria-current='page']").count() == 1, "the open Background page is marked in its menu", "the Background menu does not mark the open page")
    plain.locator("#bg-nav [data-bg='2']").click()
    check(shown("#bg-2") and plain.locator("#bg-2 table").count() == 2, "the third page has its two tables", "the third Background page lost a table")
    bad = plain.evaluate("Array.from(document.querySelectorAll('#bg a')).filter(a => !/^https:\\/\\//.test(a.getAttribute('href')) || a.target !== '_blank').length")
    n_links = plain.locator("#bg a").count()
    check(bad == 0 and n_links >= 20, "every Background link is an https link that opens in a new tab (%d)" % n_links, "%d of %d Background links are not https links in a new tab" % (bad, n_links))
    for w in (390, 1400):
        plain.set_viewport_size({"width": w, "height": 1000})
        for n in ("0", "1", "2"):
            plain.locator("#bg-nav [data-bg='%s']" % n).click()
            over = plain.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
            check(not over, "Background page %s has no sideways scroll at %d px" % (n, w), "Background page %s scrolls sideways at %d px" % (n, w))
    plain.locator("#bg-back").click()
    check(shown("#home") and not shown("#bg"), "Back returns from Background to the home page", "Back did not return from Background")

    # Petitioner: sign-in page, then Prepare and Track only
    plain.locator("[data-enter='filer']").click()
    check(shown("#signin") and not shown("#home") and plain.locator("#si-user").is_disabled() and plain.locator("#si-pass").is_disabled(), "the sign-in page shows, with its boxes switched off", "the petitioner sign-in page is wrong")
    plain.locator("#si-back").click()
    check(shown("#home"), "Back returns to the home page", "Back did not return to the home page")
    plain.locator("[data-enter='filer']").click()
    plain.locator("#si-go").click()
    check(shown("#tab-prep") and shown("#tab-track") and not shown("#tab-clerk"), "a petitioner sees Prepare and Track, not Clerk review", "a petitioner sees the wrong tabs")
    check("petitioner" in plain.locator("#who").inner_text() and shown("#prep-root"), "the bar says who is signed in and the petition shows", "the petitioner did not land on the petition")
    check(not shown("#tab-dash"), "a petitioner does not see the Dashboard", "a petitioner sees the Dashboard tab")
    # Something for the dashboard to count: Next, one "I don't know yet", one Back, one help button
    plain.locator("#prep-root [data-nav='next']").click()
    plain.wait_for_timeout(1100)
    plain.locator("#prep-root [data-nav='unknown']").click()
    plain.locator("#prep-root [data-nav='back']").click()
    plain.locator("#prep-root .help").first.click()
    plain.locator("#tab-track").click()
    check("Stage" in plain.locator("#tk-step").inner_text(), "Track works for a petitioner", "Track broke for a petitioner")

    # Log out returns to the home page; the clerk then sees Clerk review only
    plain.locator("#logout").click()
    check(shown("#home") and not shown("#tab-track"), "Log out returns to the home page", "Log out did not return to the home page")
    plain.locator("[data-enter='clerk']").click()
    check("Court staff" in plain.locator("#si-t").inner_text(), "the clerk's sign-in page is titled for court staff", "the clerk's sign-in page has the wrong title")
    plain.locator("#si-go").click()
    check(shown("#tab-clerk") and not shown("#tab-prep") and not shown("#tab-track") and shown("#clerk-root"), "a clerk sees Clerk review, not the petitioner's tabs", "a clerk sees the wrong tabs")

    # Dashboard: this session's counts from the petitioner's visit above, and labeled sample figures
    plain.locator("#tab-dash").click()
    sample = plain.locator("#dash-root .dz-view").inner_text()
    check(plain.locator("#dash-root .dz-view").get_attribute("data-mode") == "sample" and "MADE UP" in sample.upper() and "no real filing" in sample, "the dashboard opens on sample figures and says they are made up", "the sample view is not labeled as made up")
    check(plain.locator("#dash-root svg.dz-svg polyline.dz-line").count() == 2 and plain.locator("#dash-root .dz-spark").count() == 3, "it draws a two-line chart of the weeks and a small trend line on three tiles", "the line chart or the tile trend lines are missing")
    check(plain.locator("#dash-root .dz-split").count() == 2 and plain.locator("#dash-root .dz-cols").count() == 2 and plain.locator("#dash-root .dz-steps li").count() == 7, "it draws two split bars, two column charts and the seven steps where filers stop", "a chart is missing from the sample view")
    shown_total = plain.locator("#dash-root .dz-tile .dz-v").first.inner_text()
    table_total = plain.evaluate("Array.from(document.querySelectorAll('#dash-root .dz-chart.wide .dz-nums tbody tr')).reduce((a, r) => a + Number(r.children[1].textContent), 0)")
    check(shown_total == "128" and table_total == 128, "the headline count equals the sum of the weekly numbers in the table (128)", "the headline %s does not match the weekly table's sum %s" % (shown_total, table_total))
    plain.locator("#dash-root .dz-hit").nth(5).hover()
    check("Week 6" in plain.locator("#dash-root .dz-tip").inner_text(), "hovering a week shows its numbers", "the hover label did not show the week")
    over = plain.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
    check(not over, "the sample view has no sideways scroll", "the sample view scrolls sideways")
    plain.locator("#dash-root [data-dz='session']").click()
    live = plain.locator("#dash-root .dz-view").inner_text()
    tiles = dict((t.locator(".dz-l").inner_text(), t.locator(".dz-v").inner_text()) for t in plain.locator("#dash-root .dz-tile").all())
    check("COUNTED HERE" in live.upper() and "128" not in live, "This session shows only what was counted in this tab", "the session view is not labeled or shows sample figures")
    check(tiles.get("“I don’t know yet” answers") == "1" and tiles.get("times Back was pressed") == "1" and tiles.get("times a help button was opened") == "1", "the dashboard counted one I don't know yet, one Back and one help button", "the dashboard's counts are wrong: %s" % tiles)
    check(tiles.get("spent on the petition", "0 sec") != "0 sec" and tiles.get("petitions sent") == "0", "it counted time on the petition and no petition sent", "time or petitions sent are wrong: %s" % tiles)
    check("Getting started" in live and "Which Indiana county" in live, "the session charts name parts and questions, not answers", "the session charts are missing part or question names: %s" % live[:200])
    plain.locator("#logout").click()
    check(shown("#home"), "the clerk's Log out returns to the home page", "the clerk's Log out did not return home")
    for w in (390, 820):
        plain.set_viewport_size({"width": w, "height": 900})
        over = plain.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
        check(not over, "the home page has no sideways scroll at %d px" % w, "the home page scrolls sideways at %d px" % w)
    plain.close()

    if errors:
        fault("page errors: " + " | ".join(sorted(set(errors))[:3]))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
