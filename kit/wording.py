"""Part 3 of the court text kit: the simpler wording.

    python -I kit/wording.py kit/packs/<name>     check and sort every simpler sentence, and write the review pages

It needs out/quotations.json (the court's sentences already found word for word, written by part 2, or a list a
team supplies in the same layout) and the pack's plain.json (the simpler sentences and the decisions recorded).

This is the only part where a sentence is reworded, so it is the only part where meaning can be lost. Nothing it
writes is marked as reviewed unless the pack's review.json says a person approved it.

Related commands, all in this part:
  python -I kit/criteria.py <pack>                 how the shown sentences do against the written criteria
  python -I kit/draft.py <pack>                    draft again, with a model on this computer, what misses a criterion
  python -I kit/reader.py <pack> --model=<name>    have a second model read each draft

What it writes: out/plain.json, out/review.html, out/held.html, out/report.html.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import *  # noqa: E402,F401,F403  the shared helpers, so this part stands alone
from common import fingerprint, grade, load, options, save  # noqa: E402

ADVICE = re.compile(r"\b(you should|we recommend|i recommend|it is best|the best|make sure|be sure|don't forget|remember to|you need to consider)\b", re.I)
SAYS = re.compile(r"\b(the instructions|the form|the court|the petition)\b[^.]*\b(say|says|recommend|recommends|strongly recommend)\b", re.I)
LONG_DASH = re.compile("—|–")
WORD_NUMBER = {"two": "2", "thirty": "30"}
MAX_WORDS = 40      # in one sentence of a simpler version
ASIS_WORDS = 14     # a quotation kept "as written" because it is already plain is at most this long


def numbers(t, not_numbers):
    """Every number, dollar amount and phone number in a sentence. List marks such as (1) and (A) are not
    numbers, and neither are the pack's own exceptions (a form's name, a code section)."""
    s = re.sub(r"\((\d+)\)\s*days", r" \1 days", t)
    s = re.sub(r"\(([0-9A-Z])\)", " ", s)
    for x in not_numbers:
        s = s.replace(x, " ")
    out = set(re.sub(r"\s+", "", x) for x in re.findall(r"\(\d{3}\)\s*\d{3}-\d{4}|\$?\d+(?:\.\d+)?", s))
    for w in re.split(r"[^a-z]+", s.lower()):
        if w in WORD_NUMBER:
            out.add(WORD_NUMBER[w])
    return out


def rule_faults(court, plain, pack):
    """The rules a script can test on one pair, as the site's own test applies them. Returns a list of plain-words faults."""
    out = []
    skip = pack.get("not_numbers", [])
    nq, np_ = numbers(court, skip), numbers(plain, skip)
    out += ["the quotation's %s is missing" % n for n in sorted(nq - np_)]
    out += ["it adds the number %s" % n for n in sorted(np_ - nq)]
    out += ["the email address %s is missing" % e for e in re.findall(r"[\w.]+@[\w.]+\w", court) if e not in plain]
    m = ADVICE.search(plain)
    if m and not SAYS.search(plain):
        out.append("it reads as advice: \"%s\"" % m.group(0))
    banned = [w for w in pack.get("banned_words", []) if re.search(r"\b%s\b" % re.escape(w), plain, re.I)]
    if banned or LONG_DASH.search(plain):
        out.append("a banned word or a long dash" + (": " + ", ".join(banned) if banned else ""))
    for s in re.split(r"(?<=[.?!])\s+", plain):
        if len(s.split()) > MAX_WORDS:
            out.append("a sentence of %d words" % len(s.split()))
    if plain.strip() == court.strip():
        out.append("it is a copy of the quotation")
    wq, wp = len(court.split()), len(plain.split())
    if wp > wq * 1.6 + 8:
        out.append("%d words for a quotation of %d" % (wp, wq))
    return out


def none(s):
    return not s or re.match(r"^none\.?$", str(s).strip(), re.I) is not None


def worst(readings):
    v = [str(r.get("verdict", "")).lower() for r in readings.values()]
    return "different" if "different" in v else "minor" if "minor" in v else "same" if v else ""


def sort_by_rule(e):
    """Where the rule puts a sentence, from the checks alone. Returns (status, reason)."""
    if not e["matched"]:
        return "dropped", "the quotation is not in the court's document"
    if e["plain"] is None:
        return "court_words_only", "no simpler version was written"
    if e["rule_faults"]:
        return "court_words_only", "the simpler version breaks a rule: " + "; ".join(e["rule_faults"])
    if not e["readings"]:
        return "unread", "no reading of this wording by a model that did not write it"
    info = e["information"]
    if any(str(r.get("kind", "")).lower() == "legal definition" for r in info.values()):
        return "held", "a reader says the sentence is a definition set by law"
    crossed = sorted(set(str(r.get("line", "")).lower() for r in info.values() if not none(r.get("line"))))
    if crossed:
        return "held", "a reader says the simpler version " + " and ".join(crossed)
    if worst(e["readings"]) == "different":
        return "held", "a reader says the meaning is different"
    return "shown", ""


def sort_entry(e, plain_pack, review):
    """The status a site uses: a decision the pack records comes first, then a person's review, then the rule."""
    k = e["key"]
    e["rule_status"], e["rule_reason"] = sort_by_rule(e)
    status, reason = e["rule_status"], e["rule_reason"]
    if e["matched"]:
        if k in plain_pack.get("court_words_only", {}):
            status, reason = "court_words_only", plain_pack["court_words_only"][k]
        elif k in plain_pack.get("held", {}):
            status, reason = "held", plain_pack["held"][k]
        elif status == "held" and k in plain_pack.get("kept", {}) and not e["rule_faults"]:
            # shown although the rule would hold it: the pack records why, and the review page asks a person to confirm
            status, reason = "shown", plain_pack["kept"][k]
    e["status"], e["reason"], e["reviewed"] = status, reason, None
    r = (review or {}).get("plain", {}).get(k)
    if r and r.get("for") == e["checked_for"] and e["matched"]:
        if r.get("decision") == "approve" and status in ("shown", "held") and not e["rule_faults"] and e["plain"]:
            e["status"], e["reviewed"] = "shown", {"by": r.get("by", ""), "on": r.get("on", "")}
            if r.get("reason"):
                e["reason"] = r["reason"]
        elif r.get("decision") == "court_words":
            e["status"], e["reason"], e["reviewed"] = "court_words_only", r.get("reason") or "kept in the court's words at review", {"by": r.get("by", ""), "on": r.get("on", "")}
    return e


def middle(vals):
    vals = sorted(vals)
    n = len(vals)
    return None if not n else vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2


def run(pack_dir, quotes=None, quiet=False):
    """{figures, entries, by, ...}. quotes comes from part 2 when the parts run together; alone, out/quotations.json is read."""
    say = (lambda *a: None) if quiet else print
    pack = load(os.path.join(pack_dir, "pack.json"))
    if not pack:
        sys.exit("no pack.json in " + pack_dir)
    if quotes is None:
        quotes = load(os.path.join(pack_dir, "out", "quotations.json"))
        if quotes is None:
            sys.exit("no out/quotations.json in the pack: run part 2 first (python -I kit/questions.py <pack>), or put a checked list there")
    plain_pack = load(os.path.join(pack_dir, "plain.json"), {"plain": {}})
    readings = load(os.path.join(pack_dir, "readings.json"), {})
    review = load(os.path.join(pack_dir, "review.json"), {})

    entries = []
    for q in quotes:
        k = q["key"]
        p = plain_pack["plain"].get(k)
        edit = review.get("plain", {}).get(k, {})
        if edit.get("decision") == "edit" and edit.get("text"):
            p = edit["text"]
        e = {"key": k, "court": q["text"], "plain": p, "document": q["document"], "matched": q["matched"],
             "checked_for": fingerprint(q["text"], p) if p else "", "rule_faults": [], "readings": {}, "information": {},
             "grade_court": grade(q["text"]), "grade_plain": grade(p) if p else None, "edited_at_review": bool(edit.get("decision") == "edit")}
        if p:
            e["rule_faults"] = rule_faults(q["text"], p, pack)
            saved = readings.get(k, {})
            if saved.get("for") == e["checked_for"]:
                # A reader sorts sentences only when a person has listed it in pack.json. Other readings are kept
                # and shown, and move nothing until someone decides that reader is to be relied on.
                sorters = set(pack.get("readers", []))
                e["readings"] = {w: r for w, r in saved.get("meaning", {}).items() if not sorters or w in sorters}
                e["information"] = {w: r for w, r in saved.get("information", {}).items() if not sorters or w in sorters}
        if k in plain_pack.get("court_words_only", {}) and len(q["text"].split()) > ASIS_WORDS and "already plain" in plain_pack["court_words_only"][k]:
            e["rule_faults"].append("listed as already plain, but is %d words long" % len(q["text"].split()))
        entries.append(sort_entry(e, plain_pack, review))

    by = {s: [e for e in entries if e["status"] == s] for s in ("shown", "held", "court_words_only", "unread", "dropped")}
    shown = by["shown"]
    names = sorted(set(w for e in entries for w in e["readings"]))
    figures = {
        "quotations": len(entries), "matched": sum(1 for e in entries if e["matched"]),
        "shown": len(shown), "held": len(by["held"]), "court_words_only": len(by["court_words_only"]),
        "unread": len(by["unread"]), "dropped": len(by["dropped"]),
        "reviewed": sum(1 for e in entries if e["reviewed"]),
        "grade_court": middle([e["grade_court"] for e in shown]), "grade_plain": middle([e["grade_plain"] for e in shown]),
        "easier": sum(1 for e in shown if e["grade_plain"] < e["grade_court"]),
        "readers": {w: {v: sum(1 for e in shown if str(e["readings"].get(w, {}).get("verdict", "")).lower() == v) for v in ("same", "minor", "different")} for w in names},
        "rule_agrees": sum(1 for e in entries if e["rule_status"] == e["status"]),
    }
    save(os.path.join(pack_dir, "out", "plain.json"), [
        {"key": e["key"], "plain": e["plain"], "status": e["status"], "reason": e["reason"],
         "label": pack.get("label", "The site's wording, not the court's."),
         "grade_court": e["grade_court"], "grade_plain": e["grade_plain"], "readings": e["readings"], "information": e["information"],
         "checked_for": e["checked_for"], "reviewed": e["reviewed"]} for e in entries])
    f = figures
    say("%d shown, %d held for court staff, %d in the court's words only, %d with no current reading" % (f["shown"], f["held"], f["court_words_only"], f["unread"]))
    say("reviewed by a person: %d of %d" % (f["reviewed"], f["quotations"]))
    if shown:
        say("middle reading grade of the shown sentences: %.1f to %.1f; %d of %d score as easier" % (f["grade_court"], f["grade_plain"], f["easier"], f["shown"]))
    for w, t in f["readers"].items():
        say("%s: same %d, minor %d, different %d" % (w, t["same"], t["minor"], t["different"]))
    say("the rule alone gives the same answer as the pack's recorded decision for %d of %d" % (f["rule_agrees"], f["quotations"]))
    return {"pack": pack, "figures": figures, "entries": entries, "by": by, "plain_pack": plain_pack, "review": review, "quotes": quotes}


if __name__ == "__main__":
    args, opt = options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    import kit
    pack_dir = os.path.abspath(args[0])
    w = run(pack_dir)
    kit.write_pages(pack_dir, wording=w)
    print("wrote %s" % os.path.join(pack_dir, "out", "review.html"))
