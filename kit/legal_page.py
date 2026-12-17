"""out/legal.html: the framework for legal soundness, and what the review found. Written from legal.json and the
review's results, nothing typed."""
import pages
from pages import esc

CSS = """
.q{border:2px solid var(--ink);border-radius:8px;padding:16px 18px;margin:0 0 16px}
.q h3{margin:0 0 4px;font-size:20px;line-height:28px;font-weight:800}
.q .basis{font-size:14px;line-height:21px;color:var(--muted);margin:8px 0 0}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:14px 0}
.three div{border:1px solid var(--line);border-radius:6px;padding:12px 14px;background:var(--soft)}
.three b{display:block;font-size:16px;margin-bottom:4px}
.el{font-size:13.5px;line-height:20px}
@media (max-width:820px){.three{grid-template-columns:1fr}}
"""
WORD = {"changed": "changed", "missing": "dropped", "added": "added"}
LINE = {"specific": "speaks to one person's situation", "interprets": "interprets", "directs": "says what to do", "supplies_words": "supplies words"}


def page(pack, result):
    import legal
    F = legal.F
    rows = result["rows"]
    s = legal.summary(rows)
    n = len(rows)
    q1, q2, q3 = F["questions"]
    name = {e["id"]: e["name"] for e in q2["elements"]}
    what = "new drafts" if result["of"] == "drafts" else "simpler sentences in this pack"
    out = [pages.head("Is the simpler wording legally sound?", "Court text kit, draft for review. Not a legal opinion",
                      "A framework for legal soundness",
                      "Three questions asked of every simpler sentence, where each comes from, and what the review found on the %d %s. "
                      "Nobody who wrote this is a lawyer. It is a method for the people who approve the wording, and it is meant to be corrected by court staff or a lawyer."
                      % (n, what)).replace("</style>", CSS + "</style>")]
    out.append("<div class=\"three\">%s</div>" % "".join("<div><b>%s</b>%s</div>" % (esc(q["name"]), esc(q["asks"])) for q in F["questions"]))
    out.append("<div class=\"note\"><b>The question this framework cannot answer.</b> %s</div>" % esc(q1["open_question"]))

    if result.get("model"):
        out.append("<h2>What the review found <small>%d %s</small></h2>" % (n, what))
        out.append("<div class=\"tiles\">%s</div>" % "".join("<div class=\"tile\"><b>%s</b><span>%s</span></div>" % t for t in [
            (s["clean"], "keep every legal element and cross no line"), (s["element_flagged"], "have an element changed, dropped or added"),
            (s["line_crossed"], "cross a line of Indiana's guide"), (s["tier"]["law"], "define a term or cite the law"),
            (s["tier"]["duty"], "carry a duty, a time or a consequence"), (s["tier"]["process"], "describe the process")]))
        out.append("<p class=\"sub\">Read by a model on this computer (%s). A model's reading is a second opinion: in this project's own trials it missed some changes of meaning, and it also marks differences a person would call harmless. Every marked sentence below is for a person to judge.</p>" % esc(result["model"]))

    out.append("<h2>%s</h2><p class=\"sub\">%s</p><p class=\"basis\">Where it comes from: %s</p>" % (esc(q1["name"]), esc(q1["asks"]), esc(q1["basis"])))
    out.append("<div class=\"tw\"><table><thead><tr><th>Check</th><th>What it requires</th><th>The line it comes from</th>%s</tr></thead><tbody>%s</tbody></table></div>" % (
        "<th>Marked</th>" if result.get("model") else "",
        "".join("<tr><td><b>%s</b></td><td>%s</td><td>%s</td>%s</tr>" % (esc(c["name"]), esc(c["says"]), esc(c["line"]),
                ("<td class=\"num\">%s</td>" % {"general": s["by_element"].get("line: specific", 0), "no_interpretation": s["by_element"].get("line: interprets", 0),
                                               "no_direction": s["by_element"].get("line: directs", 0), "no_words": s["by_element"].get("line: supplies_words", 0)}.get(c["id"], "held by the site")) if result.get("model") else "")
                for c in q1["checks"])))

    out.append("<h2>%s</h2><p class=\"sub\">%s</p><p class=\"basis\">Where it comes from: %s</p>" % (esc(q2["name"]), esc(q2["asks"]), esc(q2["basis"])))
    out.append("<div class=\"tw\"><table><thead><tr><th>Element</th><th>What must stay</th><th>An example from this project</th>%s</tr></thead><tbody>%s</tbody></table></div>" % (
        "<th>Marked</th>" if result.get("model") else "",
        "".join("<tr><td><b>%s</b></td><td>%s</td><td>%s</td>%s</tr>" % (esc(e["name"]), esc(e["says"]), esc(e["example"]),
                ("<td class=\"num\">%d</td>" % s["by_element"].get(e["id"], 0)) if result.get("model") else "") for e in q2["elements"])))

    out.append("<h2>%s</h2><p class=\"sub\">%s</p><p class=\"basis\">Where it comes from: %s</p>" % (esc(q3["name"]), esc(q3["asks"]), esc(q3["basis"])))
    out.append("<div class=\"tw\"><table><thead><tr><th>Kind of sentence</th><th>What it is</th><th>Who approves a simpler version</th><th>In this pack</th></tr></thead><tbody>%s</tbody></table></div>" % "".join(
        "<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td class=\"num\">%d</td></tr>" % (esc(t["name"]), esc(t["what"]), esc(t["who"]), s["tier"][t["id"]]) for t in q3["tiers"]))

    if result.get("model"):
        tname = {t["id"]: t["name"] for t in q3["tiers"]}

        def card(r):
            e, x = legal.flags(r)
            rv = r["review"]
            marks = "".join("<span class=\"tag bad\">%s: %s</span> " % (esc(name[k]), WORD[rv["elements"][k]]) for k in e) + "".join("<span class=\"tag c\">%s</span> " % esc(LINE[k]) for k in x)
            return ("<div class=\"card\"><div class=\"pair\"><div><h3>The court</h3><p>%s</p></div><div><h3>Simpler</h3><p>%s</p></div></div>"
                    "<p class=\"says\">%s%s</p><p class=\"where\">%s. %s: %s.</p></div>"
                    % (esc(r["court"]), esc(r["plain"]), marks, (" " + esc(rv["note"])) if rv.get("note") and rv["note"].lower().strip(". ") != "none" else "",
                       esc(r["key"]), esc(tname[r["tier"]]), esc(r["tier_why"])))

        flagged = [r for r in rows if any(legal.flags(r))]
        order = {"law": 0, "duty": 1, "process": 2}
        flagged.sort(key=lambda r: (order[r["tier"]], -len(legal.flags(r)[0]) - 2 * len(legal.flags(r)[1])))
        out.append("<h2>Sentences the review marked <small>%d</small></h2><p class=\"sub\">Weightiest first. Each is a question for a person: is the marked difference real, and does it matter?</p>%s"
                   % (len(flagged), "".join(card(r) for r in flagged) or "<p>None.</p>"))
        clean = [r for r in rows if not any(legal.flags(r))]
        out.append("<details><summary>Sentences with nothing marked (%d)</summary><div class=\"tw\"><table><thead><tr><th>Sentence</th><th>The court</th><th>Simpler</th><th>Kind</th></tr></thead><tbody>%s</tbody></table></div></details>"
                   % (len(clean), "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (esc(r["key"]), esc(r["court"]), esc(r["plain"]), esc(tname[r["tier"]])) for r in clean)))

    out.append("<h2>What this rests on</h2><div class=\"tw\"><table><thead><tr><th>Source</th><th>Read</th><th>Used for</th></tr></thead><tbody>%s</tbody></table></div>" % "".join(
        "<tr><td><a href=\"%s\" rel=\"noopener\">%s</a></td><td>%s</td><td>%s</td></tr>" % (esc(x["url"]), esc(x["name"]), esc(x["read"]), esc(x["used_for"])) for x in F["sources"]))
    out.append("<h3>Not read</h3><ul>%s</ul><h3>Limits</h3><ul>%s</ul>" % ("".join("<li>%s</li>" % esc(x) for x in F["not_read"]), "".join("<li>%s</li>" % esc(x) for x in F["limits"])))
    out.append("</main></body></html>\n")
    return "\n".join(out)
