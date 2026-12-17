"""Part 3, the legal view of the one review: what the saved readings say about legal soundness, by legal.json.

    python -I kit/legal.py kit/packs/<name>

It calls no model. Every simpler sentence is read once by each reader (kit/reader.py), and that one reading holds
the meaning, the ten legal elements and the lines of Indiana's guide. This command gathers what every reader said,
sorts each court sentence by its legal weight, and writes out/legal.json and out/legal.html: the framework's three
questions, and for each sentence what any reader marked.

It changes nothing in the pack and decides nothing. A reader's mark is a question for a person.
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wording as kit  # noqa: E402
from reader import ELEMENTS as _ELEMENTS  # noqa: E402

F = kit.load(os.path.join(HERE, "legal.json"))
ELEMENTS = list(_ELEMENTS)
LINES = ["specific", "interprets", "directs", "supplies_words"]

LAW = re.compile(r"\bmeans\b|\bIndiana Code\b|\bI\.?C\.?\s*§?\s*\d|\bInd\. Code\b|\bas defined\b|\bunder Indiana law\b", re.I)
DUTY = re.compile(r"\b(must|shall|required|requires?|have to|has to|cannot|can not|may not|must not|prohibit\w*|only|unless)\b", re.I)
TIME = re.compile(r"\b(\d+|two|thirty)\s*\)?\s*(days?|years?|hours?|months?)\b|\bwithin\b|\bdeadline\b|\bexpire\w*\b", re.I)
CONSEQUENCE = re.compile(r"\b(denied|dismiss\w*|contempt|perjury|penalt\w+|crime|criminal|arrest\w*|prosecut\w+|will not be|cannot be entered|invalid)\b", re.I)
BAD = ("changed", "missing", "added")


def tier(court, key="", plain_pack=None):
    """(tier id, why). The court's sentence is sorted by what it carries, so that weightier sentences get a higher approval."""
    if key and key in (plain_pack or {}).get("held", {}):
        return "law", "the pack already holds it as a definition set by law"
    if LAW.search(court):
        return "law", "it defines a term or cites the law"
    why = [n for n, p in (("a duty or a limit", DUTY), ("a time", TIME), ("a consequence", CONSEQUENCE)) if p.search(court)]
    if why:
        return "duty", "it carries " + ", ".join(why)
    return "process", "it describes how the process works"


def line_of(text):
    """The guide's line a reader named, as one of this framework's four, or None."""
    t = str(text or "").lower()
    if not t or t.startswith("none"):
        return None
    for word, line in (("interpret", "interprets"), ("appl", "specific"), ("specific", "specific"), ("word", "supplies_words"), ("direct", "directs"), ("tell", "directs")):
        if word in t:
            return line
    return None


def gather(saved):
    """One review record from every reader's saved reading of a pair: {elements: {id: {mark, by}}, lines: {id: by},
    verdicts: {reader: verdict}, notes: [(reader, text)], readers_with_elements: [...]}."""
    meaning, info = saved.get("meaning", {}), saved.get("information", {})
    el, lines, notes, with_el = {}, {}, [], []
    for who, m in meaning.items():
        marks = m.get("elements") or {}
        if marks:
            with_el.append(who)
        for e in ELEMENTS:
            if marks.get(e) in BAD:
                el.setdefault(e, {"mark": marks[e], "by": []})["by"].append(who)
        for k in ("changes", "drops", "adds"):
            if not kit.none(m.get(k)):
                notes.append((who, m[k]))
                break
    for who, i in info.items():
        ln = line_of(i.get("line"))
        if ln:
            lines.setdefault(ln, []).append(who)
            if not kit.none(i.get("why")):
                notes.append((who, i["why"]))
    return {"elements": el, "lines": lines, "verdicts": {w: str(m.get("verdict", "")).lower() for w, m in meaning.items()},
            "notes": notes, "readers_with_elements": with_el, "readers": sorted(set(meaning) | set(info))}


def flags(row):
    """(elements not kept, lines crossed) for one row, by any reader."""
    r = row.get("review") or {"elements": {}, "lines": {}}
    return [e for e in ELEMENTS if e in r["elements"]], [x for x in LINES if x in r["lines"]]


def run(pack_dir, quiet=False):
    say = (lambda *a: None) if quiet else print
    pack = kit.load(os.path.join(pack_dir, "pack.json"))
    plain_pack = kit.load(os.path.join(pack_dir, "plain.json"), {})
    readings = kit.load(os.path.join(pack_dir, "readings.json"), {})
    quotes = {q["key"]: q["text"] for q in kit.load(os.path.join(pack_dir, "out", "quotations.json"), [])}
    rows = []
    for e in kit.load(os.path.join(pack_dir, "out", "plain.json"), []):
        if e["status"] != "shown":
            continue
        saved = readings.get(e["key"], {})
        current = saved if saved.get("for") == e["checked_for"] else {}
        t, why = tier(quotes[e["key"]], e["key"], plain_pack)
        rows.append({"key": e["key"], "court": quotes[e["key"]], "plain": e["plain"], "tier": t, "tier_why": why, "review": gather(current)})
    readers = sorted({w for r in rows for w in r["review"]["readers"]})
    result = {"readers": readers, "readers_with_elements": sorted({w for r in rows for w in r["review"]["readers_with_elements"]}),
              "sorting_readers": pack.get("readers", []), "of": "shown", "rows": rows}
    kit.save(os.path.join(pack_dir, "out", "legal.json"), result)
    import legal_page
    with io.open(os.path.join(pack_dir, "out", "legal.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(legal_page.page(pack, result))
    s = summary(rows)
    say("%d sentences: %d defined or set by law, %d carrying a duty, a time or a consequence, %d about the process"
        % (len(rows), s["tier"]["law"], s["tier"]["duty"], s["tier"]["process"]))
    say("read by: %s" % ", ".join(readers))
    say("%d with nothing marked by any reader; %d with a legal element marked; %d with a line of the guide marked"
        % (s["clean"], s["element_flagged"], s["line_crossed"]))
    for k, c in sorted(s["by_element"].items(), key=lambda kv: -kv[1]):
        say("  %-22s %d" % (k, c))
    return result


def summary(rows):
    by, clean, el, li = {}, 0, 0, 0
    for row in rows:
        e, x = flags(row)
        for k in e:
            by[k] = by.get(k, 0) + 1
        for k in x:
            by["line: " + k] = by.get("line: " + k, 0) + 1
        el += bool(e)
        li += bool(x)
        clean += bool(row["review"]["readers"]) and not e and not x
    return {"tier": {t: sum(1 for r in rows if r["tier"] == t) for t in ("law", "duty", "process")},
            "clean": clean, "element_flagged": el, "line_crossed": li, "by_element": by}


if __name__ == "__main__":
    args, opt = kit.options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    run(os.path.abspath(args[0]))
