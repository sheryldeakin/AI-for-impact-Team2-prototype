"""The scripted part of the criteria in criteria.json: the court's own terms, the grade counted with them set aside,
and the checks a script can make on one pair of sentences.

    python -I kit/criteria.py kit/packs/<name>      check every shown simpler sentence, write out/criteria.json
                                                    and out/criteria.html, and print the counts

A check gives one of three levels. "fail": the sentence is not shown. "miss": a goal it does not meet, which sends
it back for another draft and is marked for the reviewer. "signal": a pattern a script can see and cannot judge
(a passive verb, a negative), put to a reader.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wording as kit  # noqa: E402  part 3, with the shared helpers

CRITERIA = kit.load(os.path.join(HERE, "criteria.json"))
GOAL_WORDS, LIMIT_WORDS = 20, kit.MAX_WORDS
BE = r"(?:am|is|are|was|were|be|been|being|get|gets|got)"
IRREGULAR = "kept|sent|made|held|set|told|shown|given|taken|put|done|found|heard|paid|sued|brought|written|known|seen|left|sworn|read"
PASSIVE = re.compile(r"\b%s\s+(?:\w+ly\s+)?(?:not\s+)?(\w+ed|%s)\b" % (BE, IRREGULAR), re.I)
NOT_PASSIVE = {"married", "related", "called", "based", "required", "allowed", "supposed", "interested", "located", "limited"}
NEGATIVE = re.compile(r"\b(not|no|never|cannot|without|unless|nor|neither|\w+n't)\b", re.I)
HIDDEN_VERB = re.compile(r"\b(make|makes|made|give|gives|gave|provide|provides|conduct|conducts|perform|performs|have|has|take|takes|receive|receives)\s+(?:a|an|the|any)?\s*(\w+(?:tion|sion|ment|ance|ence|al)s?)\b", re.I)
# A condition or a limit in the court's sentence, and the words that carry the same condition in a simpler one.
# Words that judge, label or talk down. One of these in a simpler sentence or a question, when the court did not use it, is marked.
CASUAL = ["bad", "badly", "stuff", "okay", "ok", "guy", "guys", "kid", "kids", "cop", "cops", "mess", "nasty", "scary", "creepy", "naughty", "bully", "jerk", "crazy", "awful", "terrible", "horrible", "gonna", "wanna", "kinda"]


def casual_words(court, text, pack=None):
    """The casual or judging words in text that the court's sentence does not use."""
    words = CASUAL + list((pack or {}).get("casual_words", []))
    return [w for w in words if re.search(r"\b%s\b" % re.escape(w), text, re.I) and not re.search(r"\b%s\b" % re.escape(w), court, re.I)]


CONDITION_WORDS = {"if": "if|whether|when", "unless": "unless|only if|except", "only": "only|just|solely", "until": "until|before"}
PAREN = re.compile(r"\(([^)]*)\)")


def sentences(text):
    return [s for s in re.split(r"(?<=[.?!])\s+", text.strip()) if s.strip()]


class Terms:
    """The words the court itself defines, for one pack. Nothing here is the kit's own choice of what is legal."""

    def __init__(self, pack_dir, pack=None):
        pack = pack or kit.load(os.path.join(pack_dir, "pack.json"))
        cfg = pack.get("terms", {})
        self.defs, self.names = {}, [n for n in cfg.get("official_names", [])]
        self.as_you = [t.lower() for t in cfg.get("said_as_you", [])]
        skip = {t.lower() for t in cfg.get("everyday_words", [])}  # glossary words these documents also use in an everyday sense
        gdoc = cfg.get("glossary_document")
        path = os.path.join(pack_dir, "text", "%s.txt" % gdoc) if gdoc else ""
        if path and os.path.exists(path):
            for line in io.open(path, encoding="utf-8"):
                m = re.match(r"^\s*([A-Z][A-Za-z' /-]{2,40}?)(?: \([A-Za-z ]+\))?: (\S.{15,})$", line)
                if m:
                    for t in re.split(r"\s*/\s*", m.group(1)):
                        if t.strip().lower() not in skip:
                            self.defs.setdefault(t.strip().lower(), {"definition": m.group(2).strip(), "from": gdoc})
        quotes = {q["key"]: q for q in kit.load(os.path.join(pack_dir, "quotations.json"), [])}
        for term, key in cfg.get("defined_by_quotation", {}).items():
            if key in quotes:
                self.defs[term.lower()] = {"definition": quotes[key]["text"], "from": quotes[key]["document"], "quotation": key}
        words = sorted(self.defs, key=lambda t: -len(t))
        # "in order to" is not the court's term "order"
        self.pat = re.compile(r"(?<!\bin )(?<!\bIn )\b(%s)(s|es|'s)?\b" % "|".join(re.escape(t) for t in words), re.I) if words else None
        self.name_pat = re.compile(r"(?<![A-Za-z])(%s)(?![A-Za-z])" % "|".join(re.escape(n) for n in sorted(self.names, key=lambda n: -len(n)))) if self.names else None

    def found(self, text):
        return sorted({m.group(1).lower() for m in self.pat.finditer(text)}) if self.pat else []

    def set_aside(self, text):
        """The sentence with each of the court's terms and official names counted as one short word."""
        if self.name_pat:
            text = self.name_pat.sub("name", text)
        return self.pat.sub("term", text) if self.pat else text

    def grade(self, text):
        """Never higher than the grade as written: in a very short sentence, one word in place of a two-word term
        can push the count up, and setting a term aside must not count against the sentence."""
        return min(kit.grade(text), kit.grade(self.set_aside(text)))


def check(court, plain, terms, pack):
    """[{id, level, note}] for one pair, the scripted criteria only."""
    goal, limit = pack.get("reading_grade_goal", 6), pack.get("reading_grade_limit", 9)
    out = []

    def add(cid, level, note):
        out.append({"id": cid, "level": level, "note": note})

    g_plain, g_court = terms.grade(plain), terms.grade(court)
    if g_plain > limit:
        add("grade", "fail", "grade %.1f with the court's terms set aside, over the limit of %s" % (g_plain, limit))
    elif g_plain > goal:
        add("grade", "miss", "grade %.1f with the court's terms set aside, over the goal of %s" % (g_plain, goal))
    floor = pack.get("reading_grade_floor", 4.5)
    if g_plain < floor and g_court > goal and len(court.split()) > 12:
        add("not_too_simple", "miss", "grade %.1f is well under the goal of %s for a court sentence at %.1f: it may be chopped up or missing detail" % (g_plain, goal, g_court))
    if g_plain >= g_court and g_plain > goal:  # a sentence already at the goal has nothing to prove
        add("easier_than_court", "miss", "grade %.1f against the court's %.1f" % (g_plain, g_court))
    longest = max((len(s.split()) for s in sentences(plain)), default=0)
    if longest > LIMIT_WORDS:
        add("one_idea", "fail", "a sentence of %d words, over the limit of %d" % (longest, LIMIT_WORDS))
    elif longest > GOAL_WORDS:
        add("one_idea", "miss", "a sentence of %d words, over the goal of %d" % (longest, GOAL_WORDS))
    low = plain.lower()
    for t in terms.as_you:
        if re.search(r"\b%s\b" % re.escape(t), court, re.I) and re.search(r"\bthe %s\b" % re.escape(t), low):
            add("you", "miss", "says \"the %s\" where it could say \"you\"" % t)
    kept_as_you = set(terms.as_you) if re.search(r"\byou(r|rs)?\b", low) else set()
    have = terms.found(plain)
    gone = [t for t in terms.found(court) if t not in have and t not in kept_as_you
            and t[:4] not in low                                  # "service" kept as "served"
            and not any(w in have for w in t.split())]            # "Order for Protection" kept as "order"
    if gone:
        add("terms_kept", "miss", "the court's term is replaced: %s" % ", ".join(gone))
    lost = [w for w, same in CONDITION_WORDS.items() if re.search(r"\b%s\b" % w, court, re.I) and not re.search(r"\b(%s)\b" % same, plain, re.I)]
    if re.search(r"\bin general\b", court, re.I) and not re.search(r"\b(in general|generally|usually|in most cases)\b", plain, re.I):
        lost.append("in general")
    if lost:
        add("conditions_kept", "miss", "the court's sentence says \"%s\" and the simpler one does not" % "\", \"".join(lost))
    cas = casual_words(court, plain, pack)
    if cas:
        add("respectful", "miss", "a casual or judging word the court does not use: %s" % ", ".join(cas))
    passive = [m.group(0) for m in PASSIVE.finditer(plain) if m.group(1).lower() not in NOT_PASSIVE]
    if passive:
        add("active", "signal", "may not name who acts: \"%s\"" % "\", \"".join(passive[:3]))
    for s in sentences(plain):
        if len(NEGATIVE.findall(s)) >= 2:
            add("positive", "signal", "two negatives in one sentence")
            break
    hv = HIDDEN_VERB.search(plain)
    if hv:
        add("direct_verb", "signal", "\"%s\" may hide a plainer verb" % hv.group(0))
    asides = [a for a in PAREN.findall(plain) if not re.match(r"^[A-Z]{1,5}[-/ ]?[A-Z0-9/-]*\d*$", a.strip())]
    if asides:
        add("no_parentheses", "signal", "in parentheses: (%s)" % "), (".join(a[:40] for a in asides[:2]))
    return {"grade_as_written": kit.grade(plain), "grade": g_plain, "grade_court": g_court, "longest_sentence": longest,
            "terms": terms.found(plain), "marks": out}


def survey(pack_dir):
    pack = kit.load(os.path.join(pack_dir, "pack.json"))
    terms = Terms(pack_dir, pack)
    quotes = {q["key"]: q["text"] for q in kit.load(os.path.join(pack_dir, "out", "quotations.json"))}
    rows = []
    for e in kit.load(os.path.join(pack_dir, "out", "plain.json")):
        if e["status"] != "shown":
            continue
        r = check(quotes[e["key"]], e["plain"], terms, pack)
        r.update(key=e["key"], court=quotes[e["key"]], plain=e["plain"])
        rows.append(r)
    return {"pack": pack, "terms": terms, "rows": rows}


def counts(rows):
    by = {}
    for r in rows:
        for m in r["marks"]:
            by.setdefault(m["id"], {"fail": 0, "miss": 0, "signal": 0})[m["level"]] += 1
    n = len(rows)
    return {"sentences": n, "by": by,
            "meets_every_scripted_goal": sum(1 for r in rows if not [m for m in r["marks"] if m["level"] != "signal"]),
            "nothing_marked": sum(1 for r in rows if not r["marks"]),
            "would_not_be_shown": sum(1 for r in rows if any(m["level"] == "fail" for m in r["marks"]))}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    import criteria_page  # noqa: E402
    s = survey(args[0])
    c = counts(s["rows"])
    out = os.path.join(args[0], "out")
    kit.save(os.path.join(out, "criteria.json"), {"counts": {k: v for k, v in c.items() if v is not None},
                                                  "terms": {t: d for t, d in sorted(s["terms"].defs.items())},
                                                  "rows": [{k: v for k, v in r.items()} for r in s["rows"]]})
    with io.open(os.path.join(out, "criteria.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(criteria_page.page(s, c))
    print("%d shown sentences; %d meet every scripted goal; %d have nothing marked at all; %d would not be shown under the new limits"
          % (c["sentences"], c["meets_every_scripted_goal"], c["nothing_marked"], c["would_not_be_shown"]))
    for cid, v in sorted(c["by"].items(), key=lambda kv: -sum(kv[1].values())):
        print("  %-18s fail %-3d miss %-3d signal %d" % (cid, v["fail"], v["miss"], v["signal"]))
    print("%d terms the court defines (%d from its glossary)" % (len(s["terms"].defs), sum(1 for d in s["terms"].defs.values() if "quotation" not in d)))
