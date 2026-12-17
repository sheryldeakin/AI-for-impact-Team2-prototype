"""Part 2 of the court text kit: the questions and the court's answers.

    python -I kit/questions.py kit/packs/<name>            check every quotation and guide entry in the pack
    python -I kit/questions.py kit/packs/<name> --propose  also have a model on this computer propose sentences
                                                           worth quoting and questions they answer (see propose.py)

It needs the text of the court's documents in the pack's text/ folder (written by part 1, or put there by hand)
and two lists: quotations.json (key, document, text) and questions.json (question, lead-in, the keys it shows).

It rewrites nothing. A quotation is the court's own sentence and must be in its document word for word; one that
is not is dropped. A guide entry holds a question, a fixed lead-in and the keys of the court's sentences that
answer it, never an answer in anyone else's words. An entry that names a missing quotation is left out.

What it writes:
  out/quotations.json   each court sentence, its document, its page, and whether it was found word for word
  out/guide.json        the questions an interactive guide may answer, and the ones it must decline
  out/questions.html    a page of both, for a person to check

Exit 1 when a quotation is not in its document or a guide entry is left out.
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import canon, load, on_page, options, save, saved_docs  # noqa: E402


def step_match(quotes, docs):
    """Add matched and found_page to each quotation."""
    whole = {k: canon(" ".join(d["pages"])) for k, d in docs.items()}
    each = {k: [canon(p) for p in d["pages"]] for k, d in docs.items()}
    for q in quotes:
        d = q["document"]
        text = canon(q["text"])
        q["matched"] = d in docs and (text in whole[d] or on_page(q["text"], "\n".join(docs[d]["pages"])))
        q["found_page"] = None
        if q["matched"] and docs[d]["kind"] == "pdf":
            pp = each[d]
            for i in range(len(pp)):
                if text in pp[i] or (i + 1 < len(pp) and text in pp[i] + " " + pp[i + 1] and text[:30] in pp[i]):
                    q["found_page"] = i + 1
                    break
    return quotes


def run(pack_dir, docs=None, quiet=False):
    """{quotes, guide, bad_guide, refuse}. docs comes from part 1 when the parts run together; alone, the saved text is read."""
    say = (lambda *a: None) if quiet else print
    pack = load(os.path.join(pack_dir, "pack.json"))
    if not pack:
        sys.exit("no pack.json in " + pack_dir)
    if docs is None:
        docs = saved_docs(pack_dir, pack)
    quotes = load(os.path.join(pack_dir, "quotations.json"), [])
    questions = load(os.path.join(pack_dir, "questions.json"), {"entries": [], "refuse": []})
    review = load(os.path.join(pack_dir, "review.json"), {})
    step_match(quotes, docs)

    # the guide entries: a question, a lead-in and the quotations it shows; never an answer of the kit's own
    have = {q["key"]: q for q in quotes}
    guide, bad_guide = [], []
    for g in questions.get("entries", []):
        missing = [k for k in g["quotations"] if k not in have or not have[k]["matched"]]
        if missing:
            bad_guide.append((g["question"], missing))
            continue
        r = review.get("questions", {}).get(g["question"])
        guide.append({"question": g["question"], "lead": g["lead"], "quotations": g["quotations"], "belongs_to": g.get("belongs_to", ""),
                      "reviewed": {"by": r.get("by", ""), "on": r.get("on", "")} if r and r.get("decision") == "approve" else None})

    out = os.path.join(pack_dir, "out")
    save(os.path.join(out, "quotations.json"), [
        {"key": q["key"], "text": q["text"], "document": q["document"], "page": q["found_page"] if q["found_page"] else q.get("page"),
         "matched": q["matched"]} for q in quotes])
    save(os.path.join(out, "guide.json"), {"entries": guide, "refuse": questions.get("refuse", [])})
    dropped = [q for q in quotes if not q["matched"]]
    say("%d quotations: %d in the court's documents word for word, %d not" % (len(quotes), len(quotes) - len(dropped), len(dropped)))
    say("%d guide questions, %d left out, %d questions a guide must decline" % (len(guide), len(bad_guide), len(questions.get("refuse", []))))
    for qn, miss in bad_guide:
        say("GUIDE    \"%s\" names a quotation that is missing or unmatched: %s" % (qn, ", ".join(miss)))
    for q in dropped:
        say("NO MATCH %s (%s): %s" % (q["key"], q["document"], q["text"][:80]))
    return {"pack": pack, "docs": docs, "quotes": quotes, "guide": guide, "bad_guide": bad_guide, "refuse": questions.get("refuse", []), "review": review}


def write_page(pack_dir, r):
    import pages
    with io.open(os.path.join(pack_dir, "out", "questions.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(pages.questions_page(r))


if __name__ == "__main__":
    args, opt = options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    pack_dir = os.path.abspath(args[0])
    if "--propose" in opt:
        import propose
        propose.run(pack_dir, model=opt.get("--model", "qwen3.8:27b") if opt.get("--model") is not True else "qwen3.8:27b")
    r = run(pack_dir)
    write_page(pack_dir, r)
    print("wrote %s" % os.path.join(pack_dir, "out", "questions.html"))
    sys.exit(1 if r["bad_guide"] or any(not q["matched"] for q in r["quotes"]) else 0)
