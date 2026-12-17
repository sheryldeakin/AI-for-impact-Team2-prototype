"""Part 1 of the court text kit: the sources.

    python -I kit/sources.py kit/packs/<name>             find every document for the process, then fetch and save the pack's documents
    python -I kit/sources.py kit/packs/<name> --offline   use the pages and files already saved in the pack

It needs only pack.json: the name of the process, the court's site ("find"), and the documents the pack uses
("documents"). It uses no model and rewrites nothing.

What it writes in the pack:
  sources.json          every document the court publishes for the process, what each is for, why, how it was found
  out/resources.json    the outside sites the court's pages link to, with the court's own link text
  originals/  text/     each of the pack's documents as served, and its text page by page
  sources.lock.json     address, date and fingerprint of each saved file
  out/sources.html      a page of all of the above, for a person to check

Exit 1 when one of the pack's documents is refused.
"""
import datetime
import hashlib
import io
import os
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import Refused, WAIT, convert, fetch, load, options, save  # noqa: E402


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


def can_find(pack_dir, pack, offline):
    """Finding needs the court's site in pack.json, and offline it needs the pages saved by an earlier run."""
    if not (pack.get("find") or {}).get("site"):
        return False
    return not offline or os.path.exists(os.path.join(pack_dir, "index", "site-list.json"))


def run(pack_dir, offline=False, quiet=False, find_too=True):
    """{docs, refused, found}. found is the list of every document for the process, or None when it was not made."""
    say = (lambda *a: None) if quiet else print
    pack = load(os.path.join(pack_dir, "pack.json"))
    if not pack:
        sys.exit("no pack.json in " + pack_dir)
    found = None
    if find_too and can_find(pack_dir, pack, offline):
        import find
        found = find.find(pack_dir, offline=offline, quiet=quiet)
    docs, refused = step_fetch(pack_dir, pack, offline)
    for did, why in refused:
        say("REFUSED  %s: %s" % (did, why))
    for did, d in docs.items():
        say("%-8s %s, %d page(s), %d bytes%s" % (did, d["kind"], len(d["pages"]), d["bytes"], "  CHANGED since the last run" if d["changed"] else ""))
    return {"pack": pack, "docs": docs, "refused": refused, "found": found}


def write_page(pack_dir, r):
    import pages
    ctx = {"pack": r["pack"], "docs": r["docs"], "refused": r["refused"], "entries": [], "lock": load(os.path.join(pack_dir, "sources.lock.json"), {}),
           "found": load(os.path.join(pack_dir, "sources.json")), "resources": (load(os.path.join(pack_dir, "out", "resources.json")) or {}).get("resources", [])}
    os.makedirs(os.path.join(pack_dir, "out"), exist_ok=True)
    with io.open(os.path.join(pack_dir, "out", "sources.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(pages.sources_page(ctx))


if __name__ == "__main__":
    args, opt = options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    pack_dir = os.path.abspath(args[0])
    r = run(pack_dir, offline="--offline" in opt)
    write_page(pack_dir, r)
    print("wrote %s" % os.path.join(pack_dir, "out", "sources.html"))
    sys.exit(1 if r["refused"] else 0)
