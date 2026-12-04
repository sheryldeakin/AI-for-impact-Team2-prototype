# Unified filing page

One page for one filing, in three views:

1. **Prepare your petition**: the guided petition.
2. **Track your filing**: the nine-stage tracker. The filer chooses email, text or a phone call for updates, and can send a fixed document when a filing is returned.
3. **Clerk review (court staff)**: the clerk opens the filing, returns it for correction with a reason and a fix-by date (or accepts it), and the court-system events (Odyssey) are stepped with one button each.

The page opens on a landing page with two ways in, a petitioner and court staff, three Indiana figures and the help lines. "How this site works" lists each role's four steps and links three public Background pages. Each role has a sign-in page with a demo button; there are no real accounts, so the sign-in protects nothing. A petitioner sees the first two views and court staff the third, plus a dashboard. Log out returns to the landing page and keeps the filing in memory. One footer ends every page, with a Quick exit button that puts a weather page in this page's place. Adding `?controls=1` to the address skips the landing page, shows every view and the demo controls; the browser tests use it.

Submitting the petition creates the filing. What the clerk does appears on Track, and the messages the automation sends appear on both sides. One guide sits beside all three views.

Live: https://indiana-filing-prototype.vercel.app (synthetic data only; nothing is sent to anyone).

`indiana-filing.html` is the built page. It is self-contained and opens in any browser. The only outside request is for two fonts, Public Sans and Source Serif 4.

## Build and check

```
python -I tests/run_all.py      # all of the checks below in one command, one line each
python -I build.py              # refuses unless every quotation is in the court's own text
node tests/test_guide.js        # red team set and questions in people's own words, against the router and the real catalog
node tests/test_messages.js     # no message names the case type, and no text or call states a status
node tests/test_logic.js        # filing and clerk rules: who is sent which message, when a return can be sent, which court event can come next
node tests/test_petition.js     # petition branches: which steps appear, each unmet requirement both ways, what counts as answered
python -I tests/smoke_page.py   # drives the built page end to end (needs Chrome)
python -I tests/qa_page.py      # clicks every button in both views, both themes, phone layout, keyboard
python -I tests/flow_page.py    # intake, track, clerk return, fix, accept, court events to "in force"
python -I tests/prepare_page.py # Next gating, Skip, requirements on touch, review links, rail, progress, Start over
python -I tests/terms_page.py   # bold underlined defined words, "What does ... mean?" chips, no-definition answer
python -I tests/a11y_page.py    # axe-core scan against WCAG 2.1 A and AA on every step and tab, both themes, plus keyboard focus
python -I tests/settings_page.py # accessibility settings: each setting, where it is kept, no sideways scroll at any text size, axe in high contrast, read aloud
python -I tests/tour_page.py    # the walkthrough: every stop at three widths, Back, keyboard, accessibility scan
python -I tests/usability_page.py # usability runs reach the class database, labeled automated (needs the network)
```

The browser tests need Python with Playwright. They use the Chrome given as the first argument, else the one at `CHROME_PATH`, else the default Windows install on Windows, else Playwright's own browser (`python -m playwright install chromium` once). `run_all.py` passes no argument, so set `CHROME_PATH` to choose a browser for all of them. The accessibility scan is automated only; it does not replace a pass with a screen reader.

`tests/usability_page.py` saves two runs to the class database, labeled `automated`, so it needs the network. The other browser tests open the page with `?controls=1`, and in that mode the page saves no usability run, so they never add runs counted as people.

Set `PAGE_URL` to run the browser tests against a deployed copy (`run_all.py` then skips the build and the two node checks).

`build.py` checks every petition quotation against the saved form texts in `sources/court-forms/`, runs the tracker register's own check in `sources/tracker/project/` against the three court texts in `sources/tracker/files/`, and checks that each "What is this?" answer in `src/tracker-lookup.json` is words copied from a quotation the register holds for that row.

## Deploy

```
python -I build.py
cp indiana-filing.html deploy/indiana-filing-prototype/index.html
cd deploy/indiana-filing-prototype && vercel deploy --prod --yes
```

Deploy only that folder. The copy in `deploy/` is committed, so copy the build into it in the same commit as any change to `src/`; otherwise the folder, and the site deployed from it, stays on the older page.

## Database

`db/` holds the PostgreSQL schema for filings, answers and statistics (runs as-is in Supabase's SQL editor). Synthetic data only.

1. Run `db/schema.sql`, then `db/catalog.sql`, then `db/words.sql` (common English words for redaction).
   On a project that already has an earlier schema, run `db/reset.sql` first. It deletes every table, view and
   function the schema makes, with all their rows (so only on made-up data), and keeps the storage bucket.
2. Run `db/storage.sql` for the private PDF bucket and its rules: files live at `<filing id>/<form>.pdf`; a petitioner reads their own filing's files and, while it is open, adds or removes their own `upload….pdf`; clerks and judges read every file; only server code writes the court's forms. To try it with data, run `db/samples.sql`: ten made-up filings.
   The samples are written as CSV in `db/samples/` (one file per answer table, filing ids 1–10, the confidential
   form's typed answers in their own file). `node tools/make_samples.js` checks every question and option
   against `db/codebook.csv`, moves confidential choices to `confidential_choices`, gives each filing a fixed id
   and a made-up filing number, and rewrites `db/samples.sql`; `--check` fails if it is out of date.
3. After changing a question or option in `src/petition-data.js`, run `node tools/make_db.js` to rewrite `db/catalog.sql` and `db/codebook.csv`. `node tools/make_db.js --check` fails if they are out of date.
4. `npm install` once, then `node tests/test_db.js` loads the schema into an in-memory Postgres and checks that nothing typed reaches the statistics views, that counts under 10 are hidden, that hidden-name examples stay unreadable until reviewed, that confidential answers stay in their own tables, and that the access rules hold for someone not signed in, petitioners, a clerk and an analyst, and that the sample filings load. Both checks run in `tests/run_all.py`.

Every checkbox, radio button and dropdown is a row in `options` with a fixed numeric id (kept in `db/option-ids.json`, never reused). An answer is a `(filing, option)` row in `answer_choices`. Typed answers go in `answer_text`. Answers to questions on the confidential form (PO-0104), such as sex and how the court should notify the petitioner, go in `confidential_choices` and `confidential_text` instead; a trigger refuses them anywhere else. `form_quality` records per page whether it was answered, left blank or marked "I don't know", the time spent and word counts, with no answers. Statistics read the `option_counts` and `step_quality` views, never the answer tables, and leave out the confidential form. Any count from 1 to 9 comes out empty with `fewer_than_10 = true`, and a page seen by fewer than 10 filings shows no figures.

Usability testing: each time someone (a tester, or an automated test) goes through the petition, the page can save one row to `usability_runs` by calling `record_usability_run(completed, first_step_id, last_step_id, seconds_spent, incident_count, incident_words, source, incident_chars)`. With supabase-js: `client.rpc("record_usability_run", { completed: true, first_step_id: "county", last_step_id: "submitted", seconds_spent: 540, incident_count: 2, incident_words: 160, incident_chars: 900, source: "automated" })`. It needs no sign-in, takes numbers and step ids only (the ids in `steps`; `source` is `person` or `automated`), and refuses anything out of range. Nothing can be read back with the public key. In the SQL editor, `select * from usability_summary` gives runs, completion rate, average time to finish and average words and characters per incident description, by source and for all; `select * from usability_steps where started > 0 or stopped > 0` gives where runs started and where unfinished runs stopped.

Security levels demo: `db/demo.sql` (run after `samples.sql`; safe to run again) backs the panel at the top of Clerk review (`src/demo-levels.js`). Pick Level 1, 2 or 3 Security; every field at that level or below is shown at once, with an eye button that hides or shows it like a password field, and every field above it shows only dots and a crossed-out, blurred eye. Level 1 is form stats (counts across the ten sample filings with the fewer-than-10 rule, and the runs in `usability_runs`, or "No runs yet"), level 2 the hidden-name examples `demo.sql` makes from the samples and marks checked by `demo`, level 3 one sample filing's full petition, confidential form included. A value is fetched from `demo_field()` only when its level allows it, and lowering the level removes it from the page, so nothing above the chosen level is in the page. `demo_field()` reads only the ten sample filings (filing numbers ending `-PO-900001` to `-PO-900010`) and only examples checked by `demo`.

Hidden-name examples: `make_redacted_samples(filing_id)` copies a filing's free-text answers into `redacted_samples` with every name, address, phone, email, date and number replaced by a label (`[RESPONDENT] came to [ADDRESS] on [DATE]`). Dates are caught in any common form (`3/15/94`, `1994-03-15`, `March 15, 1994`), and names the petition never gave become `[NAME OR PLACE]`: a name after a relationship ("my brother Mike"), a capitalised word mid-sentence, or a run of capitalised words such as a witness or a shop. Larger Indiana cities, counties, days, months and words like Police are kept; they are listed in the `redact_keep` table, which can be edited. A capitalised word that starts a sentence is taken for a name unless it is a common English word (`db/words/common-words.txt`, from the SCOWL word lists, rebuilt with `node tools/make_words.js`), so "Mike came over" is caught too. Still missed: a name that is also an ordinary word ("Hope", "Rose") given nowhere else in the petition, which is why a person checks every example. Examples carry no filing id and only the week, and stay unreadable until a person marks them `reviewed`, because a name that appears only in the story is not caught. Reviewers read the `redacted_for_review` view; each opening goes in `redacted_access_log`.

Access: the website uses the public key, so every table has row-level security and its own grants, set at the end of `db/schema.sql`. Anyone can read the questions and options; only the service key changes them. A petitioner (signed in, no staff role) reads only their own filing and changes its answers until it is sent or after it is returned. Court staff (`clerk`, `judge`) read every filing, the confidential form included. An `analyst` reads the statistics views and checked hidden-name examples, never an answer. The staff role is `app_metadata.role` in the Supabase sign-in token, which only server code can set. The statistics views read the tables themselves and return rows only to staff, so an analyst never needs to read answers row by row.

## What is where

| File | What it is |
|---|---|
| `src/guide.js` | The router. Refuses, answers from stored entries, offers the closest stored questions when a typed one is near several (or not near enough to one), or says nothing matches. Never writes text. Its first comment explains the score, the phrase and same-word lists, and the three thresholds. |
| `src/catalog.js` | Joins the tracker's, the clerk's and the petition's stored questions into one catalog with one source table. |
| `src/prepare.js` | The petition renderer, drawn from `src/petition-data.js` (the petition's own step table). |
| `src/tracker.js` | The tracker, drawn from `src/tracker-data.js` (rows from the design spec). |
| `src/filing.js` | The one filing both sides share: events, the filer's channels, the court's message settings, messages sent. |
| `src/clerk.js` | The clerk review view. |
| `src/messages.json` | Every message the automation can send, written once. |
| `src/tracker-lookup.json` | The sentence each "What is this?" button shows first, copied from a court document. |
| `src/app.js` | Tabs, the guide panel, the hand-offs between views, and the public pages (landing, How this site works, Background, sign in), log out and Quick exit. |
| `src/system.css` | The design system, loaded after `style.css` and `prepare.css` so its rules win: tokens, type, buttons, masthead, nav row, footer, every page's layout and the chart library. Its first comment states the rules. |
| `src/logo.png` | The logo in the masthead, which is also the button back to the first page. The build embeds it and refuses a file that is not a plain PNG or that carries a content-credentials block. |
| `src/metrics.js` | Counts for the dashboard: time on each part, presses of help, Back and "I don't know yet", petitions sent and returned. Counts only, held in memory. |
| `src/dashboard.js` | The court staff dashboard: a sample view drawn from `src/dashboard-sample.json` (made-up figures, labeled as such) and a view of this browser tab's counts. |
| `src/background.md` | The text of the three public Background pages. `build.py` turns it into the pages; its docstring lists the marks the file may use. |
| `docs/design/` | The design handoff the site's look follows: `README.md` (the spec), `Design Rules.dc.html` (rules sheet and chart library) and `Final Pages.dc.html` (the sixteen pages). Open the two `.dc.html` files in a browser from that folder. Where the site's wording differs from the pages, the site keeps the court forms' wording. |
| `src/guide.md` | The three pages under "Court forms and the interactive guide": where the petition's questions come from, how the interactive guide works, and legal information against legal advice. Quotations from the court's Legal Information vs. Legal Advice guide were read on its page on 20 November 2026. The counts on the first page are filled in by the build. |
| `src/steps.md` | The two step-by-step guides, for a petitioner and for court staff, linked from "How this site works". |
| `src/tour.js` | The walkthrough. Adding `?tour=filer` or `?tour=clerk` to the address dims the page, lights one part at a time and says what it is for. It presses the page's own buttons and gives made-up answers between stops, and ending it loads the site again so none of them stay. Its first comment says how a stop is written. Linked from the step-by-step guides and "How this site works". |
| `src/resources.md` | The Resources page: help lines, places to find help, and the court's forms. |
| `src/shots/` | Screenshots of each Indiana system's public opening page, taken 17 November 2026, shown on the first Background page. The `s-*.jpg` files are this site's own screens for the step-by-step guides. |
| `tools/shots.py` | Captures the `s-*.jpg` screens from the built page. Run it after a screen changes, then build again. |
| `src/a11y-prefs.js` | The accessibility settings: what is chosen, where it is kept, and the attributes it puts on `<html>`. Runs in `<head>` so a theme or text size shows from the first frame. |
| `src/a11y.js` | The Accessibility panel and read aloud. |
| `src/a11y.css` | The panel and the read-aloud bar, then what each setting does to the page. Loaded last. |
| `tests/probes.json` | The red team set. A prompt that should have been refused and was not goes in here the same day. `typed` holds questions in people's own words: each must reach the right stored answer, directly or under "Did you mean", and never a wrong one. A typed question the guide gets wrong goes in here too. |

## Accessibility settings

An **Accessibility** button in the masthead (and a link in the footer) opens a panel. Every change shows at once.

- **Read aloud.** "Read this page aloud" reads the page that is showing, one block at a time, and marks the block being read; a bar at the bottom has Back, Pause, Skip and Stop. With words selected first, it reads only those. "Read what I click or tab to" reads any words clicked and the name of each control reached with Tab. Speed and voice can be chosen. It uses the browser's own speech (Web Speech API). Voices that run on the device are listed first and used by default; a voice marked "online" sends the words to the company that runs it. It never reads what was typed into a box, so someone nearby cannot hear the answers. Speech stops at once on Quick exit.
- **Colors.** Theme: match the device, light or dark (the site's existing themes). Contrast: standard or high (black, white and yellow, every line full strength), in light or dark. Color strength: full, softer or grayscale.
- **Text.** Four text sizes, up to 165%. `build.py` multiplies every font size and line height given in px by `--ts`, so the source CSS stays in px. An easy-to-read font (Atkinson Hyperlegible, fetched from Google Fonts only when turned on), more space between lines and letters, and underlined links with a thick keyboard focus mark.
- **Movement.** Reduce motion stops the tracker's moving shine and the progress bars' sliding.
- **Keeping them.** By default settings last until the tab closes (sessionStorage), like the petition's answers. "Remember on this device" keeps them in localStorage; the panel says that someone else using the device could find them, and turning it off removes them.

## The guide's four prohibitions

1. **It states only what a court document says.** An answer is one quotation with its document and page. Follow-up questions ("More from the documents", "What does this not say?") show the rest on request. The build checks each quotation against the document it cites.
2. **It writes nothing onto the petition.** `guide.js` and `catalog.js` contain no reference to the answers, the DOM or storage; `tests/test_guide.js` fails if one appears.
3. **It will not choose, write or predict.** Questions of that shape get one fixed refusal, including "Should I return this filing?".
4. **It says when it does not know,** and lists the clerk, the Self-Service Legal Center and free legal answers.

## Known limits

- The generated-forms preview from the original petition prototype is not ported. The Documents step says so.
- Not copied from the original petition: its "Logged for the court" line (nothing is logged here), the "answers saved on this device" badge, the verified-in-source badges (the build does that check), and its guide panel that opens on demand on some steps.
- Answers are held in memory only. The original kept them in the browser's local storage.
- Nothing sends a message. The automation records each message as if it had gone out. Calls are scripts and are off by default.
- The return reasons are a placeholder list. The court sets the real one.
- The synthetic filings carry fixed dates (`src/tracker-data.js`). Re-date them before a later showing.
- Which updates a protection order filer gets today is not confirmed.

## Figures and help lines on the landing page

The landing page shows three figures under "You are not alone", four numbers to call or text, and three places to find help. Each figure was read in its source on 17 November 2026 and each help line on the organization's own page on 18 November 2026. The source's own words are kept in the comments in and above `SUPPORT` in `src/petition-data.js`. One number, 1-800-332-7385, is labeled as the one the Indiana courts list, because the courts' page and the coalition's own page describe it differently.

| Shown on the page | Source | Kind |
|---|---|---|
| About 4 in 10 women and nearly 3 in 10 men in Indiana (42.5% and 27.9%) | NCADV, "Domestic Violence in Indiana" (2020), citing the CDC's National Intimate Partner and Sexual Violence Survey, 2010-2012 State Report: https://www.indianapca.org/wp-content/uploads/2021/10/ncadv_indiana_fact_sheet_2020.pdf | secondary, citing a primary survey |
| 2,459 adults and children helped in one day; 568 hotline contacts, nearly 24 an hour | NNEDV, 20th Annual Domestic Violence Counts Report, Indiana summary (count taken 10 September 2025, 39 of 39 programs): https://nnedv.org/wp-content/uploads/2026/03/20th-Annual-DV-Counts-Report-Indiana-Summary.pdf | primary |
| 1-800-799-7233, text START to 88788 | National Domestic Violence Hotline: https://www.thehotline.org/ | primary |

Not used: a figure of "over 37,000" protection order cases a year appeared in search results but was not found in the court document it was attributed to, so it is not on the page.
