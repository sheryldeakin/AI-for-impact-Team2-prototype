# Design spec: a filing tracker for the court, with a clerk review stage that measures the intake

**Status:** draft for the team, 2026-11-06. Hand written, not generated.
**Scope:** a protection order petition filed in Indiana through the statewide e-filing portal. This is the court-facing prototype for Friday 6 November. It sits beside the guided petition and assistant in `product-and-design-spec.md` and does not replace them.

The tracker follows a filing from submission to an order, the way a pizza order tracker follows an order from the oven to the door. It does three jobs. It tells the filer where the filing is and what happens next. It gives court staff one place to review a filing, flag what is missing and send the notice, so staff stop typing the same email. And because every clerk action is recorded with a reason, it produces the data that shows whether the guided intake is preventing the errors that make a clerk write back.

## What we know and what we are assuming

| Statement | Status | Source |
|---|---|---|
| The e-filing system shows a filing as "Pending" until the clerk accepts or rejects it, and "Pending" covers submitted, under review and receipted. | Documented | E-filing user guide, "Knowing the status of your filing" |
| The system sends six emails: Notice of Electronic Filing, Notification of Service, Courtesy Copy of Service, Filing Accepted, Submission Failed, Filing Returned. | Documented | E-filing user guide, "Knowing what emails to expect" |
| Orders do not go through the e-filing system. They come from the county's case management system and are emailed only where the county uses e-notices, and which orders are emailed varies by county. | Documented | E-filing user guide, same section [S29] |
| "Accepted" can still be followed by a judge's denial. | Stated by the client | 9 October interview, transcript line 205 |
| The statewide case management system is Odyssey, managed by Janelle's office, and much of a case lives in PDFs that nobody has extracted data from. | Stated by the client | 9 October interview, transcript lines 299 to 301 |
| Some counties use more than one case management system. | Documented | E-filing user guide, "Selecting a Case Management System". This sits against the statement above and is a question for Bob. |
| In Odyssey counties the clerk moves an accepted e-filing into the judge's queue, and a granted ex parte order is emailed to the petitioner through automated Odyssey within 24 hours. | Documented as the deskbook's description of the process, partly as recommendation. Not confirmed by the client. | Deskbook, "E-filing Considerations for Odyssey Counties" |
| A clerk may reject on three grounds only, and returns other non-conforming filings for correction within three business days. | Documented | Trial Rule 88, effective 1 January 2021 (`files/rules-trial-88.txt`) |
| No systematic data exists on how often filings are corrected or rejected. | Recorded by a teammate, not checked in the transcript | `2026-10-09-client-interview-teammate-notes-and-cleaned-transcript.md` |
| Fewer calls to the court would result. | Not established. The team's notes record Rob agreeing it would reduce calls such as "when is my appointment". We hold no call counts from any court. | Team notes, 2026-11-06 |
| Typical times between stages. | Unknown. We have none. | |

Because the last row is unknown, **the prototype shows no estimated times**. The pizza tracker's "ready in about 20 minutes" needs a measured history, and we have none. The only times it prints are ones a statute sets, such as a hearing "no later than thirty (30) days after the Petition is filed" (deskbook, IC 34-26-5-9(b)). The tracker collects the timings itself from its first real filings and shows an estimate only when a court chooses to turn it on.

## Part 1: the stages the filer sees

The filer sees nine stages. Under each stage sit smaller updates, so a filer sees movement without waiting for the whole stage to change. Each stage carries plain words, the time a rule or the deskbook sets (when one exists), and the document that says so. The first five stages are what the e-filing system already reports. The last four come from the county's case management system, which is where the gap is today.

| Stage the filer sees | Plain words | Time a rule or the deskbook sets | Where the fact comes from |
|---|---|---|---|
| 1. Sent | Your petition reached the court's system. | None set. | E-filing: Notice of Electronic Filing [S04] |
| 2. Waiting for the clerk | The clerk has not opened it yet. You can still cancel it, and you would lose your filing date. | None set. You can cancel only until the clerk opens it. | E-filing guide, "Cancelling a filing" [S01, S03] |
| 3. Clerk is reviewing | A clerk is checking it. | None set in the sources we hold. The deskbook recommends that clerks check e-filings frequently and gives no time. | E-filing: Pending, under review. Deskbook, "E-filing Considerations for Odyssey Counties" [S01, S14, S15] |
| 4. Needs something from you | The clerk sent it back and says why. You have until the date on the notice to fix it, and a filing fixed in time counts as filed on the original date. | **Three business days** from the return, as the notice of return sets out. | E-filing: Filing Returned or Submission Failed. Rule 88(A)(2) and (B)(2) [S06, S09, S10, S11, S13, S31] |
| 5. Filed and sent to a judge | The clerk has filed it. A judge has not decided yet. This is not an answer. | None set for the clerk's move to the judge. | E-filing: Filing Accepted. Wording from the 9 October interview [S07, S14] |
| 6. Judge asks for a correction | A judge found a problem and ordered it fixed. | **Three business days** from the court's order. | Case management system (needs Odyssey). Rule 88(B)(1) [S12, S13] |
| 7. Judge's decision | The court has granted, denied or set a hearing. | A hearing **no later than 30 days after filing**, and only when the petition alleges repeated harassment and nothing else and the court finds it sufficient (IC 34-26-5-9(b)). No deadline for the decision itself appears in the passages we read. | Case management system (needs Odyssey). Deskbook, ex parte proceedings [S18, S19] |
| 8. Order goes out | The order is sent to you, recorded in the state registry, and given to the other person by law enforcement. Until it is given to them, the order has no effect. | A granted ex parte order is sent to the petitioner through automated Odyssey "within the next twenty-four (24) hours". The deskbook describes this as the process, not a deadline set by a rule. The registry records an order "as soon as the order is issued". | Case management system and the registry (needs Odyssey). Deskbook, delivery of protection orders to the sheriff. Quotation on service in the step map, stage 9 [S22, S23, S24, S25, S26] |
| 9. Order in force | The order runs for two years from the date it was issued unless the court sets another date. | **Two years** from the date of issuance, or another date the court orders. Indefinite in the lifetime-registrant case the deskbook describes. | Deskbook, duration of an order for protection [S27] |

A filing that shows "Receipted" gets the instruction the guide gives: contact the court or the clerk.

The word "accepted" is never shown alone. The 3 November class pointed out that a litigant reads it as success, and the client said it can still end in a denial. The stage name is "Filed and sent to a judge".

### The smaller updates inside each stage

Each update has a date and time taken from the event, never from the tracker's clock. "Level" is how the update gets onto the tracker, from Part 5: **A** is a court staff member clicking it, **B** is the e-filing system's own events, **C** is Odyssey.

| Stage | Smaller update the filer sees | Where the event comes from | Level | Source |
|---|---|---|---|---|
| 1. Sent | Received by the e-filing system | Notice of Electronic Filing email | B | [S04] |
| 1. Sent | Could not be sent, with the reason | Submission Failed email | B | [S05] |
| 2. Waiting | In the clerk's line. You can still cancel it. | Pending, not yet reviewed | B | [S01, S03] |
| 3. Clerk reviewing | Opened by the clerk | Pending, under review | B | [S01] |
| 3. Clerk reviewing | Recorded by the court. If it stays here, contact the clerk. | Receipted. The guide tells filers to contact the court if a filing stays receipted | B | [S02] |
| 3. Clerk reviewing | Contact details being entered into the case system | The clerk's office enters the parties' contact details into Odyssey. Deskbook | C | [S16] |
| 4. Needs something | Sent back, with the reason | Filing Returned email. Rule 88(A) | B | [S06, S09, S10, S11, S31] |
| 4. Needs something | Fix by [date in the notice] | The notice of return | B | [S06, S10] |
| 4. Needs something | Fixed and sent again | The new submission, linked to the first | A or B | [S10, S13] |
| 4. Needs something | What happens when the fix date passes | Not stated in Rule 88. Question for Bob. Shown only if the court adds it. | A | no published source |
| 5. Filed | Filed, with a stamped copy | Filing Accepted email. The guide says the link points first to an unstamped copy and later to a stamped one | B | [S07, S08] |
| 5. Filed | In the judge's line | The clerk moves an accepted e-filing into the assigned judge's queue. Deskbook | C | [S14] |
| 5. Filed | The judge's staff are checking the contact details | Deskbook | C | [S17] |
| 6. Correction | Judge ordered a fix | Order under Rule 88(B)(1) | C | [S12] |
| 6. Correction | Fix by [date in the order] | The order | C | [S12] |
| 6. Correction | Fixed. Counted as filed on the original date. | Rule 88(B)(2) | C | [S13] |
| 7. Decision | Judge has decided | Case management system | C | no published source |
| 7. Decision | Order granted | Case management system | C | [S18] |
| 7. Decision | Hearing set, with the date | Notice to Appear (Form PO-0106). Deskbook | C | [S19, S20] |
| 7. Decision | Petition denied | Case management system | C | [S21] |
| 8. Order goes out | Order sent to you | Automated Odyssey email, or staff sending it by hand. Deskbook | C | [S22] |
| 8. Order goes out | Recorded in the state registry, law enforcement notified | Protection order registry. Deskbook | C | [S23] |
| 8. Order goes out | Waiting for law enforcement to give it to the other person | The order in the clerk's queue for the sheriff. Deskbook | C | [S24] |
| 8. Order goes out | Given to the other person | Service return | C | [S25, S26] |
| 9. In force | In force | The order's date of issuance | C | [S27] |
| 9. In force | Hearing on [date] | Notice to Appear | C | [S20] |
| 9. In force | Ends on [date] | The order's end date | C | [S27] |

**How the updates behave.** An update changes what the filer sees but does not send a message unless the court has turned that message on (Part 3). The tracker never invents an update. If a court cannot supply a Level C event, that row is hidden and the stage shows as it would at Level A. An update with no source in this table cannot be added: the build refuses it (Part 7).

### The "What is this?" button

Every stage name, every smaller update, every time in the "time a rule sets" column and every message has a "What is this?" button. It opens the side panel the assistant uses. The panel shows five things, in this order, and nothing else:

1. **The plain words**, as written in the table above.
2. **The document**, with its name, a link to the public copy, and where in it: the section and the page number printed on the page (not the PDF viewer's page count).
3. **What it says**: the exact words, in quotation marks, with nothing added.
4. **What it does not say**: one line, for example that a deskbook sentence describes the process and is not a deadline.
5. **Other rows that rest on the same source.**

A row with no published source shows "No published document we hold explains this" and the reason (two rows today: what happens when a fix date passes, and the label "Judge has decided").

**The panel is a lookup, not an answer.** Its text is read from `tracker_sources.json`, one entry per cited statement, and no model writes it. The assistant's free-text answers keep the span check from `product-and-design-spec.md`; the panel never passes through the assistant, so it cannot drift. A filer who types "where does this come from" gets the same panel opened.

**The register is checked against the court's documents.** `python tracker_sources.py check` fails when a quotation is not found, word for word, in the saved text of the document it cites. It also fails when a source id on a spec row differs from the register, when a stage or update has no source and is not listed as having none, and when an id appears in the spec but not in the register, or the reverse. The readable copy is `tracker-source-register.md`, generated by `python tracker_sources.py build`. Today the register has 31 entries and 36 quotations.

**Limits.**
- The check compares against the copies we saved on 4 to 16 October 2026. The e-filing guide says it was last updated 1 September 2026. A court document that changes after our copy is not caught until we capture it again, so the register needs a refresh date and a recapture before any pilot.
- The link for Rule 88 goes to the court's index page of trial rules, not to the rule itself, because that is the address we recorded for it.
- A page number is the one printed in the document. The links open the whole document.
- The panel quotes the court's words, including "cure" in Rule 88. Next to it, the plain words say "fix".

## Part 2: what court staff do on the tracker

**The clerk review stage is a page, not an email.** A clerk opens the filing, checks it, and does one of three things: passes it on, returns it with a reason from a list, or sends a message to the filer. Returning and messaging write an event on the tracker, so the filer sees it without anyone typing an email.

**The actions and reasons come from Trial Rule 88, which we have read in full (`files/rules-trial-88.txt`).** It sets two different actions, and the page keeps them apart:

- **Reject**, only when the filer did not pay the fee, chose the wrong case management system, or asked for the rejection (Rule 88(A)(1)) [S09]. For a protection order the deskbook names only the other two grounds and says a clerk should not reject a petition for a missing respondent address [S31]. IC 34-26-5-16 is the statute our documents give for removing the fee ground, and it was not reread.
- **Return for correction**, when a filing cannot be processed electronically (Rule 88(A)(2)), and in "all other cases" where it "does not conform to the IEFS or other applicable rules", in which the clerk processes it and then returns it through the e-filing system (Rule 88(A)(3)). The filer has three business days from the return to fix the defect, as the notice of return sets out, and a document fixed in time is deemed filed on the original date (Rule 88(A)(2) and (B)(2)). A court that finds a document non-conforming issues an order allowing the same three business days (Rule 88(B)(1)).

The 3 November class heard that a clerk may not return a filing for a wrong citation or the wrong statute because that judgment belongs to the judge. Rule 88(A)(3) does not say which gaps count as "does not conform", so where the line falls between a defect the clerk returns for correction and a gap the judge decides is a question for Bob, not something the prototype assumes. The prototype ships the reasons the rule names and a short list of formatting reasons the court fills in, and no reason about the content of the allegations.

**A gap the court has not said the clerk may return goes to the judge as a note.** The page has a second control, "note for the judge", that attaches an observation (for example, "describes one incident") to the filing for the reviewing judge. It is switched off until the court says whether it wants it.

**The tracker shows the rule's clock and does not compute its own.** When a filing is returned, "Needs something from you" shows the fix-by date exactly as the notice of return states it, plus the sentence that a filing corrected in time counts as filed on the original date. The tracker reads the date from the notice and does not count business days itself.

**The court decides what to automate.** Each stage and each message is a setting the court turns on or off. Where the court has not adopted a stage, the tracker does not show it. This follows the team's note that it is up to the court to add stages, with us showing what the usual process and timeline are.

## Part 3: channels, and what each message may say

The filer chooses how to be told, because some people will not use a tracker page: email, text message, a phone call, or the tracker. Each channel is opt-in, and the filer can pick more than one.

**Safety comes before convenience.** A protection order petitioner may share a phone or an email account with the person she is filing against. So, as a design requirement the team set and the court should confirm:

1. **Messages never name the case type, the other person or the word "protection".** They say "an update on your court filing" and a link.
2. **Text messages carry no status.** A text says there is an update and where to see it. The status stays on the tracker.
3. **No message contains anything from the petition**, and the address in the confidential form (PO-0104) never enters the tracker at all.
4. **The tracker page needs a sign-in that is not the phone number alone.** The method is for the court's security team to set.
5. **Automated calls are a script in this prototype**, not a working feature. The court and its legal counsel decide whether to call filers.

Whether the court may send automated texts and calls to filers, and who obtains consent, is a legal question the prototype does not answer. It goes to Bob.

**Support referrals.** When a filer has waited more than the court-set period, or asks, the tracker offers the referral the statute already gives: the clerk "shall provide" a "referral to victim services" (IC 34-26-5-3) [S28]. The list shown is the one the court publishes. We hold the Indiana Coalition Against Domestic Violence pages in `files/2026-10-16-icadv-*` as candidates, and the court chooses which to use.

## Part 4: the assistant on the tracker

The same assistant as in `product-and-design-spec.md`, with the same four prohibitions: it answers only from published Indiana documents, quotes them, never writes text for the filer, and never tells her what to choose. On the tracker its questions are the common ones about timing and stages, such as what "Pending" means, what "Receipted" means and what to do about it, and what happens after a filing is sent to a judge. Every answer is a quotation from the e-filing guide, the deskbook or the statute, with its source, or a statement that no published document answers it. It does not predict whether a judge will grant an order.

## Part 5: connecting to Odyssey

We do not know what Odyssey lets an outside tool read, and we should not build as though we do. The prototype is built to work at three levels, and the same screens run at each.

| Level | What feeds the tracker | What it needs | What we know |
|---|---|---|---|
| A. Court staff enter it | A clerk or deputy clicks the stage on the tracker page. | Nothing from Odyssey. | Works in any county, and works Friday. |
| B. The e-filing system's events | The six emails above, or the e-filing provider's own status feed. | The provider's agreement. | The emails exist and are documented. A feed, if any, is unknown. |
| C. Odyssey events | The Level C updates in the table in Part 1: in the judge's line, judge's decision, hearing set, order sent, order registered, order given to the other person. | Janelle's office to say what can be read, and the privacy review. | The deskbook describes these events (below). Whether an outside tool can be told about them is unknown. |

The code reads stages through one adapter. Level A is the first adapter, Levels B and C are written when an agreement exists, and no screen changes. The tracker holds stage events and reason codes, never the petition, so a connection to Odyssey carries the least data it can.

**What the deskbook says Odyssey does** (the section headed "E-filing Considerations for Odyssey Counties"). This is the deskbook's description of the process, and parts of it are recommendations ("It is recommended that..."), so it needs the client to confirm what happens in practice.

- The clerk's office checks and accepts the e-filed petition and moves it into the assigned judge's queue. A clerk "may also telephone the assigned Judge's Office" to say a protection order case is waiting.
- The judge's staff check that the parties' contact details have been entered into Odyssey.
- If the judge grants an ex parte petition, the order "will be sent to the Petitioner through automated Odyssey within the next twenty-four (24) hours", and staff can email it by hand sooner. When a hearing is set, the same process sends the Notice to Appear (Form PO-0106).
- The order then goes into the clerk's queue so the sheriff can serve it, and the protection order registry notifies the designated law enforcement agencies automatically, "as soon as the order is issued".
- The section title says "Odyssey counties", which implies that some counties are not on Odyssey. The e-filing guide lists counties that use more than one system [S30]. Bob described one statewide Odyssey system.

Two consequences for the design. **Odyssey already emails the granted order to the petitioner**, so the tracker should point to that email and not send a second copy of the order. And the stretch with no notice today is the one between "accepted" and the order: the move into the judge's queue, the judge's staff checking details, and the wait for service. Those are the Level C updates worth asking for first.

If the answer to "can we read Odyssey" is no, the tracker still works at Level A, and Level B closes most of the gap before the judge's decision. What it cannot show without Level C is the part the 3 November class found most confusing, which is what happens after "accepted".

## Part 6: using the clerk review stage to measure the intake

The 9 October interview recorded that no systematic data exists on how often filings are corrected or rejected. The clerk review page produces it, one event at a time.

**What each clerk action records:** the filing's number, the date and time, the action (passed on, returned, messaged, note for the judge), and the reason from the list. Nothing from the petition.

**What it can answer:**

1. **How often a clerk has to write back, and for which reason.** Returns per 100 filings by reason. This is the baseline the court does not have.
2. **Whether the guided intake prevents those errors.** Each submission carries a mark for whether it came through the guided flow or the plain portal. Compare the return rate and the reasons between the two.
3. **How long a filing waits for its first clerk action**, with and without the guided flow.
4. **How many times the same filing is returned**, which is the cost the clerk pays and the filer feels.
5. **Whether a returned filing is corrected within the three business days.** A filing not fixed in time is a filer who needed help the notice did not give her. Compare the share fixed in time between the two routes.

**What it cannot show.** It will not show whether a petition was sufficient for a judge, because a clerk does not judge that. The "note for the judge" events give a rougher second measure of that, and the judge's decisions are a Level C event. And the guided flow's filers may differ from the portal's, so a plain comparison can mislead. Alternating which filers are offered the guided flow, by date or by a coin flip the court agrees to, is the fix, and it needs the court's approval. We report the two groups' size alongside any difference, and we do not report a difference from a handful of filings.

**Before the real court has data.** The prototype runs on synthetic filings with known faults, which is the test material the instructors asked for on 30 October. Each synthetic filing carries the reason a clerk should return it, so the tracker's counts can be checked against the answer we planted.

## Part 7: what the Friday prototype contains

Seven screens, on synthetic data, at Level A:

1. The filer's tracker, showing the nine stages with the smaller updates under each, the time a rule sets where there is one, no estimated times, and a "What is this?" button on every row.
2. The filer's channel choices, with the neutral message previews.
3. The clerk review page with the three actions and the list of permitted reasons.
4. The "note for the judge" control, switched off, with the reason it is off.
5. A court settings page that turns stages and messages on and off.
6. A measurement page showing returns by reason and by intake route, from the synthetic filings.
7. The source panel, opened by any "What is this?" button, built from the register.

**Checks that go red when the design is broken** (each is written before the screen it guards):

- A message template containing the case type, the other person, "protection" or any petition field fails the build. Tested on the verbatim words we are keeping out.
- A return reason outside the permitted list cannot be created. Tested by trying to create one.
- A stage text that is not a quotation of, or a plain restatement tied to, a cited source fails the source check.
- The fix-by date shown to a filer equals the date in the notice of return. The tracker never computes business days, and a test feeds it a notice whose date it would have computed differently.
- A time estimate appears only when the court has set it and the history behind it has a recorded count.
- A smaller update with no source and no level in the Part 1 table cannot be created. Tested by trying to add one.
- `python tracker_sources.py check` runs in the build. Tested by changing one word of a quotation and by dropping one id from a spec row, and both turn it red.
- The source panel renders only fields from the register. A test adds a sentence to the panel that is not in the register and expects the build to fail.
- Each time in the "time a rule sets" column sits on a stage row with a verified source id, so a time cannot appear without its source. Tested by removing the id from a row.
- The synthetic filings' planted reasons match the counts on the measurement page.

## Questions for Bob

These go in the letter alongside the questions already ranked in `client-questions.md`.

1. What can an outside tool read from Odyssey, and who decides? Is it one statewide system, or do counties with more than one system (Allen, Lake and Porter are listed in the guide) change that?
2. Does the court control the wording of "accepted", or does the e-filing provider?
3. Under Trial Rule 88(A)(3), which gaps in a protection order petition do clerks treat as non-conforming and return for correction, and which pass to the judge? Can court staff contact a filer about the second kind?
4. Do you hold counts of calls to clerks about the status of a filing, or of returned filings by reason? A single county's figures would give us the baseline.
5. May the court send automated texts and calls to filers, and who holds the consent?
6. Which counties send e-notices for orders, and which orders?
7. What happens when the fix date on a returned filing passes? Rule 88 does not say.
8. Which of these Odyssey events exist as recorded data we could be told about: moved to the judge's queue, order sent, order placed in the clerk's queue for service, served? And which counties are not on Odyssey?

## Sources

| Document | Used for |
|---|---|
| `files/2026-10-05-indiana-efiling-user-guide.txt` | Statuses, emails, order notices, case management systems |
| `files/2026-10-04-indiana-protection-order-deskbook.txt` | 30 day hearing for harassment alone, two year duration, the clerk's and judge's queues, the 24 hour order email, the registry, service |
| `files/2026-10-09-client-interview-transcript.md` | "Accepted" and denial, Odyssey, PDFs as documents |
| `sessions/2026-11-03-tue.md` | The clerk's grounds, the reading of "accepted", the court-facing ideas |
| `sessions/2026-10-16-fri.md` | The instruction to build the data that measures impact |
| `product-and-design-spec.md` | The assistant, its four prohibitions and their checks |
| `files/rules-trial-88.txt` | Reject against return for correction, the three business days to fix a returned filing, the original filing date |

The e-filing guide is dated 1 September 2026 on its page footer. IC 34-26-5-16 is cited as our documents record it and was not reread for this draft.
