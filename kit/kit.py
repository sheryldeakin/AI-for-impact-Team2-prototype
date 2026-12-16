"""Court text kit: check a pack of court quotations and their simpler wording, and write the files a site can use.

    python -I kit/kit.py <pack folder>             fetch the court's files again, then run every check
    python -I kit/kit.py <pack folder> --offline   use the files already saved in the pack's originals/ folder

A pack is one folder per court process (see kit/README.md). This run does four of the kit's steps:

  1  Fetch and save   each document in pack.json: the file as the court served it (originals/), its text page
                      by page (text/), and its address, date and fingerprint (sources.lock.json).
  3  Match            every quotation must be in its document word for word. The page it is on is found.
  5  Check            every simpler sentence against the wording rules, the reading grade, and the saved
                      readings by models that did not write it. A reading for an older wording does not count.
  6  Sort             each sentence is shown, kept in the court's words, or held for court staff.

It writes out/quotations.json, out/plain.json, out/guide.json, out/review.html, out/held.html and
out/report.html. Nothing is marked as reviewed unless the pack's review.json says a person approved it.

Exit 1 when a source is refused or a quotation is not in its document; the report is written either way.
"""
import datetime
import hashlib
import html
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import urllib.robotparser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pages  # noqa: E402  the three pages this run writes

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


# ---- step 1: fetch and save ---------------------------------------------------------------------------------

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


def step_fetch(pack_dir, pack, offline):
    """Return {id: {kind, pages, sha256, ...}} and the list of refusals. Writes originals/, text/ and the lock file."""
    lock_path = os.path.join(pack_dir, "sources.lock.json")
    lock = load(lock_path, {})
    today = datetime.date.today().isoformat()
    docs, refused, last = {}, [], {}
    os.makedirs(os.path.join(pack_dir, "originals", "previous"), exist_ok=True)
    os.makedirs(os.path.join(pack_dir, "text"), exist_ok=True)
    for did, d in pack["documents"].items():
        was = lock.get(did, {})
        try:
            if offline:
                have = [f for f in os.listdir(os.path.join(pack_dir, "originals")) if os.path.splitext(f)[0] == did]
                if not have:
                    raise Refused("no saved file in originals/ (run once without --offline, or put the file there by hand)")
                raw = open(os.path.join(pack_dir, "originals", have[0]), "rb").read()
                fetched = was.get("fetched", "")
            else:
                site = urllib.parse.urlsplit(d["url"]).netloc
                gap = WAIT - (time.time() - last.get(site, 0))
                if gap > 0:
                    time.sleep(gap)
                raw = fetch(d["url"])
                last[site] = time.time()
                fetched = today
            kind, pp = convert(raw)
        except Refused as e:
            refused.append((did, str(e)))
            continue
        except Exception as e:  # noqa: BLE001  the network, or a file that could not be parsed
            refused.append((did, "could not be read: %s" % e))
            continue
        sha = hashlib.sha256(raw).hexdigest()
        changed = bool(was.get("sha256")) and was["sha256"] != sha
        ext = ".pdf" if kind == "pdf" else ".html"
        dest = os.path.join(pack_dir, "originals", did + ext)
        if not offline:
            if changed and os.path.exists(dest):
                os.replace(dest, os.path.join(pack_dir, "originals", "previous", "%s.%s%s" % (did, was["sha256"][:8], ext)))
            open(dest, "wb").write(raw)
        with io.open(os.path.join(pack_dir, "text", did + ".txt"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# source: %s\n# saved: %s\n# sha256: %s\n# pages: %d\n" % (d["url"], fetched, sha, len(pp)))
            for i, p in enumerate(pp):
                fh.write("\n\f[page %d]\n%s\n" % (i + 1, p))
        docs[did] = {"kind": kind, "pages": pp, "sha256": sha, "bytes": len(raw), "fetched": fetched, "changed": changed,
                     "changed_from": was.get("sha256", "") if changed else ""}
        lock[did] = {"url": d["url"], "sha256": sha, "bytes": len(raw), "fetched": fetched, "pages": len(pp)}
    save(lock_path, lock)
    return docs, refused


# ---- step 3: match ------------------------------------------------------------------------------------------

def canon(s):
    """What "word for word" compares: the words and punctuation, whatever the file format did to spacing, to curly
    quotation marks, to long dashes (a PDF's dash is often typed as two hyphens) and to joined letters."""
    s = s.replace("\u00ad", "").replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\u00a0", " ")
    for a, b in (("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2014", "-"), ("\u2013", "-")):
        s = s.replace(a, b)
    s = re.sub(r"-{2,}", "-", s)
    return re.sub(r"\s+", " ", s).strip()


def step_match(quotes, docs):
    """Add matched and found_page to each quotation."""
    whole = {k: canon(" ".join(d["pages"])) for k, d in docs.items()}
    each = {k: [canon(p) for p in d["pages"]] for k, d in docs.items()}
    for q in quotes:
        d = q["document"]
        text = canon(q["text"])
        q["matched"] = d in docs and text in whole[d]
        q["found_page"] = None
        if q["matched"] and docs[d]["kind"] == "pdf":
            pp = each[d]
            for i in range(len(pp)):
                if text in pp[i] or (i + 1 < len(pp) and text in pp[i] + " " + pp[i + 1] and text[:30] in pp[i]):
                    q["found_page"] = i + 1
                    break
    return quotes


# ---- step 5: check ------------------------------------------------------------------------------------------

ADVICE = re.compile(r"\b(you should|we recommend|i recommend|it is best|the best|make sure|be sure|don't forget|remember to|you need to consider)\b", re.I)
SAYS = re.compile(r"\b(the instructions|the form|the court|the petition)\b[^.]*\b(say|says|recommend|recommends|strongly recommend)\b", re.I)
LONG_DASH = re.compile("\u2014|\u2013")
WORD_NUMBER = {"two": "2", "thirty": "30"}
MAX_WORDS = 40      # in one sentence of a simpler version
ASIS_WORDS = 14     # a quotation kept "as written" because it is already plain is at most this long


def numbers(t, not_numbers):
    """Every number, dollar amount and phone number in a sentence. List marks such as (1) and (A) are not
    numbers, and neither are the pack's own exceptions (a form's name, a code section)."""
    s = re.sub(r"\((\d+)\)\s*days", r" \1 days", t)
    s = re.sub(r"\(([0-9A-Z])\)", " ", s)
    for x in not_numbers:
        s = s.replace(x, " ")
    out = set(re.sub(r"\s+", "", x) for x in re.findall(r"\(\d{3}\)\s*\d{3}-\d{4}|\$?\d+(?:\.\d+)?", s))
    for w in re.split(r"[^a-z]+", s.lower()):
        if w in WORD_NUMBER:
            out.add(WORD_NUMBER[w])
    return out


def rule_faults(court, plain, pack):
    """Rules 1 to 6 of the spec, as the site's own test applies them. Returns a list of plain-words faults."""
    out = []
    skip = pack.get("not_numbers", [])
    nq, np_ = numbers(court, skip), numbers(plain, skip)
    out += ["the quotation's %s is missing" % n for n in sorted(nq - np_)]
    out += ["it adds the number %s" % n for n in sorted(np_ - nq)]
    out += ["the email address %s is missing" % e for e in re.findall(r"[\w.]+@[\w.]+\w", court) if e not in plain]
    m = ADVICE.search(plain)
    if m and not SAYS.search(plain):
        out.append("it reads as advice: \"%s\"" % m.group(0))
    banned = [w for w in pack.get("banned_words", []) if re.search(r"\b%s\b" % re.escape(w), plain, re.I)]
    if banned or LONG_DASH.search(plain):
        out.append("a banned word or a long dash" + (": " + ", ".join(banned) if banned else ""))
    for s in re.split(r"(?<=[.?!])\s+", plain):
        if len(s.split()) > MAX_WORDS:
            out.append("a sentence of %d words" % len(s.split()))
    if plain.strip() == court.strip():
        out.append("it is a copy of the quotation")
    wq, wp = len(court.split()), len(plain.split())
    if wp > wq * 1.6 + 8:
        out.append("%d words for a quotation of %d" % (wp, wq))
    return out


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


def none(s):
    return not s or re.match(r"^none\.?$", str(s).strip(), re.I) is not None


# ---- step 6: sort -------------------------------------------------------------------------------------------

def worst(readings):
    v = [str(r.get("verdict", "")).lower() for r in readings.values()]
    return "different" if "different" in v else "minor" if "minor" in v else "same" if v else ""


def sort_by_rule(e):
    """Where the spec's rule puts a sentence, from the checks alone. Returns (status, reason)."""
    if not e["matched"]:
        return "dropped", "the quotation is not in the court's document"
    if e["plain"] is None:
        return "court_words_only", "no simpler version was written"
    if e["rule_faults"]:
        return "court_words_only", "the simpler version breaks a rule: " + "; ".join(e["rule_faults"])
    if not e["readings"]:
        return "unread", "no reading of this wording by a model that did not write it"
    info = e["information"]
    if any(str(r.get("kind", "")).lower() == "legal definition" for r in info.values()):
        return "held", "a reader says the sentence is a definition set by law"
    crossed = sorted(set(str(r.get("line", "")).lower() for r in info.values() if not none(r.get("line"))))
    if crossed:
        return "held", "a reader says the simpler version " + " and ".join(crossed)
    if worst(e["readings"]) == "different":
        return "held", "a reader says the meaning is different"
    return "shown", ""


def sort_entry(e, plain_pack, review):
    """The status a site uses: a decision the pack records comes first, then a person's review, then the rule."""
    k = e["key"]
    e["rule_status"], e["rule_reason"] = sort_by_rule(e)
    status, reason = e["rule_status"], e["rule_reason"]
    if e["matched"]:
        if k in plain_pack.get("court_words_only", {}):
            status, reason = "court_words_only", plain_pack["court_words_only"][k]
        elif k in plain_pack.get("held", {}):
            status, reason = "held", plain_pack["held"][k]
        elif status == "held" and k in plain_pack.get("kept", {}) and not e["rule_faults"]:
            # shown although the rule would hold it: the pack records why, and the review page asks a person to confirm
            status, reason = "shown", plain_pack["kept"][k]
    e["status"], e["reason"], e["reviewed"] = status, reason, None
    r = (review or {}).get("plain", {}).get(k)
    if r and r.get("for") == e["checked_for"] and e["matched"]:
        if r.get("decision") == "approve" and status in ("shown", "held") and not e["rule_faults"] and e["plain"]:
            e["status"], e["reviewed"] = "shown", {"by": r.get("by", ""), "on": r.get("on", "")}
            if r.get("reason"):
                e["reason"] = r["reason"]
        elif r.get("decision") == "court_words":
            e["status"], e["reason"], e["reviewed"] = "court_words_only", r.get("reason") or "kept in the court's words at review", {"by": r.get("by", ""), "on": r.get("on", "")}
    return e


# ---- the run ------------------------------------------------------------------------------------------------

def middle(vals):
    vals = sorted(vals)
    n = len(vals)
    return None if not n else vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2


def run(pack_dir, offline=False, quiet=False):
    say = (lambda *a: None) if quiet else print
    pack = load(os.path.join(pack_dir, "pack.json"))
    if not pack:
        sys.exit("no pack.json in " + pack_dir)
    quotes = load(os.path.join(pack_dir, "quotations.json"), [])
    plain_pack = load(os.path.join(pack_dir, "plain.json"), {"plain": {}})
    readings = load(os.path.join(pack_dir, "readings.json"), {})
    questions = load(os.path.join(pack_dir, "questions.json"), {"entries": [], "refuse": []})
    review = load(os.path.join(pack_dir, "review.json"), {})

    docs, refused = step_fetch(pack_dir, pack, offline)
    for did, why in refused:
        say("REFUSED  %s: %s" % (did, why))
    for did, d in docs.items():
        say("%-8s %s, %d page(s), %d bytes%s" % (did, d["kind"], len(d["pages"]), d["bytes"], "  CHANGED since the last run" if d["changed"] else ""))

    step_match(quotes, docs)
    entries = []
    for q in quotes:
        k = q["key"]
        p = plain_pack["plain"].get(k)
        edit = review.get("plain", {}).get(k, {})
        if edit.get("decision") == "edit" and edit.get("text"):
            p = edit["text"]
        e = {"key": k, "court": q["text"], "plain": p, "document": q["document"], "matched": q["matched"],
             "checked_for": fingerprint(q["text"], p) if p else "", "rule_faults": [], "readings": {}, "information": {},
             "grade_court": grade(q["text"]), "grade_plain": grade(p) if p else None, "edited_at_review": bool(edit.get("decision") == "edit")}
        if p:
            e["rule_faults"] = rule_faults(q["text"], p, pack)
            saved = readings.get(k, {})
            if saved.get("for") == e["checked_for"]:
                e["readings"], e["information"] = saved.get("meaning", {}), saved.get("information", {})
        if k in plain_pack.get("court_words_only", {}) and len(q["text"].split()) > ASIS_WORDS and "already plain" in plain_pack["court_words_only"][k]:
            e["rule_faults"].append("listed as already plain, but is %d words long" % len(q["text"].split()))
        entries.append(sort_entry(e, plain_pack, review))

    by = {s: [e for e in entries if e["status"] == s] for s in ("shown", "held", "court_words_only", "unread", "dropped")}
    shown = by["shown"]
    names = sorted(set(w for e in entries for w in e["readings"]))
    figures = {
        "quotations": len(entries), "matched": sum(1 for e in entries if e["matched"]),
        "shown": len(shown), "held": len(by["held"]), "court_words_only": len(by["court_words_only"]),
        "unread": len(by["unread"]), "dropped": len(by["dropped"]),
        "reviewed": sum(1 for e in entries if e["reviewed"]),
        "grade_court": middle([e["grade_court"] for e in shown]), "grade_plain": middle([e["grade_plain"] for e in shown]),
        "easier": sum(1 for e in shown if e["grade_plain"] < e["grade_court"]),
        "readers": {w: {v: sum(1 for e in shown if str(e["readings"].get(w, {}).get("verdict", "")).lower() == v) for v in ("same", "minor", "different")} for w in names},
        "rule_agrees": sum(1 for e in entries if e["rule_status"] == e["status"]),
    }

    # the guide entries: a question, a lead-in and the quotations it shows; never an answer of the kit's own
    have = {e["key"]: e for e in entries}
    guide, bad_guide = [], []
    for g in questions.get("entries", []):
        missing = [k for k in g["quotations"] if k not in have or not have[k]["matched"]]
        if missing:
            bad_guide.append((g["question"], missing))
            continue
        r = review.get("questions", {}).get(g["question"])
        guide.append({"question": g["question"], "lead": g["lead"], "quotations": g["quotations"], "belongs_to": g.get("belongs_to", ""),
                      "reviewed": {"by": r.get("by", ""), "on": r.get("on", "")} if r and r.get("decision") == "approve" else None})

    out = os.path.join(pack_dir, "out")
    pages_of = {q["key"]: q for q in quotes}
    save(os.path.join(out, "quotations.json"), [
        {"key": q["key"], "text": q["text"], "document": q["document"], "page": q["found_page"] if q["found_page"] else q.get("page"),
         "matched": q["matched"]} for q in quotes])
    save(os.path.join(out, "plain.json"), [
        {"key": e["key"], "plain": e["plain"], "status": e["status"], "reason": e["reason"],
         "label": pack.get("label", "The site's wording, not the court's."),
         "grade_court": e["grade_court"], "grade_plain": e["grade_plain"], "readings": e["readings"], "information": e["information"],
         "checked_for": e["checked_for"], "reviewed": e["reviewed"]} for e in entries])
    save(os.path.join(out, "guide.json"), {"entries": guide, "refuse": questions.get("refuse", [])})
    ctx = {"pack": pack, "docs": docs, "refused": refused, "entries": entries, "by": by, "figures": figures, "quotes": pages_of,
           "guide": guide, "bad_guide": bad_guide, "review": review, "plain_pack": plain_pack, "today": datetime.date.today().isoformat(), "offline": offline,
           "lock": load(os.path.join(pack_dir, "sources.lock.json"), {}),
           "found": load(os.path.join(pack_dir, "sources.json")),          # written by find.py, when it has been run
           "resources": (load(os.path.join(out, "resources.json")) or {}).get("resources", [])}
    for name, fn in (("review.html", pages.review_page), ("held.html", pages.held_page), ("report.html", pages.report_page)):
        with io.open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(fn(ctx))

    f = figures
    say("\n%d quotations: %d in the court's documents word for word, %d not" % (f["quotations"], f["matched"], f["dropped"]))
    say("%d shown, %d held for court staff, %d in the court's words only, %d with no current reading" % (f["shown"], f["held"], f["court_words_only"], f["unread"]))
    say("reviewed by a person: %d of %d" % (f["reviewed"], f["quotations"]))
    if shown:
        say("middle reading grade of the shown sentences: %.1f to %.1f; %d of %d score as easier" % (f["grade_court"], f["grade_plain"], f["easier"], f["shown"]))
    for w, t in f["readers"].items():
        say("%s: same %d, minor %d, different %d" % (w, t["same"], t["minor"], t["different"]))
    say("the rule alone gives the same answer as the pack's recorded decision for %d of %d" % (f["rule_agrees"], f["quotations"]))
    for qn, miss in bad_guide:
        say("GUIDE    \"%s\" names a quotation that is missing or unmatched: %s" % (qn, ", ".join(miss)))
    for e in by["dropped"]:
        say("NO MATCH %s (%s): %s" % (e["key"], e["document"], e["court"][:80]))
    say("wrote %s" % os.path.join(out, "review.html"))
    figures["ok"] = not refused and not by["dropped"] and not bad_guide
    return figures, entries


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    fig, _ = run(os.path.abspath(args[0]), offline="--offline" in sys.argv)
    sys.exit(0 if fig["ok"] else 1)
