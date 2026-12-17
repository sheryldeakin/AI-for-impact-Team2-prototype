"""Compare drafters on the same sentences: which model can write the simpler wording without losing meaning?

    python -I kit/trials/compare_drafters.py export <pack>             write the task every drafter gets (task.json, instructions.txt)
    python -I kit/trials/compare_drafters.py check <pack> <drafts>      what each draft in a {key: sentence} file still misses (scripted checks only)
    python -I kit/trials/compare_drafters.py take <pack> <name> <drafts> <model>   save a drafter's sentences as drafts-<name>.json, judged by the scripted checks
    python -I kit/trials/compare_drafters.py read <pack> --model=qwen3.8:27b       the strict legal-element reader on every drafter's sentences
    python -I kit/trials/compare_drafters.py blind <pack>               a judge from another company reads every draft unlabeled, in shuffled order
    python -I kit/trials/compare_drafters.py table <pack>               print the comparison, and save it into evaluation.json

Every drafter gets the same sentences, the same criteria and the same information. The task is the set of
sentences in the pack's drafts.json (the ones that miss a scripted criterion). Results are kept per drafter in the
pack as drafts-<name>.json and never replace a sentence in use.
"""
import io
import json
import os
import random
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
sys.path.insert(0, KIT)
import criteria  # noqa: E402
import draft  # noqa: E402
import reader  # noqa: E402
import wording as kit  # noqa: E402

BAD = ("changed", "missing", "added")
WORK = os.path.join(HERE, "drafters")


def task(pack_dir):
    """[{key, court, checked, problems, keep}] for the sentences every drafter rewrites."""
    pack = kit.load(os.path.join(pack_dir, "pack.json"))
    terms = criteria.Terms(pack_dir, pack)
    base = kit.load(os.path.join(pack_dir, "drafts.json"))["drafts"]
    out = []
    for k, x in base.items():
        against, _ = draft.judge(x["court"], x["today"], terms, pack)
        out.append({"key": k, "court": x["court"], "checked": x["today"], "problems": [m["note"] for m in against],
                    "keep": terms.found(x["court"]) + [n for n in terms.names if n in x["court"]]})
    return pack, terms, out


def sets(pack_dir):
    """{name: drafts file content} for every drafter saved in the pack."""
    out = {}
    for f in sorted(os.listdir(pack_dir)):
        m = re.match(r"^drafts-(.+)\.json$", f)
        if m:
            out[m.group(1)] = kit.load(os.path.join(pack_dir, f))
    return out


def cmd_export(pack_dir):
    pack, terms, items = task(pack_dir)
    os.makedirs(WORK, exist_ok=True)
    kit.save(os.path.join(WORK, "task.json"), items)
    with io.open(os.path.join(WORK, "instructions.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(draft.instructions(criteria.CRITERIA, pack) + "\n\nFor each sentence you are given: the court's sentence; a simpler version that has already been checked against it and says the same thing; "
                 "the problems that checked version still has; and words to keep exactly as written.\nEdit the checked version. Fix only the listed problems. Keep every other word, every detail and every condition as it is.\n")
    print("wrote %d sentences to %s" % (len(items), os.path.join(WORK, "task.json")))


def cmd_check(pack_dir, path):
    pack, terms, items = task(pack_dir)
    got = kit.load(path)
    by = {i["key"]: i for i in items}
    n_ok = 0
    for k, i in by.items():
        if k not in got:
            print("%s: MISSING" % k)
            continue
        against, r = draft.judge(i["court"], got[k], terms, pack)
        n_ok += not against
        if against:
            print("%s (grade %.1f): %s" % (k, r["grade"], "; ".join(m["note"] for m in against)))
    print("%d of %d meet every scripted check" % (n_ok, len(by)))


def cmd_take(pack_dir, name, path, model):
    pack, terms, items = task(pack_dir)
    got = kit.load(path)
    out = {}
    for i in items:
        text = re.sub(r"\s+", " ", str(got.get(i["key"], ""))).strip()
        if not text:
            raise SystemExit("STOPPED: no sentence for %s in %s" % (i["key"], path))
        against, r = draft.judge(i["court"], text, terms, pack)
        b_against, b = draft.judge(i["court"], i["checked"], terms, pack)
        out[i["key"]] = {"court": i["court"], "today": i["checked"], "draft": text, "model": model, "tries": [],
                         "today_grade": b["grade"], "draft_grade": r["grade"], "court_grade": r["grade_court"],
                         "today_against": [m["note"] for m in b_against], "draft_against": [m["note"] for m in against],
                         "draft_signals": [m["note"] for m in r["marks"] if m["level"] == "signal"], "meets": not against,
                         "better_than_today": draft.score(against, r) < draft.score(b_against, b), "checked_for": kit.fingerprint(i["court"], text), "read_by": [], "reviewed": None}
    kit.save(os.path.join(pack_dir, "drafts-%s.json" % name), {"model": model, "drafted_on": time.strftime("%Y-%m-%d"), "drafts": out})
    print("saved %d sentences by %s as drafts-%s.json; %d meet every scripted check" % (len(out), model, name, sum(1 for x in out.values() if x["meets"])))


def cmd_read(pack_dir, model):
    """The strict legal-element question, by one reader, on every drafter's sentences. The same reader for all, so
    the counts compare; it is the writer's own model for a drafter of that name, which is said in the table."""
    for name, d in sets(pack_dir).items():
        n = 0
        for k, x in d["drafts"].items():
            if any(r.get("model") == model for r in x.get("elements_read", [])):
                continue
            try:
                el = reader.ask_elements(model, x["court"], x["draft"])
            except reader.BadAnswer as e:
                raise SystemExit("STOPPED, nothing saved for %s: %s" % (name, e))
            x.setdefault("elements_read", []).append({"model": model, "marked": sorted(e for e, v in el.items() if str(v).lower() in BAD)})
            n += 1
        kit.save(os.path.join(pack_dir, "drafts-%s.json" % name), d)
        print("%s: %d read by %s; %d with a legal element marked" % (name, n, model, sum(1 for x in d["drafts"].values() if any(r["marked"] for r in x.get("elements_read", []) if r["model"] == model))), flush=True)


def cmd_blind(pack_dir):
    """A judge from another company (Gemini, through the agy command) reads each draft beside the court's sentence,
    with no drafter named and the order shuffled per sentence. Court text is public; nothing else is sent."""
    S = sets(pack_dir)
    names = sorted(S)
    keys = [k for k in S[names[0]]["drafts"] if all(k in S[n]["drafts"] for n in names)]
    rnd = random.Random(20261217)
    agy = os.path.join(os.environ.get("LOCALAPPDATA", ""), "agy", "bin", "agy.exe")
    saved_path = os.path.join(WORK, "blind.json")
    saved = kit.load(saved_path, {})
    for start in range(0, len(keys), 8):
        batch = [k for k in keys[start:start + 8] if k not in saved]
        if not batch:
            continue
        order, lines = {}, []
        for k in batch:
            o = names[:]
            rnd.shuffle(o)
            order[k] = o
            lines.append("SENTENCE %s\nCOURT: %s\n%s" % (k, S[names[0]]["drafts"][k]["court"], "\n".join("%s: %s" % ("ABCDEFG"[i], S[n]["drafts"][k]["draft"]) for i, n in enumerate(o))))
        prompt = ("You are checking simpler restatements of sentences from an Indiana court's protection order instructions. For each SENTENCE there is the COURT's sentence and "
                  "several restatements labeled with letters. For each restatement decide whether a member of the public who read only the restatement would understand the same thing as from the court's sentence: "
                  "who must act, how strong the duty is, every condition, exception, deadline, number and consequence, and whether it is a recommendation or a requirement. "
                  "Answer \"same\" if nothing a reader would act on has changed, \"changed\" if it has. Be strict. Do not judge style or reading level.\n\n"
                  + "\n\n".join(lines) +
                  "\n\nAnswer with one JSON object and nothing else, in the form {\"SENTENCE_KEY\": {\"A\": \"same\", \"B\": \"changed\"}} with every sentence key and every letter.")
        r = subprocess.run([agy, "-p", prompt, "--print-timeout", "240s"], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=400)
        m = re.search(r"\{.*\}", r.stdout, re.S)
        if not m:
            raise SystemExit("STOPPED: the judge gave no usable answer for a batch: %s" % r.stdout[:200])
        ans = json.loads(m.group(0))
        for k in batch:
            if k not in ans:
                raise SystemExit("STOPPED: the judge left out %s" % k)
            saved[k] = {order[k][i]: str(ans[k].get("ABCDEFG"[i], "")).lower() for i in range(len(names))}
            if any(v not in ("same", "changed") for v in saved[k].values()):
                raise SystemExit("STOPPED: the judge gave an answer that is not same or changed for %s: %s" % (k, saved[k]))
        kit.save(saved_path, saved)
        print("  judged %d of %d" % (len(saved), len(keys)), flush=True)
    print("blind judge done: %d sentences, drafters %s" % (len(saved), ", ".join(names)))


def cmd_table(pack_dir, reader_model="qwen3.8:27b"):
    pack = kit.load(os.path.join(pack_dir, "pack.json"))
    S = sets(pack_dir)
    blind = kit.load(os.path.join(WORK, "blind.json"), {})
    goal, limit = pack.get("reading_grade_goal", 6), pack.get("reading_grade_limit", 9)
    terms = criteria.Terms(pack_dir, pack)
    rows = []
    for name, d in S.items():
        v = d["drafts"]
        n = len(v)
        for x in v.values():   # the same scripted checks for every drafter, counted here and not taken from the run
            x["_meets"] = not draft.judge(x["court"], x["draft"], terms, pack)[0]
        el = [x for x in v.values() if any(r["marked"] for r in x.get("elements_read", []) if r["model"] == reader_model)]
        read = sum(1 for x in v.values() if any(r["model"] == reader_model for r in x.get("elements_read", [])))
        judged = [k for k in v if name in blind.get(k, {})]
        rows.append({"drafter": name, "model": d["model"], "sentences": n,
                     "average_grade_before": round(sum(x["today_grade"] for x in v.values()) / n, 1), "average_grade": round(sum(x["draft_grade"] for x in v.values()) / n, 1),
                     "near_target": sum(1 for x in v.values() if 4.5 <= x["draft_grade"] <= 7.5), "under_4_5": sum(1 for x in v.values() if x["draft_grade"] < 4.5),
                     "over_limit": sum(1 for x in v.values() if x["draft_grade"] > limit), "meets_scripted": sum(1 for x in v.values() if x["_meets"]), "with": d.get("with", []),
                     "elements_read": read, "elements_marked": len(el), "reader": reader_model, "reader_is_writer": reader_model == d["model"],
                     "elements_by": {m: sum(1 for x in v.values() if any(r["marked"] for r in x.get("elements_read", []) if r["model"] == m))
                                     for m in sorted({r["model"] for x in v.values() for r in x.get("elements_read", [])})},
                     "blind_judged": len(judged), "blind_changed": sum(1 for k in judged if blind[k][name] == "changed")})
    kit.save(os.path.join(HERE, "drafters.json"), {"run_on": time.strftime("%Y-%m-%d %H:%M"), "goal": goal, "limit": limit, "judge": "Gemini, Google's model" if blind else None, "rows": rows})
    print("%-12s %-22s %5s %6s %5s %6s %7s %9s %9s" % ("drafter", "model", "grade", "near 6", "<4.5", "over 9", "scripted", "elements", "blind"))
    for r in rows:
        print("%-12s %-22s %5.1f %6d %5d %6d %7d %9s %9s" % (r["drafter"], r["model"][:22], r["average_grade"], r["near_target"], r["under_4_5"], r["over_limit"], r["meets_scripted"],
                                                              "%d/%d" % (r["elements_marked"], r["elements_read"]), "%d/%d" % (r["blind_changed"], r["blind_judged"])))


if __name__ == "__main__":
    args, opt = kit.options(sys.argv[1:])
    sys.stdout.reconfigure(encoding="utf-8")
    if len(args) < 2:
        sys.exit(__doc__)
    cmd, pack_dir = args[0], os.path.abspath(args[1])
    if cmd == "export":
        cmd_export(pack_dir)
    elif cmd == "check":
        cmd_check(pack_dir, args[2])
    elif cmd == "take":
        cmd_take(pack_dir, args[2], args[3], args[4])
    elif cmd == "read":
        cmd_read(pack_dir, opt.get("--model", "qwen3.8:27b"))
    elif cmd == "blind":
        cmd_blind(pack_dir)
    elif cmd == "table":
        cmd_table(pack_dir, opt.get("--model", "qwen3.8:27b"))
    else:
        sys.exit(__doc__)
