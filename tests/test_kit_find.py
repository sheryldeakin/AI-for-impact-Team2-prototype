"""Finding the sources from the name of a process, run on the court pages and form texts saved in the pack (no network).

    python -I tests/test_kit_find.py

The kit's list is compared with sources.expected.json, which a person wrote after reading each document on the
court's own list. It must find all of them, propose the four this project used, and give a reason for every other
one. Where the rule and the person differ, the difference must be one this test names. Then each safeguard is
broken on purpose in a copy of the pack. Exit 1 on any fault.
"""
import io
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "kit"))
import find  # noqa: E402

PACK = os.path.join(ROOT, "kit", "packs", "indiana-protection-order")
USED = ["po0100", "po0102", "po0104", "pnw0102"]
# Where the rule's proposal and the person's list differ, and why that is expected.
KNOWN = {
    "center-bb-po-form-coversheet": "the rule proposes the cover sheet for the filer; the person left it out because who fills it in online was not checked",
    "po0107": "the court's list titles it the respondent's form; the form itself is headed for either party, so the person filed it as a later step",
}
faults = []


def check(cond, good, bad=None):
    print(("ok    " if cond else "FAIL  ") + (good if cond else (bad or good)))
    if not cond:
        faults.append(bad or good)


def load(path):
    with io.open(path, encoding="utf-8") as fh:
        return json.load(fh)


def copy_pack():
    d = os.path.join(tempfile.mkdtemp(), "pack")
    shutil.copytree(PACK, d, ignore=shutil.ignore_patterns("previous", "originals", "text"))
    return d


def kinds(s):
    return sorted({n["kind"] for n in s["notices"]})


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    check(find.stems("Ask for an order for protection") == ["order", "protect"], "the process name gives the words looked for: order, protect")
    check(find.names_it("/courts/selfservice/protection-orders", ["order", "protect"]) and not find.names_it("/courts/selfservice/divorce", ["order", "protect"]),
          "an address is kept only when it carries every word")

    p = copy_pack()
    s = find.find(p, offline=True, quiet=True)
    got = {r["id"]: r for r in s["documents"]}
    want = load(os.path.join(PACK, "sources.expected.json"))["documents"]
    check(len(want) == 30, "the person's list holds the 30 PDFs on the court's forms page")
    missing = [w["name"] for w in want if w["id"] not in got]
    check(not missing, "all 30 are found from the name of the process", "not found: %s" % ", ".join(missing))
    check(all(got[k]["included"] and got[k]["in_pack"] for k in USED), "the four forms this project used are proposed for the filer",
          "a used form is left out: %s" % [k for k in USED if not got[k]["included"]])
    blank = [w["name"] for w in want if w["id"] in got and not w["included"] and not got[w["id"]]["reason"].strip()]
    check(not blank, "each of the other 26 carries a reason", "no reason for: %s" % ", ".join(blank))
    differ = sorted(w["id"] for w in want if w["id"] in got and (got[w["id"]]["included"] != w["included"] or got[w["id"]]["role"] != w["role"]))
    check(differ == sorted(KNOWN), "the rule and the person agree on 28 of 30; the two differences are the cover sheet and PO-0107",
          "the rule and the person differ on: %s" % ", ".join(differ))
    for k in differ:
        if k in KNOWN:
            print("      differs, as expected: %s. %s" % (got[k]["name"][:40], KNOWN[k]))
    extra = [r for r in s["documents"] if r["id"] not in {w["id"] for w in want}]
    check(all(not r["included"] for r in extra), "the %d documents found beyond the court's forms page are not proposed by a rule" % len(extra),
          "proposed beyond the list: %s" % [r["name"] for r in extra if r["included"]])
    check("PO-0104" in got["po0100"]["names"] and "PO-0104" in got["po0102"]["names"] and "named in PO-0100" in got["po0104"]["found_by"],
          "a form named inside another form is recorded: PO-0100 and PO-0102 name PO-0104")
    check(len({r["sha256"] for r in s["documents"] if r.get("sha256")}) == len([r for r in s["documents"] if r.get("sha256")]),
          "the same file under two addresses is listed once")
    check(all(r["found_by"] for r in s["documents"]), "every document says how it was found")
    heads = [pg["heading"] for pg in s["pages"]]
    check(len(s["pages"]) == 5 and "Getting a Protection Order" in heads and not any("directory" in h.lower() for h in heads),
          "five court pages are about the process; a linked page whose heading does not name it is not kept", "pages kept: %s" % heads)
    check("proposed and not used by the pack" in kinds(s) and "not sorted" in kinds(s), "the cover sheet and the guides with no form number are put to the team")

    res = load(os.path.join(p, "out", "resources.json"))["resources"]
    check(len(res) > 40 and all(x["name"] and x["url"].startswith("http") and x["read"] is False for x in res)
          and not any("www.in.gov/courts" in x["url"] for x in res) and any("icadvinc.org" in x["url"] for x in res),
          "%d outside sites the court's pages link to are recorded with the court's own link text, and none is read" % len(res))

    first = io.open(os.path.join(p, "sources.json"), encoding="utf-8").read()
    find.find(p, offline=True, quiet=True)
    check(first == io.open(os.path.join(p, "sources.json"), encoding="utf-8").read(), "a second run with nothing changed writes the same list")

    # ---- each safeguard, broken on purpose ----
    p = copy_pack()
    page = os.path.join(p, "index", "in-gov-courts-iocs-publications-po-forms.html")
    t = io.open(page, encoding="utf-8").read()
    check(t.count("center-bb-po-form-po-0104.pdf") == 1, "the saved forms page lists PO-0104 once")
    cut = t.replace("center-bb-po-form-po-0104.pdf", "center-bb-po-form-po-0104.docx")
    io.open(page, "w", encoding="utf-8").write(cut)
    s = find.find(p, offline=True, quiet=True)
    texts = " ".join(n["text"] for n in s["notices"])
    check("named and not found" in kinds(s) and "PO-0104 is named in" in texts and "used by the pack and not found" in kinds(s),
          "with PO-0104 taken off the court's page, it is reported as named in PO-0100 and missing", "a missing form was not reported: %s" % kinds(s))

    p = copy_pack()
    os.remove(os.path.join(p, "found", "po0102.txt"))
    s = find.find(p, offline=True, quiet=True)
    check("not read" in kinds(s), "a document that could not be read is reported, not dropped")

    p = copy_pack()
    pk = load(os.path.join(p, "pack.json"))
    pk["sources_decisions"] = {"center-bb-po-form-coversheet": {"included": False, "by": "team", "reason": "the portal asks for this"}}
    json.dump(pk, io.open(os.path.join(p, "pack.json"), "w", encoding="utf-8"))
    s = find.find(p, offline=True, quiet=True)
    r = [x for x in s["documents"] if x["id"] == "center-bb-po-form-coversheet"][0]
    check(not r["included"] and r["decided_by"] == "team" and r["proposed"] and "proposed and not used by the pack" not in kinds(s),
          "a decision recorded in the pack wins over the rule, and the question is no longer asked")

    p = copy_pack()
    pk = load(os.path.join(p, "pack.json"))
    pk["process"] = "Ask for a divorce"
    json.dump(pk, io.open(os.path.join(p, "pack.json"), "w", encoding="utf-8"))
    for f in os.listdir(os.path.join(p, "index")):
        if f == "site-list.json":
            os.remove(os.path.join(p, "index", f))
    s = find.find(p, offline=True, quiet=True)
    check(not s["documents"] and not s["pages"], "a process with no saved pages gives an empty list, not this process's forms")

    print("\n%d fault(s)" % len(faults))
    sys.exit(1 if faults else 0)


main()
