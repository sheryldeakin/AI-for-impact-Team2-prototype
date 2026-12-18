# Court text kit

The kit takes the court's own documents for one process, checks every sentence quoted from them, checks the simpler wording written for each sentence, and writes data files that an interactive guide or another site can use. It also writes one page for the team to review and one list for court staff.

The design is in `docs/reuse-kit-spec.html`.

## Three parts, usable one at a time

| Part | Command | What it needs | What it gives | Rewords anything? |
|---|---|---|---|---|
| **1. Sources** | `python -I kit/sources.py <pack>` | The name of the process and the court's site, in `pack.json` | Every document the court publishes for the process and what each is for; the pack's documents saved with their text; the outside sites the court links to | No |
| **2. Questions and answers** | `python -I kit/questions.py <pack>` | The documents' text in `text/` (from part 1, or put there by hand), `quotations.json`, `questions.json` | Each quotation with proof it is the court's, word for word; the questions a guide may answer with those sentences; the questions it must decline | No. An answer is the court's own sentences |
| **3. Simpler wording** | `python -I kit/wording.py <pack>` | `out/quotations.json` (from part 2, or a checked list of your own), `plain.json` | Each simpler sentence checked, sorted and ready for review | Yes. This is the only part where meaning can be lost |

**All three together:** `python -I kit/kit.py <pack>` (add `--offline` to use what is already saved). It runs part 1, then 2, then 3, and gives the same result as running them one by one.

Each part reads and writes plain files in the pack folder, so a team can start at any part by supplying that part's input. Each writes its own page for a person to check: `out/sources.html`, `out/questions.html`, `out/review.html`.

Steps that use a model, all on this computer through [Ollama](https://ollama.com) (install it, then `ollama pull qwen3.8:27b`, or name another model with `--model=`). No sentence leaves the computer:

| Command | Part | What it does |
|---|---|---|
| `python -I kit/propose.py <pack>` | 2 | Reads each page and proposes the sentences worth quoting and the question each answers. A sentence that is not on the page word for word is thrown away. Writes `proposed.json` and `out/proposed.html`, and changes nothing a person chose |
| `python -I kit/criteria.py <pack>` | 3 | Checks the shown sentences against the written criteria (no model). Writes `out/criteria.html` |
| `python -I kit/draft.py <pack>` | 3 | Edits each sentence that misses a criterion, up to three tries. Writes `drafts.json` and `out/drafts.html`, and changes no sentence in use |
| `python -I kit/reader.py <pack> --model=<name>` | 3 | Has a second model read each draft against the court's sentence |

What a model proposes or drafts is never used until a person moves it into the pack and approves it on the review page.

## Where this stands, and what comes next

As of 17 December 2026. Read this before using anything the kit produces.

**Two pages to send to court staff.** `python -I kit/brief.py kit/packs/<name>` writes `docs/court-text-kit-brief.html` (the one question for the court, a few sentences as the public would see them, and how to answer) and `docs/court-text-kit-review-packet.html` (the simpler sentences that carry legal weight, then the legal definitions, each with boxes to mark and a place to write). Both are written for people who have not seen this project, and both print. To print who receives the answer and by when, add `"brief": {"reply_to": "...", "reply_by": "..."}` to `pack.json`.

**What has not happened**

- **No lawyer has reviewed any of it.** The team could not reach an Indiana lawyer before handoff. Nothing here is a legal opinion.
- **Court staff have not reviewed the simpler wording.** 21 legal definitions are held back and show only the court's words. The other 95 simpler sentences have been read by models and by the team, not by the court.
- **No simpler sentence has a recorded approval by a person** in the kit's review file.
- **Nobody has tested the simpler sentences with the people who would read them.**

**The one question to put to the court first**

May a site restate the court's own instructions in plainer words, labeled as the site's wording, with the court's exact sentence beside it? Indiana's guide "Legal Information vs. Legal Advice" allows a general explanation of how the court process works and forbids legal interpretations of laws. It does not say which a plain restatement is, and it does not mention software. Everything in part 3 depends on the answer.

**Next steps, in order**

1. Put that question to court staff, with five or six of the simpler sentences shown beside the court's as a reader sees them.
2. Ask an Indiana lawyer to read the framework in `kit/legal.json` and the marked sentences in `out/legal.html`. An hour would do.
3. Have court staff strike from two lists: the 21 held definitions, and the sentences that carry a duty, a deadline or a consequence.
4. Have a person read every simpler sentence on `out/review.html` and record a decision. Start with the ones a reader marked.
5. Until steps 1 to 4 are done, a site should show the court's exact words first, with the simpler wording one press away.
6. Test the simpler sentences with people who have filed, or would file, without a lawyer.

**What can be relied on today**

- Parts 1 and 2 reword nothing. Every quotation is checked against the court's document word for word, and a guide answer is the court's own sentences.
- Part 3's checks and readers point a person at sentences worth a second look. They do not approve anything. In this project's trials the same model caught a dropped duty or missed it depending on one sentence in the question it was asked.

**What is unfinished in the kit itself**

- The new drafts in `drafts.json` have not been read by a model other than the one that wrote them. They are not in use.
- A model small enough for an ordinary laptop could not do the reading. The readers used here need a graphics card with about 18 GB of memory.
- The sources and proposals cannot be accepted from the review page; a person edits the pack's files.
- The kit has been run on one process in one state.

## Which model writes the simpler wording

Drafting is the one step where the choice of model changes the result. The kit offers two, and the report (`docs/court-text-kit-report.html`, "Which model can write the simpler wording?") has the measured comparison on the same 70 sentences.

**A model on your computer (the default).** Free, and no text leaves the computer.

```
ollama pull qwen3.8:27b
python -I kit/draft.py kit/packs/<name>
python -I kit/draft.py kit/packs/<name> --examples=8 --checklist --elements    with the improved prompting
```

Know this before relying on it:

- In the comparison, a judge from another company found that its drafts changed the meaning of the court's sentence more than twice as often as Claude's.
- Better prompting (worked examples, a list of what must survive, the legal-element check fed back) made its drafts less choppy. It did not reduce how often the meaning changed.
- It needs a graphics card with about 18 GB of memory. A smaller model that fits an ordinary laptop could not do the reading step at all.
- Treat its drafts as a first pass for a person to rewrite.

**Claude, a hosted model, for better results.** Costs money per run, and the court's sentences are sent to Anthropic. Court forms are public, but this is the one step where text leaves the computer.

```
pip install anthropic
ant auth login                      sign in to the Claude Console in a browser (or set ANTHROPIC_API_KEY)
python -I kit/draft.py kit/packs/<name> --model=claude-fable-5-2
```

- **The model used in the comparison was Claude Fable 5.2 (`claude-fable-5-2`).** `claude-opus-5-5` costs less and was not tested here.
- The comparison ran Claude through Claude Code, as a fresh session that had not seen this project, with the same instructions and up to three tries. The `--model=claude-...` command above does the same loop through Anthropic's Python package. That command was tested with a stand-in for the package; no live call was made from this kit, because this project had no API account.
- Claude still changed the meaning in some sentences. It is better, not safe.

**Either way,** a draft is never used until a model that did not write it has read it and a person has approved it on the review page.

## Find the sources

```
python -I kit/find.py kit/packs/indiana-protection-order            read the court's site, then write sources.json
python -I kit/find.py kit/packs/indiana-protection-order --offline  use the pages and form texts already saved in the pack
```

`pack.json` needs the process and the court's site: `"find": { "site": "https://www.in.gov", "under": "/courts/" }`.

| Step | What happens |
|---|---|
| Court pages | The site's published list of pages is read. A page is kept when its address carries the words of the process ("Ask for an order for protection" gives "order" and "protect"). Their links are followed one step inside the court's site, and a linked page is kept when its heading carries the same words. |
| Documents | Every PDF those pages link to is listed, with the form number and title from the court's own table. The same file under two addresses is listed once. |
| Forms named in forms | Each PDF's text is searched for the numbers of other forms. A form that is named and is on no page is reported. |
| What each is for | A rule proposes one of: the filer fills it in, the filer reads it, the court or an officer fills it in, the other party fills it in, court staff use it, a different filer, a later step, a different process, background. The first two are proposed for the pack. The rule reads the title only, so it is a proposal. |
| Outside sites | Every site outside the court's that those pages link to is recorded with the court's own link text. None is read. |

It writes `sources.json` (every document, what it is for, why, how it was found, and the notices), `out/resources.json` (the outside sites), `index/` (the court pages as served) and `found/` (the text of each PDF). The review page shows the list under part 1, with the notices first.

To overrule a proposal, add a line to `pack.json` and run again:

```json
"sources_decisions": { "center-bb-po-form-coversheet": { "included": false, "by": "team", "reason": "..." } }
```

For the first pack, `sources.expected.json` is the same list sorted by a person who read each document. `tests/test_kit_find.py` compares the two. On 16 December 2026 the kit found all 30 PDFs on the court's forms page and 7 more, proposed the four this project used, and differed from the person on two: the cover sheet and PO-0107.

What it does not do yet: a document it proposes is not added to the pack's `documents` by itself, the list cannot be changed from the review page, and it has been run on one process in one state.

## Run it

```
python -I kit/kit.py kit/packs/indiana-protection-order            fetch the court's files again, then check everything
python -I kit/kit.py kit/packs/indiana-protection-order --offline  use the files already saved in the pack
```

It needs Python 3.10 or later and the `pypdf` package. It exits with 1 when a source is refused or a quotation is not in its document. The report is written either way.

## What a run does

| Step | What happens |
|---|---|
| Fetch and save | Each document in `pack.json` is read from its address, after the site's robots file is checked. The file is kept as served in `originals/`, its text page by page in `text/`, and its address, date and fingerprint in `sources.lock.json`. A scanned PDF, a sign-in page or an almost empty page is refused. A file whose fingerprint changed since the last run is reported, and the earlier file is moved to `originals/previous/`. |
| Match | Every quotation must be in its document word for word. Spacing, curly quotation marks, long dashes typed as two hyphens, and joined letters do not count as differences. The page the sentence is on is found. |
| Check | Every simpler sentence is tested against the wording rules, scored for reading grade, and paired with the saved readings by models that did not write it. A reading counts only for the exact two sentences it was made for. |
| Sort | Each sentence is `shown`, `court_words_only`, `held` (for court staff), `unread` (no current reading) or `dropped` (not in the court's document). A decision recorded in the pack comes first, then a person's review, then the rule. |

## What it writes, in the pack's `out/` folder

| File | What it is |
|---|---|
| `quotations.json` | Each court sentence, its document, its page, and whether it was found word for word |
| `plain.json` | Each simpler sentence, its status and reason, its reading grades, what each reader said, and `reviewed` |
| `guide.json` | Each question an interactive guide may answer: the question, a fixed lead-in, and the keys of the court's sentences it shows. Also the questions a guide must decline |
| `review.html` | The team's one review page |
| `held.html` | The sentences waiting for court staff, to print or send |
| `report.html` | The counts, the sources, and every sentence a reader marked |

**The rule for any site that reads these files:** show a simpler sentence only when its `status` is `shown` and `reviewed` is filled in. Until then, show the court's exact words. Always keep the court's sentence one press away, and label the simpler one with the pack's `label`.

## The review

Open `out/review.html`. Work down the page, write your name in the bar at the bottom, and press **Save decisions**. The browser saves a file named `review.json`. Put it in the pack folder and run the kit again.

- A sentence a reader marked can be approved only with a written reason.
- An edit made on the review page is used on the next run and is checked like any other wording. It is not shown until it has been read again.
- A decision is kept across runs. It stops counting when the court's sentence or the simpler one changes.

## A pack

```
kit/packs/<name>/
  pack.json           the process, the documents and their addresses, the settings
  quotations.json     key, document, page, text
  plain.json          the simpler sentences, and the decisions already made (held, court_words_only, kept)
  readings.json       what each reader said, and the fingerprint of the pair it read
  questions.json      the guide's questions, and the ones it declines
  review.json         what a person decided on the review page (written by the browser)
  sources.lock.json   address, date and fingerprint of each saved file (written by the kit)
  originals/  text/   the court's files and their text (written by the kit)
  out/                what the run writes
```

`pack.json` for the first pack:

```json
{
 "process": "Ask for an order for protection",
 "state": "Indiana",
 "documents": {
  "po0102": { "name": "PO-0102", "title": "Instructions for Petition", "url": "https://www.in.gov/dA/94811f5351/center-bb-po-form-po-0102.pdf?language_id=1", "kind": "court" }
 },
 "label": "The site's wording, not the court's.",
 "banned_words": ["chatbot", "helper"],
 "not_numbers": ["PO-0104", "35-42-4", "IDACS/NCIC"]
}
```

`not_numbers` lists text that looks like a number and is not one, such as a form's name, so the rule "every number stays" does not trip on it.

## The wording rules the kit checks

1. Every number, dollar amount, phone number and email address in the court's sentence is in the simpler one, and none is added.
2. It does not advise ("you should", "we recommend", "it is best", "make sure"), unless the sentence says the instructions say so.
3. No sentence in it runs past 40 words.
4. It is not a copy of the court's sentence, and not much longer than it.
5. It uses none of the pack's banned words and no long dash.

Whether the meaning is the same is not something a rule can check. That is what the two readers and the review page are for.

## The first pack

`kit/packs/indiana-protection-order/` is this project's own material. `python -I kit/make_first_pack.py` rewrites it from the site's files, and `tests/test_kit.py` fails when the pack and the site disagree. Run on that pack, the kit gives the same figures as the site's page "How the simpler language is written and checked", which the site's build computes by a different route.

To read a pair that has no current reading, run `python tools/plain_verify.py --codex --local` and `python tools/plain_second.py --codex --local`, then `python -I kit/make_first_pack.py`. Reading from inside the kit comes with the next cut.

## Limits

- **It is not a legal review.** A reading by a model is a second opinion. Whether a restatement is permitted is for the court to decide.
- **It does not sign in anywhere.** A form behind a login is saved into `originals/` by hand.
- **It does not read scanned forms.**
- **The check against the court's guide on legal information is Indiana's.** A pack for another state supplies that state's.
