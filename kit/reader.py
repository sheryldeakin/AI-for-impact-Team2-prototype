"""A reading of one pair by a model on this computer: does the simpler sentence say what the court's says?

    python -I kit/reader.py kit/packs/<name> --model gemma3:27b      read every draft in drafts.json

A reading counts as independent only when the reader is not the model that wrote the draft. A reading by the same
model is recorded apart, as an early look, and never lets a draft through.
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
ASK = """Sentence A is quoted from an Indiana court document about protection orders. Sentence B is a plain-language restatement of A for a member of the public.
Compare them strictly. Do not judge style.
ADDS: anything B states or implies that A does not.
DROPS: anything in A that B leaves out and that would change what a reader understands or does.
CHANGES: any place where B means something different from A.
ADVICE: "yes" if B tells the reader what they should do when A does not; otherwise "no". (If A itself gives advice and B reports it, that is "no".)
VERDICT: "same" if B says what A says; "minor" if the differences are small and harmless; "different" if a reader of B could be misled about A.
Write "none" where there is nothing."""


class BadAnswer(Exception):
    """The model answered, and not in a form that can be used."""


def post(path, body, timeout=600):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def read(model, court, plain):
    """{adds, drops, changes, advice, verdict}. Raises BadAnswer when the model gives no usable verdict."""
    prompt = ASK + '\n\nA: "%s"\nB: "%s"\n\nAnswer with one JSON object with the keys adds, drops, changes, advice, verdict.' % (court, plain)
    r = post("/api/generate", {"model": model, "prompt": prompt, "stream": False, "think": False, "format": "json",
                               "options": {"num_ctx": 4096, "temperature": 0, "num_predict": 300}})
    text = r.get("response", "")
    if not text.strip():
        raise BadAnswer("%s returned an empty answer after %s tokens" % (model, r.get("eval_count")))
    try:
        d = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    except Exception:  # noqa: BLE001
        raise BadAnswer("%s did not answer as asked: %s" % (model, text[:120]))
    out = {k: str(d.get(k, "")).strip() for k in ("adds", "drops", "changes", "advice", "verdict")}
    out["verdict"] = out["verdict"].lower()
    if out["verdict"] not in ("same", "minor", "different"):
        raise BadAnswer("%s gave a verdict that is not one of the three: %r" % (model, out["verdict"]))
    return out


def on_card(model):
    for m in json.load(urllib.request.urlopen(HOST + "/api/ps", timeout=30)).get("models", []):
        if m["name"] == model:
            return m["size_vram"] == m["size"], m["size"] / 1e9
    return False, 0.0


def main():
    import wording as kit
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = {a.split("=")[0]: (a.split("=", 1)[1] if "=" in a else True) for a in sys.argv[1:] if a.startswith("--")}
    if not args or "--model" not in opt:
        raise SystemExit(__doc__)
    pack_dir, model = args[0], opt["--model"]
    path = os.path.join(pack_dir, "drafts.json")
    d = kit.load(path)
    done, t0 = 0, time.time()
    for k, x in d["drafts"].items():
        try:
            r = read(model, x["court"], x["draft"])
        except BadAnswer as e:
            raise SystemExit("STOPPED, nothing saved: %s" % e)
        if done == 0 and not on_card(model)[0]:
            raise SystemExit("STOPPED, nothing saved: %s is not fully on the graphics card" % model)
        r.update(model=model, checked_for=kit.fingerprint(x["court"], x["draft"]), independent=(model != x["model"]))
        key = "read_by" if r["independent"] else "read_by_its_writer"
        x[key] = [y for y in x.get(key, []) if y["model"] != model] + [r]
        done += 1
    kit.save(path, d)
    import draft
    with io.open(os.path.join(pack_dir, "out", "drafts.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(draft.page(pack_dir))
    key = "read_by" if model != next(iter(d["drafts"].values()))["model"] else "read_by_its_writer"
    v = [[y for y in x.get(key, []) if y["model"] == model][0]["verdict"] for x in d["drafts"].values()]
    print("%d drafts read by %s (%s) in %.1f seconds a call: same %d, minor %d, different %d"
          % (done, model, "independent" if key == "read_by" else "the model that wrote them, an early look only", (time.time() - t0) / max(1, done),
             v.count("same"), v.count("minor"), v.count("different")))


if __name__ == "__main__":
    main()
