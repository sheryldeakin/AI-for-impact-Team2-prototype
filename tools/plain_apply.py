"""Apply a round of rewording to the plain-words versions, and rewrite the pairs file the checkers read.

usage: python tools/plain_apply.py [sources/plain-roundN.json]
The round file maps a quotation's key to its new plain version; "_hold" lists the keys whose plain version is
kept in the file but not shown on the site until court staff approve it. What an entry said before is appended
to sources/plain-first-drafts.json (a list per key, oldest first). With no round file it only rewrites the
pairs file. Refuses a key that is not a quotation.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAIN = os.path.join(ROOT, "src", "plain.json")
DRAFTS = os.path.join(ROOT, "sources", "plain-first-drafts.json")
d = json.load(open(PLAIN, encoding="utf-8"))
if len(sys.argv) > 1:
    fx = json.load(open(sys.argv[1], encoding="utf-8"))
    hold = fx.pop("_hold", None)
    asis = fx.pop("_asis", None)     # quotations already plain: shown as the court wrote them, with no plain version
    fx.pop("_about", None)
    if asis is not None:
        d["_asis"] = sorted(set(d.get("_asis", []) + asis))
    names = subprocess.run(["node", "-e", "global.window=global; require('./src/inputs.js'); require('./src/petition-data.js'); console.log(Object.keys(window.PETITION3.QUOTES).join(' '))"],
                           cwd=ROOT, check=True, capture_output=True, text=True).stdout.split()
    bad = [k for k in list(fx) + (hold or []) if k not in names]
    if bad:
        sys.exit("not quotations: %s" % bad)
    drafts = json.load(open(DRAFTS, encoding="utf-8")) if os.path.exists(DRAFTS) else {}
    n = 0
    for k, v in fx.items():
        if d.get(k) != v:
            if k in d:
                was = drafts.get(k, [])
                was = was if isinstance(was, list) else [was]
                drafts[k] = was + [d[k]]
            d[k] = v
            n += 1
    if hold is not None:
        d["_hold"] = hold
    json.dump(drafts, open(DRAFTS, "w", encoding="utf-8", newline="\n"), indent=1, ensure_ascii=False)
    rows = ["  %s: %s" % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in d.items()]
    open(PLAIN, "w", encoding="utf-8", newline="\n").write("{\n" + ",\n".join(rows) + "\n}\n")
    print("%d plain versions reworded; %d held back from the site" % (n, len(d.get("_hold", []))))
js = ("global.window=global; require('./src/inputs.js'); require('./src/petition-data.js'); const fs=require('fs');"
      "const Q=window.PETITION3.QUOTES, P=JSON.parse(fs.readFileSync('src/plain.json','utf8'));"
      "fs.writeFileSync('sources/plain-pairs.json', JSON.stringify(Object.keys(Q).map((k,i)=>({n:i+1,key:k,court:Q[k].text,plain:P[k]})).filter(p=>typeof p.plain==='string'),null,1));")
subprocess.run(["node", "-e", js], cwd=ROOT, check=True)
print("pairs file rewritten")
