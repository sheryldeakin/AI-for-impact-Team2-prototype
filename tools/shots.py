"""Capture the screens shown in the step-by-step guides (src/steps.md) from the built page.

usage: python -I tools/shots.py
Reads indiana-filing.html, walks it as the demo petitioner and then the demo clerk, and writes
src/shots/s-*.jpg (960 x 570). Run it after a change to how a screen looks, then build again.
Everything on the screens is made up; the walk types the letter x where a question wants text.
"""
import io
import os

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = "file:///" + os.path.join(HERE, "indiana-filing.html").replace("\\", "/")
OUT = os.path.join(HERE, "src", "shots")
CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME)
        pg = b.new_page(viewport={"width": 1280, "height": 760})
        # Taking pictures walks the site as a person would, which would save a usability run marked "person"
        # to the real database. That one call is blocked here; reading the clerk's queue is left alone.
        pg.route("**/rpc/record_usability_run*", lambda route: route.abort())
        pg.goto(PAGE)
        pg.wait_for_timeout(600)

        def shot(name, top=None):
            """Save what is on screen. `top` scrolls that element to the top first."""
            if top:
                pg.evaluate("s => { const e = document.querySelector(s); if (e) window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 16); }", top)
            else:
                pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(350)
            im = Image.open(io.BytesIO(pg.screenshot())).convert("RGB").resize((960, 570), Image.LANCZOS)
            im.save(os.path.join(OUT, name + ".jpg"), quality=82, optimize=True)
            print("wrote", name + ".jpg")

        nxt = "#prep-root [data-nav='next']"
        title = lambda: pg.locator("#st-t").inner_text()

        def step():
            """Move one question on: Next if it is ready, else skip or "I don't know yet", else answer and Next."""
            n = pg.locator(nxt)
            if n.count() and n.is_enabled():
                n.click()
                return
            alt = pg.locator("#prep-root [data-nav='skip'], #prep-root [data-nav='unknown']")
            if alt.count():
                alt.first.click()
                return
            r = pg.locator("#prep-root input[type=radio], #prep-root input[type=checkbox]")
            if r.count():
                r.first.check()
            else:
                pg.locator("#prep-root textarea, #prep-root input[type=text]").first.fill("x")
            pg.locator(nxt).click()

        # ---- the petitioner ----
        pg.locator("#home [data-page='start']").click()
        pg.locator("#start [data-enter='filer']").click()
        shot("s-signin")
        pg.locator("#si-go").click()
        shot("s-ready")
        pg.locator(nxt).click()
        for _ in range(60):  # the kind of order comes after the people since the 4 December 2026 reorder
            if "kind of protection order" in title():
                break
            step()
        shot("s-question", "#prep-root .card.step")
        for _ in range(80):
            if pg.locator("#prep-root .subs").count():
                break
            step()
        pg.locator("#prep-root input[data-pick='about']").check()
        pg.locator("#prep-root select[data-k='month']").select_option("March")
        pg.locator("#prep-root select[data-k='year']").select_option(index=1)
        shot("s-incident", "#prep-root .card.step")
        pg.locator(nxt).click()
        pg.locator("#prep-root input[data-k='place']").fill("x")
        pg.locator(nxt).click()
        pg.locator("#prep-root textarea[data-k='what']").fill("x")
        pg.locator(nxt).click()
        pg.locator("#prep-root input[data-k='present']").fill("x")
        pg.locator(nxt).click()
        for _ in range(80):
            if "Requirements not yet met" in title() or pg.locator("#prep-root [data-nav='submit']").count():
                break
            step()
        shot("s-review", "#prep-root .card.step")
        for _ in range(4):
            if pg.locator("#prep-root [data-nav='submit']").count():
                break
            pg.locator(nxt).click()
        pg.locator("#prep-root [data-nav='submit']").click()
        pg.wait_for_timeout(400)
        shot("s-track")
        pg.locator("#logout").click()

        # ---- court staff ----
        pg.locator("#home [data-enter='clerk']").click()
        shot("s-clerk-signin")
        pg.locator("#si-go").click()
        pg.locator("#clerk-root [data-act='open']").click()
        # The queue and the security levels are read from the database: wait for them, so the picture does not say "Loading".
        try:
            pg.wait_for_function("!/Loading/.test(document.getElementById('clerk-queue').textContent + document.getElementById('demo-levels').textContent)", timeout=10000)
        except Exception:
            pass
        shot("s-clerk")
        pg.locator("#clerk-root [data-act='return']").click()
        pg.locator("#rf-date").fill("2026-11-24")
        shot("s-return", "#clerk-root fieldset.rf")
        pg.locator("#clerk-root [data-act='send-return']").click()
        pg.locator("#tab-dash").click()
        pg.wait_for_timeout(300)
        shot("s-dash")
        pg.locator("#logout").click()

        # ---- the petitioner again, after the return ----
        pg.locator("#home [data-page='start']").click()
        pg.locator("#start [data-enter='filer']").click()
        pg.locator("#si-go").click()
        pg.wait_for_timeout(300)
        shot("s-returned")

        # ---- the fixed document goes back, and court staff accept it ----
        pg.locator("[data-fix]").first.click()
        pg.locator("#logout").click()
        pg.locator("#home [data-enter='clerk']").click()
        pg.locator("#si-go").click()
        pg.locator("#clerk-root [data-act='pass']").click()
        pg.wait_for_timeout(300)
        if not pg.locator("#clerk-root [data-next]").count():
            raise SystemExit("s-events: no court event button on screen after the filing was accepted")
        shot("s-events")
        b.close()


main()
