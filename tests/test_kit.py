"""The court text kit, run on this project's own pack from the court files saved in it (no network).

    python -I tests/test_kit.py

It must give the same figures as the live site's own page "How the simpler language is written and checked",
which build.py computes by a different route. Then each safeguard is broken on purpose in a copy of the pack,
to show it catches what it is there for: a quotation that is not the court's, a simpler sentence that advises,
a wording changed after it was read, a review decision made for an older wording. Exit 1 on any fault.
"""
import io
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "kit"))
import build  # noqa: E402
import kit  # noqa: E402

PACK = os.path.join(ROOT, "kit", "packs", "indiana-protection-order")
faults = []


def check(cond, good, bad=None):
    print(("ok    " if cond else "FAIL  ") + (good if cond else (bad or good)))
    if not cond:
        faults.append(bad or good)


def copy_pack():
    d = os.path.join(tempfile.mkdtemp(), "pack")
    shutil.copytree(PACK, d, ignore=shutil.ignore_patterns("out", "previous"))
    return d


def edit(pack, name, change):
    p = os.path.join(pack, name)
    data = json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else {}
    data = change(data) or data
    with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False)


def main():
    run_in = copy_pack()  # the run writes its pages with today's date, so it works on a copy and leaves the saved pack alone
    fig, entries = kit.run(run_in, offline=True, quiet=True)
    site = build.plain_counts()
    check(fig["ok"] and fig["quotations"] == fig["matched"] == len(build.petition_quotes()),
          "all %d quotations are in the saved court files word for word" % fig["quotations"], "quotations %s, matched %s, site has %d" % (fig["quotations"], fig["matched"], len(build.petition_quotes())))
    same = (fig["shown"], fig["held"], fig["court_words_only"]) == (site["PLAIN_SHOWN"], site["PLAIN_HELD"], site["PLAIN_ASIS"])
    check(same, "shown, held and court's words only are %d, %d and %d, as on the live site" % (fig["shown"], fig["held"], fig["court_words_only"]),
          "the kit sorts %d / %d / %d and the site %d / %d / %d" % (fig["shown"], fig["held"], fig["court_words_only"], site["PLAIN_SHOWN"], site["PLAIN_HELD"], site["PLAIN_ASIS"]))
    grades = ("%.1f" % fig["grade_court"], "%.1f" % fig["grade_plain"], fig["easier"]) == (site["GRADE_COURT"], site["GRADE_PLAIN"], site["PLAIN_EASIER"])
    check(grades, "middle reading grade %.1f to %.1f, %d easier, as on the live site" % (fig["grade_court"], fig["grade_plain"], fig["easier"]),
          "grades differ: kit %s %s %s, site %s %s %s" % (fig["grade_court"], fig["grade_plain"], fig["easier"], site["GRADE_COURT"], site["GRADE_PLAIN"], site["PLAIN_EASIER"]))
    for who, mark in (("codex", "CODEX"), ("local gemma3:27b", "GEMMA")):
        t = fig["readers"].get(who, {})
        want = (site[mark + "_SAME"], site[mark + "_MINOR"], site[mark + "_DIFF"])
        check((t.get("same"), t.get("minor"), t.get("different")) == want, "%s: same, minor, different are %d, %d, %d, as on the live site" % ((who,) + want), "%s: kit %s, site %s" % (who, t, want))
    check(not any(e["rule_faults"] for e in entries), "no simpler sentence breaks a wording rule", "rule faults: %s" % [(e["key"], e["rule_faults"]) for e in entries if e["rule_faults"]][:3])
    check(fig["reviewed"] == 0 and fig["unread"] == 0, "nothing is marked as approved by a person, and every shown sentence has a current reading")
    site_q = {k: t for k, _, t in build.petition_quotes()}
    pack_q = {q["key"]: q["text"] for q in json.load(io.open(os.path.join(PACK, "quotations.json"), encoding="utf-8"))}
    check(site_q == pack_q, "the pack's quotations are the site's", "the pack is out of date: run python -I kit/make_first_pack.py")
    site_p = json.load(io.open(os.path.join(ROOT, "src", "plain.json"), encoding="utf-8"))
    pack_p = json.load(io.open(os.path.join(PACK, "plain.json"), encoding="utf-8"))["plain"]
    check({k: v for k, v in site_p.items() if not k.startswith("_")} == pack_p, "the pack's simpler sentences are the site's", "the pack is out of date: run python -I kit/make_first_pack.py")
    out = json.load(io.open(os.path.join(run_in, "out", "plain.json"), encoding="utf-8"))
    need = {"key", "plain", "status", "reason", "label", "grade_court", "grade_plain", "readings", "checked_for", "reviewed"}
    check(all(need <= set(e) for e in out) and all(e["reviewed"] is None for e in out), "every entry written carries its status, its checks and an empty reviewed field")
    guide = json.load(io.open(os.path.join(run_in, "out", "guide.json"), encoding="utf-8"))
    check(len(guide["entries"]) > 50 and all(set(g["quotations"]) <= set(pack_q) for g in guide["entries"]) and len(guide["refuse"]) > 20,
          "%d guide questions, each showing only the court's sentences, and %d questions to decline" % (len(guide["entries"]), len(guide["refuse"])))
    for name in ("review.html", "held.html", "report.html"):
        t = io.open(os.path.join(run_in, "out", name), encoding="utf-8").read()
        check(len(t) > 5000 and "—" not in t.split("<main>")[0], "%s is written" % name)

    # ---- each safeguard, broken on purpose ----
    key = "notice"
    p = copy_pack()
    edit(p, "quotations.json", lambda d: [dict(q, text=q["text"].replace("correct name", "full legal name")) if q["key"] == key else q for q in d])
    f, es = kit.run(p, offline=True, quiet=True)
    e = [x for x in es if x["key"] == key][0]
    check(not f["ok"] and f["dropped"] == 1 and e["status"] == "dropped", "a quotation with two words changed is not found in the court's file, and the run fails", "a changed quotation was accepted: %s" % e["status"])

    p = copy_pack()
    edit(p, "plain.json", lambda d: d["plain"].__setitem__(key, "You should find the respondent's correct name before you file a case."))
    f, es = kit.run(p, offline=True, quiet=True)
    e = [x for x in es if x["key"] == key][0]
    check(e["status"] == "court_words_only" and any("advice" in x for x in e["rule_faults"]), "a simpler sentence that says \"you should\" is not shown", "advice got through: %s %s" % (e["status"], e["rule_faults"]))

    p = copy_pack()
    edit(p, "plain.json", lambda d: d["plain"].__setitem__(key, "To file a case, you need the respondent's right name."))
    f, es = kit.run(p, offline=True, quiet=True)
    e = [x for x in es if x["key"] == key][0]
    check(e["status"] == "unread" and not e["readings"], "a simpler sentence changed after it was read is not shown until it is read again", "a reading for an older wording still counted: %s" % e["status"])

    p = copy_pack()
    edit(p, "plain.json", lambda d: d["plain"].__setitem__(key, "To file a case, you need the respondent's correct name and 2 forms."))
    f, es = kit.run(p, offline=True, quiet=True)
    e = [x for x in es if x["key"] == key][0]
    check(any("adds the number 2" in x for x in e["rule_faults"]), "a simpler sentence that adds a number is caught", "an added number got through: %s" % e["rule_faults"])

    good = [x for x in entries if x["key"] == key][0]["checked_for"]
    p = copy_pack()
    edit(p, "review.json", lambda d: {"plain": {key: {"decision": "approve", "for": good, "by": "A person", "on": "2026-12-16"},
                                                "noFees": {"decision": "approve", "for": "000000000000", "by": "A person", "on": "2026-12-16"},
                                                "public": {"decision": "court_words", "for": [x for x in entries if x["key"] == "public"][0]["checked_for"], "by": "A person", "on": "2026-12-16"}}})
    f, es = kit.run(p, offline=True, quiet=True)
    by = {x["key"]: x for x in es}
    check(by[key]["reviewed"] == {"by": "A person", "on": "2026-12-16"} and by[key]["status"] == "shown", "an approval saved from the review page marks that sentence as reviewed")
    check(by["noFees"]["reviewed"] is None, "an approval made for an older wording is ignored", "a stale approval counted")
    check(by["public"]["status"] == "court_words_only" and by["public"]["reviewed"], "a sentence a person keeps in the court's words is no longer shown in simpler wording")
    check(f["reviewed"] == 2, "the count of reviewed sentences is 2", "reviewed is %s" % f["reviewed"])

    for label, raw, word in (("a sign-in page", b"<html><body><form><input type='password' name='p'></form>" + b"x" * 400 + b"</body></html>", "sign-in"),
                             ("an almost empty page", b"<html><body><main><p>Moved.</p></main></body></html>", "almost no text"),
                             ("a file that is neither a PDF nor a page", b"PK\x03\x04 a spreadsheet", "neither")):
        try:
            kit.convert(raw)
            check(False, "", "%s was accepted as a source" % label)
        except kit.Refused as why:
            check(word in str(why), "%s is refused as a source" % label, "%s was refused for the wrong reason: %s" % (label, why))
    check(kit.canon("Respondent—there “is”  one") == kit.canon("Respondent--there \"is\" one"), "a long dash, two hyphens and curly quotation marks compare as the same words")
    check(kit.html_text(b"<main><p>represented by an <a href='x'>attorney</a>, who is</p>" + b"<p>y</p>" * 5 + b"</main>").startswith("represented by an attorney, who is"), "a link inside a sentence leaves no stray space before the comma")

    print("\n%d fault(s)" % len(faults))
    sys.exit(1 if faults else 0)


main()
