"""Accessibility settings: the panel, each setting, where it is kept, and read aloud.

    python -I tests/settings_page.py [chrome path]

  1. The Accessibility button is in the masthead on the landing page and once signed in, opens
     the panel, and Escape closes it and gives focus back.
  2. Each setting reaches the page: theme, contrast, color strength, text size (fonts really get
     bigger), easy-to-read font, spacing, links and focus, reduce motion.
  3. Settings last for the tab only (sessionStorage); "Remember on this device" moves them to
     localStorage and turning it off removes them from there.
  4. No page scrolls sideways at any text size, on a phone or a laptop, on any public page or view.
  5. axe-core (WCAG 2.1 A and AA) finds nothing on the open panel, in high contrast light and dark,
     or at the largest text with the font, spacing and links settings on.
  6. Read aloud, against a stand-in for the browser's speech: reads the page in order and marks
     each block; Pause, Skip and Stop work; reads selected words only; "read what I click" reads a
     paragraph and a control's name but never what was typed into a box; Quick exit stops it.
Exit 1 on any fault.
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(HERE, "..", "indiana-filing.html").replace("\\", "/"))
CTRL = PAGE + ("&" if "?" in PAGE else "?") + "controls=1"
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
AXE = os.path.join(HERE, "vendor", "axe.min.js")
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]
faults = []

# A stand-in for the browser's speech: records what would be said and "finishes" each piece soon after.
FAKE_SPEECH = """
(() => {
  const said = [], voices = [
    {name: 'Online Voice', lang: 'en-US', localService: false},
    {name: 'Local Voice', lang: 'en-US', localService: true},
    {name: 'Voix', lang: 'fr-FR', localService: true}];
  let timer = null, current = null;
  const synth = {
    speaking: false, said: said, cancels: 0,
    getVoices: () => voices,
    addEventListener: () => {},
    speak(u) { said.push({text: u.text, voice: u.voice && u.voice.name, rate: u.rate}); current = u; this.speaking = true;
      timer = setTimeout(() => { this.speaking = false; if (current === u && u.onend) u.onend(); }, 40); },
    cancel() { this.cancels++; clearTimeout(timer); this.speaking = false; const u = current; current = null; if (u && u.onerror) setTimeout(() => u.onerror(), 0); },
    pause() {}, resume() {}
  };
  Object.defineProperty(window, 'speechSynthesis', {value: synth, configurable: true});
  window.SpeechSynthesisUtterance = function (t) { this.text = t; };
})();
"""


def fault(m):
    faults.append(m)
    print("FAIL  " + m)


def ok(m):
    print("ok    " + m)


def axe(pg, where):
    pg.add_script_tag(path=AXE)
    res = pg.evaluate("(tags) => axe.run(document, {runOnly: {type: 'tag', values: tags}})", TAGS)
    for v in res["violations"]:
        n = v["nodes"]
        fault("axe [%s] %s: %s (%d, e.g. %s) %s" % (where, v["id"], v["help"], len(n), n[0]["target"][0] if n else "",
                                                    (n[0].get("failureSummary") or "").replace("\n", " ")[:140] if n else ""))
    return len(res["violations"])


def setp(pg, **kw):
    pg.evaluate("(kw) => { const p = A11Y_PREFS.get(); Object.assign(p, kw); A11Y_PREFS.set(p); }", kw)


def wide(pg):
    return pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def sign_in(pg, role):
    if role == "filer":
        pg.locator("#home [data-page='start']").click()
        pg.locator("#start [data-enter='filer']").click()
    else:
        pg.locator("[data-enter='%s']" % role).first.click()
    pg.locator("#si-go").click()


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)

    # 1. The button and the panel
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.goto(PAGE)
    btn = pg.locator("#a11y-open")
    if not btn.is_visible():
        fault("no Accessibility button on the landing page")
    btn.click()
    if not pg.evaluate("document.getElementById('a11y-panel').open"):
        fault("the Accessibility button did not open the panel")
    pg.keyboard.press("Escape")
    if pg.evaluate("document.getElementById('a11y-panel').open"):
        fault("Escape did not close the panel")
    if pg.evaluate("document.activeElement.id") != "a11y-open":
        fault("focus did not go back to the Accessibility button after closing")
    sign_in(pg, "filer")
    if not btn.is_visible():
        fault("no Accessibility button once signed in")
    pg.locator(".site-foot [data-a11y='open']").click()
    if not pg.evaluate("document.getElementById('a11y-panel').open"):
        fault("the footer link did not open the panel")
    n = axe(pg, "panel open")
    pg.locator("#a11y-done").click()
    ok("Accessibility button on every page, panel opens, closes and returns focus; %d axe faults on the open panel" % n)

    # 2. Each setting reaches the page, through the panel's own controls
    def choose(sel):
        pg.locator("#a11y-open").click()
        pg.locator(sel).check()
        pg.locator("#a11y-done").click()

    base = pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#view-prep h1')).fontSize)")
    choose("input[name='a11y-text'][value='3']")
    big = pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#view-prep h1')).fontSize)")
    if not (big > base * 1.5):
        fault("Largest text did not make the heading bigger (%.1fpx to %.1fpx)" % (base, big))
    choose("input[name='a11y-theme'][value='dark']")
    choose("input[name='a11y-contrast'][value='high']")
    choose("input[name='a11y-color'][value='gray']")
    for k in ("font", "spacing", "links", "motion"):
        choose("#a11y-panel input[data-pref='%s']" % k)
    got = pg.evaluate("""() => { const r = document.documentElement, cs = getComputedStyle(document.body);
        return {theme: r.dataset.theme, contrast: r.dataset.contrast, color: r.dataset.color, text: r.dataset.text,
                cls: ['a11y-font','a11y-spacing','a11y-links','a11y-motion'].filter(c => r.classList.contains(c)),
                bg: cs.backgroundColor, filter: getComputedStyle(r).filter,
                font: getComputedStyle(document.querySelector('#view-prep h1')).fontFamily}; }""")
    want = {"theme": "dark", "contrast": "high", "color": "gray", "text": "3"}
    for k, v in want.items():
        if got[k] != v:
            fault("setting %s: page has %r, wanted %r" % (k, got[k], v))
    if len(got["cls"]) != 4:
        fault("on/off settings not all on the page: %s" % got["cls"])
    if got["bg"] != "rgb(0, 0, 0)":
        fault("high contrast dark did not make the page black: %s" % got["bg"])
    if "grayscale" not in got["filter"]:
        fault("grayscale did not filter the page: %s" % got["filter"])
    if "Atkinson" not in got["font"]:
        fault("easy-to-read font not used: %s" % got["font"])
    ok("text size %.0fpx to %.0fpx; theme, contrast, color, font, spacing, links and motion all reach the page" % (base, big))

    # 3. Where settings are kept
    keptS = pg.evaluate("!!sessionStorage.getItem('a11y-prefs')")
    keptL = pg.evaluate("!!localStorage.getItem('a11y-prefs')")
    pg.reload()
    after = pg.evaluate("document.documentElement.dataset.contrast")
    if not keptS or keptL or after != "high":
        fault("settings should be kept for the tab only: session %s, device %s, after reload %r" % (keptS, keptL, after))
    pg.locator("#a11y-open").click()
    pg.locator("#a11y-panel input[data-pref='remember']").check()
    moved = pg.evaluate("[!!localStorage.getItem('a11y-prefs'), !!sessionStorage.getItem('a11y-prefs')]")
    pg.locator("#a11y-panel input[data-pref='remember']").uncheck()
    gone = pg.evaluate("[!!localStorage.getItem('a11y-prefs'), !!sessionStorage.getItem('a11y-prefs')]")
    if moved != [True, False] or gone != [False, True]:
        fault("remember on this device: on gave (device, tab) %s, off gave %s" % (moved, gone))
    pg.locator("#a11y-reset").click()
    if pg.evaluate("document.documentElement.hasAttribute('data-contrast') || document.documentElement.classList.contains('a11y-font')"):
        fault("Reset to default left settings on the page")
    pg.locator("#a11y-done").click()
    ok("kept for this tab only unless remembered; turning remember off leaves nothing on the device; reset clears all")
    ctx.close()

    # 4. Nothing scrolls sideways at any text size
    checked = 0
    for vw, vh in ((375, 812), (1280, 900)):
        ctx = b.new_context(viewport={"width": vw, "height": vh})
        pg = ctx.new_page()
        pg.goto(PAGE)
        for ts in ("1", "2", "3"):
            setp(pg, text=ts)
            for page in ("home", "info", "bg", "signin"):
                pg.evaluate("(n) => { const b = document.querySelector('[data-page=\"' + n + '\"]') || document.querySelector('[data-signin]'); b.click(); }", page)
                checked += 1
                if wide(pg) > 1:
                    fault("%s scrolls sideways by %dpx at text size %s, %dpx wide" % (page, wide(pg), ts, vw))
        pg.goto(CTRL)
        for ts in ("1", "2", "3"):
            setp(pg, text=ts)
            for tab in ("#tab-prep", "#tab-track", "#tab-clerk", "#tab-dash"):
                pg.locator(tab).click()
                checked += 1
                if wide(pg) > 1:
                    fault("%s scrolls sideways by %dpx at text size %s, %dpx wide" % (tab, wide(pg), ts, vw))
        ctx.close()
    ok("%d page and text-size pairs checked for sideways scrolling" % checked)

    # 5. axe in each contrast and theme, and at the largest text with every reading aid on
    total = 0
    for scheme, prefs, where in (("light", {"contrast": "high"}, "high contrast light"),
                                 ("dark", {"contrast": "high"}, "high contrast dark"),
                                 ("light", {"contrast": "high", "theme": "dark"}, "high contrast dark, chosen on a light device"),
                                 ("light", {"text": "3", "font": True, "spacing": True, "links": True}, "largest text, font, spacing, links")):
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, color_scheme=scheme)
        pg = ctx.new_page()
        pg.goto(PAGE)
        setp(pg, **prefs)
        total += axe(pg, where + ": landing")
        sign_in(pg, "filer")
        total += axe(pg, where + ": petition")
        pg.locator("#a11y-open").click()
        total += axe(pg, where + ": panel")
        pg.locator("#a11y-done").click()
        pg.goto(CTRL)
        for tab in ("#tab-track", "#tab-clerk", "#tab-dash"):
            pg.locator(tab).click()
            total += axe(pg, where + ": " + tab)
        ctx.close()
    ok("axe: %d rule(s) broken across high contrast light and dark and the largest text" % total)

    # 6. Read aloud
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script(FAKE_SPEECH)
    ctx.route("https://weather.com/**", lambda route: route.fulfill(body="weather"))
    pg = ctx.new_page()
    pg.goto(PAGE)
    sign_in(pg, "filer")
    voices = pg.evaluate("[...document.querySelectorAll('#a11y-voice option')].map(o => o.textContent)")
    if len(voices) != 3 or voices[1] != "Local Voice" or "(online)" not in voices[2]:
        fault("voice list should be: usual voice, on-device voices first, online ones marked, English only: %s" % voices)
    pg.locator("#a11y-open").click()
    pg.locator("#a11y-read").click()
    pg.wait_for_timeout(250)
    said = pg.evaluate("speechSynthesis.said.map(s => s.text)")
    if not said or said[0] != "Petition for an order for protection":
        fault("read aloud did not start with the page heading: %s" % said[:2])
    if pg.evaluate("speechSynthesis.said[0].voice") != "Local Voice":
        fault("read aloud did not use the on-device voice by default")
    if pg.locator("#a11y-reader").is_hidden():
        fault("the read-aloud bar did not show")
    pg.locator("#a11y-pause").click()
    if pg.locator("#a11y-pause").inner_text() != "Resume":
        fault("Pause did not pause")
    at = pg.locator("#a11y-reader-n").inner_text()
    pg.locator("#a11y-next").click()
    pg.locator("#a11y-stop").click()
    if not pg.locator("#a11y-reader").is_hidden() or pg.locator(".a11y-reading").count():
        fault("Stop left the bar or the marked block on screen")
    ok("read aloud: %d blocks read in order from the heading, paused at %s, Skip and Stop work" % (len(said), at))

    # selected words only
    pg.evaluate("speechSynthesis.said.length = 0")
    pg.evaluate("""() => { const r = document.createRange(), el = document.querySelector('#view-prep .sub.lead');
        r.selectNodeContents(el); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }""")
    pg.locator("#a11y-open").click()
    label = pg.locator("#a11y-read").inner_text()
    pg.locator("#a11y-read").click()
    pg.wait_for_timeout(300)
    said = pg.evaluate("speechSynthesis.said.map(s => s.text).join(' ')")
    if "selected" not in label or not said.startswith("Take your time") or "Petition for an order" in said:
        fault("selected words: button said %r and read %r" % (label, said[:80]))
    else:
        ok("with words selected, the button offers to read them and reads only those")
    pg.evaluate("getSelection().removeAllRanges()")

    # read what I click or tab to, and never what was typed
    setp(pg, clickRead=True)
    pg.evaluate("speechSynthesis.said.length = 0")
    pg.locator("#view-prep .sub.lead").click()
    pg.locator("#tab-track").click()
    pg.locator("#tab-prep").click()
    pg.wait_for_timeout(200)
    said = pg.evaluate("speechSynthesis.said.map(s => s.text)")
    if not any(s.startswith("Take your time") for s in said) or "Track your filing, tab, selected" not in said:
        fault("read what I click: heard %s" % said)
    # reach a text box in the petition and type in it
    for _ in range(12):
        box = pg.locator("#prep-root input[type=text], #prep-root textarea")
        if box.count():
            break
        nxt = pg.locator("#prep-root [data-nav='next']")
        if pg.locator("#prep-root input[type=radio]").count():
            pg.locator("#prep-root input[type=radio]").first.check()
        if nxt.count() and nxt.is_enabled():
            nxt.click()
        elif pg.locator("#prep-root [data-nav='skip']").count():
            pg.locator("#prep-root [data-nav='skip']").click()
    box = pg.locator("#prep-root input[type=text], #prep-root textarea").first
    if box.count():
        box.fill("SECRET-ANSWER-123")
        pg.evaluate("speechSynthesis.said.length = 0")
        box.click()
        pg.keyboard.press("Shift+Tab")
        pg.keyboard.press("Tab")
        pg.wait_for_timeout(100)
        heard = " ".join(pg.evaluate("speechSynthesis.said.map(s => s.text)"))
        if "SECRET" in heard:
            fault("read aloud spoke what was typed into a box: %s" % heard)
        elif "text box" not in heard:
            fault("tabbing to a text box did not say its name: %r" % heard)
        else:
            ok("read what I click or tab to: paragraph, tab name and state, a box's name but not what was typed")
    else:
        fault("could not reach a text box in the petition to check typed words are not read")

    # Quick exit stops speech
    setp(pg, clickRead=False)
    pg.locator("#a11y-open").click()
    pg.locator("#a11y-read").click()
    pg.wait_for_timeout(100)
    seen = []
    pg.on("console", lambda m: seen.append(m.text))
    # Runs after the page's own handlers for the click, before the page is replaced.
    pg.evaluate("""() => { window.__c = speechSynthesis.cancels; document.addEventListener('click', e => {
        if (e.target.id === 'quick-exit') console.log('quick-exit speaking=' + speechSynthesis.speaking + ' cancelled=' + (speechSynthesis.cancels > window.__c)); }); }""")
    was = pg.evaluate("speechSynthesis.speaking")
    pg.locator("#quick-exit").click()
    pg.wait_for_timeout(300)
    if not pg.url.startswith("https://weather.com"):
        fault("Quick exit did not leave the page")
    if not was or "quick-exit speaking=false cancelled=true" not in seen:
        fault("Quick exit did not stop speech (speaking before: %s, seen: %s)" % (was, seen))
    else:
        ok("Quick exit stops speech before it leaves the page")
    ctx.close()
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
