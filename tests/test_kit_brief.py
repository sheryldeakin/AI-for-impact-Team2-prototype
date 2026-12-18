"""The two pages for court staff: every count and sentence comes from the pack, the wording stays plain, and the
build stops when the pack no longer matches what the brief says. No model is called.

    python -I tests/test_kit_brief.py
"""
import html
import io
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "kit"))
import brief  # noqa: E402
import legal  # noqa: E402

PACK = os.path.join(ROOT, "kit", "packs", "indiana-protection-order")
faults = []

# Words that mean something else to court staff, or that only this project uses.
NOT_FOR_COURT_STAFF = [r"\bset aside\b", r"\breaders?\b", r"\bpack\b", r"\bdrafters?\b", r"\bscripted\b", r"\bpart [123]\b", r"\bheld (back|for)\b",
                       r"\bkit\b", r"\bqwen", r"\bgemma", r"\bcodex\b", r"\bclaude\b", r"\.json\b", r"\bpython\b", r"\bchatbot\b", r"\bhelper\b", "—", r"\blegal requirement\b"]


def check(cond, good, bad=None):
    print(("ok    " if cond else "FAIL  ") + (good if cond else (bad or good)))
    if not cond:
        faults.append(bad or good)


def load(*parts):
    with io.open(os.path.join(*parts), encoding="utf-8") as fh:
        return json.load(fh)


def text_of(page):
    page = re.sub(r"<style>.*?</style>", " ", page, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))


def court_sentences(page):
    return [html.unescape(m) for m in re.findall(r"<span class=\"lab\">The court's words</span><p>(.*?)</p>", page, flags=re.S)]


def small_pack(tmp, change=None, settings=None):
    """A copy of the four files the brief reads, with one thing changed."""
    dst = os.path.join(tmp, "pack")
    os.makedirs(os.path.join(dst, "out"))
    for rel in ("pack.json", os.path.join("out", "plain.json"), os.path.join("out", "quotations.json"), os.path.join("out", "legal.json")):
        shutil.copy(os.path.join(PACK, rel), os.path.join(dst, rel))
    if change:
        rows = load(dst, "out", "plain.json")
        change(rows)
        with io.open(os.path.join(dst, "out", "plain.json"), "w", encoding="utf-8") as fh:
            json.dump(rows, fh)
    if settings:
        p = load(dst, "pack.json")
        p["brief"] = settings
        with io.open(os.path.join(dst, "pack.json"), "w", encoding="utf-8") as fh:
            json.dump(p, fh)
    return dst


def stops(pack_dir, out):
    try:
        brief.run(pack_dir, out, quiet=True)
    except SystemExit as e:
        return "STOPPED" in str(e)
    return False


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    plain = load(PACK, "out", "plain.json")
    quotes = {q["key"]: q["text"] for q in load(PACK, "out", "quotations.json")}
    review = load(PACK, "out", "legal.json")
    s = legal.summary(review["rows"])
    status = {}
    for e in plain:
        status.setdefault(e["status"], []).append(e["key"])

    with tempfile.TemporaryDirectory() as tmp:
        d, made = brief.run(PACK, tmp, quiet=True)
        b, p = made[brief.BRIEF], made[brief.PACKET]
        d2, again = brief.run(PACK, tmp, quiet=True)
        check(again == made, "building twice gives the same two pages")
        c = brief.counts(d)

        check((c["quoted"], c["shown"], c["definitions"], c["court_only"]) == (len(plain), len(status["shown"]), len(status["held"]), len(status["court_words_only"])),
              "the counts are the pack's: %d quoted, %d with a plainer version, %d definitions, %d in the court's words only" % (c["quoted"], c["shown"], c["definitions"], c["court_only"]))
        check((c["law"], c["duty"]) == (s["tier"]["law"], s["tier"]["duty"]), "the sentences that carry legal weight are the ones the legal review sorted that way: %d and %d" % (c["law"], c["duty"]))
        tb = text_of(b)
        check(all(re.search(r"\b%d\b" % n, tb) for n in (c["weighty"], c["definitions"], c["weighty"] + c["definitions"])), "the memo says how many sentences to check and how many are optional")
        words = len(tb.split())
        # One printed page holds about 600 words with three sentence pairs; the first version ran to 1,231.
        check(words <= 600 and b.count("<h3") == 0 and b.count("<div class=\"card\">") == len(brief.EXAMPLES) <= 3, "the memo is short: %d words, %d example pairs" % (words, len(brief.EXAMPLES)),
              "the memo has grown: %d words, %d cards" % (words, b.count("<div class=\"card\">")))
        check(tb.index("May a website restate") < tb.index("No lawyer and no court staff"), "the memo asks its question before it says what has not been done")
        check("court-text-kit-report" not in b + p and "technical report" not in (b + p).lower(), "neither page sends the court to the technical report")
        check(p.count("<h3") == 0 and "Please check the first %d. The other %d are optional." % (c["weighty"], c["definitions"]) in p, "the packet opens by saying which sentences to check first, and repeats no heading on every card")
        look = [m.start() for m in re.finditer("class=\"card look\"", p)]
        plain_cards = [m.start() for m in re.finditer("class=\"card\"", p)]
        duty_part = p.index("Optional:")
        check(len([x for x in look if x < duty_part]) == c["look"] > 0, "the packet marks %d sentences to look at closely" % c["look"])

        cards = p.count("<div class=\"card\">") + p.count("<div class=\"card look\">")
        check(cards == c["weighty"] + c["definitions"], "the packet has one card for each sentence it says it has: %d" % cards, "the packet has %d cards and says %d" % (cards, c["weighty"] + c["definitions"]))
        check(p.count("type=\"radio\"") == 3 * cards and p.count("<textarea") == cards, "every card in the packet has three choices and a place to write")
        names = re.findall(r"name=\"m-([^\"]+)\"", p)
        check(len(set(names)) == cards and all(names.count(n) == 3 for n in set(names)), "each card's three choices belong to that card alone")

        for label, page in (("brief", b), ("packet", p)):
            court = court_sentences(page)
            check(court and all(x in quotes.values() for x in court), "every court sentence on the %s is the court's, word for word (%d)" % (label, len(court)))
            t = text_of(page).lower()
            hit = [w for w in NOT_FOR_COURT_STAFF if re.search(w, t)]
            check(not hit, "the %s uses no word that means something else to court staff, and none that only this project uses" % label, "the %s uses: %s" % (label, ", ".join(hit)))
            check("no lawyer and no court staff have reviewed" in t and "ai model" in t, "the %s says no lawyer and no court staff have reviewed the wording, and that an AI model drafted it" % label)

        held = set(status["held"])
        shown_as_plain = re.findall(r"<span class=\"lab\">The court's words</span><p>(.*?)</p></div><div><span class=\"lab\">Plainer wording</span>", b + p, flags=re.S)
        check(not any(html.unescape(x) in {quotes[k] for k in held} for x in shown_as_plain), "no legal definition is presented as wording the public sees")
        site = set(load(ROOT, "src", "plain.json").get("_hold", []))
        check(site == held, "the site shows the court's words only for the same %d definitions the packet lists" % len(held),
              "the site and the pack disagree on the definitions: %s" % ", ".join(sorted(site ^ held)))

        claims = {x["id"]: x["needles"][0] for x in load(ROOT, "explainer", "claims.json")["claims"]}
        check(all(html.escape(claims[g], quote=True) in b for g in brief.GUIDE_QUOTES), "the three phrases from Indiana's guide are the checked quotations, not typed")
        check(all(os.path.exists(os.path.join(ROOT, "docs", f)) for f in (brief.BRIEF, brief.PACKET)) and ("href=\"%s\"" % brief.PACKET) in b and ("href=\"%s\"" % brief.BRIEF) in p,
              "the memo and the packet link to each other, and both files exist")
        check("Reply to the person who sent you this page." in b, "with no name set, the brief asks for a reply to whoever sent it")

    with tempfile.TemporaryDirectory() as tmp:
        dst = small_pack(tmp, settings={"reply_to": "A. Person, a.person@example.org", "reply_by": "9 January 2027", "fallback": False})
        d, made = brief.run(dst, tmp, quiet=True)
        check("Send your answer to A. Person, a.person@example.org by 9 January 2027." in made[brief.BRIEF] and "court's exact words only" not in made[brief.BRIEF],
              "a name, a date and the choice about the fallback sentence set in the pack are what the brief prints")

    def to_held(rows):
        for e in rows:
            if e["key"] == brief.EXAMPLES[0]:
                e["status"] = "held"

    def lose_review(rows):
        rows[:] = [e for e in rows if e["key"] != brief.EXAMPLES[1]]

    for name, change in (("an example sentence stops being shown", to_held), ("a sentence leaves the pack", lose_review)):
        with tempfile.TemporaryDirectory() as tmp:
            check(stops(small_pack(tmp, change), tmp), "the build stops when " + name)

    print("\n%d FAILING" % len(faults) if faults else "\nall pass")
    sys.exit(1 if faults else 0)


if __name__ == "__main__":
    main()
