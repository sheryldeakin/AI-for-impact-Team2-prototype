"""The kit's three parts, each run alone on a copy of this project's pack, and all three run together.

    python -I tests/test_kit_parts.py

Each part must give the same result alone as it does in the full run. Part 2's proposing step is tried with a
stand-in for the model, so the test needs no graphics card: what matters is that a sentence the model changed is
thrown away. Exit 1 on any fault.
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
import common  # noqa: E402
import kit  # noqa: E402
import propose  # noqa: E402
import questions  # noqa: E402
import sources  # noqa: E402
import wording  # noqa: E402

PACK = os.path.join(ROOT, "kit", "packs", "indiana-protection-order")
faults = []


def check(cond, good, bad=None):
    print(("ok    " if cond else "FAIL  ") + (good if cond else (bad or good)))
    if not cond:
        faults.append(bad or good)


def copy_pack(skip=("out", "previous")):
    d = os.path.join(tempfile.mkdtemp(), "pack")
    shutil.copytree(PACK, d, ignore=shutil.ignore_patterns(*skip))
    return d


def load(p, name):
    with io.open(os.path.join(p, name), encoding="utf-8") as fh:
        return json.load(fh)


def main():
    sys.stdout.reconfigure(encoding="utf-8")

    # all three together
    p = copy_pack()
    f, entries = kit.run(p, offline=True, quiet=True)
    check((f["quotations"], f["matched"], f["shown"], f["held"], f["court_words_only"]) == (133, 133, 95, 21, 17) and f["ok"],
          "the three parts run together give 133 quotations, 95 shown, 21 held, 17 in the court's words")
    for name in ("sources.html", "questions.html", "review.html", "held.html", "report.html", "quotations.json", "guide.json", "plain.json"):
        check(os.path.getsize(os.path.join(p, "out", name)) > 1500, "the full run writes out/%s" % name)
    together = {n: io.open(os.path.join(p, "out", n), encoding="utf-8").read() for n in ("quotations.json", "guide.json", "plain.json")}

    # part 1 alone
    p = copy_pack()
    s = sources.run(p, offline=True, quiet=True)
    check(len(s["docs"]) == 5 and not s["refused"] and s["found"] and len(s["found"]["documents"]) >= 30,
          "part 1 alone reads the pack's 5 documents and lists every document for the process")
    check(not os.path.exists(os.path.join(p, "out", "plain.json")) and not os.path.exists(os.path.join(p, "out", "quotations.json")),
          "part 1 alone writes nothing that belongs to the other parts")
    saved = common.saved_docs(p, s["pack"])
    check(all(common.canon(" ".join(saved[k]["pages"])) == common.canon(" ".join(s["docs"][k]["pages"])) and saved[k]["kind"] == s["docs"][k]["kind"] for k in s["docs"]),
          "the text part 1 saves reads back as the same words, so part 2 can start from the saved files")

    # part 2 alone, from the saved text
    q = questions.run(p, quiet=True)
    check(len(q["quotes"]) == 133 and all(x["matched"] for x in q["quotes"]) and len(q["guide"]) == 71 and not q["bad_guide"],
          "part 2 alone finds all 133 quotations word for word and keeps all 71 guide questions")
    check(io.open(os.path.join(p, "out", "quotations.json"), encoding="utf-8").read() == together["quotations.json"]
          and io.open(os.path.join(p, "out", "guide.json"), encoding="utf-8").read() == together["guide.json"],
          "part 2 alone writes the same quotations and guide files as the full run")
    check(not os.path.exists(os.path.join(p, "out", "plain.json")), "part 2 alone writes no simpler wording")

    # part 3 alone, from part 2's file
    w = wording.run(p, quiet=True)
    fg = w["figures"]
    check((fg["shown"], fg["held"], fg["court_words_only"]) == (95, 21, 17) and io.open(os.path.join(p, "out", "plain.json"), encoding="utf-8").read() == together["plain.json"],
          "part 3 alone, reading part 2's file, gives the same 95, 21 and 17 and the same file as the full run")
    kit.write_pages(p, wording=w)
    check(os.path.getsize(os.path.join(p, "out", "review.html")) > 5000, "part 3 alone writes the review page")

    # each part says what it is missing
    p2 = copy_pack()
    try:
        wording.run(p2, quiet=True)
        check(False, "", "part 3 ran with no checked quotations")
    except SystemExit as e:
        check("part 2" in str(e), "part 3 with no checked quotations stops and says to run part 2")
    p3 = copy_pack(skip=("out", "previous", "text"))
    q3 = questions.run(p3, quiet=True)
    check(not any(x["matched"] for x in q3["quotes"]) and len(q3["guide"]) == 0, "part 2 with no saved text finds nothing and keeps no question, and does not pretend otherwise")

    # part 2 drops what is not the court's
    p4 = copy_pack()
    qs = load(p4, "quotations.json")
    qs = [dict(x, text=x["text"].replace("correct name", "full legal name")) if x["key"] == "notice" else x for x in qs]
    json.dump(qs, io.open(os.path.join(p4, "quotations.json"), "w", encoding="utf-8"))
    q4 = questions.run(p4, quiet=True)
    check(sum(1 for x in q4["quotes"] if not x["matched"]) == 1 and any("notice" in miss for _, miss in q4["bad_guide"]),
          "part 2 alone drops a quotation with two words changed, and leaves out the guide question that used it")

    # the proposing step, with a stand-in for the model
    p5 = copy_pack()
    before = io.open(os.path.join(p5, "quotations.json"), encoding="utf-8").read()
    real = "In order to file a case, you must have the Respondent's correct name."
    changed = "To file a case, you must have the Respondent's full legal name."

    def stand_in(model, prompt, predict=0):
        if "PAGE:" in prompt:
            # the page's own line breaks fall inside the sentence, so compare the words, as the kit does
            return {"sentences": [real, changed, "Too short."]} if common.canon(real) in common.canon(prompt) else {"sentences": []}
        n = prompt.count("\n1. ") and len([ln for ln in prompt.split("\n") if ln[:1].isdigit() and ". " in ln[:4]])
        return {"questions": {str(i + 1): ("Should I file a case?" if i == 0 else "What is this?") for i in range(max(1, n))}}

    propose.ask = stand_in
    r = propose.run(p5, model="stand-in", only={"po0102"}, quiet=True)
    check(len(r["quotations"]) == 1 and r["quotations"][0]["text"] == real, "a sentence the model copied exactly is kept, with its page")
    why = {a["text"]: a["reason"] for a in r["set_aside"]}
    check(changed in why and "word for word" in why[changed], "a sentence the model changed is not passed on as the court's, and is listed with the reason")
    check("Too short." in why and why["Too short."], "an entry the model made up is listed with the reason, not dropped out of sight")
    check(r["questions_to_decline"] == ["Should I file a case?"] and not r["entries"] and "advice" in why["Should I file a case?"],
          "a question that asks for advice is set aside with the reason, not offered as a guide question")
    check(io.open(os.path.join(p5, "quotations.json"), encoding="utf-8").read() == before and os.path.exists(os.path.join(p5, "proposed.json")),
          "proposing writes its own file and leaves the person's list alone")
    check(r["against_the_persons_list"]["also_proposed"] == 1, "the proposal is compared with what a person chose")


    lead_in = "A \u201csex offense\u201d means one of the following crimes under Indiana law (Indiana Code \u00a7 35-42-4):"

    def stand_in2(model, prompt, predict=0):
        if "PAGE:" in prompt:
            return {"sentences": [lead_in, "Rape", "Child molesting"]} if "Child molesting" in prompt else {"sentences": ["Sexual battery", "Rev. by Ind."]}
        return {"questions": {"1": "What kinds of bad behavior can I get an order for?"}}

    propose.ask = stand_in2
    p6 = copy_pack()
    r = propose.run(p6, model="stand-in", only={"po0102"}, quiet=True)
    texts = [x["text"] for x in r["quotations"]]
    items = [x for x in r["quotations"] if x.get("under")]
    check("Rape" in texts and "Child molesting" in texts and "Sexual battery" in texts and len(items) >= 12 and len(texts) == len(set(texts)),
          "the items of a list are kept with the sentence that introduces them, however short, on to the next page, each once", "kept: %s" % texts)
    why = {a["text"]: a["reason"] for a in r["set_aside"]}
    check(not r["entries"] and "casual or judging word (bad)" in why.get("What kinds of bad behavior can I get an order for?", ""),
          "the question \"What kinds of bad behavior can I get an order for?\" is not offered, and is listed with the reason", "set aside: %s" % why)

    # a colon announces what follows: the whole list comes off the page with its sentence, across a page break
    pk = common.load(os.path.join(PACK, "pack.json"))
    pp = common.saved_docs(PACK, pk)["po0102"]["pages"]
    lead_text = "A \u201csex offense\u201d means one of the following crimes under Indiana law (Indiana Code \u00a7 35-42-4):"
    at = [i for i, pg in enumerate(pp) if "Child molesting" in pg][0]
    got = [t.rstrip(";. ") for _, t in propose.list_after(pp, at, lead_text)]
    check(got[:3] == ["Rape", "Criminal deviate conduct (repealed)", "Child molesting"] and "Sexual battery" in got and "Sex offender Internet offense" in got,
          "the list under \"one of the following crimes\" is read off the page whole, on to the next page", "got: %s" % got)
    check(any(t.startswith("Vicarious sexual gratification") and t.endswith("a minor") for t in got), "an item that wraps on to a second line is joined up", "got: %s" % got)
    check(not any("OJA-PO" in t or "Rev. by" in t for t in got), "the next page's header lines are not taken as list items")
    check(propose.list_after(["Fill in the name of the county:\n\n\nThe court keeps a copy.\n"], 0, "Fill in the name of the county:") == [],
          "a colon with no list after it takes nothing")

    def stand_in3(model, prompt, predict=0):
        if "PAGE:" in prompt:
            return {"sentences": [lead_text]} if "Child molesting" in prompt else {"sentences": []}
        return {"questions": {"1": "Which crimes count as a sex offense?"}}

    propose.ask = stand_in3
    p7 = copy_pack()
    r = propose.run(p7, model="stand-in", only={"po0102"}, quiet=True)
    under = [x for x in r["quotations"] if x.get("under")]
    check(len(r["entries"]) == 1 and len(r["entries"][0]["quotations"]) == len(under) + 1 and len(under) >= 12 and all(x.get("read_from_the_page") for x in under),
          "when the model copies only the sentence ending in a colon, the kit still brings the whole list with it, as one guide entry", "items: %d" % len(under))

    # drafting with a hosted Claude model, with a stand-in for Anthropic's package (no network, no key)
    import types
    import draft
    sent = {}

    class _Block:
        type = "text"

        def __init__(self, text):
            self.text = text

    class _Resp:
        stop_reason = "end_turn"
        stop_details = None

        def __init__(self, text):
            self.content = [_Block(text)]

    class _Messages:
        def create(self, **kw):
            sent.update(kw)
            return _Resp('{"plain": "The court keeps a copy in its file."}')

    class _Client:
        def __init__(self, *a, **k):
            self.beta = types.SimpleNamespace(messages=_Messages())

    class _Err(Exception):
        pass

    fake = types.ModuleType("anthropic")
    fake.Anthropic = _Client
    for n in ("AuthenticationError", "NotFoundError", "RateLimitError", "APIStatusError", "APIConnectionError"):
        setattr(fake, n, type(n, (_Err,), {}))
    sys.modules["anthropic"] = fake
    got = draft.ask("claude-fable-5-2", "rewrite this", 0.3)
    check(got == "The court keeps a copy in its file." and sent["model"] == "claude-fable-5-2" and "temperature" not in sent and "thinking" not in sent
          and sent["fallbacks"] == "default" and sent["output_config"]["format"]["type"] == "json_schema" and "api_key" not in sent,
          "a model named claude-... is drafted through Anthropic's package: no temperature, no key in the request, the answer read as a sentence")
    sent.clear()
    draft.ask("claude-haiku-5-5", "rewrite this", 0.0)
    check("fallbacks" not in sent, "a Claude model with no server-side fallback is not sent one")
    del sys.modules["anthropic"]
    sys.modules["anthropic"] = None
    try:
        draft.ask("claude-fable-5-2", "x", 0)
        check(False, "", "drafting with Claude ran without the package")
    except SystemExit as e:
        check("pip install anthropic" in str(e), "without Anthropic's package the drafter stops and says how to install it")
    del sys.modules["anthropic"]

    # a web address the PDF breaks across two lines after a hyphen: the court's page and the sentence as the model gave it
    page = ("General\u2019s Address Confidentiality Program (ACP).  Call the ACP at: \n(317) 232-4747 or visit: https://www.in.gov/attorneygeneral/about-the-\n"
            "office/appeals/victim-services/address-confidentiality-program/ to get \ninformation on how to participate in that program.  \n")
    said = ("Call the ACP at: (317) 232-4747 or visit: https://www.in.gov/attorneygeneral/about-the-office/appeals/victim-services/address-confidentiality-program/ "
            "to get information on how to participate in that program.")
    check(common.on_page(said, page), "a sentence whose web address the PDF breaks after a hyphen is found on the page")
    check(not common.on_page(said.replace("232-4747", "232-4748"), page) and not common.on_page("Call the ACP today.", page),
          "closing up a line break does not let a changed sentence through")

    print("\n%d fault(s)" % len(faults))
    sys.exit(1 if faults else 0)


main()
