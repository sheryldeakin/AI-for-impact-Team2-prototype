"""The framework for legal soundness: its file is complete, the sorting by legal weight works on sentences from
this project, and the page is written from a saved review. No model is called.

    python -I tests/test_kit_legal.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "kit"))
import legal  # noqa: E402
import legal_page  # noqa: E402

PACK = os.path.join(ROOT, "kit", "packs", "indiana-protection-order")
faults = []


def check(cond, good, bad=None):
    print(("ok    " if cond else "FAIL  ") + (good if cond else (bad or good)))
    if not cond:
        faults.append(bad or good)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    F = legal.F
    q1, q2, q3 = F["questions"]
    check([q["id"] for q in F["questions"]] == ["allowed", "accurate", "approval"], "the framework asks three questions: allowed, accurate, who approves")
    check(len(q2["elements"]) == 10 and all(e["says"] and e["example"] for e in q2["elements"]), "each of the ten legal elements says what must stay and gives an example")
    check(all(c["says"] and c["line"] for c in q1["checks"]) and q1["open_question"], "each check on what is allowed names the line it comes from, and the open question is stated")
    check(all(s["url"].startswith("http") and s["read"] and s["used_for"] for s in F["sources"]) and F["not_read"] and F["limits"],
          "every source has its address, how much was read and what it is used for; what was not read and the limits are listed")
    check("not a legal opinion" in F["what"].lower() or any("not a legal opinion" in x.lower() for x in F["limits"]), "the framework says it is not a legal opinion")

    t = legal.tier("A “sex offense” means one of the following crimes under Indiana law (Indiana Code § 35-42-4):")[0]
    check(t == "law", "a sentence that defines a term under Indiana law is sorted as set by law", t)
    t = legal.tier("Petitions based on harassment alone require notice to Respondent and a hearing within thirty (30) days before ANY relief may be granted.")[0]
    check(t == "duty", "a sentence with a requirement and a deadline is sorted as carrying a duty", t)
    t = legal.tier("The Petition is a public document. A copy of the Petition will be kept in the Court's file.")[0]
    check(t == "process", "a sentence about how the process works is sorted as process", t)
    check(legal.tier("anything", "dvDef", {"held": {"dvDef": "x"}})[0] == "law", "a sentence the pack already holds as a legal definition is sorted as set by law")

    row = {"review": {"elements": dict({e: "same" for e in legal.ELEMENTS}, duty="changed", who="missing"), "lines": dict({x: "no" for x in legal.LINES}, directs="yes"), "note": ""}}
    check(legal.flags(row) == (["who", "duty"], ["directs"]), "a review's marks are read as the elements not kept and the lines crossed")
    rows = [dict(row, key="a", court="c", plain="p", tier="duty", tier_why="w"),
            {"key": "b", "court": "c", "plain": "p", "tier": "process", "tier_why": "w", "review": {"elements": {e: "same" for e in legal.ELEMENTS}, "lines": {x: "no" for x in legal.LINES}, "note": "none"}}]
    s = legal.summary(rows)
    check((s["clean"], s["element_flagged"], s["line_crossed"]) == (1, 1, 1), "the counts separate sentences with nothing marked from those marked")
    html = legal_page.page({"documents": {}}, {"model": "stand-in", "of": "shown", "rows": rows})
    check("Not a legal opinion" in html and "The question this framework cannot answer" in html and "—" not in html and html.count("class=\"card\"") == 1,
          "the page states it is not a legal opinion, states the open question, and lists the marked sentence")

    print("\n%d fault(s)" % len(faults))
    sys.exit(1 if faults else 0)


main()
