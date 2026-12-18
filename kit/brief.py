"""Two pages for court staff: a short brief with the one question, and a packet they can mark up.

    python -I kit/brief.py kit/packs/<name>

writes docs/court-text-kit-brief.html and docs/court-text-kit-review-packet.html.

Both are written for people at the court, who have not seen this project: no commands, no file names, no model
names. Every count and every sentence is read from the same files the report reads (the pack's outputs,
kit/legal.json, kit/trials/evaluation.json), and the three phrases quoted from Indiana's guide are read from the
project's checked quotations (explainer/claims.json), so nothing on either page is typed except the sentences that
explain. Calls no model.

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
REPORT = "court-text-kit-report.html"

# The sentences shown on the brief, and why each was chosen. The choice and the note are judgment; both sentences
# are read from the pack. A key that is missing, or whose status is not the one named, stops the build.
EXAMPLES = [
    ("judgeDecides", "shown", "A title becomes an everyday word: \"judicial officer\" becomes \"judge\". Is that close enough?"),
    ("harassAlone", "shown", "A requirement with a deadline. One long sentence becomes two shorter ones."),
    ("registry", "shown", "\"Unless\" becomes \"only if\", and \"the Petitioner\" becomes \"you\"."),
    ("duration", "shown", "\"Normally\" becomes \"usually\", and the exception becomes its own sentence."),
    ("noService", "shown", "What happens when the respondent is not served."),
    ("stalking", "held", "A definition set by law. The website does not show this plainer version. It shows the court's words only, unless court staff approve a plainer one."),
]
GUIDE_QUOTES = ("process", "terminology", "no-interp")
# What an AI check can mark, in words for someone who has not seen the framework. One entry for each of the ten
# legal elements and each of the four lines of Indiana's guide in kit/legal.json; a missing one stops the build.
KEEPS = {"who": "who must act or is affected", "duty": "how strong the requirement is", "condition": "the condition", "exception": "the exception",
         "time": "the deadline or length of time", "amount": "the number or amount", "consequence": "what happens next",
         "scope": "where and what it covers", "term": "the legal term", "source": "who says so (the law, the court, or a recommendation)"}
LINE = {"specific": "speaks to one person's situation", "interprets": "interprets the law", "directs": "tells a person what to do", "supplies_words": "tells a person what words to use"}

CSS = """
main{max-width:940px}
.ask{font-size:22px;line-height:32px;font-weight:800;margin:14px 0 14px;padding:14px 18px;border-left:6px solid var(--gold);background:var(--gold-soft);border-radius:0 6px 6px 0}
.answers{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:14px 0}
.answers div{border:1px solid var(--line);border-radius:6px;padding:12px 14px;background:var(--soft)}
.answers b{display:block;font-size:17px;margin-bottom:2px}
.why{margin:10px 0 0;font-size:15px;line-height:23px;color:var(--ink-2)}
.why b{color:var(--ink)}
.asked{margin:6px 0 0;font-size:14.5px;line-height:22px;color:var(--gold-ink)}
.notshown{border-color:var(--staff);background:var(--staff-bg)}
ol.plain li{margin:0 0 8px;max-width:76ch}
.mark{display:grid;grid-template-columns:auto auto auto;gap:6px 22px;justify-content:start;align-items:center;margin:12px 0 0;padding-top:10px;border-top:1px solid var(--line);font-size:15px}
.mark label{display:inline-flex;gap:7px;align-items:center;cursor:pointer}
.mark input{width:17px;height:17px;accent-color:var(--ink)}
.lines{margin:8px 0 0}
.lines span{display:block;font-size:13.5px;font-weight:700;margin-bottom:3px}
.lines textarea{min-height:52px}
.who{display:grid;grid-template-columns:2fr 1fr;gap:14px;margin:14px 0 6px;max-width:760px}
.who span{display:block;font-size:13.5px;font-weight:700;margin-bottom:3px}
.printbtn{margin:10px 0 0}
@media (max-width:760px){.answers{grid-template-columns:1fr}.mark{grid-template-columns:1fr}.who{grid-template-columns:1fr}}
@page{size:Letter;margin:0.5in}
@media print{
 body{font-size:11px;line-height:15px}main{max-width:none}
 h1{font-size:21px;line-height:26px}.lead{font-size:12.5px;line-height:18px;max-width:none;margin:5px 0 0}.sub{max-width:none}
 h2{margin:12px 0 4px;padding-bottom:3px;font-size:15px;line-height:19px;break-after:avoid}
 .ask{font-size:14.5px;line-height:20px;padding:7px 11px;margin:6px 0}
 .card{padding:6px 9px;margin:0 0 5px}.pair p{font-size:11px;line-height:15px}
 .tile b{font-size:20px;line-height:24px}.tile span{font-size:12px;line-height:16px}.tiles{margin:8px 0 0}
 .printbtn{display:none}.note{margin:8px 0;padding:8px 10px}
 textarea,input[type=text]{border:0;border-bottom:1px solid #000F5D;border-radius:0;padding:2px 0}
 .lines textarea{min-height:34px}
 a{color:inherit;text-decoration:none}
 /* A printed Letter page is narrower than the phone breakpoint, so the side-by-side layouts are restored here. */
 .pair{grid-template-columns:1fr 1fr;gap:12px}.answers{grid-template-columns:repeat(3,1fr);gap:8px;margin:8px 0}.answers div{padding:7px 9px}.answers b{font-size:13.5px}
 .tiles{grid-template-columns:repeat(3,1fr);gap:8px}.tile{padding:7px 9px}
 .mark{grid-template-columns:auto auto auto;margin:6px 0 0;padding-top:5px}.who{grid-template-columns:2fr 1fr}
 .why,.asked,.where{font-size:11.5px;line-height:16px;margin:4px 0 0}.pair h3{font-size:10.5px;line-height:14px;margin:0 0 2px}
 .sub{margin:0 0 7px}p{margin:0 0 6px}ol.plain li{margin:0 0 4px;max-width:none}.lines{margin:4px 0 0}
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
    ev = load(HERE, "trials", "evaluation.json") or {}
    claims = {c["id"]: c for c in (load(ROOT, "explainer", "claims.json") or {}).get("claims", [])}
    missing = [g for g in GUIDE_QUOTES if g not in claims]
    if missing:
        raise SystemExit("STOPPED: the checked quotations from Indiana's guide are missing: " + ", ".join(missing))
    by = {s: [e for e in plain if e["status"] == s] for s in ("shown", "held", "court_words_only")}
    rows = {r["key"]: r for r in review["rows"]}
    if set(rows) != {e["key"] for e in by["shown"]}:
        raise SystemExit("STOPPED: the legal review does not cover the same sentences as the pack shows. Run kit/legal.py, then build again.")
    s = legal.summary(review["rows"])
    q1, q2, q3 = legal.F["questions"]
    if set(KEEPS) != {e["id"] for e in q2["elements"]} or set(LINE) != set(legal.LINES):
        raise SystemExit("STOPPED: kit/brief.py does not have plain words for every legal element and guide line in kit/legal.json.")
    return {"pack": pack, "plain": {e["key"]: e for e in plain}, "by": by, "quotes": quotes, "rows": rows, "summary": s, "ev": ev,
            "guide": {g: claims[g]["needles"][0] for g in GUIDE_QUOTES}, "guide_url": claims[GUIDE_QUOTES[0]]["url"],
            "element": {e["id"]: e["name"] for e in q2["elements"]}, "settings": pack.get("brief", {})}


def source(d, key):
    q = d["quotes"][key]
    doc = d["pack"]["documents"].get(q["document"], {})
    return "%s, %s%s" % (doc.get("name", q["document"]), doc.get("title", ""), (", page %s" % q["page"]) if q.get("page") else "")


def questioned(d, key):
    """In plain words, what any AI check marked on this sentence. Empty when nothing was marked."""
    r = d["rows"].get(key)
    if not r:
        return ""
    el, lines = legal.flags(r)
    said = []
    if el:
        said.append("An AI check asked whether the plainer sentence keeps: %s." % ", ".join(KEEPS[k] for k in el))
    if lines:
        said.append("An AI check asked whether the plainer sentence %s." % " or ".join(LINE[k] for k in lines))
    return " ".join(said)


def weighty(d):
    """The plainer sentences now shown that carry legal weight: a term defined or the law cited, then a
    requirement, a deadline, a limit or a consequence. In the order of the court's documents."""
    order = [e["key"] for e in d["by"]["shown"]]
    law = [k for k in order if d["rows"][k]["tier"] == "law"]
    duty = [k for k in order if d["rows"][k]["tier"] == "duty"]
    return law, duty


def counts(d):
    law, duty = weighty(d)
    marked = [k for k in d["rows"] if questioned(d, k)]
    return {"quoted": len(d["plain"]), "shown": len(d["by"]["shown"]), "definitions": len(d["by"]["held"]),
            "definitions_drafted": sum(1 for e in d["by"]["held"] if e.get("plain")),
            "court_only": len(d["by"]["court_words_only"]), "law": len(law), "duty": len(duty), "weighty": len(law) + len(duty),
            "marked": len(marked), "marked_weighty": sum(1 for k in law + duty if k in marked),
            "matched": sum(1 for q in d["quotes"].values() if q["matched"])}


def pair(d, key, right_title):
    e = d["plain"][key]
    return ("<div class=\"pair\"><div><h3>The court's words</h3><p>%s</p></div><div><h3>%s</h3><p>%s</p></div></div>"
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
    pack, ev = d["pack"], d["ev"]
    for key, status, _ in EXAMPLES:
        if key not in d["plain"] or d["plain"][key]["status"] != status or not d["plain"][key].get("plain"):
            raise SystemExit("STOPPED: the brief shows the sentence '%s' as %s, and the pack no longer has it that way." % (key, status))
    out = [pages.head("Plainer wording for Indiana's protection order instructions: one question for the court", "For Indiana court staff. Draft, %s" % DATE,
                      "Plainer wording for the protection order instructions: one question for the court",
                      "A test website walks a person through Indiana's protection order petition. Beside each instruction the court wrote, it can show the same instruction in plainer words. "
                      "This page asks whether the court permits that, and shows what the plainer words look like.").replace("</style>", CSS + "</style>")]
    out.append("<div class=\"note\"><b>Nothing here has been approved.</b> No lawyer and no court staff have reviewed the plainer wording. It was drafted with an AI model and read by the project team. The website is a test. It is not a court service.</div>")

    out.append("<h2>The question</h2>")
    out.append("<p class=\"ask\">May a website restate the court's own instructions in plainer words, if each plainer sentence is labeled as the website's wording and the court's exact sentence is one press away?</p>")
    out.append("<p class=\"sub\">Indiana's guide <a href=\"%s\" rel=\"noopener\">Legal Information vs. Legal Advice</a> lists what a person who is not a lawyer may do. "
               "It allows a \"%s\" and \"%s\". It does not allow a non-lawyer to \"%s\". "
               "The guide does not say whether a plainer version of the court's own instruction counts as an explanation or as an interpretation, and it does not mention software.</p>"
               % (esc(d["guide_url"]), esc(d["guide"]["process"]), esc(d["guide"]["terminology"]), esc(d["guide"]["no-interp"])))
    no = "The website shows the court's exact words only." if d["settings"].get("fallback", True) else "Plainer wording is not used."
    out.append("<div class=\"answers\"><div><b>Yes, as labeled</b>Plainer sentences may be shown, each labeled as the website's wording, with the court's sentence one press away.</div>"
               "<div><b>Yes, with limits</b>For example: only some kinds of sentence, or only sentences court staff have read.</div>"
               "<div><b>No</b>%s</div></div>" % no)

    out.append("<h2>What the public would see <small>%d sentences</small></h2><p class=\"sub\">These sentences were chosen to show the kinds of change. The court's sentence is on the left, word for word. "
               "The plainer sentence is on the right. On the website it carries the label \"%s\" "
               "Under some pairs is a question from an AI check: an AI model that did not write the plainer sentence compared it with the court's.</p>" % (len(EXAMPLES), esc(pack["label"])))
    for key, status, note in EXAMPLES:
        asked = questioned(d, key)
        out.append("<div class=\"card%s\">%s<p class=\"why\"><b>Why this one:</b> %s</p>%s<p class=\"where\">%s</p></div>"
                   % (" notshown" if status == "held" else "", pair(d, key, "Plainer wording" if status == "shown" else "Plainer wording, not shown to the public"), esc(note),
                      ("<p class=\"asked\">%s</p>" % esc(asked)) if asked else "", esc(source(d, key))))

    out.append("<h2>What you are asked to look at</h2>")
    out.append("<div class=\"tiles\">%s</div>" % "".join("<div class=\"tile\"><b>%s</b><span>%s</span></div>" % t for t in [
        (c["weighty"], "plainer sentences that state a requirement, a deadline, a limit or a consequence, or that define a term"),
        (c["definitions"], "legal definitions. The website shows the court's words only. A plainer draft exists for %d" % c["definitions_drafted"]),
        (c["marked"], "plainer sentences where an AI check questioned something. %d of them are among the %d" % (c["marked_weighty"], c["weighty"]))]))
    out.append("<p class=\"sub\" style=\"margin-top:14px\">The website quotes %d sentences from the court's documents. %d have a plainer version. %d are the legal definitions. "
               "%d are shown in the court's words only, because they are already plain or they name an offense. "
               "The <a href=\"%s\">review packet</a> lists the %d and the %d, each with boxes to mark.</p>"
               % (c["quoted"], c["shown"], c["definitions"], c["court_only"], PACKET, c["weighty"], c["definitions"]))

    out.append("<h2>What was checked, and what was not</h2><ol class=\"plain\">")
    out.append("<li><b>The court's sentences are the court's.</b> %s quoted sentences were matched word for word against the documents the court publishes.</li>"
               % (("All %d" % c["quoted"]) if c["matched"] == c["quoted"] else "%d of the %d" % (c["matched"], c["quoted"])))
    out.append("<li><b>Numbers and advice.</b> An automatic rule checks that each plainer sentence keeps every number in the court's sentence and adds no advice.</li>")
    a, b = ev.get("planted"), ev.get("planted_second")
    if a and b:
        out.append("<li><b>A second opinion from AI.</b> AI models that did not write the sentences compared each plainer sentence with the court's. We tested two of these checks by planting %d errors on purpose. "
                   "%s Each also questioned sentences that had no error (%d and %d of %d). So a mark from an AI check is a question for a person. It approves nothing.</li>"
                   % (a["pairs"], "Each check caught all %d." % a["pairs"] if a["caught_by_either"] == b["caught_by_either"] == a["pairs"] else "They caught %d and %d." % (a["caught_by_either"], b["caught_by_either"]),
                      a["false_alarm_elements"], b["false_alarm_elements"], a["pairs"]))
    else:
        out.append("<li><b>A second opinion from AI.</b> AI models that did not write the sentences compared each plainer sentence with the court's. A mark from an AI check is a question for a person. It approves nothing.</li>")
    out.append("</ol><p class=\"sub\"><b>Not done:</b> no lawyer has read the plainer wording, and it has not been tested with people who would file without a lawyer.</p>")

    out.append("<h2>How to answer</h2><ol class=\"plain\">"
               "<li>Answer the question: yes as labeled, yes with limits, or no. One line is enough.</li>"
               "<li>If you have time, mark the <a href=\"%s\">review packet</a>. For each sentence you can approve the plainer wording, change it, or keep the court's words only. Print it and write on it, or type into it on screen and save it as a PDF.</li>"
               "<li>%s</li></ol>" % (PACKET, reply_line(d)))
    out.append("<p class=\"sub\">How each check works, and what each test showed, is in the <a href=\"%s\">technical report</a>.</p>" % REPORT)
    out.append("</main></body></html>\n")
    return "\n".join(out)


def mark_card(d, key, i, n, definition=False):
    e = d["plain"][key]
    asked = questioned(d, key)
    has = bool(e.get("plain"))
    first = "Approve the plainer wording" if has else "A plainer version may be written"
    return ("<div class=\"card\"><p class=\"where\">%d of %d · %s</p>%s%s"
            "<div class=\"mark\"><label><input type=\"radio\" name=\"m-%s\">%s</label><label><input type=\"radio\" name=\"m-%s\">Change it (write the change below)</label><label><input type=\"radio\" name=\"m-%s\">Court's words only</label></div>"
            "<label class=\"lines\"><span>Change or note</span><textarea name=\"n-%s\" rows=\"2\"></textarea></label></div>"
            % (i, n, esc(source(d, key)), pair(d, key, "Plainer wording, not shown to the public" if definition else "Plainer wording"),
               ("<p class=\"asked\">%s</p>" % esc(asked)) if asked else "", esc(key), first, esc(key), esc(key), esc(key)))


def packet(d):
    c = counts(d)
    law, duty = weighty(d)
    first = law + duty
    held = [e["key"] for e in d["by"]["held"]]
    out = [pages.head("Review packet: plainer wording for Indiana's protection order instructions", "For Indiana court staff. Draft, %s" % DATE,
                      "Review packet: plainer wording for the protection order instructions",
                      "%d sentences from the court's protection order documents, most with a plainer version beside them. For each one, mark a box and write any change. "
                      "The question this packet goes with is in the <a href=\"%s\">brief</a>." % (len(first) + len(held), BRIEF)).replace("</style>", CSS + "</style>")]
    out.append("<div class=\"note\"><b>Nothing here has been approved.</b> No lawyer and no court staff have reviewed the plainer wording. It was drafted with an AI model and read by the project team. "
               "Where an AI check questioned a sentence, the card says what it asked. That is a question for you. It is not a finding.</div>")
    out.append("<div class=\"who\"><label><span>Your name and office</span><input type=\"text\" name=\"name\"></label><label><span>Date</span><input type=\"text\" name=\"date\"></label></div>")
    out.append("<p class=\"sub\">Print this page and write on it, or mark it on screen and save it as a PDF. %s</p><p class=\"printbtn\"><button type=\"button\" onclick=\"window.print()\">Print or save as PDF</button></p>" % reply_line(d))

    out.append("<h2>1. Plainer sentences that carry legal weight <small>%d</small></h2><p class=\"sub\">The website shows these plainer sentences now, each labeled \"%s\" %s"
               "%d state a requirement, a deadline, a limit or a consequence.</p>"
               % (len(first), esc(d["pack"]["label"]), ("The first %d define a term or cite the law. The other " % len(law)) if law else "All ", len(duty)))
    out.extend(mark_card(d, k, i, len(first)) for i, k in enumerate(first, 1))

    out.append("<h2>2. Legal definitions <small>%d</small></h2><p class=\"sub\">The website shows the court's words only for these. A plainer version was drafted for %d of them, and none is shown to the public. "
               "A plainer version would be used only if court staff approve it.</p>" % (len(held), c["definitions_drafted"]))
    out.extend(mark_card(d, k, i, len(held), definition=True) for i, k in enumerate(held, 1))

    out.append("<h2>Not in this packet</h2><p class=\"sub\">%d more plainer sentences describe how the process works: where to file, what a form is for, what happens next. "
               "%d sentences are shown in the court's words only, because they are already plain or they name an offense. All of them are listed in the <a href=\"%s\">technical report</a> and its pages.</p>"
               % (c["shown"] - len(first), c["court_only"], REPORT))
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
        print("%d quoted, %d with a plainer version, %d legal definitions, %d in the court's words only" % (c["quoted"], c["shown"], c["definitions"], c["court_only"]))
        print("packet: %d that carry legal weight (%d define a term or cite the law, %d state a requirement, a deadline, a limit or a consequence), then %d definitions" % (c["weighty"], c["law"], c["duty"], c["definitions"]))
        print("an AI check questioned %d of the %d plainer sentences" % (c["marked"], c["shown"]))
    return d, made


if __name__ == "__main__":
    args, opt = kit.options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    run(os.path.abspath(args[0]))
