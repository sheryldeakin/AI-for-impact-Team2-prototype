"""Types into the fields that know their kind of answer, on the built page.

    python -I tests/inputs_page.py [chrome path]

The county can be typed or picked from all 92 and is tidied; a county that is not one gets a note
and does not block; a phone number is tidied; a note appearing does not move the Next button; the
home address is five boxes, the State box offers the states, and a short ZIP code gets a note that
does not block; the quick choices for the best times add to and take from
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


def restart(pg):
    """Back to the first question: the petition now asks the people and what happened first and the county last, so a
    question the walk has already passed is reached again from the start."""
    pg.locator("[data-restart]").click()
    pg.locator(NEXT).click()


def go_to(pg, words):
    for _ in range(90):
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
        check(len(opts) == 11 and opts[0] == "Any court in this county" and "Allen Superior Court 9" in opts and "Allen Circuit Court" in opts, "Allen County offers 'Any court in this county' first, then its circuit court and nine superior courts", "Allen County offered: %s" % opts)
        pg.fill("#prep-root input[data-as='court']", "Any court in this county")
        pg.keyboard.press("Tab")
        check(pg.locator("#prep-root .fmt").first.inner_text().strip() == "" and pg.locator("#prep-root input[data-as='court']").input_value() == "Any court in this county", "'Any court in this county' is kept as typed and draws no note", "'Any court in this county' drew a note or was changed: %r" % pg.locator("#prep-root .fmt").first.inner_text())
        pg.fill("#prep-root input[data-as='court']", "")
        check(pg.locator("#prep-root [data-nav='skip']").count() == 1, "and the court question can be skipped", "the court question cannot be skipped")

    # The home address is five answers: the State box offers the state list, a short ZIP code gets a note and never blocks.
    # The respondent's acts are asked in the filer's own voice, like the later list of acts.
    restart(pg)
    if go_to(pg, "Which of these has the respondent done"):
        labels = pg.locator("#prep-root .card.step label").all_inner_texts()
        joined = " | ".join(labels)
        check("Hurt me, tried to hurt me, or threatened to" in joined and "Made me afraid" in joined and "about me more than once when I did not want it" in joined, "the first list of acts is worded in the first person", "the first list of acts is not in the first person: " + joined[:200])
        check(" you" not in joined, "no option of the first list says you", "an option of the first list still says you: " + joined[:200])

    if go_to(pg, "What is your home address"):
        n = pg.locator("#prep-root input[type=text], #prep-root textarea").count()
        check(n == 5, "the home address step shows five boxes", "the home address step shows %s boxes" % n)
        st = "#prep-root input[data-f='phomeState']"
        n = pg.evaluate("(function () { var f = document.querySelector(\"#prep-root input[data-f='phomeState']\"); var l = f && document.getElementById(f.getAttribute('list')); return l ? l.options.length : 0; })()")
        check(pg.locator(st).count() == 1 and n == 51, "the State box offers the 51 states", "the State box offered %s states" % n)
        z = "#prep-root input[data-f='phomeZip']"
        pg.fill(z, "4680")
        pg.keyboard.press("Tab")
        check("A ZIP code has 5 digits." in note(pg, z), "a ZIP code typed as 4680 gets a note", "no note for 4680: " + note(pg, z))
        check(pg.locator(NEXT).is_enabled(), "and Next still works", "the ZIP note blocked Next")
        pg.fill(z, "46802")
        pg.keyboard.press("Tab")
        check(note(pg, z) == "", "46802 gets no note", "46802 got a note: " + note(pg, z))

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

    # Where the respondent can be found: one multi-line box that says more than one place can be listed.
    restart(pg)
    if go_to(pg, "Where do they work"):
        rp = pg.locator("#prep-root textarea[data-f='rplaces']")
        check(rp.count() == 1, "the usual places question is a multi-line box", "the usual places question is not a textarea")
        check("more than one place, one per line" in pg.locator("#prep-root .card.step").inner_text(), "its help line says more than one place can be listed, one per line", "its help line does not say more than one place can be listed")
        rp.fill("Work\nGym")
        check(rp.input_value() == "Work\nGym", "two places can be typed on two lines", "the box lost its second line: %r" % rp.input_value())

    # Places to stay away from: a list, each place with a kind and the five address boxes.
    if go_to(pg, "What are you asking the court to order"):
        pg.locator("#prep-root input[type=checkbox][data-pick='stayaway']").check()
        pg.locator(NEXT).click()
    if go_to(pg, "Which places should they stay away from"):
        recs = pg.locator("#prep-root fieldset.rec")
        check(recs.count() == 1 and recs.first.locator("input[type=text]").count() == 5 and recs.first.locator("input[type=radio]").count() == 4, "the first place is there with a kind and five address boxes", "the first place is not drawn as a kind and five boxes (%s places)" % recs.count())
        pg.fill("#prep-root input[data-f='stayPlace.stayAddrStreet'][data-rec='0']", "1 Elm St")
        pg.locator("#prep-root [data-add='stayPlace']").click()
        recs = pg.locator("#prep-root fieldset.rec")
        check(recs.count() == 2 and "Place 2" in recs.nth(1).inner_text(), "Add another place adds a second place", "Add another place left %s places" % recs.count())
        check(recs.nth(1).locator("input[type=text]").count() == 5 and recs.nth(1).locator("input[type=radio]").count() == 4, "the second place has its own kind and five boxes", "the second place is not a kind and five boxes")
        check(pg.input_value("#prep-root input[data-f='stayPlace.stayAddrStreet'][data-rec='0']") == "1 Elm St", "and the first place keeps what was typed", "the first place lost its street")
        recs.nth(0).locator("input[type=radio]").nth(0).check()
        recs.nth(1).locator("input[type=radio]").nth(1).check()
        kinds = pg.evaluate("Array.from(document.querySelectorAll('#prep-root input[type=radio]:checked')).map(function (x) { return x.getAttribute('data-rec') + ':' + x.getAttribute('data-pick'); })")
        check(kinds == ["0:residence", "1:school"], "the two places hold different kinds", "the kinds were %r" % kinds)
        st = pg.locator("#prep-root input[data-f='stayPlace.stayAddrState'][data-rec='1']")
        n = pg.evaluate("(function () { var f = document.querySelector(\"#prep-root input[data-f='stayPlace.stayAddrState'][data-rec='1']\"); var l = f && document.getElementById(f.getAttribute('list')); return l ? l.options.length : 0; })()")
        check(st.count() == 1 and n == 51, "the second place's State box offers the 51 states", "the second place's State box offered %s states" % n)
        z = "#prep-root input[data-f='stayPlace.stayAddrZip'][data-rec='1']"
        pg.fill(z, "4680")
        pg.keyboard.press("Tab")
        check("A ZIP code has 5 digits." in note(pg, z), "a short ZIP code in the second place gets a note", "no ZIP note in the second place: " + note(pg, z))
        check(pg.locator(NEXT).is_enabled(), "and Next still works", "the second place's ZIP note blocked Next")

    check(not errors, "no script errors", "script errors: " + "; ".join(errors[:3]))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
