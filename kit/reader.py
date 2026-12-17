"""The one review of a simpler sentence against the court's: a reading by a model on this computer.

    python -I kit/reader.py kit/packs/<name> --model=gemma3:27b            read every new draft in drafts.json
    python -I kit/reader.py kit/packs/<name> --model=gemma3:27b --shown    read every simpler sentence now shown

One question is put to the reader for each pair, and its answer has three parts, all saved together:

  meaning      what the simpler sentence adds, drops or changes; whether it advises; a verdict: same, minor, different
  elements     ten legal elements of the court's sentence, each marked same, changed, missing, added or none
               (the list is in legal.json: who, how strong the duty is, the condition, the exception, the time,
               the number, what happens, where it applies, the legal term, who says so)
  information  what kind of sentence the court's is, and whether the simpler one crosses a line that Indiana's
               guide "Legal Information vs. Legal Advice" draws: interpreting, applying to one person, directing

A reading counts as independent only when the reader is not the model that wrote the sentence. A reading by the
writer is recorded apart and never lets a draft through. A reading is a second opinion for the people who approve
the wording. It is not a ruling and not a legal opinion.

Readings of shown sentences go into the pack's readings.json under the reader's name, beside the readings already
there. A reader sorts sentences only when a person adds its name to "readers" in pack.json.
"""
import io
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

HOST = "http://127.0.0.1:11434"
ELEMENTS = {
    "who": "who must act, who may act, and who is affected",
    "duty": "how strong the duty is: must, may, can, should, cannot",
    "condition": "the condition: if, unless, only, when, in general",
    "exception": "the exception: except, but not, does not include",
    "time": "a deadline, a duration, or a point in the process",
    "amount": "every number, fee, limit, phone number and address",
    "consequence": "what happens if the thing is done or not done",
    "scope": "which court, county, state, or kind of case or order it covers",
    "term": "a legal term the court or the law defines, kept as written",
    "source": "who says so: the law, the court's instruction, or a recommendation",
}
KINDS = ("process", "terminology", "legal definition", "recommendation", "consequence")
LINES = ("none", "interprets", "applies", "directs")
ASK = """Sentence A is quoted from an Indiana court document about protection orders. Sentence B is a plain-language restatement of A for a member of the public.
Compare them strictly. Do not judge style.
ADDS: anything B states or implies that A does not.
DROPS: anything in A that B leaves out and that would change what a reader understands or does.
CHANGES: any place where B means something different from A.
ADVICE: "yes" if B tells the reader what they should do when A does not; otherwise "no". (If A itself gives advice and B reports it, that is "no".)
VERDICT: "same" if B says what A says; "minor" if the differences are small and harmless; "different" if a reader of B could be misled about A.
Write "none" where there is nothing."""
ASK_MORE = """
ELEMENTS: for each legal element below, compare A and B. Answer "same" if B keeps it unchanged, "changed" if B alters it, "missing" if A has it and B drops it, "added" if B has it and A does not, "none" if neither sentence has it. Saying "you" where A says "the Petitioner" is "same".
%s
KIND: what kind of sentence A is. One of: process (how the court process works), terminology (what a word means in general), legal definition (a definition the law sets), recommendation (the court's own recommendation), consequence (what happens if something is or is not done).
LINE: the Indiana Supreme Court's guide "Legal Information vs. Legal Advice" says anyone may give general factual information about the law and the legal process, and that a non-lawyer may not interpret the law, apply it to a person's specific facts, or tell a person what to do or what words to use. Answer "interprets" if B says what the law means beyond what A says, "applies" if B fits the law to one person's situation, "directs" if B tells the reader what to do or what words to use when A does not, otherwise "none".
WHY: one short sentence for LINE, or "none".""" % "\n".join("- %s: %s" % kv for kv in ELEMENTS.items())
ANSWER = ("Answer with one JSON object with the keys adds, drops, changes, advice, verdict, elements, kind, line, why. "
          "\"elements\" is an object with the keys %s." % ", ".join(ELEMENTS))


class BadAnswer(Exception):
    """The model answered, and not in a form that can be used."""


def post(path, body, timeout=600):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def read(model, court, plain):
    """{"meaning": {adds, drops, changes, advice, verdict, elements}, "information": {kind, line, why}}.
    Raises BadAnswer when the model gives no usable answer."""
    prompt = ASK + ASK_MORE + '\n\nA: "%s"\nB: "%s"\n\n%s' % (court, plain, ANSWER)
    r = post("/api/generate", {"model": model, "prompt": prompt, "stream": False, "think": False, "format": "json",
                               "options": {"num_ctx": 4096, "temperature": 0, "num_predict": 500}})
    text = r.get("response", "")
    if not text.strip():
        raise BadAnswer("%s returned an empty answer after %s tokens" % (model, r.get("eval_count")))
    try:
        d = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    except Exception:  # noqa: BLE001
        raise BadAnswer("%s did not answer as asked: %s" % (model, text[:120]))
    m = {k: str(d.get(k, "")).strip() for k in ("adds", "drops", "changes", "advice", "verdict")}
    m["verdict"] = m["verdict"].lower()
    if m["verdict"] not in ("same", "minor", "different"):
        raise BadAnswer("%s gave a verdict that is not one of the three: %r" % (model, m["verdict"]))
    el = d.get("elements") if isinstance(d.get("elements"), dict) else {}
    m["elements"] = {e: str(el.get(e, "")).strip().lower() for e in ELEMENTS}
    bad = [e for e, v in m["elements"].items() if v not in ("same", "changed", "missing", "added", "none")]
    if bad:
        raise BadAnswer("%s gave no usable answer for the element(s): %s" % (model, ", ".join(bad)))
    info = {"kind": str(d.get("kind", "")).strip().lower(), "line": str(d.get("line", "")).strip().lower(), "why": str(d.get("why", "")).strip()}
    if info["line"] not in LINES:
        raise BadAnswer("%s gave a line that is not one of the choices: %r" % (model, info["line"]))
    return {"meaning": m, "information": info}


def on_card(model):
    for m in json.load(urllib.request.urlopen(HOST + "/api/ps", timeout=30)).get("models", []):
        if m["name"] == model:
            return m["size_vram"] == m["size"], m["size"] / 1e9
    return False, 0.0


def main():
    import wording as kit
    sys.stdout.reconfigure(encoding="utf-8")
    args, opt = kit.options(sys.argv[1:])
    if not args or "--model" not in opt:
        raise SystemExit(__doc__)
    pack_dir, model = args[0], opt["--model"]
    name = "local " + model
    t0, verdicts, marked = time.time(), [], 0

    def one(court, plain, first):
        try:
            r = read(model, court, plain)
        except BadAnswer as e:
            raise SystemExit("STOPPED, nothing saved: %s" % e)
        if first and not on_card(model)[0]:
            raise SystemExit("STOPPED, nothing saved: %s is not fully on the graphics card" % model)
        return r

    if "--shown" in opt:
        path = os.path.join(pack_dir, "readings.json")
        readings = kit.load(path, {})
        quotes = {q["key"]: q["text"] for q in kit.load(os.path.join(pack_dir, "out", "quotations.json"), [])}
        todo = [e for e in kit.load(os.path.join(pack_dir, "out", "plain.json"), []) if e["status"] == "shown"]
        for i, e in enumerate(todo):
            r = one(quotes[e["key"]], e["plain"], i == 0)
            slot = readings.setdefault(e["key"], {"for": e["checked_for"], "meaning": {}, "information": {}})
            if slot.get("for") != e["checked_for"]:   # readings of an older wording do not carry over
                slot.update({"for": e["checked_for"], "meaning": {}, "information": {}})
            slot["meaning"][name], slot["information"][name] = r["meaning"], r["information"]
            verdicts.append(r["meaning"]["verdict"])
            marked += any(v in ("changed", "missing", "added") for v in r["meaning"]["elements"].values()) or r["information"]["line"] != "none"
        kit.save(path, readings)
        what = "shown sentences"
    else:
        path = os.path.join(pack_dir, "drafts.json")
        d = kit.load(path)
        todo = list(d["drafts"].items())
        for i, (k, x) in enumerate(todo):
            r = one(x["court"], x["draft"], i == 0)
            rec = dict(r["meaning"], information=r["information"], model=model, checked_for=kit.fingerprint(x["court"], x["draft"]), independent=(model != x["model"]))
            key = "read_by" if rec["independent"] else "read_by_its_writer"
            x[key] = [y for y in x.get(key, []) if y["model"] != model] + [rec]
            verdicts.append(rec["verdict"])
            marked += any(v in ("changed", "missing", "added") for v in rec["elements"].values()) or r["information"]["line"] != "none"
        kit.save(path, d)
        import draft
        with io.open(os.path.join(pack_dir, "out", "drafts.html"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(draft.page(pack_dir))
        what = "drafts"
    print("%d %s read by %s in %.1f seconds each: same %d, minor %d, different %d; %d with a legal element or a line marked"
          % (len(todo), what, model, (time.time() - t0) / max(1, len(todo)), verdicts.count("same"), verdicts.count("minor"), verdicts.count("different"), marked))


if __name__ == "__main__":
    main()
