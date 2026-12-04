"""Check the built page (explainer/who-can-tell-you-what.html) in a browser, as text.

usage: python -I explainer/check_page.py [path to chrome]
At 390, 1280 and 1600 pixels wide: no sideways scroll, nothing wider than the window, no script
error. In the light and dark themes: axe-core against WCAG 2.1 A and AA, and every button and
link measured against what is behind it (axe passes over equal colours). Then the moving parts:
the bar at the top lights the kind of help in view, a term shows the court's definition, the
two versions of the sentence switch, and the filter narrows the cards. Exit 1 on any fault.
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = "file:///" + os.path.join(HERE, "who-can-tell-you-what.html").replace("\\", "/")
AXE = os.path.join(os.path.dirname(HERE), "tests", "vendor", "axe.min.js")
CHROME = sys.argv[1] if len(sys.argv) > 1 else (os.environ.get("CHROME_PATH") or ("C:/Program Files/Google/Chrome/Application/chrome.exe" if os.name == "nt" else None))
fails = []


def check(ok, good, bad):
    print(("ok    " if ok else "FAIL  ") + (good if ok else bad))
    if not ok:
        fails.append(bad)


WIDE = """() => { const vw = document.documentElement.clientWidth, out = [];
  for (const e of document.querySelectorAll('body *')) { const r = e.getBoundingClientRect();
    if (r.width > 0 && (r.right > vw + 1 || r.left < -1) && !e.closest('.tbl') && !e.closest('.skip') && !e.closest('.sr')) out.push(e.tagName.toLowerCase() + '.' + e.className + ' ' + Math.round(r.left) + '..' + Math.round(r.right)); }
  return [document.documentElement.scrollWidth > vw + 1, out.slice(0, 5)]; }"""

CONTRAST = """() => {
  const rgb = s => { const m = s.match(/[\\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1 }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const out = [];
  for (const e of document.querySelectorAll('a, button, .v, .lv, .tag, h1, h2, h3, h4, p, dd, dt, li > span, th, td')) {
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (r.width < 2 || r.height < 2 || cs.visibility === 'hidden' || e.closest('[hidden], [aria-hidden="true"]')) continue;
    if (!Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    let bg = null;
    for (let p = e; p; p = p.parentElement) { const c = rgb(getComputedStyle(p).backgroundColor); if (c.a === 1) { bg = c; break; } }
    if (!bg) continue;
    const fg = rgb(cs.color), a = lum(fg), b = lum(bg), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const px = parseFloat(cs.fontSize), big = px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700);
    if (ratio < (big ? 3 : 4.5)) out.push(e.tagName.toLowerCase() + '.' + e.className + ' "' + e.textContent.trim().slice(0, 30) + '" ' + (Math.round(ratio * 100) / 100));
  }
  return out;
}"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME)
        for w, h in ((390, 780), (1280, 800), (1600, 900)):
            pg = b.new_page(viewport={"width": w, "height": h})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(PAGE)
            pg.wait_for_timeout(500)
            scroll, wide = pg.evaluate(WIDE)
            check(not scroll and not wide, "%dpx: nothing is wider than the window" % w, "%dpx: sideways scroll %s, too wide: %s" % (w, scroll, wide))
            check(not errs, "%dpx: no script errors" % w, "%dpx: script errors %s" % (w, errs[:2]))
            if w == 1280:
                tops = pg.evaluate("Array.from(document.querySelectorAll('#kinds .kind')).map(e => Math.round(e.getBoundingClientRect().top))")
                check(len(tops) == 4 and len(set(tops)) == 1, "the four kinds sit in one row", "the four kinds are not in one row: %s" % tops)
                ai = pg.evaluate("""(() => { const t = s => Array.from(document.querySelectorAll(s)).map(e => Math.round(e.getBoundingClientRect().top));
                  return { kinds: t('#ai .bykind .kind'), sides: t('#ai .side'), tiles: document.querySelectorAll('#ai .tile').length,
                    voices: Array.from(document.querySelectorAll('#ai .side')).map(s => s.querySelectorAll('.voice').length),
                    bare: Array.from(document.querySelectorAll('#ai .voice')).filter(v => !v.querySelector('a[href^=http]') || !v.querySelector('.force') || v.querySelector('p').textContent.length < 40).length }; })()""")
                check(len(ai["kinds"]) == 4 and len(set(ai["kinds"])) == 1, "where AI tools stand: the four kinds sit in one row", "the AI section's four kinds are %s" % ai["kinds"])
                check(len(ai["sides"]) == 3 and len(set(ai["sides"])) == 1 and min(ai["voices"]) >= 3, "the three positions sit side by side, each with at least three voices", "the positions are %s with %s voices" % (ai["sides"], ai["voices"]))
                check(ai["bare"] == 0 and ai["tiles"] == 6, "every voice has its words, its standing and a source, and there are six figures", "%d voices are incomplete, %d figures" % (ai["bare"], ai["tiles"]))
                cols = pg.evaluate("(() => { const a = document.querySelector('#q1 .ask').getBoundingClientRect(), s = document.querySelector('#q1 .answers').getBoundingClientRect(); return a.right <= s.left; })()")
                check(cols, "a question sits beside its answers", "a question does not sit beside its answers")
            pg.close()

        pg = b.new_page(viewport={"width": 1280, "height": 800})
        for theme in ("light", "dark"):
            pg.goto(PAGE)
            pg.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
            pg.wait_for_timeout(300)
            low = pg.evaluate(CONTRAST)
            check(not low, "%s: every heading, line, button and link stands out from what is behind it" % theme, "%s: low contrast: %s" % (theme, low[:6]))
            pg.add_script_tag(path=AXE)
            res = pg.evaluate("() => axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}})")
            v = ["%s (%s)" % (x["help"], x["nodes"][0]["target"][0]) for x in res["violations"]]
            check(not v, "%s: no WCAG 2.1 A or AA fault" % theme, "%s: %s" % (theme, v[:5]))

        # The moving parts.
        pg.goto(PAGE)
        pg.wait_for_timeout(300)
        lit = []
        pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")  # the page scrolls smoothly; the check should not wait on that
        for n, want in enumerate(pg.evaluate("Array.from(document.querySelectorAll('.scene')).map(s => s.getAttribute('data-lights'))")):
            pg.evaluate("n => document.getElementById('q' + (n + 1)).querySelector('.answers').scrollIntoView({block: 'center'})", n)
            pg.wait_for_timeout(250)
            lit.append((want, pg.evaluate("(document.querySelector('.line li.on') || {getAttribute: () => ''}).getAttribute('data-kind')")))
        check(all(a == b_ for a, b_ in lit) and len(lit) == 5, "the bar at the top lights the kind of help for each of the five questions", "the bar lit %s" % lit)
        box = pg.locator("[data-terms]")
        before = box.locator(".def").text_content()
        box.locator("button[data-def]").nth(1).click()
        after = box.locator(".def").text_content()
        check(before != after and "emotional distress" in after and box.locator("button[aria-pressed='true']").count() == 1, "tapping a term shows the court's definition of it", "the term did not change the definition shown")
        rw = pg.locator("[data-rewrite]")
        rw.locator("button[data-show='simple']").click()
        check(rw.locator("[data-view='simple']").is_visible() and not rw.locator("[data-view='court']").is_visible() and rw.locator("[data-view='simple'] mark").count() == 3,
              "the simpler version shows with its three changed phrases marked", "the two versions did not switch")
        check(rw.locator("[data-view='court'] mark").count() == 4 and rw.locator(".changes li").count() == 4, "the court's sentence has four marked phrases and four explanations", "the marks and the explanations do not match")
        total = pg.locator(".card").count()
        pg.locator(".filters button[data-fam='lawyers']").click()
        shown = pg.evaluate("Array.from(document.querySelectorAll('.card')).filter(c => c.getBoundingClientRect().height > 0).length")
        check(0 < shown < total and pg.locator("#shown").text_content() == str(shown), "the filter narrows %d cards to %d and says so" % (total, shown), "the filter showed %d of %d" % (shown, total))
        pg.locator(".filters button[data-fam='all']").click()
        check(pg.locator("#shown").text_content() == str(total), "All shows every card again", "All did not restore the cards")
        heights = pg.evaluate("Array.from(document.querySelectorAll('.card')).filter(c => !c.querySelector('h4') || c.getBoundingClientRect().height < 80).length")
        check(heights == 0, "every card has a name and a body", "%d cards are empty" % heights)
        b.close()
    print("%d failing" % len(fails))
    sys.exit(1 if fails else 0)


main()
