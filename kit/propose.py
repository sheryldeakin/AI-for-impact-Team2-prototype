"""Part 2, the proposing step: which of the court's sentences are worth quoting, and what question each answers.

    python -I kit/propose.py kit/packs/<name> [--model=qwen3.8:27b] [--documents=po0102,po0100]

A model on this computer reads each page of the court's documents and copies out the sentences a person filing
needs. The kit then checks each one against the page word for word and throws away any that is not there, so a
sentence the model changed or made up cannot get through. For each sentence that is kept, the model writes the
question a person would ask that the sentence answers. That question is the only wording here that is not the
court's.

Nothing is dropped out of sight. Every sentence or question the kit does not keep is listed with the reason:
it was not on the page word for word, it was too short to stand alone, the question asked for advice, or the
question used a casual or judging word.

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
from common import canon, load, on_page, options, save, saved_docs  # noqa: E402
from criteria import casual_words  # noqa: E402  the same list the simpler wording is held to

LEAD_IN = re.compile(r"(following|includes?\b|include \(|:\s*$)", re.I)   # a sentence that introduces a list
BULLET = re.compile(r"^\s*(?:[\u2022\u25cf\u25aa\u2023o\-\*]|\(?[0-9A-Za-z]{1,2}[.)])\s+")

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


def item_words(line):
    """A line as a list item: without its bullet or number, and without the comma or semicolon that ends it."""
    return canon(BULLET.sub("", line)).rstrip(" ;,.")


def list_after(pages, page_index, sentence):
    """The bulleted or numbered items that follow a sentence ending in a colon, read straight off the page:
    [(page number, item text)]. A sentence that ends in a colon announces what comes next, so the whole list
    travels with it whether or not the model copied every item. An item that wraps on to a second line is
    joined up, and a list that runs on to the next page is followed past that page's header lines."""
    words = [re.escape(w) for w in canon(sentence).split()[-6:]]
    out = []
    page = pages[page_index]
    m = None
    for m in re.finditer(r"\s+".join(words).replace("\\-", "[-\u2013\u2014]+").replace("'", "['\u2019]").replace('"', '["\u201c\u201d]'), page):
        pass
    if not m:
        return out
    rest = page[m.end():]
    pi = page_index
    while True:
        cur, blanks, ended = None, 0, False
        lines = rest.splitlines()
        if pi != page_index:   # the top of a later page: step over its header lines to the first bullet
            skip = 0
            while skip < len(lines) and skip < 5 and not BULLET.match(lines[skip]):
                skip += 1
            if skip >= len(lines) or not BULLET.match(lines[skip]):
                return out
            lines = lines[skip:]
        for ln in lines:
            if not ln.strip():
                blanks += 1
                if blanks > 1 and out:
                    ended = True
                    break
                continue
            if BULLET.match(ln):
                if cur:
                    out.append((pi + 1, re.sub(r"\s+", " ", cur).strip()))
                cur, blanks = BULLET.sub("", ln).strip(), 0
            elif cur and blanks == 0 and not re.search(r"[.;:]\s*$", cur):
                cur += " " + ln.strip()   # an item that wraps on to the next line
            else:
                ended = True
                break
        if cur:
            out.append((pi + 1, re.sub(r"\s+", " ", cur).strip()))
        if ended or pi + 1 >= len(pages) or not out:
            return out
        pi += 1
        rest = pages[pi]


def choose(model, pack, did, d, page_no, page_text):
    """The sentences on one page the model says a filer needs. Returned as the model gave them, unchecked."""
    doc = pack["documents"][did]
    prompt = ("Below is page %d of a court document: %s, %s. It is for people who want to: %s (%s).\n\n"
              "Copy out every sentence on this page that such a person needs: what they must do, what happens next, a deadline, a limit, "
              "who can see what, what a word means, what the court can or cannot do for them.\n"
              "Leave out headings, page numbers, signature lines, and bare labels for blanks (such as \"Date of Birth\" or \"Case No.\").\n"
              "KEEP any numbered item or instruction on a form that tells the person what to write, describe, attach, check or bring, even when it ends in a colon.\n"
              "When a sentence introduces a list (\"one of the following\", \"includes\"), copy each item of the list too, as its own entry, even when an item is one or two words.\n"
              "Copy each sentence EXACTLY as it is printed, every word and every mark. Do not shorten, join, fix or reword anything.\n\n"
              "PAGE:\n%s\n\nAnswer with one JSON object: {\"sentences\": [\"...\", \"...\"]}"
              % (page_no, doc.get("name", did), doc.get("title", ""), pack.get("process", ""), pack.get("who", "a person without a lawyer"), page_text))
    out = ask(model, prompt).get("sentences", [])
    return [re.sub(r"\s+", " ", str(s)).strip() for s in out if str(s).strip()]


def questions_for(model, pack, items):
    """{index: question} for up to ten court sentences. The model writes only the question."""
    listing = "\n".join("%d. %s" % (i + 1, t) for i, t in enumerate(items))
    prompt = ("These sentences are from court documents for people who want to: %s.\n\n%s\n\n"
              "For each numbered sentence, write the question a person without a lawyer would ask a court clerk that this sentence answers. "
              "No more than 15 words. Write it as a respectful adult would ask it. Use the sentence's own words for what happened and for people "
              "(acts, conduct, violence, harassment, the respondent). Never judge or label: no \"bad\", no \"stuff\", no slang.\n"
              "Write a question only: do not answer it, and do not ask what the person should do or whether they will win.\n\n"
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
    kept, aside, seen = [], [], set()
    for did, d in docs.items():
        if only and did not in only:
            continue
        if d["kind"] != "pdf" and not only:
            continue  # a long web page such as a glossary is a list of definitions, not a document to choose from
        n = 0
        lead = None   # the last kept sentence in this document that introduces a list; a list can run on to the next page
        for i, page in enumerate(d["pages"]):
            if len(page.strip()) < 80:
                continue
            calls += 1
            page_c = canon(page)
            whole_lines = {item_words(ln) for ln in page.splitlines() if ln.strip()}
            for s in choose(model, pack, did, d, i + 1, page):
                c = canon(BULLET.sub("", s))
                where = {"kind": "sentence", "document": did, "page": i + 1, "text": s}
                if c in seen or item_words(s) in seen:
                    continue
                if c not in page_c and not on_page(BULLET.sub("", s), page):
                    aside.append(dict(where, reason="it is not on the page word for word, so it cannot be shown as the court's"))
                    continue
                short = len(c.split()) < 5
                is_line = item_words(s) in whole_lines   # printed on a line of its own, as a list item is
                if short and not (lead and is_line):
                    aside.append(dict(where, reason="it is under five words and does not follow a sentence that introduces a list, so it reads as a heading or a label"))
                    continue
                seen.add(c)
                n += 1
                item = {"key": "%s-%d-%d" % (did, i + 1, n), "document": did, "page": i + 1, "text": BULLET.sub("", s).strip()}
                if lead and is_line and (short or not c.endswith((".", "?"))):
                    item["under"] = lead["key"]          # an item of the list that sentence introduces
                    lead.setdefault("items", []).append(item["key"])
                elif LEAD_IN.search(c):
                    lead = item
                kept.append(item)
                if lead is item and c.endswith(":"):
                    # a colon announces what follows: take the whole list from the page, not only what the model copied
                    for pno, text in list_after(d["pages"], i, item["text"]):
                        text = re.sub(r"\s*[;,]\s*(?:and|or)?\s*$", "", text)   # the list's own joining marks, not part of the item
                        ci = canon(text)
                        if ci in seen or item_words(text) in seen:
                            continue
                        seen.add(ci)
                        seen.add(item_words(text))
                        n += 1
                        sub = {"key": "%s-%d-%d" % (did, i + 1, n), "document": did, "page": pno, "text": text, "under": item["key"], "read_from_the_page": True}
                        item.setdefault("items", []).append(sub["key"])
                        kept.append(sub)
        say("  %s: %d sentences kept" % (did, n))
    asks = [b for b in kept if not b.get("under")]   # a list item is shown with the sentence it belongs to
    for i in range(0, len(asks), 10):
        batch = asks[i:i + 10]
        calls += 1
        qs = questions_for(model, pack, [b["text"] for b in batch])
        for j, b in enumerate(batch):
            b["question"] = qs.get(j + 1, "")
    for b in asks:   # one more try for a question that uses a casual or judging word
        if b.get("question") and casual_words(b["text"], b["question"], pack):
            calls += 1
            b["first_question"] = b["question"]
            b["question"] = questions_for(model, pack, [b["text"]]).get(1, "")
    entries, decline, no_q = [], [], []
    for b in asks:
        doc = pack["documents"][b["document"]]
        qn = b.get("question", "")
        where = {"kind": "question", "document": b["document"], "page": b["page"], "text": qn or b.get("first_question", ""), "for": b["text"]}
        cas = casual_words(b["text"], qn, pack) if qn else []
        if not qn:
            no_q.append(b["key"])
            aside.append(dict(where, reason="the model wrote no question for this sentence"))
        elif ADVICE_Q.search(qn):
            decline.append(qn)
            aside.append(dict(where, reason="the question asks for advice, which a guide must decline"))
        elif cas:
            no_q.append(b["key"])
            aside.append(dict(where, reason="the question uses a casual or judging word (%s), twice" % ", ".join(cas)))
        else:
            entries.append({"question": qn, "lead": "%s, %s, says:" % (doc.get("name", b["document"]), doc.get("title", "")),
                            "quotations": [b["key"]] + b.get("items", []), "belongs_to": "", "reviewed": None})
    # how this compares with what a person chose, when the pack has that
    hand = [q for q in load(os.path.join(pack_dir, "quotations.json"), []) if q["document"] in {k["document"] for k in kept}]
    kept_c = [canon(k["text"]) for k in kept]
    found = [q for q in hand if any(canon(q["text"]) in k or k in canon(q["text"]) for k in kept_c)]
    hand_c = [canon(q["text"]) for q in hand]
    new = [k for k in kept if not any(canon(k["text"]) in h or h in canon(k["text"]) for h in hand_c)]
    result = {"model": model, "proposed_on": time.strftime("%Y-%m-%d"), "calls": calls, "seconds": round(time.time() - t0),
              "quotations": [{k: v for k, v in b.items() if k not in ("question", "first_question")} for b in kept], "entries": entries,
              "questions_to_decline": decline, "no_question": no_q, "set_aside": aside,
              "against_the_persons_list": {"chosen_by_a_person": len(hand), "also_proposed": len(found),
                                           "missed": [q["key"] for q in hand if q not in found], "proposed_and_not_chosen": [k["key"] for k in new]}}
    save(os.path.join(pack_dir, "proposed.json"), result)
    import pages
    os.makedirs(os.path.join(pack_dir, "out"), exist_ok=True)
    with io.open(os.path.join(pack_dir, "out", "proposed.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(pages.proposed_page(pack, result, {q["key"]: q for q in hand}))
    say("%d sentences proposed and found on the page word for word (%d of them items of a list); %d calls, %d seconds"
        % (len(kept), sum(1 for b in kept if b.get("under")), calls, result["seconds"]))
    say("%d questions written" % len(entries))
    reasons = {}
    for a in aside:
        reasons[a["reason"].split(",")[0].split(" (")[0]] = reasons.get(a["reason"].split(",")[0].split(" (")[0], 0) + 1
    say("%d set aside, each listed with its reason:" % len(aside))
    for why, k in sorted(reasons.items(), key=lambda kv: -kv[1]):
        say("  %3d  %s" % (k, why))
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
