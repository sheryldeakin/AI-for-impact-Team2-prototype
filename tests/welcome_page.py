"""The page before the site (src/welcome.html) says what the prototype is and sends a visitor to the right page.

    python -I tests/welcome_page.py [chrome path]

Checks: the page says it is a class prototype and not a court service, who it is for, that nothing is sent to
a court and that it gives no legal advice; it has one main heading, three numbered ways in and five cards for
what is on the site; it uses no word the site must not use; every link goes to the site with a page the site
knows; nothing scrolls sideways at three widths; the published copy is the same file; both Vercel settings send
the bare address to it and leave walkthrough and test addresses alone; and the site opens the page each link
names (Before you start, the court staff sign-in, a reading page), with its home page for anything else.
Exit 1 on any fault.
"""
import io
import json
import os
import re
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SRC = os.path.join(ROOT, "src", "welcome.html")
DEPLOY = os.path.join(ROOT, "deploy", "indiana-filing-prototype")
SITE = os.environ.get("PAGE_URL") or ("file:///" + os.path.join(ROOT, "indiana-filing.html").replace("\\", "/"))
CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
GO = ["start", "clerk", "info", "gd", "rs", "bg", "track", "dash"]
faults = []


def check(cond, good, bad):
    print(("ok    " if cond else "FAIL  ") + (good if cond else bad))
    if not cond:
        faults.append(bad)


html = io.open(SRC, encoding="utf-8").read()
text = re.sub(r"\s+", " ", re.sub(r"<style[\s\S]*?</style>|<!--[\s\S]*?-->|<[^>]+>", " ", html))
for phrase in ("Class prototype, not a court service", "people who file without a lawyer", "court staff who review their filings",
               "nothing you enter is sent to a court", "without legal advice", "What to do first", "What is on this site", "interactive guide"):
    check(phrase in text, "the page says: %s" % phrase, "the page does not say: %s" % phrase)
banned = sorted(set(m.group(0).lower() for m in re.finditer(r"chat ?bot|virtual assistant|\bhelpers?\b", text, re.I)))
check(not banned, "no word the site must not use", "the page uses: %s" % ", ".join(banned))
check("\u2014" not in html and "\u2013" not in html, "no long dashes", "the page has a long dash")
check(len(re.findall(r"<h1\b", html)) == 1, "one main heading", "the page has %d main headings" % len(re.findall(r"<h1\b", html)))
check(len(re.findall(r'<div class="way\b', html)) == 4, "four numbered ways in", "the ways in are not four")
check('<a class="enter" href="index.html">' in html and '<a class="btn ghost" href="index.html">Enter the site</a>' in html,
      "Enter the site is a button in the bar and the fourth way in", "Enter the site is missing from the bar or from the ways in")
check(len(re.findall(r"<li\b", html)) == 5, "five cards for what is on the site", "the cards are not five")
check("<script" not in html, "the page runs no scripts", "the page has a script")
hrefs = re.findall(r'href="([^"]*)"', html)
allowed = set(["index.html", "index.html?tour=filer", "kit.html"] + ["index.html?go=" + g for g in GO])
check(hrefs and all(h in allowed for h in hrefs), "every link (%d) opens the site at a page it knows" % len(hrefs),
      "links the site does not know: %s" % sorted(set(h for h in hrefs if h not in allowed)))

# The page about the court text kit, beside this one: its figures are README.md's, and its documents are published with it.
KIT = os.path.join(ROOT, "src", "kit.html")
kit = io.open(KIT, encoding="utf-8").read()
kit_text = re.sub(r"\s+", " ", re.sub(r"<style[\s\S]*?</style>|<!--[\s\S]*?-->|<[^>]+>", " ", kit)).replace("’", "'")
readme = re.sub(r"\s+", " ", io.open(os.path.join(ROOT, "README.md"), encoding="utf-8").read())
figures = re.search(r"A hosted Claude model can draft[^.]*\.[^.]*\.", readme)
check(bool(figures) and figures.group(0) in kit_text, "the kit page's test figures are README.md's sentence, word for word", "the kit page's figures sentence is not the one in README.md")
for phrase in ("Finds every document the court publishes for a process", "Proves every quoted sentence is the court's own, word for word",
               "This is the only part where meaning can be lost", "Nothing a model proposes is used until a person moves it into the pack and approves it",
               "o lawyer and no court staff have reviewed its output, and the kit has been run on one process in one state"):
    check(phrase in kit_text and phrase in readme, "the kit page and README.md both say: %s" % phrase, "the kit page or README.md does not say: %s" % phrase)
banned = sorted(set(m.group(0).lower() for m in re.finditer(r"chat ?bot|virtual assistant|\bhelpers?\b", kit_text, re.I)))
check(not banned and "—" not in kit and "–" not in kit and "<script" not in kit and len(re.findall(r"<h1\b", kit)) == 1,
      "the kit page has one main heading, no scripts, no long dashes and no word the site must not use", "the kit page has a banned word, a long dash, a script or not one main heading: %s" % banned)
# The examples on the kit page are the worked pack's own records, and its counts are counted from the pack.
PACK = os.path.join(ROOT, "kit", "packs", "indiana-protection-order")
def pack(name):
    return json.load(io.open(os.path.join(PACK, name), encoding="utf-8"))
srcs, qa, quotes, plain, crit = pack("sources.json"), pack("questions.json"), pack("quotations.json"), pack("plain.json"), pack("out/criteria.json")
docs = srcs["documents"]
kept = sorted(d["name"] for d in docs if d["in_pack"])
unsorted = sum(1 for d in docs if d["role"] == "not sorted")
by_key = dict((q["key"], q) for q in quotes)
row = [r for r in crit["rows"] if r["key"] == "registry"][0]
said = {
    "part 1's counts": "Part 1 found %d documents" % len(docs) in kit_text and "%d kept for the guide, %d left out with a reason each, and %d left for a person to sort" % (len(kept), len(docs) - len(kept) - unsorted, unsorted) in kit_text,
    "part 1's kept documents": kept == ["PNW-0102", "PO-0100", "PO-0102", "PO-0104"] and all(("<b>%s</b>" % k) in kit for k in kept),
    "part 2's question and its sentence": any(e["question"] == "Do I need their correct name?" and e["quotations"] == ["notice"] and e["lead"] == "Yes. The instructions say:" for e in qa["entries"]) and by_key["notice"]["text"] in kit_text and by_key["notice"]["page"] == 1,
    "part 2's declined question": "Which type should I pick?" in qa["refuse"] and "Which type should I pick?" in kit_text,
    "part 2's counts": "%d court sentences proved word for word. %d questions to answer, %d requests for advice to decline, and %d questions outside this process" % (len(quotes), len(qa["entries"]), len(qa["refuse"]), len(qa["out_of_scope"])) in kit_text,
    "part 3's two sentences": row["court"] in kit_text and row["plain"] in kit_text and row["court"] == by_key["registry"]["text"] and plain["plain"]["registry"] == row["plain"],
    "part 3's grades and marks": "reading grade %s" % row["grade_court"] in kit_text and "reading grade %s" % row["grade"] in kit_text and "the limit is grade 9" in kit_text and "Its sentence has 21 words, and the goal is 20 or fewer" in kit_text and row["terms"] and [m["note"] for m in row["marks"]] == ["grade 10.6 with the court's terms set aside, over the limit of 9", "a sentence of 21 words, over the goal of 20"],
    "part 3's counts": "Of the %d sentences, %d have a simpler version to review, %d are held in the court's words until court staff approve one, and %d stay in the court's words only" % (len(quotes), len(quotes) - len(plain["held"]) - len(plain["court_words_only"]), len(plain["held"]), len(plain["court_words_only"])) in kit_text and crit["counts"]["sentences"] == len(quotes) - len(plain["held"]) - len(plain["court_words_only"]),
}
for what, there in sorted(said.items()):
    check(there, "the kit page's example matches the worked pack: %s" % what, "the kit page's example does not match the worked pack: %s" % what)

kit_links = re.findall(r'href="([^"]*)"', kit)
gone = sorted(set(h for h in kit_links if not os.path.exists(os.path.join(DEPLOY, h))))
check(kit_links and not gone, "every link on the kit page (%d) is a file in the published folder" % len(kit_links), "the kit page links to files not published: %s" % gone)

for src, name in ((SRC, "welcome.html"), (KIT, "kit.html")) + tuple((os.path.join(ROOT, "docs", n), n) for n in ("court-text-kit-brief.html", "court-text-kit-review-packet.html", "court-text-kit-report.html")):
    pub = os.path.join(DEPLOY, name)
    same = os.path.exists(pub) and io.open(pub, "rb").read() == io.open(src, "rb").read()
    check(same, "the published folder holds the same %s" % name, "deploy/indiana-filing-prototype/%s is missing or differs from %s: copy it again" % (name, os.path.relpath(src, ROOT).replace("\\", "/")))
for name in (os.path.join(ROOT, "vercel.json"), os.path.join(DEPLOY, "vercel.json")):
    rules = [r for r in json.load(io.open(name, encoding="utf-8")).get("redirects", []) if r.get("source") == "/"]
    keys = sorted(m.get("key") for r in rules for m in r.get("missing", []) if m.get("type") == "query")
    good = len(rules) == 1 and rules[0].get("destination") == "/welcome.html" and rules[0].get("permanent") is False and keys == ["controls", "go", "source", "tour"]
    check(good, "%s sends the bare address to the page, and leaves ?tour, ?go, ?controls and ?source alone" % os.path.relpath(name, ROOT).replace("\\", "/"),
          "%s does not send the bare address to welcome.html as expected: %s" % (os.path.relpath(name, ROOT).replace("\\", "/"), rules))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    blocked = []

    def new_page(**kw):
        """Every page this test opens has the database blocked: the site is opened here as a visitor
        (no ?controls), and a visitor's page saves a usability run when it closes."""
        page = b.new_page(**kw)

        def stop(route):
            blocked.append(route.request.url)
            route.abort()

        page.route("**/rest/v1/**", stop)
        page.route("**/auth/v1/**", stop)
        page.route("**/*.supabase.co/**", stop)
        return page

    errors = []
    for w in (1440, 1024, 390):
        pg = new_page(viewport={"width": w, "height": 900})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto("file:///" + SRC.replace("\\", "/"))
        wide = pg.evaluate("""() => { const d = document.documentElement, out = [];
          if (d.scrollWidth > d.clientWidth + 1) out.push('page ' + d.scrollWidth);
          document.querySelectorAll('.btn, .way-t b, .cards b, h1').forEach(e => { if (e.scrollWidth > e.clientWidth + 2) out.push(e.textContent.slice(0, 30)); });
          return out; }""")
        check(not wide, "at %d wide nothing scrolls sideways or leaves its box" % w, "at %d wide: %s" % (w, wide))
        if w == 1440:
            top = pg.evaluate("document.querySelector('.way.main .btn').getBoundingClientRect().bottom")
            check(top < 900, "the Start button is on the first screen (%d of 900)" % top, "the Start button is below the first screen (%d of 900)" % top)
        pg.close()
        pg = new_page(viewport={"width": w, "height": 900})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto("file:///" + KIT.replace("\\", "/"))
        wide = pg.evaluate("""() => { const d = document.documentElement, out = [];
          if (d.scrollWidth > d.clientWidth + 1) out.push('page ' + d.scrollWidth);
          document.querySelectorAll('.part, .box, .docs a, h1, .bar a').forEach(e => { if (e.scrollWidth > e.clientWidth + 2) out.push(e.textContent.trim().slice(0, 30)); });
          return out; }""")
        check(not wide, "the kit page at %d wide: nothing scrolls sideways or leaves its box" % w, "the kit page at %d wide: %s" % (w, wide))
        pg.close()

    def opened(query):
        pg = new_page(viewport={"width": 1280, "height": 900})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(SITE + query)
        pg.wait_for_timeout(300)
        shown = pg.evaluate("Array.from(document.querySelectorAll('#front > section')).filter(s => !s.hidden).map(s => s.id)")
        title = pg.locator("#si-t").inner_text() if shown == ["signin"] else ""
        pg.close()
        return shown, title

    for query, want in (("", "home"), ("?go=start", "start"), ("?go=info", "info"), ("?go=gd", "gd"), ("?go=rs", "rs"), ("?go=bg", "bg"), ("?go=nothing", "home")):
        shown, _ = opened(query)
        check(shown == [want], "the site at %r opens %s" % (query, want), "the site at %r shows %s, not %s" % (query, shown, want))
    shown, title = opened("?go=clerk")
    check(shown == ["signin"] and title == "Court staff sign in", "the site at '?go=clerk' opens the court staff sign-in", "the site at '?go=clerk' shows %s titled %r" % (shown, title))
    for query, tab, who in (("?go=track", "track", "Signed in as demo petitioner"), ("?go=dash", "dash", "Signed in as demo clerk")):
        pg = new_page(viewport={"width": 1280, "height": 900})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(SITE + query)
        pg.wait_for_timeout(400)
        got = pg.evaluate("[Array.from(document.querySelectorAll('[id^=view-]')).filter(v => !v.hidden).map(v => v.id), document.getElementById('who').textContent, document.getElementById('front').getBoundingClientRect().height]")
        check(got[0] == ["view-" + tab] and got[1] == who and got[2] == 0, "the site at %r opens the %s tab, %s" % (query, tab, who.lower()), "the site at %r shows %s" % (query, got))
        pg.close()
    used = set(re.findall(r'index\.html\?go=(\w+)', html))
    check(used == set(GO), "the page links to every page the site can open directly (%d)" % len(GO), "links and the site's list differ: %s" % sorted(used ^ set(GO)))
    pg = new_page(viewport={"width": 1280, "height": 900})
    pg.goto(SITE)
    back = pg.locator("footer .sf-links a[href='welcome.html']")
    check(back.count() == 1 and back.inner_text() == "About this prototype", "the site's footer links back to the page", "the site's footer has no link back to welcome.html")
    pg.close()
    check(not errors, "no script errors", "script errors: " + "; ".join(errors[:3]))
    print("      database calls this test's pages tried to make, all blocked: %d %s" % (len(blocked), sorted(set(u.split("/v1/")[-1].split("?")[0][:40] for u in blocked))))
    b.close()

print("%d fault(s)" % len(faults))
sys.exit(1 if faults else 0)
