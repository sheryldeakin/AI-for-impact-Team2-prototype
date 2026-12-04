"""Check the scrolling version (explainer/ai-tools-story.html) in a browser, as text.

usage: python -I explainer/check_scroll.py [path to chrome]
At 390, 1280 and 1600 pixels wide, for every step brought to the middle of the window: the
picture switches to that step's scene, room and layer and says so ("3 of 14"); exactly one room
shows and it fills the picture; nothing in the panel runs outside it; no two things in it
overlap; nothing on the page is wider than the window; no script error. Each scene's own
movement has finished where it should (WANT), and what belongs to other scenes is gone (GONE).
The story's order is checked too: a person and a word come before the long sentence.
With reduced motion asked for, the same end states arrive without waiting. With scripts off the
picture is left out and each step says in text what it would have shown. axe-core and a
contrast measurement, picture included, in both themes. Exit 1 on any fault.
"""
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
# --live checks the version whose rooms are drawn and moved by live-rooms.js
LIVE = "--live" in sys.argv
PAGE = "file:///" + os.path.join(HERE, "ai-tools-story-live.html" if LIVE else "ai-tools-story.html").replace("\\", "/")
AXE = os.path.join(os.path.dirname(HERE), "tests", "vendor", "axe.min.js")
_args = [a for a in sys.argv[1:] if not a.startswith("--")]
CHROME = _args[0] if _args else (os.environ.get("CHROME_PATH") or ("C:/Program Files/Google/Chrome/Application/chrome.exe" if os.name == "nt" else None))
ORDER = ["meet", "think1", "define", "sentence", "think2", "swap", "rewrite", "think3", "advise", "line", "object", "reply", "time", "rem"]
fails = []


def check(ok, good, bad):
    print(("ok    " if ok else "FAIL  ") + (good if ok else bad))
    if not ok:
        fails.append(bad)


STATE = """() => {
  const st = document.querySelector('.stage'), box = st.getBoundingClientRect(), pn = st.querySelector('.panel').getBoundingClientRect(), vw = document.documentElement.clientWidth;
  const seen = e => { const c = getComputedStyle(e); if (c.visibility === 'hidden' || c.display === 'none') return false;
    for (let p = e; p && p !== st.parentElement; p = p.parentElement) if (+getComputedStyle(p).opacity < 0.05) return false; const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
  const out = [], things = [];
  for (const e of st.querySelectorAll('.layer *')) { if (!seen(e) || (e.closest('svg') && e.tagName.toLowerCase() !== 'svg')) continue; const r = e.getBoundingClientRect();
    const b = e.closest('.l-think') ? box : pn;  // a thought floats without a sheet, so it only has to stay inside the picture
    if (r.left < b.left - 1 || r.right > b.right + 1 || r.top < b.top - 1 || r.bottom > b.bottom + 1) out.push((e.className || e.tagName) + ' ' + Math.round(r.left - b.left) + ',' + Math.round(r.top - b.top) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); }
  for (const e of st.querySelectorAll('.tl span, .track li, .l-sides p, .l-rem li, .nocheck, .bubble, .mine, .stamp, .paper, .who, .key span, .thought, .bigterm, .bigdef, .l-term .from, .was, .now, .ask, .answer'))
    if (seen(e)) things.push([e.className || e.tagName, e.getBoundingClientRect()]);
  const clash = [];
  for (let i = 0; i < things.length; i++) for (let j = i + 1; j < things.length; j++) { const a = things[i][1], b = things[j][1];
    if (a.left < b.right - 2 && b.left < a.right - 2 && a.top < b.bottom - 2 && b.top < a.bottom - 2) clash.push(things[i][0] + ' / ' + things[j][0]); }
  const wide = [];
  for (const e of document.querySelectorAll('body *')) { const r = e.getBoundingClientRect(); if (r.width > 0 && (r.right > vw + 1 || r.left < -1) && !e.closest('.skip') && !e.closest('.sr') && !e.closest('.said') && !e.closest('.stage')) wide.push(e.className || e.tagName); }
  const n = s => Array.from(st.querySelectorAll(s)).filter(seen).length;
  const room = st.querySelector('.bg[data-bg="' + st.getAttribute('data-bg') + '"]');
  const on = document.querySelector('.step.on');
  return { scene: st.getAttribute('data-scene'), bg: st.getAttribute('data-bg'), count: document.querySelector('[data-count]').textContent, on: document.querySelectorAll('.step.on').length,
    words: on ? Array.from(on.querySelector('.step-in').children).filter(e => !e.classList.contains('said')).map(e => e.textContent).join(' ').trim().split(/\\s+/).length : 0,
    out: out.slice(0, 4), clash: clash.slice(0, 4), wide: wide.slice(0, 4), scroll: document.documentElement.scrollWidth > vw + 1,
    rooms: Array.from(st.querySelectorAll('.bg')).filter(b => +getComputedStyle(b).opacity > 0.95).map(b => b.getAttribute('data-bg')).join(','),
    roomFills: (() => { const r = room.getBoundingClientRect(), g = room.querySelector('svg').getBoundingClientRect(); return r.width >= box.width - 1 && g.height >= r.height - 1 && r.height > 120; })(),
    people: room.querySelectorAll('svg g[style*="ja-breathe"], svg g[style*="ja-sigh"]').length || +(room.querySelector('svg').getAttribute('data-people') || 0),
    panel: +getComputedStyle(st.querySelector('.panel')).opacity > 0.9,
    caps: Array.from(document.querySelectorAll('.step-in')).filter(c => +getComputedStyle(c).opacity > 0.95).length,
    capAt: (() => { if (!on) return null; const r = on.querySelector('.step-in').getBoundingClientRect(); return [Math.round(r.left), Math.round((r.top + r.bottom) / 2), r.top >= -1 && r.bottom <= innerHeight + 1]; })(),
    capFixed: on ? getComputedStyle(on.querySelector('.step-in')).position === 'fixed' : false,
    thought: n('.thought'), term: n('.bigterm') + n('.bigdef'), paper: n('.paper'),
    lit: Array.from(st.querySelectorAll('.term')).filter(t => seen(t) && getComputedStyle(t).backgroundColor !== 'rgba(0, 0, 0, 0)').length,
    ins: n('.chg ins'), struck: Array.from(st.querySelectorAll('.chg s')).filter(s => seen(s) && getComputedStyle(s).textDecorationLine.includes('line-through')).length,
    nocheck: n('.nocheck'), swap: n('.was') + n('.now') + n('.answer'), mine: n('.mine'), bubble: n('.bubble'), stamp: n('.stamp'),
    track: n('.track li'), who: Array.from(st.querySelectorAll('.who')).filter(w => seen(w) && w.getBoundingClientRect().height > 40).length,
    left: n('.l-sides .left p'), right: n('.l-sides .right p'), dots: n('.tl i'), tlabels: n('.tl span'), rem: n('.l-rem li') }; }"""

CONTRAST = """() => {
  const rgb = s => { const m = s.match(/[\\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1 }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const out = [];
  for (const e of document.querySelectorAll('a, h1, h2, h3, p, li, span, b, em, s, ins')) {
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (r.width < 2 || r.height < 2 || cs.visibility === 'hidden' || e.closest('.said') || e.closest('.sr') || e.closest('.scroll-cue') || e.closest('svg')) continue;
    if (!Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    let faded = false, bg = null;
    for (let p = e; p; p = p.parentElement) { const c = getComputedStyle(p); if (+c.opacity < 0.99 || c.visibility === 'hidden') { faded = true; break; } }
    if (faded) continue;  // part of a scene that is not showing
    for (let p = e; p; p = p.parentElement) { const c = rgb(getComputedStyle(p).backgroundColor); if (c.a === 1) { bg = c; break; } }
    if (!bg) continue;
    const fg = rgb(cs.color), a = lum(fg), b = lum(bg), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const px = parseFloat(cs.fontSize), big = px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700);
    if (ratio < (big ? 3 : 4.5)) out.push((e.className || e.tagName.toLowerCase()) + ' "' + e.textContent.trim().slice(0, 26) + '" ' + (Math.round(ratio * 100) / 100));
  }
  return out;
}"""

# What must be showing once a scene's movement has finished. "people" is who stands in the room behind;
# "who" is who stands inside the panel beside their labels.
WANT = {
    "meet": {"panel": False, "people": 1}, "think1": {"thought": 1, "people": 1}, "define": {"term": 2, "people": 1},
    "sentence": {"paper": 1, "lit": 2, "people": 1}, "think2": {"thought": 1, "people": 1}, "swap": {"swap": 3, "people": 1},
    "rewrite": {"paper": 1, "ins": 3, "struck": 4, "nocheck": 1, "people": 1}, "think3": {"thought": 1, "people": 1},
    "advise": {"mine": 1, "bubble": 1, "stamp": 1, "people": 1}, "line": {"track": 3, "who": 3}, "object": {"left": 3, "right": 0, "who": 1},
    "reply": {"left": 3, "right": 3, "who": 2}, "time": {"dots": 7, "tlabels": 7, "people": 1}, "rem": {"rem": 3, "people": 1},
}
GONE = {"meet": ["thought", "paper", "term"], "think1": ["paper", "term", "swap"], "define": ["thought", "paper"], "sentence": ["thought", "term", "ins", "nocheck"],
        "swap": ["paper", "thought"], "rewrite": ["swap", "lit"], "advise": ["paper", "thought", "nocheck"], "line": ["bubble", "paper"], "time": ["left"], "rem": ["dots"]}


def to_step(pg, i):
    # Twice: near the top of the page the picture is still moving into place, so the first move lands a little off.
    for _ in (0, 1):
        pg.evaluate("""i => { const s = document.querySelectorAll('.step')[i], st = document.querySelector('.stage');
          const top = matchMedia('(max-width:900px)').matches ? st.getBoundingClientRect().bottom : 0, r = s.getBoundingClientRect();
          window.scrollBy(0, (r.top + r.bottom) / 2 - (top + (innerHeight - top) / 2)); }""", i)


def main():
    n_steps = len(ORDER)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME)
        for w, h in ((390, 780), (1280, 800), (1600, 900)):
            pg = b.new_page(viewport={"width": w, "height": h})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(PAGE)
            pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
            pg.wait_for_timeout(500)
            got = pg.evaluate("Array.from(document.querySelectorAll('.step')).map(s => s.getAttribute('data-scene'))")
            check(got == ORDER, "%dpx: %d steps, a person and a word before the long sentence" % (w, len(got)), "%dpx: the steps are %s" % (w, got))
            bad, longest, spots = [], 0, set()
            if LIVE:
                top = pg.evaluate("Array.from(document.querySelectorAll('.step-in')).filter(c => +getComputedStyle(c).opacity > 0.05).length")
                check(top == 0, "%dpx: no caption shows over the page's opening" % w, "%dpx: %d captions show at the top of the page" % (w, top))
            for i, name in enumerate(ORDER):
                to_step(pg, i)
                pg.wait_for_timeout(3600)
                s = pg.evaluate(STATE)
                longest = max(longest, s["words"])
                if s["scene"] != name or s["count"] != str(i + 1) or s["on"] != 1:
                    bad.append("step %d: the picture is on '%s', says %s, %d captions lit" % (i + 1, s["scene"], s["count"], s["on"]))
                if s["rooms"] != s["bg"] or not s["roomFills"]:
                    bad.append("step %d (%s): the room showing is '%s', wanted '%s', fills the picture: %s" % (i + 1, name, s["rooms"], s["bg"], s["roomFills"]))
                for k in ("out", "clash", "wide"):
                    if s[k]:
                        bad.append("step %d (%s): %s %s" % (i + 1, name, {"out": "outside the panel:", "clash": "overlapping:", "wide": "wider than the window:"}[k], s[k]))
                if s["scroll"]:
                    bad.append("step %d: the page scrolls sideways" % (i + 1))
                if LIVE:  # captions stay in one place and fade: one showing, fixed, whole, and where the last one was
                    if s["caps"] != 1 or not s["capFixed"] or not s["capAt"] or not s["capAt"][2]:
                        bad.append("step %d (%s): %d captions showing, fixed in place: %s, at %s" % (i + 1, name, s["caps"], s["capFixed"], s["capAt"]))
                    elif w > 900:
                        spots.add((s["capAt"][0], s["capAt"][1]))
                want = dict({"panel": True}, **WANT[name])
                for k, v in want.items():
                    if s[k] != v:
                        bad.append("step %d (%s): %s is %s, expected %s" % (i + 1, name, k, s[k], v))
                for k in GONE.get(name, []):
                    if s[k]:
                        bad.append("step %d (%s): %s is still showing" % (i + 1, name, k))
            for x in bad:
                check(False, "", "%dpx: %s" % (w, x))
            check(not bad, "%dpx: all %d scenes switch on their step, show one room that fills the picture, finish their movement, and nothing overlaps or leaves the panel" % (w, n_steps), "%dpx: %d faults" % (w, len(bad)))
            if LIVE and w > 900:
                check(len(spots) == 1, "%dpx: every caption is centred on the same spot, so none slides" % w, "%dpx: captions sit at %d different spots: %s" % (w, len(spots), sorted(spots)[:4]))
            check(longest <= 70, "%dpx: no caption is longer than %d words, examples and all" % (w, longest), "%dpx: a caption has %d words" % (w, longest))
            check(not errs, "%dpx: no script errors" % w, "%dpx: script errors %s" % (w, errs[:2]))
            pg.close()

        # Reduced motion: the end state is there at once.
        ctx = b.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
        pg = ctx.new_page()
        pg.goto(PAGE)
        pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
        slow = []
        for name in ("define", "swap", "rewrite", "advise", "reply", "time"):
            to_step(pg, ORDER.index(name))
            pg.wait_for_timeout(250)
            s = pg.evaluate(STATE)
            slow += ["%s: %s is %s" % (name, k, s[k]) for k, v in WANT[name].items() if s[k] != v]
        check(not slow, "with reduced motion asked for, each scene is complete within a quarter of a second", "with reduced motion: %s" % slow[:4])
        ctx.close()

        # Scripts off: no picture, and every step says in text what it would have shown.
        ctx = b.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 800})
        pg = ctx.new_page()
        pg.goto(PAGE)
        said = pg.evaluate("Array.from(document.querySelectorAll('.step')).map(s => [s.getAttribute('data-scene'), s.querySelector('.said').getBoundingClientRect().height > 10, s.querySelector('.said').textContent.length])")
        empty = [k for k, v, n in said if k != "meet" and (not v or n < 30)]
        check(not pg.locator(".stage").is_visible() and not empty and len(said) == n_steps and "two (2) or more incidents" in pg.locator(".step[data-scene='define'] .said").text_content(),
              "with scripts off the picture is left out and every step after the first describes it in text", "with scripts off, nothing said for: %s" % empty)
        ctx.close()

        pg = b.new_page(viewport={"width": 1280, "height": 800})
        for theme in ("light", "dark"):
            low, viol = [], []
            pg.goto(PAGE)
            pg.evaluate("t => { document.documentElement.setAttribute('data-theme', t); document.documentElement.style.scrollBehavior = 'auto'; }", theme)
            pg.add_script_tag(path=AXE)
            for i, name in enumerate(ORDER):
                to_step(pg, i)
                pg.wait_for_timeout(3600)
                low += ["%s %s" % (name, x) for x in pg.evaluate(CONTRAST)]
                res = pg.evaluate("() => axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}})")
                viol += ["%s: %s (%s)" % (name, x["help"], x["nodes"][0]["target"][0]) for x in res["violations"]]
            check(not low, "%s: every line in every scene stands out from what is behind it" % theme, "%s: low contrast: %s" % (theme, sorted(set(low))[:6]))
            check(not viol, "%s: no WCAG 2.1 A or AA fault at any step" % theme, "%s: %s" % (theme, sorted(set(viol))[:5]))
        b.close()
    print("%d failing" % len(fails))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
