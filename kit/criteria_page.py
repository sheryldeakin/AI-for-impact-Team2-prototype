"""out/criteria.html: the criteria for a simpler sentence, each with its reason and source, and how the pack's
shown sentences do against the ones a script can check. Written from criteria.json and the survey, nothing typed."""
import re

import pages
from pages import esc

EXTRA_CSS = """
.flow{max-width:980px;margin:18px 0 6px}.flow svg{width:100%;height:auto;display:block}
.crit td:first-child{width:22%}.crit td:nth-child(4){width:15%}
.lvl{font-size:13.5px;line-height:20px}.lvl b{font-variant-numeric:tabular-nums}
abbr[title]{text-decoration:underline dotted var(--staff);text-underline-offset:3px;cursor:help;color:var(--staff)}
.ex{margin:8px 0 0;padding:8px 10px;background:var(--soft);border-radius:4px;font-size:14.5px;line-height:22px}
.ex i{font-style:normal;color:var(--muted);font-size:12.5px;letter-spacing:.04em;text-transform:uppercase;display:block}
.bars{display:grid;grid-template-columns:150px 1fr 1fr;gap:6px 14px;align-items:center;max-width:760px;font-size:14.5px}
.bars .h{font-size:12.5px;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);font-weight:700}
.bar2{display:flex;align-items:center;gap:8px}.bar2 span{display:block;height:16px;border-radius:0 4px 4px 0;background:var(--ink)}
.bar2.mid span{background:var(--gold)}.bar2.over span{background:var(--bad)}.bar2 b{font-variant-numeric:tabular-nums}
"""

FLOW = """<div class="flow"><svg viewBox="0 0 980 250" role="img" aria-label="How one sentence is judged">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#000F5D"/></marker></defs>
<g font-family="Public Sans,system-ui,sans-serif" font-size="14" fill="#000F5D">
<rect x="4" y="80" width="150" height="70" rx="6" fill="#f7f8fb" stroke="#000F5D"/><text x="79" y="110" text-anchor="middle" font-weight="700">A draft of the</text><text x="79" y="129" text-anchor="middle" font-weight="700">simpler sentence</text>
<path d="M154 115H196" stroke="#000F5D" stroke-width="1.6" marker-end="url(#a)"/>
<rect x="198" y="64" width="220" height="102" rx="6" fill="#fff" stroke="#000F5D" stroke-width="2"/><text x="308" y="90" text-anchor="middle" font-weight="800">1. It says what</text><text x="308" y="109" text-anchor="middle" font-weight="800">the court says</text><text x="308" y="132" text-anchor="middle" font-size="12.5" fill="#3d4870">%(n_true)d criteria: scripts,</text><text x="308" y="149" text-anchor="middle" font-size="12.5" fill="#3d4870">two readers, then a person</text>
<path d="M418 115H460" stroke="#000F5D" stroke-width="1.6" marker-end="url(#a)"/><text x="439" y="106" text-anchor="middle" font-size="12">all hold</text>
<rect x="462" y="64" width="220" height="102" rx="6" fill="#fff" stroke="#000F5D" stroke-width="2"/><text x="572" y="90" text-anchor="middle" font-weight="800">2. It is easier</text><text x="572" y="109" text-anchor="middle" font-weight="800">to read</text><text x="572" y="132" text-anchor="middle" font-size="12.5" fill="#3d4870">%(n_easier)d criteria: grade 6 goal,</text><text x="572" y="149" text-anchor="middle" font-size="12.5" fill="#3d4870">grade 9 limit, and the rest</text>
<path d="M682 115H744" stroke="#000F5D" stroke-width="1.6" marker-end="url(#a)"/><text x="713" y="106" text-anchor="middle" font-size="12">goals met</text>
<rect x="746" y="80" width="230" height="70" rx="6" fill="#e7f3e7" stroke="#0b6b0b"/><text x="861" y="110" text-anchor="middle" font-weight="700">To the review page,</text><text x="861" y="129" text-anchor="middle" font-weight="700">shown once a person approves</text>
<path d="M308 166V206" stroke="#000F5D" stroke-width="1.6" marker-end="url(#a)"/><text x="316" y="190" font-size="12">one does not hold</text>
<rect x="198" y="208" width="220" height="38" rx="6" fill="#fdecec" stroke="#a4161a"/><text x="308" y="232" text-anchor="middle" font-weight="700">The court's words are shown</text>
<path d="M572 64V30H79V78" fill="none" stroke="#000F5D" stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#a)"/><text x="326" y="22" text-anchor="middle" font-size="12">a goal is missed: drafted again, up to three times, then marked for the reviewer</text>
<path d="M572 166V226H420" fill="none" stroke="#000F5D" stroke-width="1.6" marker-end="url(#a)"/><text x="580" y="200" font-size="12">over the grade 9 or 40-word limit</text>
</g></svg></div>"""


def mark_terms(text, terms):
    """The sentence with each of the court's terms carrying the court's definition, shown on pointing at it."""
    if not terms.pat:
        return esc(text)
    out, last = [], 0
    for m in terms.pat.finditer(text):
        d = terms.defs[m.group(1).lower()]["definition"]
        out.append(esc(text[last:m.start()]))
        out.append("<abbr title=\"%s\">%s</abbr>" % (esc(d), esc(m.group(0))))
        last = m.end()
    out.append(esc(text[last:]))
    return "".join(out)


def page(s, c):
    C = __import__("criteria").CRITERIA
    rows, terms, pack = s["rows"], s["terms"], s["pack"]
    by_key = {r["key"]: r for r in rows}
    n = len(rows)
    goal, limit = pack.get("reading_grade_goal", 6), pack.get("reading_grade_limit", 9)
    head = pages.head("Criteria for the simpler wording", "Court text kit, draft for review",
                      "What a simpler sentence has to meet",
                      "Two groups of criteria. The first keeps the sentence true to the court's. The second makes it easier to read, and comes from what courts and the federal plain language guide publish. "
                      "Below each criterion is why it is there, where it comes from, and how the %d simpler sentences in this pack do against it today." % n)
    out = [head.replace("</style>", EXTRA_CSS + "</style>")]

    def level_count(cid):
        v = c["by"].get(cid)
        return v or {"fail": 0, "miss": 0, "signal": 0}

    out.append("<div class=\"tiles\">%s</div>" % "".join("<div class=\"tile\"><b>%s</b><span>%s</span></div>" % t for t in [
        (n, "simpler sentences checked"),
        (c["meets_every_scripted_goal"], "meet every goal a script can check"),
        (n - c["meets_every_scripted_goal"] - c["would_not_be_shown"], "miss a goal and would be drafted again"),
        (c["would_not_be_shown"], "are over a limit and would not be shown"),
        (len(terms.defs), "terms the court itself defines")]))
    out.append("<p class=\"note\">These counts cover only what a script can check. Whether the meaning is the same is checked by the two readers and a person, as before, and is not counted here. Nothing on the live site has changed.</p>")

    out.append("<h2>How one sentence is judged</h2>")
    out.append(FLOW % {"n_true": len(C["groups"][0]["criteria"]), "n_easier": len(C["groups"][1]["criteria"])})

    for gi, g in enumerate(C["groups"]):
        out.append("<h2>%d. %s <small>%d criteria</small></h2><p class=\"sub\">%s</p>" % (gi + 1, esc(g["name"]), len(g["criteria"]), esc(g["rule"])))
        trs = []
        for cr in g["criteria"]:
            v = level_count(cr["id"])
            if cr["how"].startswith("script") and cr["id"] in ("numbers", "no_advice", "own_words"):
                did = "<span class=\"tag ok\">all %d pass</span><br><small>checked on every run by the kit's rules</small>" % n
            elif cr["how"] == "not checked yet":
                did = "<span class=\"tag p\">not checked yet</span>"
            elif not cr["how"].startswith("script"):
                did = "<small>checked by readers and a person, not counted here</small>"
            else:
                bits = []
                if v["fail"]:
                    bits.append("<span class=\"tag bad\">%d over the limit</span>" % v["fail"])
                if v["miss"]:
                    bits.append("<span class=\"tag p\">%d miss the goal</span>" % v["miss"])
                if v["signal"]:
                    bits.append("<span class=\"tag c\">%d to put to a reader</span>" % v["signal"])
                ok = n - v["fail"] - v["miss"] - v["signal"]
                bits.append("<span class=\"tag ok\">%d meet it</span>" % ok)
                did = "<br>".join(bits)
            ex = ""
            if cr.get("example") and cr["example"]["key"] in by_key:
                r = by_key[cr["example"]["key"]]
                ex = "<div class=\"ex\"><i>The court</i>%s<i>Simpler</i>%s<i>%s</i></div>" % (esc(r["court"]), mark_terms(r["plain"], terms), esc(cr["example"]["note"]))
            trs.append("<tr><td><b>%s</b><br><small>%s</small></td><td>%s%s</td><td>%s<br><small>%s</small></td><td class=\"lvl\">%s</td></tr>"
                       % (esc(cr["name"]), esc(cr["how"].capitalize()), esc(cr["says"]), ex, esc(cr["why"]), esc(cr["source"]), did))
        out.append("<div class=\"tw\"><table class=\"crit\"><thead><tr><th>Criterion</th><th>What it requires</th><th>Why, and where it comes from</th><th>The %d today</th></tr></thead><tbody>%s</tbody></table></div>" % (n, "".join(trs)))

    # the court's terms and the two grades
    out.append("<h2>%s</h2><p class=\"sub\">%s</p>" % (esc(C["terms"]["name"]), esc(C["terms"]["says"])))
    used = {}
    for r in rows:
        for t in r["terms"]:
            used[t] = used.get(t, 0) + 1
    with_t = [r for r in rows if r["terms"]]
    out.append("<p>%d of the %d sentences use at least one of the court's terms. Point at a dotted word to read the court's own definition, which is what a site would show:</p>" % (len(with_t), n))
    for r in sorted(with_t, key=lambda r: -len(r["terms"]))[:3]:
        out.append("<div class=\"card\">%s<p class=\"where\">Grade %.1f as written, %.1f with the court's terms set aside.</p></div>" % (mark_terms(r["plain"], terms), r["grade_as_written"], r["grade"]))

    def bands(key):
        a = sum(1 for r in rows if r[key] <= goal)
        b = sum(1 for r in rows if goal < r[key] <= limit)
        return a, b, n - a - b

    raw, adj = bands("grade_as_written"), bands("grade")
    mean = lambda k: sum(r[k] for r in rows) / n  # noqa: E731
    lab = ["At or under grade %s (the goal)" % goal, "Over %s, up to %s" % (goal, limit), "Over grade %s (the limit)" % limit]
    cls = ["", "mid", "over"]
    bars = ["<div class=\"h\"></div><div class=\"h\">As written (average %.1f)</div><div class=\"h\">The court's terms set aside (average %.1f)</div>" % (mean("grade_as_written"), mean("grade"))]
    for i in range(3):
        bars.append("<div>%s</div>" % esc(lab[i]))
        for v in (raw[i], adj[i]):
            bars.append("<div class=\"bar2 %s\"><span style=\"width:%d%%\"></span><b>%d</b></div>" % (cls[i], round(70 * v / n), v))
    out.append("<h3>The reading grade of the %d sentences, counted both ways</h3><div class=\"bars\">%s</div>" % (n, "".join(bars)))
    out.append("<details><summary>The %d terms used in these sentences, with the court's definition of each</summary><div class=\"tw\"><table><thead><tr><th>Term</th><th>Used in</th><th>The court's definition</th><th>From</th></tr></thead><tbody>%s</tbody></table></div></details>"
               % (len(used), "".join("<tr><td><b>%s</b></td><td class=\"num\">%d</td><td>%s</td><td>%s</td></tr>" % (esc(t), k, esc(terms.defs[t]["definition"][:260]), esc(pack["documents"].get(terms.defs[t]["from"], {}).get("name", terms.defs[t]["from"]))) for t, k in sorted(used.items(), key=lambda kv: -kv[1]))))

    # the verdicts
    v = C["verdicts"]
    out.append("<h2>%s</h2><div class=\"tw\"><table><thead><tr><th>Verdict</th><th>What it means</th><th>What happens</th></tr></thead><tbody>"
               "<tr><td class=\"v-same\">Same</td><td>%s</td><td>Shown, once a person approves.</td></tr>"
               "<tr><td class=\"v-minor\">Minor</td><td>%s</td><td>Shown, once a person approves. Listed first on the review page with the reader's note.</td></tr>"
               "<tr><td class=\"v-different\">Different</td><td>%s</td><td>Not shown, unless a person records a reason.</td></tr></tbody></table></div>" % (esc(v["name"]), esc(v["same"]), esc(v["minor"]), esc(v["different"])))

    # the sentences themselves
    def marks(r, levels):
        return "".join("<div class=\"lvl\"><span class=\"tag %s\">%s</span> %s</div>" % ({"fail": "bad", "miss": "p", "signal": "c"}[m["level"]], esc(name_of(C, m["id"])), esc(m["note"])) for m in r["marks"] if m["level"] in levels)

    def table(rs, levels):
        return "<div class=\"tw\"><table><thead><tr><th>Sentence</th><th>The court</th><th>Simpler, today</th><th>What is marked</th></tr></thead><tbody>%s</tbody></table></div>" % "".join(
            "<tr><td><b>%s</b><br><small>grade %.1f<br>(%.1f as written)</small></td><td>%s</td><td>%s</td><td>%s</td></tr>" % (esc(r["key"]), r["grade"], r["grade_as_written"], esc(r["court"]), mark_terms(r["plain"], terms), marks(r, levels)) for r in rs)

    over = sorted([r for r in rows if any(m["level"] == "fail" for m in r["marks"])], key=lambda r: -r["grade"])
    miss = sorted([r for r in rows if r not in over and any(m["level"] == "miss" for m in r["marks"])], key=lambda r: -r["grade"])
    sig = [r for r in rows if r not in over and r not in miss and r["marks"]]
    clean = [r for r in rows if not r["marks"]]
    out.append("<h2>The sentences <small>%d</small></h2>" % n)
    out.append("<h3>Over a limit: these would not be shown until redrafted <small>%d</small></h3>%s" % (len(over), table(over, ("fail", "miss", "signal")) if over else "<p>None.</p>"))
    out.append("<details><summary>Miss a goal: these would be drafted again (%d)</summary>%s</details>" % (len(miss), table(miss, ("miss", "signal"))))
    out.append("<details><summary>Meet every scripted goal, with a pattern to put to a reader (%d)</summary>%s</details>" % (len(sig), table(sig, ("signal",))))
    out.append("<details><summary>Nothing marked (%d)</summary>%s</details>" % (len(clean), table(clean, ())))

    out.append("<h2>What these criteria do not cover</h2><ul>%s</ul>" % "".join("<li>%s</li>" % esc(x) for x in C["not_covered"]))
    out.append("<p class=\"where\">Sources for every criterion: <code>kit/criteria-sources.md</code>. The criteria themselves: <code>kit/criteria.json</code>.</p></main></body></html>")
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out))


def name_of(C, cid):
    for g in C["groups"]:
        for cr in g["criteria"]:
            if cr["id"] == cid:
                return cr["name"]
    return cid
