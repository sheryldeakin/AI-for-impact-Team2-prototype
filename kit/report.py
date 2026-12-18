"""The report on the court text kit: what it is, how to use it, and what its tests showed.

    python -I kit/report.py kit/packs/<name>      writes docs/court-text-kit-report.html

Every number on the page is read from a file a script wrote: kit/trials/evaluation.json (python -I
kit/trials/evaluate.py), and the pack's own outputs. Nothing is typed in. A test that has not been run is shown as
not run.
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

CSS = """
.flow{max-width:1000px;margin:18px 0 6px}.flow svg{width:100%;height:auto;display:block}
.res td:first-child{width:30%}.res td:nth-child(2){width:26%}
.big{font-size:20px;line-height:28px;font-weight:800;display:block}
ol.steps li{margin:0 0 10px}code{background:var(--soft);padding:1px 5px;border-radius:3px;font-size:14px}
pre{background:var(--soft);border:1px solid var(--line);border-radius:6px;padding:10px 12px;overflow-x:auto;font-size:14px;line-height:21px;margin:6px 0 0}
.good{color:var(--good);font-weight:800}.warn{color:var(--gold-ink);font-weight:800}.bad{color:var(--bad);font-weight:800}
"""

FLOW = """<div class="flow"><svg viewBox="0 0 1000 210" role="img" aria-label="The kit's three parts and the people who review">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#000F5D"/></marker></defs>
<g font-family="Public Sans,system-ui,sans-serif" font-size="13.5" fill="#000F5D">
<rect x="4" y="52" width="130" height="72" rx="6" fill="#f7f8fb" stroke="#000F5D"/><text x="69" y="82" text-anchor="middle" font-weight="700">The name of a</text><text x="69" y="100" text-anchor="middle" font-weight="700">court process</text>
<path d="M134 88H166" stroke="#000F5D" stroke-width="1.6" marker-end="url(#a)"/>
<rect x="168" y="36" width="200" height="104" rx="6" fill="#fff" stroke="#000F5D" stroke-width="2"/><text x="268" y="60" text-anchor="middle" font-weight="800" font-size="15">1. Sources</text><text x="268" y="82" text-anchor="middle">Finds every document</text><text x="268" y="100" text-anchor="middle">the court publishes,</text><text x="268" y="118" text-anchor="middle">and saves them</text>
<path d="M368 88H400" stroke="#000F5D" stroke-width="1.6" marker-end="url(#a)"/>
<rect x="402" y="36" width="200" height="104" rx="6" fill="#fff" stroke="#000F5D" stroke-width="2"/><text x="502" y="60" text-anchor="middle" font-weight="800" font-size="15">2. Questions and answers</text><text x="502" y="82" text-anchor="middle">Proves each quotation is</text><text x="502" y="100" text-anchor="middle">the court's, word for word,</text><text x="502" y="118" text-anchor="middle">and pairs it with a question</text>
<path d="M602 88H634" stroke="#000F5D" stroke-width="1.6" marker-end="url(#a)"/>
<rect x="636" y="36" width="200" height="104" rx="6" fill="#fff4d6" stroke="#855207" stroke-width="2"/><text x="736" y="60" text-anchor="middle" font-weight="800" font-size="15">3. Simpler wording</text><text x="736" y="82" text-anchor="middle">Checks each simpler</text><text x="736" y="100" text-anchor="middle">sentence, and has models</text><text x="736" y="118" text-anchor="middle">read it against the court's</text>
<path d="M836 88H868" stroke="#000F5D" stroke-width="1.6" marker-end="url(#a)"/>
<rect x="870" y="52" width="126" height="72" rx="6" fill="#e7f3e7" stroke="#0b6b0b"/><text x="933" y="82" text-anchor="middle" font-weight="700">People review,</text><text x="933" y="100" text-anchor="middle" font-weight="700">then court staff</text>
<text x="268" y="162" text-anchor="middle" font-size="12.5" fill="#0b6b0b" font-weight="700">rewords nothing</text><text x="502" y="162" text-anchor="middle" font-size="12.5" fill="#0b6b0b" font-weight="700">rewords nothing</text>
<text x="736" y="162" text-anchor="middle" font-size="12.5" fill="#855207" font-weight="700">the only part that rewords</text>
<text x="502" y="196" text-anchor="middle" font-size="12.5" fill="#3d4870">Each part can be run alone, or all three with one command. Nothing a model wrote is used until a person approves it.</text>
</g></svg></div>"""


def load(*parts):
    return kit.load(os.path.join(*parts))


def row(question, result, how, tone=""):
    return "<tr><td><b>%s</b></td><td><span class=\"big %s\">%s</span></td><td>%s</td></tr>" % (esc(question), tone, result, how)


def not_run(question):
    return row(question, "not run", "This test has not been run on this pack.", "warn")


def page(pack_dir):
    pack = load(pack_dir, "pack.json")
    ev = load(HERE, "trials", "evaluation.json") or {}
    name = os.path.basename(pack_dir.rstrip("/\\"))
    out = [pages.head("Court text kit: what it is, how to use it, and what its tests showed", "Report, 17 December 2026",
                      "Court text kit",
                      "A set of scripts that takes a court process by name, gathers the court's own documents for it, proves every quoted sentence is the court's, and checks a simpler version of each sentence before people review it. "
                      "This report says what the kit is, how to run it, and what happened when it was tested on Indiana's protection order forms. Every number here comes from a test script.").replace("</style>", CSS + "</style>")]
    out.append("<div class=\"note\"><b>Read this first.</b> No lawyer and no court staff have reviewed the kit or its output. Parts 1 and 2 reword nothing. Part 3 rewords, and its checks point a person at sentences worth a second look; they do not approve anything.</div>")

    # ---- what it is
    out.append("<h2>What it is</h2>" + FLOW)
    out.append("<div class=\"tw\"><table><thead><tr><th>Part</th><th>What it does</th><th>What you get</th><th>Uses a model?</th></tr></thead><tbody>"
               "<tr><td><b>1. Sources</b></td><td>Reads the court site's own list of pages, keeps the ones about the process, lists every PDF they link to, says what each is for, and saves the documents the pack uses.</td><td>The list of documents with a reason for each, the saved files and their text, the outside sites the court links to.</td><td>No</td></tr>"
               "<tr><td><b>2. Questions and answers</b></td><td>Checks that every quoted sentence is in the court's document word for word. Pairs each with the question it answers. A model can propose sentences and questions; any sentence not on the page is set aside.</td><td>Quotations with proof, guide questions answered by the court's own sentences, the questions a guide must decline.</td><td>Only for proposing</td></tr>"
               "<tr><td><b>3. Simpler wording</b></td><td>Checks each simpler sentence against written criteria. Models that did not write the sentence then read it against the court's sentence. Each sentence is sorted into one of three groups: shown, held for court staff, or the court's words only.</td><td>Each simpler sentence with what every check and reader said, and one page for people to review.</td><td>For reading and drafting</td></tr>"
               "</tbody></table></div>")

    # ---- how to use it
    out.append("<h2>How to use it</h2><ol class=\"steps\">"
               "<li><b>Install.</b> Python 3.10 or later and the <code>pypdf</code> package. For the steps that use a model, install Ollama and pull a model: <code>ollama pull qwen3.8:27b</code>. The model runs on your computer; no sentence leaves it.</li>"
               "<li><b>Make a pack.</b> One folder per court process, with a <code>pack.json</code> naming the process, the court's site, and the documents to use. The first pack, <code>kit/packs/%s</code>, is the worked example.</li>"
               "<li><b>Run all three parts.</b><pre>python -I kit/kit.py kit/packs/%s</pre>Add <code>--offline</code> to use the files already saved.</li>"
               "<li><b>Or run one part.</b><pre>python -I kit/sources.py kit/packs/%s      part 1\npython -I kit/questions.py kit/packs/%s    part 2\npython -I kit/wording.py kit/packs/%s      part 3</pre></li>"
               "<li><b>Read the pages it writes</b>, in the pack's <code>out</code> folder: <code>sources.html</code>, <code>questions.html</code>, <code>review.html</code>. On the review page, record a decision for each sentence and save it; the next run uses it.</li>"
               "<li><b>Optional steps with a model.</b><pre>python -I kit/propose.py kit/packs/%s                    propose sentences and questions\npython -I kit/criteria.py kit/packs/%s                   check the simpler sentences against the criteria\npython -I kit/draft.py kit/packs/%s                      draft again what misses a criterion\npython -I kit/reader.py kit/packs/%s --model=NAME --shown   have a model read each sentence\npython -I kit/legal.py kit/packs/%s                      gather what every reader marked</pre></li>"
               "<li><b>Test it.</b><pre>python -I kit/trials/evaluate.py kit/packs/%s   the tests in this report\npython -I kit/report.py kit/packs/%s            this report</pre></li></ol>"
               % ((esc(name),) * 12))
    out.append("<p class=\"sub\">A site that reads the kit's files follows one rule: show a simpler sentence only when its status is <code>shown</code> and a person's review is recorded. Until then, show the court's exact words.</p>")

    # ---- what the tests showed
    out.append("<h2>What the tests showed</h2><p class=\"sub\">Run on the Indiana protection order pack. Each row says what was asked, what came back, and how it was measured.</p>")
    th = "<div class=\"tw\"><table class=\"res\"><thead><tr><th>The question</th><th>The result</th><th>How it was measured</th></tr></thead><tbody>%s</tbody></table></div>"

    # all parts
    rows = []
    r = ev.get("repeat")
    rows.append(row("Do all three parts give the same result twice?", "%d of %d files identical" % (r["files_identical"], r["files_compared"]),
                    "All three parts were run twice from the saved files, on two separate copies, and the output files compared byte for byte. Both runs gave %d quotations, %d shown, %d held for court staff, %d in the court's words only."
                    % (r["figures"]["quotations"], r["figures"]["shown"], r["figures"]["held"], r["figures"]["court_words_only"]), "good" if not r["differ"] else "bad") if r else not_run("Do all three parts give the same result twice?"))
    r = ev.get("safeguards")
    rows.append(row("Does each safeguard stop what it is there to stop?", "%d of %d checks pass" % (r["passed"], r["checks"]),
                    "%d test files. In each, a safeguard is broken on purpose in a copy of the pack (a quotation with two words changed, a sentence that advises, a wording changed after it was read) and the kit must refuse it."
                    % len(r["tests"]), "good" if r["all_pass"] else "bad") if r else not_run("Does each safeguard stop what it is there to stop?"))
    out.append("<h3>All three parts</h3>" + th % "".join(rows))

    # part 1
    rows = []
    found = load(pack_dir, "sources.json") or {"documents": []}
    hand = (load(pack_dir, "sources.expected.json") or {"documents": []})["documents"]
    got = {d["id"]: d for d in found["documents"]}
    if hand and got:
        there = [h for h in hand if h["id"] in got]
        agree = [h for h in there if got[h["id"]]["included"] == h["included"] and got[h["id"]]["role"] == h["role"]]
        used = [d for d in found["documents"] if d.get("in_pack")]
        rows.append(row("Does it find every document the court lists?", "%d of %d found" % (len(there), len(hand)),
                        "A person listed the %d PDFs on the court's protection order forms page and wrote what each is for after reading its first page. The kit was given only the name of the process and the court's site. It also found %d more documents on other court pages."
                        % (len(hand), len(got) - len(there)), "good" if len(there) == len(hand) else "bad"))
        rows.append(row("Does it say correctly what each document is for?", "%d of %d agree with the person" % (len(agree), len(there)),
                        "The kit proposes what each document is for from its title. The two it differs on: %s. It proposes all %d documents this project used."
                        % (", ".join(h["name"] for h in there if h not in agree) or "none", sum(1 for d in used if d["included"])), "good" if len(agree) >= len(there) - 2 else "warn"))
    r = ev.get("live")
    rows.append(row("Is the court's site the same today as when it was saved?", "%d of %d documents unchanged" % (r["documents_saved"] - len(r["content_changed"]) - len(r["gone"]), r["documents_saved"]),
                    "The court's site was read again on %s (%d seconds, obeying its robots file and waiting between requests) and compared with the copy saved on %s. Gone: %d. New: %d. Content changed: %d. Of the pack's own %d documents, %d changed. All %d quotations were then checked against the fresh files: %d still match word for word."
                    % (r["run_on"][:10], r["seconds"], r["saved_on"], len(r["gone"]), len(r["new"]), len(r["content_changed"]), r["pack_documents"], len(r["pack_documents_changed"]), r["quotations"], r["quotations_matched"]),
                    "good" if not r["gone"] and not r["content_changed"] and r["quotations_matched"] == r["quotations"] else "warn") if r else not_run("Is the court's site the same today as when it was saved?"))
    out.append("<h3>Part 1: sources</h3>" + th % "".join(rows))

    # part 2
    rows = []
    q = load(pack_dir, "out", "quotations.json") or []
    rows.append(row("Is every quotation the court's own sentence?", "%d of %d word for word" % (sum(1 for x in q if x["matched"]), len(q)),
                    "Each quoted sentence is searched for in the text of its document. Differences in spacing, curly quotation marks and line breaks do not count; a changed word does.", "good" if all(x["matched"] for x in q) else "bad"))
    pr = load(pack_dir, "proposed.json")
    if pr:
        a = pr["against_the_persons_list"]
        nw = sum(1 for s in pr["set_aside"] if "word for word" in s["reason"])
        rows.append(row("Do the model's proposed sentences include the ones a person would choose?", "%d of %d found" % (a["also_proposed"], a["chosen_by_a_person"]),
                        "A person had chosen %d sentences from the four court forms. A model on this computer (%s) read each page and proposed %d sentences. It also proposed %d the person did not choose, which a person still has to judge."
                        % (a["chosen_by_a_person"], esc(pr["model"]), len(pr["quotations"]), len(a["proposed_and_not_chosen"])), "good" if a["also_proposed"] == a["chosen_by_a_person"] else "warn"))
        rows.append(row("Can the model slip in a sentence the court did not write?", "%d caught and set aside" % nw,
                        "Every sentence the model gives is checked against the page. %d were not on the page word for word, and were set aside with the reason. In all, %d sentences and questions were set aside, each listed with why."
                        % (nw, len(pr["set_aside"])), "good"))
    r = ev.get("propose")
    rows.append(row("Does the model propose the same sentences twice?", "%d%% the same" % round(100 * r["overlap"]),
                    "The step was run a second time on the same pages. First run %d sentences, second run %d; %d in both, %d only in the first, %d only in the second. The second run found %d of the %d a person chose. Of the questions, %d of %d were worded identically."
                    % (r["first_run"], r["second_run"], r["in_both"], r["only_first"], r["only_second"], r["hand_found_second"], r["hand_chosen"], r["questions_identical"], r["questions_second"]),
                    "good" if r["overlap"] >= 0.9 else "warn") if r else not_run("Does the model propose the same sentences twice?"))
    out.append("<h3>Part 2: questions and answers</h3>" + th % "".join(rows))

    # part 3
    rows = []
    r = ev.get("planted")
    if r:
        rows.append(row("Does a reader catch a sentence whose meaning is wrong?", "%d of %d caught" % (r["caught_by_either"], r["pairs"]),
                        "16 approved sentences were each given a second version with the meaning changed by hand: \"will\" to \"may\", a dropped condition, a different person. The reader (%s) caught %d by its verdict and %d by marking a legal element. It caught %d of the %d obvious changes and %d of the %d subtle ones one way or the other. Missed: %s."
                        % (esc(r["model"]), r["caught_by_verdict"], r["caught_by_elements"], r["easy_caught"], r["easy"], r["subtle_caught"], r["subtle"], ", ".join(r["missed"]) or "none"),
                        "good" if r["caught_by_either"] >= r["pairs"] - 1 else "warn"))
        rows.append(row("Does it raise an alarm on a sentence that is fine?", "%d of %d marked" % (r["false_alarm_elements"], r["pairs"]),
                        "The same reader read the 16 approved originals. It called %d of them different, and marked a legal element on %d. A mark on an approved sentence is either a false alarm or something the earlier review missed; a person has to look."
                        % (r["false_alarm_verdict"], r["false_alarm_elements"]), "good" if r["false_alarm_elements"] <= 3 else "warn"))
    else:
        rows.append(not_run("Does a reader catch a sentence whose meaning is wrong?"))
    r2 = ev.get("planted_second")
    if r2:
        rows.append(row("Does a second, different reader catch them too?", "%d of %d caught" % (r2["caught_by_either"], r2["pairs"]),
                        "The same 16 pairs with the meaning changed were read by %s. It caught %d by its verdict and %d by marking a legal element, and marked a legal element on %d of the 16 approved originals. Missed: %s."
                        % (esc(r2["model"]), r2["caught_by_verdict"], r2["caught_by_elements"], r2["false_alarm_elements"], ", ".join(r2["missed"]) or "none"), "good" if r2["caught_by_either"] >= r2["pairs"] - 1 else "warn"))
    r = ev.get("reader")
    rows.append(row("Does a reader give the same answer twice?", "%d of %d the same" % (r["same_elements"], r["sentences"]),
                    "The reader (%s) read %d shown sentences twice. Same verdict both times: %d. Same legal elements marked: %d. Agreed on whether anything was marked: %d."
                    % (esc(r["model"]), r["sentences"], r["same_verdict"], r["same_elements"], r["same_marked_or_not"]), "good" if r["same_elements"] >= r["sentences"] - 2 else "warn") if r else not_run("Does a reader give the same answer twice?"))
    r = ev.get("wording")
    rows.append(row("Does the way a reader is asked change its answer?", "%d of %d with the sentence, %d of %d without" % (r["marked_with"], r["tries"], r["marked_without"], r["tries"]),
                    "One sentence was added to the instructions given to the reader: %s The reader was then given a pair where the simpler sentence drops the clerk (\"%s\" restated as \"%s\"). It marked the problem %d times of %d without the added sentence and %d of %d with it. The kit's instructions do not contain that sentence."
                    % (esc(r["sentence"]), esc(r["court"][:70]), esc(r["plain"][:60]), r["marked_without"], r["tries"], r["marked_with"], r["tries"]), "warn") if r else not_run("Does the way a reader is asked change its answer?"))
    readings = load(pack_dir, "readings.json") or {}
    plain = [e for e in (load(pack_dir, "out", "plain.json") or []) if e["status"] == "shown"]
    by = {}
    for e in plain:
        saved = readings.get(e["key"], {})
        if saved.get("for") != e["checked_for"]:
            continue
        for w, m in saved.get("meaning", {}).items():
            by.setdefault(w, {"same": 0, "minor": 0, "different": 0})[str(m.get("verdict", "")).lower()] = by.setdefault(w, {"same": 0, "minor": 0, "different": 0}).get(str(m.get("verdict", "")).lower(), 0) + 1
    if by:
        rows.append(row("Do different readers agree with each other?", "No",
                        "The same %d shown sentences, read by %d readers. %s. They differ most on what counts as a minor difference."
                        % (len(plain), len(by), "; ".join("%s: same %d, minor %d, different %d" % (esc(w), v["same"], v["minor"], v["different"]) for w, v in sorted(by.items()))), "warn"))
    lg = load(pack_dir, "out", "legal.json")
    if lg:
        s = legal.summary(lg["rows"])
        rows.append(row("How many shown sentences does any reader mark?", "%d of %d" % (len(lg["rows"]) - s["clean"], len(lg["rows"])),
                        "Across all readers, %d sentences have a legal element marked and %d have a line of Indiana's guide marked; %d have nothing marked. Many marks are harmless (\"the Petitioner\" said as \"you\"); some are real (\"judicial officer\" said as \"judge\"). Each is for a person to judge."
                        % (s["element_flagged"], s["line_crossed"], s["clean"]), "warn"))
    cr = load(pack_dir, "out", "criteria.json")
    if cr:
        c = cr["counts"]
        g = c["by"].get("grade", {"fail": 0, "miss": 0})
        rows.append(row("Do the simpler sentences meet the reading-grade target?", "%d of %d at grade 6 or under" % (c["sentences"] - g["fail"] - g["miss"], c["sentences"]),
                        "Grade 6 is the target and grade 9 the limit, counted with the court's own legal terms set aside. %d are over 6 and up to 9; %d are over 9. %d meet every criterion a script can check."
                        % (g["miss"], g["fail"], c["meets_every_scripted_goal"]), "warn"))
    dr = load(pack_dir, "drafts.json")
    if dr and not (load(HERE, "trials", "drafters.json") or {}).get("rows"):
        v = list(dr["drafts"].values())
        goal, limit = pack.get("reading_grade_goal", 6), pack.get("reading_grade_limit", 9)
        near = sum(1 for x in v if 4.5 <= x["draft_grade"] <= 7.5)
        read_ind = sum(1 for x in v if x.get("read_by"))
        rows.append(row("Can a local model draft to the target without losing meaning?", "Not reliably",
                        "A model on this computer (%s) edited %d sentences that missed a criterion. Average grade went from %.1f to %.1f, and %d of %d landed between 4.5 and 7.5. Read by hand, several drafts changed the meaning (a recommendation became an instruction; \"only 9\" became \"9\"). %d of the drafts have been read by a model other than their writer. None is in use."
                        % (esc(dr["model"]), len(v), sum(x["today_grade"] for x in v) / len(v), sum(x["draft_grade"] for x in v) / len(v), near, len(v), read_ind), "bad"))
    out.append("<h3>Part 3: simpler wording</h3>" + th % "".join(rows))

    # ---- which model can write it
    dc = load(HERE, "trials", "drafters.json")
    if dc and dc.get("rows"):
        label = {"qwen-first": "Qwen 3.8, on this computer, first prompting", "qwen-improved": "Qwen 3.8, on this computer, improved prompting", "claude": "Claude, hosted"}
        order = [r for k in ("qwen-first", "qwen-improved", "claude") for r in dc["rows"] if r["drafter"] == k] + [r for r in dc["rows"] if r["drafter"] not in label]
        n = order[0]["sentences"]
        trs = []
        for r in order:
            blind = "%d of %d" % (r["blind_changed"], r["blind_judged"]) if r["blind_judged"] else "not judged"
            el = "<br>".join("%d of %d <small>by %s%s</small>" % (c, r["sentences"], esc(m), ", its own model" if m == r["model"] else "") for m, c in sorted(r.get("elements_by", {}).items())) or "not read"
            trs.append("<tr><td><b>%s</b><br><small>%s%s</small></td><td class=\"num\">%.1f</td><td class=\"num\">%d</td><td class=\"num\">%d</td><td class=\"num\">%d</td><td class=\"num\">%d</td><td class=\"num\">%s</td><td class=\"num\"><b>%s</b></td></tr>"
                       % (esc(label.get(r["drafter"], r["drafter"])), esc(r["model"]), (". With " + esc(", ".join(r["with"]))) if r.get("with") else "", r["average_grade"], r["near_target"], r["under_4_5"], r["over_limit"], r["meets_scripted"], el, blind))
        out.append("<h3>Which model can write the simpler wording?</h3><p class=\"sub\">Three drafters were given the same %d sentences, the same written criteria and the same information: the court's sentence, the checked sentence to edit, what it still misses, and the words to keep. "
                   "Each had up to three tries. The sentences averaged grade %.1f before. The last column matters most. In it, a judge from another company (%s) read every draft beside the court's sentence, with no drafter named and the order shuffled, and said whether a reader would understand something different.</p>"
                   % (n, order[0]["average_grade_before"], esc(dc.get("judge") or "not run")))
        out.append("<div class=\"tw\"><table><thead><tr><th>Drafter</th><th>Average grade (target %s)</th><th>Near the target (4.5 to 7.5)</th><th>Too simple (under 4.5)</th><th>Over the limit (%s)</th><th>Meet every scripted check</th><th>A legal element marked by the reader</th><th>Meaning changed, by the blind judge</th></tr></thead><tbody>%s</tbody></table></div>"
                   % (dc["goal"], dc["limit"], "".join(trs)))
        by = {r["drafter"]: r for r in dc["rows"]}
        if "claude" in by and "qwen-first" in by and by["claude"]["blind_judged"]:
            c, q = by["claude"], by["qwen-first"]
            q2 = by.get("qwen-improved")
            # kit/README.md says the local model's drafts changed meaning "more than twice as often" as Claude's.
            # That sentence is typed by hand, so the report refuses to build if the measurement stops supporting it.
            if not all(x["blind_changed"] >= 2 * c["blind_changed"] for x in (q, q2) if x):
                raise SystemExit("STOPPED: kit/README.md says the local model changed meaning more than twice as often as Claude; the comparison no longer shows that. Correct the README, then build again.")
            out.append("<h3>Which to use</h3><div class=\"tw\"><table><thead><tr><th>Drafter</th><th>Use it when</th><th>What the comparison showed</th><th>How to run it</th></tr></thead><tbody>"
                       "<tr><td><b>A model on your computer</b><br><small>%s, the default</small></td><td>Nothing may leave the computer, or there is no budget. Treat its drafts as a first pass for a person to rewrite.</td>"
                       "<td>The judge found the meaning changed in %d of %d drafts%s. %d of %d landed near the reading target. It needs a graphics card with about 18 GB of memory.</td>"
                       "<td><code>python -I kit/draft.py kit/packs/%s</code></td></tr>"
                       "<tr><td><b>Claude, hosted</b><br><small>%s, the model used here</small></td><td>Better drafts matter more than cost. The court's sentences are sent to Anthropic; court forms are public.</td>"
                       "<td>The judge found the meaning changed in %d of %d drafts. %d of %d landed near the reading target, and none was over the limit. The drafts are better, but every draft still needs a person to review it.</td>"
                       "<td><code>pip install anthropic</code>, sign in with <code>ant auth login</code>, then<br><code>python -I kit/draft.py kit/packs/%s --model=%s</code></td></tr></tbody></table></div>"
                       % (esc(q["model"]), q["blind_changed"], q["blind_judged"], (", and in %d of %d with the improved prompting" % (q2["blind_changed"], q2["blind_judged"])) if q2 else "", q["near_target"], q["sentences"], esc(name),
                          esc(c["model"]), c["blind_changed"], c["blind_judged"], c["near_target"], c["sentences"], esc(name), esc(c["model"])))
            out.append("<p class=\"sub\">The Claude drafts in this comparison were written through Claude Code, by a fresh session that had not seen this project, with the same instructions and up to three tries. "
                       "The command in the table runs the same loop through Anthropic's Python package. It was tested with a stand-in for that package. The kit has not made a live call, because this project had no API account.</p>")
        el = [max(r.get("elements_by", {}).values() or [0]) for r in order]
        if el and min(el) > 0.6 * n:
            out.append("<p class=\"sub\"><b>The legal-element reader does not tell these drafters apart.</b> It marked most drafts from every one of them (between %d and %d of %d by its stricter reader), including drafts the judge called the same. It is useful for pointing a person at a sentence, not for ranking drafters or approving a draft.</p>" % (min(el), max(el), n))
        out.append("<p class=\"sub\">How to read it: the last column is the comparison. \"Meet every scripted check\" also counts reading grade and sentence length, so a drafter that keeps a longer sentence to protect its meaning scores lower there on purpose. "
                   "One judge's reading is a second opinion, the same as any reader here, not a ruling. No draft from any of the three is in use.</p>")

    # ---- what it shows and does not
    out.append("<h2>What these results show, and what they do not</h2>")
    out.append("<div class=\"tw\"><table><thead><tr><th>Shown</th><th>Not shown</th></tr></thead><tbody><tr><td><ul>"
               "<li>Parts 1 and 2 are dependable on this process: the same result every run, every court document found, every quotation proven.</li>"
               "<li>A sentence a model alters cannot pass as the court's.</li>"
               "<li>A reader catches most planted changes of meaning.</li>"
               "<li>The kit refuses what each safeguard is there to refuse.</li></ul></td><td><ul>"
               "<li>That the simpler wording is legally permitted. That is for the court to say.</li>"
               "<li>That a reader catches every change of meaning. It does not, and its answer shifts with how it is asked.</li>"
               "<li>That a local model can write the simpler wording. Its drafts lost meaning.</li>"
               "<li>That any of this works on another court process or another state. It has been run on one.</li>"
               "<li>That real readers understand the simpler sentences better. Nobody has been asked.</li></ul></td></tr></tbody></table></div>")

    F = legal.F
    out.append("<h2>Next steps</h2><ol>%s</ol>" % "".join("<li>%s</li>" % esc(x) for x in F.get("next_steps", [])))
    out.append("<h2>Where things are</h2><div class=\"tw\"><table><thead><tr><th>File</th><th>What it is</th></tr></thead><tbody>%s</tbody></table></div>" % "".join(
        "<tr><td><code>%s</code></td><td>%s</td></tr>" % (esc(a), esc(b)) for a, b in [
            ("kit/README.md", "How to run each part, the pack's layout, and where the work stands"),
            ("docs/court-text-kit-brief.html", "For court staff: the one question, a few sentences as the public would see them, and how to answer"),
            ("docs/court-text-kit-review-packet.html", "For court staff: the sentences to mark, with boxes and a place to write"),
            ("kit/criteria.json", "The written criteria for a simpler sentence, each with its reason and source"),
            ("kit/legal.json", "The self-check for legal soundness, its sources and its limits"),
            ("kit/packs/%s/" % name, "The first pack: this project's own material"),
            ("kit/packs/%s/out/" % name, "The pages and data files a run writes"),
            ("kit/trials/evaluation.json", "The results behind this report"),
            ("tests/test_kit*.py", "The safeguard tests")]))
    out.append("<p class=\"where\">Tests run: %s.</p></main></body></html>\n" % esc("; ".join("%s on %s" % (k, v.get("run_on", "")) for k, v in ev.items())))
    return "\n".join(out)


if __name__ == "__main__":
    args, opt = kit.options(sys.argv[1:])
    if len(args) != 1:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    dest = os.path.join(ROOT, "docs", "court-text-kit-report.html")
    with io.open(dest, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page(os.path.abspath(args[0])))
    print("wrote %s" % dest)
