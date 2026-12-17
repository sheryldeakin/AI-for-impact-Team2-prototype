"""The criteria for a simpler sentence: the court's own terms, the grade counted with them set aside, and each
scripted check, tried on sentences from this project's pack.

    python -I tests/test_kit_criteria.py

Exit 1 on any fault.
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "kit"))
import criteria  # noqa: E402
import criteria_page  # noqa: E402
import kit  # noqa: E402

PACK = os.path.join(ROOT, "kit", "packs", "indiana-protection-order")
faults = []


def check(cond, good, bad=None):
    print(("ok    " if cond else "FAIL  ") + (good if cond else (bad or good)))
    if not cond:
        faults.append(bad or good)


def ids(result, level=None):
    return [m["id"] for m in result["marks"] if level is None or m["level"] == level]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pack = kit.load(os.path.join(PACK, "pack.json"))
    terms = criteria.Terms(PACK, pack)
    C = criteria.CRITERIA
    known = {cr["id"] for g in C["groups"] for cr in g["criteria"]}

    def run(court, plain):
        return criteria.check(court, plain, terms, pack)

    check(all(cr.get("says") and cr.get("why") and cr.get("source") and cr.get("how") for g in C["groups"] for cr in g["criteria"]),
          "every criterion says what it requires, why, where it comes from and how it is checked")
    check(len(terms.defs) > 100 and "affidavit" in terms.defs and terms.defs["petitioner"].get("quotation") == "defPetitioner",
          "the court's terms come from its glossary and from sentences its forms define terms in")
    check(all(d["definition"] for d in terms.defs.values()), "every term set aside has a definition in the court's own words")

    # the grade
    hard = "The confidential information must stay excluded from public access, under the legal authority listed below."
    r = run("x", hard)
    check("grade" in ids(r, "fail") and r["grade"] > 9, "a sentence of long everyday words is over the grade 9 limit even with terms set aside (%.1f)" % r["grade"])
    a = "You must attach affidavits from one or more people who know the facts."
    check(terms.grade(a) < kit.grade(a), "a court term counts as one short word: %.1f as written, %.1f with it set aside" % (kit.grade(a), terms.grade(a)))
    b = "You must attach photographs from one or more people who know the facts."
    check("photographs" not in terms.defs and terms.grade(b) == kit.grade(b), "a long word the court does not define counts in full")
    check(terms.found("The judge can order these right away.") == ["order"] and "right" not in terms.defs,
          "\"right away\" is not read as the court's term \"right\"")
    check(terms.found("In order to file a case, you need the name.") == [], "\"in order to\" is not read as the court's term \"order\"")

    # legal terms kept
    r = run("The Clerk has to create a new and different court case for each Respondent--there can be only one Respondent per case.",
            "Each respondent needs a separate court case. A case can have only one respondent.")
    check("terms_kept" in ids(r, "miss") and "clerk" in " ".join(m["note"] for m in r["marks"]), "a simpler sentence that leaves out the clerk is marked")
    r = run("If you were the victim of a criminal sex offense where the defendant was convicted, the order may last for life.",
            "If the respondent was convicted of a criminal sex offense against you, the order may last for life.")
    check("terms_kept" in ids(r, "miss"), "\"defendant\" restated as \"respondent\" is marked as a replaced term")
    r = run("These court orders are called \"Orders for Protection\".", "These court orders are called orders for protection.")
    check("terms_kept" not in ids(r), "a term that is kept is not marked")
    r = run("The Petitioner can ask for a hearing at any time after service of the order.", "You can ask for a hearing at any time after the order has been served.")
    check("terms_kept" not in ids(r) and "you" not in ids(r), "\"the Petitioner\" said as \"you\", and \"service\" as \"served\", are not marked as replaced")
    r = run("The Petitioner must file a Petition.", "The petitioner must file a petition.")
    check("you" in ids(r, "miss"), "\"the petitioner\" where the sentence could say \"you\" is marked")

    # sentence length, voice, negatives, verbs, parentheses
    long45 = " ".join(["word"] * 45) + "."
    long25 = " ".join(["word"] * 25) + "."
    check("one_idea" in ids(run("x", long45), "fail") and "one_idea" in ids(run("x", long25), "miss") and "one_idea" not in ids(run("x", "The court keeps a copy.")),
          "a sentence past 40 words is over the limit, past 20 misses the goal, and a short one passes")
    check("active" in ids(run("x", "A copy will be kept in the court's file."), "signal") and "active" not in ids(run("x", "The court keeps a copy in its file.")),
          "\"will be kept\" is put to a reader; \"the court keeps\" is not")
    check("positive" in ids(run("x", "These do not need a hearing unless the respondent asks for one."), "signal"), "two negatives in one sentence are put to a reader")
    check("direct_verb" in ids(run("x", "The judge will make a decision at the hearing."), "signal") and "direct_verb" not in ids(run("x", "The judge will decide at the hearing.")),
          "\"make a decision\" is put to a reader; \"decide\" is not")
    check("no_parentheses" in ids(run("x", "The order has been served (formally delivered)."), "signal") and "no_parentheses" not in ids(run("x", "Use the Confidential Form (PO-0104).")),
          "an explanation in parentheses is marked; a form number in parentheses is not")
    r = run("Call the ACP at: (317) 232-4747", "The ACP's phone number is (317) 232-4747.")
    check("easier_than_court" not in ids(r), "a sentence already at the goal is not asked to be easier than the court's")

    # respectful wording: her example, word for word, and a verb that must not be mistaken for a judging word
    check(criteria.casual_words("Acts of domestic or family violence", "What kinds of bad behavior can I get an order for?", pack) == ["bad"],
          "\"What kinds of bad behavior can I get an order for?\" is marked for the word \"bad\"")
    check("respectful" in ids(run("you should use a mailing address that you feel comfortable having public", "Use a mailing address you are okay with being public."), "miss"),
          "\"okay\" in a simpler sentence is marked")
    check("respectful" not in ids(run("Court orders are not issued just because a person asks for one.", "Asking for a court order does not mean the court will issue one.")),
          "\"does not mean\" is not mistaken for a judging word")
    check("respectful" not in ids(run("The respondent caused bad injuries.", "The respondent caused bad injuries to you.")), "a word the court itself uses is not marked")

    # the survey
    s = criteria.survey(PACK)
    rows = s["rows"]
    check(len(rows) == 95, "all 95 shown sentences are checked", "%d rows" % len(rows))
    check(all(r["grade"] <= r["grade_as_written"] + 0.05 for r in rows), "setting the court's terms aside never raises a grade")
    check(all(m["id"] in known for r in rows for m in r["marks"]), "every mark names a criterion in criteria.json")
    shown = {r["key"] for r in rows}
    ex = [cr["example"]["key"] for g in C["groups"] for cr in g["criteria"] if cr.get("example")]
    check(all(k in shown for k in ex), "every example in criteria.json is a sentence in the pack", "missing: %s" % [k for k in ex if k not in shown])
    c = criteria.counts(rows)
    p1, p2 = criteria_page.page(s, c), criteria_page.page(criteria.survey(PACK), c)
    check(p1 == p2 and len(p1) > 20000 and "—" not in p1, "the page is written the same way twice, and has no long dash")
    check(p1.count("<abbr title=") > 50 and "title=\"\"" not in p1, "the court's terms on the page carry the court's definitions")

    print("\n%d fault(s)" % len(faults))
    sys.exit(1 if faults else 0)


main()
