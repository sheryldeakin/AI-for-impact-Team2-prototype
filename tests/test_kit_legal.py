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
    check("not a legal opinion" in F["what"].lower() and "does not show that the simplification is permitted" in F["what"], "the framework says it is not a legal opinion and does not show the simplification is permitted")
    check(all("not approval" in tr["who"] for tr in q3["tiers"][1:]), "no tier lets a sentence through on readers' agreement alone")

    t = legal.tier("A “sex offense” means one of the following crimes under Indiana law (Indiana Code § 35-42-4):")[0]
    check(t == "law", "a sentence that defines a term under Indiana law is sorted as set by law", t)
    t = legal.tier("Petitions based on harassment alone require notice to Respondent and a hearing within thirty (30) days before ANY relief may be granted.")[0]
    check(t == "duty", "a sentence with a requirement and a deadline is sorted as carrying a duty", t)
    t = legal.tier("The Petition is a public document. A copy of the Petition will be kept in the Court's file.")[0]
    check(t == "process", "a sentence about how the process works is sorted as process", t)
    check(legal.tier("anything", "dvDef", {"held": {"dvDef": "x"}})[0] == "law", "a sentence the pack already holds as a legal definition is sorted as set by law")

    # one review, gathered from every reader's saved reading
    same = {e: "same" for e in legal.ELEMENTS}
    saved = {"for": "x",
             "meaning": {"codex": {"adds": "none", "drops": "none", "changes": "none", "advice": "no", "verdict": "same"},
                         "local qwen3.8:27b": {"adds": "none", "drops": "the Clerk as the one who must act", "changes": "none", "advice": "no", "verdict": "minor",
                                               "elements": dict(same, who="missing", duty="changed")}},
             "information": {"codex": {"kind": "process", "line": "none", "why": "none"},
                             "local gemma3:27b": {"kind": "process", "line": "directs", "why": "B tells the reader to carry the order."}}}
    g = legal.gather(saved)
    check(sorted(g["elements"]) == ["duty", "who"] and g["elements"]["who"] == {"mark": "missing", "by": ["local qwen3.8:27b"]},
          "an element a reader marked is gathered with the reader's name")
    check(g["lines"] == {"directs": ["local gemma3:27b"]} and g["verdicts"]["codex"] == "same" and g["readers_with_elements"] == ["local qwen3.8:27b"],
          "a line of the guide marked by an earlier reader is gathered into the same record, beside the verdicts")
    check(legal.gather({})["readers"] == [] and legal.line_of("none") is None and legal.line_of("Interprets the statute") == "interprets" and legal.line_of("applies") == "specific",
          "a pair with no reading has no readers, and a reader's line is read into the framework's own")
    rows = [{"key": "a", "court": "c", "plain": "p", "tier": "duty", "tier_why": "w", "review": g},
            {"key": "b", "court": "c", "plain": "p", "tier": "process", "tier_why": "w",
             "review": legal.gather({"meaning": {"codex": {"verdict": "same", "elements": same}}, "information": {"codex": {"line": "none"}}})}]
    check(legal.flags(rows[0]) == (["who", "duty"], ["directs"]) and legal.flags(rows[1]) == ([], []), "a row's marks are the elements not kept and the lines crossed, by any reader")
    s = legal.summary(rows)
    check((s["clean"], s["element_flagged"], s["line_crossed"]) == (1, 1, 1), "the counts separate sentences with nothing marked from those marked")
    html = legal_page.page({"documents": {}}, {"readers": g["readers"], "readers_with_elements": g["readers_with_elements"], "of": "shown", "rows": rows})
    check("Not a legal opinion" in html and "The question this self-check cannot answer" in html and "\u2014" not in html and html.count("class=\"pair\"") == 1,
          "the page states it is not a legal opinion, states the open question, and lists the marked sentence")
    check("Next steps, in order" in html and "could not reach an Indiana lawyer" in html and len(F["next_steps"]) >= 5,
          "the page says no lawyer has reviewed it and lists the next steps")
    check("no sentence is approved because models agree" in html, "the page says a reader's agreement is not approval")

    # the one reader's question carries all three parts, so there is one review and not two
    import reader
    check(all(k in reader.ANSWER for k in ("verdict", "kind", "line")) and "Be strict" in reader.ASK_ELEMENTS and "is \"same\"." not in reader.ASK_ELEMENTS.split("neither sentence has it.")[1]
          and list(reader.ELEMENTS) == legal.ELEMENTS == [e["id"] for e in q2["elements"]],
          "one reading holds the meaning, the guide's lines and the ten elements; the elements are asked strictly and alone, and the list is the framework's")

    print("\n%d fault(s)" % len(faults))
    sys.exit(1 if faults else 0)


main()
