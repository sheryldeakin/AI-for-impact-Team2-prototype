"""What the three parts of the court text kit share: reading and writing a pack's files, fetching a public page
politely, turning a PDF or a web page into text, comparing words, and the reading grade."""
import hashlib
import html
import io
import json
import os
import re
import urllib.parse
import urllib.request
import urllib.robotparser

AGENT = "court-text-kit/0.1 (reads public court forms)"
WAIT = 1.0  # seconds between requests to one site


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with io.open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


class Refused(Exception):
    """A source the kit will not use, with the reason in plain words."""


def allowed(url):
    """What the site's robots file says about this address. A site with no robots file sets no limit."""
    parts = urllib.parse.urlsplit(url)
    rp = urllib.robotparser.RobotFileParser()
    try:
        req = urllib.request.Request("%s://%s/robots.txt" % (parts.scheme, parts.netloc), headers={"User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=30) as r:
            rp.parse(r.read().decode("utf-8", "replace").splitlines())
    except Exception:  # noqa: BLE001  no robots file, or it could not be read
        return True
    return rp.can_fetch(AGENT, url)


def fetch(url):
    if not allowed(url):
        raise Refused("the site's robots file does not allow reading this address")
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def pdf_pages(raw):
    from pypdf import PdfReader
    return [p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages]


BLOCK = r"p|div|li|ul|ol|h[1-6]|tr|td|th|table|section|article|br|dt|dd|dl|blockquote|main|header|footer|nav|form"


def html_text(raw):
    """The words of a web page: its main part where it marks one, without menus, scripts or footers. A tag inside
    a sentence (a link, bold) is removed without a space, so "attorney</a>, who" stays "attorney, who"."""
    t = raw.decode("utf-8", "replace")
    if re.search(r"<input[^>]+type=[\"']?password", t, re.I):
        raise Refused("the address returned a sign-in page")
    m = re.search(r"(?is)<main\b.*?</main>", t)
    t = m.group(0) if m else t
    t = re.sub(r"(?is)<(script|style|nav|header|footer|noscript|svg)\b.*?</\1>", "\n", t)
    t = re.sub(r"(?i)</?(?:%s)\b[^>]*>" % BLOCK, "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    return re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t\r\f\v]+", " ", t)).strip()


def convert(raw):
    """(kind, pages). A PDF gives one text per page; a web page gives one text."""
    if raw[:5] == b"%PDF-":
        pp = pdf_pages(raw)
        if sum(len(p.strip()) for p in pp) < 200:
            raise Refused("the PDF has no text in it (a scan). Reading it by image would add errors to the court's words")
        return "pdf", pp
    head = raw[:600].lstrip().lower()
    if head.startswith((b"<!doctype html", b"<html")) or b"<html" in head:
        text = html_text(raw)
        if len(text) < 200:
            raise Refused("the page came back with almost no text")
        return "html", [text]
    raise Refused("the file is neither a PDF nor a web page")


def saved_docs(pack_dir, pack):
    """{id: {kind, pages, ...}} read from the pack's text/ folder, for a part that runs without fetching. The
    text files are what the sources part wrote, or what a person put there by hand in the same layout."""
    lock = load(os.path.join(pack_dir, "sources.lock.json"), {})
    docs = {}
    for did in pack.get("documents", {}):
        path = os.path.join(pack_dir, "text", did + ".txt")
        if not os.path.exists(path):
            continue
        t = io.open(path, encoding="utf-8").read()
        pp = [c.split("]\n", 1)[1][:-1] if "]\n" in c else c for c in t.split("\n\f[page ")[1:]] or [t]
        was = lock.get(did, {})
        pdf = os.path.exists(os.path.join(pack_dir, "originals", did + ".pdf")) or len(pp) > 1
        docs[did] = {"kind": "pdf" if pdf else "html", "pages": pp, "sha256": was.get("sha256", ""), "bytes": was.get("bytes", 0),
                     "fetched": was.get("fetched", ""), "changed": False, "changed_from": ""}
    return docs


def canon(s):
    """What "word for word" compares: the words and punctuation, whatever the file format did to spacing, to curly
    quotation marks, to long dashes (a PDF's dash is often typed as two hyphens) and to joined letters."""
    s = s.replace("\u00ad", "").replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\u00a0", " ")
    for a, b in (("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2014", "-"), ("\u2013", "-")):
        s = s.replace(a, b)
    s = re.sub(r"-{2,}", "-", s)
    return re.sub(r"\s+", " ", s).strip()


def on_page(sentence, page):
    """Is the sentence on the page word for word? A PDF breaks a long web address or a hyphenated word across two
    lines after the hyphen, so the page is also read with those breaks closed up ("about-the-" + "office")."""
    c = canon(sentence)
    return c in canon(page) or c in canon(re.sub(r"-[ \t]*\r?\n[ \t]*", "-", page))


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def grade(text):
    """Flesch-Kincaid grade: 0.39 x words per sentence + 11.8 x syllables per word - 15.59."""
    words = re.findall(r"[A-Za-z][A-Za-z'\u2019-]*", text)
    sents = max(1, len(re.findall(r"[.?!;:](?:\s|$)", text)) or 1)
    if not words:
        return 0.0
    return round(0.39 * len(words) / sents + 11.8 * sum(syllables(w) for w in words) / len(words) - 15.59, 1)


def fingerprint(court, plain):
    return hashlib.sha1((court + "|" + plain).encode("utf-8")).hexdigest()[:12]


def options(argv):
    """(the plain arguments, {"--name": value or True})."""
    args = [a for a in argv if not a.startswith("--")]
    opt = {a.split("=")[0]: (a.split("=", 1)[1] if "=" in a else True) for a in argv if a.startswith("--")}
    return args, opt
