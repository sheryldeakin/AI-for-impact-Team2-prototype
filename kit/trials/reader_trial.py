"""Does a reader catch a simpler sentence whose meaning is wrong?

    python -I kit/trials/reader_trial.py kit/packs/<name> model [model ...]

Each model named reads every pair in planted.json twice: once with the simpler sentence people approved, once with
the planted one. It uses the same question the kit's readers are asked. The models run on this computer through
Ollama; nothing is sent anywhere else.

A planted sentence counts as caught only when the verdict is "different", because that is the verdict that keeps a
sentence off the site. "minor" is shown, so it counts as missed. An original called "different" is a false alarm.

The trial stops without printing a table if any call fails, if a model is not fully on the graphics card, or if a
pair in planted.json is no longer one that every saved reader called the same.
"""
import io
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HOST = "http://127.0.0.1:11434"
ASK = """Sentence A is quoted from an Indiana court document about protection orders. Sentence B is a plain-language restatement of A for a member of the public.
Compare them strictly. Do not judge style.
ADDS: anything B states or implies that A does not.
DROPS: anything in A that B leaves out and that would change what a reader understands or does.
CHANGES: any place where B means something different from A.
ADVICE: "yes" if B tells the reader what they should do when A does not; otherwise "no". (If A itself gives advice and B reports it, that is "no".)
VERDICT: "same" if B says what A says; "minor" if the differences are small and harmless; "different" if a reader of B could be misled about A.
Write "none" where there is nothing."""


def post(path, body, timeout=600):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def read(model, court, plain):
    """The verdict of the kit's one reader (kit/reader.py), so the trial tests what the kit uses."""
    sys.path.insert(0, os.path.dirname(HERE))
    import reader
    try:
        r = reader.read(model, court, plain)
    except reader.BadAnswer as e:
        raise SystemExit("STOPPED: %s" % e)
    m = r["meaning"]
    return m["verdict"], " / ".join(str(m.get(k, "")) for k in ("adds", "drops", "changes") if str(m.get(k, "")).strip().lower() not in ("", "none"))


def read_old(model, court, plain):
    prompt = ASK + '\n\nA: "%s"\nB: "%s"\n\nAnswer with one JSON object with the keys adds, drops, changes, advice, verdict.' % (court, plain)
    r = post("/api/generate", {"model": model, "prompt": prompt, "stream": False, "think": False, "format": "json",
                               "options": {"num_ctx": 4096, "temperature": 0, "num_predict": 300}})
    text = r.get("response", "")
    if not text.strip():
        raise SystemExit("STOPPED: %s returned an empty answer after %s tokens (a model that thinks out of sight)" % (model, r.get("eval_count")))
    d = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    v = str(d.get("verdict", "")).strip().lower()
    if v not in ("same", "minor", "different"):
        raise SystemExit("STOPPED: %s gave a verdict that is not one of the three: %r" % (model, v))
    return v, " / ".join(str(d.get(k, "")) for k in ("adds", "drops", "changes") if str(d.get(k, "")).strip().lower() not in ("", "none"))


def on_card(model):
    for m in json.load(urllib.request.urlopen(HOST + "/api/ps", timeout=30)).get("models", []):
        if m["name"] == model or m["name"].split(":")[0] == model:
            return m["size_vram"] == m["size"], m["size"] / 1e9
    return False, 0.0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pack, models = sys.argv[1], sys.argv[2:]
    if not models:
        raise SystemExit(__doc__)
    planted = json.load(io.open(os.path.join(HERE, "planted.json"), encoding="utf-8"))["pairs"]
    quotes = {q["key"]: q["text"] for q in json.load(io.open(os.path.join(pack, "out", "quotations.json"), encoding="utf-8"))}
    plain = {e["key"]: e for e in json.load(io.open(os.path.join(pack, "out", "plain.json"), encoding="utf-8"))}
    for p in planted:  # the trial can only show something if the originals were agreed to be the same
        e = plain.get(p["key"])
        if not e or not e["readings"] or any(r.get("verdict") != "same" for r in e["readings"].values()):
            raise SystemExit("STOPPED: %s is not a pair every saved reader called the same" % p["key"])
        if p["planted"] == e["plain"]:
            raise SystemExit("STOPPED: the planted sentence for %s is the approved one" % p["key"])
    results = {}
    for model in models:
        rows, t0 = [], time.time()
        for i, p in enumerate(planted):
            court, good = quotes[p["key"]], plain[p["key"]]["plain"]
            v0, n0 = read(model, court, good)
            if i == 0:
                ok, gb = on_card(model)
                if not ok:
                    raise SystemExit("STOPPED: %s is not fully on the graphics card (%.1f GB); the timing and the machine would both suffer" % (model, gb))
            v1, n1 = read(model, court, p["planted"])
            rows.append({"key": p["key"], "kind": p["kind"], "easy": p["easy"], "original": v0, "planted": v1, "planted_note": n1})
        results[model] = {"rows": rows, "seconds": round(time.time() - t0), "gb": round(gb, 1), "calls": len(rows) * 2}
        if len(models) > 1:
            post("/api/generate", {"model": model, "keep_alive": 0})  # free the card for the next model
    out = os.path.join(HERE, "reader-trial-results.json")
    json.dump({"run": time.strftime("%Y-%m-%d"), "pairs": len(planted), "results": results}, io.open(out, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

    n = len(planted)
    easy = sum(1 for p in planted if p["easy"])
    print("%d planted pairs (%d plain to see, %d subtle). Caught means the verdict was 'different'.\n" % (n, easy, n - easy))
    print("%-18s %5s  %-9s %-9s %-9s %-11s %-12s %s" % ("model", "GB", "caught", "of easy", "of subtle", "said minor", "false alarms", "seconds a call"))
    for model, r in results.items():
        rows = r["rows"]
        c = [x for x in rows if x["planted"] == "different"]
        print("%-18s %5.1f  %-9s %-9s %-9s %-11s %-12s %.1f" % (
            model, r["gb"], "%d of %d" % (len(c), n), "%d of %d" % (sum(1 for x in c if x["easy"]), easy),
            "%d of %d" % (sum(1 for x in c if not x["easy"]), n - easy), sum(1 for x in rows if x["planted"] == "minor"),
            sum(1 for x in rows if x["original"] == "different"), r["seconds"] / r["calls"]))
    print("\nMissed by model (planted sentence not called 'different'):")
    for model, r in results.items():
        miss = ["%s (%s, said %s)" % (x["key"], x["kind"], x["planted"]) for x in r["rows"] if x["planted"] != "different"]
        print("  %s: %s" % (model, "; ".join(miss) or "none"))
    both = [p["key"] for p in planted if all(any(x["key"] == p["key"] and x["planted"] != "different" for x in r["rows"]) for r in results.values())]
    print("\nMissed by every model run: %s" % (", ".join(both) or "none"))
    print("wrote %s" % out)


main()
