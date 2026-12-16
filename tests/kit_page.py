"""The kit's review page, in a browser: decisions are made, saved as review.json, and the kit reads them back.

    python -I tests/kit_page.py [chrome path]

Runs the kit on a copy of this project's pack (from the saved court files, no network), opens the review page
it writes, approves one sentence, keeps one in the court's words, edits one, tries to approve a marked sentence
with no reason (refused), approves the rest of the "to read" part and every question, saves, and runs the kit
again on the saved file. Exit 1 on any fault.
"""
import io
import json
import os
import shutil
import sys
import tempfile
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "kit"))
import kit  # noqa: E402

CHROME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files/Google/Chrome/Application/chrome.exe"
faults = []


def check(cond, good, bad=None):
    print(("ok    " if cond else "FAIL  ") + (good if cond else (bad or good)))
    if not cond:
        faults.append(bad or good)


def main():
    pack = os.path.join(tempfile.mkdtemp(), "pack")
    shutil.copytree(os.path.join(ROOT, "kit", "packs", "indiana-protection-order"), pack, ignore=shutil.ignore_patterns("out", "previous"))
    fig, entries = kit.run(pack, offline=True, quiet=True)
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, headless=True)
        ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
        pg = ctx.new_page()
        errs, said = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("dialog", lambda d: (said.append(d.message), d.accept()))
        pg.goto("file:///" + os.path.join(pack, "out", "review.html").replace("\\", "/"))
        pg.wait_for_timeout(300)
        parts = pg.evaluate("() => ({ decide: document.querySelectorAll('.card[data-part=decide]').length, held: document.querySelectorAll('.card[data-part=held]').length, read: document.querySelectorAll('.card[data-part=read]').length, q: document.querySelectorAll('input[data-q]').length, wide: document.documentElement.scrollWidth > innerWidth + 1 })")
        check(parts["decide"] + parts["read"] == fig["shown"] and parts["held"] == fig["held"] and parts["q"] > 50 and not parts["wide"],
              "the page lists %d sentences to decide, %d held, %d to read and %d questions, with no sideways scroll" % (parts["decide"], parts["held"], parts["read"], parts["q"]), "the page's parts are %s for figures %s" % (parts, fig))
        first = pg.locator(".card[data-part=decide]").first
        first.locator("input[value=approve]").click()
        pg.wait_for_timeout(100)
        check(len(said) == 1 and "reason" in said[0].lower() and not first.evaluate("e => e.classList.contains('done')"), "a marked sentence cannot be approved without a reason", "approved with no reason: %s" % said)
        first.locator("textarea.why").fill("Checked against the form by a person.")
        first.locator("input[value=approve]").click()
        k_reason = first.get_attribute("data-key")
        cards = pg.locator(".card[data-part=read]")
        k_court = cards.nth(0).get_attribute("data-key")
        cards.nth(0).locator("input[value=court_words]").click()
        k_edit = cards.nth(1).get_attribute("data-key")
        old = cards.nth(1).get_attribute("data-plain")
        cards.nth(1).locator("textarea.edit").fill(old + " ")
        cards.nth(1).locator("input[value=edit]").click()
        pg.wait_for_timeout(100)
        check(len(said) == 2, "an edit that changes nothing is refused", "an unchanged edit was accepted")
        cards.nth(1).locator("textarea.edit").fill(old.rstrip(".") + ", as the court has it.")
        cards.nth(1).locator("input[value=edit]").click()
        pg.click("button[data-all=read]")
        pg.wait_for_timeout(100)
        check(len(said) == 3, "approving the rest asks for a name first", "no name was asked for")
        pg.fill("#who", "Test Reviewer")
        pg.click("button[data-all=read]")
        pg.click("#all-q")
        with pg.expect_download() as dl:
            pg.click("#save")
        saved = os.path.join(pack, "review.json")
        dl.value.save_as(saved)
        br.close()
    review = json.load(io.open(saved, encoding="utf-8"))
    check(not errs, "no script errors on the page", "script errors: %s" % errs[:2])
    check(review["plain"][k_reason]["reason"].startswith("Checked") and review["plain"][k_court]["decision"] == "court_words" and review["plain"][k_edit]["decision"] == "edit"
          and all(v.get("by") == "Test Reviewer" for v in review["plain"].values()) and len(review["plain"]) == parts["read"] + 1 and 50 < len(review["questions"]) <= parts["q"],  # a question asked in two parts is approved once
          "the saved file holds %d sentence decisions and %d question approvals, each with the reviewer's name" % (len(review["plain"]), len(review["questions"])), "the saved file is wrong: %s" % [len(review["plain"]), len(review["questions"]), sorted(set(v.get("by") for v in review["plain"].values())), review["plain"][k_edit]["decision"], review["plain"][k_court]["decision"]])
    fig2, entries2 = kit.run(pack, offline=True, quiet=True)
    by = {e["key"]: e for e in entries2}
    check(by[k_reason]["reviewed"] and by[k_reason]["reason"].startswith("Checked"), "the kit reads the approval back, with its reason")
    check(by[k_court]["status"] == "court_words_only" and by[k_court]["reviewed"], "the sentence kept in the court's words is no longer shown in simpler wording")
    check(by[k_edit]["status"] == "unread" and by[k_edit]["plain"].endswith("as the court has it.") and by[k_edit]["reviewed"] is None,
          "the edited sentence is used, is not shown until it has been read again, and is not marked reviewed", "the edit came back as %s, reviewed %s" % (by[k_edit]["status"], by[k_edit]["reviewed"]))
    check(fig2["reviewed"] == parts["read"] - 1 + 1, "%d sentences are now marked as reviewed" % fig2["reviewed"], "reviewed is %d, expected %d" % (fig2["reviewed"], parts["read"]))
    guide = json.load(io.open(os.path.join(pack, "out", "guide.json"), encoding="utf-8"))
    check(all(g["reviewed"] for g in guide["entries"]), "every guide question is marked as reviewed")
    print("\n%d fault(s)" % len(faults))
    sys.exit(1 if faults else 0)


main()
