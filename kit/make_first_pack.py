"""Write this project's own material as the kit's first pack: kit/packs/indiana-protection-order/.

    python -I kit/make_first_pack.py

Reads what the site is built from (src/petition-data.js, src/plain.json, src/petition-sources.json, the saved
readings in sources/ and the guide's red team set) and writes pack.json, quotations.json, plain.json,
readings.json and questions.json. Run it again whenever the site's quotations or simpler wording change; the
kit's test fails when the pack and the site disagree. It never writes review.json: that file holds what a
person decided on the review page.
"""
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACK = os.path.join(HERE, "packs", "indiana-protection-order")

DUMP = """
global.window = global; require('./src/inputs.js'); require('./src/petition-data.js');
const P = window.PETITION3, asks = [];
P.PANELS.forEach((list, i) => list.forEach(a => { if (a.quotes) asks.push({ q: a.q, intro: a.intro, quotes: a.quotes, part: P.SECTIONS[i] }); }));
P.STEPS.forEach(s => ((s.field && s.field.items) || []).forEach(it => { if (it.why && it.why.quotes) asks.push({ q: it.why.q, intro: it.why.intro, quotes: it.why.quotes, part: P.SECTIONS[s.section] }); }));
process.stdout.write(JSON.stringify({ docs: P.DOCS, quotes: P.QUOTES, asks: asks }));
"""

# Why each of these is shown although one reader called the meaning different. The first three are the choice the
# site's explanation page states: the person filling in the petition is the petitioner. The fourth is the word "form".
KEPT = {
    "askHearing": "It says \"you\" where the court says \"the Petitioner\". The person filling in the petition is the petitioner.",
    "beliefAff": "It says \"you\" and \"your\" where the court says \"Petitioner\". The person filling in the petition is the petitioner.",
    "notifyMatch": "It treats the reader as the person to be notified. The petitioner is the one who fills in this form and chooses how to be notified.",
    "lawOnly": "It adds the words \"this form\" to a line printed on the form itself.",
}


def read(path):
    with io.open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        return json.load(fh)


def write(name, data):
    os.makedirs(PACK, exist_ok=True)
    with io.open(os.path.join(PACK, name), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


def main():
    site = json.loads(subprocess.run(["node", "-e", DUMP], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    urls = read("src/petition-sources.json")
    plain = read("src/plain.json")
    meaning = read("sources/plain-check.json")
    info = read("sources/plain-second.json")
    probes = read("tests/probes.json")

    documents = {k: {"name": d["name"], "title": d["title"], "revision": d.get("rev", ""), "url": urls[k], "kind": "court"} for k, d in site["docs"].items() if k in urls}
    if "glossary" in urls and "glossary" not in documents:
        documents["glossary"] = {"name": "Glossary", "title": "Glossary of Legal Terms", "revision": "", "url": urls["glossary"], "kind": "court"}
    # Settings a person added to the pack by hand (where to find sources, the court's terms, the grade targets,
    # decisions about sources) are kept: this script owns only the keys it writes below.
    kept_path = os.path.join(PACK, "pack.json")
    kept = json.load(io.open(kept_path, encoding="utf-8")) if os.path.exists(kept_path) else {}
    write("pack.json", {**{k: v for k, v in kept.items() if k in ("find", "terms", "sources_decisions", "role_rules", "reading_grade_limit")}, **{
        "process": "Ask for an order for protection", "who": "a person filing for themselves", "state": "Indiana",
        "court": "Indiana Judicial Branch", "documents": documents,
        "information_guide": "https://www.in.gov/courts/publications/legal-info-guide/",
        "reading_grade_goal": kept.get("reading_grade_goal", 6), "readers": ["codex", "local gemma3:27b"],
        "label": "The site's wording, not the court's.",
        "banned_words": ["chatbot", "helper"],
        "not_numbers": ["PO-0104", "35-42-4", "IDACS/NCIC"],
    }})
    write("quotations.json", [{"key": k, "document": q["doc"], "page": q["page"], "text": q["text"]} for k, q in site["quotes"].items()])

    hold, asis = plain.get("_hold", []), plain.get("_asis", [])
    plain_pack = {
        "plain": {k: v for k, v in plain.items() if not k.startswith("_")},
        "held": {k: "A definition set by law, or part of one. It shows the court's words until court staff approve a simpler version." for k in hold},
        "court_words_only": {k: "It is already plain, or it is the name of an offense." for k in asis},
        "kept": dict(KEPT),
    }
    write("plain.json", plain_pack)
    court = {k: q["text"] for k, q in site["quotes"].items()}
    out = {}
    for k, m in meaning.items():
        out[k] = {"for": m["sig"], "meaning": m["readings"], "information": {}}
        s = info.get(k)
        if s and s.get("sig") == m["sig"]:
            out[k]["information"] = s["readings"]
    # Readings made inside the kit by other readers are kept, as long as they were made for the wording still in use.
    old_path = os.path.join(PACK, "readings.json")
    old = json.load(io.open(old_path, encoding="utf-8")) if os.path.exists(old_path) else {}
    for k, new in out.items():
        was = old.get(k, {})
        if was.get("for") == new["for"]:
            for part in ("meaning", "information"):
                for who, r in was.get(part, {}).items():
                    new[part].setdefault(who, r)
    write("readings.json", out)
    write("questions.json", {
        "entries": [{"question": a["q"], "lead": a["intro"], "quotations": a["quotes"], "belongs_to": a["part"]} for a in site["asks"]],
        "refuse": probes["refuse"], "out_of_scope": probes.get("none", []),
    })
    # A sentence the live site shows although the kit's rule would hold it is recorded as kept, so the pack says
    # what the site does. Where nobody wrote a reason down, the pack says that, and the review page asks for one.
    if os.path.isdir(os.path.join(PACK, "originals")) and any(f.endswith((".pdf", ".html")) for f in os.listdir(os.path.join(PACK, "originals"))):
        sys.path.insert(0, HERE)
        import kit
        _, entries = kit.run(PACK, offline=True, quiet=True)
        live = set(k for k in plain_pack["plain"] if k not in hold)
        more = sorted(e["key"] for e in entries if e["key"] in live and e["status"] == "held")
        for k in more:
            plain_pack["kept"][k] = "One of the two readers marked it and the other did not. The live site shows it, and no reason was written down when that was decided."
        write("plain.json", plain_pack)
        print("kept although the rule would hold them: %d with a stated reason, %d with none on record (%s)" % (len(KEPT), len(more), ", ".join(more)))
    else:
        print("no saved originals yet: run kit/kit.py on the pack once, then run this again so kept sentences are recorded")
    print("wrote %s: %d documents, %d quotations, %d simpler versions, %d readings, %d guide questions, %d questions to decline"
          % (os.path.relpath(PACK, ROOT), len(documents), len(court), len(plain) - sum(1 for k in plain if k.startswith("_")), len(out), len(site["asks"]), len(probes["refuse"])))


main()
