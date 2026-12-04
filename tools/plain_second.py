"""Two more outside readings of each plain-words version: is it still legal information, and is it clear?

usage: python tools/plain_second.py [--codex] [--local]
Reads sources/plain-pairs.json, writes sources/plain-second.json (keeps readings of pairs whose text is unchanged).

1. Still legal information? The reader is given the Indiana Supreme Court's own lines from its guide "Legal
   Information vs. Legal Advice" (in.gov/courts/publications/legal-info-guide, checked 25 November 2026) and
   asked, for each pair, what kind of sentence the court's is (process, terminology, a definition set by law,
   the court's own recommendation, a consequence) and whether the plain version does any of the things the
   guide says a non-lawyer may not: interpret the law, apply it to a person's facts, or tell the person what
   to do or what words to use.
2. Clear? The reader is asked to read the plain version as a tired member of the public would, once, and to
   say whether it is clear on first reading, whether any part is awkward, and how it would word that part.
A reading is an opinion from a model, not a ruling. Whether a restatement is permitted is for court staff.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "sources")
PAIRS = json.load(open(os.path.join(SRC, "plain-pairs.json"), encoding="utf-8"))
OUT = os.path.join(SRC, "plain-second.json")
KEYS = ("kind", "line", "why", "clear", "awkward", "better")
ASK = """Background. The Indiana Supreme Court's guide "Legal Information vs. Legal Advice" says legal information is "general factual information about the law and the legal process", and that anyone may give it. It lists as allowed "information on legal terminology" and a "General explanation of how the court process works". It lists as NOT allowed for a non-lawyer: "Provide legal interpretations of laws, judicial opinions or guidelines", "applying a person's legal knowledge to another person's specific fact pattern", and "Tell a person what words to use when creating or completing forms to file in court".

Each pair below has sentence A, quoted from an Indiana court document about protection orders, and sentence B, a plain-language restatement shown to the public beside A, labelled as the website's wording.

For each pair answer:
KIND: what kind of sentence A is. One of: "process" (how the court process or the form works), "terminology" (what a word means, from a glossary or the instructions), "legal definition" (a definition whose words are set by statute or define who or what the law covers), "court's recommendation" (A itself recommends something), "consequence" (what happens if).
LINE: does B cross a line the guide draws? One of: "none", "interprets" (B chooses one meaning of legal words that A leaves open, or narrows or widens what the law covers), "applies" (B applies law to the reader's own facts), "directs" (B tells the reader what to do or write when A does not).
WHY: one short sentence, only if LINE is not "none"; otherwise "none".
CLEAR: read B once, as a tired member of the public with no legal training. "yes" if it is clear on first reading, otherwise "no".
AWKWARD: quote any part of B that is awkward, stiff, hard to follow, or sounds unnatural; otherwise "none".
BETTER: if CLEAR is "no" or AWKWARD is not "none", your wording of B that fixes it without changing what it says, keeping every number and legal term that B keeps; otherwise "none"."""


def sig(p):
    return hashlib.sha1((p["court"] + "|" + p["plain"]).encode("utf-8")).hexdigest()[:12]


def clean(d):
    return {k: str(d.get(k, "")).strip() for k in KEYS}


def codex(todo):
    work = tempfile.mkdtemp()
    listing = "\n".join('%d\nA: "%s"\nB: "%s"' % (p["n"], p["court"], p["plain"]) for p in todo)
    open(os.path.join(work, "pairs.txt"), "w", encoding="utf-8").write(ASK + "\n\n" + listing + "\n")
    prompt = ("Read pairs.txt in this folder. It holds background, instructions and then %d numbered pairs of sentences. Follow the instructions for every pair. "
              "Reply with one JSON array and nothing else; each item has the keys n, kind, line, why, clear, awkward, better. Do not write any files." % len(todo))
    r = subprocess.run(["codex", "exec", "--skip-git-repo-check", prompt], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1200, shell=(os.name == "nt"), cwd=work)
    m = re.findall(r"\[\s*\{.*\}\s*\]", r.stdout, re.S)
    if not m:
        sys.exit("codex gave no JSON array; its last words: %s" % (r.stdout[-300:] + r.stderr[-300:]))
    return {int(d["n"]): clean(d) for d in json.loads(m[-1])}


def local(p, model="gemma3:27b"):
    prompt = ASK + '\n\nA: "%s"\nB: "%s"\n\nAnswer with one JSON object with the keys kind, line, why, clear, awkward, better.' % (p["court"], p["plain"])
    body = {"model": model, "prompt": prompt, "stream": False, "think": False, "format": "json", "options": {"num_ctx": 4096, "temperature": 0, "num_predict": 350}}
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=300))
    if r.get("prompt_eval_count", 0) > 3600:
        sys.exit("the prompt does not fit the local model's context")
    return clean(json.loads(re.search(r"\{.*\}", r["response"], re.S).group(0)))


def main():
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    out = {}
    for p in PAIRS:
        e = old.get(p["key"], {})
        out[p["key"]] = e if e.get("sig") == sig(p) else {"sig": sig(p), "n": p["n"], "readings": {}}
    if "--codex" in sys.argv:
        todo = [p for p in PAIRS if "codex" not in out[p["key"]]["readings"]]
        if todo:
            got = codex(todo)
            missing = [p["n"] for p in todo if p["n"] not in got]
            if missing:
                sys.exit("codex left out pairs %s; nothing written" % missing[:10])
            for p in todo:
                out[p["key"]]["readings"]["codex"] = got[p["n"]]
        print("codex readings made: %d" % len(todo))
    if "--local" in sys.argv:
        n = 0
        for p in PAIRS:
            if "local gemma3:27b" not in out[p["key"]]["readings"]:
                out[p["key"]]["readings"]["local gemma3:27b"] = local(p)
                n += 1
                json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print("local readings made: %d" % n)
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for who in sorted({w for e in out.values() for w in e["readings"]}):
        rs = [e["readings"][who] for e in out.values() if who in e["readings"]]
        line = {}
        for r in rs:
            line[r["line"].lower()] = line.get(r["line"].lower(), 0) + 1
        print("%s: %d read; line %s; not clear %d; something awkward %d" % (who, len(rs), line, sum(1 for r in rs if r["clear"].lower() != "yes"),
                                                                            sum(1 for r in rs if r["awkward"].lower() not in ("none", "none.", ""))))


if __name__ == "__main__":
    main()
