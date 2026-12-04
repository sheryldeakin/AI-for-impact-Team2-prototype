"""Types into the fields that know their kind of answer, on the built page.

    python -I tests/inputs_page.py [chrome path]

The county can be typed or picked from all 92 and is tidied; a county that is not one gets a note
and does not block; a phone number is tidied; a note appearing does not move the Next button; the
tidied address is offered while the person is still in the field, is applied only when chosen,
and is not offered again once refused; the quick choices for the best times add to and take from
what is typed; the private email is compared with the public one; no field of a known kind lets
the browser offer saved answers. Exit 1 on any fault.
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(HERE, "..", "indiana-filing.html").replace("\\", "/"))
PAGE += ("&" if "?" in PAGE else "?") + "controls=1"
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
faults = []
NEXT = "#prep-root [data-nav='next']"


def check(cond, good, bad):
    if cond:
        print("ok    " + good)
    else:
        faults.append(bad)
        print("FAIL  " + bad)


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
    for _ in range(40):
        if words in title(pg):
            return True
        advance(pg)
    faults.append("never reached the question: " + words)
    print("FAIL  never reached the question: " + words)
    return False


def note(pg, sel):
    return pg.locator(sel).locator("xpath=ancestor::div[contains(@class,'fld')][1]").locator(".fmt").inner_text().strip()


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(PAGE)
    pg.wait_for_timeout(500)
    pg.locator(NEXT).click()

    # The county: typed or picked, tidied, noted, never blocking.
    if go_to(pg, "Which Indiana county"):
        c = "#prep-root input[data-as='county']"
        check(pg.locator(c).count() == 1, "the county field knows its kind", "the county field has no kind")
        n = pg.evaluate("document.getElementById(document.querySelector(\"#prep-root input[data-as='county']\").getAttribute('list')).options.length")
        check(n == 92, "the county list offers all 92 counties", "the county list offers %s counties" % n)
        pg.fill(c, "marion county")
        pg.keyboard.press("Tab")
        check(pg.input_value(c) == "Marion", "“marion county” is kept as “Marion”", "the county was kept as %r" % pg.input_value(c))
        check(note(pg, c) == "", "a real county gets no note", "a real county got a note: " + note(pg, c))
        pg.fill(c, "Marian")
        pg.keyboard.press("Tab")
        check("not the name of an Indiana county" in note(pg, c), "a county that is not one gets a note", "no note for a county that is not one")
        check(pg.input_value(c) == "Marian", "and is kept as typed", "a county that is not one was changed")
        check(pg.locator(NEXT).is_enabled(), "and Next still works: a note does not block", "a note blocked Next")
        pg.fill(c, "Marion")
        check(note(pg, c) == "", "the note goes as soon as the answer is changed", "the note stayed while the answer was changed")

    # The courts offered are the ones in the county just given, and the question can be skipped.
    if "Which Indiana county" in title(pg):
        pg.fill("#prep-root input[data-as='county']", "allen")
        pg.keyboard.press("Tab")
        pg.locator(NEXT).click()
        check("Which court" in title(pg), "the court question follows the county", "after the county came: " + title(pg))
        opts = pg.evaluate("(function () { var f = document.querySelector(\"#prep-root input[data-as='court']\"); var l = f && document.getElementById(f.getAttribute('list')); return l ? Array.from(l.options).map(function (o) { return o.value; }) : []; })()")
        check(len(opts) == 10 and "Allen Superior Court 9" in opts and "Allen Circuit Court" in opts, "Allen County offers its circuit court and nine superior courts", "Allen County offered: %s" % opts)
        check(pg.locator("#prep-root [data-nav='skip']").count() == 1, "and the court question can be skipped", "the court question cannot be skipped")

    # The home address: the tidied form is offered, not applied.
    if go_to(pg, "What is your home address"):
        t = "#prep-root textarea[data-as='address']"
        pg.locator(t).click()
        pg.keyboard.type("1 main st, indianapolis, in 46204")
        check(pg.locator("#prep-root .fmt-offer").count() == 0, "nothing is offered while the address is being typed", "an offer appeared while typing")
        pg.wait_for_timeout(1600)
        check(pg.locator("#prep-root .fmt-offer").count() == 1 and "Indianapolis, IN 46204" in pg.locator("#prep-root .fmt-offer-a").inner_text(), "the tidied address is offered once typing stops", "no tidied address was offered")
        check(pg.input_value(t) == "1 main st, indianapolis, in 46204", "and nothing is changed until it is chosen", "the address was changed without being chosen")
        pg.locator("[data-usefmt]").click()
        check(pg.input_value(t) == "1 Main St\nIndianapolis, IN 46204", "“Use this” puts the tidied address in", "“Use this” left %r" % pg.input_value(t))
        check(pg.locator("#prep-root .fmt-offer").count() == 0, "and the offer goes", "the offer stayed after it was used")
        pg.fill(t, "the blue house past the church, gary")
        pg.wait_for_timeout(1600)
        if pg.locator("[data-keepfmt]").count():
            pg.locator("[data-keepfmt]").click()
        check(pg.input_value(t) == "the blue house past the church, gary", "“Keep what I typed” leaves the address alone", "“Keep what I typed” changed the address")
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(200)
        check(pg.locator("#prep-root .fmt-offer").count() == 0, "and it is not offered again", "the offer came back after it was refused")
        check("no ZIP code" in note(pg, t), "an address with no ZIP code says so", "no note for a missing ZIP code: " + note(pg, t))
        check(pg.locator(NEXT).is_enabled(), "and Next still works", "the address note blocked Next")

    # The two emails are compared.
    if go_to(pg, "Which email should be printed"):
        pg.fill("#prep-root input[data-as='email']", "ann@example.com")
        pg.locator(NEXT).click()
    if go_to(pg, "reach you privately"):
        e = "#prep-root input[data-as='email']"
        pg.fill(e, "ann.example.com")
        pg.keyboard.press("Tab")
        check("looks like" in note(pg, e), "an email with no @ gets a note", "no note for an email with no @")
        pg.fill(e, "Ann@Example.com")
        pg.keyboard.press("Tab")
        check("same email" in note(pg, e), "the private email is compared with the public one", "the same email twice drew no note: " + note(pg, e))
        pg.fill(e, "ann.private@example.com")
        pg.keyboard.press("Tab")
        check(note(pg, e) == "", "a different private email gets no note", "a different private email got a note")

    # Phones and best times.
    if go_to(pg, "Which phone numbers"):
        cell = "#prep-root input[data-f='pcell']"
        pg.fill(cell, "555-0100")
        # Its place on the page, not in the window: moving to the next field can scroll the window.
        where = "(function () { var b = document.querySelector(\"#prep-root [data-nav='next']\"); return b.getBoundingClientRect().top + window.scrollY; })()"
        top = pg.evaluate(where)  # measured once the question counts as answered, before the note
        pg.keyboard.press("Tab")
        check("has 7" in note(pg, cell), "a short phone number says how many digits it has", "no note for a short phone number")
        moved = pg.evaluate(where) - top
        check(abs(moved) < 1, "a note appearing does not move the Next button", "the Next button moved %.0f px when a note appeared" % moved)
        pg.fill(cell, "3175550100")
        pg.keyboard.press("Tab")
        check(pg.input_value(cell) == "(317) 555-0100", "a phone number is tidied", "the phone number was kept as %r" % pg.input_value(cell))
        times = "#prep-root input[data-as='times']"
        pg.locator("[data-timepick='Mornings']").click()
        pg.locator("[data-timepick='Weekends']").click()
        check(pg.input_value(times) == "Mornings, Weekends", "the quick choices write into the field", "the quick choices left %r" % pg.input_value(times))
        check(pg.locator("[data-timepick='Mornings']").get_attribute("aria-pressed") == "true", "a chosen quick choice says it is pressed", "a chosen quick choice does not say it is pressed")
        pg.locator("[data-timepick='Mornings']").click()
        check(pg.input_value(times) == "Weekends", "choosing one again takes it out", "choosing again left %r" % pg.input_value(times))
        pg.fill(times, "Weekends, after 5pm")
        check(pg.input_value(times) == "Weekends, after 5pm", "and the field can still be typed in", "the times field could not be typed in")
        answers = pg.evaluate("Array.from(document.querySelectorAll('#prep-root [data-as]')).filter(function (x) { return x.getAttribute('autocomplete') !== 'off'; }).length")
        check(answers == 0, "no field of a known kind lets the browser offer saved answers", "%s fields let the browser offer saved answers" % answers)

    check(not errors, "no script errors", "script errors: " + "; ".join(errors[:3]))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
