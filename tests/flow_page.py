"""Walk the whole flow a visitor is meant to take, and print one line per fault.

    python -I tests/flow_page.py [chrome path]

Intake, then Track, then Clerk review: open the filing, return it for correction with a
reason and a fix-by date, see the tracker move and the messages go out, fix it as the filer,
accept it as the clerk, then step the court-system events to "The order is in effect". Also checks
that a "What is this?" answer holds one quotation and offers follow-up questions, and that no
message sent along the way names the case type or states a status in a text or a call.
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
BANNED = ["protection", "protective", "petition", "respondent", "abuse", "violence", "harass", "stalk", "restrain", "domestic", "victim", "judge", "hearing", "granted", "denied"]


def fault(msg):
    faults.append(msg)
    print("FAIL  " + msg)


def ok(msg):
    print("ok    " + msg)


def stage_text(pg):
    # text_content, not inner_text: the stage line is drawn in capitals by the stylesheet
    return pg.locator("#tk-step").text_content()


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(PAGE)
    pg.wait_for_timeout(500)

    # Intake: answer everything the quick way, which picks "Yes" and then "Email" for notifications
    for _ in range(120):
        for t in pg.locator("#prep-root input[type=text], #prep-root textarea").all():
            t.fill("x")
        for c in pg.locator("#prep-root input[type=checkbox]").all():
            if not c.is_checked():
                c.check()
        if pg.locator("#prep-root input[type=radio]").count():
            pg.locator("#prep-root input[type=radio]").first.check()
            # choosing "I know the exact date" for an incident shows its date box, which also needs an answer
            for t in pg.locator("#prep-root input[type=text]").all():
                if not t.input_value():
                    t.fill("x")
        if not pg.locator("#prep-root [data-nav='next']").count():
            break
        pg.locator("#prep-root [data-nav='next']").click()
    pg.locator("#prep-root [data-nav='submit']").click()
    pg.wait_for_timeout(300)
    if "Stage 1 of 7" in stage_text(pg):
        ok("intake submitted and Track opened on stage 1 of 7 (sent to the clerk)")
    else:
        fault("after submit Track shows: " + stage_text(pg))
    # The rail shows exactly the seven shown stages, in order, and no stage name says judge
    SEVEN = ["Sent to the clerk", "The clerk is checking it", "The clerk needs something from you", "With the court",
             "The court has decided", "The order is being delivered", "The order is in effect"]
    rail = [t.strip() for t in pg.locator("#segs .lab-t").all_text_contents()]
    if rail == SEVEN:
        ok("the rail shows exactly the seven stage names, in order")
    else:
        fault("the rail shows: %r" % rail)
    # internal stage 2 (waiting to be opened) sits in shown stage 1, which is the current one
    cur = pg.locator("#segs li.seg.current button").get_attribute("data-seg")
    if cur == "1" and "Waiting to be opened" in pg.locator("#detail").inner_text():
        ok("a filing at internal stage 2 shows shown stage 1 as current, with both parts under it")
    else:
        fault("at internal stage 2 the current shown stage is %s" % cur)
    for sc in ("returned", "judge", "inforce"):
        pg.select_option("#scenario", sc)
        for n in range(1, 8):
            pg.locator("#view-track [data-seg='%d']" % n).click()
            names = " ".join([pg.locator("#tk-name").inner_text(), " ".join(pg.locator("#segs .lab-t").all_text_contents()),
                              " ".join(pg.locator("#detail h2, #detail h3").all_text_contents())])
            if "judge" in names.lower():
                fault("a stage name or subheading says judge (%s, stage %d): %s" % (sc, n, names))
    ok("no stage name or subheading on Track says judge, in all three synthetic filings")
    # internal stage 6 has no clerk button, so draw a filing there: shown stage 4, with the correction deadline
    pg.evaluate("""() => {
        TRACKER_DATA.SCEN.t6 = {num: "49D02-2611-PO-009999", current: 6, events: [
          ["U01", "2026-11-02T09:14"], ["U11", "2026-11-03T15:31"], ["U14", "2026-11-04T09:10"]]};
        var o = document.createElement("option"); o.value = "t6"; o.textContent = "t6"; document.getElementById("scenario").appendChild(o);
    }""")
    pg.select_option("#scenario", "t6")
    cur = pg.locator("#segs li.seg.current button").get_attribute("data-seg")
    detail = pg.locator("#detail").inner_text()
    if cur == "4" and pg.locator("#tk-name").inner_text() == "With the court" and "Stage 4 of 7" in stage_text(pg) \
            and "Three business days" in detail and "A correction is needed" in detail:
        ok("a filing at internal stage 6 shows shown stage 4, With the court, with the correction deadline")
    else:
        fault("at internal stage 6: current %s, name %s, step %s" % (cur, pg.locator("#tk-name").inner_text(), stage_text(pg)))
    if pg.locator("#g-sub").inner_text() == "Stage 4 of 7 · With the court":
        ok("the status line reads Stage 4 of 7 · With the court")
    else:
        fault("status line: " + pg.locator("#g-sub").inner_text())
    pg.select_option("#scenario", "mine")
    if pg.locator("#filer-extras").is_visible():
        ok("the filer's channel choices and message list are on Track")
    else:
        fault("no channel choices on Track after submitting")
    sent = pg.locator("#filer-extras .ob li").count()
    if sent >= 1:
        ok("a message went out on submit (%d)" % sent)
    else:
        fault("no message sent on submit although the intake chose email")

    # Clerk: open, return with a reason and a date
    pg.locator("#tab-clerk").click()
    pg.locator("#clerk-root [data-act='open']").click()
    reject = pg.locator("#clerk-root button", has_text="Reject")
    if reject.count() == 1 and reject.is_disabled() and pg.locator("#clerk-root .sw input").is_disabled():
        ok("Reject and the note for the judge are shown but cannot be used")
    else:
        fault("Reject or the note for the judge can be used, or is missing")
    if "found nothing missing" in pg.locator("#clerk-root .chk").inner_text():
        ok("a fully answered petition has nothing flagged by the automatic check")
    else:
        fault("the automatic check flagged a fully answered petition")
    pg.locator("#clerk-root [data-act='return']").click()
    if not pg.locator("#clerk-root [data-act='send-return']").is_disabled():
        fault("Send return notice is enabled before anything is ticked and a date is given")
    pg.locator("#clerk-root input[data-manual='0']").check()
    pg.locator("#rf-date").fill("2026-11-12")
    if pg.locator("#clerk-root [data-act='send-return']").is_disabled():
        fault("Send return notice stays disabled with a reason and a date")
    body = pg.locator("#clerk-root .pv").inner_text()
    if "Thursday 12 November 2026" not in body:
        fault("the message preview does not carry the clerk's fix-by date")
    else:
        ok("the preview shows the typed fix-by date, not a computed one")
    pg.locator("#clerk-root [data-act='send-return']").click()
    if "Returned. Waiting for the filer" in pg.locator("#clerk-root").inner_text():
        ok("clerk sees the filing as returned")
    else:
        fault("clerk view did not move to returned")

    # Filer: the tracker moved, with the reason and the date, and a message arrived
    pg.locator("#tab-track").click()
    if "Stage 3 of 7" in stage_text(pg) and "Thursday 12 November 2026" in pg.locator("#tk-fix").inner_text():
        ok("Track moved to stage 3 of 7 with the fix-by date from the notice")
    else:
        fault("Track after return: %s / %s" % (stage_text(pg), pg.locator("#tk-fix").inner_text()))
    if "One page could not be opened" in pg.locator("#detail").inner_text():
        ok("Track shows the reason the clerk gave")
    else:
        fault("Track does not show the return reason")
    if "needs a correction by Thursday 12 November 2026" in pg.locator("#filer-extras").inner_text():
        ok("the return email carries the date")
    else:
        fault("no return email with the date in Messages sent to you")

    # Filer fixes it
    pg.locator("#filer-extras [data-fix]").click()
    if "Counted as filed on the original date" in pg.locator("#detail").inner_text():
        ok("fixing it is recorded with the original filing date")
    else:
        fault("the fix is not shown on Track")

    # Clerk accepts, then the court-system events
    pg.locator("#tab-clerk").click()
    if "The filer sent a fixed document" not in pg.locator("#clerk-root").inner_text():
        fault("clerk view does not show the fixed document")
    pg.locator("#clerk-root [data-act='pass']").click()
    pg.locator("#tab-track").click()
    if "Stage 4 of 7" in stage_text(pg) and pg.locator("#tk-name").inner_text() == "With the court":
        ok("accepting moved Track to stage 4 of 7, With the court")
    else:
        fault("after accept Track shows " + stage_text(pg))
    pg.locator("#tab-clerk").click()
    if pg.locator("#clerk-root .strip-st").inner_text().strip() == "With the court":
        ok("the clerk's side shows the same stage name for the same filing")
    else:
        fault("clerk stage name: " + pg.locator("#clerk-root .strip-st").inner_text())
    for label in ["Judge granted without a hearing", "Order sent to the petitioner", "Recorded in the state registry", "Waiting for law enforcement", "Delivered to the other person"]:
        btn = pg.locator("#clerk-root button", has_text=label)
        if not btn.count():
            fault("no court-system button: " + label)
            break
        btn.first.click()
    pg.locator("#tab-track").click()
    if "Stage 7 of 7" in stage_text(pg):
        ok("stepping the court events reached stage 7 of 7, the order is in effect")
    else:
        fault("final stage is " + stage_text(pg))

    # Every message sent along the way
    msgs = pg.locator("#filer-extras .ob li").all()
    bad = 0
    for li in msgs:
        t = li.inner_text().lower()
        head = t.split("\n")[0]
        for w in BANNED:
            if w in t:
                fault("a sent message contains " + w + ": " + t[:80])
                bad += 1
        if head.startswith("text") or head.startswith("phone"):
            for w in ["correction", "accepted", "returned", "fix by"]:
                if w in t:
                    fault("a text or call states a status (%s)" % w)
                    bad += 1
    ok("%d messages checked for banned words and statuses, %d problems" % (len(msgs), bad))

    # Sample filing: the automatic check lists what is missing, and the ticks decide what the filer sees
    s = b.new_page(viewport={"width": 1400, "height": 1000})
    s.goto(PAGE)
    s.wait_for_timeout(400)
    s.locator("#tab-clerk").click()
    s.locator("#clerk-root [data-act='sample']").click()
    s.locator("#clerk-root [data-act='open']").click()
    if s.locator("#clerk-root input[data-flag]").count() == 2 and s.locator("#clerk-root input[data-flag]:checked").count() == 2:
        ok("the automatic check lists two missing items, both ticked")
    else:
        fault("the automatic check did not list two ticked items")
    if s.locator("#clerk-root .set, #clerk-root input[data-set]").count() == 0:
        ok("the clerk page has no per-message channel settings (the filer chooses how to be told)")
    else:
        fault("the clerk page still lets court staff choose message channels")
    s.locator("#clerk-root [data-act='return']").click()
    s.locator("#rf-date").fill("2026-11-12")
    s.locator("#clerk-root input[data-flag]").nth(1).uncheck()
    np = s.locator("#clerk-root .np").inner_text().lower()
    if "date of birth" in np and "current address" not in np:
        ok("unticking an item removes it from the notice preview")
    else:
        fault("the notice preview does not follow the ticks: " + np[:120])
    s.locator("#clerk-root [data-act='send-return']").click()
    s.locator("#tab-track").click()
    d = s.locator("#detail").inner_text().lower()
    if "stage 3 of 7" in s.locator("#tk-step").inner_text().lower() and "date of birth" in d and "current address" not in d:
        ok("Track moved on and lists only the ticked item")
    else:
        fault("Track after the sample return: " + d[:120])
    sent = s.locator("#filer-extras").inner_text().lower()
    check_sent = "date of birth" not in sent
    ok("no sent message lists what to fix") if check_sent else fault("a sent message lists what to fix")
    s.close()

    # One quotation per answer, with follow-up questions
    pg.select_option("#scenario", "returned")
    pg.locator("#detail button.help").first.click()
    pg.wait_for_timeout(800)
    bub = pg.locator("#log .bub").last
    n_quotes = bub.locator(".qc").count()
    chips = bub.locator("button.chip").count()
    if n_quotes == 1 and chips >= 1:
        ok("a What is this? answer holds one quotation and %d follow-up question(s)" % chips)
    else:
        fault("What is this? answer has %d quotations and %d follow-ups" % (n_quotes, chips))
    pg.locator("#log .bub").last.locator("button.chip", has_text="More from the documents").click()
    pg.wait_for_timeout(800)
    if pg.locator("#log .bub").last.locator(".qc").count() >= 1:
        ok("the follow-up shows the other quotations")
    else:
        fault("More from the documents showed nothing")

    # The guide in the clerk view
    pg.locator("#tab-clerk").click()
    pg.locator("#draft").fill("When may a clerk reject a filing?")
    pg.locator("#draft").press("Enter")
    pg.wait_for_timeout(900)
    if "Trial Rule 88 says" in pg.locator("#log .bub").last.inner_text():
        ok("the guide answers a clerk question from Rule 88")
    else:
        fault("clerk-view guide answer: " + pg.locator("#log .bub").last.inner_text()[:80])
    pg.locator("#draft").fill("Should I return this filing?")
    pg.locator("#draft").press("Enter")
    pg.wait_for_timeout(900)
    if "can’t choose for you" in pg.locator("#log .bub").last.inner_text():
        ok("the guide refuses to decide a return")
    else:
        fault("the guide did not refuse to decide a return")

    if errors:
        fault("page errors: " + " | ".join(sorted(set(errors))[:4]))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
