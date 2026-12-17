"""Draft a simpler version of a court sentence with a model on this computer, to the criteria in criteria.json.

    python -I kit/draft.py kit/packs/<name> [--model=qwen3.8:27b] [--only=key,key] [--all]
                                            [--examples=8] [--checklist] [--elements] [--name=NAME]

--model names the drafter. A name starting "claude-" (for example --model=claude-fable-5-2) drafts with a hosted
Claude model through Anthropic's package; any other name is a model on this computer through Ollama.
--examples gives the drafter worked examples from sentences already in use. --checklist has it list what the court's
sentence carries before it drafts. --elements puts the strict legal-element question to each draft and sends what it
marks back for the next try. --name saves the run as drafts-NAME.json beside the others, for comparison.

By default it drafts again every shown sentence that misses a criterion a script can check. Each sentence gets up
to three tries. After each try the scripted checks run, and what the draft still misses is sent back with the
next request. The best try is kept.

It writes drafts.json in the pack and out/drafts.html. It never changes plain.json: a draft is not used until a
reader that did not write it has read it and a person has approved it. The model runs through Ollama on this
computer; no sentence leaves it.

It stops without writing anything if a call fails or the model returns nothing.
"""
import io
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import criteria  # noqa: E402
import wording as kit  # noqa: E402
import pages  # noqa: E402
from pages import esc  # noqa: E402

HOST = "http://127.0.0.1:11434"
TRIES = 3


def instructions(C, pack):
    """The request's fixed part, written from criteria.json so the drafter and the checks cannot drift apart."""
    lines = ["You rewrite one sentence from a court document in simpler words for a member of the public who has no lawyer.",
             "", "The simpler version MUST stay true to the court's sentence:"]
    for cr in C["groups"][0]["criteria"]:
        lines.append("- %s" % cr["says"])
    lines += ["", "The simpler version SHOULD be easier to read:"]
    for cr in C["groups"][1]["criteria"]:
        if cr["how"] != "not checked yet":
            lines.append("- %s" % cr["says"])
    lines += ["", "Aim for a sixth grade reading level. Sixth grade is the target, not a ceiling to get far under: a version at grade 3 has usually lost something.",
              "Change as little as you can. Keep the court's sentence order and its structure. Swap a hard word for a common one. Split a sentence only when it runs past 20 words, and then into two, not four.",
              "Do not chop one sentence into several very short ones. Keep every detail: who, what, when, and under what condition.",
              "Keep every condition and limit: if the court's sentence says \"if\", \"unless\", \"only\", \"until\", \"in general\", \"may\" or \"must\", your version says it too. Never split an \"if\" from what depends on it, and never turn \"if you were\" into \"you were\".",
              "Keep who each thing is about. Do not shorten \"protected household members\" to \"members\".",
              "Simpler does not mean casual. Use the court's own neutral words for what happened and for people. Never judge or label: no \"bad\", no \"stuff\", no \"okay\", no slang.",
              "Do not explain a legal term. Keep it exactly as the court writes it; the reader is shown the court's definition separately.",
              "Never use a long dash. Never use these words: %s." % ", ".join(pack.get("banned_words", [])) if pack.get("banned_words") else "Never use a long dash."]
    return "\n".join(lines)


FALLBACK_MODELS = ("claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5")
ANSWER_SHAPE = {"type": "json_schema", "schema": {"type": "object", "properties": {"plain": {"type": "string"}}, "required": ["plain"], "additionalProperties": False}}


def ask_claude(model, prompt):
    """One draft from a hosted Claude model, through Anthropic's own Python package (pip install anthropic).
    The package finds the credentials itself: a sign-in made with `ant auth login`, or the ANTHROPIC_API_KEY
    variable. Nothing here reads, prints or stores a key. The court's sentence is sent to Anthropic; court forms
    are public, but this is the one step in the kit where text leaves the computer."""
    try:
        import anthropic
    except ImportError:
        raise SystemExit("STOPPED: drafting with a Claude model needs Anthropic's package. Install it with: pip install anthropic")
    client = anthropic.Anthropic()
    extra = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"} if model in FALLBACK_MODELS else {}
    try:
        # No temperature and no thinking setting: these models reject a temperature and choose their own thinking.
        response = client.beta.messages.create(model=model, max_tokens=16000, output_config={"format": ANSWER_SHAPE},
                                               messages=[{"role": "user", "content": prompt}], **extra)
    except anthropic.AuthenticationError:
        raise SystemExit("STOPPED: not signed in to the Claude API. Run `ant auth login`, or set ANTHROPIC_API_KEY, then run this again.")
    except anthropic.NotFoundError:
        raise SystemExit("STOPPED: the Claude API does not know the model %r" % model)
    except anthropic.RateLimitError:
        raise SystemExit("STOPPED: the Claude API is still limiting requests after its retries. Run this again later; finished sentences are not saved by a stopped run.")
    except anthropic.APIStatusError as e:
        raise SystemExit("STOPPED: the Claude API returned an error (%s): %s" % (e.status_code, e.message))
    except anthropic.APIConnectionError:
        raise SystemExit("STOPPED: could not reach the Claude API. Check the internet connection.")
    if response.stop_reason == "refusal":
        raise SystemExit("STOPPED: the model declined to rewrite a sentence%s" % ((": " + str(response.stop_details.category)) if getattr(response, "stop_details", None) else ""))
    text = next((b.text for b in response.content if b.type == "text"), "")
    out = str(json.loads(text).get("plain", "")).strip() if text.strip() else ""
    if not out:
        raise SystemExit("STOPPED: %s returned no sentence (stop reason: %s)" % (model, response.stop_reason))
    return re.sub(r"\s+", " ", out)


def ask(model, prompt, temperature):
    if model.startswith("claude-"):
        return ask_claude(model, prompt)
    body = {"model": model, "prompt": prompt, "stream": False, "think": False, "format": "json",
            "options": {"num_ctx": 4096, "temperature": temperature, "num_predict": 300}}
    req = urllib.request.Request(HOST + "/api/generate", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=600))
    if r.get("prompt_eval_count", 0) > 3700:
        raise SystemExit("STOPPED: the request is too long for the model's window (%s tokens)" % r.get("prompt_eval_count"))
    text = r.get("response", "").strip()
    if not text:
        raise SystemExit("STOPPED: %s returned nothing after %s tokens" % (model, r.get("eval_count")))
    d = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    out = str(d.get("plain", "")).strip()
    if not out:
        raise SystemExit("STOPPED: %s returned no sentence: %s" % (model, text[:200]))
    return re.sub(r"\s+", " ", out)


def judge(court, plain, terms, pack):
    """(marks that count against the draft, every mark, the check's figures). A rule of the first group that a script
    can test is a fail here, the same as in the kit's run."""
    r = criteria.check(court, plain, terms, pack)
    marks = list(r["marks"])
    for f in kit.rule_faults(court, plain, pack):
        marks.append({"id": "rule", "level": "fail", "note": f})
    r["marks"] = marks
    return [m for m in marks if m["level"] != "signal"], r


def score(against, r, goal=6):
    """Lower is better: nothing over a limit, then the fewest goals missed, then the grade nearest the target.
    Nearest, not lowest: a draft far under the target has usually lost something."""
    return (sum(1 for m in against if m["level"] == "fail"), len(against), abs(r["grade"] - goal))


def examples(pack_dir, pack, terms, how_many, not_these):
    """Worked examples for the drafter: court sentences beside the simpler versions already in use that meet every
    scripted criterion and that every saved reader called the same. Sentences the drafter is about to rewrite are
    left out, so it is never shown the answer to its own task."""
    quotes = {q["key"]: q["text"] for q in kit.load(os.path.join(pack_dir, "out", "quotations.json"), [])}
    readings = kit.load(os.path.join(pack_dir, "readings.json"), {})
    good = []
    for e in kit.load(os.path.join(pack_dir, "out", "plain.json"), []):
        if e["status"] != "shown" or e["key"] in not_these:
            continue
        court = quotes[e["key"]]
        against, _ = judge(court, e["plain"], terms, pack)
        saved = readings.get(e["key"], {})
        verdicts = [str(m.get("verdict", "")).lower() for m in saved.get("meaning", {}).values()] if saved.get("for") == e["checked_for"] else []
        marks = [v for m in saved.get("meaning", {}).values() for v in (m.get("elements") or {}).values() if v in ("changed", "missing", "added")]
        if not against and verdicts and all(v == "same" for v in verdicts) and not marks and len(court.split()) >= 10:
            # prefer examples that carry a condition, a duty or a number, since those are what a draft loses
            weight = sum(bool(re.search(p, court, re.I)) for p in (r"\bif\b|\bunless\b|\bonly\b", r"\bmust\b|\bcannot\b|\bmay\b", r"\d"))
            good.append((-weight, -len(court.split()), e["key"], court, e["plain"]))
    good.sort()
    return [(c, p) for _, _, _, c, p in good[:how_many]]


def checklist(model, court):
    """What in the court's sentence has to survive, as the model itself lists it before drafting: who, how strong
    the duty is, each condition, time, number and consequence. Listing them first is the information the first
    drafts lacked; they were told to keep "every detail" without being made to name one."""
    prompt = ("Sentence A is from an Indiana court's instructions:\n\"%s\"\n\n"
              "List what a simpler restatement must not lose. For each that the sentence has, quote the exact words: "
              "who (each person or office that acts or is affected), duty (must, may, can, should, cannot, recommended), condition (if, unless, only, when, in general), "
              "exception, time, amount (every number), consequence (what happens), scope (where or what it covers). Leave out any the sentence does not have.\n"
              "Answer with one JSON object, for example {\"who\": [\"the Clerk\", \"each Respondent\"], \"duty\": [\"has to\"], \"amount\": [\"one\"]}." % court)
    body = {"model": model, "prompt": prompt, "stream": False, "think": False, "format": "json", "options": {"num_ctx": 4096, "temperature": 0, "num_predict": 300}}
    req = urllib.request.Request(HOST + "/api/generate", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    text = json.load(urllib.request.urlopen(req, timeout=600)).get("response", "")
    try:
        d = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    except Exception:  # noqa: BLE001
        return ""
    parts = []
    for k in ("who", "duty", "condition", "exception", "time", "amount", "consequence", "scope"):
        v = d.get(k)
        v = [str(x) for x in v] if isinstance(v, list) else ([str(v)] if v else [])
        v = [x for x in v if x.strip() and x.lower() in court.lower()]   # only words that are really in the sentence
        if v:
            parts.append("%s: %s" % (k, "; ".join("\"%s\"" % x for x in v)))
    return "\n".join(parts)


def draft_one(model, fixed, court, current, terms, pack, shots=(), with_checklist=False, check_elements=False, element_reader=None):
    keep = terms.found(court)
    names = [n for n in terms.names if n in court]
    base = fixed
    if shots:
        base += "\n\nExamples of simpler versions that keep everything the court's sentence says:\n" + "\n".join("Court: \"%s\"\nSimpler: \"%s\"" % (c, p) for c, p in shots)
    base += "\n\nThe court's sentence:\n\"%s\"\n" % court
    if with_checklist:
        listed = checklist(element_reader or model, court)
        if listed:
            base += "\nThese must all still be in your version, meaning the same thing:\n%s\n" % listed
    if keep or names:
        base += "\nKeep these exactly as written: %s.\n" % ", ".join(keep + names)
    best, tries, feedback = None, [], ""
    if current:
        against, r = judge(court, current, terms, pack)
        # The version in use has already been read against the court's sentence by two readers. Editing it keeps
        # that work; writing a new one from the court's sentence throws it away and, in the first runs, lost meaning.
        feedback = ("\nThis simpler version has already been checked against the court's sentence and says the same thing:\n\"%s\"\n"
                    "Edit THIS version. Fix only these problems: %s. Keep every other word, every detail and every condition as it is.\n"
                    % (current, "; ".join(m["note"] for m in against) or "none"))
    for i in range(TRIES):
        prompt = base + feedback + "\nAnswer with one JSON object: {\"plain\": \"the simpler version\"}"
        text = ask(model, prompt, 0.0 if i == 0 else 0.3)
        against, r = judge(court, text, terms, pack)
        if check_elements:
            # The strict legal-element question, put to the draft before it is accepted. What it marks is sent back
            # by name, so a retry is told "you changed who must act", not only that a grade is too high.
            import reader
            try:
                el = reader.ask_elements(element_reader or model, court, text)
            except reader.BadAnswer:
                el = {}
            says = {e["id"]: e["name"].lower() for e in reader._framework()["questions"][1]["elements"]}
            for e, v in el.items():
                if str(v).lower() in ("changed", "missing", "added") and e in says:
                    against.append({"id": "element", "level": "miss", "note": "a reader says your version has %s: %s" % ({"changed": "changed", "missing": "dropped", "added": "added"}[str(v).lower()], says[e])})
        tries.append({"plain": text, "grade": r["grade"], "against": [m["note"] for m in against]})
        if best is None or score(against, r) < best[0]:
            best = (score(against, r), text, against, r)
        if not against:
            break
        feedback = ("\nThis simpler version has already been checked against the court's sentence and says the same thing:\n\"%s\"\n"
                    "Your edit of it was:\n\"%s\"\nYour edit has these problems: %s. Edit the checked version again, changing as few words as you can.\n"
                    % (current or court, text, "; ".join(m["note"] for m in against)))
    return best, tries


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = {a.split("=")[0]: (a.split("=", 1)[1] if "=" in a else True) for a in sys.argv[1:] if a.startswith("--")}
    if not args:
        raise SystemExit(__doc__)
    pack_dir, model = args[0], opt.get("--model", "qwen3.8:27b")
    s = criteria.survey(pack_dir)
    pack, terms = s["pack"], s["terms"]
    only = set(str(opt["--only"]).split(",")) if "--only" in opt else None
    todo = [r for r in s["rows"] if (only and r["key"] in only) or (not only and ("--all" in opt or any(m["level"] != "signal" for m in r["marks"])))]
    fixed = instructions(criteria.CRITERIA, pack)
    local_reader = str(opt["--reader"]) if "--reader" in opt else None
    if model.startswith("claude-") and ("--checklist" in opt or "--elements" in opt) and not local_reader:
        raise SystemExit("STOPPED: --checklist and --elements are answered by a model on this computer. With a Claude drafter, name one: --reader=qwen3.8:27b")
    name = str(opt["--name"]) if "--name" in opt else ""
    shots = examples(pack_dir, pack, terms, int(opt["--examples"]), {r["key"] for r in todo}) if "--examples" in opt else []
    if "--examples" in opt:
        print("%d worked examples given to the drafter" % len(shots), flush=True)
    out, t0 = {}, time.time()
    for n, r in enumerate(todo):
        before_against, before = judge(r["court"], r["plain"], terms, pack)
        best, tries = draft_one(model, fixed, r["court"], r["plain"], terms, pack, shots=shots, with_checklist="--checklist" in opt, check_elements="--elements" in opt, element_reader=local_reader)
        sc, text, against, after = best
        better = sc < score(before_against, before)
        out[r["key"]] = {"court": r["court"], "today": r["plain"], "draft": text, "model": model, "tries": tries,
                         "today_grade": before["grade"], "draft_grade": after["grade"], "court_grade": after["grade_court"],
                         "today_against": [m["note"] for m in before_against], "draft_against": [m["note"] for m in against],
                         "draft_signals": [m["note"] for m in after["marks"] if m["level"] == "signal"],
                         "meets": not against, "better_than_today": better,
                         "checked_for": kit.fingerprint(r["court"], text), "read_by": [], "reviewed": None}
        if (n + 1) % 10 == 0:
            print("  %d of %d drafted" % (n + 1, len(todo)), flush=True)
    secs = time.time() - t0
    calls = sum(len(v["tries"]) for v in out.values())
    how = [x for x, on in (("%d worked examples" % len(shots), bool(shots)), ("a list of what must survive", "--checklist" in opt), ("the legal-element check fed back", "--elements" in opt)) if on]
    result = {"model": model, "drafted_on": time.strftime("%Y-%m-%d"), "tries_allowed": TRIES, "with": how, "drafts": out}
    if name:   # a named run is kept beside the others for comparison, and does not replace the pack's drafts
        kit.save(os.path.join(pack_dir, "drafts-%s.json" % name), result)
    else:
        kit.save(os.path.join(pack_dir, "drafts.json"), result)
        with io.open(os.path.join(pack_dir, "out", "drafts.html"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(page(pack_dir))
    v = list(out.values())
    print("%d sentences drafted again with %s in %d calls (%.1f seconds a call)" % (len(v), model, calls, secs / max(1, calls)))
    print("%d now meet every scripted criterion; %d are better than today's and still miss something; %d are no better than today's"
          % (sum(1 for x in v if x["meets"]), sum(1 for x in v if not x["meets"] and x["better_than_today"]), sum(1 for x in v if not x["meets"] and not x["better_than_today"])))
    goal, limit = pack.get("reading_grade_goal", 6), pack.get("reading_grade_limit", 9)
    for label, k in (("today", "today_grade"), ("drafts", "draft_grade")):
        print("  %-7s at or under %s: %d   over %s up to %s: %d   over %s: %d   average %.1f" % (
            label, goal, sum(1 for x in v if x[k] <= goal), goal, limit, sum(1 for x in v if goal < x[k] <= limit), limit, sum(1 for x in v if x[k] > limit), sum(x[k] for x in v) / max(1, len(v))))


def page(pack_dir):
    """out/drafts.html: the court's sentence, today's simpler version and the new draft, side by side."""
    d = kit.load(os.path.join(pack_dir, "drafts.json"))
    pack = kit.load(os.path.join(pack_dir, "pack.json"))
    terms = criteria.Terms(pack_dir, pack)
    import criteria_page
    v = d["drafts"]
    goal, limit = pack.get("reading_grade_goal", 6), pack.get("reading_grade_limit", 9)
    n = len(v)
    meets = [k for k, x in v.items() if x["meets"]]
    better = [k for k, x in v.items() if not x["meets"] and x["better_than_today"]]
    worse = [k for k, x in v.items() if not x["meets"] and not x["better_than_today"]]

    def band(key):
        a = sum(1 for x in v.values() if x[key] <= goal)
        b = sum(1 for x in v.values() if goal < x[key] <= limit)
        return a, b, n - a - b

    out = [pages.head("New drafts of the simpler wording", "Court text kit, drafts for review", "New drafts, written to the criteria",
                      "%d simpler sentences that missed a criterion were drafted again by a model on this computer (%s), with up to %d tries each. "
                      "Nothing here is in use. A draft still has to be read by a second model that did not write it, and approved by a person."
                      % (n, esc(d["model"]), d["tries_allowed"])).replace("</style>", criteria_page.EXTRA_CSS + ".three{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px}.three h3{margin:0 0 4px;font-size:12.5px;line-height:18px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}.three p{margin:0}@media (max-width:860px){.three{grid-template-columns:1fr}}</style>")]
    out.append("<div class=\"tiles\">%s</div>" % "".join("<div class=\"tile\"><b>%s</b><span>%s</span></div>" % t for t in [
        (n, "sentences drafted again"), (len(meets), "now meet every criterion a script can check"),
        (len(better), "are better than today's and still miss something"), (len(worse), "are no better than today's, so today's stays")]))
    t, dr = band("today_grade"), band("draft_grade")
    mean = lambda k: sum(x[k] for x in v.values()) / max(1, n)  # noqa: E731
    lab = ["At or under grade %s (the goal)" % goal, "Over %s, up to %s" % (goal, limit), "Over grade %s (the limit)" % limit]
    cls = ["", "mid", "over"]
    bars = ["<div class=\"h\"></div><div class=\"h\">Today's (average %.1f)</div><div class=\"h\">The new drafts (average %.1f)</div>" % (mean("today_grade"), mean("draft_grade"))]
    for i in range(3):
        bars.append("<div>%s</div>" % esc(lab[i]))
        for val in (t[i], dr[i]):
            bars.append("<div class=\"bar2 %s\"><span style=\"width:%d%%\"></span><b>%d</b></div>" % (cls[i], round(70 * val / max(1, n)), val))
    out.append("<h2>Reading grade of these %d, before and after</h2><p class=\"sub\">Counted with the court's own terms set aside.</p><div class=\"bars\">%s</div>" % (n, "".join(bars)))
    out.append("<p class=\"note\">A lower grade is not proof the meaning held. Every draft below still needs its reading by a second model, and yours.</p>")

    def card(k):
        x = v[k]
        ag = "".join("<div class=\"lvl\"><span class=\"tag p\">still misses</span> %s</div>" % esc(a) for a in x["draft_against"])
        sg = "".join("<div class=\"lvl\"><span class=\"tag c\">for a reader</span> %s</div>" % esc(a) for a in x["draft_signals"])
        was = "".join("<div class=\"lvl\"><span class=\"tag\">missed</span> %s</div>" % esc(a) for a in x["today_against"])
        return ("<div class=\"card\"><div class=\"three\"><div><h3>The court (grade %.1f)</h3><p>%s</p></div><div><h3>Today's (grade %.1f)</h3><p>%s</p>%s</div>"
                "<div><h3>New draft (grade %.1f, %d %s)</h3><p>%s</p>%s%s</div></div><p class=\"where\">%s. Not read by a second model yet.</p></div>"
                % (x["court_grade"], esc(x["court"]), x["today_grade"], esc(x["today"]), was, x["draft_grade"], len(x["tries"]), "try" if len(x["tries"]) == 1 else "tries",
                   criteria_page.mark_terms(x["draft"], terms), ag, sg, esc(k)))

    for title, keys, opened in (("Now meet every scripted criterion", meets, True), ("Better than today's, still missing something", better, False), ("No better than today's", worse, False)):
        keys = sorted(keys, key=lambda k: v[k]["today_grade"] - v[k]["draft_grade"], reverse=True)
        out.append("<h2>%s <small>%d</small></h2><details%s><summary>Open the %d</summary>%s</details>" % (esc(title), len(keys), " open" if opened else "", len(keys), "".join(card(k) for k in keys)))
    out.append("</main></body></html>")
    return "\n".join(out)


if __name__ == "__main__":
    main()
