"""Build indiana-filing.html from src/. Run from anywhere:  python -I build.py

Refuses to write the page unless every quotation it can show is in the court's own text:

  * the tracker register (31 entries) against the saved e-filing guide, Rule 88 and deskbook,
    by running the register's own check in sources/tracker/project;
  * every petition quotation against the form text in sources/court-forms.

A quote that is not found word for word stops the build and names it. Whitespace runs and
curly quotes are normalized on both sides; nothing else is loosened.
"""
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
SOURCES = os.path.join(HERE, "sources")
PET_DOCS = os.path.join(SOURCES, "court-forms")
ILLUSTRATIONS = os.path.join(SOURCES, "illustrations")
# The tracker's register, its checker, the spec it reads and the three saved court texts.
TRACKER_PROJECT = os.path.join(SOURCES, "tracker", "project")
OUT = os.path.join(HERE, "indiana-filing.html")

PET_FILES = {
    "po0100": "PO-0100-petition.txt",
    "po0102": "PO-0102-instructions.txt",
    "po0104": "PO-0104-confidential-form.txt",
    "pnw0102": "PNW-0102.txt",
}


def read(p):
    with io.open(p, encoding="utf-8") as fh:
        return fh.read()


def read_doc(p):
    """Court texts saved from PDFs are sometimes Windows-1252; try UTF-8 first."""
    raw = open(p, "rb").read()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def norm(s):
    s = s.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip()


def petition_quotes():
    """Return [(key, doc, text)] read out of petition-data.js without running it."""
    js = read(os.path.join(SRC, "petition-data.js"))
    m = re.search(r"const QUOTES = \{(.*?)\n  \};", js, re.S)
    out = []
    for line in m.group(1).splitlines():
        mm = re.match(r"\s*(\w+):\s*q\((\d+|null),\s*'((?:[^'\\]|\\.)*)'(?:,\s*'(\w+)')?\)", line)
        if mm:
            out.append((mm.group(1), mm.group(4) or "po0102", mm.group(3).replace("\\'", "'")))
    return out


def check_petition():
    bodies = {k: norm(read_doc(os.path.join(PET_DOCS, v))) for k, v in PET_FILES.items()}
    # The Indiana Judicial Branch glossary, saved as text on the date written at the top of the file.
    bodies["glossary"] = norm(read(os.path.join(HERE, "sources", "indiana-glossary.txt")))
    quotes = petition_quotes()
    faults = ["petition quote %s not found in %s: %s" % (k, d, t[:70]) for k, d, t in quotes if norm(t) not in bodies[d]]
    # The Address Confidentiality Program contact details printed on the public mailing address step.
    for doc, text in (("po0102", "(317) 232-4747"), ("po0100", "confidential@atg.state.in.us")):
        if norm(text).lower() not in bodies[doc].lower():
            faults.append("contact detail not found in %s: %s" % (doc, text))
    return quotes, faults


def check_terms(quotes):
    """Every quotation key a defined word points at must be a quotation the petition table holds,
    which check_petition has already matched word for word against the court's text."""
    have = {k for k, _, _ in quotes}
    js = read(os.path.join(SRC, "terms.js"))
    faults = []
    ids = re.findall(r'\{ id: "([^"]+)"', js)
    if len(ids) != len(set(ids)):
        faults.append("terms.js: a term id appears twice")
    for m in re.finditer(r'\{ id: "([^"]+)".*?keys: \[([^\]]*)\]', js):
        for k in re.findall(r'"(\w+)"', m.group(2)):
            if k not in have:
                faults.append("terms.js: term %r points at quotation %r, which petition-data.js does not hold" % (m.group(1), k))
    return len(ids), faults


def check_register():
    r = subprocess.run([sys.executable, "-I", os.path.join(TRACKER_PROJECT, "tracker_sources.py"), "check"], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:]


def check_lookup(reg):
    """Each row's first answer must be words copied from a quotation the register holds for that row."""
    answers = json.loads(read(os.path.join(SRC, "tracker-lookup.json")))["answers"]
    by, quotes = {}, {}
    for e in reg["entries"]:
        quotes[e["id"]] = [norm(q) for q in e["quotes"]]
        for row in e["rows"]:
            by.setdefault(row, set()).add(e["id"])
    faults = []
    for row in by:
        if not row.startswith("P") and row not in answers:
            faults.append("tracker-lookup.json has no answer for row " + row)
    for row, items in answers.items():
        if not items:
            faults.append("tracker-lookup.json: row %s has an empty answer list" % row)
        for it in items:
            if it["id"] not in by.get(row, set()):
                faults.append("tracker-lookup.json: %s is not a source for row %s in the register" % (it["id"], row))
            elif not any(norm(it["quote"]) in q for q in quotes[it["id"]]):
                faults.append("tracker-lookup.json: row %s excerpt is not inside a %s quotation: %s" % (row, it["id"], it["quote"][:60]))
    return faults


def petition_icons():
    """The petition's step and option illustrations, from its own asset map, as data URIs."""
    import base64
    src = ILLUSTRATIONS
    amap = json.loads(read(os.path.join(src, "asset-map.json")))
    boxes_path = os.path.join(HERE, "src", "icon-boxes.json")
    boxes = json.loads(read(boxes_path)) if os.path.exists(boxes_path) else {}
    out = {}
    for key, rel in amap.items():
        if key.startswith("ic-") and key not in ("ic-guide", "ic-send"):
            svg = read(os.path.join(src, rel))
            # The page carries the drawing only: no embedded metadata block and no namespace for one.
            svg = re.sub(r"<metadata>.*?</metadata>", "", svg, flags=re.S)
            svg = re.sub(r'\s+xmlns:\w+="[^"]*"', "", svg)
            # Each picture is cropped to what it draws (tools/icon_boxes.py) and its line ends are rounded.
            if key in boxes:
                svg = re.sub(r'viewBox="[^"]*"', 'viewBox="%s"' % boxes[key], svg, count=1)
            svg = svg.replace('stroke-linejoin="miter"', 'stroke-linejoin="round"').replace('stroke-linecap="square"', 'stroke-linecap="round"')
            if "metadata" in svg or "c2pa" in svg:
                raise SystemExit("an illustration still carries a metadata block: " + key)
            out[key] = "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return out


def main():
    quotes, faults = check_petition()
    print("petition quotations: %d, %d not found" % (len(quotes), len(faults)))
    n_terms, term_faults = check_terms(quotes)
    print("defined words: %d, %d faults" % (n_terms, len(term_faults)))
    faults.extend(term_faults)
    code, tail = check_register()
    print("tracker register:", " ".join(tail))
    registry_copy = read(os.path.join(TRACKER_PROJECT, "tracker_sources.json"))
    if code:
        faults.append("tracker_sources.py check failed")
    faults.extend(check_lookup(json.loads(registry_copy)))
    if faults:
        print("\n".join(faults))
        sys.exit("build refused: nothing written")

    reg = json.loads(registry_copy)
    urls = json.loads(read(os.path.join(SRC, "petition-sources.json")))
    tracker_data = "window.TRACKER_DATA = (function(){\n" + read(os.path.join(SRC, "tracker-data.js")) + \
        "\nreturn {STAGES:STAGES,UPDATES:UPDATES,UP:UP,ROWNAME:ROWNAME,SCEN:SCEN};\n})();\n"
    parts = [read(os.path.join(SRC, "petition-data.js")), read(os.path.join(SRC, "tracker-asks.js")), tracker_data]
    lookup = read(os.path.join(SRC, "tracker-lookup.json"))
    parts.append("window.TRACKER_LOOKUP = " + json.dumps(json.loads(lookup), ensure_ascii=False) + ";")
    messages = json.loads(read(os.path.join(SRC, "messages.json")))
    parts.append("window.MESSAGES = " + json.dumps(messages, ensure_ascii=False) + ";")
    parts.append("window.ICONS = " + json.dumps(petition_icons()) + ";")
    parts.append(read(os.path.join(SRC, "clerk-asks.js")))
    for name in ("guide.js", "terms.js", "catalog.js", "prepare.js", "tracker.js", "filing.js", "clerk.js", "app.js"):
        parts.append(read(os.path.join(SRC, name)))
    style = read(os.path.join(SRC, "style.css")) + "\n" + read(os.path.join(SRC, "prepare.css"))
    page = read(os.path.join(SRC, "shell.html"))
    page = page.replace("__STYLE__", style).replace("__SCRIPTS__", "\n".join(parts).replace("</script", "<\\/script"))
    page = page.replace("__REG__", json.dumps(reg, ensure_ascii=False).replace("</", "<\\/"))
    page = page.replace("__PETURLS__", json.dumps(urls))
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    print("wrote", os.path.basename(OUT), len(page), "bytes")


if __name__ == "__main__":
    main()
