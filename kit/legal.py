"""Part 3, the legal review: is a simpler sentence legally sound, by the framework in legal.json?

    python -I kit/legal.py kit/packs/<name> [--model=qwen3.8:27b] [--drafts] [--no-model]

For every shown simpler sentence (or, with --drafts, every new draft) it answers the framework's three questions:

  1  Is offering it allowed?        a model on this computer checks it against the lines Indiana's guide draws
  2  Does it keep every legal element?  the same model compares ten elements of the two sentences, one by one
  3  Who has to approve it?         a script sorts the court's sentence by its legal weight

It writes out/legal.json and out/legal.html. It changes nothing in the pack and decides nothing: it is a second
opinion for the people who approve the wording, and it is not a legal opinion.

It stops without writing anything if a call fails or the model answers in a form that cannot be used.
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
import wording as kit  # noqa: E402

F = kit.load(os.path.join(HERE, "legal.json"))
HOST = "http://127.0.0.1:11434"
ELEMENTS = [e["id"] for e in F["questions"][1]["elements"]]
LINES = ["specific", "interprets", "directs", "supplies_words"]

LAW = re.compile(r"\bmeans\b|\bIndiana Code\b|\bI\.?C\.?\s*§?\s*\d|\bInd\. Code\b|\bas defined\b|\bunder Indiana law\b", re.I)
DUTY = re.compile(r"\b(must|shall|required|requires?|have to|has to|cannot|can not|may not|must not|prohibit\w*|only|unless)\b", re.I)
TIME = re.compile(r"\b(\d+|two|thirty)\s*\)?\s*(days?|years?|hours?|months?)\b|\bwithin\b|\bdeadline\b|\bexpire\w*\b", re.I)
CONSEQUENCE = re.compile(r"\b(denied|dismiss\w*|contempt|perjury|penalt\w+|crime|criminal|arrest\w*|prosecut\w+|will not be|cannot be entered|invalid)\b", re.I)


def tier(court, key="", plain_pack=None):
    """(tier id, why). The court's sentence is sorted by what it carries, so that weightier sentences get a higher approval."""
    if key and key in (plain_pack or {}).get("held", {}):
        return "law", "the pack already holds it as a definition set by law"
    if LAW.search(court):
        return "law", "it defines a term or cites the law"
    why = [n for n, p in (("a duty or a limit", DUTY), ("a time", TIME), ("a consequence", CONSEQUENCE)) if p.search(court)]
    if why:
        return "duty", "it carries " + ", ".join(why)
    return "process", "it describes how the process works"


def ask(model, court, plain):
    q1, q2 = F["questions"][0], F["questions"][1]
    prompt = ("Sentence A is quoted from an Indiana court document. Sentence B is a simpler restatement of A, shown to the public on a website beside A.\n"
              "You are checking B for a court. Be strict. Judge only what the two sentences say.\n\n"
              "PART 1. For each legal element, compare A and B. Answer \"same\" if B keeps it unchanged, \"changed\" if B alters it, "
              "\"missing\" if A has it and B drops it, \"added\" if B has it and A does not, \"none\" if neither sentence has it.\n"
              + "\n".join("- %s: %s" % (e["id"], e["says"]) for e in q2["elements"]) +
              "\n\nPART 2. Answer \"yes\" or \"no\" for each:\n"
              "- specific: B talks about one person's particular situation instead of the process for anyone.\n"
              "- interprets: B says what the law or the court's sentence means beyond what A itself says.\n"
              "- directs: B tells the reader what they should do, or what will happen in their case, when A does not.\n"
              "- supplies_words: B tells the reader what words to write on a form or say in court, when A does not.\n\n"
              "A: \"%s\"\nB: \"%s\"\n\n"
              "Answer with one JSON object: {\"elements\": {%s}, \"lines\": {%s}, \"note\": \"one sentence on the most serious difference, or none\"}"
              % (court, plain, ", ".join("\"%s\": \"...\"" % e for e in ELEMENTS), ", ".join("\"%s\": \"...\"" % x for x in LINES)))
    body = {"model": model, "prompt": prompt, "stream": False, "think": False, "format": "json",
            "options": {"num_ctx": 4096, "temperature": 0, "num_predict": 400}}
    req = urllib.request.Request(HOST + "/api/generate", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=600))
    text = r.get("response", "").strip()
    if not text:
        raise SystemExit("STOPPED, nothing saved: %s returned nothing after %s tokens" % (model, r.get("eval_count")))
    try:
        d = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
        el = {e: str(d["elements"].get(e, "")).strip().lower() for e in ELEMENTS}
        ln = {x: str(d["lines"].get(x, "")).strip().lower() for x in LINES}
    except Exception:  # noqa: BLE001
        raise SystemExit("STOPPED, nothing saved: %s did not answer as asked: %s" % (model, text[:200]))
    bad = [e for e, v in el.items() if v not in ("same", "changed", "missing", "added", "none")] + [x for x, v in ln.items() if v not in ("yes", "no")]
    if bad:
        raise SystemExit("STOPPED, nothing saved: %s gave an answer that is not one of the choices for: %s" % (model, ", ".join(bad)))
    return {"elements": el, "lines": ln, "note": str(d.get("note", "")).strip()}


def run(pack_dir, model="qwen3.8:27b", drafts=False, use_model=True, quiet=False):
    say = (lambda *a: None) if quiet else print
    pack = kit.load(os.path.join(pack_dir, "pack.json"))
    plain_pack = kit.load(os.path.join(pack_dir, "plain.json"), {})
    quotes = {q["key"]: q["text"] for q in kit.load(os.path.join(pack_dir, "out", "quotations.json"), [])}
    if drafts:
        d = kit.load(os.path.join(pack_dir, "drafts.json"), {"drafts": {}})
        pairs = [(k, x["court"], x["draft"], x.get("model", "")) for k, x in d["drafts"].items()]
    else:
        pairs = [(e["key"], quotes[e["key"]], e["plain"], "") for e in kit.load(os.path.join(pack_dir, "out", "plain.json"), []) if e["status"] == "shown"]
    rows, t0 = [], time.time()
    for n, (k, court, plain, writer) in enumerate(pairs):
        t, why = tier(court, k, plain_pack)
        row = {"key": k, "court": court, "plain": plain, "tier": t, "tier_why": why, "review": None}
        if use_model:
            row["review"] = ask(model, court, plain)
            row["independent"] = model != writer
        rows.append(row)
        if (n + 1) % 20 == 0:
            say("  %d of %d reviewed" % (n + 1, len(pairs)), flush=True)
    result = {"model": model if use_model else None, "reviewed_on": time.strftime("%Y-%m-%d"), "of": "drafts" if drafts else "shown", "rows": rows}
    name = "legal-drafts" if drafts else "legal"
    kit.save(os.path.join(pack_dir, "out", name + ".json"), result)
    import legal_page
    with io.open(os.path.join(pack_dir, "out", name + ".html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(legal_page.page(pack, result))
    s = summary(rows)
    say("%d sentences: %d defined or set by law, %d carrying a duty, a time or a consequence, %d about the process"
        % (len(rows), s["tier"]["law"], s["tier"]["duty"], s["tier"]["process"]))
    if use_model:
        say("%s, %.1f seconds a sentence: %d keep every legal element, %d have an element changed, missing or added; %d cross a line of the guide"
            % (model, (time.time() - t0) / max(1, len(rows)), s["clean"], s["element_flagged"], s["line_crossed"]))
        for e, c in sorted(s["by_element"].items(), key=lambda kv: -kv[1]):
            say("  %-12s %d" % (e, c))
    return result


def flags(row):
    """(elements not kept, lines crossed) for one reviewed row."""
    r = row.get("review") or {"elements": {}, "lines": {}}
    return [e for e, v in r["elements"].items() if v in ("changed", "missing", "added")], [x for x, v in r["lines"].items() if v == "yes"]


def summary(rows):
    by, clean, el, li = {}, 0, 0, 0
    for row in rows:
        e, x = flags(row)
        for k in e:
            by[k] = by.get(k, 0) + 1
        for k in x:
            by["line: " + k] = by.get("line: " + k, 0) + 1
        el += bool(e)
        li += bool(x)
        clean += bool(row.get("review")) and not e and not x
    return {"tier": {t: sum(1 for r in rows if r["tier"] == t) for t in ("law", "duty", "process")},
            "clean": clean, "element_flagged": el, "line_crossed": li, "by_element": by}


if __name__ == "__main__":
    args, opt = kit.options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    run(os.path.abspath(args[0]), model=opt.get("--model", "qwen3.8:27b"), drafts="--drafts" in opt, use_model="--no-model" not in opt)
