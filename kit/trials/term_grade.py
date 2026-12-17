"""How much of a simpler sentence's reading grade comes from legal terms it has to keep?

    python -I kit/trials/term_grade.py kit/packs/<name> <the court's glossary as text, one "Term: definition" a line>

Each shown simpler sentence is graded twice: as written, and with every term from the court's own glossary counted
as one short word. The second grade is what the sentence asks of a reader who has the court's definition beside the
term. The gap between the two is the part of the grade the terms account for. Terms come only from the court's
glossary, so nobody chooses which words count as legal.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import kit  # noqa: E402


def terms_of(path):
    out = []
    for line in io.open(path, encoding="utf-8"):
        m = re.match(r"^([A-Z][A-Za-z' /-]{2,40}?)(?: \([A-Za-z ]+\))?: \S", line)
        if m:
            for t in re.split(r"\s*/\s*", m.group(1)):
                out.append(t.strip().lower())
    return sorted(set(out), key=lambda t: -len(t))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pack, gloss = sys.argv[1], sys.argv[2]
    terms = terms_of(gloss)
    pat = re.compile(r"\b(%s)(s|es|'s)?\b" % "|".join(re.escape(t) for t in terms), re.I)
    plain = [e for e in json.load(io.open(os.path.join(pack, "out", "plain.json"), encoding="utf-8")) if e["status"] == "shown"]
    rows, used = [], {}
    for e in plain:
        found = [m.group(1).lower() for m in pat.finditer(e["plain"])]
        for t in found:
            used[t] = used.get(t, 0) + 1
        rows.append({"key": e["key"], "as_written": kit.grade(e["plain"]), "terms_as_one_word": kit.grade(pat.sub("term", e["plain"])), "terms": found})
    n = len(rows)
    with_t = [r for r in rows if r["terms"]]

    def count(key, top):
        return sum(1 for r in rows if r[key] <= top)

    mean = lambda rs, k: sum(r[k] for r in rs) / max(1, len(rs))  # noqa: E731
    print("%d terms in the court's glossary; %d shown simpler sentences; %d of them use at least one term" % (len(terms), n, len(with_t)))
    print("\n%-34s %-12s %s" % ("", "as written", "terms as one short word"))
    print("%-34s %-12.1f %.1f" % ("average grade, all %d" % n, mean(rows, "as_written"), mean(rows, "terms_as_one_word")))
    print("%-34s %-12.1f %.1f" % ("average grade, the %d with a term" % len(with_t), mean(with_t, "as_written"), mean(with_t, "terms_as_one_word")))
    print("%-34s %-12d %d" % ("at or under grade 6", count("as_written", 6), count("terms_as_one_word", 6)))
    print("%-34s %-12d %d" % ("over 6, at or under 9", count("as_written", 9) - count("as_written", 6), count("terms_as_one_word", 9) - count("terms_as_one_word", 6)))
    print("%-34s %-12d %d" % ("over grade 9", n - count("as_written", 9), n - count("terms_as_one_word", 9)))
    print("\nterms used most: %s" % ", ".join("%s (%d)" % kv for kv in sorted(used.items(), key=lambda kv: -kv[1])[:12]))
    still = sorted([r for r in rows if r["terms_as_one_word"] > 9], key=lambda r: -r["terms_as_one_word"])
    by = {e["key"]: e["plain"] for e in plain}
    print("\nstill over grade 9 with terms set aside (%d), highest first:" % len(still))
    for r in still[:8]:
        print("  %.1f  %s: %s" % (r["terms_as_one_word"], r["key"], by[r["key"]][:150]))
    json.dump({"terms": len(terms), "rows": rows}, io.open(os.path.join(HERE, "term-grade-results.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)


main()
