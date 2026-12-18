"""Two pages for the court: a one-page memo with the one question, and a packet to mark up.

    python -I kit/brief.py kit/packs/<name>

writes docs/court-text-kit-brief.html and docs/court-text-kit-review-packet.html.

Both are written for a judicial officer or court staff who have not seen this project and have two minutes: the
question first, a few sentences as the public would see them, the safeguards, what has not been done, and what is
asked of them. No commands, no file names, no model names, and no link to the technical report, which is for the
project team. Every count and every sentence is read from the pack's outputs and kit/legal.json, and the phrases
quoted from Indiana's guide are read from the project's checked quotations (explainer/claims.json), so nothing on
either page is typed except the sentences that explain. Calls no model.

Optional settings, under "brief" in pack.json:
    reply_to   who receives the court's answer, as it should be printed ("Name, name@example.org")
    reply_by   a date, as it should be printed ("9 January 2027")
    fallback   false to leave out the sentence saying what the site shows if the answer is no
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import legal  # noqa: E402
import pages  # noqa: E402
import wording as kit  # noqa: E402
from pages import esc  # noqa: E402

DATE = "17 December 2026"
BRIEF = "court-text-kit-brief.html"
PACKET = "court-text-kit-review-packet.html"

# The sentences shown on the memo. The choice is judgment; both sentences are read from the pack. A key that is
# missing, or that the public is no longer shown, stops the build.
EXAMPLES = ["judgeDecides", "harassAlone", "registry"]
GUIDE_QUOTES = ("process", "terminology", "no-interp")
# What the automated comparison can mark, in words for someone who has not seen the framework. One entry for each
# of the ten legal elements and each of the four lines of Indiana's guide in kit/legal.json; a missing one stops
# the build.
KEEPS = {"who": "who must act or is affected", "duty": "how strong the requirement is", "condition": "the condition", "exception": "the exception",
         "time": "the deadline or length of time", "amount": "the number or amount", "consequence": "what happens next",
         "scope": "where and what it covers", "term": "the legal term", "source": "who says so (the law, the court, or a recommendation)"}
LINE = {"specific": "whether it speaks to one person's situation", "interprets": "whether it interprets the law", "directs": "whether it tells a person what to do",
        "supplies_words": "whether it tells a person what words to use"}

CSS = """
main{max-width:860px}
h1{font-size:30px;line-height:38px}
h2{margin:30px 0 8px;font-size:19px;line-height:26px;padding-bottom:5px}
.ask{font-size:21px;line-height:31px;font-weight:800;margin:10px 0 12px;padding:14px 18px;border-left:6px solid var(--gold);background:var(--gold-soft);border-radius:0 6px 6px 0}
.lab{display:block;margin:0 0 3px;font-size:12px;line-height:17px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.answers{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:10px 0}
.answers div{border:1px solid var(--line);border-radius:6px;padding:10px 14px;background:var(--soft)}
.answers b{display:block;font-size:17px;margin-bottom:2px}
ul.tight{margin:0 0 10px;padding-left:22px}ul.tight li{margin:0 0 5px;max-width:76ch}
.first{font-size:19px;line-height:28px;font-weight:800;margin:14px 0 6px}
.look{border-left:6px solid var(--gold)}
.asked{margin:8px 0 0;font-size:14.5px;line-height:22px;color:var(--gold-ink)}
.asked b{display:inline-block;margin-right:6px;padding:0 8px;border-radius:999px;background:var(--gold-soft);font-size:12px;letter-spacing:.04em;text-transform:uppercase}
.mark{display:grid;grid-template-columns:auto auto auto;gap:6px 22px;justify-content:start;align-items:center;margin:12px 0 0;padding-top:10px;border-top:1px solid var(--line);font-size:15px}
.mark label{display:inline-flex;gap:7px;align-items:center;cursor:pointer}
.mark input{width:17px;height:17px;accent-color:var(--ink)}
.lines{display:block;margin:8px 0 0}
.lines span{display:block;font-size:13.5px;font-weight:700;margin-bottom:3px}
.lines textarea{min-height:52px}
.who{display:grid;grid-template-columns:2fr 1fr;gap:14px;margin:14px 0 6px;max-width:760px}
.who span{display:block;font-size:13.5px;font-weight:700;margin-bottom:3px}
.printbtn{margin:10px 0 0}
@media (max-width:760px){.answers{grid-template-columns:1fr}.mark{grid-template-columns:1fr}.who{grid-template-columns:1fr}}
@page{size:Letter;margin:0.5in}
@media print{
 body{font-size:11.5px;line-height:16px}main{max-width:none}
 h1{font-size:21px;line-height:26px}.lead{font-size:12.5px;line-height:18px;max-width:none;margin:5px 0 0}.sub{max-width:none;margin:0 0 6px}
 h2{margin:11px 0 4px;padding-bottom:3px;font-size:14.5px;line-height:19px;break-after:avoid}
 .ask{font-size:14.5px;line-height:20px;padding:7px 11px;margin:5px 0 6px}
 .card{padding:6px 9px;margin:0 0 5px}.pair p{font-size:11.5px;line-height:16px}.lab{font-size:9.5px;line-height:13px;margin:0 0 1px}
 .printbtn{display:none}.note{margin:6px 0;padding:6px 10px;max-width:none}.first{font-size:14px;line-height:19px;margin:6px 0 4px}
 textarea,input[type=text]{border:0;border-bottom:1px solid #000F5D;border-radius:0;padding:2px 0}
 .lines textarea{min-height:30px}.lines{margin:4px 0 0}
 a{color:inherit;text-decoration:none}
 /* A printed Letter page is narrower than the phone breakpoint, so the side-by-side layouts are restored here. */
 .pair{grid-template-columns:1fr 1fr;gap:12px}.answers{grid-template-columns:repeat(3,1fr);gap:8px;margin:6px 0}.answers div{padding:6px 9px}.answers b{font-size:13px}
 .mark{grid-template-columns:auto auto auto;margin:6px 0 0;padding-top:5px}.who{grid-template-columns:2fr 1fr}
 .asked,.where{font-size:11px;line-height:15px;margin:4px 0 0}
 p{margin:0 0 5px}ul.tight{margin:0 0 5px}ul.tight li{margin:0 0 2px;max-width:none}
}
"""


def load(*parts):
    return kit.load(os.path.join(*parts))


def gather(pack_dir):
    """Everything both pages show, read once."""
    pack = load(pack_dir, "pack.json")
    plain = load(pack_dir, "out", "plain.json") or []
    quotes = {q["key"]: q for q in load(pack_dir, "out", "quotations.json") or []}
    review = load(pack_dir, "out", "legal.json") or {"rows": []}
    claims = {c["id"]: c for c in (load(ROOT, "explainer", "claims.json") or {}).get("claims", [])}
    missing = [g for g in GUIDE_QUOTES if g not in claims]
    if missing:
        raise SystemExit("STOPPED: the checked quotations from Indiana's guide are missing: " + ", ".join(missing))
    by = {s: [e for e in plain if e["status"] == s] for s in ("shown", "held", "court_words_only")}
    rows = {r["key"]: r for r in review["rows"]}
    if set(rows) != {e["key"] for e in by["shown"]}:
        raise SystemExit("STOPPED: the legal review does not cover the same sentences as the pack shows. Run kit/legal.py, then build again.")
    q1, q2, q3 = legal.F["questions"]
    if set(KEEPS) != {e["id"] for e in q2["elements"]} or set(LINE) != set(legal.LINES):
        raise SystemExit("STOPPED: kit/brief.py does not have plain words for every legal element and guide line in kit/legal.json.")
    return {"pack": pack, "plain": {e["key"]: e for e in plain}, "by": by, "quotes": quotes, "rows": rows,
            "guide": {g: claims[g]["needles"][0] for g in GUIDE_QUOTES}, "guide_url": claims[GUIDE_QUOTES[0]]["url"], "settings": pack.get("brief", {})}


def source(d, key):
    q = d["quotes"][key]
    doc = d["pack"]["documents"].get(q["document"], {})
    return "%s, %s%s" % (doc.get("name", q["document"]), doc.get("title", ""), (", page %s" % q["page"]) if q.get("page") else "")


def questioned(d, key):
    """In plain words, the points on which the automated comparison found a possible difference. Empty when none."""
    r = d["rows"].get(key)
    if not r:
        return ""
    el, lines = legal.flags(r)
    return ", ".join([KEEPS[k] for k in el] + [LINE[k] for k in lines])


def weighty(d):
    """The plainer sentences now shown that carry legal weight, in the order they should be read: a term defined
    or the law cited, then a requirement, a deadline, a limit or a consequence. Within each, the ones the automated
    comparison marked come first; otherwise the order of the court's documents."""
    order = [e["key"] for e in d["by"]["shown"]]

    def marked_first(keys):
        return [k for k in keys if questioned(d, k)] + [k for k in keys if not questioned(d, k)]

    law = marked_first([k for k in order if d["rows"][k]["tier"] == "law"])
    duty = marked_first([k for k in order if d["rows"][k]["tier"] == "duty"])
    return law, duty


def counts(d):
    law, duty = weighty(d)
    return {"quoted": len(d["plain"]), "shown": len(d["by"]["shown"]), "definitions": len(d["by"]["held"]),
            "definitions_drafted": sum(1 for e in d["by"]["held"] if e.get("plain")),
            "court_only": len(d["by"]["court_words_only"]), "law": len(law), "duty": len(duty), "weighty": len(law) + len(duty),
            "look": sum(1 for k in law + duty if questioned(d, k))}


def pair(d, key, right_title):
    e = d["plain"][key]
    return ("<div class=\"pair\"><div><span class=\"lab\">The court's words</span><p>%s</p></div><div><span class=\"lab\">%s</span><p>%s</p></div></div>"
            % (esc(d["quotes"][key]["text"]), esc(right_title), esc(e["plain"]) if e.get("plain") else "<i>No plainer version was drafted.</i>"))


def reply_line(d):
    st = d["settings"]
    to = st.get("reply_to") or ""
    by = st.get("reply_by") or ""
    if to:
        return "Send your answer to %s%s." % (esc(to), (" by %s" % esc(by)) if by else "")
    return "Reply to the person who sent you this page%s." % ((" by %s" % esc(by)) if by else "")


def brief(d):
    c = counts(d)
    pack = d["pack"]
    for key in EXAMPLES:
        if key not in d["plain"] or d["plain"][key]["status"] != "shown" or not d["plain"][key].get("plain"):
            raise SystemExit("STOPPED: the memo shows the sentence '%s' as one the public sees, and the pack no longer has it that way." % key)
    out = [pages.head("A question for the court: plainer wording beside the court's protection order instructions", "For the Indiana courts. Draft, %s" % DATE,
                      "A question for the court: plainer wording beside the court's instructions",
                      "A test website walks a person through Indiana's protection order petition. It is a class project, not a court service.").replace("</style>", CSS + "</style>")]

    out.append("<h2>The question</h2>")
    out.append("<p class=\"ask\">May a website restate the court's own instructions in plainer words, if each plainer sentence is labeled as the website's wording and the court's exact sentence is one press away?</p>")
    out.append("<p class=\"sub\">Indiana's guide <a href=\"%s\" rel=\"noopener\">Legal Information vs. Legal Advice</a> allows a non-lawyer to give a \"%s\" and \"%s\", and not to \"%s\". "
               "It does not say which of these a plainer version of the court's own sentence is.</p>"
               % (esc(d["guide_url"]), esc(d["guide"]["process"]), esc(d["guide"]["terminology"]), esc(d["guide"]["no-interp"])))

    out.append("<h2>What the public would see</h2><p class=\"sub\">%d examples. Each plainer sentence carries the label \"%s\"</p>" % (len(EXAMPLES), esc(pack["label"])))
    out.extend("<div class=\"card\">%s</div>" % pair(d, key, "Plainer wording") for key in EXAMPLES)

    out.append("<h2>Safeguards</h2><ul class=\"tight\">"
               "<li>The court's exact sentence is always one press away, word for word from the court's published documents.</li>"
               "<li>Every number in the court's sentence, including every deadline, is checked to be in the plainer sentence.</li>"
               "<li>No advice is added. Each plainer sentence is checked for words that tell a person what to do.</li>"
               "<li>Legal definitions are not reworded. For those the website shows the court's words only.</li></ul>")

    out.append("<h2>What has not been done</h2><p class=\"sub\">No lawyer and no court staff have reviewed the plainer wording, and it has not been tested with people who file without a lawyer. "
               "It was drafted with an AI model and read by the project team.</p>")

    no = "The website shows the court's exact words only." if d["settings"].get("fallback", True) else "Plainer wording is not used."
    out.append("<h2>What we need from you</h2><p class=\"sub\">One of three answers. One line is enough.</p>")
    out.append("<div class=\"answers\"><div><b>Yes</b>Plainer sentences may be shown as labeled.</div>"
               "<div><b>Yes, with conditions</b>For example: only some kinds of sentence, or only sentences the court has read.</div>"
               "<div><b>No</b>%s</div></div>" % no)
    out.append("<p class=\"sub\">If this is not yours to answer, please tell us who to ask. %s</p>" % reply_line(d))
    out.append("<p class=\"sub\"><b>Attached:</b> a <a href=\"%s\">review packet</a> of %d sentences, each with boxes to mark. Please check the first %d, which state a requirement, a deadline, a limit or a consequence, or define a term. "
               "The other %d are legal definitions the public does not see reworded, and are optional.</p>" % (PACKET, c["weighty"] + c["definitions"], c["weighty"], c["definitions"]))
    out.append("</main></body></html>\n")
    return "\n".join(out)


def mark_card(d, key, i, n, definition=False):
    e = d["plain"][key]
    asked = questioned(d, key)
    first = "Approve the plainer wording" if e.get("plain") else "A plainer version may be written"
    return ("<div class=\"card%s\"><p class=\"where\">%d of %d · %s</p>%s%s"
            "<div class=\"mark\"><label><input type=\"radio\" name=\"m-%s\">%s</label><label><input type=\"radio\" name=\"m-%s\">Change it (write the change below)</label><label><input type=\"radio\" name=\"m-%s\">Court's words only</label></div>"
            "<label class=\"lines\"><span>Change or note</span><textarea name=\"n-%s\" rows=\"2\"></textarea></label></div>"
            % (" look" if asked else "", i, n, esc(source(d, key)), pair(d, key, "Plainer wording, not shown to the public" if definition else "Plainer wording"),
               ("<p class=\"asked\"><b>Look closely</b>%s</p>" % esc(asked)) if asked else "", esc(key), first, esc(key), esc(key), esc(key)))


def packet(d):
    c = counts(d)
    law, duty = weighty(d)
    first = law + duty
    held = [e["key"] for e in d["by"]["held"]]
    out = [pages.head("Review packet: plainer wording for Indiana's protection order instructions", "For the Indiana courts. Draft, %s" % DATE,
                      "Review packet: plainer wording for the protection order instructions",
                      "The court's sentence is on the left, word for word. The plainer sentence is on the right. For each pair, mark one box and write any change. "
                      "The question this packet goes with is in the <a href=\"%s\">one-page memo</a>." % BRIEF).replace("</style>", CSS + "</style>")]
    out.append("<p class=\"first\">Please check the first %d. The other %d are optional.</p>" % (len(first), len(held)))
    out.append("<ul class=\"tight\"><li><b>The first %d</b> are shown to the public now in plainer words. Each states a requirement, a deadline, a limit or a consequence%s.</li>"
               "<li><b>%d of them are marked \"Look closely\"</b> and come first. An automated comparison of the two sentences found a possible difference on the point named. It may be nothing.</li>"
               "<li><b>The other %d</b> are legal definitions. The public sees the court's words only, so nothing changes unless you approve a plainer version.</li></ul>"
               % (len(first), (", or defines a term (the first %d)" % len(law)) if law else "", c["look"], len(held)))
    out.append("<div class=\"who\"><label><span>Your name and office</span><input type=\"text\" name=\"name\"></label><label><span>Date</span><input type=\"text\" name=\"date\"></label></div>")
    out.append("<p class=\"sub\">Print this page and write on it, or mark it on screen and save it as a PDF. %s</p><p class=\"printbtn\"><button type=\"button\" onclick=\"window.print()\">Print or save as PDF</button></p>" % reply_line(d))
    out.append("<div class=\"note\">No lawyer and no court staff have reviewed the plainer wording. It was drafted with an AI model and read by the project team.</div>")

    out.append("<h2>Please check: %d plainer sentences the public sees</h2>" % len(first))
    out.extend(mark_card(d, k, i, len(first)) for i, k in enumerate(first, 1))

    out.append("<h2>Optional: %d legal definitions</h2><p class=\"sub\">The public sees the court's words only for these. A plainer version was drafted for %d of them.</p>" % (len(held), c["definitions_drafted"]))
    out.extend(mark_card(d, k, i, len(held), definition=True) for i, k in enumerate(held, 1))

    out.append("<h2>Not in this packet</h2><p class=\"sub\">%d more plainer sentences describe how the process works: where to file, what a form is for, what happens next. "
               "%d sentences are shown in the court's words only, because they are already plain or they name an offense. Ask and we will send them.</p>" % (c["shown"] - len(first), c["court_only"]))
    out.append("</main></body></html>\n")
    return "\n".join(out)


def run(pack_dir, out_dir=None, quiet=False):
    out_dir = out_dir or os.path.join(ROOT, "docs")
    d = gather(pack_dir)
    made = {}
    for name, text in ((BRIEF, brief(d)), (PACKET, packet(d))):
        with io.open(os.path.join(out_dir, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        made[name] = text
    if not quiet:
        c = counts(d)
        print("docs/%s and docs/%s" % (BRIEF, PACKET))
        print("packet: %d to check (%d define a term or cite the law, %d state a requirement, a deadline, a limit or a consequence; %d marked to look closely), then %d optional definitions"
              % (c["weighty"], c["law"], c["duty"], c["look"], c["definitions"]))
    return d, made


if __name__ == "__main__":
    args, opt = kit.options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    run(os.path.abspath(args[0]))
