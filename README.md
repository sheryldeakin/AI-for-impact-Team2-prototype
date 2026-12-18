# Indiana protection order e-filing prototype

A working prototype of filing for a protection order online in Indiana, from preparing the petition to the court's review. It was built for the Indiana Office of Judicial Administration in Northeastern University's AI for Impact course, Fall 2026.

Everything in it is synthetic. No real filings, no real accounts, and nothing is sent to a court or to anyone.

**Try it: https://indiana-filing-prototype.vercel.app**

- Choose a way in, as a petitioner or as court staff, and press the demo sign-in button.
- Add `?tour=filer` or `?tour=clerk` to the address for a guided walkthrough of either side.
- Add `?controls=1` to see every view at once, with the demo controls.

## What it does

- **Prepare your petition.** The court's petition, one question at a time. Each question says which blank on the court's form it fills, and the court's own sentence can be shown beside plainer wording.
- **Track your filing.** Nine stages, with updates by email, text or phone call. When the court returns a filing, the petitioner can send the fixed document.
- **Clerk review, for court staff.** Open a filing, return it with a reason and a fix-by date or accept it, and step through the court-system events. Court staff also see a dashboard.
- **The interactive guide**, beside every view. It answers only with a quotation from a court document, naming the document and page. It never writes on the petition, never chooses or predicts for the person, and says when it does not know and who to ask.
- **Safety and access.** A Quick exit button on every page, and accessibility settings: read aloud, high contrast, larger text and reduced motion.

## Documents for the court

These pages are HTML. Download one and open it in a browser.

| Document | What it is |
|---|---|
| [`docs/court-text-kit-brief.html`](docs/court-text-kit-brief.html) | The one question for the court about plainer wording, with six sentences as the public would see them |
| [`docs/court-text-kit-review-packet.html`](docs/court-text-kit-review-packet.html) | The plainer sentences to review and mark up |
| [`docs/court-text-kit-report.html`](docs/court-text-kit-report.html) | How the court text kit works and what its tests showed |
| [`docs/usability-testing-plan.md`](docs/usability-testing-plan.md) | How to test the prototype with people who would use it |
| [`docs/posthog-evaluation.md`](docs/posthog-evaluation.md) | How PostHog analytics could measure usability testing |
| [`docs/guide-coverage-review.md`](docs/guide-coverage-review.md) | Whether the guide goes right up to the line between legal information and legal advice |
| [`docs/design/`](docs/design/) | The design specification the site follows |

## The court text kit

The kit is a separate tool in [`kit/`](kit/) for courts that want to explain a process in their own words. It does three jobs, each of which can run on its own:

| Part | What it does | Rewords anything? |
|---|---|---|
| **1. Sources** | Finds every document the court publishes for a process, saves each one with its text, and lists the outside sites the court links to | No |
| **2. Questions and answers** | Proves every quoted sentence is the court's own, word for word, and lists the questions a guide may answer with those sentences and the ones it must decline | No. An answer is the court's own sentences |
| **3. Simpler wording** | Checks a simpler version of each court sentence against written criteria (reading level, every number and condition kept, no advice added, respectful wording), and has a second model compare it with the court's sentence | Yes. This is the only part where meaning can be lost, so every result is a question for a person, not an approval |

Each part writes a page for a person to check. Nothing a model proposes is used until a person moves it into the pack and approves it.

**How to use it**

1. Install Python and [Ollama](https://ollama.com), then download the model: `ollama pull qwen3.8:27b`. The model runs on your own computer, so no court text leaves it. It needs a graphics card with about 18 GB of memory.
2. Describe the process in a pack: a folder under `kit/packs/` with a `pack.json` naming the process and the court's site. `kit/packs/indiana-protection-order/` is the worked example.
3. Run all three parts with `python -I kit/kit.py kit/packs/<name>`, or one part at a time with `kit/sources.py`, `kit/questions.py` and `kit/wording.py`.
4. Open the pages it writes in the pack's `out/` folder, and review the simpler sentences on `out/review.html`.
5. To ask court staff about the simpler wording, `python -I kit/brief.py kit/packs/<name>` writes the brief and the review packet listed above.

A hosted Claude model can draft the simpler wording instead of the local one. On the same 70 sentences, a blind judge found its drafts changed the meaning in 7, against 16 and 17 for the local model with two kinds of prompting, and 61 of its 70 landed near the target reading level, against 41 and 43. The comparison is in the report. The full instructions, every command and what is still unfinished are in [`kit/README.md`](kit/README.md).

Before relying on part 3: no lawyer and no court staff have reviewed its output, and the kit has been run on one process in one state.

## What is in this repository

| Folder or file | What it holds |
|---|---|
| `src/` | The page's source: the petition, tracker, clerk review, guide, messages and styles |
| `build.py` | Builds `indiana-filing.html` from `src/`, and refuses unless every quotation matches the court's own documents |
| `indiana-filing.html` | The built page. It opens in any browser on its own |
| `tests/` | Automated checks of the logic, the guide, accessibility and the page end to end |
| `kit/` | The court text kit, a separate tool for gathering a court's documents, checking quotations and checking plainer wording. See [`kit/README.md`](kit/README.md) |
| `sources/` | The court's own documents and text that the build checks quotations against |
| `db/` | The database schema, access rules and sample data, for Supabase |
| `data/` | Synthetic filings used for testing and the dashboard |
| `explainer/` | Standalone explainer pages, such as "Who can tell you what" about legal information and legal advice |
| `tools/` | Scripts that make screenshots, synthetic data and plain-wording drafts |
| `deploy/` | The folder published to the live site |
| `docs/` | The documents above and the developer guide |

## How it is deployed

The live site at https://indiana-filing-prototype.vercel.app is a static website hosted on [Vercel](https://vercel.com). There is no server of our own: the whole prototype is one self-contained page, `indiana-filing.html`, built by `build.py` and published as `index.html`.

| Address | Page |
|---|---|
| `/` | The prototype |
| `/who-can-tell-you-what.html` | Who can tell you what: legal information and legal advice |
| `/legal-help-lesson.html` | What help can you get without a lawyer? |
| `/legal-help-storyboard.html` | Legal information and legal advice, as a storyboard |
| `/ai-tools-lesson.html` | AI tools and legal text: why it is a grey area |

- **What is published** is the `deploy/indiana-filing-prototype/` folder and nothing else. `vercel.json` at the top of the repository names that folder, so a Vercel project connected to this repository publishes the same thing.
- **The database** is a Supabase project, used for the clerk's demo queue of sample filings and for recording usability test runs. The page reaches it with Supabase's publishable key, and row-level security limits what that key can read or write. Everything in it is synthetic.
- **The first page a visitor sees** is `/welcome.html` (`src/welcome.html`): what the prototype is, who it is for, what is on the site and what to do first. The bare site address is sent there; the site itself is `/index.html`, and addresses that carry `?tour=`, `?go=`, `?controls` or `?source=` open it directly.
- **Search engines** are asked not to list the site (an `X-Robots-Tag: noindex` header), because it is a prototype and not a court service.

**To publish a new version:**

```
python -I build.py
cp indiana-filing.html deploy/indiana-filing-prototype/index.html
cp src/welcome.html deploy/indiana-filing-prototype/welcome.html
cd deploy/indiana-filing-prototype && vercel deploy --prod --yes
```

The Vercel project currently belongs to a team member's personal account. To take the site over, create your own Vercel project from this repository, or run the commands above while signed in to your own account; the address will change to your project's.

## Run it

Open `indiana-filing.html` in a browser. To build and check it:

```
python -I build.py          # build the page
python -I tests/run_all.py  # run every check
```

The browser checks need Python with Playwright and a local Chrome. Every command, how to deploy, and how to set up the database are in [`docs/developer-guide.md`](docs/developer-guide.md).

## Known limits

- Nothing sends a real message. Each update is recorded as if it had been sent.
- Answers are held in the browser's memory only, and are gone when the tab closes.
- The reasons a clerk can give for returning a filing are a placeholder list. The court sets the real one.
- No lawyer or court staff have reviewed the plainer wording, and the prototype has not been tested with people filing for a protection order.
- The database's public key is a publishable key, made to sit in a web page. Its data is protected by row-level security, and it holds synthetic data only.

## Team

Built by Sheryl Deakin, Saumya Suripeddi, Monal Akash Singh, Alexander Guo, Mahaveer, Vaishavi Jayashankar and Daymian Snowden, in Northeastern University's AI for Impact course, Fall 2026, for the Indiana Office of Judicial Administration.
