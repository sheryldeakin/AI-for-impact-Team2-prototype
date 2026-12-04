"""Three states of a question with no firm answer are kept apart, on the built page.

    python -I tests/unsure_page.py [chrome path]

"Not sure" (answered, and ticked "I'm not sure about this answer"), "I don't know yet" (no answer, said so) and
left blank (no answer, nothing said). Checks: the tick is on a question and not on the opening or review pages;
ticking it never blocks Next and is remembered when coming back; an optional question offers "I don't know yet"
beside "Skip for now"; the review lists the three groups separately, each question in exactly the right one,
each with a way back; unticking removes it from the review; the list handed to the clerk says which was which.
Exit 1 on any fault.
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(HERE, "..", "indiana-filing.html").replace("\\", "/"))
PAGE += ("&" if "?" in PAGE else "?") + "controls=1"
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
NEXT = "#prep-root [data-nav='next']"
faults = []


def check(cond, good, bad):
    print(("ok    " if cond else "FAIL  ") + (good if cond else bad))
    if not cond:
        faults.append(bad)


def title(pg):
    return pg.locator("#st-t").inner_text()


def advance(pg):
    nxt = pg.locator(NEXT)
    if nxt.count() and nxt.is_enabled():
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
        pg.locator("#prep-root textarea, #prep-root input[type=text]").first.fill("x")
    pg.locator(NEXT).click()


def go_to(pg, words):
    for _ in range(90):
        if words in title(pg):
            return True
        advance(pg)
    check(False, "", "never reached: " + words)
    return False


def group(pg, kind):
    g = pg.locator("#prep-root [data-rv='%s']" % kind)
    return g.inner_text() if g.count() else ""


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(PAGE)
    pg.wait_for_timeout(500)
    check(pg.locator("#prep-root [data-unsure]").count() == 0, "the opening page has no not-sure tick", "the opening page shows a not-sure tick")
    pg.locator(NEXT).click()

    # Left blank: an optional question skipped with nothing said. Since the magistrates' redesign (4 December 2026) the
    # public email comes before the county, so it is walked to first.
    go_to(pg, "Which email should be printed")
    pg.locator("#prep-root [data-nav='skip']").click()

    # Not sure: an answered question, ticked.
    go_to(pg, "Which Indiana county")
    pg.fill("#prep-root input[data-as='county']", "Allen")
    pg.keyboard.press("Tab")
    tick = pg.locator("#prep-root [data-unsure]")
    check(tick.count() == 1 and tick.inner_text().strip() == "I\u2019m not sure about this answer" and tick.get_attribute("aria-pressed") == "false", "a question offers the not-sure tick, unticked", "the county question has no not-sure tick")
    check(pg.locator("#prep-root input[data-unsure]").count() == 0, "the tick is not a checkbox, so it cannot be taken for an answer", "the not-sure tick is a checkbox among the answers")
    tick.click()
    check(tick.get_attribute("aria-pressed") == "true", "pressing it turns it on", "pressing the tick did not turn it on")
    check(pg.locator(NEXT).is_enabled(), "ticking not sure does not block Next", "ticking not sure blocked Next")
    pg.locator(NEXT).click()
    pg.locator("#prep-root [data-nav='back']").click()
    check(pg.locator("#prep-root [data-unsure]").get_attribute("aria-pressed") == "true" and pg.input_value("#prep-root input[data-as='county']") == "Allen", "coming back, the tick and the answer are both still there", "the tick or the answer was lost on coming back")

    # Don't know, on an optional question: said so, as opposed to skipped.
    go_to(pg, "Which court in that county")
    both = pg.locator("#prep-root [data-nav='skip']").count() == 1 and pg.locator("#prep-root [data-nav='unknown']").count() == 1
    check(both, "an optional question offers both Skip for now and I don't know yet", "an optional question does not offer both ways out")
    pg.locator("#prep-root [data-nav='unknown']").click()

    if go_to(pg, "Requirements not yet met"):
        check(pg.locator("#prep-root [data-unsure]").count() == 0, "the review page has no not-sure tick", "the review page shows a not-sure tick")
        us, dk, bl = group(pg, "unsure"), group(pg, "unknown"), group(pg, "blank")
        check("Which Indiana county" in us and "Which Indiana county" not in dk + bl, "the answer marked not sure is listed under not sure only", "the not-sure answer is in the wrong group: %r" % us[:120])
        check("Which court in that county" in dk and "Which court in that county" not in us + bl, "the question marked I don't know yet is listed under that only", "the don't-know question is in the wrong group")
        check("Which email should be printed" in bl and "Which email should be printed" not in us + dk, "the question skipped with nothing said is listed as left blank only", "the skipped question is in the wrong group")
        check(all(pg.locator("#prep-root [data-rv='%s'] [data-go]" % k).count() >= 1 for k in ("unsure", "unknown", "blank")), "each group has a way back to its questions", "a group has no way back")
        flags = pg.evaluate("(window.PREP_FLAGS ? window.PREP_FLAGS() : null)")
        if flags is not None:
            text = " | ".join(f["title"] + ": " + f["text"] for f in flags)
            check("marked the answer \u201cnot sure\u201d" in text and "\u201cI don\u2019t know yet\u201d" in text, "the list for the clerk says which answer was not sure and which was not known", "the clerk's list does not tell the states apart")
        pg.locator("#prep-root [data-rv='unsure'] [data-go]").first.click()
        pg.locator("#prep-root [data-unsure]").click()
        go_to(pg, "Requirements not yet met")
        check("Which Indiana county" not in group(pg, "unsure"), "unticking takes the answer off the not-sure list", "the answer stayed on the not-sure list after unticking")
        # Submitting: the page works out one word per page, with nothing typed in it, and does not send it in a test run.
        pg.locator("#prep-root [data-rv='unsure']").count()
        pg.locator(NEXT).click()
        if "Read your documents" in title(pg):
            pg.locator("#prep-root [data-nav='submit']").click()
            pg.wait_for_timeout(400)
            rows = pg.evaluate("window.LAST_PAGE_RESULTS") or []
            by = {r["step_id"]: r["result"] for r in rows}
            check(by.get("county") == "answered" and by.get("court") == "dont_know" and by.get("pubEmail") == "skipped", "on submit, each page gets its word: answered, don't know, skipped (county %s, court %s, public email %s)" % (by.get("county"), by.get("court"), by.get("pubEmail")), "the page results are wrong: %r" % {k: by.get(k) for k in ("county", "court", "pubEmail")})
            check("not_shown" in by.values() and all(set(r) == {"step_id", "result", "failed_check"} for r in rows), "questions that did not apply are marked not shown, and a row holds only a page id, a word and yes or no", "a row holds something else: %r" % rows[:1])
            check("Allen" not in pg.evaluate("JSON.stringify(window.LAST_PAGE_RESULTS)"), "nothing typed is in the page results", "a typed answer is in the page results")
            sent = pg.evaluate("window.LAST_PAGE_RESULTS_SENT") or {}
            check(sent.get("sent") is False, "nothing is sent to the database in a test run (%s)" % sent.get("why"), "the page sent results during a test run")
        else:
            check(False, "", "could not reach the documents step to submit: " + title(pg))
    pg.set_viewport_size({"width": 390, "height": 800})
    pg.wait_for_timeout(200)
    over = pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
    check(not over, "the review with its three groups fits a phone's width", "the review scrolls sideways on a phone")
    check(not errors, "no script errors", "script errors: " + "; ".join(errors[:3]))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
