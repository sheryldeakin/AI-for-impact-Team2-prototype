# -*- coding: utf-8 -*-
"""Check and build the source register behind the tracker's "What is this?" buttons.

    python tracker_sources.py check     exit 1 on any fault
    python tracker_sources.py locate    print the nearest heading and printed page for each quote
    python tracker_sources.py build     write tracker-source-register.md from tracker_sources.json

The register is tracker_sources.json. A panel may only show words that are in it, and
the words in it must be in the court's own document, so `check` does three things:

1. every quote appears verbatim in the saved text of the document it cites;
2. every id used in the spec's stage and update tables exists, and the ids on each row of
   the spec are exactly the ids the register lists for that row;
3. every stage and update row has a source, or is listed under no_published_source.

Quotes are compared after one normalization, so a line break or a curly quote in the saved
text does not hide a match: runs of whitespace become one space and curly quotes become
straight. Nothing else is loosened, so a changed word fails.
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COURSE = os.path.abspath(os.path.join(HERE, ".."))
REGISTER = os.path.join(HERE, "tracker_sources.json")
SPEC = os.path.join(HERE, "tracker-prototype-design-spec.md")
OUT = os.path.join(HERE, "tracker-source-register.md")
STAGE_ROW = re.compile(r"^\| ([1-9])\. ")
UPDATE_HEAD = "### The smaller updates inside each stage"
ID = re.compile(r"\[(S\d{2}(?:, S\d{2})*)\]\s*\|?\s*$")


def norm(s):
    s = s.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip()


def load():
    with io.open(REGISTER, encoding="utf-8") as fh:
        return json.load(fh)


def text_of(reg, doc):
    path = os.path.join(COURSE, reg["documents"][doc]["file"].replace("/", os.sep))
    with io.open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def spec_rows():
    """Return {row key: [ids written on that row]} from the spec's two tables."""
    out, lines = {}, io.open(SPEC, encoding="utf-8").read().splitlines()
    in_updates, u = False, 0
    for line in lines:
        if line.startswith(UPDATE_HEAD):
            in_updates = True
            continue
        if line.startswith("**How the updates behave.**"):
            in_updates = False
        m = STAGE_ROW.match(line)
        if m and not in_updates:
            key = "T" + m.group(1)
            ids = ID.search(line.rstrip().rstrip("|").rstrip())
            out[key] = ids.group(1).split(", ") if ids else []
        elif in_updates and line.startswith("| ") and not line.startswith("| Stage |") and "---" not in line:
            u += 1
            ids = ID.search(line.rstrip().rstrip("|").rstrip())
            out["U%02d" % u] = ids.group(1).split(", ") if ids else []
    return out


def check():
    reg, faults = load(), []
    ids = {e["id"] for e in reg["entries"]}
    for e in reg["entries"]:
        body = norm(text_of(reg, e["doc"]))
        for q in e["quotes"]:
            if norm(q) not in body:
                faults.append("%s: quote not found in %s: %s" % (e["id"], reg["documents"][e["doc"]]["file"], q[:70]))
    want = {}
    for e in reg["entries"]:
        for r in e["rows"]:
            want.setdefault(r, set()).add(e["id"])
    none = {n["row"] for n in reg["no_published_source"]}
    have = spec_rows()
    keys = ["T%d" % i for i in range(1, 10)] + ["U%02d" % i for i in range(1, 28)]
    for k in keys:
        if k not in have:
            faults.append("%s: row not found in the spec" % k)
            continue
        if not want.get(k) and k not in none:
            faults.append("%s: no source in the register and not listed as having none" % k)
        if want.get(k) and k in none:
            faults.append("%s: listed as having no published source but also has one" % k)
        if set(have[k]) != want.get(k, set()):
            faults.append("%s: spec shows %s, register says %s" % (k, sorted(have[k]), sorted(want.get(k, set()))))
    extra = set(have) - set(keys)
    for k in sorted(extra):
        faults.append("%s: spec row beyond the 9 stages and 27 updates" % k)
    for e in reg["entries"]:
        if not e["rows"]:
            faults.append("%s: used by no row" % e["id"])
    spec_text = io.open(SPEC, encoding="utf-8").read()
    used = set()
    for group in re.findall(r"\[(S\d{2}(?:, S\d{2})*)\]", spec_text):
        used.update(group.split(", "))
    for sid in sorted(used - ids):
        faults.append("%s: written in the spec but not in the register" % sid)
    for sid in sorted(ids - used):
        faults.append("%s: in the register but written nowhere in the spec" % sid)
    for line in faults:
        print(line)
    print("%d entries, %d quotes, %d fault(s)" % (len(ids), sum(len(e["quotes"]) for e in reg["entries"]), len(faults)))
    return 1 if faults else 0


def locate():
    reg = load()
    for e in reg["entries"]:
        raw = text_of(reg, e["doc"])
        lines = raw.splitlines()
        for q in e["quotes"]:
            words = [re.escape(w) for w in norm(q).split(" ")]
            pat = r"\s+".join(words)
            pat = pat.replace('"', '["“”]').replace("'", "['‘’]")
            m = re.search(pat, raw)
            if not m:
                print("%s: NOT FOUND %s" % (e["id"], q[:60]))
                continue
            ln = max(0, min(len(raw[:m.start()].splitlines()), len(lines)) - 1)
            head = ""
            for n in range(ln, -1, -1):
                t = lines[n].strip()
                if re.match(r"^([A-Z]|[IVX]+|[0-9]+)\.\s+[A-Z]", t) and not t.endswith(".") and "...." not in t:
                    head = t[:80]
                    break
            page = ""
            for n in range(ln, min(ln + 80, len(lines))):
                if re.match(r"^\s*\d{1,3}\s*$", lines[n]):
                    page = lines[n].strip()
                    break
            print("%s  line %d  heading: %s  | page after: %s" % (e["id"], ln + 1, head, page))


def build():
    reg = load()
    names = {}
    for k in ["T%d" % i for i in range(1, 10)]:
        names[k] = "Stage " + k[1:]
    out = ["# Source register for the filing tracker",
           "",
           "Generated by `tracker_sources.py` from `tracker_sources.json`; do not edit by hand. Every quotation below was checked against the saved text of the document it cites.",
           "",
           "Each entry is what the \"What is this?\" button on a stage or update shows: the document and where in it, the link, the exact words, and what the source does not say.",
           ""]
    for e in reg["entries"]:
        d = reg["documents"][e["doc"]]
        out += ["## %s. %s" % (e["id"], e["topic"]), "",
                "**Document:** [%s](%s)" % (d["name"], d["url"]),
                "**Where:** %s" % e["where"], "",
                "**What it says:**", ""]
        out += ["> “" + q + "”" for q in e["quotes"]]
        out += ["", "**What it does not say:** " + e["limits"], "",
                "**Shown on:** " + ", ".join(e["rows"]), ""]
    out += ["## Rows with no published source", ""]
    out += ["- **%s:** %s" % (n["row"], n["note"]) for n in reg["no_published_source"]]
    out.append("")
    sys.path.insert(0, HERE)
    import safe_write
    safe_write.write(OUT, "\n".join(out), force="--force" in sys.argv)
    print("wrote", os.path.basename(OUT), len(reg["entries"]), "entries")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    if mode == "check":
        sys.exit(check())
    elif mode == "locate":
        locate()
    elif mode == "build":
        build()
    else:
        sys.exit(__doc__)
