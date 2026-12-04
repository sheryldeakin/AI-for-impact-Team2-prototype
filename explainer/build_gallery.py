"""Build the drawing gallery (explainer/gallery.html): everything the local drawing system can draw.

usage: python -I explainer/build_gallery.py      (needs node)
Three parts. First, a pilot: one scene of the scrolling story drawn three ways side by side
(as it is now, with our own new parts, and a place for a picture from a local image model if
one is made: explainer/pilot/model.png). Second, every person in every pose and mood. Third,
every room piece and our own parts, each on its own. It is a page for choosing, not for
readers, and nothing links to it.

A scene is a list of pieces in drawing order, each with its arguments, in a room 600 wide and
320 tall with the floor at y = 258; "C.name" is a colour from the kit's palette. To try a
change, edit a list here or a part in parts.js and build again.
"""
import base64
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "gallery.html")
SX, FY = 300, 292

NIGHT_NOW = [["room", ["#1B2A7A", "#000F5D"]], ["win", [56, 50, 110, 90, "#0B1445", True]], ["lamp", [530, 100, True, True]], ["couch", [20, 176, 170]],
             ["sarah", [{"x": SX, "y": FY, "pose": "hold", "mood": -1}]]]
NIGHT_NEW = [["room", ["#1B2A7A", "#000F5D"]], ["stars", [200, 20, 380, 60, 7]], ["curtains", [60, 50, 110, 90, "#8794D6"]], ["win", [60, 50, 110, 90, "#0B1445", True]],
             ["frame", [352, 60, 46, 34, "#2b3a8a"]], ["shelf", [452, 70, 120, 188, "#A88F66", "#3B2F22"]], ["rug", [290, 286, 330, "#2b3a8a", "#8794D6"]],
             ["lamp", [24, 110, True, True]], ["couch", [180, 176, 220]], ["phoneGlow", [262, 150, 54]], ["sarah", [{"x": 262, "y": 296, "sit": True, "pose": "hold", "mood": -1}]],
             ["sideTable", [422, 214]]]
NIGHT_PEEP = [p for p in NIGHT_NEW if p[0] not in ("sarah", "phoneGlow")]
PEEP_BOX = (214, 96, 110, 166)   # x, y, width, height of the Open Peeps person in the 600 by 320 room
DAY_NEW = [["room", ["C.sand2", "C.mint2"]], ["curtains", [60, 50, 110, 90, "C.sand"]], ["win", [60, 50, 110, 90, "C.mint2"]], ["frame", [236, 62, 46, 34]],
           ["shelf", [452, 70, 120, 188]], ["rug", [300, 286, 330]], ["glossary", [392, 196]], ["plant", [210, 258, 1.0]],
           ["sarah", [{"x": 300, "y": FY, "pose": "read", "mood": 1}]], ["bulb", [346, 70]]]
POSES = ["down", "phone", "hold", "hug", "give", "point", "write", "read", "knees"]
MOODS = [-3, -2, -1, 0, 1, 2]
PIECES = {
    "win": [["room", ["C.sand2", "C.mint2"]], ["win", [240, 60, 120, 96, "C.mint2"]]],
    "win, night": [["room", ["#1B2A7A", "#000F5D"]], ["win", [240, 60, 120, 96, "#0B1445", True]]],
    "lamp": [["room", ["C.sand2", "C.mint2"]], ["lamp", [300, 100, True]]],
    "couch": [["room", ["C.sand2", "C.mint2"]], ["couch", [190, 176, 220]]],
    "table and chair": [["room", ["C.sand2", "C.mint2"]], ["chair", [240, 216, 292]], ["table", [270, 200, 150, 292]]],
    "counter and sign": [["room", ["C.mint", "C.sand2"]], ["sign", [210, 40, 180, "CLERK OF COURTS"]], ["counter", [180, 176, 240]]],
    "bench": [["room", ["C.mint", "C.sand2"]], ["bench", [210, 176, 180]]],
    "plant": [["room", ["C.sand2", "C.mint2"]], ["plant", [300, 258, 1.6]]],
    "ours: shelf": [["room", ["C.sand2", "C.mint2"]], ["shelf", [220, 60, 160, 198]]],
    "ours: rug": [["room", ["C.sand2", "C.mint2"]], ["rug", [300, 286, 330]]],
    "ours: frame": [["room", ["C.sand2", "C.mint2"]], ["frame", [262, 70, 76, 56]]],
    "ours: curtains": [["room", ["C.sand2", "C.mint2"]], ["curtains", [240, 60, 120, 96, "C.sand"]], ["win", [240, 60, 120, 96, "C.mint2"]]],
    "ours: side table": [["room", ["C.sand2", "C.mint2"]], ["sideTable", [300, 200]]],
    "ours: glossary": [["room", ["C.sand2", "C.mint2"]], ["glossary", [300, 190]]],
    "ours: phone glow and stars": [["room", ["#1B2A7A", "#000F5D"]], ["stars", [60, 20, 480, 120, 14]], ["phoneGlow", [300, 170, 80]]],
}


def main():
    people = {}
    for who in ("sarah", "clerk", "judge"):
        for pose in POSES:
            people["%s|%s" % (who, pose)] = [who, {"pose": pose, "mood": 0}]
    for m in MOODS:
        people["mood|%d" % m] = ["sarah", {"pose": "down", "mood": m}]
    people["sit|hold"] = ["sarah", {"pose": "hold", "mood": 0, "sit": True}]
    people["walk"] = ["sarah", {"pose": "down", "mood": 0, "walk": True}]
    scenes = dict({"now": NIGHT_NOW, "new": NIGHT_NEW, "peep": NIGHT_PEEP, "day": DAY_NEW}, **{"piece|" + k: v for k, v in PIECES.items()})
    drawn = subprocess.run(["node", os.path.join(HERE, "draw_people.js")], input=json.dumps({"people": people, "scenes": scenes}), capture_output=True, text=True, encoding="utf-8", cwd=HERE)
    if drawn.returncode != 0:
        sys.exit("gallery not built: " + drawn.stderr.strip()[-300:])
    art = json.loads(drawn.stdout)
    P, Sc = art["people"], art["scenes"]

    def fig(key, label):
        return '<figure class="f"><div class="p">%s</div><figcaption>%s</figcaption></figure>' % (P[key], label)

    def scene(key, label, note=""):
        return '<figure class="s"><div class="r">%s</div><figcaption><b>%s</b>%s</figcaption></figure>' % (Sc[key], label, (" " + note) if note else "")

    model = os.path.join(HERE, "pilot", "model.png")
    if os.path.exists(model):
        data = base64.b64encode(open(model, "rb").read()).decode("ascii")
        third = '<figure class="s"><div class="r"><img alt="The same scene from a local image model" src="data:image/png;base64,%s"></div><figcaption><b>3. A local image model</b> One still picture. It does not move.</figcaption></figure>' % data
    else:
        third = '<figure class="s"><div class="r empty">Not made yet</div><figcaption><b>3. A local image model</b> Waiting on the download.</figcaption></figure>'
    peep = os.path.join(HERE, "pilot", "peep-sarah.svg")
    fourth = ""
    if os.path.exists(peep):
        person = io.open(peep, encoding="utf-8").read().replace("<svg", '<svg x="%d" y="%d" width="%d" height="%d" preserveAspectRatio="xMidYMax meet"' % PEEP_BOX, 1)
        Sc["peep"] = Sc["peep"][:Sc["peep"].rindex("</svg>")] + person + "</svg>"
        fourth = scene("peep", "4. Open Peeps person in our room", "A free hand-drawn library (CC0). Body, hair and face are separate parts; her head tilts and she breathes.")
    hybrid = os.path.join(HERE, "pilot", "hybrid.html")
    if os.path.exists(hybrid):
        third += '<figure class="s"><div class="r">%s</div><figcaption><b>6. Our drawing, with live light and movement</b> Sarah and the room are drawn the way option 2 draws them. The light and the movement come from option 5: she taps the phone, blinks, and lowers it to look up every few seconds or when clicked. Move the pointer to stir the curtains.</figcaption></figure>' % io.open(hybrid, encoding="utf-8").read()
    tries = ""
    for n in (1, 2, 3, 4):
        one = os.path.join(HERE, "pilot", "model-%d.png" % n)
        if os.path.exists(one):
            tries += '<figure class="s"><div class="r"><img alt="Local image model, try %d" src="data:image/png;base64,%s"></div><figcaption><b>Try %d</b></figcaption></figure>' % (
                n, base64.b64encode(open(one, "rb").read()).decode("ascii"), n)
    third += fourth
    lineart = os.path.join(HERE, "pilot", "lineart.html")
    if os.path.exists(lineart):
        third += '<figure class="s"><div class="r">%s</div><figcaption><b>5. Line-art library</b> An open-source ink-drawing library (MIT). Every limb is jointed: she fidgets with the phone, blinks, and looks up every few seconds or when clicked. Move the pointer to stir the curtains.</figcaption></figure>' % io.open(lineart, encoding="utf-8").read()
    if tries:
        third += '</div><h3>The local image model, four tries from one description</h3><p>The description is the same each time; only the starting number changes. Sarah, the room and the colours differ between tries.</p><div class="pilot four">' + tries
    pilot = (scene("now", "1. As it is now", "The journey map's kit, recoloured.") + scene("new", "2. With our own parts", "Curtains, shelf, rug, picture, side table, phone light, stars; Sarah sits.") + third)
    rows = ""
    for who in ("sarah", "clerk", "judge"):
        rows += "<h3>%s</h3><div class=\"grid\">%s</div>" % (who.capitalize(), "".join(fig("%s|%s" % (who, p), "pose: " + p) for p in POSES))
    rows += "<h3>Sarah's moods (pose: down)</h3><div class=\"grid\">%s%s%s</div>" % (
        "".join(fig("mood|%d" % m, "mood: %d" % m) for m in MOODS), fig("sit|hold", "sit, pose: hold"), fig("walk", "walk"))
    pieces = "".join(scene("piece|" + k, k) for k in PIECES)
    css = io.open(os.path.join(HERE, "people.css"), encoding="utf-8").read()
    page = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Drawing gallery</title>
<style>%s
body{margin:0;font:16px/25px "Public Sans",system-ui,-apple-system,"Segoe UI",sans-serif;color:#000F5D;background:#fff}
main{max-width:1500px;margin:0 auto;padding:28px 32px 80px}
h1{font-size:32px;margin:0 0 6px}h2{font-size:24px;margin:44px 0 6px;padding-top:20px;border-top:1px solid #d9dde8}h3{font-size:17px;margin:22px 0 8px}
p{margin:0 0 12px;max-width:80ch;color:#3d4870}
.pilot{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.pilot.four{grid-template-columns:repeat(2,minmax(0,1fr))}
.pieces{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:14px}
.s{margin:0}.r{aspect-ratio:600/320;border:1px solid #d9dde8;border-radius:8px;overflow:hidden;background:#f7f8fb}
.r svg,.r img{display:block;width:100%%;height:100%%;object-fit:cover}
.r.empty{display:grid;place-items:center;color:#5c6685;border-style:dashed}
figcaption{font-size:14px;line-height:20px;color:#3d4870;margin-top:6px}figcaption b{color:#000F5D}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(112px,1fr));gap:10px}
.f{margin:0;text-align:center}.p{height:190px;border:1px solid #d9dde8;border-radius:8px;background:#f7f8fb;padding:6px}
.p svg{display:block}
@media (max-width:900px){.pilot{grid-template-columns:1fr}}
</style></head><body><main>
<h1>Drawing gallery</h1>
<p>Everything here is drawn on this machine when the page is built. A scene is a short list of pieces in a file; a piece is a small drawing function. Nothing on this page is for readers.</p>
<h2>Pilot: one scene, four ways</h2>
<p>The scene is step 5 of the scrolling story: it is late, and Sarah turns to a tool on her phone.</p>
<div class="pilot four">%s</div>
<h3>A second scene with our own parts: the word is defined</h3>
<div class="pilot">%s</div>
__LIVE__
<h2>The people: every pose</h2>
<p>Each person breathes, blinks and tilts their head. Poses that hold something move their arms.</p>
%s
<h2>Room pieces, and our own parts</h2>
<div class="pieces">%s</div>
</main></body></html>
""" % (css, pilot, scene("day", "Daytime, with the court's glossary on a stand"), rows, pieces)
    # The story's rooms in option 6's style, drawn and moved by live-rooms.js.
    names = [("home_worry", "Home, day: the form worries her"), ("home_glad", "Home, day: she understands"), ("night_unsure", "Home, night: unsure"), ("night_upset", "Home, night: upset"),
             ("hall", "The clerk's office"), ("office", "A law office"), ("court", "The courtroom"), ("home_end", "Home, evening: at ease")]
    live = "".join('<figure class="s"><div class="r" data-bg="%s"></div><figcaption><b>%s</b></figcaption></figure>' % n for n in names)
    code = "\n".join(io.open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("live-lib.js", "live-rooms.js"))
    if "</script" in code:
        sys.exit("gallery not built: the live room script would close its own tag")
    live = ('<h2>The eight rooms of the scrolling story, in option 6\'s style</h2><p>Each one is live. Click a person to see what they do; move the pointer to stir curtains and plants.</p>'
            '<div class="pilot four">%s</div><script type="module">\n%s\n</script>' % (live, code))
    page = page.replace("__LIVE__", live)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    print("wrote %s, %d bytes: %d figures, %d scenes and pieces, model picture %s" % (os.path.basename(OUT), len(page), len(P), len(Sc), "included" if os.path.exists(model) else "not made yet"))


if __name__ == "__main__":
    main()
