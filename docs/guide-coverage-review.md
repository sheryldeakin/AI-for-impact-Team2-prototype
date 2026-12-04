# Does the guide go right up to the legal-information line?

Review of the prototype against the class feedback that "the guide should do more for the user." Our answer has been that we go right up to the line between legal information and legal advice. This checks whether the code actually does. It covers the petition flow in `src/petition-data.js` and `src/prepare.js`, the guide in `src/guide.js` and `src/app.js`, the tracker in `src/tracker-data.js`, and the help pages.

Reviewed 2 December 2026. Line numbers refer to the working tree on that date. Counts of help coverage were taken by loading `petition-data.js` in Node, not by reading the code by eye.

## Summary

| # | Item | Verdict |
|---|---|---|
| 1 | Explains every question and option in plain language | PARTLY |
| 2 | Shows the court's definition of each order type side by side | PARTLY |
| 3 | Explains generically what courts look for in "What happened" | PARTLY |
| 4 | Checks for missing required items before submitting | DOES IT |
| 5 | Explains what happens after submitting, with deadlines | DOES IT |
| 6 | Hands off to free legal help or an advocate when a question crosses the line | PARTLY |
| 7 | Never crosses the line | DOES IT, with 3 borderline spots |

The guide refuses in the right places. Where it falls short is what happens around a refusal. It says "I can't" and then gives the person nothing to do next. It also treats some plain legal information as off-limits, such as the order types side by side and what makes a description specific, so it stops short of the line.

---

## 1. Explains every question and option in plain language: PARTLY

**What it does**
- 46 of the 50 question pages have a short plain-language help line written by us. For example, the respondent's address page says "Used to serve them with the order." ([petition-data.js:252](../src/petition-data.js#L252)).
- Every section has a panel of stock questions answered with court quotations ([petition-data.js:179-195](../src/petition-data.js#L179-L195)). Words the court defines get a "?" chip ([prepare.js:257-259](../src/prepare.js#L257-L259)).
- Some options carry an inline note or a "What this choice means" quote ([prepare.js:88-90](../src/prepare.js#L88-L90)). An example is the harassment note on a hearing within 30 days ([petition-data.js:225](../src/petition-data.js#L225)).

**What's missing**
- Four pages have no help line: `school`, `stayPlace`, `evictAddr` and `understand`.
- Only 19 of 88 options have an "Explain" button, a note or a "What this choice means" quote. The "Explain" list is hand-written ([prepare.js:23-30](../src/prepare.js#L23-L30)). Many uncovered options are yes/no or sex, which need nothing. The substantive gaps are:
  - **Order type:** "A sex offense" has no "Explain" ([prepare.js:24](../src/prepare.js#L24)).
  - **Acts:** 6 of the 9 have nothing (attempted, threatened, caused, sexual, sex, animal).
  - **Relief:** 20 of the 24 have nothing. The tier button "When can these be granted?" ([prepare.js:166](../src/prepare.js#L166)) explains timing only, not what each order does.
  - **Relationship:** 6 of the 11 have nothing (lived, sexual, adopted, blood, marriage, guardian).
- 29 pages have no "Why does the form ask this?" quote.
- By our own policy, legal terms are never put into plain words. The site shows the court's sentence and splits it into its parts ([guide.md:72-84](../src/guide.md#L72-L84)). That is defensible, but it means "plain language" covers our help lines and option labels, not the legal definitions.

## 2. Shows the court's definition of each order type side by side: PARTLY

**What it does**
- The order-type question tells people to read the definitions before choosing: "Tap a definition in the guide before you choose." ([petition-data.js:222](../src/petition-data.js#L222)).
- Domestic violence, stalking and harassment each have an "Explain" button that opens the court's definition in the guide ([prepare.js:24](../src/prepare.js#L24), [petition-data.js:182](../src/petition-data.js#L182)).
- The domestic-violence option notes the family-or-household requirement ([petition-data.js:224](../src/petition-data.js#L224)). The harassment option shows inline that it needs a hearing first ([petition-data.js:225](../src/petition-data.js#L225)).

**What's missing**
- **Nothing is side by side.** Each definition opens on its own in the guide panel, one at a time. A person comparing stalking with harassment has to tap back and forth.
- **The sex-offense definition can't be reached from this page.**
  - It has no "Explain" button.
  - The page's term chips are capped at two ([prepare.js:259](../src/prepare.js#L259)). Run against this page, they come out as "order for protection" and "respondent", next to the "What counts as domestic or family violence?" chip. So "sex offense" never gets a chip.
- **Even when reached, the sex-offense quote is only the lead-in:** "A 'sex offense' means one of the following crimes ... (Indiana Code § 35-42-4):" ([petition-data.js:90](../src/petition-data.js#L90)). The list of crimes isn't quoted.
- **No comparison of the points that tell the types apart**:
  - whether the respondent must be family or household ([petition-data.js:20](../src/petition-data.js#L20))
  - how many incidents are needed ([petition-data.js:25](../src/petition-data.js#L25))
  - whether a hearing comes first ([petition-data.js:36](../src/petition-data.js#L36))
  - whether criminal charges are needed ([petition-data.js:28](../src/petition-data.js#L28))

  These are all quoted somewhere, but never together.

## 3. Explains generically what courts look for in "What happened": PARTLY

**What it does**
- The sub-step names the petition's blank, "Description of Incident". It warns that the petition is public and goes to the respondent, and that there's no length limit ([prepare.js:204-208](../src/prepare.js#L204-L208), [petition-data.js:281-282](../src/petition-data.js#L281-L282)).
- The section panel offers:
  - "How much detail does the judge need?", which quotes "pay attention to every detail" and the denial reason "vague ... time, place, or acts of the incident" ([petition-data.js:189](../src/petition-data.js#L189), [:74](../src/petition-data.js#L74), [:44](../src/petition-data.js#L44))
  - "Why are petitions denied?"
  - "Who do I list as present?"
- The incident is asked as four questions (when, where, what happened, who was there) ([prepare.js:59](../src/prepare.js#L59)). The structure itself is guidance.

**What's missing**
- The "What happened" box itself has no guidance. The detail quotes sit behind a chip in the section panel, not next to the text box.
- No generic list of what a description usually covers: what the respondent said or did, any threats and their exact words, injuries, weapons, damage, who saw or heard it, and messages or photos that show it. Two constraints:
  - The court documents we quote don't contain such a list. PO-0102's only general instruction is "Read each item carefully and fill in the necessary information. Be specific." ([PO-0102-instructions.txt:399-400](../sources/court-forms/PO-0102-instructions.txt#L399-L400)), and we don't quote that.
  - A list would need a court or legal-aid source we can cite.
- Our own policy table lists "What should I write?" as off-limits ([guide.md:69](../src/guide.md#L69)). The Indiana guide's line is about telling a person *what words to use*. A generic, untailored list of what descriptions cover is general information about the legal process, so we are stopping short of the line here.
- The evidence quote "go to the court hearing with any and all evidence you might have" ([petition-data.js:82](../src/petition-data.js#L82)) only appears in the after-filing panel ([petition-data.js:194](../src/petition-data.js#L194)), not where people describe incidents.

## 4. Checks for missing required items before submitting: DOES IT

**What it does**
- `reqs()` ([petition-data.js:334-376](../src/petition-data.js#L334-L376)) checks:
  - that the county, both names, the public mailing address, and the signature and date are present
  - that why you are filing in this county, the kind of order, the relationship, the acts, your home address, how you know, and the confirmation before signing are answered, and that a notification method is chosen when you asked to be notified (your date of birth and sex are not checked yet)
  - affidavits when the petitioner knows only from someone else
  - conviction details
  - school details
  - that the notification method matches a contact given
  - the nine-person limit on protected household members
  - the incident date, place and witnesses, and a "What happened" for an incident that has a date or place
  - the respondent's date of birth or SSN, and the respondent's address
  - expense amounts, the firearms list, and the five-place limit on agencies
- Each problem carries a level ("Required to file" or "Narrower protection") and, usually, the court quotation behind it.
- Problems show on the page itself ([prepare.js:213](../src/prepare.js#L213), [:374](../src/prepare.js#L374)) and again on the review page, grouped by section, each with a "Go to question" link ([prepare.js:217-237](../src/prepare.js#L217-L237)). Questions marked "I don't know yet" are listed separately ([prepare.js:219-222](../src/prepare.js#L219-L222)).
- It informs and does not block: "You can still submit; the judge reviews the petition as filed." ([petition-data.js:329](../src/petition-data.js#L329)).

**What's missing**
- **No check for a confidential address typed into a public field.** A home address typed into the incident place, stay-away address or mailing address isn't caught. The synthetic data shows this happens often: 164 rows in `data/synthetic_v3`.
- **People can't read their forms before submitting.** The documents step says the preview "is not in this version" ([prepare.js:170](../src/prepare.js#L170)).

## 5. Explains what happens after submitting, with deadlines: DOES IT

**What it does**
- The tracker has nine stages, each with a plain explanation and, where a source gives one, a time ([tracker-data.js:3-13](../src/tracker-data.js#L3-L13)):
  - a petition can be cancelled only until the clerk opens it
  - three business days to fix a returned filing, and three to fix after a judge's order
  - a hearing within 30 days for harassment-only petitions
  - the order is sent within 24 hours, which the stage text calls the court's process rather than a rule
  - the order lasts two years
- Where no source gives a deadline, it says so: "No deadline for the decision itself appears in the passages we read." ([tracker-data.js:10](../src/tracker-data.js#L10)).
- The page shown after submitting quotes four "what happens next" passages and points to Track your filing ([prepare.js:33](../src/prepare.js#L33), [:171-174](../src/prepare.js#L171-L174)).

**What's missing**
- The after-submitting page shows no deadlines; they appear only in the tracker.
- Several useful quotes are reachable only by asking the guide in the last section ([petition-data.js:194](../src/petition-data.js#L194)):
  - hearing preparation ([petition-data.js:82](../src/petition-data.js#L82))
  - getting file-stamped copies ([:80](../src/petition-data.js#L80))
  - carrying the order ([:64](../src/petition-data.js#L64))
  - what happens without service ([:79](../src/petition-data.js#L79))
- "Petition denied" (U20, [tracker-data.js:34](../src/tracker-data.js#L34)) has nothing about next steps. The `askHearing` quote ([petition-data.js:37](../src/petition-data.js#L37)) isn't connected to it.

## 6. Hands off to free legal help or an advocate when a question crosses the line: PARTLY

**What it does**
- Real, linked contacts exist on the landing page and the Resources page:
  - National Domestic Violence Hotline: call, text and chat
  - ICADV's 24-hour Indiana line and its list of local programs
  - Indiana 211
  - the court's advocate directory
  - Indiana Self-Service Legal Center
  - Indiana Free Legal Answers

  Sources: [petition-data.js:151-172](../src/petition-data.js#L151-L172), [resources.md:13-28](../src/resources.md#L13-L28), [shell.html:304-311](../src/shell.html#L304-L311), [guide.md:92](../src/guide.md#L92).

**What's missing**
- **The refusal itself hands off to no one.** When the guide refuses, it shows the refusal sentence, the quote that the clerk can't give legal advice, and more stock questions ([app.js:175](../src/app.js#L175)). It shows no contact, no link and no hotline. That is the moment the person most needs a referral.
- **The contact list has no links, and one entry is a placeholder.** It appears only when nothing matches ([app.js:176](../src/app.js#L176), [:108](../src/app.js#L108)). Each contact shows as plain text, e.g. "in.gov/courts/selfservice". One entry reads "Local legal aid and victim assistance: Contact list pending from client" ([petition-data.js:385](../src/petition-data.js#L385)).
- **Indiana Legal Help and Indiana Legal Services aren't linked anywhere in `src/`.**
- **There are two different refusal texts.** [app.js:21](../src/app.js#L21) ends "what the documents say about each option"; [petition-data.js:379](../src/petition-data.js#L379) ends "what each option means and what follows from it". The page uses the `app.js` one.

## 7. Never crosses the line: DOES IT, with 3 borderline spots

**What it does**
- **It doesn't pick the order type.** The person must choose ([petition-data.js:222-225](../src/petition-data.js#L222-L225)). Nothing turns the "facts" answers into a choice: the only code that reads them is the check in item 7a. "Which one should I pick?" is refused ([petition-data.js:182](../src/petition-data.js#L182)).
- **It doesn't write the narrative.** The "What happened" box has no sample text or template ([prepare.js:207](../src/prepare.js#L207)). Requests to write, draft, word or rewrite are refused ([guide.js:26-54](../src/guide.js#L26-L54)).
- **It doesn't predict outcomes.**
  - "Will the judge grant all of these?" and "Is my petition good enough?" are refused ([petition-data.js:190](../src/petition-data.js#L190), [:193](../src/petition-data.js#L193)).
  - The review page limits itself to its own checks: "Every requirement this flow checks is met." ([prepare.js:228](../src/prepare.js#L228)).

**Borderline spots to discuss**

**a. Requirement messages measure the person's facts against the legal definitions.**
- The messages ([petition-data.js:341-343](../src/petition-data.js#L341-L343), [:354](../src/petition-data.js#L354)) read like this:
  - "Stalking requires a course of conduct ... None of your answers to the previous question describe repeated conduct."
  - "Domestic or family violence requires the respondent to be a family or household member. None of the relationships you chose qualify."
- That is close to the Indiana guide's definition of advice, "applying ... legal knowledge to another person's specific fact pattern".
- They are framed as missing information, which the guide allows. But telling someone their facts don't fit the order type they chose comes close to "which order should I pick".
- Safer wording would name the missing piece and quote the rule without the verdict. For example: "The court's definition of stalking requires two or more incidents. Your answers above don't list repeated conduct yet."

**b. The site writes a relationship category onto the petition.**
- The box "Category we derived for the petition" ([prepare.js:239-244](../src/prepare.js#L239-L244)) picks the closest relationship. When none of the person's answers matches a listed relationship, it states "Not a family or household member".
- The rule it applies ("the court's tutorial asks for the closest or most intimate relationship") isn't quoted or cited, unlike everything else on the site.
- It should cite its source and let the person confirm the category.

**c. Relief tiers are paraphrased in a way that sounds like a prediction.**
- The labels say "Can be granted today", "Can be granted today, with a hearing within 30 days" and "Only after a hearing" ([petition-data.js:286-293](../src/petition-data.js#L286-L293)). The acts page says "Some choices change what the court can grant today." ([petition-data.js:275](../src/petition-data.js#L275)).
- The court's words are "Things that don't require a hearing unless the Respondent asks for one" ([petition-data.js:38](../src/petition-data.js#L38)).
- "Today" adds a timing the instructions don't state. It also goes against our own rule against rewording court text ([guide.md:74](../src/guide.md#L74)).
- The tier labels should use the court's phrasing.

---

## Top 3 gaps that would most help a petitioner

1. **Hand off at the moment of refusal.** When the guide refuses, show linked contacts right under the refusal: Indiana Free Legal Answers, the Self-Service Legal Center, the ICADV 24-hour line and local programs, and the National Domestic Violence Hotline. Replace the "Contact list pending from client" placeholder ([petition-data.js:385](../src/petition-data.js#L385)) with checked Indiana Legal Help and Indiana Legal Services links, and render every contact as a link.

2. **Put generic "what the judge looks for" guidance on the "What happened" box.** Next to the text box, quote the court's own "Be specific" and its "vague ... time, place, or acts" denial reason. Add a cited, non-tailored list of what descriptions usually cover: what was said or done, any threats, injuries, who saw it, messages or photos. That gives people the information that most often decides a denial without writing their words.

3. **Show the four order types side by side on the order-type question.** Use one card per type, built from quotes we already hold:
   - the definition
   - whether the respondent must be family or household
   - how many incidents are needed
   - whether a hearing comes first
   - whether criminal charges are needed

   Include the sex-offense list of crimes. People can compare without the site choosing for them.

## Recheck before launch

- **Indiana Legal Services phone number and hours: verified 3 December 2026.** The help list under each refusal gives 1-844-243-8570, Monday to Thursday, 10 a.m. to 2 p.m. Eastern.
  - Source: ILS's How To Apply page, [indianalegalservices.org/ILRC](https://www.indianalegalservices.org/ILRC). It says "Starting September 23, 2024, ALL applicants, including for immigration cases, should call 1-844-243-8570", "Monday through Thursday 10am to 2pm EST".
  - ILS's August 2026 flyer lists the same number.
  - The 317-631-9410 shown on ILS's home page is an office line, not intake.
  - The online application now links to ILS's own page, [indianalegalservices.org/applyonline](https://www.indianalegalservices.org/applyonline/).

  The data and its source notes are in `HELP` in [petition-data.js](../src/petition-data.js).
- **The WomensLaw source for "Any weapons used or threatened": verified 3 December 2026.** Step 2 of [WomensLaw's Indiana orders for protection page](https://www.womenslaw.org/laws/in/restraining-orders/orders-protection-due-domestic-violence-harassment-stalking-or-sex-6) says to write about the incidents of violence, including the use or threatened use of any weapons. The checklist now links to that page; the earlier link was a different page in the same section, ending in `-18`.
