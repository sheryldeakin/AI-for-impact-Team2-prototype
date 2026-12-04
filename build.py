"""Build indiana-filing.html from src/. Run from anywhere:  python -I build.py

Refuses to write the page unless every quotation it can show is in the court's own text:

  * the tracker register (31 entries) against the saved e-filing guide, Rule 88 and deskbook,
    by running the register's own check in sources/tracker/project;
  * every petition quotation against the form text in sources/court-forms.

A quote that is not found word for word stops the build and names it. Whitespace runs and
curly quotes are normalized on both sides; nothing else is loosened.

The text size setting (src/a11y.css, src/a11y-prefs.js) works because this build multiplies
every font size and line height the stylesheets give in px by the custom property --ts (see
scalable_text). The source CSS stays in plain px; at the default --ts of 1 nothing changes.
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


def plain_counts():
    """Figures for the page "How the simpler language is written and checked", read from the simpler versions
    (src/plain.json) and the saved results of the checks (sources/plain-check.json, written by
    tools/plain_verify.py), so no count on that page is typed. Refuses if a shown version has no saved check."""
    plain = json.loads(read(os.path.join(SRC, "plain.json")))
    check = json.loads(read(os.path.join(HERE, "sources", "plain-check.json")))
    drafts = json.loads(read(os.path.join(HERE, "sources", "plain-first-drafts.json")))
    hold = plain.get("_hold", [])
    shown = [k for k in plain if not k.startswith("_") and k not in hold]
    missing = [k for k in shown if k not in check]
    if missing:
        sys.exit("build refused: no saved check for the simpler version of " + ", ".join(missing) + ". Run tools/plain_verify.py.")
    rows = [check[k] for k in shown]

    def middle(vals):
        vals = sorted(vals)
        n = len(vals)
        return vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2

    def tally(who, verdict):
        return sum(1 for r in rows if r["readings"][who]["verdict"].lower() == verdict)

    out = {"PLAIN_SHOWN": len(shown), "PLAIN_HELD": len(hold), "PLAIN_HELD_MORE": len(hold) - 2, "PLAIN_ASIS": len(plain.get("_asis", [])),
           "PLAIN_REWORDED": len(drafts), "PLAIN_EASIER": sum(1 for r in rows if r["grade_plain"] < r["grade_court"]),
           "GRADE_COURT": "%.1f" % middle([r["grade_court"] for r in rows]), "GRADE_PLAIN": "%.1f" % middle([r["grade_plain"] for r in rows])}
    for mark, who in (("CODEX", "codex"), ("GEMMA", "local gemma3:27b")):
        for name, verdict in (("SAME", "same"), ("MINOR", "minor"), ("DIFF", "different")):
            out["%s_%s" % (mark, name)] = tally(who, verdict)

    # Every shown pair that either reader marked as a small difference or a different meaning, as table rows for
    # the page: the two sentences, then each reader's verdict and its own notes. A reading saved for an older
    # wording of either sentence is refused, so a note can never sit beside a sentence it was not written about.
    import hashlib
    court = {k: t for k, _, t in petition_quotes()}
    stale = [k for k in shown if check[k].get("sig") != hashlib.sha1((court[k] + "|" + plain[k]).encode("utf-8")).hexdigest()[:12]]
    if stale:
        sys.exit("build refused: the saved check is for an older wording of " + ", ".join(stale) + ". Run tools/plain_verify.py.")
    words = {"same": "Same meaning", "minor": "A small difference", "different": "A different meaning"}
    rank = {"different": 0, "minor": 1, "same": 2}

    def cell(s):
        return re.sub(r"\s+", " ", str(s).replace("|", "/").replace("*", "").replace("[", "(").replace("]", ")").replace("{", "(").replace("}", ")")).strip()

    def said(r):
        v = r["verdict"].lower()
        if v == "same":
            return words[v]
        notes = ["%s: %s" % (label, cell(r[f]).rstrip(".")) for f, label in (("adds", "Adds"), ("drops", "Drops"), ("changes", "Changes")) if cell(r[f]).lower().rstrip(".") != "none"]
        return "**%s.** %s" % (words[v], ". ".join(notes) + "." if notes else "No note given.")

    flagged = [k for k in shown if any(r["verdict"].lower() != "same" for r in check[k]["readings"].values())]
    flagged.sort(key=lambda k: (min(rank[r["verdict"].lower()] for r in check[k]["readings"].values()), shown.index(k)))
    lines = ["| The court's exact sentence | The simpler sentence | What Codex said | What Gemma 3 said |", "|---|---|---|---|"]
    for k in flagged:
        rd = check[k]["readings"]
        lines.append("| %s | %s | %s | %s |" % (cell(court[k]), cell(plain[k]), said(rd["codex"]), said(rd["local gemma3:27b"])))
    out["PLAIN_FLAGGED"] = len(flagged)
    out["PLAIN_FLAGGED_ROWS"] = "\n".join(lines)
    return out


def background_pages(fname="background.md", prefix="bg", label="Background", expect=3, checked="Last checked 17 November 2026.", fill=None):
    """A set of public reading pages from one Markdown file in src/: Background (background.md),
    The guide (guide.md) and the step-by-step guides (steps.md). Returns (links, side menu, pages) as HTML.
    `fill` maps {NAME} marks in the file to figures the build worked out, so a count is never typed.

    The file uses a small part of Markdown: '# ' starts a page, '## ' a section, then paragraphs,
    '- ' lists, tables, **bold** and [text](https://...) links. Also:
      ':: Name'             starts a column: the first in a section is the left one, the next the right
      '> words'             a pulled-out quotation, with '>> who said it' on the line after
      '+++ Title' ... '+++' a part the reader opens to see
      '![alt](shots/x.jpg) caption'   a picture from src/shots, embedded in the page
      '=> filer Words'      a button that opens the walkthrough (src/tour.js) for a petitioner; 'clerk' for court staff
    """
    import html

    def inline(s):
        s = html.escape(s, quote=False)
        s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
        # A page of this site's own, deployed beside this one (the explainer pages): opened in the same tab.
        s = re.sub(r"\[([^\]]+)\]\(([\w-]+\.html)\)", r'<a href="\2">\1</a>', s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
        if "](" in s or "**" in s or "[[" in s:
            raise SystemExit("background.md: a link or bold mark could not be read: " + s[:80])
        return s

    def blocks(lines):
        out, i, col = [], 0, None

        def close():
            nonlocal col
            if col:
                out.append("</div>" + ("</div>" if col == "adds" else ""))
            col = None

        while i < len(lines):
            ln = lines[i]
            if not ln.strip():
                i += 1
            elif ln.startswith("|"):
                rows = []
                while i < len(lines) and lines[i].startswith("|"):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                    i += 1
                head, body = rows[0], rows[2:]
                t = '<div class="bg-table" tabindex="0" role="region" aria-label="Comparison table, scrolls sideways on a small screen"><table><thead><tr>' + "".join("<th scope=\"col\">%s</th>" % inline(c) for c in head) + "</tr></thead><tbody>"
                for r in body:
                    t += "<tr>" + "".join(("<th scope=\"row\">%s</th>" if k == 0 else "<td>%s</td>") % inline(c) for k, c in enumerate(r)) + "</tr>"
                out.append(t + "</tbody></table></div>")
            elif ln.startswith("- "):
                items = []
                while i < len(lines) and lines[i].startswith("- "):
                    items.append("<li>%s</li>" % inline(lines[i][2:].strip()))
                    i += 1
                out.append("<ul>" + "".join(items) + "</ul>")
            elif ln.startswith(":: "):
                name = ln[3:].strip()
                if col == "today":
                    out.append('</div><div class="bg-adds">')
                    col = "adds"
                else:
                    close()
                    out.append('<div class="bg-pair"><div class="bg-today">')
                    col = "today"
                out.append('<h3 class="bg-col">%s</h3>' % inline(name))
                i += 1
            elif ln.startswith(">"):
                quote, who = [], []
                while i < len(lines) and lines[i].startswith(">"):
                    (who if lines[i].startswith(">>") else quote).append(lines[i].lstrip(">").strip())
                    i += 1
                out.append('<figure class="bg-quote"><blockquote><p>“%s”</p></blockquote><figcaption>%s</figcaption></figure>' % (inline(" ".join(quote)), inline(" ".join(who))))
            elif ln.startswith("+++ "):
                inner, i = [], i + 1
                while i < len(lines) and lines[i].strip() != "+++":
                    inner.append(lines[i])
                    i += 1
                i += 1
                out.append('<details class="bg-more"><summary>%s</summary>%s</details>' % (inline(ln[4:].strip()), blocks(inner)))
            elif ln.startswith("=> "):
                m = re.match(r"=> (filer|clerk) (.+)$", ln)
                if not m:
                    raise SystemExit(fname + ": a walkthrough line could not be read: " + ln[:80])
                out.append('<p class="bg-tour"><a class="btn" href="?tour=%s">%s</a></p>' % (m.group(1), inline(m.group(2).strip())))
                i += 1
            elif ln.startswith("!["):
                m = re.match(r"!\[([^\]]+)\]\(([\w./-]+)\)\s*(.*)$", ln)
                if not m:
                    raise SystemExit("background.md: a picture line could not be read: " + ln[:80])
                import base64
                data = base64.b64encode(open(os.path.join(SRC, m.group(2).replace("/", os.sep)), "rb").read()).decode("ascii")
                out.append('<figure class="bg-shot"><img src="data:image/jpeg;base64,%s" alt="%s" width="960" height="570"><figcaption>%s</figcaption></figure>'
                           % (data, html.escape(m.group(1)), inline(m.group(3))))
                i += 1
            else:
                raw = ln.strip()
                who = re.match(r"\*\*Who uses it:\*\*\s*(.+)$", raw)
                src = re.match(r"(.*?)\s*\(((?:\[[^\]]+\]\(https?://[^)\s]+\)[;,]?\s*(?:and\s+)?)+)\)$", raw)
                if who:
                    rest = who.group(1)
                    out.append('<p class="bg-who"><span class="micro">Who uses it</span><span>%s</span></p>' % inline(rest[0].upper() + rest[1:]))
                elif src and src.group(1):
                    links = re.findall(r"\[[^\]]+\]\(https?://[^)\s]+\)", src.group(2))
                    out.append("<p>%s</p>" % inline(src.group(1)))
                    out.append('<p class="bg-src">%s</p>' % " · ".join(inline(l) for l in links))
                else:
                    out.append("<p>%s</p>" % inline(raw))
                i += 1
        close()
        return "".join(out)

    text = read(os.path.join(SRC, fname))
    for k, v in (fill or {}).items():
        text = text.replace("{" + k + "}", str(v))
    if re.search(r"\{[A-Z_]+\}", text):
        raise SystemExit(fname + ": a {NAME} mark was not filled: " + re.search(r"\{[A-Z_]+\}", text).group(0))
    # Background keeps its own attribute; the other sets say which set and which page.
    def pick(n):
        return 'data-bg="%d"' % n if prefix == "bg" else 'data-doc="%s" data-n="%d"' % (prefix, n)
    pages, links, nav = [], [], []
    chunks = re.split(r"(?m)^# ", text)[1:]
    for n, chunk in enumerate(chunks):
        lines = chunk.splitlines()
        title, rest = lines[0].strip(), "\n".join(lines[1:])
        secs = re.split(r"(?m)^## ", rest)
        body = '<div class="bg-intro">%s</div>' % blocks(secs[0].splitlines())
        subs = []
        for k, sec in enumerate(secs[1:]):
            sl = sec.splitlines()
            inner = blocks(sl[1:])
            # A section with a picture sets its text beside the picture.
            shot = re.search(r'<figure class="bg-shot">.*?</figure>', inner, re.S)
            head = "<h2>%s</h2>" % inline(sl[0].strip())
            if shot:
                inner = '<div class="bg-txt">%s%s</div>%s' % (head, inner.replace(shot.group(0), ""), shot.group(0))
            else:
                inner = head + inner
            body += '<section class="bg-sec%s" id="%s-%d-s%d">%s</section>' % (" has-shot" if shot else "", prefix, n, k, inner)
            subs.append('<li><button type="button" data-bgsec="%s-%d-s%d">%s</button></li>' % (prefix, n, k, inline(sl[0].strip())))
        links.append('<button type="button" %s><span>%s</span><span aria-hidden="true">→</span></button>' % (pick(n), inline(title)))
        nav.append('<li><button type="button" %s>%s</button><ul class="bg-subs" hidden>%s</ul></li>' % (pick(n), inline(title), "".join(subs)))
        pages.append('<article class="bg-page" id="%s-%d" hidden><p class="eyebrow">%s · %d of %d</p><h1>%s</h1>%s<p class="bg-date">%s</p></article>'
                     % (prefix, n, label, n + 1, len(chunks), inline(title), body, checked))
    if len(pages) != expect:
        raise SystemExit("%s: expected %d pages, found %d" % (fname, expect, len(pages)))
    return "".join(links), "<ul>" + "".join(nav) + "</ul>", "".join(pages)


def scalable_text(css):
    """Multiply each px font size and line height by --ts, the text size setting.
    font-size:15px becomes font-size:calc((15px) * var(--ts,1)); clamp() and the font shorthand
    are wrapped the same way. Values with no px (inherit, 1.5, 0) are left alone."""
    def wrap(m):
        prop, val, imp = m.group(1), m.group(2).strip(), m.group(3) or ""
        if "px" not in val:
            return m.group(0)
        return "%s:calc((%s) * var(--ts,1))%s" % (prop, val, imp)
    css = re.sub(r"(?<![\w-])(font-size|line-height):([^;}!]+)(!important)?", wrap, css)
    return re.sub(r"(?<![\w-])font:(\d+(?:\.\d+)?px)/(\d+(?:\.\d+)?px)",
                  lambda m: "font:calc(%s * var(--ts,1))/calc(%s * var(--ts,1))" % (m.group(1), m.group(2)), css)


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
        "\nreturn {STAGES:STAGES,SHOWN_STAGES:SHOWN_STAGES,SUBHEADS:SUBHEADS,shownStage:shownStage,UPDATES:UPDATES,UP:UP,ROWNAME:ROWNAME,SCEN:SCEN};\n})();\n"
    parts = [read(os.path.join(SRC, "petition-data.js")), read(os.path.join(SRC, "tracker-asks.js")), tracker_data]
    lookup = read(os.path.join(SRC, "tracker-lookup.json"))
    parts.append("window.TRACKER_LOOKUP = " + json.dumps(json.loads(lookup), ensure_ascii=False) + ";")
    messages = json.loads(read(os.path.join(SRC, "messages.json")))
    parts.append("window.MESSAGES = " + json.dumps(messages, ensure_ascii=False) + ";")
    parts.append("window.ICONS = " + json.dumps(petition_icons()) + ";")
    parts.append(read(os.path.join(SRC, "clerk-asks.js")))
    parts.append("window.DASH_SAMPLE = " + json.dumps(json.loads(read(os.path.join(SRC, "dashboard-sample.json"))), ensure_ascii=False) + ";")
    # The court portal's own longer lists (suffix, title, kind of mark, case type), from the saved portal file.
    portal = json.loads(read(os.path.join(HERE, "sources", "portal", "dropdowns-PO_0100.json")))["lists"]
    parts.append("window.PORTAL_LISTS = " + json.dumps({k: portal[k] for k in ("Suffix", "NameTitles", "Extensions", "CaseTypes")}, ensure_ascii=False) + ";")
    # Each county's courts, from the court directory; a list read off the portal itself replaces the directory's.
    courts = json.loads(read(os.path.join(HERE, "sources", "court-directory", "courts-by-county.json")))
    parts.append("window.COURTS_BY_COUNTY = " + json.dumps(dict(courts["counties"], **courts["seen_on_portal"]), ensure_ascii=False) + ";")
    # The Supabase library, pinned in package.json and copied in so the page loads nothing from elsewhere.
    supa = os.path.join(HERE, "node_modules", "@supabase", "supabase-js", "dist", "umd", "supabase.js")
    if not os.path.exists(supa):
        sys.exit("build refused: the Supabase library is missing. Run npm install in the project folder.")
    parts.append(read(supa))
    # The database the clerk queue reads. The anon key is meant to be public; the database's access rules protect the data.
    cfg = json.loads(read(os.path.join(SRC, "supabase-config.json")))
    if set(cfg) != {"url", "anonKey"} or "service_role" in json.dumps(cfg):
        sys.exit("build refused: src/supabase-config.json must hold only url and anonKey (never the service key)")
    parts.append("window.DB_CONFIG = " + json.dumps(cfg) + ";")
    # A simpler version of each court quotation, written ahead of time; the switch in the section bar shows it or the exact words.
    parts.append("window.PLAIN = " + read(os.path.join(SRC, "plain.json")) + ";")
    for name in ("guide.js", "terms.js", "catalog.js", "inputs.js", "twoways.js", "prepare.js", "tracker.js", "filing.js", "clerk.js", "metrics.js", "dashboard.js", "queue.js", "results.js", "demo-levels.js", "app.js", "tour.js", "a11y.js"):
        parts.append(read(os.path.join(SRC, name)))
    style = scalable_text("\n".join(read(os.path.join(SRC, n)) for n in ("style.css", "prepare.css", "system.css", "a11y.css")))
    page = read(os.path.join(SRC, "shell.html"))
    page = page.replace("__STYLE__", style).replace("__SCRIPTS__", "\n".join(parts).replace("</script", "<\\/script"))
    # The accessibility settings are put on the page from <head>, before anything is drawn.
    page = page.replace("__PREFS__", read(os.path.join(SRC, "a11y-prefs.js")).replace("</script", "<\\/script"))
    page = page.replace("__REG__", json.dumps(reg, ensure_ascii=False).replace("</", "<\\/"))
    page = page.replace("__PETURLS__", json.dumps(urls))
    bg_links, bg_nav, bg_pages = background_pages()
    page = page.replace("__BG_LINKS__", bg_links).replace("__BG_NAV__", bg_nav).replace("__BG_PAGES__", bg_pages)
    counts = {"QUOTES": len(quotes), "TERMS": n_terms, "REGISTER": len(reg["entries"])}
    counts.update(plain_counts())
    gd_links, gd_nav, gd_pages = background_pages("guide.md", "gd", "Court forms and the interactive guide", 4, "Last checked 3 December 2026.", counts)
    page = page.replace("__GD_LINKS__", gd_links).replace("__GD_NAV__", gd_nav).replace("__GD_PAGES__", gd_pages)
    rs_links, rs_nav, rs_pages = background_pages("resources.md", "rs", "Resources", 1, "Links last checked 20 November 2026.")
    page = page.replace("__RS_NAV__", rs_nav).replace("__RS_PAGES__", rs_pages)
    st_links, st_nav, st_pages = background_pages("steps.md", "st", "Step by step", 2, "Screens captured 20 November 2026 from this site, with made-up data.")
    page = page.replace("__ST_LINKS__", st_links).replace("__ST_NAV__", st_nav).replace("__ST_PAGES__", st_pages)
    import base64
    logo = open(os.path.join(SRC, "logo.png"), "rb").read()
    if logo[:8] != b"\x89PNG\r\n\x1a\n" or b"c2pa" in logo or b"jumb" in logo:
        sys.exit("build refused: src/logo.png is not a plain PNG, or it carries a content-credentials block")
    page = page.replace("__LOGO__", "data:image/png;base64," + base64.b64encode(logo).decode("ascii"))
    # The panel beside each page is called the interactive guide, never a chatbot or an assistant.
    banned = sorted(set(m.group(0).lower() for m in re.finditer(r"chat ?bot|virtual assistant|\bhelpers?\b", re.sub(r"<script[\s\S]*?</script>", "", page), re.I)))
    if banned:
        sys.exit("build refused: the page uses a word it must not (the guide is the interactive guide, and people who are not lawyers are non-lawyers): " + ", ".join(banned))
    left = sorted(set(re.findall(r"__[A-Z_]{3,}__", page)))
    if left:
        sys.exit("build refused: unfilled placeholders " + ", ".join(left))
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    print("wrote", os.path.basename(OUT), len(page), "bytes")


if __name__ == "__main__":
    main()
