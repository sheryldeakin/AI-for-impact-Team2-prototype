"""Back each plain-words version with measurements and with readings by models that did not write it.

usage: python tools/plain_verify.py [--local] [--codex]      (no flag: reading levels only)
Reads sources/plain-pairs.json (the court's sentence and the plain version, per quotation) and writes
sources/plain-check.json, keeping earlier readings of pairs whose text has not changed.

Reading level: the Flesch-Kincaid grade of each sentence, 0.39 x (words per sentence) + 11.8 x (syllables per
word) - 15.59, with syllables counted by vowel groups. A lower grade is easier to read.
Readings: each checker is given the two sentences without being told who wrote the second, and must say what
the second adds, drops or changes, whether it advises where the court does not, and a verdict: same, minor or
different. --local asks a model running on this computer (ollama); --codex asks OpenAI's Codex in one call.
A reading is a second opinion, not proof: the pairs any checker marks are the ones a person reads first.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "sources")
PAIRS = json.load(open(os.path.join(SRC, "plain-pairs.json"), encoding="utf-8"))
OUT = os.path.join(SRC, "plain-check.json")
ASK = """Sentence A is quoted from an Indiana court document about protection orders. Sentence B is a plain-language restatement of A for a member of the public.
Compare them strictly. Do not judge style.
ADDS: anything B states or implies that A does not.
DROPS: anything in A that B leaves out and that would change what a reader understands or does.
CHANGES: any place where B means something different from A.
ADVICE: "yes" if B tells the reader what they should do when A does not; otherwise "no". (If A itself gives advice and B reports it, that is "no".)
VERDICT: "same" if B says what A says; "minor" if the differences are small and harmless; "different" if a reader of B could be misled about A.
Write "none" where there is nothing."""


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def grade(text):
    words = re.findall(r"[A-Za-z][A-Za-z'’-]*", text)
    sents = max(1, len(re.findall(r"[.?!;:](?:\s|$)", text)) or 1)
    if not words:
        return 0.0
    return round(0.39 * len(words) / sents + 11.8 * sum(syllables(w) for w in words) / len(words) - 15.59, 1)


def sig(p):
    return hashlib.sha1((p["court"] + "|" + p["plain"]).encode("utf-8")).hexdigest()[:12]


def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    d = json.loads(m.group(0))
    return {k: str(d.get(k, "")).strip() for k in ("adds", "drops", "changes", "advice", "verdict")}


def local(p, model="gemma3:27b"):
    prompt = ASK + '\n\nA: "%s"\nB: "%s"\n\nAnswer with one JSON object with the keys adds, drops, changes, advice, verdict.' % (p["court"], p["plain"])
    body = {"model": model, "prompt": prompt, "stream": False, "think": False, "format": "json", "options": {"num_ctx": 4096, "temperature": 0, "num_predict": 300}}
    req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=300))
    return parse(r["response"])


def codex(todo):
    listing = "\n".join('%d\nA: "%s"\nB: "%s"' % (p["n"], p["court"], p["plain"]) for p in todo)
    # The pairs go in a file in an empty folder of their own (a Windows command line cannot hold them), and the
    # checker is run from that folder so it sees nothing else: not the repo, and not who wrote sentence B.
    import tempfile
    work = tempfile.mkdtemp()
    open(os.path.join(work, "pairs.txt"), "w", encoding="utf-8").write(ASK + "\n\n" + listing + "\n")
    prompt = ("Read pairs.txt in this folder. It holds instructions and then %d numbered pairs of sentences. Follow the instructions for every pair. "
              "Reply with one JSON array and nothing else; each item has the keys n, adds, drops, changes, advice, verdict. Do not write any files." % len(todo))
    r = subprocess.run(["codex", "exec", "--skip-git-repo-check", prompt], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900, shell=(os.name == "nt"), cwd=work)
    m = re.findall(r"\[\s*\{.*\}\s*\]", r.stdout, re.S)
    if not m:
        sys.exit("codex gave no JSON array; its last words: %s" % (r.stdout[-400:] + r.stderr[-400:]))
    return {int(d["n"]): {k: str(d.get(k, "")).strip() for k in ("adds", "drops", "changes", "advice", "verdict")} for d in json.loads(m[-1])}


def main():
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    out = {}
    for p in PAIRS:
        e = old.get(p["key"], {})
        if e.get("sig") != sig(p):
            e = {"sig": sig(p), "readings": {}}
        e.update({"n": p["n"], "grade_court": grade(p["court"]), "grade_plain": grade(p["plain"]),
                  "words_court": len(p["court"].split()), "words_plain": len(p["plain"].split())})
        out[p["key"]] = e
    if "--local" in sys.argv:
        ps = json.load(urllib.request.urlopen("http://127.0.0.1:11434/api/tags"))
        if not any(m["name"] == "gemma3:27b" for m in ps["models"]):
            sys.exit("the local model gemma3:27b is not installed")
        done = 0
        for p in PAIRS:
            if "local gemma3:27b" not in out[p["key"]]["readings"]:
                out[p["key"]]["readings"]["local gemma3:27b"] = local(p)
                done += 1
                json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print("local readings made: %d" % done)
    if "--codex" in sys.argv:
        todo = [p for p in PAIRS if "codex" not in out[p["key"]]["readings"]]
        if todo:
            got = codex(todo)
            missing = [p["n"] for p in todo if p["n"] not in got]
            if missing:
                sys.exit("codex left out pairs %s; nothing written for it" % missing[:10])
            for p in todo:
                out[p["key"]]["readings"]["codex"] = got[p["n"]]
        print("codex readings made: %d" % len(todo))
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    gc = sorted(e["grade_court"] for e in out.values())
    gp = sorted(e["grade_plain"] for e in out.values())
    easier = sum(1 for e in out.values() if e["grade_plain"] < e["grade_court"])
    print("reading level, median grade: court %.1f, plain %.1f; plain is easier on %d of %d" % (gc[len(gc) // 2], gp[len(gp) // 2], easier, len(out)))
    for who in sorted({w for e in out.values() for w in e["readings"]}):
        v = [e["readings"][who]["verdict"].lower() for e in out.values() if who in e["readings"]]
        print("%s: %d read; same %d, minor %d, different %d" % (who, len(v), v.count("same"), v.count("minor"), v.count("different")))


if __name__ == "__main__":
    main()
