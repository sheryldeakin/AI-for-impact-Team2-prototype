"""Accessibility scan against WCAG 2.1 Level A and AA.

    python -I tests/a11y_page.py [chrome path]

Runs axe-core (tests/vendor/axe.min.js) on every step of the petition, on Track and on the
clerk page, in the light and the dark theme, then walks the first page with the keyboard and
checks that focus is visible and lands on something with a name. Prints one line per rule
broken, with how many elements and an example. Exit 1 on any fault.
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(HERE, "..", "indiana-filing.html").replace("\\", "/"))
PAGE_PLAIN = PAGE
PAGE += ("&" if "?" in PAGE else "?") + "controls=1"
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
AXE = os.path.join(HERE, "vendor", "axe.min.js")
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]
found = {}  # (theme, rule) -> [help, count, example, where]

# axe-core does not report text whose colour equals its background: at a ratio of exactly 1 to 1 it
# files the element as "could not tell" instead of as a fault. A navy link label on a navy button
# passed every scan that way (25 November 2026). So each scan also measures every visible button
# and link itself: the text colour against the first solid background behind it.
CONTROLS = """() => {
  const rgb = s => { const m = s.match(/[\\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1 }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const out = [];
  for (const e of document.querySelectorAll('a, button, .btn')) {
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (r.width < 2 || r.height < 2 || cs.visibility === 'hidden' || e.disabled || e.closest('[inert], [hidden], [aria-hidden="true"]')) continue;
    if (!Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim()) && !e.querySelector('span, b, strong')) continue;
    let bg = null, picture = false;
    for (let p = e; p; p = p.parentElement) {
      const ps = getComputedStyle(p);
      if (ps.backgroundImage !== 'none') { picture = true; break; }
      if (+ps.opacity < 1) { picture = true; break; }
      const c = rgb(ps.backgroundColor);
      if (c.a === 1) { bg = c; break; }
      if (c.a > 0) { picture = true; break; }
    }
    if (picture) continue;
    if (!bg) bg = rgb(getComputedStyle(document.documentElement).colorScheme.indexOf('dark') >= 0 ? 'rgb(0,0,0)' : 'rgb(255,255,255)');
    const fg = rgb(cs.color);
    if (fg.a < 1) continue;
    const a = lum(fg), b = lum(bg), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const px = parseFloat(cs.fontSize), big = px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700);
    if (ratio < (big ? 3 : 4.5)) out.push([(e.id ? '#' + e.id : e.tagName.toLowerCase() + (e.className && e.className.baseVal === undefined ? '.' + String(e.className).trim().split(/\\s+/).join('.') : '')), e.textContent.trim().slice(0, 40), Math.round(ratio * 100) / 100, cs.color, 'rgb(' + bg.r + ', ' + bg.g + ', ' + bg.b + ')']);
  }
  return out;
}"""


def scan(pg, theme, where):
    for sel, text, ratio, fg, bg in pg.evaluate(CONTROLS):
        key = (theme, "control-contrast")
        if key not in found:
            found[key] = ["A button or link must stand out from what is behind it (measured here, since axe-core passes over equal colours)", 0, sel, where, "\"%s\" is %s on %s, a ratio of %s to 1" % (text, fg, bg, ratio), set()]
        if (sel, text) not in found[key][5]:
            found[key][5].add((sel, text))
            found[key][1] += 1
    res = pg.evaluate("(tags) => axe.run(document, {runOnly: {type: 'tag', values: tags}})", TAGS)
    for v in res["violations"]:
        key = (theme, v["id"])
        n = v["nodes"]
        ex = n[0]["target"][0] if n else ""
        summary = (n[0].get("failureSummary") or "").replace("\n", " ")[:160] if n else ""
        if key not in found:
            found[key] = [v["help"], 0, ex, where, summary, set()]
        for node in n:
            t = str(node["target"][0])
            if t not in found[key][5]:
                found[key][5].add(t)
                found[key][1] += 1


def answer(pg):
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
    nxt = pg.locator("#prep-root [data-nav='next']")
    if nxt.count() and nxt.is_enabled():
        nxt.click()
        return True
    sk = pg.locator("#prep-root [data-nav='skip']")
    if sk.count():
        sk.click()
        return True
    if not nxt.count():
        return False
    answer(pg)
    nxt.click()
    return True


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    steps = 0
    for theme in ("light", "dark"):
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, color_scheme=theme)
        pg = ctx.new_page()
        pg.goto(PAGE)
        pg.wait_for_timeout(400)
        pg.add_script_tag(path=AXE)
        seen = set()
        for _ in range(80):
            t = pg.locator("#st-t").inner_text() if pg.locator("#st-t").count() else "?"
            # the incidents step keeps one title across its four questions, so its eyebrow tells them apart
            sub = pg.locator("#prep-root .inc-top .eyebrow")
            if sub.count():
                t += " / " + sub.inner_text()
            if t in seen:
                break
            seen.add(t)
            scan(pg, theme, "Prepare: " + t[:50])
            # open the first help chip, if any, so the guide's answer is scanned too
            chip = pg.locator("#prep-root .help").first
            if chip.count() and len(seen) in (1, 4):
                chip.click()
                pg.wait_for_timeout(150)
                scan(pg, theme, "Prepare with guide open: " + t[:40])
            if not advance(pg):
                break
        steps = max(steps, len(seen))
        for tab in pg.locator("[role=tab], .tabs button").all():
            name = tab.inner_text().strip()
            tab.click()
            pg.wait_for_timeout(250)
            scan(pg, theme, "Tab: " + name)
        # each of the dashboard's own tabs, the view of this browser tab's counts, and the guide opened from there
        for k in range(pg.locator("#dash-root .dz-tabs [role=tab]").count()):
            dt = pg.locator("#dash-root .dz-tabs [role=tab]").nth(k)
            name = dt.inner_text().strip()
            dt.click()
            pg.wait_for_timeout(150)
            scan(pg, theme, "Dashboard: " + name)
        pg.locator("#dash-switch [data-dz='session']").click()
        scan(pg, theme, "Dashboard: This browser tab")
        # the pause page a filer reaches with "Take a break"
        pg.locator("#tab-prep").click()
        pg.locator("[data-restart]").click()
        for _ in range(60):
            if pg.locator("#prep-root [data-pause]").count():
                break
            if not advance(pg):
                break
        if pg.locator("#prep-root [data-pause]").count():
            pg.locator("#prep-root [data-pause]").click()
            scan(pg, theme, "Prepare: Take a break")
        else:
            found[(theme, "no-pause-page")] = ("the Take a break page could not be reached", 1, "", "Prepare", "the scan never reached the incidents step", None)
        # The home page, the sign-in page and the signed-in bar, as a visitor sees them.
        # Outside test mode the site would save a usability run marked "person" to the real database: block that call.
        pg.route("**/rpc/record_usability_run*", lambda route: route.abort())
        pg.goto(PAGE_PLAIN)
        pg.wait_for_timeout(300)
        pg.add_script_tag(path=AXE)
        scan(pg, theme, "Landing page")
        pg.locator(".hero-link[data-page='info']").click()
        scan(pg, theme, "How this site works")
        for n in ("0", "1"):
            pg.locator("#info [data-doc='st'][data-n='%s']" % n).click() if n == "0" else pg.locator("#st-nav [data-doc='st'][data-n='1']").click()
            scan(pg, theme, "Step by step " + n)
        pg.locator("#it-gd").click()
        for n in ("0", "1", "2"):
            pg.locator("#gd-nav [data-doc='gd'][data-n='%s']" % n).click()
            scan(pg, theme, "Court forms and the interactive guide " + n)
        pg.locator("#it-rs").click()
        scan(pg, theme, "Resources")
        pg.locator("#it-info").click()
        pg.locator("#info [data-bg='0']").click()
        for n in ("0", "1", "2"):
            pg.locator("#bg-nav [data-bg='%s']" % n).click()
            scan(pg, theme, "Background page " + n)
        pg.locator("#bg-back").click()
        pg.locator("#home [data-page='start']").click()
        scan(pg, theme, "Before you start page")
        pg.locator("#start [data-enter='filer']").click()
        scan(pg, theme, "Sign-in page")
        pg.locator("#si-go").click()
        scan(pg, theme, "Signed in as a petitioner")
        ctx.close()

    # Keyboard: Tab through the first page; every stop must be visible, named and show focus
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.goto(PAGE)
    pg.wait_for_timeout(400)
    kb = []
    stops = 0
    for _ in range(60):
        pg.keyboard.press("Tab")
        info = pg.evaluate("""() => {
            const e = document.activeElement;
            if (!e || e === document.body) return null;
            const cs = getComputedStyle(e);
            const r = e.getBoundingClientRect();
            const name = (e.getAttribute('aria-label') || e.innerText || e.value || e.title || e.getAttribute('placeholder') || '').trim();
            const lab = e.id ? document.querySelector('label[for="' + e.id + '"]') : null;
            const on = (s) => (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0) || s.boxShadow !== 'none';
            const ring = on(cs) || (e.parentElement && on(getComputedStyle(e.parentElement)));
            return {tag: e.tagName, cls: e.className && e.className.toString().slice(0, 40), named: !!(name || lab || e.closest('label')), ring: ring, shown: r.width > 0 && r.height > 0};
        }""")
        if not info:
            continue
        stops += 1
        d = "%s.%s" % (info["tag"], info["cls"])
        if not info["named"]:
            kb.append("keyboard stop with no name: " + d)
        if not info["ring"]:
            kb.append("keyboard stop with no visible focus: " + d)
        if not info["shown"]:
            kb.append("keyboard stop that is not visible: " + d)
    ctx.close()
    b.close()

faults = 0
print("scanned %d petition steps and the tabs, light and dark" % steps)
for (theme, rule), (helptext, n, ex, where, summary, _) in sorted(found.items()):
    faults += 1
    print("FAIL  [%s] %s: %s (%d elements, e.g. %s on '%s') %s" % (theme, rule, helptext, n, ex, where, summary))
for m in sorted(set(kb)):
    faults += 1
    print("FAIL  " + m)
if stops < 5:
    faults += 1
    print("FAIL  the keyboard reached only %d controls on the first page" % stops)
else:
    print("ok    keyboard reached %d controls on the first page" % stops)
print("%d fault(s)" % faults)
sys.exit(1 if faults else 0)
