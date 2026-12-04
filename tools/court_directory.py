"""List each county's courts of record from the Directory of Courts & Clerks in Indiana.

    python -I tools/court_directory.py <court-directory.pdf>

The directory is the Indiana Judicial Branch's own (https://www.in.gov/courts/files/court-directory.pdf).
This reads its text and writes sources/court-directory/courts-by-county.json: for each of the 92
counties, its circuit, superior and probate courts, named the way the filing portal names them
("Allen Circuit Court", "Hamilton Superior Court 1"). City, town and small claims courts are left
out. Where the directory lists a superior court by division instead of by number, the division is
kept as the directory words it, so the names can differ from the portal's for those counties; the
file says which. It refuses to write unless all 92 counties are found.
"""
import datetime
import io
import json
import os
import re
import sys

from pypdf import PdfReader

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "sources", "court-directory", "courts-by-county.json")
COUNTIES = 92
# A county's list as the filing portal itself showed it, read off the page with that county chosen.
# Where one is recorded here the site offers it in place of the directory's. Allen: 1 December 2026.
SEEN = {"Allen": ["Allen Circuit Court"] + ["Allen Superior Court %d" % n for n in range(1, 10)]}


def main():
    text = "\n".join((p.extract_text() or "") for p in PdfReader(sys.argv[1]).pages)
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.split("\n")]
    # The contents page names every county ("Noble County 33"). One entry's own heading drops the
    # word County, so a heading is a county's name, with or without it, followed by its clerk's office.
    names = {m.group(1) for m in (re.match(r"^([A-Z][A-Za-z. ]+?) County \d+$", l) for l in lines) if m}
    out, cur = {}, None
    for i, l in enumerate(lines):
        head = re.sub(r" County$", "", l)
        if head in names and (l.endswith(" County") or (i + 1 < len(lines) and lines[i + 1].startswith("Clerk"))):
            cur = head
            out.setdefault(cur, [])
            continue
        if not cur or len(l) > 60 or re.search(r"\d{3}-\d{4}|,", l):
            continue
        m = re.match(r"^(Circuit|Superior|Probate) Courts?\b(.*)$", l)
        if not m:
            continue
        rest = m.group(2).replace("–", "-").replace("#", "").strip()
        rest = re.sub(r"^-\s*", "", rest)
        name = "%s %s Court%s" % (cur, m.group(1), (" " + rest) if re.match(r"^\d+$", rest) else (", " + rest if rest else ""))
        if not re.search(r"\d-\d", rest) and name not in out[cur]:  # "Superior Courts 1-5" is a heading over the numbered ones
            out[cur].append(name)
    out = {k: v for k, v in out.items() if v}
    if len(out) != COUNTIES:
        sys.exit("refused: found courts for %d counties, expected %d" % (len(out), COUNTIES))
    by_division = sorted(k for k, v in out.items() if any("," in x for x in v))
    doc = {
        "_about": "Circuit, superior and probate courts in each Indiana county, from the Indiana Judicial Branch's Directory of Courts & Clerks in Indiana (in.gov/courts/files/court-directory.pdf), written by tools/court_directory.py. Not the filing portal's own list: the portal's list for a county loads only after the county is chosen. For the counties in 'by_division' the directory names superior courts by division, where the portal numbers them (Allen: the portal offers Allen Superior Court 1 to 9).",
        "read": datetime.date.today().isoformat(),
        "by_division": by_division,
        "seen_on_portal": SEEN,
        "counties": dict(sorted(out.items())),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    print("%d counties, %d courts; by division: %s" % (len(out), sum(len(v) for v in out.values()), ", ".join(by_division)))
    for k in ("Adams", "Allen", "Hamilton", "Noble", "St. Joseph", "Marion"):
        print(k, "::", out.get(k))


if __name__ == "__main__":
    main()
