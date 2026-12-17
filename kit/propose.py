"""Part 2, the proposing step: which of the court's sentences are worth quoting, and what question each answers.

    python -I kit/propose.py kit/packs/<name> [--model=qwen3.8:27b] [--documents=po0102,po0100]

A model on this computer reads each page of the court's documents and copies out the sentences a person filing
needs. The kit then checks each one against the page word for word and throws away any that is not there, so a
sentence the model changed or made up cannot get through. For each sentence that is kept, the model writes the
question a person would ask that the sentence answers. That question is the only wording here that is not the
court's.

It writes proposed.json in the pack and out/proposed.html. It never changes quotations.json or questions.json:
a person moves over what they want. When the pack already has quotations chosen by a person, it prints how many
of those the model also found.

It stops without writing anything if a call fails or the model returns nothing usable.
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
from common import canon, load, options, save, saved_docs  # noqa: E402

HOST = "http://127.0.0.1:11434"
ADVICE_Q = re.compile(r"\b(should i|should we|which .* (pick|choose)|what would you|is it (worth|enough|better)|will (the|a) judge|will i (win|get)|do i have a (good|strong) case|can i win|best way)\b", re.I)


def ask(model, prompt, predict=1800):
    body = {"model": model, "prompt": prompt, "stream": False, "think": False, "format": "json",
            "options": {"num_ctx": 8192, "temperature": 0, "num_predict": predict}}
    req = urllib.request.Request(HOST + "/api/generate", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=900))
    if r.get("prompt_eval_count", 0) > 7600:
        raise SystemExit("STOPPED: a page is too long for the model's window (%s tokens)" % r.get("prompt_eval_count"))
    text = r.get("response", "").strip()
    if not text:
        raise SystemExit("STOPPED: %s returned nothing after %s tokens" % (model, r.get("eval_count")))
    try:
        return json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    except Exception:  # noqa: BLE001
        raise SystemExit("STOPPED: %s did not answer as asked: %s" % (model, text[:200]))


def choose(model, pack, did, d, page_no, page_text):
    """The sentences on one page the model says a filer needs. Returned as the model gave them, unchecked."""
    doc = pack["documents"][did]
    prompt = ("Below is page %d of a court document: %s, %s. It is for people who want to: %s (%s).\n\n"
              "Copy out every sentence on this page that such a person needs: what they must do, what happens next, a deadline, a limit, "
              "who can see what, what a word means, what the court can or cannot do for them. Leave out headings, page numbers, blanks to fill in, and signature lines.\n"
              "Copy each sentence EXACTLY as it is printed, every word and every mark. Do not shorten, join, fix or reword anything.\n\n"
              "PAGE:\n%s\n\nAnswer with one JSON object: {\"sentences\": [\"...\", \"...\"]}"
              % (page_no, doc.get("name", did), doc.get("title", ""), pack.get("process", ""), pack.get("who", "a person without a lawyer"), page_text))
    out = ask(model, prompt).get("sentences", [])
    return [re.sub(r"\s+", " ", str(s)).strip() for s in out if str(s).strip()]


def questions_for(model, pack, items):
    """{index: question} for up to ten court sentences. The model writes only the question."""
    listing = "\n".join("%d. %s" % (i + 1, t) for i, t in enumerate(items))
    prompt = ("These sentences are from court documents for people who want to: %s.\n\n%s\n\n"
              "For each numbered sentence, write the question a person without a lawyer would type that this sentence answers. "
              "Use everyday words and no more than 15 words. Write a question only: do not answer it, and do not ask what the person should do or whether they will win.\n\n"
              "Answer with one JSON object: {\"questions\": {\"1\": \"...\", \"2\": \"...\"}}" % (pack.get("process", ""), listing))
    got = ask(model, prompt, 900).get("questions", {})
    return {int(k): re.sub(r"\s+", " ", str(v)).strip() for k, v in got.items() if str(k).isdigit() and str(v).strip()}


def run(pack_dir, model="qwen3.8:27b", only=None, quiet=False):
    say = (lambda *a: None) if quiet else print
    pack = load(os.path.join(pack_dir, "pack.json"))
    docs = saved_docs(pack_dir, pack)
    if not docs:
        raise SystemExit("no saved text in the pack: run part 1 first (python -I kit/sources.py <pack>)")
    t0, calls = time.time(), 0
    kept, thrown, seen = [], [], set()
    for did, d in docs.items():
        if only and did not in only:
            continue
        if d["kind"] != "pdf" and not only:
            continue  # a long web page such as a glossary is a list of definitions, not a document to choose from
        n = 0
        for i, page in enumerate(d["pages"]):
            if len(page.strip()) < 80:
                continue
            calls += 1
            page_c = canon(page)
            for s in choose(model, pack, did, d, i + 1, page):
                c = canon(s)
                if len(c.split()) < 5 or c in seen:
                    continue
                if c in page_c:
                    seen.add(c)
                    n += 1
                    kept.append({"key": "%s-%d-%d" % (did, i + 1, n), "document": did, "page": i + 1, "text": s})
                else:
                    thrown.append({"document": did, "page": i + 1, "text": s})
        say("  %s: %d sentences kept" % (did, n))
    for i in range(0, len(kept), 10):
        batch = kept[i:i + 10]
        calls += 1
        qs = questions_for(model, pack, [b["text"] for b in batch])
        for j, b in enumerate(batch):
            b["question"] = qs.get(j + 1, "")
    entries, decline, no_q = [], [], []
    for b in kept:
        doc = pack["documents"][b["document"]]
        if not b.get("question"):
            no_q.append(b["key"])
        elif ADVICE_Q.search(b["question"]):
            decline.append(b["question"])
        else:
            entries.append({"question": b["question"], "lead": "%s, %s, says:" % (doc.get("name", b["document"]), doc.get("title", "")),
                            "quotations": [b["key"]], "belongs_to": "", "reviewed": None})
    # how this compares with what a person chose, when the pack has that
    hand = [q for q in load(os.path.join(pack_dir, "quotations.json"), []) if q["document"] in {k["document"] for k in kept}]
    kept_c = [canon(k["text"]) for k in kept]
    found = [q for q in hand if any(canon(q["text"]) in k or k in canon(q["text"]) for k in kept_c)]
    hand_c = [canon(q["text"]) for q in hand]
    new = [k for k in kept if not any(canon(k["text"]) in h or h in canon(k["text"]) for h in hand_c)]
    result = {"model": model, "proposed_on": time.strftime("%Y-%m-%d"), "calls": calls, "seconds": round(time.time() - t0),
              "quotations": [{k: v for k, v in b.items() if k != "question"} for b in kept], "entries": entries,
              "questions_to_decline": decline, "no_question": no_q, "thrown_away": thrown,
              "against_the_persons_list": {"chosen_by_a_person": len(hand), "also_proposed": len(found),
                                           "missed": [q["key"] for q in hand if q not in found], "proposed_and_not_chosen": [k["key"] for k in new]}}
    save(os.path.join(pack_dir, "proposed.json"), result)
    import pages
    os.makedirs(os.path.join(pack_dir, "out"), exist_ok=True)
    with io.open(os.path.join(pack_dir, "out", "proposed.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(pages.proposed_page(pack, result, {q["key"]: q for q in hand}))
    say("%d sentences proposed and found on the page word for word; %d thrown away because they were not the court's words; %d calls, %d seconds"
        % (len(kept), len(thrown), calls, result["seconds"]))
    say("%d questions written; %d set aside as asking for advice; %d sentences with no question" % (len(entries), len(decline), len(no_q)))
    if hand:
        say("a person chose %d sentences from these documents: the model also proposed %d of them, missed %d, and proposed %d the person did not choose"
            % (len(hand), len(found), len(hand) - len(found), len(new)))
    return result


if __name__ == "__main__":
    args, opt = options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    only = set(str(opt["--documents"]).split(",")) if "--documents" in opt else None
    run(os.path.abspath(args[0]), model=opt.get("--model", "qwen3.8:27b"), only=only)
