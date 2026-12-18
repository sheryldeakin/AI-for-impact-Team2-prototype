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
