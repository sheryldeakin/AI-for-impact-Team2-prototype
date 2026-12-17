"""Run the kit step by step and measure it: is each part right, and does it give the same result twice?

    python -I kit/trials/evaluate.py kit/packs/<name> [--model=qwen3.8:27b] [--only=repeat,safeguards,live,planted,reader,propose]

Each step works on a copy of the pack, so the pack itself is not changed. The result of each step is written to
kit/trials/evaluation.json as soon as the step ends, with the date, so a step that is skipped keeps its last result.

  repeat      all three parts, run twice from the saved files: are the output files identical?
  safeguards  the kit's own tests, where each safeguard is broken on purpose: how many checks, how many pass?
  live        the court's site read fresh today: the same documents as saved? every quotation still word for word?
  planted     16 sentences with a meaning change planted by hand: does the reader catch each one, by its verdict
              and by its legal elements? does it raise a false alarm on the 16 approved originals?
  reader      the reader, twice, on the same 30 sentences: how often is the answer the same?
  propose     the proposing step again: how much of what it proposes is the same as last time?
  wording     one sentence added to the reader's question: does the reader still catch a dropped duty?

A step that calls a model stops without recording a result if a call fails.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
ROOT = os.path.dirname(KIT)
sys.path.insert(0, KIT)
import common  # noqa: E402
import kit  # noqa: E402
import propose  # noqa: E402
import reader  # noqa: E402
import sources  # noqa: E402

OUT = os.path.join(HERE, "evaluation.json")
TESTS = ["test_kit.py", "test_kit_find.py", "test_kit_parts.py", "test_kit_criteria.py", "test_kit_legal.py", "kit_page.py"]
BAD = ("changed", "missing", "added")


def copy_pack(pack, skip=("previous",)):
    d = os.path.join(tempfile.mkdtemp(), "pack")
    shutil.copytree(pack, d, ignore=shutil.ignore_patterns(*skip))
    return d


def record(name, data):
    all_ = common.load(OUT, {})
    all_[name] = dict(data, run_on=time.strftime("%Y-%m-%d %H:%M"))
    common.save(OUT, all_)
    print("  recorded: %s" % name, flush=True)


def files(pack, names):
    return {n: io.open(os.path.join(pack, n), encoding="utf-8").read() for n in names if os.path.exists(os.path.join(pack, n))}


def step_repeat(pack, model):
    names = ["out/quotations.json", "out/guide.json", "out/plain.json", "sources.json", "out/resources.json", "out/review.html", "out/sources.html", "out/questions.html"]
    a, b = copy_pack(pack, ("previous", "out")), copy_pack(pack, ("previous", "out"))
    fa, _ = kit.run(a, offline=True, quiet=True, find=True)
    fb, _ = kit.run(b, offline=True, quiet=True, find=True)
    A, B = files(a, names), files(b, names)
    differ = [n for n in names if A.get(n) != B.get(n)]
    record("repeat", {"files_compared": len(names), "files_identical": len(names) - len(differ), "differ": differ,
                      "figures": {k: fa[k] for k in ("quotations", "matched", "shown", "held", "court_words_only", "dropped")},
                      "figures_identical": all(fa[k] == fb[k] for k in fa if k != "ok")})


def step_safeguards(pack, model):
    rows = []
    for t in TESTS:
        r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tests", t)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
        ok = len(re.findall(r"(?m)^ok\b", r.stdout))
        bad = len(re.findall(r"(?m)^FAIL\b", r.stdout))
        if not ok and not bad:   # a page test prints its own lines
            ok, bad = (1, 0) if r.returncode == 0 else (0, 1)
        rows.append({"test": t, "checks": ok + bad, "passed": ok, "exit": r.returncode})
    record("safeguards", {"tests": rows, "checks": sum(r["checks"] for r in rows), "passed": sum(r["passed"] for r in rows),
                          "all_pass": all(r["exit"] == 0 for r in rows)})


def step_live(pack, model):
    saved = common.load(os.path.join(pack, "sources.json"), {"documents": []})
    lock = common.load(os.path.join(pack, "sources.lock.json"), {})
    c = copy_pack(pack, ("previous", "out"))
    t0 = time.time()
    src = sources.run(c, offline=False, quiet=True)
    now = common.load(os.path.join(c, "sources.json"))
    was = {d["id"]: d for d in saved["documents"]}
    new = {d["id"]: d for d in now["documents"]}
    changed = sorted(k for k in was if k in new and was[k].get("sha256") and new[k].get("sha256") and was[k]["sha256"] != new[k]["sha256"])
    new_lock = common.load(os.path.join(c, "sources.lock.json"), {})
    pack_changed = sorted(k for k in lock if lock[k].get("sha256") != new_lock.get(k, {}).get("sha256"))
    import questions
    q = questions.run(c, docs=src["docs"], quiet=True)
    record("live", {"saved_on": saved.get("found_on", ""), "documents_saved": len(was), "documents_today": len(new),
                    "gone": sorted(set(was) - set(new)), "new": sorted(set(new) - set(was)), "content_changed": changed,
                    "roles_same": sum(1 for k in was if k in new and was[k]["role"] == new[k]["role"] and was[k]["included"] == new[k]["included"]),
                    "pack_documents": len(lock), "pack_documents_changed": pack_changed, "refused": [list(x) for x in src["refused"]],
                    "quotations": len(q["quotes"]), "quotations_matched": sum(1 for x in q["quotes"] if x["matched"]), "seconds": round(time.time() - t0)})


def marked(r):
    return sorted(e for e, v in r["meaning"]["elements"].items() if v in BAD)


def step_planted(pack, model):
    planted = json.load(io.open(os.path.join(HERE, "planted.json"), encoding="utf-8"))["pairs"]
    quotes = {q["key"]: q["text"] for q in common.load(os.path.join(pack, "out", "quotations.json"))}
    plain = {e["key"]: e for e in common.load(os.path.join(pack, "out", "plain.json"))}
    rows, t0 = [], time.time()
    for p in planted:
        court, good = quotes[p["key"]], plain[p["key"]]["plain"]
        try:
            a, b = reader.read(model, court, good), reader.read(model, court, p["planted"])
        except reader.BadAnswer as e:
            raise SystemExit("STOPPED, not recorded: %s" % e)
        rows.append({"key": p["key"], "kind": p["kind"], "easy": p["easy"], "court": court, "approved": good, "planted": p["planted"],
                     "approved_verdict": a["meaning"]["verdict"], "approved_elements": marked(a), "approved_line": a["information"]["line"],
                     "planted_verdict": b["meaning"]["verdict"], "planted_elements": marked(b), "planted_line": b["information"]["line"]})
    n = len(rows)
    by_v = [r for r in rows if r["planted_verdict"] == "different"]
    by_e = [r for r in rows if r["planted_elements"]]
    either = [r for r in rows if r["planted_verdict"] == "different" or r["planted_elements"]]
    record("planted" if model.startswith("qwen") else "planted_second", {"model": model, "pairs": n, "caught_by_verdict": len(by_v), "caught_by_elements": len(by_e), "caught_by_either": len(either),
                       "missed": [r["key"] for r in rows if r not in either],
                       "false_alarm_verdict": sum(1 for r in rows if r["approved_verdict"] == "different"),
                       "false_alarm_elements": sum(1 for r in rows if r["approved_elements"]),
                       "easy": sum(1 for r in rows if r["easy"]), "easy_caught": sum(1 for r in either if r["easy"]),
                       "subtle": sum(1 for r in rows if not r["easy"]), "subtle_caught": sum(1 for r in either if not r["easy"]),
                       "seconds_a_pair": round((time.time() - t0) / (2 * n), 1), "rows": rows})


def step_reader(pack, model):
    quotes = {q["key"]: q["text"] for q in common.load(os.path.join(pack, "out", "quotations.json"))}
    shown = [e for e in common.load(os.path.join(pack, "out", "plain.json")) if e["status"] == "shown"]
    sample = shown[::max(1, len(shown) // 30)][:30]
    rows = []
    for e in sample:
        try:
            a, b = reader.read(model, quotes[e["key"]], e["plain"]), reader.read(model, quotes[e["key"]], e["plain"])
        except reader.BadAnswer as x:
            raise SystemExit("STOPPED, not recorded: %s" % x)
        rows.append({"key": e["key"], "verdicts": [a["meaning"]["verdict"], b["meaning"]["verdict"]], "elements": [marked(a), marked(b)],
                     "lines": [a["information"]["line"], b["information"]["line"]]})
    n = len(rows)
    record("reader", {"model": model, "sentences": n, "same_verdict": sum(1 for r in rows if r["verdicts"][0] == r["verdicts"][1]),
                      "same_elements": sum(1 for r in rows if r["elements"][0] == r["elements"][1]),
                      "same_line": sum(1 for r in rows if r["lines"][0] == r["lines"][1]),
                      "same_marked_or_not": sum(1 for r in rows if bool(r["elements"][0]) == bool(r["elements"][1])), "rows": rows})


def step_propose(pack, model):
    before = common.load(os.path.join(pack, "proposed.json"))
    if not before:
        raise SystemExit("STOPPED, not recorded: the pack has no proposed.json to compare with")
    c = copy_pack(pack, ("previous",))
    now = propose.run(c, model=model, quiet=True)
    A = {common.canon(q["text"]) for q in before["quotations"]}
    B = {common.canon(q["text"]) for q in now["quotations"]}
    QA = {common.canon(e["question"]) for e in before["entries"]}
    QB = {common.canon(e["question"]) for e in now["entries"]}
    record("propose", {"model": model, "first_run": len(A), "second_run": len(B), "in_both": len(A & B), "only_first": len(A - B), "only_second": len(B - A),
                       "overlap": round(len(A & B) / max(1, len(A | B)), 3),
                       "questions_first": len(QA), "questions_second": len(QB), "questions_identical": len(QA & QB),
                       "hand_chosen": now["against_the_persons_list"]["chosen_by_a_person"], "hand_found_first": before["against_the_persons_list"]["also_proposed"],
                       "hand_found_second": now["against_the_persons_list"]["also_proposed"], "set_aside_second": len(now["set_aside"]),
                       "not_word_for_word_second": sum(1 for a in now["set_aside"] if "word for word" in a["reason"]), "seconds": now["seconds"]})


def step_wording(pack, model):
    """How much one sentence in the reader's question changes its answer. The sentence was once in the question:
    'Saying "you" where A says "the Petitioner" is "same".' It is tried here on a pair where the simpler sentence
    drops the clerk, three times with the sentence and three times without."""
    court = "The Clerk has to create a new and different court case for each Respondent--there can be only one Respondent per case."
    plain = "Each respondent needs a separate court case. A case can have only one respondent."
    line = 'Saying "you" where A says "the Petitioner" is "same".\n'
    base = reader.ASK_ELEMENTS
    out = {}
    try:
        for label, q in (("without_the_sentence", base), ("with_the_sentence", base.replace("%s", line + "%s"))):
            reader.ASK_ELEMENTS = q
            runs = []
            for _ in range(3):
                el = reader.ask_elements(model, court, plain)
                runs.append(sorted(e for e, v in el.items() if str(v).lower() in BAD))
            out[label] = runs
    finally:
        reader.ASK_ELEMENTS = base
    record("wording", {"model": model, "court": court, "plain": plain, "sentence": line.strip(), "tries": 3,
                       "marked_without": sum(1 for r in out["without_the_sentence"] if r), "marked_with": sum(1 for r in out["with_the_sentence"] if r), "runs": out})


STEPS = {"wording": step_wording, "repeat": step_repeat, "safeguards": step_safeguards, "live": step_live, "planted": step_planted, "reader": step_reader, "propose": step_propose}

if __name__ == "__main__":
    args, opt = common.options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    pack = os.path.abspath(args[0])
    only = str(opt["--only"]).split(",") if "--only" in opt else [s for s in STEPS if s != "wording"] + ["wording"]
    for name in only:
        print("-- %s" % name, flush=True)
        STEPS[name](pack, opt.get("--model", "qwen3.8:27b"))
