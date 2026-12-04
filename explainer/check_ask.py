"""Check the question story (explainer/legal-help-questions.html) in a browser, as text.

usage: python -I explainer/check_ask.py [path to chrome.exe]
At a phone, a laptop and a wide width it scrolls to each of the steps in ask.json and waits for
the movement to finish, then reads the page: the step's room is the one showing and fills the
picture, with the people it should hold; exactly one caption shows, fixed in place and whole,
and on a wide screen every caption is centred on the same spot; a step with a panel shows every
piece of it and nothing from another step; nothing leaves the panel or overlaps; the page does
not scroll sideways; no caption shows over the page's opening; and there are no script errors.
Then: with reduced motion each panel is complete at once; with scripts off the picture is left
out and each step says in text what its panel would have shown; and in the light and the dark
theme every line stands out from what is behind it, with no WCAG 2.1 A or AA fault.
Exit 1 on any fault.
"""
import importlib.util
import io
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("check_scroll", os.path.join(HERE, "check_scroll.py"))
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)  # for the contrast measurement, the scroll-to-step move, and where Chrome and axe are
PAGE = "file:///" + os.path.join(HERE, "legal-help-questions.html").replace("\\", "/")
STEPS = json.load(io.open(os.path.join(HERE, "ask.json"), encoding="utf-8"))["steps"]
PEOPLE = {"hall_ask": 2, "hall_no": 2, "office_lawyer": 2, "court_ask": 2}  # every other room holds one person
fails = []


def check(ok, good, bad):
    print(("ok    " if ok else "FAIL  ") + (good if ok else bad))
    if not ok:
        fails.append(bad)


STATE = """() => {
  const st = document.querySelector('.stage'), box = st.getBoundingClientRect(), panel = st.querySelector('.panel'), pn = panel.getBoundingClientRect(), vw = document.documentElement.clientWidth;
  const scene = st.getAttribute('data-scene');
  const shown = e => { for (let p = e; p && p !== st.parentElement; p = p.parentElement) { const c = getComputedStyle(p); if (c.visibility === 'hidden' || c.display === 'none' || +c.opacity < 0.95) return false; } const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
  const faint = e => { for (let p = e; p && p !== st.parentElement; p = p.parentElement) { const c = getComputedStyle(p); if (c.visibility === 'hidden' || c.display === 'none' || +c.opacity < 0.05) return true; } return false; };
  const mine = st.querySelector('.layer[data-for="' + scene + '"]');
  const pieces = mine ? Array.from(mine.querySelectorAll('.rv')) : [];
  const out = [], clash = [];
  for (const e of pieces) { const r = e.getBoundingClientRect(); if (r.left < pn.left - 1 || r.right > pn.right + 1 || r.top < pn.top - 1 || r.bottom > pn.bottom + 1) out.push(e.className + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); }
  for (let i = 0; i < pieces.length; i++) for (let j = i + 1; j < pieces.length; j++) { if (pieces[i].contains(pieces[j]) || pieces[j].contains(pieces[i])) continue; const a = pieces[i].getBoundingClientRect(), b = pieces[j].getBoundingClientRect();
    if (a.left < b.right - 2 && b.left < a.right - 2 && a.top < b.bottom - 2 && b.top < a.bottom - 2) clash.push(pieces[i].className + ' / ' + pieces[j].className); }
  const wide = [];
  for (const e of document.querySelectorAll('body *')) { const r = e.getBoundingClientRect(); if (r.width > 0 && (r.right > vw + 1 || r.left < -1) && !e.closest('.skip') && !e.closest('.sr') && !e.closest('.said') && !e.closest('.stage')) wide.push(e.className || e.tagName); }
  const room = st.querySelector('.bg[data-bg="' + st.getAttribute('data-bg') + '"]'), svg = room && room.querySelector('svg');
  const on = document.querySelector('.step.on'), cap = on && on.querySelector('.step-in'), cr = cap && cap.getBoundingClientRect();
  return { scene, bg: st.getAttribute('data-bg'), count: document.querySelector('[data-count]').textContent, on: document.querySelectorAll('.step.on').length,
    rooms: Array.from(st.querySelectorAll('.bg')).filter(b => +getComputedStyle(b).opacity > 0.95).map(b => b.getAttribute('data-bg')).join(','),
    roomFills: !!svg && (() => { const r = room.getBoundingClientRect(), g = svg.getBoundingClientRect(); return r.width >= box.width - 1 && g.height >= r.height - 1 && r.height > 120; })(),
    people: svg ? +(svg.getAttribute('data-people') || 0) : -1,
    drawn: svg ? svg.querySelectorAll('path[d], rect, circle, ellipse').length : 0,
    panel: +getComputedStyle(panel).opacity > 0.9,
    pieces: pieces.length, piecesShown: pieces.filter(shown).length,
    strays: Array.from(st.querySelectorAll('.layer .rv')).filter(e => !pieces.includes(e) && !faint(e)).length,
    out: out.slice(0, 4), clash: clash.slice(0, 4), wide: wide.slice(0, 4), scroll: document.documentElement.scrollWidth > vw + 1,
    talking: document.documentElement.classList.contains('talking'),
    ruled: Array.from(document.querySelectorAll('.step, .steps-col, .scrolly-grid')).filter(e => { const c = getComputedStyle(e); return parseFloat(c.borderTopWidth) + parseFloat(c.borderBottomWidth) > 0 || c.boxShadow !== 'none'; }).length,
    says: (() => { if (!on) return null;
      const R = e => { const r = e.getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom }; };
      const q = R(on.querySelector('.say.q')), a = R(on.querySelector('.say.a')), who = on.querySelector('.say.a').getAttribute('data-who');
      const at = svg && svg.getAttribute('data-anchors') ? JSON.parse(svg.getAttribute('data-anchors')) : {}, m = svg ? svg.getScreenCTM() : null;
      const P = k => at[k] && m ? { x: at[k][0] * m.a + m.e, mid: at[k][1] * m.d + m.f, top: at[k][2] * m.d + m.f } : null;
      const hit = (b, p) => !!p && p.x > b.l && p.x < b.r && p.mid > b.t && p.mid < b.b;
      const cross = (x, y) => x.l < y.r - 2 && y.l < x.r - 2 && x.t < y.b - 2 && y.t < x.b - 2;
      const her = P('sarah'), from = who ? P(who) : null, heads = Object.keys(at).map(P);
      const pnl = +getComputedStyle(panel).opacity > 0.9 ? { l: pn.left, t: pn.top, r: pn.right, b: pn.bottom } : null;
      return { shown: Array.from(document.querySelectorAll('.say')).filter(e => +getComputedStyle(e).opacity > 0.95).length,
        inside: [q, a].every(b => b.l >= 0 && b.t >= 0 && b.r <= vw + 1 && b.b <= innerHeight + 1),
        cross: cross(q, a), overPanel: !!pnl && (cross(q, pnl) || cross(a, pnl)), overFace: heads.some(p => hit(q, p) || hit(a, p)),
        hidden: !!pnl && heads.some(p => !!p && p.x + 28 > pnl.l),
        qNear: her ? Math.round(her.x - q.r) : null, qLevel: her ? her.mid > q.t && her.mid < q.b : false,
        aNear: from ? Math.round(from.top - a.b) : null, aOver: from ? from.x > a.l && from.x < a.r : null, who }; })(),
    caps: Array.from(document.querySelectorAll('.step-in')).filter(c => +getComputedStyle(c).opacity > 0.95).length,
    capFixed: cap ? getComputedStyle(cap).position === 'fixed' : false,
    capAt: cr ? [Math.round(cr.left), Math.round((cr.top + cr.bottom) / 2), cr.top >= -1 && cr.bottom <= innerHeight + 1] : null,
    capHidesPanel: cr && +getComputedStyle(panel).opacity > 0.9 ? (cr.left < pn.right - 2 && pn.left < cr.right - 2 && cr.top < pn.bottom - 2 && pn.top < cr.bottom - 2) : false }; }"""


def placed(y, st):
    """On a wide window: both pieces show, whole, apart from each other, off the panel and off every
    face; nobody stands under the panel; the question is level with Sarah's head and just beside it;
    and a spoken answer is over its speaker, a little above their head."""
    return bool(y and y["shown"] == 2 and y["inside"] and not y["cross"] and not y["overPanel"] and not y["overFace"] and not y["hidden"]
                and y["qLevel"] and y["qNear"] is not None and 20 <= y["qNear"] <= 170
                and (y["who"] or "") == st.get("by", "") and (not y["who"] or (y["aOver"] and 5 <= y["aNear"] <= 90)))


def main():
    n_steps = len(STEPS)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=cs.CHROME)
        for w, h in ((390, 780), (1000, 760), (1280, 800), (1600, 900)):
            pg = b.new_page(viewport={"width": w, "height": h})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(PAGE)
            pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
            pg.wait_for_timeout(500)
            got = pg.evaluate("document.querySelectorAll('.step').length")
            check(got == n_steps, "%dpx: %d steps" % (w, got), "%dpx: %d steps on the page, %d in ask.json" % (w, got, n_steps))
            top = pg.evaluate("Array.from(document.querySelectorAll(document.documentElement.classList.contains('talking') ? '.say' : '.step-in')).filter(c => +getComputedStyle(c).opacity > 0.05).length")
            check(top == 0, "%dpx: no caption shows over the page's opening" % w, "%dpx: %d captions show at the top of the page" % (w, top))
            bad, spots, talked = [], set(), 0
            for i, st in enumerate(STEPS):
                cs.to_step(pg, i)
                pg.wait_for_timeout(4200)
                s = pg.evaluate(STATE)
                where = "step %d (%s)" % (i + 1, st["q"][:28])
                if s["scene"] != "a%d" % (i + 1) or s["count"] != str(i + 1) or s["on"] != 1:
                    bad.append("%s: the picture is on '%s', says %s, %d captions lit" % (where, s["scene"], s["count"], s["on"]))
                if s["rooms"] != st["bg"] or not s["roomFills"] or s["drawn"] < 40:
                    bad.append("%s: the room showing is '%s', wanted '%s'; fills the picture: %s; shapes drawn: %d" % (where, s["rooms"], st["bg"], s["roomFills"], s["drawn"]))
                if s["people"] != PEOPLE.get(st["bg"], 1):
                    bad.append("%s: %d people in the room, expected %d" % (where, s["people"], PEOPLE.get(st["bg"], 1)))
                if s["talking"]:  # a wide window: the words sit by the people who say them
                    talked += 1
                    y = s["says"]
                    if not placed(y, st):
                        bad.append("%s: the question and answer are not placed by their speakers: %s" % (where, y))
                elif s["caps"] != 1 or not s["capFixed"] or not s["capAt"] or not s["capAt"][2] or s["capHidesPanel"]:
                    bad.append("%s: %d captions showing, fixed in place: %s, at %s, over the panel: %s" % (where, s["caps"], s["capFixed"], s["capAt"], s["capHidesPanel"]))
                elif w > 900:
                    spots.add((s["capAt"][0], s["capAt"][1]))
                has = bool(st.get("panel"))
                if s["panel"] != has or (has and (s["pieces"] < 1 or s["piecesShown"] != s["pieces"])) or s["strays"]:
                    bad.append("%s: panel showing: %s, wanted %s; %d of %d pieces showing; %d pieces of other steps showing" % (where, s["panel"], has, s["piecesShown"], s["pieces"], s["strays"]))
                for k in ("out", "clash", "wide"):
                    if s[k]:
                        bad.append("%s: %s %s" % (where, {"out": "outside the panel:", "clash": "overlapping:", "wide": "wider than the window:"}[k], s[k]))
                if s["scroll"]:
                    bad.append("%s: the page scrolls sideways" % where)
                if s["ruled"]:
                    bad.append("%s: %d of the scrolling blocks carry a border or shadow, which shows as a line crossing the picture" % (where, s["ruled"]))
            for x in bad:
                check(False, "", "%dpx: %s" % (w, x))
            check(not bad, "%dpx: all %d steps show their room with its people, one fixed caption, and a complete panel with nothing overlapping or outside it" % (w, n_steps), "%dpx: %d faults" % (w, len(bad)))
            if w > 900:
                check(talked == n_steps, "%dpx: at every step the question sits beside Sarah and a spoken answer sits over its speaker, clear of faces, the panel and each other" % w,
                      "%dpx: the words were placed by their speakers at %d of %d steps" % (w, talked, n_steps))
            check(not errs, "%dpx: no script errors" % w, "%dpx: script errors %s" % (w, errs[:2]))
            pg.close()

        # Eight more window sizes, a few steps each: nobody ends up under the panel or the words.
        sweep, sizes = [], ((920, 600), (1024, 700), (1100, 720), (1366, 768), (1440, 900), (1680, 1050), (1920, 1080), (2560, 1300))
        for w, h in sizes:
            pg = b.new_page(viewport={"width": w, "height": h})
            pg.goto(PAGE)
            pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
            pg.wait_for_timeout(400)
            for i in (0, 1, 2, 4, 7, 8, 9, 10):
                cs.to_step(pg, i)
                pg.wait_for_timeout(2100)
                s = pg.evaluate(STATE)
                if not s["talking"] or not placed(s["says"], STEPS[i]):
                    sweep.append("%dx%d step %d: %s" % (w, h, i + 1, s["says"]))
            pg.close()
        for x in sweep[:6]:
            check(False, "", x)
        check(not sweep, "at %d more window sizes, from %dx%d to %dx%d, the people stay clear of the panel and of the words" % (len(sizes), sizes[0][0], sizes[0][1], sizes[-1][0], sizes[-1][1]),
              "%d placements wrong across the extra window sizes" % len(sweep))

        ctx = b.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
        pg = ctx.new_page()
        pg.goto(PAGE)
        pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
        slow = []
        for i, st in enumerate(STEPS):
            if st.get("panel"):
                cs.to_step(pg, i)
                pg.wait_for_timeout(250)
                s = pg.evaluate(STATE)
                words = s["says"]["shown"] == 2 if s["talking"] and s["says"] else s["caps"] == 1
                if s["piecesShown"] != s["pieces"] or not words:
                    slow.append("step %d: %d of %d pieces, words showing: %s" % (i + 1, s["piecesShown"], s["pieces"], words))
        check(not slow, "with reduced motion asked for, each step is complete within a quarter of a second", "with reduced motion: %s" % slow[:4])
        ctx.close()

        ctx = b.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 800})
        pg = ctx.new_page()
        pg.goto(PAGE)
        said = pg.evaluate("Array.from(document.querySelectorAll('.step')).map(s => [s.querySelector('.said').getBoundingClientRect().height > 10, s.querySelector('.said').textContent.length, s.querySelector('h2').getBoundingClientRect().height > 10])")
        empty = [i + 1 for i, (seen, n, head) in enumerate(said) if not head or (STEPS[i].get("panel") and (not seen or n < 30))]
        check(not pg.locator(".stage").is_visible() and not empty and len(said) == n_steps,
              "with scripts off the picture is left out and every step with a panel says in text what it shows", "with scripts off, nothing said for steps %s" % empty)
        ctx.close()

        pg = b.new_page(viewport={"width": 1280, "height": 800})
        for theme in ("light", "dark"):
            low, viol = [], []
            pg.goto(PAGE)
            pg.evaluate("t => { document.documentElement.setAttribute('data-theme', t); document.documentElement.style.scrollBehavior = 'auto'; }", theme)
            pg.add_script_tag(path=cs.AXE)
            for i in range(n_steps):
                cs.to_step(pg, i)
                pg.wait_for_timeout(4200)
                low += ["step %d %s" % (i + 1, x) for x in pg.evaluate(cs.CONTRAST)]
                res = pg.evaluate("() => axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}})")
                viol += ["step %d: %s (%s)" % (i + 1, x["help"], x["nodes"][0]["target"][0]) for x in res["violations"]]
            check(not low, "%s: every line in every step stands out from what is behind it" % theme, "%s: low contrast: %s" % (theme, sorted(set(low))[:6]))
            check(not viol, "%s: no WCAG 2.1 A or AA fault at any step" % theme, "%s: %s" % (theme, sorted(set(viol))[:4]))
        b.close()
    print("%d failing" % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
