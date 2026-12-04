# Changelog

## 2026-12-03

### Synthetic data

- **The CSVs in `data/synthetic_filings_daymian_v4/` are the source of truth. Edit them directly.**
  `generator_source.zip`, the Python script (`build.py` and three scenario files) that first wrote them, has been removed from the repo. Rerunning it would rewrite the folder and drop the `route` column added afterwards, which pins scenario 25 (county left blank) to the guided route so its planted gap gets page-by-page rows. The zip is still in git history (commit c0b6542) if anyone needs the original scenario text.
- `tools/make_synthetic_v3.js`, copies (`--count`):
  - names are replaced whole when they carry accents ("María", "Gómez", "Héctor") and when they're typed without them ("Lucia Chavez" under "Lucía Chávez")
  - a name followed by 's is replaced ("Shane's" became "Travis's")
  - places match in any case ("muncie"), written as the county table spells them; a place that is also an ordinary word ("hope") is matched only when capitalised
  - "Mi", "Mis", "Nadie", "Our", "Other", "Coworkers", "Minor", "Apt", "Kroger" and "Petitioner" are no longer taken for names
- The generator writes `data/synthetic_v3/copies.json`: each copy's source filing and the words the copy step can write. It is not a table; the loader ignores it.
- `tools/validate_synthetic.js`:
  - **copies**, an error: every capitalised word in a copy must be one of its own names or a word the generator writes, or a non-name word carried over from its source filing. Garbled names ("Omarán") and names left over from the source fail.
  - **incidents**, a warning: a name or place in an incident that the rest of the filing doesn't have. "Indianapolis Blvd" (a street in East Chicago) is not read as the city.
- `data/synthetic_v3` rebuilt (`--count 60`): both checks report 0 findings, and the 20 original filings are unchanged.

### Petition

- "Not yet met" when an incident has a date or place but no "What happened", quoting PO-0102: "The allegations are vague. They lack a clear and understandable description of the time, place, or acts of the incident."
