"""Court text kit: all three parts, one after the other.

    python -I kit/kit.py <pack folder>             read the court's site and fetch its files, then run every part
    python -I kit/kit.py <pack folder> --offline   use the pages and files already saved in the pack

The kit is three parts. Each has its own command and can be used without the others:

  1  Sources                 kit/sources.py     find every document for the process, fetch and save the pack's own
  2  Questions and answers   kit/questions.py   prove every quotation is the court's, word for word, and check the
                                                guide's questions against them
  3  Simpler wording         kit/wording.py     check and sort every simpler sentence, and write the review pages

A pack is one folder per court process (see kit/README.md). Each part reads and writes files in it, so a team can
start at any part by supplying that part's input. Nothing is marked as reviewed unless the pack's review.json
says a person approved it.

Exit 1 when a source is refused, a quotation is not in its document, or a guide entry is left out. The pages are
written either way.
"""
import datetime
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import *  # noqa: E402,F401,F403  one name for everything, as before the kit was split
from common import load, options, saved_docs  # noqa: E402
import pages  # noqa: E402  the pages a run writes
import questions  # noqa: E402
import sources  # noqa: E402
import wording  # noqa: E402
from questions import step_match  # noqa: E402,F401
from sources import step_fetch  # noqa: E402,F401
from wording import *  # noqa: E402,F401,F403


def write_pages(pack_dir, src=None, qa=None, wording=None, offline=True):
    """review.html, held.html and report.html, from whichever parts ran now and what the other parts last saved."""
    pack = load(os.path.join(pack_dir, "pack.json"))
    out = os.path.join(pack_dir, "out")
    docs = src["docs"] if src else saved_docs(pack_dir, pack)
    guide = qa["guide"] if qa else (load(os.path.join(out, "guide.json")) or {}).get("entries", [])
    quotes = qa["quotes"] if qa else wording["quotes"]
    w = wording
    ctx = {"pack": pack, "docs": docs, "refused": src["refused"] if src else [], "entries": w["entries"], "by": w["by"], "figures": w["figures"],
           "quotes": {q["key"]: q for q in quotes}, "guide": guide, "bad_guide": qa["bad_guide"] if qa else [], "review": w["review"],
           "plain_pack": w["plain_pack"], "today": datetime.date.today().isoformat(), "offline": offline,
           "lock": load(os.path.join(pack_dir, "sources.lock.json"), {}),
           "found": load(os.path.join(pack_dir, "sources.json")),          # written by part 1, when it has been run
           "resources": (load(os.path.join(out, "resources.json")) or {}).get("resources", [])}
    for name, fn in (("review.html", pages.review_page), ("held.html", pages.held_page), ("report.html", pages.report_page)):
        with io.open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(fn(ctx))
    return ctx


def run(pack_dir, offline=False, quiet=False, find=False):
    """Every part in order. Returns (figures, entries), as it did before the kit was split."""
    say = (lambda *a: None) if quiet else print
    say("-- part 1: sources")
    src = sources.run(pack_dir, offline=offline, quiet=quiet, find_too=find)
    say("\n-- part 2: questions and answers")
    qa = questions.run(pack_dir, docs=src["docs"], quiet=quiet)
    say("\n-- part 3: simpler wording")
    w = wording.run(pack_dir, quotes=qa["quotes"], quiet=quiet)
    write_pages(pack_dir, src=src, qa=qa, wording=w, offline=offline)
    sources.write_page(pack_dir, src)
    questions.write_page(pack_dir, qa)
    figures = w["figures"]
    say("wrote %s" % os.path.join(pack_dir, "out", "review.html"))
    figures["ok"] = not src["refused"] and not w["by"]["dropped"] and not qa["bad_guide"]
    return figures, w["entries"]


if __name__ == "__main__":
    args, opt = options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    pack_dir = os.path.abspath(args[0])
    fig, _ = run(pack_dir, offline="--offline" in opt, find=True)
    sys.exit(0 if fig["ok"] else 1)
