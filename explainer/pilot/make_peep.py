"""Pilot 4: build one person from Open Peeps parts, for comparison in the gallery.

usage: python -I explainer/pilot/make_peep.py
Open Peeps (openpeeps.com, by Pablo Stanley, CC0) publishes each person as an SVG whose groups
are named: pose/..., head/..., face/.... This takes the body from one file, the hair from a
second and the face from a third, so one person can be kept the same across scenes while her
pose or expression changes. It recolours black ink to the site's navy and white to cream, and
adds two movements (the head tilts, the body breathes). Writes peep-sarah.svg beside this file.

The source files are in openpeeps-src/ and are read as text only. To change her, edit SARAH.
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "openpeeps-src")
SARAH = {"pose": ("peep-sitting-2.svg", "pose/sitting/closed_legs-1"),
         "head": ("peep-sitting-9.svg", "head/Long"),
         "face": ("peep-sitting-1.svg", "face/Calm")}
INK, FILL = "#000F5D", "#FFF4DC"
STYLE = ("<style>.op-head{transform-box:fill-box;transform-origin:50% 92%;animation:op-tilt 6s ease-in-out infinite}"
         ".op-body{transform-box:fill-box;transform-origin:50% 100%;animation:op-breathe 4.2s ease-in-out infinite}"
         "@keyframes op-tilt{0%,100%{transform:rotate(-2deg)}50%{transform:rotate(3deg)}}"
         "@keyframes op-breathe{0%,100%{transform:scale(1,1)}50%{transform:scale(1.006,1.012)}}"
         "@media (prefers-reduced-motion:reduce){.op-head,.op-body{animation:none}}</style>")


def read(name):
    text = io.open(os.path.join(SRC, name), encoding="utf-8").read()
    return text[text.index("<svg"):]


def group(text, prefix):
    """(start, end) of the first <g> whose id starts with prefix, end after its closing tag."""
    m = re.search(r'<g id="%s[^"]*"[^>]*>' % re.escape(prefix), text)
    if not m:
        sys.exit("not built: no group %r" % prefix)
    if m.group(0).endswith("/>"):
        return m.start(), m.end()
    depth, pos = 1, m.end()
    for t in re.finditer(r"<g\b[^>]*>|</g>", text[m.end():]):
        tag = t.group(0)
        if tag == "</g>":
            depth -= 1
        elif not tag.endswith("/>"):
            depth += 1
        if depth == 0:
            pos = m.end() + t.end()
            break
    else:
        sys.exit("not built: group %r never closes" % prefix)
    return m.start(), pos


def wrap_inside(text, prefix, cls):
    """Put a class-carrying group inside the named group, so a CSS transform does not replace its own."""
    s, e = group(text, prefix)
    whole = text[s:e]
    open_end = whole.index(">") + 1
    return text[:s] + whole[:open_end] + '<g class="%s">' % cls + whole[open_end:-4] + "</g></g>" + text[e:]


def main():
    base = read(SARAH["pose"][0])
    group(base, SARAH["pose"][1])
    for part in ("head", "face"):
        name, gid = SARAH[part]
        donor = read(name)
        ds, de = group(donor, gid)
        bs, be = group(base, part + "/")
        base = base[:bs] + donor[ds:de] + base[be:]
    base = wrap_inside(base, "Head", "op-head")
    base = wrap_inside(base, "pose/", "op-body")
    base = base.replace("#000000", INK).replace("#FFFFFF", FILL)
    base = re.sub(r"<title>.*?</title>|<desc>.*?</desc>|<!--.*?-->", "", base, flags=re.S)
    base = re.sub(r'<svg width="\d+px" height="\d+px"', "<svg", base, count=1)
    base = base.replace(">", ">" + STYLE, 1)
    out = os.path.join(HERE, "peep-sarah.svg")
    with io.open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(base)
    vb = re.search(r'viewBox="([^"]+)"', base).group(1)
    print("wrote peep-sarah.svg, %d bytes, viewBox %s: %s" % (len(base), vb, ", ".join(v[1] for v in SARAH.values())))


main()
