"""The browser tests must not save anything to the real database.

    python -I tests/nosave_page.py [chrome path]

Every page test opens the site in test mode (?controls=1). Until 4 December 2026 a test that sent a petition
in that mode saved a usability run marked "person" to the team's database. This walks a petition to the send
button in test mode with every database address blocked, so nothing can be written while it checks, and
counts the attempts: there must be none. It then does the same with source=automated added, the way a test
that means to save a run asks for it (tests/usability_page.py), and expects exactly that one attempt, so the
check is known to be able to see an attempt. Exit 1 on any fault.
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(HERE, "..", "indiana-filing.html").replace("\\", "/"))
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
R = "#prep-root "
faults = []


def check(cond, good, bad):
    print(("ok    " if cond else "FAIL  ") + (good if cond else bad))
    if not cond:
        faults.append(bad)


def walk(browser, query):
    """Send a petition with every database call blocked. Returns (sent, the blocked calls)."""
    pg = browser.new_page(viewport={"width": 1400, "height": 1000})
    calls = []

    def stop(route):
        calls.append(route.request.url.split("/rest/v1/")[-1][:40])
        route.abort()

    pg.route("**/rest/v1/**", stop)
    pg.route("**/auth/v1/**", stop)
    pg.goto(PAGE + ("&" if "?" in PAGE else "?") + query)
    pg.wait_for_timeout(500)
    sent = False
    for _ in range(120):
        sub = pg.locator(R + "[data-nav='submit']")
        if sub.count() and sub.is_enabled():
            sub.click()
            sent = True
            break
        nxt, skip = pg.locator(R + "[data-nav='next']"), pg.locator(R + "[data-nav='skip']")
        if nxt.count() and nxt.is_enabled():
            nxt.click()
        elif skip.count():
            skip.click()
        else:
            ticks = pg.locator(R + "input[type=radio], " + R + "input[type=checkbox]")
            boxes = pg.locator(R + "input[type=text], " + R + "textarea")
            if ticks.count():
                ticks.first.check()
            elif boxes.count():
                boxes.first.fill("x")
                pg.keyboard.press("Tab")
            else:
                break
        pg.wait_for_timeout(60)
    pg.wait_for_timeout(1500)
    pg.close()
    return sent, calls


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    sent, calls = walk(b, "controls=1")
    check(sent, "a petition was sent in test mode", "the walk never reached the send button")
    check(not calls, "test mode tried to save nothing to the database", "test mode tried to save to the database: %s" % calls)
    sent, calls = walk(b, "controls=1&source=automated")
    runs = [c for c in calls if "record_usability_run" in c]
    check(sent and len(runs) == 1, "with source=automated the one usability run is attempted, so this check can see an attempt", "with source=automated the walk made %d usability attempts (sent: %s)" % (len(runs), sent))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
