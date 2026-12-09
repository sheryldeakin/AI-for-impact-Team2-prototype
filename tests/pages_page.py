"""Every page of the site against the same layout and linking rules, at four widths.

    python -I tests/pages_page.py [chrome path]

Visits the first page, Before you start, How this site works, every reading page (Background, Court
forms and the interactive guide, Resources, Step by step), both sign-in pages, each part of the
petition, Track your filing, Clerk review and the Dashboard, at 390, 768, 1280 and 1600 wide.

On each: no sideways scroll; one heading; the heading (or, on a reading page, its side menu) starts
where the masthead's logo starts on a wide screen; the small line above a heading is the same size
and colour everywhere; the browser tab names the page; a public page past the first has a way back.
Then the links: every in-site link has a page to go to, every reading page is in its side menu
under its own heading, and every linked file is in the published folder. Exit 1 on any fault.
The database is blocked for the whole run.
"""
import os
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(HERE, "..", "indiana-filing.html").replace("\\", "/"))
DEPLOY = os.path.join(HERE, "..", "deploy", "indiana-filing-prototype")
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
WIDTHS = [390, 768, 1280, 1600]
SITE = "Protection order e-filing"
faults = []


def fault(m):
    faults.append(m)
    print("FAIL  " + m)


def ok(m):
    print("ok    " + m)


MEASURE = """() => {
  const vis = e => { if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && !e.closest('[hidden]') && getComputedStyle(e).visibility !== 'hidden'; };
  const all = s => Array.from(document.querySelectorAll(s)).filter(vis);
  const L = e => Math.round(e.getBoundingClientRect().left);
  const h1 = all('h1'), eb = all('.eyebrow'), nav = all('.bg-nav, #bg-nav, #gd-nav, #rs-nav, #st-nav')[0], words = all('.navrow .words')[0];
  return { W: document.documentElement.clientWidth, docW: document.documentElement.scrollWidth, h1s: h1.length, h1: h1[0] ? h1[0].textContent.trim() : '', h1L: h1[0] ? L(h1[0]) : -1,
    brandL: L(document.querySelector('.bar .brand')), navL: nav ? L(nav) : -1,
    eyebrows: eb.filter(e => h1[0] && e.parentNode === h1[0].parentNode).map(e => getComputedStyle(e).fontSize + ' ' + getComputedStyle(e).color),
    crumbs: all('.crumb button').map(e => Math.round(e.getBoundingClientRect().height)),
    wordsR: words ? Math.round(words.getBoundingClientRect().right) : -1, title: document.title,
    lead: all('.view .sub.lead').map(e => getComputedStyle(e).fontSize)[0] || '',
    h1Font: h1[0] ? getComputedStyle(h1[0]).fontFamily.split(',')[0].replace(/"/g, '') + ' ' + getComputedStyle(h1[0]).fontWeight : '',
    a11yIcon: (b => vis(b) && b.getBoundingClientRect().width <= 44 && b.textContent.trim() === 'Accessibility' && b.title === 'Accessibility')(document.getElementById('a11y-open')),
    barH: Math.round(document.querySelector('.bar').getBoundingClientRect().height), menu: vis(document.getElementById('bar-menu')), barLinks: all('.bar-links .bl').length,
    small: Array.from(document.querySelectorAll('main *, .bar *, .navrow *')).filter(e => vis(e) && Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 12 && parseFloat(getComputedStyle(e).fontSize) > 0).map(e => e.tagName.toLowerCase() + '.' + e.className + ' ' + getComputedStyle(e).fontSize).slice(0, 3),
    low: all('main .help, main .link, .crumb button').filter(e => e.getBoundingClientRect().height < 24).map(e => e.textContent.trim().slice(0, 30) + ' ' + Math.round(e.getBoundingClientRect().height) + 'px').slice(0, 3) };
}"""

LINKS = """() => {
  const q = s => Array.from(document.querySelectorAll(s));
  return {
    page: q('[data-page]').map(e => e.getAttribute('data-page')),
    doc: q('[data-doc]').map(e => [e.getAttribute('data-doc') + '-' + e.getAttribute('data-n'), !!document.getElementById(e.getAttribute('data-doc') + '-' + e.getAttribute('data-n'))]),
    bg: q('[data-bg]').map(e => ['bg-' + e.getAttribute('data-bg'), !!document.getElementById('bg-' + e.getAttribute('data-bg'))]),
    sec: q('[data-bgsec]').map(e => [e.getAttribute('data-bgsec'), !!document.getElementById(e.getAttribute('data-bgsec'))]),
    files: q('a[href]').map(e => e.getAttribute('href')).filter(h => /^[\\w-]+\\.html/.test(h)),
    ext: q('a[href^="http"]').filter(e => e.target !== '_blank' || !/noopener/.test(e.rel)).map(e => e.getAttribute('href')),
    sets: ['bg', 'gd', 'rs', 'st'].map(s => ({ set: s, pages: q('#' + s + ' .bg-page').map(p => p.querySelector('h1').textContent.trim()), nav: q('#' + s + '-nav > ul > li > button').map(b => b.textContent.trim()) })),
  };
}"""

seen = {}


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, headless=True)
        ctx = br.new_context(viewport={"width": 1280, "height": 900})
        ctx.route("**/rest/v1/**", lambda r: r.abort())
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(PAGE)
        pg.wait_for_timeout(400)
        links = pg.evaluate(LINKS)

        def snap(key, kind):
            """kind: 'first', 'public', 'doc', 'signin' or 'app'."""
            bad = []
            for w in WIDTHS:
                pg.set_viewport_size({"width": w, "height": 900})
                pg.wait_for_timeout(100)
                m = pg.evaluate(MEASURE)
                seen[(key, w)] = m
                if m["docW"] > m["W"] + 1:
                    bad.append("%d wide: the page scrolls sideways (%d)" % (w, m["docW"]))
                if m["h1s"] != 1:
                    bad.append("%d wide: %d headings" % (w, m["h1s"]))
                if w >= 1280:
                    edge = m["navL"] if kind == "doc" else m["h1L"]
                    if edge != m["brandL"]:
                        bad.append("%d wide: content starts at %d, the masthead at %d" % (w, edge, m["brandL"]))
                if kind == "first":
                    if m["title"] != SITE:
                        bad.append("the first page's tab reads %r" % m["title"])
                elif m["title"] != m["h1"] + " | " + SITE:
                    bad.append("%d wide: the tab reads %r under the heading %r" % (w, m["title"], m["h1"]))
                if kind in ("public", "doc"):
                    if not m["crumbs"]:
                        bad.append("%d wide: no way back above the heading" % w)
                    elif min(m["crumbs"]) < 24:
                        bad.append("%d wide: a way-back link is %dpx tall" % (w, min(m["crumbs"])))
                if m["small"]:
                    bad.append("%d wide: text under 12px: %s" % (w, m["small"]))
                if m["low"]:
                    bad.append("%d wide: links under 24px tall: %s" % (w, m["low"]))
                if m["barH"] > 100:
                    bad.append("%d wide: the masthead wraps to %dpx tall" % (w, m["barH"]))
                if w < 1280 and (not m["menu"] or m["barLinks"]):
                    bad.append("%d wide: the masthead shows %d links (Menu button shown: %s)" % (w, m["barLinks"], m["menu"]))
                if w >= 1280 and (m["menu"] or not m["barLinks"]):
                    bad.append("%d wide: the Menu button shows or the masthead links do not" % w)
                if w <= 1440 and not m["a11yIcon"]:
                    bad.append("%d wide: the Accessibility button is not its icon alone, or has lost its name" % w)
                if kind == "app" and w == 390 and m["wordsR"] > m["W"]:
                    bad.append("on a phone the wording switch ends at %d, past the %d screen" % (m["wordsR"], m["W"]))
            pg.set_viewport_size({"width": 1280, "height": 900})
            if bad:
                for b in bad:
                    fault("%s: %s" % (key, b))
            else:
                ok("%s: one heading, in line, no sideways scroll, named in the tab, at four widths" % key)

        def click(sel):
            pg.evaluate("s => document.querySelector(s).click()", sel)
            pg.wait_for_timeout(120)

        click('.bar [data-page="home"]'); snap("first page", "first")
        click('[data-page="start"]'); snap("Before you start", "public")
        click('.bar [data-page="info"]'); snap("How this site works", "public")
        for s in links["sets"]:
            for i in range(len(s["pages"])):
                pg.evaluate("([s, i]) => { const b = document.createElement('button'); b.setAttribute('data-doc', s); b.setAttribute('data-n', i); b.hidden = true; document.body.appendChild(b); b.click(); b.remove(); }", [s["set"], i])
                pg.wait_for_timeout(120)
                snap("%s page %d" % (s["set"], i + 1), "doc")
        click('.bar [data-page="home"]')
        click('[data-signin="filer"], [data-enter="filer"]'); snap("petitioner sign in", "signin")
        click("#si-other"); snap("court staff sign in", "signin")
        click("#si-other")
        pg.click("#si-go"); pg.wait_for_timeout(300)
        parts = pg.evaluate("() => Array.from(document.querySelectorAll('#view-prep .ph')).filter(e => e.getBoundingClientRect().width > 0).length")
        if parts < 2:
            fault("the petition's parts were not found (%d)" % parts)
        for i in range(parts):
            pg.evaluate("i => { const e = Array.from(document.querySelectorAll('#view-prep .ph')).filter(e => e.getBoundingClientRect().width > 0)[i]; (e.tagName === 'BUTTON' ? e : (e.querySelector('button') || e)).click(); }", i)
            pg.wait_for_timeout(150)
            snap("petition part %d" % (i + 1), "app")
        pg.click("#tab-track"); pg.wait_for_timeout(200); snap("Track your filing", "app")
        # the phone's Menu button opens the links, Escape closes them, and choosing a page closes them too
        pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(120)
        pg.click("#bar-menu"); pg.wait_for_timeout(100)
        opened = pg.evaluate("() => [document.getElementById('bar-menu').getAttribute('aria-expanded'), Array.from(document.querySelectorAll('.bar-links .bl, #logout, #a11y-open')).filter(e => e.getBoundingClientRect().height > 0).length]")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
        closed = pg.evaluate("() => [document.getElementById('bar-menu').getAttribute('aria-expanded'), Array.from(document.querySelectorAll('.bar-links .bl')).filter(e => e.getBoundingClientRect().height > 0).length, document.activeElement.id]")
        pg.click("#bar-menu"); pg.wait_for_timeout(100)
        pg.click(".bar-links .bl-rs"); pg.wait_for_timeout(150)
        went = pg.evaluate("() => [document.title, document.getElementById('bar-menu').getAttribute('aria-expanded')]")
        if opened[0] == "true" and opened[1] >= 6 and closed == ["false", 0, "bar-menu"] and went[0].startswith("Resources") and went[1] == "false":
            ok("on a phone Menu opens the links, Log out and Accessibility; Escape closes it; choosing a page goes there and closes it")
        else:
            fault("the phone's Menu button: opened %s, after Escape %s, after choosing Resources %s" % (opened, closed, went))
        pg.set_viewport_size({"width": 1280, "height": 900})
        pg.evaluate("() => document.querySelector('.bl-sign').click()"); pg.wait_for_timeout(150)
        click("#logout")
        click('[data-enter="clerk"], [data-signin="clerk"]')
        pg.click("#si-go"); pg.wait_for_timeout(400)
        snap("Clerk review", "app")
        pg.click("#tab-dash"); pg.wait_for_timeout(300); snap("Dashboard", "app")
        br.close()

    # the small line above a heading: one size and colour wherever it appears
    styles = {}
    for (key, w), m in seen.items():
        if w == 1280:
            for e in m["eyebrows"]:
                styles.setdefault(e, []).append(key)
    if len(styles) == 1 and list(styles)[0].startswith("13px"):
        ok("the small line above a heading is 13px in one colour on all %d pages that have one" % len(set(sum(styles.values(), []))))
    else:
        fault("the small line above a heading is drawn %d ways: %s" % (len(styles), {k: v[:3] for k, v in styles.items()}))
    a, b = seen[("Clerk review", 1280)]["lead"], seen[("Dashboard", 1280)]["lead"]
    (ok if a == b else fault)("the opening line of Clerk review and of the Dashboard are %s and %s" % (a, b))

    fonts = sorted(set(m["h1Font"] for (key, w), m in seen.items() if key != "first page"))
    (ok if len(fonts) == 1 else fault)("every page past the first sets its heading in one face and weight: %s" % fonts)
    for name in ("who-can-tell-you-what", "legal-help-storyboard", "legal-help-lesson", "ai-tools-lesson"):
        html = open(os.path.join(DEPLOY, name + ".html"), encoding="utf-8").read()
        need = {"the logo and name in its masthead link back to the site": '<a class="home" href="index.html"' in html and 'class="bar-mark"' in html,
                "the site's footer with Quick exit": 'class="site-foot"' in html and 'id="quick-exit"' in html and "weather.com" in html,
                "the site's name in the tab": (" | " + SITE + "</title>") in html,
                "a main heading": "<h1" in html}
        missing = [k for k, there in need.items() if not there]
        (fault if missing else ok)("%s.html has the site's frame%s" % (name, (": missing " + "; ".join(missing)) if missing else " (masthead, footer with Quick exit, tab name, main heading)"))

    # links
    known =["home", "start", "info", "gd", "rs", "st", "bg", "about"]
    bad = sorted(set(x for x in links["page"] if x not in known))
    (fault if bad else ok)("in-site links: %d, to pages that %s" % (len(links["page"]), ("do not exist: %s" % bad) if bad else "all exist"))
    for name in ("doc", "bg", "sec"):
        miss = [k for k, there in links[name] if not there]
        (fault if miss else ok)("%s links: %d, missing targets %s" % (name, len(links[name]), miss))
    for s in links["sets"]:
        (ok if s["pages"] == s["nav"] and s["pages"] else fault)("%s: %d pages, each in the side menu under its own heading%s" % (s["set"], len(s["pages"]), "" if s["pages"] == s["nav"] else " (menu %s, pages %s)" % (s["nav"], s["pages"])))
    gone = sorted(set(f for f in links["files"] if not os.path.exists(os.path.join(DEPLOY, f.split("#")[0].split("?")[0]))))
    (fault if gone else ok)("linked files in the published folder: %d, missing %s" % (len(set(links["files"])), gone))
    (fault if links["ext"] else ok)("outside links that do not open a new tab safely: %s" % links["ext"][:5])
    (fault if errs else ok)("script errors: %s" % errs[:3])

    print("\n%d fault(s)" % len(faults))
    sys.exit(1 if faults else 0)


main()
