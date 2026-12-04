"""Checks the defined-words layer in the built page.

    python -I tests/terms_page.py [chrome path]

The guide has a line at the top that says what the ? buttons are. A ? beside a defined word in an
answer opens the court's own sentence for it, with the document and page. A word with no definition
in the documents we hold says so and names who can answer. A glossary word cites the glossary. The
petition steps offer a "What does ... mean?" chip for words the step uses. Typing the question gets
the same answer as tapping. Exit 1 on any fault.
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


def last_bubble(pg):
    return pg.locator("#log .bub").last


def type_to_guide(pg, text):
    pg.locator("#draft").fill(text)
    pg.locator("#sendbtn").click()
    pg.wait_for_timeout(900)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page(viewport={"width": 1400, "height": 1000})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto(PAGE)
    pg.wait_for_timeout(500)

    hint = pg.locator(".g-hint").inner_text()
    check("definition" in hint and "underlined" in hint, "the guide says what the bold underlined words are", "the guide has no line about the bold underlined words")

    # A petition step offers a chip for a word it uses, and the chip answers with the court's sentence.
    pg.locator("#prep-root [data-nav='next']").click()
    pg.locator("#prep-root input[type=text], #prep-root textarea").first.fill("Marion")
    # Walk forward until a step offers a term chip (the respondent steps do).
    found = None
    for _ in range(14):
        tc = pg.locator("#prep-root .help", has_text="What does")
        if tc.count():
            found = tc.first
            break
        nx = pg.locator("#prep-root [data-nav='next']").first
        if nx.is_disabled():
            r = pg.locator("#prep-root input[type=radio], #prep-root input[type=checkbox]")
            if r.count():
                r.first.check()
            else:
                f = (pg.locator("#prep-root textarea") if pg.locator("#prep-root textarea").count() else pg.locator("#prep-root input[type=text], #prep-root input[type=date], #prep-root input:not([type])")).first
                try:
                    f.fill("x")
                except Exception:
                    f.fill("2026-01-01")
        nx.click()
    check(found is not None, "a petition step offers a 'What does ... mean?' chip", "no petition step offered a 'What does ... mean?' chip")
    if found is not None:
        label = found.inner_text()
        found.click()
        pg.wait_for_timeout(900)
        bub = last_bubble(pg)
        check(bub.locator(".qc").count() >= 1 and bub.locator(".qc a").count() >= 1, "the chip '%s' answers with a quotation and a link" % label.strip(), "the term chip gave no quotation with a link")

    # A ? beside a defined word inside an answer opens that word's definition.
    pg.locator("#prep-root [data-nav='back']").click()
    type_to_guide(pg, "Do I need their correct name?")
    tq = last_bubble(pg).locator(".tq")
    check(tq.count() >= 1, "an answer marks a defined word", "no word was marked in an answer that names the respondent")
    if tq.count():
        style = tq.first.evaluate("e => { const s = getComputedStyle(e); return s.textDecorationLine + '|' + s.fontWeight; }")
        check("underline" in style and int(style.split("|")[1]) >= 600, "a marked word is underlined and bold", "a marked word is not underlined and bold: " + style)
    if tq.count():
        t0 = tq.first.get_attribute("data-term")
        tq.first.click()
        pg.wait_for_timeout(900)
        bub = last_bubble(pg)
        txt = bub.inner_text()
        check(("called the" in txt or "means" in txt or "is called" in txt) and bub.locator(".qc a").count() >= 1,
              "tapping the ? for '%s' shows the court's sentence with its document and page" % t0, "tapping the ? did not show a definition: " + txt[:80])

    # Ex parte has two court sentences.
    type_to_guide(pg, "what does ex parte mean")
    bub = last_bubble(pg)
    check("one-sided" in bub.inner_text() and bub.locator(".qc").count() == 2, "typing 'what does ex parte mean' shows both court sentences", "ex parte answer was wrong: " + bub.inner_text()[:80])

    # A glossary word cites the glossary.
    type_to_guide(pg, "what is an affidavit")
    bub = last_bubble(pg)
    cl = bub.locator(".qc .cite a").first if bub.locator(".qc .cite a").count() else None
    cite = (cl.get_attribute("title") or "") if cl else ""
    check("sworn" in bub.inner_text() and "glossary" in cite.lower(), "a glossary word cites the Indiana glossary", "affidavit answer did not cite the glossary: " + cite)
    shown_text = cl.inner_text() if cl else ""
    full_text = cl.text_content() if cl else ""
    href = (cl.get_attribute("href") or "") if cl else ""
    check(shown_text.startswith("Where this comes from") and cite and cite in full_text and href.startswith("http") and cl.get_attribute("target") == "_blank",
          "a citation in the guide reads 'Where this comes from', carries the form and page in its title and hidden text, and keeps its link", "the guide citation is wrong: %r %r %r" % (shown_text, full_text, cite))

    # A word with no definition says so and lists who can answer.
    type_to_guide(pg, "what does hearing mean")
    bub = last_bubble(pg)
    check("don’t define this word" in bub.inner_text() and bub.locator(".contact").count() >= 1, "a word with no court definition says so and names who can answer", "hearing answer was wrong: " + bub.inner_text()[:80])

    # A choice about a defined word is still refused, not defined.
    type_to_guide(pg, "should I name the respondent")
    check("can’t choose for you" in last_bubble(pg).inner_text(), "a request to choose is still refused", "a request to choose was not refused")

    # Layout on a phone.
    m = b.new_page(viewport={"width": 390, "height": 800})
    m.goto(PAGE)
    m.wait_for_timeout(500)
    wide = m.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
    check(not wide, "no sideways scroll at 390 px", "the page scrolls sideways at 390 px")

    check(not errors, "no console or page errors", "console or page errors: " + "; ".join(errors[:3]))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
