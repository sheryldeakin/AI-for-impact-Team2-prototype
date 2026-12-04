# Changelog

## `daymian` branch, not yet on `main` (2–3 December 2026)

Covers `git log main..daymian` (15 commits, counting the commit that adds this changelog) and `git diff main...daymian --stat` (44 files).

### Summary

This branch adds a PostgreSQL database for filings, answers and statistics, which arrives by merging `saumya-branch`. It also adds a set of synthetic filings for testing that database. The set is 50 hand-written filings, including 30 new ones that each leave out one required answer on purpose, plus 60 generated copies: 110 filings in all. Tools build, check and load the set. The petition now flags more missing answers before submission: 26 of the 30 planted gaps, up from 13. The guide gained a help list, a "What the judge looks for" box, a side-by-side comparison of order types, and court-quote boxes on the household-members and acts steps. The aim is test data the database and the petition's checks can be measured against, and a guide that shows more of what the court documents say without giving advice.

### Changes by area

#### Synthetic data

- **The CSVs in `data/synthetic_filings_daymian_v4/` are the source of truth. Edit them directly.** `generator_source.zip`, the Python script that first wrote them, is removed from the repo. Rerunning it would drop the `route` column added since, which pins scenario 25 (county left blank) to the guided route so its gap gets page-by-page rows. The zip is still in git history (commit 739d93c).
- **Two hand-written source sets, 10 filings each.** Added to give the database realistic test filings. Files: `data/synthetic_filings_mahaveer/*.csv`, `data/synthetic_filings_daymian/*.csv` (2441377).
- **30 new hand-written filings.** They cover 25 counties and are in English, Spanish and mixed English–Spanish. Each leaves out one required answer on purpose. `scenarios_key.csv` says which answer, so the petition's checks can be measured against it. Files: `data/synthetic_filings_daymian_v4/` (`filings.csv`, `answer_choices.csv`, `confidential_choices.csv`, `answer_text.csv`, `confidential_text.csv`, `scenarios_key.csv`) (739d93c).
- **`data/synthetic_v3`, the schema-ready set.**
  - What it holds: 110 filings (50 hand-written, 60 generated copies), 31 counties and 4 abandoned sessions. Row counts: 2,358 `answer_choices`, 493 `confidential_choices`, 1,911 `answer_text`, 1,723 `confidential_text` and 3,682 `form_quality`.
  - Statuses and routes: 82 queued, 17 reviewing and 11 returned; 93 guided and 17 PDF uploads.
  - Why: so the statistics views and the clerk queue have enough filings to test against, including the fewer-than-10 rule.
  - History: first built with 80 filings (2441377), rebuilt with 110 (739d93c, c56f3bf).
  - Files: `data/synthetic_v3/*.csv`, and `copies.json` (see Copy generator).
- **Leak test cases kept on purpose.** These are confidential values typed again into public fields: the home address in 164 rows, the respondent's address in 43 and the cell number in 5. They are there to test a future check for this.

#### Copy generator (`tools/make_synthetic_v3.js`)

- **Split name and address answers** (merge into `saumya-branch`). The source CSVs still use whole names (`pname`, `rname`, `hhPeople.name` and others) and whole addresses (`phome`, `raddr`, `pubAddr` and others). The generator now splits them on reading into the petition's newer parts: first, middle and last name; street, unit, city, state (full name) and ZIP; and height in feet and inches. `data/synthetic_v3` was rebuilt with the same flags and still holds 110 filings. The source CSVs are unchanged.
- **The generator.** It turns source folders into the schema-ready set: filing numbers, statuses, routes, page-by-page records, abandoned sessions, and copies varied by county, names, dates, relief and wording (2441377). It is deterministic: the same sources and flags give the same bytes.
- **New source format accepted** (739d93c):
  - `started_at` for `created_at`, and `record_no` for `row_index`.
  - An optional `confidential_choices.csv`, whose rows join `answer_choices`.
  - An optional `route` column; a filled one is kept.
  - Timestamps with no zone, read as UTC.
  - A source id that is already a uuid is kept, so `scenarios_key.csv` still matches.
- **Counties.** Added Cass, Clinton, Dubois, Grant, Hancock, Morgan, Noble and Wayne; their codes go into filing numbers. A filing with no county gets court code `00`, an empty county, and is not copied (739d93c).
- **Names in copies** (c56f3bf):
  - Accented names are replaced whole ("María", "Gómez", "Héctor"), including when typed without accents ("Lucia Chavez" under "Lucía Chávez"). Before this, five names came out garbled, e.g. "Omarán".
  - A name followed by 's is replaced ("Shane's" became "Travis's").
  - A replacement name never repeats a source name, with or without accents.
  - "Mi", "Mis", "Nadie", "Our", "Other", "Coworkers", "Minor", "Apt", "Kroger" and "Petitioner" are no longer treated as names.
- **Places in copies.** They match in any case ("muncie" became "Plainfield") and are written as the county table spells them. "hope", "fishers", "portage" and "franklin" are only matched when capitalised (c56f3bf).
- **`copies.json`.** The generator now writes each copy's source filing and the words the copy step can write, for the validator. It is not a table; the loader ignores it (c56f3bf).

#### Validator (`tools/validate_synthetic.js`) and loader (`tools/load_synthetic.js`)

- **Validator.** It checks each CSV against `db/schema.sql` and `db/codebook.csv`: columns, types, allowed values, keys, codebook, confidential placement, record numbers, branches, and confidential values typed into public fields. The **loader** loads a folder into an in-memory Postgres (PGlite) with the real constraints (2441377).
- **Incidents check (warning).** Flags a name or place in `inc.what` or `inc.place` that the rest of the filing doesn't have and the data ties to another person or county (739d93c). "Indianapolis Blvd", a street in East Chicago, is not read as the city (c56f3bf). It found 7 rows before the generator fixes (5 real, 2 the street) and finds 0 now.
- **Copies check (error).** Every capitalised word in a copy must be one of its own names, a word the generator writes, or a non-name word carried over from its source (c56f3bf). On the copies from before the fixes it finds 20 problems: 14 names left over from the source and 6 garbled. On the current copies it finds 0.
- **Other validator changes.** `--all` lists every example instead of three, and an empty folder now fails instead of passing (739d93c).

#### Petition checks (`src/petition-data.js` `reqs()`, `tests/test_petition.js`)

- **Household names and relief.** Names given without the "The same, for my household members" relief, or that relief chosen with no names, is flagged. The old "more than nine people" check is removed: the list now stops at nine (a5551de).
- **Eight unanswered questions, flagged as "Not yet met"** (23f34c1):
  - why you are filing in this county
  - the kind of order
  - your home address
  - the notification method, when you asked to be notified
  - the relationship
  - the acts
  - how you know what the petition says
  - the confirmation before signing

  Each cites a court quotation already in the page's table. With no relationship chosen at all, the message is "No answer is chosen" instead of the domestic-violence one.
- **Incident with no description.** An incident with a date or place but no "What happened" is flagged, quoting PO-0102's "The allegations are vague…" (0d93d1f).
- **Result.** 26 of the 30 planted gaps in `scenarios_key.csv` are flagged, up from 13. The four not flagged are date of birth (3) and sex (1), which are deliberately not checked yet.
- **Tests and build.** The baseline petition in the tests now answers every checked question, and each check is tested both ways. `indiana-filing.html` is rebuilt with each of these changes.

#### Guide/docs

- **Help list, "What the judge looks for" and order comparison** (a33c493):
  - The help list (ICADV hotline, Indiana Legal Services, Getting Legal Help, Indiana Free Legal Answers, plus a link to the courts' Legal Information vs. Legal Advice guide) now appears under refusals and unanswered questions on the petitioner's pages.
  - "What the judge looks for" sits beside the "What happened" box.
  - The four kinds of order are compared side by side on the order-type question.
  - Sources were checked on 2–3 December.
  - Files: `src/petition-data.js` (`HELP`, `LOOKFOR`, `COMPARE`), `src/app.js`, `src/prepare.js`, `src/system.css`, `tests/test_petition.js`.
- **Household members** (a5551de). The step uses the court's term "family or household members". It says names go on both forms. At nine people the list stops and quotes the IDACS/NCIC limit and the second-petition rule, plus the judge-decides quotation. Files: `src/petition-data.js`, `src/prepare.js`, `db/catalog.sql`, `db/codebook.csv` (question wording only).
- **Acts step** (ccc12f3). All nine options get an Explain button and court-quote "What this choice means" boxes. The impermissible-contact list appears under stalking and harassment. Files: `src/petition-data.js`, `src/prepare.js`, `src/system.css`, `tests/test_petition.js`.
- **`docs/guide-coverage-review.md`.** Reviews whether the guide goes up to the legal-information line (a33c493). It was later updated with the 164-row leak count and the new petition checks (739d93c, 23f34c1, 0d93d1f).
- **`README.md`.** A Database section: load order, regenerating the catalog, and the database tests (from `saumya-branch`).

#### Database, merged from `saumya-branch` (48627bc)

- **Schema and catalog.** `db/schema.sql` defines filings, answers, form quality, abandoned sessions, statistics views with the fewer-than-10 rule, hidden-name examples, and row-level security. `db/storage.sql` defines a private PDF bucket. `tools/make_db.js` generates `db/catalog.sql`, `db/codebook.csv` and `db/option-ids.json`.
- **Tests.** `tests/test_db.js` loads the schema into PGlite and checks it. Commits: a53851b, 7a3d54b, 47e6787, cde0cf6, all by Saumya.

#### Repo config

- **`.gitattributes`: `db/* text eol=lf`.** With `core.autocrlf`, the db files were checked out with CRLF, and `make_db.js --check` failed on a catalog that matched (f2b40b8).
- **`package.json` / `package-lock.json`.** PGlite 0.2.17 as a dev dependency, for `test_db.js` and the loader (from `saumya-branch`).
- **`tests/run_all.py`.** Two steps added, `make_db.js --check` and `test_db.js` (from `saumya-branch`).
- **`CHANGELOG.md`.** Added (c56f3bf), expanded here.
- **Merged `main` (ea9ac22).** Brings in main's clerk queue, access rules, `confidential_choices` table, sample filings and redaction word list. Conflicts kept both sides: `.gitattributes` has main's comment plus `db/* text eol=lf` and `db/** text eol=lf`; `src/system.css` has daymian's guide styles, then main's queue styles; `indiana-filing.html` is rebuilt from the merged sources.
- **Synthetic tools follow the merged schema.** Main's trigger refuses confidential choices in `answer_choices`, and its schema needs Supabase's `auth` and `storage` schemas. So the generator writes the 493 confidential choices (sex, notification) to `confidential_choices.csv`, with the same rows as before, only moved. The loader creates the same Supabase stand-in as `tests/test_db.js`, loads `confidential_choices`, `words.sql` and `storage.sql`, and reads the statistics as an analyst. The validator treats `confidential_choices` as a table, and a confidential choice in `answer_choices` is now an error. Files: `tools/make_synthetic_v3.js`, `tools/load_synthetic.js`, `tools/validate_synthetic.js`, `data/synthetic_v3/answer_choices.csv`, `data/synthetic_v3/confidential_choices.csv`.

### Not changed

- **The database schema.** `db/schema.sql` and `db/storage.sql` are new compared with `main`, but only Saumya's four commits touch them, merged from `saumya-branch`. No other commit on this branch changes them.
- **The 20 original filings (Mahaveer and Daymian sets).** Their source CSVs haven't changed since they were added (2441377). In `data/synthetic_v3`, all their rows in all five tables are byte-identical to 739d93c, when the 30 new filings went in. Compared with their first build (2441377), their answers are identical. Their filing numbers shifted because 30 more filings were numbered in among them, and 5 page records changed `failed_check` (acts, home address, confirmation) because of the new petition checks.
- **Other people's branches and `main`.** Not modified.
- **Pushing.** Everything on this branch is on `origin/daymian`. None of it is merged into `main` yet.

### How to verify

Run from the repo root. Run `npm install` once first, for PGlite and the Supabase library (the build needs it).

| Check | Command | Expected |
|---|---|---|
| Validator | `node tools/validate_synthetic.js data/synthetic_v3 --all` | `no errors, 7 kind(s) of warning`; no `[copies]` or `[incidents]` lines; exit 0 |
| Generator, run 1 | `node tools/make_synthetic_v3.js --count 60` then `git status --short data/synthetic_v3` | `Filings: 110 (50 from the sources, 60 copies), 31 counties`; no files listed as changed |
| Generator, run 2 | `node tools/make_synthetic_v3.js --count 60 --out ../v3-again` then `diff -r data/synthetic_v3 ../v3-again` | no output (identical files) |
| Loader | `node tools/load_synthetic.js` | seven `ok` lines, starting `filings: 110 rows` and including `confidential_choices: 493 rows`; exit 0 |
| Catalog | `node tools/make_db.js --check` | `ok   db/catalog.sql, db/codebook.csv and db/option-ids.json match src/petition-data.js` |
| Main's checks | `node tools/make_words.js --check` and `node tools/make_samples.js --check` | `ok   db/words.sql matches …` and `ok   db/samples.sql matches …` |
| Node tests | `node tests/test_petition.js` | `ok    0 failing check(s), 673 passing` |
| | `node tests/test_logic.js` | `ok    0 failing check(s), 159 passing` |
| | `node tests/test_guide.js` | `0 failing check(s); 122 stored questions, 156 sources` |
| | `node tests/test_messages.js` | `0 fault(s) in 5 messages` |
| | `node tests/test_metrics.js` | `metrics: all assertions passed` |
| | `node tests/test_db.js` | `all database checks pass` |
| Build | `python -I build.py` | `petition quotations: … 0 not found`; writes `indiana-filing.html` |
| Browser tests | `python -I tests/<name>.py` for `smoke_page`, `flow_page`, `prepare_page`, `terms_page`, `a11y_page`, `qa_page` | each ends `0 fault(s)`; uses Chrome at `C:/Program Files/Google/Chrome/Application/chrome.exe` |
| | `python -I tests/tour_page.py` | ends `0 failing` |

`tests/run_all.py` runs all of these, but it calls `node` by name, so Node must be on PATH.

### Open items

| Owner | Item |
|---|---|
| Saumya | Done on `main` (06ec9d3), merged here: the `confidential_choices` table and access rules. The synthetic data now uses the table. |
| Vaishavi | A clerk-side check for confidential values typed into public fields (the 164 + 43 + 5 leak rows), and the threshold for hiding statistics. |
| Monal | Report the median completion time, not the mean: scenario 9 was open for about 2¼ days (10 Nov 09:00 to 12 Nov 15:30), which pulls the guided-route average to 154.8 min against a median of 51. |
| Team | Whether date of birth (`pdob`) and sex (`psex`) are required, pending the meeting with court staff. Until then the petition doesn't flag them, and 4 planted gaps stay unflagged. |
| Generator | Four-part Hispanic names are split wrong in copies: a middle surname is treated as a first name ("Rebecca Priya Monique Quintero"). It is consistent within each copy, so no check catches it. |
| Setup | Playwright 1.65.3 is installed into the main Python (`pip install --no-user playwright`), because the tests run Python with `-I`, which ignores per-user packages. |
