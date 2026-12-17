"""Step 0 of the court text kit: find every source for a process from its name.

    python -I kit/find.py kit/packs/<name>            read the court's site, then write sources.json
    python -I kit/find.py kit/packs/<name> --offline  use the pages and texts already saved in the pack

What it does, in order:
  1. reads the court site's published list of pages and keeps the ones whose address names the process
  2. follows those pages' links one step, inside the court's site, and keeps a page whose heading names the process
  3. lists every PDF those pages link to, with the form number and title the court's own table gives it
  4. saves each PDF's text and searches it for the numbers of other forms
  5. proposes what each document is for (the filer fills it in, the filer reads it, someone else does, another process)
  6. records every outside site the court's pages about the process link to

It writes sources.json and index/ and found/ in the pack, and out/resources.json. It decides nothing for the team:
a line in pack.json's "sources_decisions" wins over every rule here, and the review page shows the whole list.
It reads public pages only, obeys each site's robots file, and waits between requests.
"""
import hashlib
import html
import io
import os
import re
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as kit  # noqa: E402  fetch, convert, load, save, Refused

SMALL_WORDS = {"ask", "for", "an", "a", "the", "to", "of", "get", "getting", "file", "filing", "request", "and", "in"}
FILLS, READS = "the filer fills it in", "the filer reads it"
ON = (FILLS, READS)

# The first rule whose pattern is in the title gives the proposal. A pack may put its own rules in front of these.
ROLE_RULES = [
    (r"\bclerk\b", "court staff use it", "the title addresses the clerk"),
    (r"\brespondent", "the other party fills it in", "the title names the respondent"),
    (r"return of service|proof of .*service|^notice to\b|^order to appear|^order\b",
     "the court or an officer fills it in", "the title is a notice, an order or a record of service"),
    (r"on behalf of", "a different filer", "it is filed for someone else, and this pack is for %(who)s"),
    (r"dismiss|reinstate|modify|extend|contempt|foreign",
     "a later step", "it is used after a petition or an order exists"),
    (r"^instructions", READS, "the title says instructions"),
    (r"^petition|confidential|cover sheet|notice of exclusion", FILLS, "the title is a petition or a form that goes with one"),
]
NO_NUMBER = ("background, not a form", "the court's list gives it no form number")
UNSORTED = ("not sorted", "no rule fits the title; the team decides")


def stems(process):
    """The words of a process name that an address or a heading must carry: 'Ask for an order for protection'
    gives ['order', 'protect']."""
    out = []
    for w in re.findall(r"[a-z]+", process.lower()):
        if w in SMALL_WORDS:
            continue
        w = re.sub(r"(ion|ions|ive|ing|s)$", "", w)
        if w not in out:
            out.append(w)
    return sorted(out)


def names_it(text, st):
    t = text.lower()
    return all(s in t for s in st)


def slug(url):
    p = urllib.parse.urlsplit(url)
    return re.sub(r"[^a-z0-9]+", "-", (p.netloc.replace("www.", "") + p.path).lower()).strip("-")[:90]


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def main_part(t):
    m = re.search(r"(?is)<main\b.*?</main>", t)
    return m.group(0) if m else t


def heading(t):
    m = re.search(r"(?is)<h1\b[^>]*>(.*?)</h1>", t)
    return clean(m.group(1)) if m else ""


def links(t, base):
    """[(address, link text)] in the main part of a page, in page order."""
    out = []
    for href, text in re.findall(r'(?is)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', main_part(t)):
        href = html.unescape(href).strip()
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        out.append((urllib.parse.urljoin(base, href), clean(text)))
    return out


def is_pdf(url):
    return urllib.parse.urlsplit(url).path.lower().endswith(".pdf")


def documents_on(t, base):
    """Every PDF a page links to: {url, number, title, section}. In a table the court's own first two cells are the
    form number and the title; elsewhere the title is the link's text."""
    body = main_part(t)
    out, seen, section = [], set(), ""
    for m in re.finditer(r"(?is)<(h[2-4])\b[^>]*>(.*?)</\1>|<tr\b[^>]*>(.*?)</tr>", body):
        if m.group(1):
            section = clean(m.group(2))
            continue
        row = m.group(3)
        pdfs = [urllib.parse.urljoin(base, html.unescape(h)) for h in re.findall(r'(?is)href="([^"]+)"', row)]
        pdfs = [u for u in pdfs if is_pdf(u)]
        cells = [clean(c) for c in re.findall(r"(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>", row)]
        if not pdfs or len(cells) < 2:
            continue
        numbered = bool(re.match(r"^[A-Z]{1,5}-?\d{2,5}$", cells[0]))
        number = cells[0] if numbered else ""
        title = cells[1] if (numbered or cells[0].lower() in ("n/a", "")) else cells[0]
        seen.add(pdfs[0])
        out.append({"url": pdfs[0], "number": number, "title": title, "section": section})
    for url, text in links(t, base):
        if is_pdf(url) and url not in seen:
            seen.add(url)
            out.append({"url": url, "number": "", "title": re.sub(r"\s*\|.*$", "", text), "section": ""})
    return out


def doc_id(d):
    if d["number"]:
        return re.sub(r"[^a-z0-9]", "", d["number"].lower())
    name = os.path.basename(urllib.parse.urlsplit(d["url"]).path)
    return re.sub(r"[^a-z0-9]+", "-", os.path.splitext(name)[0].lower()).strip("-")


def family(number):
    return re.match(r"[A-Z]+", number).group(0) if number else ""


def propose(d, families, pack):
    """(role, reason, rule) for one document."""
    title = d["title"]
    if d["number"] and family(d["number"]) not in families:
        return ("a different process", "no %s form on the court's list has the process in its title" % family(d["number"]), "family")
    if not d["number"]:
        # A guide with no form number may still be something the filer reads. No rule can tell, so the team is asked.
        if re.search(r"^(instructions|how to|guide)\b", title, re.I):
            return ("not sorted", "it is a guide with no form number; the team decides whether the filer reads it", "guide")
        if not d["section"]:
            return NO_NUMBER + ("no number",)
    # A numbered form, or a document the court lists in a table of forms.
    for pat, role, why in [tuple(r) for r in pack.get("role_rules", [])] + ROLE_RULES:
        if re.search(pat, title, re.I):
            return (role, why % {"who": pack.get("who", "the filer")}, pat)
    if not d["number"]:
        return NO_NUMBER + ("no number",)
    return UNSORTED + ("",)


class Reader:
    """Reads a page or a file once, politely, and keeps what the site served. Offline it reads the saved copy."""

    def __init__(self, pack_dir, offline):
        self.dir, self.offline, self.last, self.log = pack_dir, offline, {}, []
        for sub in ("index", "found"):
            os.makedirs(os.path.join(pack_dir, sub), exist_ok=True)

    def _get(self, url):
        site = urllib.parse.urlsplit(url).netloc
        gap = kit.WAIT - (time.time() - self.last.get(site, 0))
        if gap > 0:
            time.sleep(gap)
        try:
            return kit.fetch(url)
        finally:
            self.last[site] = time.time()

    def page(self, url):
        """The text of a web page, or None with the reason logged."""
        path = os.path.join(self.dir, "index", slug(url) + ".html")
        try:
            if self.offline:
                if not os.path.exists(path):
                    raise kit.Refused("not saved in index/")
                raw = open(path, "rb").read()
            else:
                raw = self._get(url)
                open(path, "wb").write(raw)
            return raw.decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001  refused, or the network
            self.log.append((url, str(e)))
            return None

    def pdf_text(self, did, url):
        """({pages, sha256, bytes} or None, reason). The text is kept in found/<id>.txt; the PDF itself is not."""
        path = os.path.join(self.dir, "found", did + ".txt")
        try:
            if self.offline:
                if not os.path.exists(path):
                    raise kit.Refused("not saved in found/")
                t = io.open(path, encoding="utf-8").read()
                head = dict(re.findall(r"(?m)^# (\w+): (.*)$", t[:600]))
                pp = [p.split("]\n", 1)[1] if "]\n" in p else p for p in t.split("\n\f[page ")[1:]]
                return {"pages": pp, "sha256": head.get("sha256", ""), "bytes": int(head.get("bytes", 0))}, ""
            raw = self._get(url)
            kind, pp = kit.convert(raw)
            if kind != "pdf":
                raise kit.Refused("the address did not return a PDF")
            sha = hashlib.sha256(raw).hexdigest()
            with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("# source: %s\n# sha256: %s\n# bytes: %d\n# pages: %d\n" % (url, sha, len(raw), len(pp)))
                for i, p in enumerate(pp):
                    fh.write("\n\f[page %d]\n%s\n" % (i + 1, p))
            return {"pages": pp, "sha256": sha, "bytes": len(raw)}, ""
        except Exception as e:  # noqa: BLE001
            return None, str(e)


def site_pages(reader, site):
    """Every address in the site's published list of pages. Offline, the matches saved by the last run."""
    saved = os.path.join(reader.dir, "index", "site-list.json")
    if reader.offline:
        return kit.load(saved, {"matches": []})["matches"], kit.load(saved, {}).get("count", 0)
    robots = reader._get(urllib.parse.urljoin(site, "/robots.txt")).decode("utf-8", "replace")
    maps = re.findall(r"(?im)^sitemap:\s*(\S+)", robots) or [urllib.parse.urljoin(site, "/sitemap.xml")]
    locs, todo = [], list(maps)
    while todo and len(todo) < 60:
        xml = reader._get(todo.pop(0)).decode("utf-8", "replace")
        found = [html.unescape(u) for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)]
        if "<sitemapindex" in xml:
            todo += found
        else:
            locs += found
    return locs, len(locs)


def find(pack_dir, offline=False, quiet=False):
    pack = kit.load(os.path.join(pack_dir, "pack.json"))
    cfg = pack.get("find") or {}
    if not cfg.get("site"):
        raise SystemExit("pack.json needs \"find\": {\"site\": the court's site, \"under\": the part of it that is the court's}")
    st = stems(pack["process"])
    site, under = cfg["site"].rstrip("/"), cfg.get("under", "/")
    reader = Reader(pack_dir, offline)

    def inside(url):
        p = urllib.parse.urlsplit(url)
        return p.netloc == urllib.parse.urlsplit(site).netloc and p.path.startswith(under)

    def same(url):
        return url.split("#")[0].rstrip("/")

    # 1. the court's own list of pages
    locs, count = site_pages(reader, site)
    starts = sorted({same(u) for u in locs if inside(u) and names_it(urllib.parse.urlsplit(u).path, st)})
    if not offline:
        kit.save(os.path.join(pack_dir, "index", "site-list.json"), {"site": site, "count": count, "matches": starts})

    # 2. those pages, and one step along their links inside the court's site
    pages, how = {}, {}
    for u in starts:
        t = reader.page(u)
        if t:
            pages[u], how[u] = t, "the court site's list of pages (its address names the process)"
    for u in list(pages):
        for target, text in links(pages[u], u):
            target = same(target)
            if target in pages or not inside(target) or is_pdf(target) or re.search(r"\.(docx?|xlsx?|zip)$", target, re.I):
                continue
            t = reader.page(target)
            if t and names_it(heading(t), st):
                pages[target], how[target] = t, "linked from %s as \"%s\" (its heading names the process)" % (u, text)

    # 3. every PDF those pages link to
    docs = {}
    for u, t in pages.items():
        for d in documents_on(t, u):
            did = doc_id(d)
            if did in docs:
                if u not in docs[did]["listed_on"]:
                    docs[did]["listed_on"].append(u)
                continue
            docs[did] = dict(d, id=did, listed_on=[u])
    families = sorted({family(d["number"]) for d in docs.values() if d["number"] and names_it(d["title"], st)})

    # 4. each PDF's text, and the form numbers it names
    numbers = {d["number"]: did for did, d in docs.items() if d["number"]}
    fams = sorted({family(n) for n in numbers})
    named_pat = re.compile(r"\b(%s)[- ]?0*(\d{2,4})\b" % "|".join(fams)) if fams else None
    width = {family(n): len(re.sub(r"\D", "", n)) for n in numbers}
    missing = {}
    for did, d in docs.items():
        got, why = reader.pdf_text(did, d["url"])
        d["read"] = bool(got)
        d["names"] = []
        if not got:
            d["not_read"] = why
            continue
        d.update(pages=len(got["pages"]), sha256=got["sha256"], bytes=got["bytes"])
        if named_pat and d["number"]:
            for fam, num in named_pat.findall("\n".join(got["pages"])):
                n = "%s-%s" % (fam, num.zfill(width[fam]))
                if n == d["number"] or n in d["names"]:
                    continue
                d["names"].append(n)
                if n not in numbers:
                    missing.setdefault(n, []).append(d["number"])
    # The same file under two addresses is one document. The copy the court's table numbers is the one kept.
    by_sha = {}
    for did in sorted(docs, key=lambda k: (not docs[k]["number"], k)):
        sha = docs[did].get("sha256")
        if not sha:
            continue
        if sha in by_sha:
            keep = docs[by_sha[sha]]
            keep["listed_on"] += [u for u in docs[did]["listed_on"] if u not in keep["listed_on"]]
            keep.setdefault("also_at", []).append(docs[did]["url"])
            del docs[did]
        else:
            by_sha[sha] = did
    page_names = {}
    if named_pat:
        for u, t in pages.items():
            for fam, num in named_pat.findall(clean(main_part(t))):
                n = "%s-%s" % (fam, num.zfill(width[fam]))
                if n not in numbers:
                    missing.setdefault(n, []).append(u)
                page_names.setdefault(n, set()).add(u)

    # 5. what each one is for
    decisions = pack.get("sources_decisions", {})
    used = {re.sub(r"[^a-z0-9]", "", v["name"].lower()): k for k, v in pack.get("documents", {}).items()}
    rows = []
    for did, d in docs.items():
        role, reason, rule = propose(d, families, pack)
        found_by = ["listed on %s" % u for u in d["listed_on"]]
        found_by += ["named in %s" % o["number"] for o in docs.values() if d["number"] and d["number"] in o["names"]]
        row = {"id": did, "name": d["number"] or d["title"], "title": d["title"], "section": d["section"], "url": d["url"],
               "kind": "court", "role": role, "reason": reason, "proposed": role in ON, "included": role in ON,
               "decided_by": "rule", "found_by": found_by, "names": d["names"], "read": d["read"]}
        for k in ("pages", "sha256", "bytes", "not_read", "also_at"):
            if k in d:
                row[k] = d[k]
        dec = decisions.get(did)
        if dec:
            row.update(included=bool(dec["included"]), decided_by=dec.get("by", "team"), decision_reason=dec.get("reason", ""))
            if dec.get("role"):
                row["role"] = dec["role"]
        row["in_pack"] = did in used
        rows.append(row)
    named_by_reading = {n for r in rows if r["included"] and r["role"] == READS for n in r["names"]}
    notices = []
    for n, by in sorted(missing.items()):
        notices.append({"kind": "named and not found", "name": n, "text": "%s is named in %s and is not on any page the kit read" % (n, ", ".join(sorted(set(by))))})
    for r in rows:
        r_label = r["name"] if r["name"] == r["title"] else "%s (%s)" % (r["name"], r["title"])
        if r["name"] in named_by_reading and not r["included"]:
            notices.append({"kind": "named in the filer's instructions and left out", "name": r["name"],
                            "text": "%s is named in instructions the filer reads, and is left out: %s" % (r_label, r.get("decision_reason") or r["reason"])})
        if r["role"] == "not sorted" and r["decided_by"] == "rule":
            notices.append({"kind": "not sorted", "name": r["name"], "text": "%s: %s" % (r_label, r["reason"])})
        if used and r["proposed"] and not r["in_pack"] and r["decided_by"] == "rule":
            notices.append({"kind": "proposed and not used by the pack", "name": r["name"],
                            "text": "%s: the rule says \"%s\", and the pack does not use it" % (r_label, r["role"])})
        if not r["read"]:
            notices.append({"kind": "not read", "name": r["name"], "text": "%s could not be read: %s" % (r["name"], r.get("not_read", ""))})
        if r["in_pack"] and not r["included"]:
            notices.append({"kind": "used by the pack and left out here", "name": r["name"], "text": "%s is one of the pack's documents and the list leaves it out" % r["name"]})
    for k in used:
        if k not in docs and not is_webpage(pack["documents"][used[k]]["url"]):
            notices.append({"kind": "used by the pack and not found", "name": pack["documents"][used[k]]["name"],
                            "text": "%s is one of the pack's documents and was not found from the process name" % pack["documents"][used[k]]["name"]})

    # 6. the outside sites the court's pages about the process link to
    resources, seen = [], set()
    for u in starts:
        for target, text in links(pages.get(u, ""), u):
            host = urllib.parse.urlsplit(target).netloc
            if not host or inside(target) or host == urllib.parse.urlsplit(site).netloc or same(target) in seen or not text:
                continue
            seen.add(same(target))
            state_site = host.endswith("." + urllib.parse.urlsplit(site).netloc.replace("www.", ""))
            resources.append({"name": text, "url": target, "kind": "the state's own site" if state_site else "other help",
                              "linked_from": u, "read": False})

    out = {"process": pack["process"], "state": pack.get("state", ""), "found_on": time.strftime("%Y-%m-%d") if not offline else kit.load(os.path.join(pack_dir, "sources.json"), {}).get("found_on", ""),
           "words_looked_for": st, "site": site, "site_pages_listed": count,
           "pages": [{"url": u, "heading": heading(t), "found_by": how[u]} for u, t in pages.items()],
           "form_families": families, "documents": rows, "notices": notices,
           "not_reached": [{"url": u, "why": w} for u, w in reader.log]}
    kit.save(os.path.join(pack_dir, "sources.json"), out)
    kit.save(os.path.join(pack_dir, "out", "resources.json"), {"process": pack["process"], "resources": resources})
    if not quiet:
        inc = [r for r in rows if r["included"]]
        print("%d pages about the process, %d documents found, %d included, %d notices, %d outside sites the court links to"
              % (len(pages), len(rows), len(inc), len(notices), len(resources)))
        for n in notices:
            print("  notice: " + n["text"])
    return out


def is_webpage(url):
    return not is_pdf(url)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    find(args[0], offline="--offline" in sys.argv)
