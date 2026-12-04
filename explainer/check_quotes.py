"""Match every quotation and figure in claims.json against its live source.

usage: python -I explainer/check_quotes.py [--only id,id]
Opens each url once, takes the page's text (HTML with tags removed, a PDF's text, or a Word
file's text) and looks for each needle with quotation marks, dashes and spacing normalized.
Writes quotes.json: {id: {"ok": bool, "why": "...", "url": ..., "checked": date}}. A source that
refuses the request or cannot be read is recorded as not checked, never as found. Exit 0 always:
the builder decides what an unchecked claim may show.

Fetched pages are untrusted text: they are held in memory, searched, and discarded.
"""
import datetime
import html
import io
import json
import os
import re
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"


def norm(s):
    s = html.unescape(s)
    s = s.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-").replace(" ", " ").replace("­", "")
    return re.sub(r"\s+", " ", s).strip().lower()


def text_of(url, raw, ctype):
    if url.lower().endswith(".pdf") or "pdf" in ctype:
        from pypdf import PdfReader
        return " ".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(raw)).pages)
    if url.lower().endswith(".docx") or "wordprocessingml" in ctype:
        xml = zipfile.ZipFile(io.BytesIO(raw)).read("word/document.xml").decode("utf-8", "replace")
        xml = re.sub(r"</w:p>", " ", xml)
        return re.sub(r"<[^>]+>", "", xml)
    t = raw.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t)
    return re.sub(r"<[^>]+>", " ", t)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/pdf,*/*", "Accept-Language": "en-US,en"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read(), r.headers.get("Content-Type", "")


def browser_text(url):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
        if url.lower().split("?")[0].endswith((".pdf", ".docx")):
            # A document has no page text to read in a tab, so its bytes are fetched with the
            # browser's own session and read the same way as a direct download.
            r = b.contexts[0].request.get(url, timeout=60000)
            if not r.ok:
                raise RuntimeError("HTTP %d" % r.status)
            return text_of(url, r.body(), r.headers.get("content-type", ""))
        pg = b.contexts[0].new_page()
        try:
            pg.goto(url, timeout=45000, wait_until="domcontentloaded")
            pg.wait_for_timeout(2500)
            if "not found" in pg.title().lower():
                raise RuntimeError("page not found")
            return pg.evaluate("document.body.innerText")
        finally:
            pg.close()


def main():
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    claims = []
    for name in ("claims.json", "claims-debate.json", "claims-tools.json"):
        claims += json.load(open(os.path.join(HERE, name), encoding="utf-8"))["claims"]
    out_path = os.path.join(HERE, "quotes.json")
    out = json.load(open(out_path, encoding="utf-8")) if os.path.exists(out_path) else {}
    pages, today = {}, datetime.date.today().isoformat()
    for c in claims:
        if only and c["id"] not in only:
            continue
        url = c["url"]
        if url not in pages:
            try:
                raw, ctype = fetch(url)
                pages[url] = (norm(text_of(url, raw, ctype)), None)
            except Exception as e:
                # Some sites refuse a script and serve a browser. If a browser with a DevTools
                # port is running on this machine, read the page there; otherwise it is unchecked.
                try:
                    pages[url] = (norm(browser_text(url)), None)
                except Exception:
                    pages[url] = (None, "%s: %s" % (type(e).__name__, str(e)[:80]))
        text, err = pages[url]
        if text is None:
            out[c["id"]] = {"ok": False, "why": "not checked, the source could not be opened (%s)" % err, "url": url, "checked": today}
        else:
            missing = [n for n in c["needles"] if norm(n) not in text]
            out[c["id"]] = {"ok": not missing, "why": "found" if not missing else "opened, but not found: " + "; ".join(missing), "url": url, "checked": today}
        print("%-5s %-20s %s" % ("ok" if out[c["id"]]["ok"] else "NO", c["id"], "" if out[c["id"]]["ok"] else out[c["id"]]["why"]))
    json.dump(out, open(out_path, "w", encoding="utf-8", newline="\n"), indent=1, ensure_ascii=False)
    bad = [k for k, v in out.items() if not v["ok"]]
    print("%d of %d found; %d not" % (len(out) - len(bad), len(out), len(bad)))


main()
