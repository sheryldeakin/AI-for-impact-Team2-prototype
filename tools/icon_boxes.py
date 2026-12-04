"""Measure each petition illustration's drawn area and write src/icon-boxes.json.

    python -I tools/icon_boxes.py [chrome path]

The illustrations are drawn in the middle of a 160 x 96 canvas, so most of each picture is empty
and it looks small on the page. This loads every one in a browser, reads the box its shapes cover,
and records a square view box around it (with room for the line width). build.py applies the view
box when it embeds the picture. Run it again when an illustration is added or changed.
"""
import json
import os
import re
import sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SRC = os.path.join(ROOT, "sources", "illustrations")
CHROME = sys.argv[1] if len(sys.argv) > 1 else (os.environ.get("CHROME_PATH") or ("C:/Program Files/Google/Chrome/Application/chrome.exe" if os.name == "nt" else None))
PAD = 7

amap = json.load(open(os.path.join(SRC, "asset-map.json"), encoding="utf-8"))
svgs = {}
for key, rel in amap.items():
    if key.startswith("ic-") and key not in ("ic-guide", "ic-send"):
        text = open(os.path.join(SRC, rel), encoding="utf-8").read()
        svgs[key] = re.sub(r"<metadata>.*?</metadata>", "", text, flags=re.S)

boxes = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME)
    pg = b.new_page()
    pg.set_content("<div id='h'></div>")
    for key, text in svgs.items():
        box = pg.evaluate(
            "(t) => { const h = document.getElementById('h'); h.innerHTML = t; const s = h.querySelector('svg');"
            " const r = s.getBBox(); return [r.x, r.y, r.width, r.height]; }", text)
        x, y, w, h = box
        side = max(w, h) + 2 * PAD
        cx, cy = x + w / 2, y + h / 2
        boxes[key] = "%g %g %g %g" % (round(cx - side / 2, 1), round(cy - side / 2, 1), round(side, 1), round(side, 1))
    b.close()

out = os.path.join(ROOT, "src", "icon-boxes.json")
with open(out, "w", encoding="utf-8", newline="\n") as fh:
    json.dump(boxes, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote %d view boxes to src/icon-boxes.json" % len(boxes))
