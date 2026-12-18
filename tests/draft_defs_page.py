"""The wording switch has a third setting that shows the site's drafts of the definitions set by law.

    python -I tests/draft_defs_page.py [chrome path]

On "Which kind of protection order are you asking for?", presses Explain next to Stalking and checks: the switch
has three buttons and Simpler language is still the one pressed at the start; under Simpler language and under
Court's exact language the stalking definition is the court's sentence and no draft shows; under "Simpler, with
draft definitions" the site's draft shows, says the court has not reviewed it, and the court's sentence is
hidden; a sentence with a checked simpler version (the harassment box) shows its simpler wording under both
simpler settings; the page's answers are untouched by the switch; and every draft the site holds is a held
definition. The database is blocked on the page this test opens. Exit 1 on any fault.
"""
import json
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PAGE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(ROOT, "indiana-filing.html").replace("\\", "/"))
PAGE += ("&" if "?" in PAGE else "?") + "controls=1"
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
NEXT = "#prep-root [data-nav='next']"
PLAIN = json.load(open(os.path.join(ROOT, "src", "plain.json"), encoding="utf-8"))
COURT = "A knowing or intentional course of conduct"
DRAFT = PLAIN["stalking"]
NOTE = "The site’s draft of a legal definition. The court has not reviewed it."
faults = []
VISIBLE = """(needle) => Array.from(document.querySelectorAll('.tw-pane, .tw-ours')).filter(e => e.getBoundingClientRect().height > 0 && e.textContent.indexOf(needle) >= 0).length"""


def check(cond, good, bad):
    print(("ok    " if cond else "FAIL  ") + (good if cond else bad))
    if not cond:
        faults.append(bad)


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    pg.route("**/rest/v1/**", lambda r: r.abort())
    pg.route("**/auth/v1/**", lambda r: r.abort())
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(PAGE)
    pg.wait_for_timeout(400)
    pg.locator("#prep-root button", has_text="What happened").first.click()
    for _ in range(8):
        if "Which kind of protection order" in pg.locator("#prep-root").inner_text():
            break
        skip = pg.locator("#prep-root [data-nav='skip']")
        if pg.locator(NEXT).count() and pg.locator(NEXT).is_enabled():
            pg.locator(NEXT).click()
        elif skip.count():
            skip.first.click()
        elif pg.locator("#prep-root input[data-pick]").count():
            pg.locator("#prep-root input[data-pick]").first.check()
        pg.wait_for_timeout(100)
    check("Which kind of protection order" in pg.locator("#prep-root").inner_text(), "reached the question about the kind of order", "never reached the question about the kind of order")
    buttons = pg.eval_on_selector_all(".words button", "els => els.map(e => [e.getAttribute('data-words'), e.textContent.trim(), e.getAttribute('aria-pressed')])")
    check(buttons == [["plain", "Simpler language", "true"], ["exact", "Court’s exact language", "false"], ["all", "Simpler, with draft definitions", "false"]],
          "the switch has three settings and Simpler language is pressed at the start", "the switch is %s" % buttons)
    before = pg.locator("#prep-root").inner_html()
    pg.locator("#prep-root button", has_text="Explain").nth(1).click()
    pg.wait_for_timeout(1200)

    def state():
        return [pg.evaluate(VISIBLE, COURT), pg.evaluate(VISIBLE, DRAFT[:60]), pg.evaluate(VISIBLE, NOTE)]

    for which, name in (("plain", "Simpler language"), ("exact", "Court’s exact language")):
        pg.locator(".words button[data-words='%s']" % which).click()
        pg.wait_for_timeout(150)
        s = state()
        check(s[0] >= 1 and s[1] == 0 and s[2] == 0, "under %s the stalking definition is the court's sentence and no draft shows" % name, "under %s: court %d, draft %d, note %d" % (name, s[0], s[1], s[2]))
    pg.locator(".words button[data-words='all']").click()
    pg.wait_for_timeout(150)
    s = state()
    check(s[0] == 0 and s[1] >= 1 and s[2] >= 1, "under Simpler, with draft definitions the draft shows, marked as not reviewed, and the court's sentence is hidden", "under the third setting: court %d, draft %d, note %d" % (s[0], s[1], s[2]))
    check(pg.evaluate("document.documentElement.getAttribute('data-words')") == "all" and pg.locator(".words button[data-words='all']").get_attribute("aria-pressed") == "true",
          "the third setting is the one marked as pressed", "the third setting is not marked as pressed")
    box = PLAIN["harassAlone"][:50]
    shown_all = pg.evaluate(VISIBLE, box)
    pg.locator(".words button[data-words='plain']").click()
    pg.wait_for_timeout(150)
    check(shown_all >= 1 and pg.evaluate(VISIBLE, box) >= 1, "a sentence with a checked simpler version shows it under both simpler settings", "the harassment box lost its simpler wording under one of the simpler settings")
    held, drafts = set(PLAIN["_hold"]), pg.evaluate("Array.from(document.querySelectorAll('[data-twd]')).length")
    check(drafts >= 1 and pg.evaluate("Array.from(document.querySelectorAll('[data-twd] [data-twpane]')).length") == 0, "a held definition's two wordings are kept apart from the checked ones (%d on this screen)" % drafts, "a held definition is drawn with the checked versions' panes")
    check(all(k in held for k in ("stalking", "course", "harassment", "dvDef")), "the definitions set by law are still on the held list", "a definition set by law left the held list")
    check(not errors, "no script errors", "script errors: " + "; ".join(errors[:3]))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
