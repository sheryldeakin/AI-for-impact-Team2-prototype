"""out/legal.html: the framework for legal soundness, and what the one review found. Written from legal.json and
the readings saved in the pack, nothing typed."""
import pages
from pages import esc

CSS = """
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:14px 0}
.three div{border:1px solid var(--line);border-radius:6px;padding:12px 14px;background:var(--soft)}
.three b{display:block;font-size:16px;margin-bottom:4px}
.basis{font-size:14px;line-height:21px;color:var(--muted);margin:0 0 10px}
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
    readers = result.get("readers", [])
    with_el = result.get("readers_with_elements", [])
    out = [pages.head("Is the simpler wording legally sound?", "Court text kit, draft for review. Not a legal opinion",
                      "A self-check for legal soundness, before court staff",
                      "Three questions asked of every simpler sentence, where each comes from, and what the readers marked on the %d simpler sentences in this pack. "
                      "Nobody who wrote this is a lawyer. It is a method for the people who approve the wording, and it is meant to be corrected by court staff or a lawyer." % n
                      ).replace("</style>", CSS + "</style>")]
    out.append("<div class=\"three\">%s</div>" % "".join("<div><b>%s</b>%s</div>" % (esc(q["name"]), esc(q["asks"])) for q in F["questions"]))
    out.append("<div class=\"note\"><b>The question this self-check cannot answer.</b> %s</div>" % esc(q1["open_question"]))
    out.append("<div class=\"card\"><b>Where this stands.</b> %s<p style=\"margin-top:10px\"><b>Next steps, in order:</b></p><ol>%s</ol></div>" % (esc(F["status"]), "".join("<li>%s</li>" % esc(x) for x in F.get("next_steps", []))))
    out.append("<h2>One review, read three ways</h2><p class=\"sub\">Each simpler sentence is read once by each reader, a model that did not write it. That one reading records the meaning (what is added, dropped or changed, and a verdict), "
               "ten legal elements, and the lines Indiana's guide draws. The three questions below are three ways of reading the same record. A reader's mark is a question for a person; no sentence is approved because models agree.</p>")

    if readers:
        out.append("<h2>What the readers marked <small>%d sentences</small></h2>" % n)
        out.append("<div class=\"tiles\">%s</div>" % "".join("<div class=\"tile\"><b>%s</b><span>%s</span></div>" % t for t in [
            (s["clean"], "with nothing marked by any reader"), (s["element_flagged"], "with a legal element marked"),
            (s["line_crossed"], "with a line of Indiana's guide marked"), (s["tier"]["law"], "define a term or cite the law"),
            (s["tier"]["duty"], "carry a duty, a time or a consequence"), (s["tier"]["process"], "describe the process")]))
        out.append("<p class=\"sub\">Readers: %s. %s In this project's own trials a reader missed some changes of meaning, and it also marks differences a person would call harmless.</p>"
                   % (esc(", ".join(readers)), ("The ten elements were read by: %s." % esc(", ".join(with_el))) if with_el else "No reader has read the ten elements yet."))

    lines_count = {"general": "line: specific", "no_interpretation": "line: interprets", "no_direction": "line: directs", "no_words": "line: supplies_words"}
    out.append("<h2>%s</h2><p class=\"sub\">%s</p><p class=\"basis\">Where it comes from: %s</p>" % (esc(q1["name"]), esc(q1["asks"]), esc(q1["basis"])))
    out.append("<div class=\"tw\"><table><thead><tr><th>Check</th><th>What it requires</th><th>The line it comes from</th><th>Marked</th></tr></thead><tbody>%s</tbody></table></div>" % "".join(
        "<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td class=\"num\">%s</td></tr>" % (esc(c["name"]), esc(c["says"]), esc(c["line"]),
        s["by_element"].get(lines_count[c["id"]], 0) if c["id"] in lines_count else "held by the site") for c in q1["checks"]))

    out.append("<h2>%s</h2><p class=\"sub\">%s</p><p class=\"basis\">Where it comes from: %s</p>" % (esc(q2["name"]), esc(q2["asks"]), esc(q2["basis"])))
    out.append("<div class=\"tw\"><table><thead><tr><th>Element</th><th>What must stay</th><th>An example from this project</th><th>Marked</th></tr></thead><tbody>%s</tbody></table></div>" % "".join(
        "<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td class=\"num\">%d</td></tr>" % (esc(e["name"]), esc(e["says"]), esc(e["example"]), s["by_element"].get(e["id"], 0)) for e in q2["elements"]))

    out.append("<h2>%s</h2><p class=\"sub\">%s</p><p class=\"basis\">Where it comes from: %s</p>" % (esc(q3["name"]), esc(q3["asks"]), esc(q3["basis"])))
    out.append("<div class=\"tw\"><table><thead><tr><th>Kind of sentence</th><th>What it is</th><th>Who approves a simpler version</th><th>In this pack</th></tr></thead><tbody>%s</tbody></table></div>" % "".join(
        "<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td class=\"num\">%d</td></tr>" % (esc(t["name"]), esc(t["what"]), esc(t["who"]), s["tier"][t["id"]]) for t in q3["tiers"]))

    tname = {t["id"]: t["name"] for t in q3["tiers"]}

    def card(r):
        e, x = legal.flags(r)
        rv = r["review"]
        marks = "".join("<span class=\"tag bad\">%s: %s</span> " % (esc(name[k]), WORD[rv["elements"][k]["mark"]]) for k in e) + "".join("<span class=\"tag c\">%s</span> " % esc(LINE[k]) for k in x)
        said = "".join("<br><b>%s:</b> %s" % (esc(w), esc(t)) for w, t in rv["notes"][:3])
        verdicts = "; ".join("%s <span class=\"v-%s\">%s</span>" % (esc(w), esc(v), esc(v)) for w, v in sorted(rv["verdicts"].items()))
        return ("<div class=\"card\"><div class=\"pair\"><div><h3>The court</h3><p>%s</p></div><div><h3>Simpler</h3><p>%s</p></div></div>"
                "<p class=\"says\">%s%s</p><p class=\"where\">%s. %s: %s. Verdicts: %s.</p></div>"
                % (esc(r["court"]), esc(r["plain"]), marks, said, esc(r["key"]), esc(tname[r["tier"]]), esc(r["tier_why"]), verdicts or "none"))

    flagged = [r for r in rows if any(legal.flags(r))]
    order = {"law": 0, "duty": 1, "process": 2}
    flagged.sort(key=lambda r: (order[r["tier"]], -len(legal.flags(r)[0]) - 2 * len(legal.flags(r)[1])))
    out.append("<h2>Sentences a reader marked <small>%d</small></h2><p class=\"sub\">Weightiest first. Each is a question for a person: is the marked difference real, and does it matter?</p>%s"
               % (len(flagged), "".join(card(r) for r in flagged) or "<p>None.</p>"))
    clean = [r for r in rows if not any(legal.flags(r))]
    out.append("<details><summary>Sentences with nothing marked (%d)</summary><div class=\"tw\"><table><thead><tr><th>Sentence</th><th>The court</th><th>Simpler</th><th>Kind</th></tr></thead><tbody>%s</tbody></table></div></details>"
               % (len(clean), "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (esc(r["key"]), esc(r["court"]), esc(r["plain"]), esc(tname[r["tier"]])) for r in clean)))

    out.append("<h2>What this rests on</h2><div class=\"tw\"><table><thead><tr><th>Source</th><th>Read</th><th>Used for</th></tr></thead><tbody>%s</tbody></table></div>" % "".join(
        "<tr><td><a href=\"%s\" rel=\"noopener\">%s</a></td><td>%s</td><td>%s</td></tr>" % (esc(x["url"]), esc(x["name"]), esc(x["read"]), esc(x["used_for"])) for x in F["sources"]))
    out.append("<h3>Not read</h3><ul>%s</ul><h3>Limits</h3><ul>%s</ul>" % ("".join("<li>%s</li>" % esc(x) for x in F["not_read"]), "".join("<li>%s</li>" % esc(x) for x in F["limits"])))
    out.append("</main></body></html>\n")
    return "\n".join(out)
