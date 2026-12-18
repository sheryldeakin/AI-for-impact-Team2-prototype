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
    # The first page folds what is only good to have into one closed details.
    rm = pg.locator("#prep-root details.ready-more")
    check(rm.count() == 1 and rm.evaluate("d => !d.open"), "the good-to-have list is one details, closed at first",
          "the good-to-have list is not exactly one closed details")
    check(rm.locator("summary").inner_text().strip() == "Good to have, if you can get them (5)",
          "the summary reads 'Good to have, if you can get them (5)'", "the summary text or count is wrong: " + rm.locator("summary").inner_text())
    check(rm.locator("summary").bounding_box()["height"] >= 24, "the summary is at least 24px tall", "the summary is under 24px tall")
    check(pg.locator("#prep-root ul.ready li").count() == 1 and pg.locator("#prep-root ul.ready li").first.is_visible()
          and "Needed to file" in pg.locator("#prep-root ul.ready li").first.inner_text(),
          "the needed item is visible while the details is closed", "the needed item is not visible while the details is closed")
    check(not pg.locator("#prep-root ul.ready-rest li").first.is_visible(), "the good-to-have items are hidden while closed", "good-to-have items show while closed")
    pg.locator("#prep-root details.ready-more summary").click()
    check(rm.evaluate("d => d.open") and pg.locator("#prep-root ul.ready-rest li:visible").count() == 5
          and all("Good to have" in t for t in pg.locator("#prep-root ul.ready-rest li").all_inner_texts()),
          "opening it shows all five good-to-have items", "opening it does not show all five good-to-have items")
    check(pg.locator("#prep-root ul.ready-rest [data-q]").count() == 5, "each good-to-have item keeps its Why? button", "a good-to-have item lost its Why? button")
    pg.locator("#prep-root ul.ready-rest [data-q]").first.click()
    pg.wait_for_timeout(300)
    check(pg.locator("#prep-root details.ready-more").evaluate("d => d.open"), "the details is still open after a Why? press and redraw",
          "the details closed after a Why? press")
    pg.locator("#prep-root details.ready-more summary").click()
    pg.set_viewport_size({"width": 390, "height": 800})
    pg.wait_for_timeout(200)
    def above_next():
        return pg.locator(nxt).evaluate("n => n.getBoundingClientRect().top + window.scrollY")
    short = above_next()
    pg.locator("#prep-root details.ready-more summary").click()
    pg.wait_for_timeout(100)
    tall = above_next()
    check(short < tall, "at 390px the page above Next is shorter closed (%d) than open (%d)" % (short, tall),
          "at 390px closed is not shorter than open (%d vs %d)" % (short, tall))
    pg.locator("#prep-root details.ready-more summary").click()
    pg.set_viewport_size({"width": 1400, "height": 1000})
    pg.wait_for_timeout(200)
    pg.evaluate("window.scrollTo(0, 0)")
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

    # Since the magistrates' redesign (4 December 2026): the first question after Before you begin asks for the petitioner's name
    check(title(pg) == "What is your full legal name?", "the first question after Before you begin asks for the petitioner's name",
          "the first question after Before you begin is not the petitioner's name: " + title(pg))
    names = ["The people", "What happened", "What you are asking for", "How the court reaches you", "Where you are filing", "Sign and review"]
    labels = pg.locator(".phases button[data-phase]").evaluate_all("els => els.map(e => e.getAttribute('aria-label'))")
    check(len(labels) == 6 and all(lb.startswith("Part %d, %s," % (k + 1, names[k])) for k, lb in enumerate(labels)),
          "the bar of parts shows the six names in order: " + ", ".join(names), "the bar of parts is not the six names in order: %s" % labels)
    check(pg.locator(".kicker").inner_text().strip().lower() == "part 1 of 6" and pg.locator(".parts-n").inner_text().strip() == "The people",
          "the first question is in part 1, The people", "the first question is not in part 1: %s" % pg.locator(".kicker").inner_text())

    # Parts bar: six parts, the current one marked
    if pg.locator(".phases button[data-phase]").count() == 6:
        ok("the top bar has six parts")
    else:
        fault("the top bar does not have six parts")
    if pg.locator(".phases .ph.now").count() == 1:
        ok("the current part is marked")
    else:
        fault("the current part is not marked")
    if "step " not in pg.locator(".kicker").inner_text().lower() and " of 6" in pg.locator(".kicker").inner_text().lower():
        ok("the page shows the part, not a step count")
    else:
        fault("the page still shows a step count: " + pg.locator(".kicker").inner_text())

    # Walk to the reason step: illustrations and help buttons
    advance(pg)
    for _ in range(40):  # the kind of order now comes after the people, so it is further in than it was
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
    cite_seen = None
    county_part = None
    for _ in range(100):
        if "Requirements not yet met" in title(pg):
            break
        if pg.locator(nxt).count() == 0:
            break
        if county_part is None and "Which Indiana county" in title(pg):
            county_part = (pg.locator(".kicker").inner_text().strip().lower(), pg.locator(".parts-n").inner_text().strip())
        seen_done = seen_done or pg.locator(".phases .ph.done svg").count() > 0
        seen_started = seen_started or pg.locator(".phases .ph.started").count() > 0
        if cite_seen is None and pg.locator("#prep-root .ql-c a:visible").count():
            ca = pg.locator("#prep-root .ql-c a:visible").first
            cite_seen = (ca.inner_text(), ca.get_attribute("title") or "", ca.text_content(), ca.get_attribute("href") or "", ca.get_attribute("target"))
        advance(pg)
    check(cite_seen is not None and cite_seen[0].startswith("Where this comes from") and cite_seen[1] != "" and cite_seen[1] in cite_seen[2] and "#page=" in cite_seen[3] and cite_seen[4] == "_blank",
          "a citation on a petition page reads 'Where this comes from', carries the form and page in its title and hidden text, and keeps its page link", "the petition page citation is wrong: %s" % (cite_seen,))
    check(county_part == ("part 5 of 6", "Where you are filing"), "the county question is in part 5, Where you are filing", "the county question is not in part 5: %s" % (county_part,))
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

    # The incidents step: one incident at a time, in four questions that use the petition's own words
    pg.locator(nxt).click()
    for _ in range(60):
        if "Tell the court what happened" in title(pg):
            break
        advance(pg)
    inc = lambda: pg.locator("#prep-root .card.step").inner_text()
    eyebrow = lambda: pg.locator("#prep-root .inc-top .eyebrow").inner_text().lower()
    check(pg.locator("#prep-root .subs li").count() == 4 and "incident 1 · 1 of 4" in eyebrow() and "Date of Incident" in inc(), "the incidents step opens on the first of four questions, named as the petition names it", "the incidents step does not open on its first question: " + inc()[:120])
    check("approximate date is fine" not in inc() and "judge reads" not in inc(), "the date question gives no assurance about approximate dates", "the date question predicts the judge")
    pg.locator("#prep-root input[data-pick='about']").check()
    pg.locator("#prep-root select[data-k='month']").select_option("March")
    pg.locator("#prep-root select[data-k='year']").select_option(index=1)
    pg.locator(nxt).click()
    check("2 of 4" in eyebrow() and "Place of Incident" in inc(), "the second question asks for the place, in the petition's words", "the place question is wrong: " + inc()[:120])
    pg.locator("#prep-root input[data-k='place']").fill("somewhere")
    pg.locator(nxt).click()
    check("3 of 4" in eyebrow() and "Description of Incident" in inc() and pg.locator(nxt).is_disabled(), "the third question asks for the description and waits for an answer", "the description question is wrong or can be passed empty")
    check("what they did or said" not in inc() and "needs to know" not in inc(), "the description question does not say what to write", "the description question tells the filer what to write")
    pg.locator("#prep-root textarea[data-k='what']").fill("kept while on a break")
    pg.locator("#prep-root [data-pause]").click()
    check("Take a break" in title(pg) and "1-800-799-7233" in inc(), "Take a break shows a pause page with the hotline", "Take a break did not open the pause page")
    pg.locator("#prep-root [data-resume]").click()
    check(pg.locator("#prep-root textarea[data-k='what']").input_value() == "kept while on a break", "coming back from a break keeps what was written", "the break lost what was written")
    pg.locator(nxt).click()
    who = inc()
    # Since the wording switch (3 December 2026): the simpler version shows first and the petition's own sentence
    # is behind the switch, so the sentence is read from the page's markup, and the simpler one from what shows.
    behind = pg.locator("#prep-root [data-twpane='exact']").first.text_content()
    check("4 of 4" in eyebrow() and "If you were there, include your own name" in who and "You must include your own name if you were present" in behind and "optional" not in who.lower() and "Leave it blank" not in who, "the fourth question shows the petition's sentence about who was present, and is not marked optional", "the who-was-there question is wrong: " + who[:200])
    # The filer's own quick choice is first: their typed name, or "Me" before a name is typed (the petition
    # says "You must include your own name if you were present").
    box = pg.locator("#prep-root input[data-k='present']")
    me = box.locator("xpath=ancestor::div[contains(@class,'fld')][1]").locator(".picks .pick").first
    own = me.inner_text().strip()
    typed = pg.evaluate("(function () { try { return ((window.LAST_ANSWERS || {}).pfirst || '') } catch (e) { return '' } })()")
    check(me.count() == 1 and own and me.get_attribute("aria-pressed") == "false" and me.evaluate("b => b.tagName === 'BUTTON' && b.type === 'button' && b.getBoundingClientRect().height >= 24"), "who was there offers the filer's own choice (%s) as a real button, not pressed, at least 24px tall" % own, "the filer's quick choice is missing or not a proper button")
    me.click()
    check(box.input_value() == own and me.get_attribute("aria-pressed") == "true", "pressing it writes %s into the box and says it is pressed" % own, "pressing the filer's choice left %r" % box.input_value())
    me.click()
    check(box.input_value() == "" and me.get_attribute("aria-pressed") == "false", "pressing it again takes it out", "pressing the filer's choice again left %r" % box.input_value())
    check("no date" not in who and "no place" not in who, "a month and year count as the incident's date", "an incident with a month and year is still flagged for its date: " + who[-200:])
    pg.locator("#prep-root [data-add='inc']").click()
    check("incident 2 · 1 of 4" in eyebrow(), "Add another incident starts a second one at its first question", "Add another incident did not start a second incident")
    pg.locator("#prep-root [data-remove='inc']").click()
    check("incident 1" in eyebrow() and pg.locator("#prep-root [data-remove='inc']").count() == 0, "a second incident can be removed", "removing the second incident failed")
    pg.locator("[data-restart]").click()

    # The demo controls show only when the address asks for them
    check(pg.locator(".proto").is_visible(), "the demo controls show with ?controls=1", "the demo controls are missing with ?controls=1")
    plain = b.new_page(viewport={"width": 1400, "height": 1000})
    # This page is opened as a visitor sees it, outside test mode, so the site would save a usability run marked
    # "person" to the real database when the test logs out. That one call is blocked here and counted.
    blocked_runs = []
    plain.route("**/rpc/record_usability_run*", lambda route: (blocked_runs.append(1), route.abort()))
    plain.goto(PAGE_PLAIN)
    plain.wait_for_timeout(300)
    check(not plain.locator(".proto").is_visible(), "the plain page shows no demo controls", "the plain page still shows the demo controls")
    check(plain.locator(".site-foot .demo-note").is_visible() and "demonstration" in plain.locator(".site-foot .demo-note").inner_text(), "the plain page says it is a demonstration", "the plain page has no demonstration line")

    # The plain page opens on the landing page: two ways in, no tabs, nothing of the petition showing
    shown = lambda sel: plain.locator(sel).is_visible()
    check(shown("#home") and plain.locator("#home [data-enter], #home .pick [data-page='start']").count() == 2, "the plain page opens on a landing page with two ways in", "the plain page does not open on the landing page")
    check(not shown("#tab-prep") and not shown("#prep-root") and not shown("#logout") and not shown(".navrow"), "the landing page shows no tabs, no petition and no Log out", "the landing page shows part of the signed-in page")

    # The landing page's figures and help lines come from SUPPORT, each with a working link
    figs = plain.locator("#home .figs li").all_inner_texts()
    check(len(figs) == 3 and "About" in figs[0] and "4 in 10" in figs[0] and "Nearly" in figs[2] and "568" in figs[2], "the three figures keep their qualifiers (About, Nearly)", "the landing figures lost a qualifier or a number: %s" % figs)
    tel = plain.eval_on_selector_all("#home .talk-n", "els => els.map(e => e.getAttribute('href'))")
    check(tel == ["tel:18007997233", "sms:88788?body=START", "tel:18003327385", "tel:18662119966"], "the four help lines dial or text the numbers shown", "the help lines link to: %s" % tel)
    near = plain.eval_on_selector_all("#home .near-g a", "els => els.map(e => e.href)")
    check(len(near) == 3 and all(u.startswith("https://") for u in near), "three find-help links, all https", "the find-help links are wrong: %s" % near)
    # The footer has one link to a page of this site's own (welcome.html, the page before the site), opened in the same tab. Every other link goes outside.
    foot = plain.eval_on_selector_all(".site-foot a", "els => els.filter(e => e.getAttribute('href') !== 'welcome.html').filter(e => !/^https:\\/\\//.test(e.getAttribute('href')) || e.target !== '_blank').length")
    own = plain.eval_on_selector_all(".site-foot a", "els => els.filter(e => e.getAttribute('href') === 'welcome.html' && e.target !== '_blank').length")
    check(foot == 0 and own == 1 and plain.locator("#quick-exit").is_visible(), "the footer's outside links are https in a new tab, its one link to the page before the site opens in the same tab, and Quick exit is there", "%d footer links are not https in a new tab, %d link to the page before the site, or Quick exit is missing" % (foot, own))

    # How this site works: the full steps for each role, what the site is, and the Background list
    plain.locator(".hero-link[data-page='info']").click()
    check(shown("#info") and not shown("#home") and plain.locator("#info .steps-n li").count() == 8 and plain.locator("#info [data-enter]").count() == 2, "How this site works shows four steps for each role and two ways in", "the information page is wrong")
    check(shown(".navrow") and plain.locator(".info-tabs [aria-current='page']").inner_text() == "How this site works", "the nav row marks the information page", "the nav row does not mark the information page")

    # Step by step: two guides with pictures, linked from How this site works
    check(plain.locator("#info [data-doc='st']").count() == 2, "How this site works links a step-by-step guide for each role", "the step-by-step guides are not linked from the information page")
    plain.locator("#info [data-doc='st'][data-n='0']").click()
    plain.wait_for_timeout(300)
    drawn = lambda sel: plain.evaluate("s => Array.from(document.querySelectorAll(s)).filter(i => i.complete && i.naturalWidth > 100 && i.alt.length > 20 && i.getBoundingClientRect().height > 80).length", sel)
    check(shown("#st-0") and not shown("#info") and plain.locator("#st-0 .bg-sec").count() == 7 and drawn("#st-0 .bg-shot img") == 7, "the petitioner's guide has seven steps, each with its screen drawn and described", "the petitioner's step-by-step guide is wrong: %d steps, %d pictures" % (plain.locator("#st-0 .bg-sec").count(), drawn("#st-0 .bg-shot img")))
    check(plain.locator(".info-tabs [aria-current='page']").inner_text() == "How this site works", "a step-by-step guide keeps How this site works marked in the nav row", "the nav row does not mark How this site works on a step-by-step guide")
    plain.locator("#st-nav [data-doc='st'][data-n='1']").click()
    check(shown("#st-1") and not shown("#st-0") and plain.locator("#st-1 .bg-sec").count() == 5 and drawn("#st-1 .bg-shot img") == 5, "the court staff guide has five steps, each with its screen drawn and described", "the court staff step-by-step guide is wrong: %d steps, %d pictures" % (plain.locator("#st-1 .bg-sec").count(), drawn("#st-1 .bg-shot img")))

    # The guide: how it works, and legal information against legal advice
    plain.locator("#it-gd").click()
    gd0 = plain.locator("#gd-0").inner_text()
    check(plain.locator("#it-gd").inner_text() == "Court forms and the interactive guide" and plain.locator("#gd-nav > ul > li").count() == 4, "the tab is named for both its subjects and has four pages (the fourth, on the simpler language, since 3 December 2026)", "the tab name or its page count is wrong")
    check(shown("#gd-0") and "PO-0100" in gd0 and "PO-0104" in gd0 and "PO-0102" in gd0 and plain.locator("#gd-0 a").count() == 3, "the first page says which three court forms the questions come from, with a link to each", "the first page is missing a form or its link")
    plain.locator("#gd-nav [data-doc='gd'][data-n='1']").click()
    gd0 = plain.locator("#gd-1").inner_text()
    check(shown("#gd-1") and "interactive guide" in gd0 and "will not choose" in gd0, "the second page says what the interactive guide does and will not do", "the page on how the guide works is wrong")
    import re as _re
    said = _re.search(r"checked (\d+) quotations from the petition forms, (\d+) defined words and (\d+) passages", gd0)
    check(bool(said) and all(int(x) > 0 for x in said.groups()), "it prints how many quotations the last build checked (%s)" % (", ".join(said.groups()) if said else ""), "the page does not print the build's counts")
    plain.locator("#gd-nav [data-doc='gd'][data-n='2']").click()
    gd1 = plain.locator("#gd-2").inner_text()
    check("general factual information about the law and the legal process" in gd1 and "specific fact pattern" in gd1 and "I can’t tell you what to say to a court" in gd1.replace("'", "’"), "the second page quotes the court's own definitions and sample answer", "the legal information page lost a quotation from the court's guide")
    check(plain.locator("#gd-2 table").count() == 1 and plain.locator("#gd-2 .bg-quote").count() == 3 and "chatbot" not in plain.content().lower(), "it has the table of what the site does and why it stops, and the word chatbot is nowhere on the site", "the legal information page lost its table or quotations, or the site says chatbot")
    for w in (390, 1400):
        plain.set_viewport_size({"width": w, "height": 1000})
        for sel in ("#gd-nav [data-n='0']", "#gd-nav [data-n='1']", "#gd-nav [data-n='2']"):
            plain.locator(sel).click()
            check(not plain.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1"), "the guide page %s has no sideways scroll at %d px" % (sel[-3], w), "the guide page %s scrolls sideways at %d px" % (sel[-3], w))
    # Resources: one page, the same numbers as the landing page, and every link an https link in a new tab
    plain.locator("#it-rs").click()
    rs = plain.locator("#rs-0").inner_text()
    check(shown("#rs-0") and plain.locator("#rs-0 .bg-sec").count() == 6 and plain.locator(".info-tabs [aria-current='page']").inner_text() == "Resources", "Resources opens from the nav row with its six sections", "the Resources page did not open or lost a section")
    check(all(n in rs for n in ("911", "1-800-799-7233", "START to 88788", "1-800-332-7385", "1-866-211-9966", "PO-0100", "PO-0102", "PO-0104")), "it carries the landing page's numbers and the court's forms", "the Resources page is missing a number or a form")
    bad = plain.evaluate("Array.from(document.querySelectorAll('#rs a')).filter(a => !/^https:\\/\\//.test(a.getAttribute('href')) || a.target !== '_blank').length")
    check(bad == 0 and plain.locator("#rs a").count() >= 12, "every Resources link is an https link that opens in a new tab (%d)" % plain.locator("#rs a").count(), "%d Resources links are not https links in a new tab" % bad)
    plain.set_viewport_size({"width": 390, "height": 900})
    check(not plain.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1"), "Resources has no sideways scroll at 390 px", "Resources scrolls sideways at 390 px")
    plain.set_viewport_size({"width": 1400, "height": 1000})
    plain.locator("#it-info").click()

    # Background: three public pages from the information page, no sign-in, and a way back
    check(plain.locator("#info [data-bg]").count() == 3, "the information page links three Background pages", "the information page does not link three Background pages")
    plain.locator("#info [data-bg='0']").click()
    check(shown("#bg-0") and not shown("#home") and not shown("#info") and not shown("#bg-1") and not shown("#tab-prep"), "a Background page opens without signing in", "the first Background page did not open")
    check(plain.locator("#bg-nav .bg-subs:not([hidden]) button").count() >= 4 and "1 of 3" in plain.locator("#bg-0 .eyebrow").inner_text().lower(), "the side menu lists the open page's sections", "the Background side menu does not list the sections")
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

    # Since 4 December 2026 (the magistrates' advice): the first page's petitioner button is Start, and it opens
    # Before you start, with safety information and what it helps to have, ahead of any sign-in.
    check(plain.locator("#home .pick .btn").inner_text() == "Start" and plain.locator("#home .pick .btn").get_attribute("data-page") == "start" and plain.locator("#home .pick [data-enter]").count() == 0,
          "the first page's petitioner button reads Start and opens a page, not the sign-in", "the first page's petitioner button is %r" % plain.locator("#home .pick .btn").inner_text())
    plain.locator("#home .pick .btn").click()
    check(shown("#start") and not shown("#home") and not shown("#signin") and plain.locator("#start h1").inner_text() == "Before you start" and not plain.locator("#si-user").is_visible() and not plain.locator("#si-pass").is_visible(),
          "Start opens the page titled Before you start, with no sign-in boxes on it", "Start did not open Before you start without sign-in boxes")
    check(plain.locator("#start .crumb").inner_text().replace("\n", "") == "Home›Before you start", "Before you start has its breadcrumb", "Before you start has no breadcrumb: %r" % plain.locator("#start .crumb").inner_text())
    # Laid out like the other public pages (7 December 2026: on a wide screen it sat at the far left while the
    # header and every other page were centered). Measured at 1600 wide, then the width is put back.
    plain.set_viewport_size({"width": 1600, "height": 1000})
    plain.wait_for_timeout(150)
    lay = plain.evaluate("""() => { const L = s => Math.round(document.querySelector(s).getBoundingClientRect().left);
      const c = Array.from(document.querySelectorAll('#start .card')).map(e => e.getBoundingClientRect());
      const foot = Array.from(document.querySelectorAll('footer, .sf')).filter(e => e.getBoundingClientRect().height > 0)[0];
      return { h1: L('#start h1'), brand: L('.bar .brand'), crumb: L('#start .crumb button'), cards: c.length, sameRow: c.length === 2 && Math.abs(c[0].top - c[1].top) < 2 && c[1].left > c[0].right,
               firstCard: c.length ? Math.round(c[0].left) : -1, gap: foot ? Math.round(foot.getBoundingClientRect().top - Math.max.apply(null, c.map(x => x.bottom))) : -1 }; }""")
    check(lay["h1"] == lay["brand"] == lay["crumb"] == lay["firstCard"] and lay["h1"] > 100, "on a wide screen Before you start lines up with the header (%dpx from the left)" % lay["h1"], "Before you start is out of line on a wide screen: %s" % lay)
    check(lay["cards"] == 2 and lay["sameRow"] and lay["gap"] >= 48, "its two cards sit side by side with room above the footer (%dpx)" % lay["gap"], "Before you start's cards are wrong: %s" % lay)
    plain.set_viewport_size({"width": 1400, "height": 1000})
    plain.wait_for_timeout(150)
    lines = plain.locator("#start .start-list:not(.start-have) li").all_inner_texts()
    check(lines == ["Someone who can use your phone, computer or email may be able to see what you do on this site.", "If you can, use a device and an email account the other person cannot open.", "This site keeps your answers only in this browser tab. They are gone when you close it."],
          "the page shows the three safety lines", "the safety lines are %s" % lines)
    hl = plain.locator("#start a[href='https://www.thehotline.org/plan-for-safety/internet-safety/']")
    check(hl.count() == 1 and hl.inner_text() == "Browse more safely" and hl.get_attribute("target") == "_blank" and hl.get_attribute("rel") == "noopener" and "Internet safety, from the national hotline" in plain.locator("#start .start-link").inner_text(),
          "the page links the hotline's internet safety advice in a new tab", "the hotline link is missing or wrong on Before you start")
    check(plain.locator("#start .box911").count() == 1 and "If you are in danger now, call 911." in plain.locator("#start .box911").inner_text() and plain.locator("#start .box911").inner_html() == plain.locator("#info .box911").inner_html(),
          "the page carries the same 911 box as How this site works", "the 911 box on Before you start differs from the one on How this site works")
    have = plain.evaluate("(() => { const s = window.PETITION3.STEPS.find(x => x.id === 'have'); return s.field.items.map(i => [i.l, i.tag, !!i.need]); })()")
    rows = plain.evaluate("Array.from(document.querySelectorAll('#start .start-have li')).map(li => [li.querySelector('b').textContent, li.querySelector('.rd-tag').textContent, li.querySelector('.rd-tag').classList.contains('need')])")
    check(len(have) >= 2 and len(rows) == len(have) and rows[0][2] and sorted(map(tuple, rows)) == sorted(map(tuple, have)) and plain.locator("#start .start-have [data-q], #start .start-have .help").count() == 0,
          "the page lists the %d things the petition's first step lists, the needed one first, with no Why? buttons" % len(have), "the 'helps to have' list has %d rows for %d items, or the needed one is not first" % (len(rows), len(have)))
    for w in (390, 1400):
        plain.set_viewport_size({"width": w, "height": 1000})
        over = plain.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
        check(not over, "Before you start has no sideways scroll at %d px" % w, "Before you start scrolls sideways at %d px" % w)
    plain.locator("#start [data-enter='filer']").click()
    check(shown("#signin") and not shown("#start") and "your filing" in plain.locator("#si-t").inner_text() and plain.locator("#si-noemail").is_visible(), "its Sign in to start button opens the petitioner's sign-in page", "the Sign in to start button on Before you start did not open the petitioner's sign-in")

    # Petitioner: sign-in page, then Prepare and Track only
    check(shown("#signin") and not shown("#home") and plain.locator("#si-user").is_disabled() and plain.locator("#si-pass").is_disabled(), "the sign-in page shows, with its boxes switched off", "the petitioner sign-in page is wrong")
    plain.locator("#si-back").click()
    check(shown("#home"), "Back returns to the home page", "Back did not return to the home page")
    plain.locator("#home [data-page='start']").click()
    plain.locator("#start [data-enter='filer']").click()
    plain.locator("#si-go").click()
    check(shown("#tab-prep") and shown("#tab-track") and not shown("#tab-clerk"), "a petitioner sees Prepare and Track, not Clerk review", "a petitioner sees the wrong tabs")
    check("petitioner" in plain.locator("#who").inner_text() and shown("#prep-root"), "the bar says who is signed in and the petition shows", "the petitioner did not land on the petition")
    check(not shown("#tab-dash"), "a petitioner does not see the Dashboard", "a petitioner sees the Dashboard tab")
    # The guide fits the window: at the top of the page its message box is on screen, and it grows as the masthead scrolls away
    fits = lambda: plain.evaluate("(() => { const g = document.getElementById('guide').getBoundingClientRect(), d = document.getElementById('draft').getBoundingClientRect(); return [Math.round(g.top), Math.round(g.bottom), Math.round(d.bottom), innerHeight]; })()")
    g = fits()
    check(g[0] > 60 and g[1] <= g[3] + 1 and g[2] <= g[3], "at the top of the page the whole guide, with its message box, is on screen", "the guide runs past the bottom of the window: top %d, bottom %d, box %d, window %d" % tuple(g))
    # The page is long enough to scroll 400px only with the good-to-have list open (closed, it is shorter than the guide's travel).
    plain.locator("#prep-root details.ready-more summary").click()
    plain.mouse.wheel(0, 400)
    plain.wait_for_timeout(250)
    g = fits()
    check(g[0] <= 1 and abs(g[1] - g[3]) <= 1, "scrolled down, the guide fills the window from top to bottom", "after scrolling the guide does not fill the window: top %d, bottom %d, window %d" % (g[0], g[1], g[3]))
    plain.evaluate("window.scrollTo(0, 0)")
    plain.wait_for_timeout(200)
    check("call 911" in plain.locator("#view-prep .box911").inner_text() and "do this alone" in plain.locator("#view-prep .box911").inner_text(), "the petition page carries the same highlighted help box as the sign-in page", "the petition page has no highlighted help box")
    # The masthead is the same on every page: the logo goes to the first page, and the two information pages are one click away
    logo = plain.evaluate("(() => { const i = document.querySelector('.brand img'); return [i.complete && i.naturalWidth > 50, Math.round(i.getBoundingClientRect().height)]; })()")
    check(logo[0] and logo[1] >= 40 and shown(".bl-info") and shown(".bl-bg") and shown("#logout"), "signed in, the masthead shows the logo, both information links and Log out", "the signed-in masthead is missing its logo or links: %s" % logo)
    plain.locator(".bl-bg").click()
    check(shown("#bg") and not shown("#prep-root") and plain.locator(".bl-sign").inner_text() == "Back to your petition", "Background opens from the signed-in masthead, with a way straight back", "Background did not open from the signed-in masthead, or offers no way back")
    plain.locator(".bl-sign").click()
    check(shown("#prep-root") and "petitioner" in plain.locator("#who").inner_text(), "Back to your petition returns without signing in again", "the way back from a public page did not return to the petition")
    plain.locator(".brand").click()
    check(shown("#home") and not shown("#prep-root"), "the logo goes to the first page", "the logo did not go to the first page")
    plain.locator(".bl-sign").click()
    # Something for the dashboard to count: Next, one "I don't know yet", one Back, one help button
    plain.locator("#prep-root [data-nav='next']").click()
    plain.wait_for_timeout(1100)
    plain.locator("#prep-root [data-nav='unknown']").click()
    plain.locator("#prep-root [data-nav='back']").click()
    plain.locator("#prep-root .help").first.click()
    plain.locator("#tab-track").click()
    check("Stage" in plain.locator("#tk-step").text_content(), "Track works for a petitioner", "Track broke for a petitioner")

    # Log out returns to the home page; the clerk then sees Clerk review only
    plain.locator("#logout").click()
    check(shown("#home") and not shown("#tab-track"), "Log out returns to the home page", "Log out did not return to the home page")
    # Since 3 December 2026 (court staff's walkthrough): the first page has one card, for a petitioner; court staff
    # sign in from a plain link under "How this site works", drawn the same way, and it opens the same sign-in.
    links = plain.evaluate("Array.from(document.querySelectorAll('#home .hero-links .hero-link')).map(function (b) { var r = b.getBoundingClientRect(), s = getComputedStyle(b); return [b.textContent.trim(), Math.round(r.left), Math.round(r.top), s.fontSize + ' ' + s.fontWeight + ' ' + s.textDecorationLine]; })")
    check(len(links) == 2 and links[0][0].startswith("How this site works") and links[1][0].startswith("Court staff sign in") and links[0][1] == links[1][1] and links[1][2] > links[0][2] and links[0][3] == links[1][3],
          "Court staff sign in is a link under How this site works, drawn the same way", "the first page's two links are %s" % links)
    check(plain.locator("#home .pick").count() == 1 and plain.locator("#home [data-enter='clerk']").count() == 1 and plain.locator("#home .btn[data-enter='clerk']").count() == 0 and "I work at a court" not in plain.locator("#home").inner_text(),
          "the first page has one card, for a petitioner, and no court staff button", "the first page still has a court staff card or button")
    plain.locator("#home [data-enter='clerk']").click()
    check(shown("#signin") and not shown("#start") and not shown("#home") and "Court staff" in plain.locator("#si-t").inner_text(), "the court staff link on the first page still opens the court staff sign-in directly", "the court staff link did not open the court staff sign-in directly")
    check("Court staff" in plain.locator("#si-t").inner_text(), "the clerk's sign-in page is titled for court staff", "the clerk's sign-in page has the wrong title")
    check(not plain.locator("#si-noemail").is_visible(), "the clerk's sign-in page does not offer a way in without an email", "the clerk's sign-in page offers a way in without an email")
    check(plain.locator("#si-other").inner_text() == "Petitioner sign in", "the clerk's sign-in page links to the petitioner's", "the clerk's sign-in page does not link to the petitioner's")
    plain.locator("#si-other").click()
    check("your filing" in plain.locator("#si-t").inner_text() and plain.locator("#si-other").inner_text() == "Court staff sign in", "the two sign-in pages link to each other", "the sign-in pages do not link to each other")
    # The petitioner's sign-in page offers a way in without an email, says the petition still asks for a name,
    # and that way in opens the same petitioner pages.
    noemail = plain.locator("#si-noemail").inner_text()
    check(plain.locator("#si-noemail").is_visible() and "still asks for your name" in noemail and plain.locator("#si-anon").inner_text() == "Continue without an email", "the petitioner's sign-in page offers a way in without an email and says the petition still asks for a name", "the petitioner's sign-in page lacks the way in without an email: " + noemail[:160])
    plain.locator("#si-anon").click()
    check(shown("#tab-prep") and shown("#tab-track") and not shown("#tab-clerk") and "demo petitioner" in plain.locator("#who").inner_text(), "Continue without an email opens the petitioner's pages", "Continue without an email did not open the petitioner's pages")
    plain.locator("#logout").click()
    plain.locator("#home [data-enter='clerk']").click()
    plain.locator("#si-go").click()
    check(shown("#tab-clerk") and not shown("#tab-prep") and not shown("#tab-track") and shown("#clerk-root"), "a clerk sees Clerk review, not the petitioner's tabs", "a clerk sees the wrong tabs")

    # Dashboard: this session's counts from the petitioner's visit above, and labeled sample figures
    plain.locator("#tab-dash").click()
    sample = plain.locator("#dash-root .dz-view").inner_text()
    check(plain.locator("#dash-root .dz-view").get_attribute("data-mode") == "sample" and "MADE UP" in sample.upper() and "no real filing" in sample, "the dashboard opens on sample figures and says they are made up", "the sample view is not labeled as made up")
    check(not plain.locator("#guide").is_visible() and plain.locator("#dash-root .dz-ask").is_visible(), "the guide starts closed on the dashboard, with a button that opens it", "the guide is open on the dashboard, or its button is missing")
    tab_names = plain.locator("#dash-root .dz-tabs [role=tab]").all_inner_texts()
    check(tab_names == ["Overview", "The automatic check", "Where filers stop", "Returns and fixes", "Updates sent"], "the dashboard has its five tabs", "the dashboard tabs are: %s" % tab_names)
    over_no_scroll = lambda: not plain.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")

    # Overview: five headline numbers, each worked out from the weekly table under the chart
    week = plain.evaluate("Array.from(document.querySelectorAll('#dash-root .dz-chart.wide .dz-nums tbody tr')).map(r => Array.from(r.children).slice(1, 5).map(c => Number(c.textContent)))")
    sent, passed, returned = sum(r[0] for r in week), sum(r[1] for r in week), sum(r[2] for r in week)
    tv = plain.locator("#dash-root .dz-tiles.five .dz-v").all_inner_texts()
    tn = plain.locator("#dash-root .dz-tiles.five .dz-n").all_inner_texts()
    check(len(week) == 12 and len(tv) == 5 and tv[0] == str(sent) == "128", "the headline count equals the sum of the weekly numbers in the table (128)", "the headline %s does not match the weekly table's sum %s" % (tv[:1], sent))
    check(tv[1] == "%d%%" % round(100.0 * passed / sent) and tv[2] == "%d%%" % round(100.0 * returned / sent) and ("%d of %d" % (returned, sent)) in tn[2], "the first-time and returned rates are worked out from the same table (%s, %s)" % (tv[1], tv[2]), "a rate disagrees with the weekly table: %s, with %d passed and %d returned of %d" % (tv, passed, returned, sent))
    check(all(r[0] == r[1] + r[2] + r[3] for r in week), "each week's bar adds up to the petitions sent that week", "a week's parts do not add up to its total")
    check(plain.locator("#dash-root .dz-chart.wide rect.dz-b.a").count() == 12 and plain.locator("#dash-root .dz-chart.wide polyline.dz-line.rate").count() == 1 and plain.locator("#dash-root .dz-spark").count() == 3, "it draws twelve weekly bars with a rate line, and a trend line on three tiles", "the weekly chart or the tile trend lines are missing")
    check(plain.locator("#dash-root .dz-chip .sr").count() >= 3 and plain.locator("#dash-root .dz-db li").count() == 3, "each change is marked in words as well as colour, and What changed compares three measures", "a change chip has no words, or What changed is missing rows")
    plain.locator("#dash-root .dz-hit").nth(5).hover()
    check("Week 6" in plain.locator("#dash-root .dz-tip").inner_text(), "hovering a week shows its numbers", "the hover label did not show the week")
    check(over_no_scroll(), "the overview has no sideways scroll", "the overview scrolls sideways")

    # Where filers stop: reached from its panel on the overview; the funnel ends at the petitions sent
    plain.locator("#dash-root .dz-chart [data-tab='stops']").click()
    check(plain.locator("#dzt-stops").get_attribute("aria-selected") == "true" and plain.locator("#dash-root .dz-steps li").count() == 7, "an overview panel opens its tab, which draws the seven steps", "the Where filers stop tab did not open or lost its steps")
    funnel = [int(x) for x in plain.locator("#dash-root .dz-steps .dz-num").all_inner_texts()]
    parts = plain.evaluate("Array.from(document.querySelectorAll('#dash-root .dz-table tbody tr')).map(r => [r.className, Number(r.children[1].textContent), Number(r.children[2].textContent), parseInt(r.children[3].textContent, 10)])")
    check(funnel[-1] == sent and funnel[0] - sum(p[2] for p in parts) == sent and len(parts) == 6, "the funnel starts at the petitions begun and ends at the 128 sent", "the funnel does not end at the petitions sent: %s" % funnel)
    check(all((p[0] == "hl") == (p[3] >= 10) for p in parts) and any(p[0] == "hl" for p in parts), "the table highlights the parts where one in ten or more stopped, and only those", "the highlighted rows do not match the shares: %s" % parts)
    check(over_no_scroll(), "the Where filers stop tab has no sideways scroll", "the Where filers stop tab scrolls sideways")

    # Returns and fixes: the status of every petition, one row each, counts that add up, a filter per status
    plain.locator("#dzt-fixes").click()
    rows = lambda: plain.locator("#dash-root .dz-status tbody tr").count()
    chip_counts = [int(c) for c in plain.locator("#dash-root .dz-chips button b").all_inner_texts()]
    check(rows() == 128 and chip_counts[0] == 128 and sum(chip_counts[1:]) == 128 and len(chip_counts) == 5, "the status table has a row for each of the 128 petitions and its four status counts add up", "the status table or its counts are wrong: %d rows, %s" % (rows(), chip_counts))
    check(chip_counts[2] + chip_counts[3] == returned and plain.locator("#dash-root .dz-cols li.mark").count() == 1, "the returned count agrees with the table (waiting plus fixed), and the middle column is marked", "the returned count %d disagrees with the table %s" % (returned, chip_counts))
    plain.locator("#dash-root .dz-chips [data-st='1']").click()
    only = set(plain.locator("#dash-root .dz-status tbody td:nth-child(3)").all_inner_texts())
    check(rows() == chip_counts[2] and only == {"Returned, waiting on the filer"} and "Showing %d of 128" % chip_counts[2] in plain.locator("#dash-root .dz-count").inner_text(), "choosing a status shows only those petitions and says how many", "the status filter is wrong: %d rows, %s" % (rows(), only))
    plain.locator("#dash-root .dz-chips [data-st='all']").click()

    # The other two tabs, by keyboard: the automatic check's items and the updates filers chose
    plain.locator("#dzt-fixes").press("ArrowRight")
    chans = [int(v) for v in plain.locator("#dash-root .dz-tile .dz-v").all_inner_texts()]
    check(plain.locator("#dzt-sent").get_attribute("aria-selected") == "true" and sum(chans) == sent and plain.locator("#dash-root .dz-split").count() == 1, "the arrow key moves to Updates sent, whose three choices add up to the petitions sent", "Updates sent is wrong: %s" % chans)
    plain.locator("#dzt-check").click()
    items = plain.evaluate("Array.from(document.querySelectorAll('#dash-root .dz-chart.full .dz-table tbody tr')).map(r => Number(r.children[1].textContent))")
    check(items == sorted(items, reverse=True) and str(sum(items)) in plain.locator("#dash-root .dz-tiles").inner_text() and plain.locator("#dash-root .dz-bars li.mark").count() == 1, "the automatic check tab ranks what was missing and marks the top one", "the automatic check tab is wrong: %s" % items)
    check(over_no_scroll(), "the automatic check tab has no sideways scroll", "the automatic check tab scrolls sideways")
    plain.locator("#dash-root .dz-ask").click()
    check(plain.locator("#guide").is_visible(), "Questions about this page opens the guide", "the dashboard's guide button did not open the guide")

    plain.locator("#dash-switch [data-dz='session']").click()
    live = plain.locator("#dash-root .dz-view").inner_text()
    tiles = dict((t.locator(".dz-l").text_content(), t.locator(".dz-v").inner_text()) for t in plain.locator("#dash-root .dz-tile").all())
    check("COUNTED HERE" in live.upper() and "128" not in live, "This session shows only what was counted in this tab", "the session view is not labeled or shows sample figures")
    check(tiles.get("“I don’t know yet” answers") == "1" and tiles.get("times Back was pressed") == "1" and tiles.get("times a help button was opened") == "1", "the dashboard counted one I don't know yet, one Back and one help button", "the dashboard's counts are wrong: %s" % tiles)
    check(tiles.get("spent on the petition", "0 sec") != "0 sec" and tiles.get("petitions sent") == "0", "it counted time on the petition and no petition sent", "time or petitions sent are wrong: %s" % tiles)
    check("The people" in live and "What is your full legal name" in live, "the session charts name parts and questions, not answers", "the session charts are missing part or question names: %s" % live[:200])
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

print("      usability runs the visitor's page tried to save, all blocked: %d" % len(blocked_runs))
print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
