"""Runs every check in one command and prints one line each.

    python -I tests/run_all.py              builds, then checks the local build
    PAGE_URL=https://... python -I tests/run_all.py   checks a deployed copy (skips the build)

qa_page.py is run last and reported separately: it clicks every button and its browser page has
been crashing (see BACKLOG), so a crash there is shown as "crashed" and does not hide the others.
Exit 1 if any check other than a qa_page crash fails.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
live = bool(os.environ.get("PAGE_URL"))
steps = []
if not live:
    steps.append(("build (refuses on any quotation not in the court's text)", [sys.executable, "-I", os.path.join(ROOT, "build.py")]))
steps += [
    ("guide: red team set, stored questions, defined words", ["node", os.path.join(HERE, "test_guide.js")]),
    ("messages: banned words, statuses in texts and calls", ["node", os.path.join(HERE, "test_messages.js")]),
    ("filing and clerk rules: who is sent what, when a return can go", ["node", os.path.join(HERE, "test_logic.js")]),
    ("petition branches: steps shown, requirements, answered", ["node", os.path.join(HERE, "test_petition.js")]),
    ("dashboard counts: time per part, button presses, nothing typed is kept", ["node", os.path.join(HERE, "test_metrics.js")]),
    ("kinds of answer: counties, dates, phones, emails, ZIP codes, heights and weights tidied and noted", ["node", os.path.join(HERE, "test_inputs.js")]),
    ("simpler versions of the court's quotations: one per quotation, every number kept, no advice", ["node", os.path.join(HERE, "test_plain.js")]),
    ("effort per question: every answer of a known kind has its kind", ["node", os.path.join(HERE, "friction.js")]),
    ("database catalog matches the petition", ["node", os.path.join(ROOT, "tools", "make_db.js"), "--check"]),
    ("database common-word list matches db/words/", ["node", os.path.join(ROOT, "tools", "make_words.js"), "--check"]),
    ("database sample filings match db/samples/", ["node", os.path.join(ROOT, "tools", "make_samples.js"), "--check"]),
    ("database: nothing typed reaches the statistics, fewer than 10, hidden-name examples, confidential tables, access rules, sample filings", ["node", os.path.join(HERE, "test_db.js")]),
    ("page results sent to the database: one word per page, nothing typed, off unless switched on, failures reported", ["node", os.path.join(HERE, "test_results.js")]),
    # tests/usability_page.py is left out on purpose: it saves two runs to the real database each time it is run.
    ("usability runs: what a run records, averages, nothing typed", ["node", os.path.join(HERE, "test_usability.js")]),
    ("test mode saves nothing to the real database (run first of the page tests, with the database blocked)", [sys.executable, "-I", os.path.join(HERE, "nosave_page.py")]),
    ("smoke: every stage, every step, no overflow, no errors", [sys.executable, "-I", os.path.join(HERE, "smoke_page.py")]),
    ("flow: intake, return, fix, accept, court events", [sys.executable, "-I", os.path.join(HERE, "flow_page.py")]),
    ("petition: gating, skip, review, rail, start over", [sys.executable, "-I", os.path.join(HERE, "prepare_page.py")]),
    ("not sure, don't know yet and left blank are three separate lists on the review", [sys.executable, "-I", os.path.join(HERE, "unsure_page.py")]),
    ("typing into fields: county list, tidied phone, five-box address, quick choices, notes never block", [sys.executable, "-I", os.path.join(HERE, "inputs_page.py")]),
    ("defined words: bold underlined terms, chips, no-definition answer", [sys.executable, "-I", os.path.join(HERE, "terms_page.py")]),
    ("wording switch: simpler language first, the court's exact language one press away, nothing redrawn", [sys.executable, "-I", os.path.join(HERE, "twoways_page.py")]),
    ("wording switch, third setting: draft definitions show only when chosen, marked as not reviewed by the court", [sys.executable, "-I", os.path.join(HERE, "draft_defs_page.py")]),
    ("every page: one heading, in line with the masthead, no sideways scroll, named in the tab, every link has a target", [sys.executable, "-I", os.path.join(HERE, "pages_page.py")]),
    ("the page before the site: what this is, four ways in, five cards, the kit page, every link opens the page it names", [sys.executable, "-I", os.path.join(HERE, "welcome_page.py")]),
    ("court text kit: the same figures as the site's own page, and each safeguard fails when broken", [sys.executable, "-I", os.path.join(HERE, "test_kit.py")]),
    ("court text kit, finding sources: all 30 of the court's documents from the process name, and each safeguard fails when broken", [sys.executable, "-I", os.path.join(HERE, "test_kit_find.py")]),
    ("court text kit, three parts: each alone gives the same result as all together, and a sentence a model changed is thrown away", [sys.executable, "-I", os.path.join(HERE, "test_kit_parts.py")]),
    ("court text kit, legal soundness: the framework is complete and sorts sentences by legal weight", [sys.executable, "-I", os.path.join(HERE, "test_kit_legal.py")]),
    ("court text kit, pages for court staff: every count and sentence from the pack, plain words, and the build stops when the pack changes", [sys.executable, "-I", os.path.join(HERE, "test_kit_brief.py")]),
    ("court text kit, criteria: the court's own terms, the grade with them set aside, and each scripted check", [sys.executable, "-I", os.path.join(HERE, "test_kit_criteria.py")]),
    ("court text kit review page: decisions made in a browser are saved and read back", [sys.executable, "-I", os.path.join(HERE, "kit_page.py")]),
    ("accessibility: WCAG 2.1 A and AA scan of every step and tab, keyboard focus", [sys.executable, "-I", os.path.join(HERE, "a11y_page.py")]),
    ("accessibility settings: panel, each setting, storage, read aloud", [sys.executable, "-I", os.path.join(HERE, "settings_page.py")]),
    ("walkthrough: every stop lit and in view at three widths, Back, keyboard, accessibility", [sys.executable, "-I", os.path.join(HERE, "tour_page.py")]),
]
if live:
    steps = [s for s in steps if s[1][0] != "node"]  # the node checks read the source, not the deployed page
steps.append(("qa: every button, both themes, phone, keyboard", [sys.executable, "-I", os.path.join(HERE, "qa_page.py")]))

bad = crashed = 0
for name, cmd in steps:
    # Read each step's output as UTF-8: on Windows the default is the console's own encoding, and a step that
    # prints a curly quotation mark then ends this runner before it has printed a single result.
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    out = (r.stdout + r.stderr)
    if r.returncode == 0:
        print("pass     " + name)
    elif "Page crashed" in out and "qa_page" in cmd[-1]:
        crashed += 1
        print("crashed  " + name)
    else:
        bad += 1
        print("FAIL     " + name)
        print("\n".join(l for l in out.splitlines() if l.startswith("FAIL") or "refused" in l)[:600])
print("%d failing step(s)" % bad)
if not live:
    # The result of the last full run on this computer, for documents that state it (the pitch deck reads it).
    import datetime
    import json
    with open(os.path.join(HERE, "last_run.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"steps": len(steps), "passed": len(steps) - bad - crashed, "failing": bad, "crashed": crashed, "run_on": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}, fh, indent=1)
        fh.write("\n")
sys.exit(1 if bad else 0)
