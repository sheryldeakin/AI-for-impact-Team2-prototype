# Handoff: Protection order e-filing site, visual cleanup

## Start here
There are two design files:
- **`Design Rules.dc.html`:** the design rules sheet and the chart library.
- **`Final Pages.dc.html`:** the sixteen final pages:
- **Public pages:**
  - 1 Landing
  - 2 Information page
  - 3 Sign in
  - 4 Background
- **Petitioner:**
  - 5 Prepare first page
  - 6 Prepare choice step
  - 7 Prepare question step
  - 8 Incident · When
  - 9 Incident · Where
  - 10 Incident · What happened
  - 11 Incident · Who was there
  - 12 Prepare review
  - 13 Track your filing
- **Court staff:**
  - 14 Clerk review
  - 15 Dashboard · Overview
  - 16 Dashboard · Where filers stop

Where the notes below mention "Turn N" or ids like 26a, 21b, 17b, 15d, 8a–8d or 12a–12b, those are earlier stages. The pages they describe are now:
- 26a → 1 Landing
- 15d → 3 Sign in
- 21b → 5 Prepare first page
- 17b → 6 Prepare choice step
- 8a–8d → 8–11, the incident steps (these replace the single-page incidents step, 17c)
- 12a and 12b → 15 and 16
- Turn 16 → 2, 4, 7, 12, 13 and 14

The incident steps:
- **"Take a break":** what it does is still to be decided.
- **"I'm not sure yet" date:** check that it can feed the review page, which today lists only questions marked "I don't know yet".
- **Approximate dates:** check against the petition form.
- **Helper lines:** check against the court's instructions.

The remaining three dashboard tabs (The automatic check, Returns and fixes, Updates sent) follow the same pattern as page 16: summary numbers, the main chart, and a data table, all from the chart library.

The explorations are kept separately in `Filing Site Explorations.dc.html`, outside this folder.

## Overview
This is a visual and layout cleanup of the unified filing page in `sheryldeakin/AI-for-impact-class-prototype` (branch `main`). It covers the home page (now a landing page plus an information page), sign in, Prepare (question step and review), Track, Clerk review, Dashboard, Background and the guide panel.

The brand stays the same: Indiana navy `#000F5D` and gold `#FEB903`. What changes:
- One type family for the interface
- One button system and one link-style help control, in place of the many pills and chips
- Tabs moved out of the masthead into their own nav row
- White pages in place of the grey `#f7f8fb` ground
- A light navy band behind page titles

Behaviour, data and copy stay as they are except where this file says otherwise. The guide's four prohibitions, the build checks and the tests in the repo still apply.

## Prepare and guide detail (Turn 17)
Turn 17 shows the Prepare first page (17a), a choice step (17b) and the incidents step (17c), built to the Version 3 rules.

**17a, the first Prepare page.**
- The h1 and lead, then the parts card.
- "You are not alone": a section heading on a 2px navy rule, then three stat cards. Each card has a 4px navy top edge, the stat icon from `ST_IC` in `prepare.js` (navy stroke, gold-ink accent), the number at 28/34 weight 800, the text and the source link. Then a gold-soft hotline box.
- Then the "ready" list: ruled rows, each with a tag ("Needed to file" navy fill, "Good to have" outline) and a "Why?" help link.

**Options (17b).**
- Radio tiles: 2px navy border when selected, 1px line when not. "Explain" sits as a text link on the right.
- An option's cost quote ("What this choice means") is a gold-soft box inside the tile.

**Incidents (17c).**
- Each incident is a bordered sub-card headed "Incident N" on a 2px navy rule, with a Date / Place / What happened / Who was there grid.
- An unmet requirement shows as a gold-soft row under the incident, with a "NOT YET MET" label.
- "Add another incident" is a secondary button.
- The step notice ("Before you attach anything…") is a gold-soft box.
- The unmet-requirement wording shown in 17c is a placeholder; use the real text from `reqs()`.

**Guide conversation.**
- The user's messages are navy blocks, right-aligned, with a 6px radius.
- Guide answers have the 28px avatar and no bubble. The lead line is followed by quote cards: white, 1px line, 6px radius, the quote at 15/23 and the citation as a 13px link.
- Defined words are bold and underlined.
- The refusal is plain text.
- The "no answer" state lists the contacts as bordered rows.
- Under the log, "MORE QUESTIONS" lists the unasked stored questions as rows. It replaces the horizontal chip strip.
- The bold-and-underlined hint sits under the guide header.

## Figures ("You are not alone")
**These now live on the landing page, not on Prepare. The final landing page is 26a (Turn 26).** It supersedes 21a, 22a–22c, 23a and Turns 24–25. The section is centred at a max width of 960px, under the hero, with a faint 1px rule above it. The sizes in the list below were cut for 22c and 23a: h2 24/32, icons 38px, figures 48px with a 10px gold band, sentences 15/23 centred. The Prepare first page (21b) goes straight from the parts card to "Before you begin". This supersedes the stat cards in 17a and the options in Turns 18–20.

- **Placement:** below the landing hero, after a 1px rule. Padding 80px 56px 128px before the footer.
- **Headline:** h2 40/48, "You are" in Public Sans 300 and "not alone" in 800, both navy.
- **Figures:** three columns, 48px gap. Each column has:
  - a line icon from `ST_IC` in `prepare.js`, 52px, navy stroke 2, round caps
  - the figure at 72px weight 800, letter-spacing −0.03em, with a 14px `#FFF1C7` band under it (`box-shadow: inset 0 -14px 0`). A suffix such as "an hour" is set at 24px weight 800.
  - the sentence at 17/27 `#3d4870`, with its key phrase in navy bold
  - the source as a 12.5px muted link
- **Help sections (26a):** separated from the figures and from each other by space only, with no rules. The wrapper has 120px padding above, 136px below, and a 128px gap between the two sections.
  - **Talk to someone today:**
    - Centred heading at 26/34 weight 800, with the subline "Free, confidential, and open all day and night."
    - Below it, a centred 2×2 grid, max width 860px, gaps 36px by 56px.
    - Each item: a 36px plain line icon (navy, stroke 2.2) on the left, then a gold-ink 13px caps label (Call, Text, Call in Indiana, Dial 2-1-1).
    - The number at 28/34 weight 800, set to never wrap, with a 9px `#FFF1C7` band under it.
    - A 14/21 description.
    - The numbers: 1-800-799-7233 · START to 88788 · 1-800-332-7385 (ICADV, 24 hours) · 2-1-1 or 1-866-211-9966 (Indiana 211).
  - **Find help near you:**
    - Centred heading at 26/34, with the subline "Advocates, local programs and live chat."
    - Below it, three centred link items, 40px apart, within 960px.
    - Each item: a 72px `#FFF1C7` circle holding a 34px line icon, the title at 17/24 bold, the sentence at 14.5/22, then the source with →:
      - Find a victim advocate in your county → the Self-Service Legal Center protection order page
      - Find a local domestic violence program → icadvinc.org
      - Chat with an advocate online → thehotline.org
  - Check the descriptions with the team before going live.
- **Figures and sources:** from `SUPPORT` in `petition-data.js` (4 in 10; 2,459; 24 an hour, 568 in all).

## Dashboard and charts
**The dashboard proposal is in the final file:** 12a Overview and 12b, the "Where filers stop" detail tab.
- The tabs are Overview, The automatic check, Where filers stop, Returns and fixes, and Updates sent.
- The Overview has five headline numbers with change chips, the weekly chart (stacked bars with a rate line), a "What changed" panel comparing weeks 1–4 with weeks 9–12, and three top-three panels that each link to their tab.
- Each detail tab has summary numbers, its main chart, and a data table.

**Chart library (in `Design Rules.dc.html`):**
- **Headline number:** value 36/40 weight 800, plus a change chip:
  - green `#0b6b0b` on `#e7f3e7` when better
  - gold ink on gold soft when worse
  - grey when unchanged
  - always with words or arrows, never colour alone
- **Line chart:** navy for the main series, gold ink for the second, 2.5px lines, end dots, `#eef0f5` gridlines, and a navy tooltip.
- **Stacked bars with a rate line:** segments in the order navy (good), gold (needs action), `#c9cfe0` (pending). The rate is a gold-ink line on a right-hand axis.
- **Ranked bars:** sorted, 8px bars on an `#eef0f5` track, with gold for the one item the text calls out. At most six rows on the Overview.
- **Column histogram:** `#c9cfe0` columns, with navy for the bin the text refers to.
- **Part-of-a-whole bar:** for three or fewer parts. Use it instead of a pie.
- **Funnel:** navy for those still going, with a gold striped piece for the drop and its count in gold ink.
- **Before and after (dumbbell):** a hollow grey dot for the earlier period and a solid navy dot for the later one.
- **Data table:** a 2px navy header rule, numbers right-aligned, and gold-soft highlight rows. Every chart on a detail tab has one.
- **Empty state:** a dashed border, one line saying what's missing, one saying how it fills, and a link.
- **Labels:** every chart has a title and a one-line subtitle saying what one bar or point is. Sample data carries the "Made up" tag.

## Version 3: design rules (these override everything below)
**Turn 16 ("Final, version 3") in the design file is the spec.** It starts with a "Design rules" sheet, followed by the nine pages. Turns 6 and 14 are superseded.

1. **Corners:** 6px on every card, button, input, tile and tag. Check boxes are 3px. Segment and chart bars are 2px. Circles are only for numbered steps and the guide avatar.
2. **Ground:** pages are white. There is no grey ground and no tinted band. Cards, rules and space do the separating.
3. **Highlight:** `#FFF1C7` is the only highlight colour. It's used for the 911 box, the Time limit row, "What you can do now", ticked tiles and the review summary. Never put two highlighted boxes next to each other.
4. **One primary button per view,** at the bottom right of its card. Back is always secondary, on the left. Skip and "I don't know yet" are text links.
5. **Help controls** ("What is this?", "Why does the form ask this?") are underlined text links with the 18px navy "?" dot. Never pills.
6. **Cards:** white, with a 1px `#d9dde8` border. A 4px navy top edge marks entry and summary cards only: role cards, the sign-in card and dashboard tiles. Padding is 28px 30px for main cards and 20px 24px for compact ones.
7. **Headings:**
   - Section headings inside a card are 22/30 weight 800, on a 2px navy bottom rule with 10px padding.
   - An eyebrow (13px caps, `#855207`) always goes above a title.
   - Chart titles are 17/24 with no rule.
8. **Titles:**
   - App pages (Prepare, Track, Clerk review, Dashboard): h1 40/48 Public Sans 800.
   - Information and Background pages: eyebrow plus h1 44/52, with a breadcrumb.
   - Landing and sign in: the serif hero (Source Serif 4 600; 60/66 on landing, 48/56 on sign in) under a 56×5 gold bar. The gold bar appears nowhere else.
   - Prepare now carries the h1 "Petition for an order for protection" and its original lead line, above the parts card.
9. **Header:**
   - The landing page has its own 76px masthead.
   - Every other page, including sign in: the shared masthead, then the white nav row with a 4px gold underline under the active tab.
   - Signed out, the masthead's right side shows Home and How this site works.
   - Court staff pages add the "Court staff view" tag at the right of the nav row.
10. **Sign in (15d):**
    - Below the shared masthead sits a white title area (padding 56px 48px 36px): the gold bar, the serif h1 "Sign in to your filing" (court staff: "Court staff sign in") and the subline.
    - Below that is a 520px / 1fr grid (gap 56px, 112px space before the footer). On the left, the sign-in card (4px navy top edge, shadow `0 12px 40px rgba(0,15,93,.14)`). On the right, the 911 box and "Work at a court? Court staff sign in".
11. **Footer:** the same footer ends every page (spec in Version 2 below), with 112–128px of space above it.
12. **Guide:** 380px wide, white, with a 1px left rule. It is **pinned**: `position:sticky; top:0; height:100vh`. The header and the message box stay fixed, and only the conversation (and the More questions list) scrolls inside it, so the input is always in reach however long the page is. On screens 1000px wide or narrower it stays the bottom sheet. It shows the context line under "Guide", the intro, then Common questions as a list whenever the view has stored questions. On the dashboard it starts closed: a "Questions about this page" button (white, 1.5px navy border, 6px radius) opens it, so the charts get the full width.
13. **Spacing:** 48px side gutters (56px on the landing page) and 20–32px between blocks. Breadcrumbs appear only on information and Background pages.
14. **Background side nav:** the current page gets a 4px gold inset bar and no fill.

## Version 2 decisions (these override anything below)
Version 2 decisions still apply where Version 3 does not change them.

- **No title band.** Page titles sit on white: padding 40px 48px 8px, then content at 24px. Drop `--band` and the -64px card overlap.
- **Corner radius is 6px everywhere**: cards, buttons, inputs, tiles, tags, the sign-in card and the landing role cards. Segment bars stay at 2px.
- **Headlines.** Source Serif 4 (600) on the landing and sign-in h1 only. Public Sans 800 everywhere else.
- **Headers.** The landing page keeps its own 76px masthead. Every other page uses the shared masthead plus the nav row. Sign in uses the 4c navy band design.
- **Masthead mark.** The solid gold Indiana outline (see Assets).
- **Cards keep the 4px navy top border** where they have it now: role cards, dashboard tiles.
- **No grey demo strip.** The demo note moves into the footer.
- **One footer on every page**, including landing and sign in:
  - Navy `#000F5D` with a 4px gold top border.
  - Top area on a 1.1fr / 2.4fr grid.
  - Left cell (padding 44px 40px 36px 48px) holds:
    - the line "You deserve to feel safe. You do not have to do this alone." in Source Serif 4 600, 28/36, white
    - "If you are in danger now, **call 911**."
    - a gold **Quick exit** button (navy text, 15px weight 800, padding 10px 18px)
    - the note "Quick exit opens a weather page in place of this one. It does not clear your browsing history." at 12.5/18
  - Right cell on lighter navy `#0E1E70` with a 1px `#3a4a9a` left rule, padding 44px 48px 36px 40px, three columns 32px apart. Each column has a gold 12px uppercase heading and links (15px weight 600 white, underlined in `#4a578f`) with a 13px `#c9cfee` note under each:
    - **Talk to someone:** National Domestic Violence Hotline (1-800-799-7233 · text START to 88788); Indiana Coalition Against Domestic Violence (Find a program near you).
    - **Help with filing:** Your county clerk’s office; Indiana Self-Service Legal Center; Browse more safely.
    - **This site:** How this site works; Background; Sign in.
  - Bottom bar (padding 18px 48px 22px, 1px `#2b3a8a` rule above, 13/20):
    - "Indiana Judicial Branch · Protection order e-filing" in white bold
    - the demo note
    - Accessibility, Privacy and Contact links on the right
  - Accessibility, Privacy, Contact and Browse more safely are placeholders until those pages exist.
  - **Quick exit** should replace the page with a neutral site (for example `location.replace('https://weather.com')`) so Back does not return to it. Consider also putting it in the masthead of every page.
  - The hotline and ICADV details come from `SUPPORT` in `src/petition-data.js`.
- **Section headings** inside cards (Review, Automatic check, Updates in stage N, Sent to the filer, and so on) all sit on a 2px navy bottom rule with 10px padding.
- **The guide** shows the page intro, then "COMMON QUESTIONS" as a list of bordered rows (6px radius, 15px weight 600, "→" on the right), drawn from the stored questions for that view. On Clerk review these are the first four questions in `src/clerk-asks.js`.
- **Highlight colour.** `--gold-soft` is the only highlight: the 911 box, the Time limit row, "What you can do now", ticked tiles and the review summary.
- **Band tint.** `#E3E8F3` is kept only as an optional tint for small tags. The `#EEF1F8` band is retired.

## About the design files
`Filing Site Directions.dc.html` is a **design reference built in HTML**, not production code. Open it in a browser. It's a pan/zoom canvas, with the newest turn at the top.

**Turn 6 ("Final choices, in flow order") is the spec.** Earlier turns are explorations and can be ignored. Recreate the Turn 6 screens in the repo's existing setup: plain HTML in `src/shell.html`, CSS in `src/style.css` and `src/prepare.css`, and the vanilla JS renderers. Do not paste the inline styles. Move the values into the CSS custom properties and classes the repo already uses.

## Fidelity
**High fidelity.** The colours, type, spacing, radii and layout are final. Where a value in this README differs from the HTML, the README wins.

---

## Design tokens

Replace the light-theme `:root` block in `src/style.css` with these. Keep the variable names the code already uses, and add the new ones.

| Token | Value | Use |
|---|---|---|
| `--navy` | `#000F5D` | Masthead, primary buttons, headings, done segments |
| `--navy-2` | `#2b3a8a` | Primary button hover, rules on navy |
| `--gold` | `#FEB903` | Masthead underline, active tab underline, current segment, Fix-by block, focus ring |
| `--gold-soft` | `#FFF1C7` | 911 box, step illustration tile, ticked option tiles, pull quotes |
| `--gold-ink` | `#855207` | Eyebrow labels, "Time limit" label, requirement levels (5.9:1 on white) |
| `--bg` | `#FFFFFF` | **Page ground (was `#f7f8fb`)** |
| `--band` | `#EEF1F8` | **New.** Title band behind page titles only |
| `--strip` | `#F1F2F6` | **New.** Demo-notice strip above the masthead |
| `--card` | `#FFFFFF` | Cards |
| `--ink` | `#000F5D` | Text |
| `--ink-2` | `#3d4870` | Body text, secondary text |
| `--muted` | `#5c6685` | Meta text, placeholders, input borders (5.6:1 on white) |
| `--line` | `#d9dde8` | Card borders, section rules |
| `--line-soft` | `#e3e6ef` | **New.** Rules between rows inside a card |
| `--track` | `#e3e6ef` | Future segments, empty bar tracks |
| `--input-off` | `#c9cfe0` | **New.** Disabled input border, unchosen chart bars |
| `--on-navy` | `#dfe3f7` | Body text on navy |
| `--on-navy-2` | `#c9cfee` | Secondary text and outlines on navy |
| `--staff` | `#5b3fa0` on `#f3efff` | "Court staff view" tag (was `--proto`) |

Dark mode was not redesigned. Keep the existing dark values and map `--band` to `#121a45` and `--strip` to `#0a1030` there.

The dashboard series `--dz-1/2/3` (blue, orange, green) are retired. Charts use navy for the main series, gold for the highlighted bar or second series, and `--input-off` for the rest.

### Typography
Load these fonts in place of Inter:
`https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700;800&family=Source+Serif+4:opsz,wght@8..60,600&display=swap`

- **Public Sans** for all interface text. Body is `16px/26px` (was 15/24).
- **Source Serif 4, weight 600:** only for the landing page `h1` and the sign-in `h1`.

| Role | Size / line height | Weight | Notes |
|---|---|---|---|
| Landing h1 (serif) | 60/66 | 600 | letter-spacing −0.02em, `text-wrap: balance` |
| Sign-in h1 (serif) | 48/56 | 600 | white on navy |
| Information / Background h1 | 46/54 and 44/52 | 800 | −0.015em |
| App page h1 (Track, Clerk review, Dashboard) | 40/48 | 800 | −0.015em |
| Stage / step title | 30/36 to 30/38 | 800 | −0.01em |
| Card h2 | 22–26 / 30–32 | 700–800 | |
| Section h2 (in-page) | 20/28 | 700–800 | |
| h3 / chart title | 17/24 | 800 | |
| Lead | 19/30 (landing 20/31) | 400 | `--ink-2`, max 56ch |
| Body | 16/26 | 400 | |
| Small / meta | 14–15 / 22–24 | 400–600 | |
| Eyebrow | 13 | 700 | uppercase, letter-spacing 0.08em, `--gold-ink` |
| Micro label | 12 | 700 | uppercase, 0.06em, `--muted` |
| Fine print | 12.5–13 / 18–20 | 400 | `--muted` |

### Spacing, radii, shadows
- **Page gutter:** 48px left and right. The landing page uses 56px. At 640px and below, use 16px.
- **Main column:** fills the space beside the 380px guide. Long text runs to a maximum of about 66ch.
- **Vertical rhythm:** 20–32px between blocks. Card padding is 26–32px; small cards use 20–24px.
- **Radii:** 4px for every app card, button, input and tile. 8px only for the landing role cards and the sign-in card. 2px for segment bars. No pill-shaped buttons remain.
- **Shadows:**
  - Status card over the band: `0 4px 16px rgba(0,15,93,.06)`
  - Sign-in card: `0 12px 40px rgba(0,15,93,.18)`
  - Primary landing role card: `0 8px 24px rgba(0,15,93,.08)`
- **Focus ring:** keep `outline: 3px solid var(--gold); outline-offset: 2px` on everything that can take focus.

---

## Components

**Demo-notice strip.** Full width, `--strip` background, 1px `--line` bottom border, 6px × 48px padding, 13/20 `--ink-2`. Text: "A class demonstration with made-up data. Nothing you enter is sent to a court." It replaces the centred `.demo-note` at the foot of each view, and it is not shown on the landing or sign-in pages.

**Masthead (`.bar`).** Navy, 4px gold bottom border, padding 18px 48px.
- State mark: the outline of Indiana in solid gold (`#FEB903`), 52px tall (33px wide), no border or fill behind it. Path drawn from the US Census state boundary (us-atlas `states-10m`, FIPS 18), viewBox `0 0 63.7 100`. The path is in the design file; search for `viewBox="0 0 63.7 100"`.
- Title: "Indiana Judicial Branch" at 19/24, weight 700, white.
- Subtitle: "Protection order e-filing" at 14/20, weight 500, gold.
- Right side, signed out: "Home" and "Sign in" links, 14px weight 600, white, no underline.
- Right side, signed in: "Signed in as demo petitioner" (14px `--on-navy-2`) and a "Log out" button with a 1.5px `--on-navy-2` border, 4px radius, padding 6px 14px.
- **The tabs are no longer in the masthead.**
- The landing page uses a 76px masthead with a 44px-tall state mark and 16/13px titles. Its right side holds "How this site works" and "Background" links and a gold "Sign in" button (navy text, 8px radius, padding 8px 18px).

**Nav row (tabs).** White, 1px `--line` bottom border, padding 0 48px, gap 32px. Each tab is 15px weight 600 `--ink-2`, padding 16px 0 13px, with a 4px transparent bottom border. The selected tab is weight 800 `--navy` with a 4px gold bottom border. Keep `role="tab"` and `aria-selected`.
- Petitioner: Prepare your petition, Track your filing.
- Court staff: Clerk review, Dashboard, plus the "Court staff view" tag on the right (12px weight 700 uppercase, `--staff` on `#f3efff`, 4px radius, padding 3px 10px). The tag replaces the dashed tab border and the left-border `.staff-note`.
- Information and Background pages: How this site works, Background.

**Title band.** On app pages (Track, Clerk review, Dashboard), the h1 and its meta line sit on a full-width `--band` block (padding 40px 48px 96px) inside the main column. The first card then overlaps it with `margin-top: -64px`, a white background and the status-card shadow. Information and Background pages instead put a breadcrumb under the nav row ("Home › How this site works"; 14px `--muted`, links `--ink-2`).

**Buttons.** There are three kinds, and every `.btn`, `.btn.ghost`, `.link`, `.help`, `.chip` and `.bg-links button` maps onto one of them.
- **Primary.** Navy background, white text, 16px weight 700, padding 13px 24px, 4px radius. Hover `--navy-2`. Disabled at 45% opacity. Use one per view.
- **Secondary.** White background, 2px navy border, navy text, 16px weight 700, padding 11px 22px, 4px radius. Hover `--gold-soft` background. Used for Back, Return for correction and Court staff sign in.
- **Text link.** 14–15px weight 600, underlined with a 3px offset. Used for Skip for now, I don't know yet, Start over, Hide, Go to question and Back to the home page.

**"What is this?" / "Why does the form ask this?"** This is now a text link, not a gold pill: 14px weight 600, underlined. The first one in a block may carry an 18px navy circle with a gold "?" (11px weight 800) in front. Keep the `data-row`, `data-q` and `data-explain` attributes.

**Eyebrow + title pattern.** A 13px uppercase `--gold-ink` eyebrow ("Stage 4 of 9 · Now", "Part 3 of 6", "Petitioner", "Background · 1 of 3") sits above the title with a 6px gap. It replaces `.kicker` and `.tk-step`.

**Segment bar (Track, 9 segments; Prepare, 6 parts).**
- Layout: a grid of equal columns with a 6px gap. Each bar is 8px tall with a 2px radius, and the label sits under it at 13/17.
- Done: navy bar, label weight 600 `--ink-2`, a "✓ " prefix on Prepare parts.
- Current: gold bar with a `0 0 0 2px navy` ring, label weight 800 navy. On Prepare, the part's progress shows as a gold fill over `--track`.
- Future: `--track` bar, label weight 500 `--muted`.
- Skipped (Track stages 4 and 6): keep the existing diagonal stripe, using `--gold` and `--gold-soft`, at 8px height.
- The labels "E-filing system" and "County case system" go **above** the bar on a 5fr / 4fr grid (12px uppercase `--muted`).
- Drop the shimmer animation. Below 640px, hide the labels and keep the numbers.

**Fix-by block.** Gold background, 4px radius, padding 12px 16px, minimum width 200px. It holds "FIX BY" (12px uppercase weight 700), the date (18/24 weight 800) and "as the notice states" (13px). It sits top right in the status card and replaces `.tk-fix`.

**Status card.** White, 1px `--line` border, 4px radius. Top area (padding 28px 30px 24px): a grid of minmax(0,1fr) and auto, with the eyebrow, stage name, plain-words text (`--ink-2`, 58ch) and the Fix-by block on the right. A 1px `--line-soft` rule separates it from the segment bar area (padding 22px 30px 20px). **The navy `.tk-top` header is gone.**

**Updates list (stage detail).**
- Heading "Updates in stage N" (22/30 weight 800), with a 2px navy rule under it and the "What is this?" link at the right.
- Time limit row: `--gold-soft` background, 4px radius, padding 14px 18px. Columns are 180px, minmax(0,1fr) and auto. The label "Time limit" is 700 `--gold-ink`.
- Each update row uses the same three columns and the same 18px side inset: date (14/22 `--muted`, short form "Mon 9 Nov, 1:58 p.m."), event text (bold) with the detail under it (15px `--ink-2`), then "What is this?".
- Rows are separated by 1px `--line-soft`. **Every row shares the 18px inset so the columns line up with the tinted row.**
- The dot-and-line timeline is gone.

**Option tile (checkbox or radio).** Padding 14px 16px, 4px radius, a 22px square check mark (navy fill with a white ✓ when on; 2px `--muted` outline when off). On: 2px navy border, or a `--gold-soft` fill in Clerk review. Off: 1px `--line` border. Title is bold, and the note under it is 13.5/20 `--ink-2`.

**Requirement row (review, clerk check).** A level label (12px uppercase `--gold-ink`: "Narrower protection" or "Required to file"), the question in bold, then the reason (15/23 `--ink-2`). "Go to question" is a text link on the right. Rows are separated by 1px `--line-soft`, and groups by a section heading with a 2px navy rule.

**Form field.** Label 15px weight 700 with a 6px gap. Input is 46–50px tall with a 1.5px `--muted` border, 4px radius and 16px text. Disabled inputs use a `--input-off` border on a `#f7f8fb` background.

**Guide panel (`.guide`).**
- Size: 380px wide, white, 1px `--line` left border, sticky at 100vh.
- Head: a 36px navy circle with a gold "?", "Guide" (16px weight 700), the context line (13px `--muted`, for example "Stage 4 of 9 · Needs something from you"), and "Hide" as a text link.
- Body: the intro text at 15/24 `--ink-2`, then "COMMON QUESTIONS" (micro label) above a list of suggestion rows (1px `--line` border, 4px radius, padding 10px 14px, 15px weight 600, "→" on the right).
- Foot: a 1.5px `--muted` input box with a joined navy "Send" button, then the fine print.
- The gold `.g-hint` strip moves into the body as a small paragraph under the intro, on Prepare only.
- Chat bubbles keep their layout. Restyle them to 4px radius white cards with a `--line` border; the user's messages stay navy.
- The mobile bottom sheet behaviour stays as it is.

**Highlights.** `--gold-soft` is the one highlight colour on every page: the 911 box, the Time limit row, "What you can do now", ticked tiles and the review summary. `--band` is used only for the title band.

**911 box.** `--gold-soft` background, 4px radius, padding 20px 22px. "If you are in danger now, call 911." is 17px weight 800, followed by the clerk and Self-Service Legal Center sentence at 15/24. On the landing page this becomes a full-width strip along the bottom.

**Footer (information pages).** Navy, padding 22px 48px, 13px `--on-navy-2`. Left: "Indiana Judicial Branch · Protection order e-filing". Right: "Class demonstration".

---

## Screens (Turn 6, in order)

1. **Landing (new; replaces `#home`).**
   - Landing masthead.
   - Hero: padding 88px 56px 72px, on a 1.15fr / 1fr grid with a 72px gap.
     - Left: the serif h1 "Prepare and track a petition for an order for protection", the existing lead, then the link "How this site works →" (16px weight 700, 2px underline) to the information page.
     - Right: "Choose how you are here" (14px `--muted`), then two role cards (8px radius, padding 24px 26px, text left, button right). The petitioner card has a 1.5px navy border, the primary-card shadow and the primary "Sign in to start". The court card has a 1px `--line` border and the secondary "Court staff sign in". The card descriptions are one-line summaries of the four steps.
   - 911 strip, then the demo line (13px `--muted`).
   - Nothing below that.
2. **Information page ("How this site works").** This holds the old home page content: an eyebrow and the h1 "How this site works" next to the 911 box (7fr / 5fr grid), then the two role cards side by side.
   - Role cards: 4px navy top border. Numbered steps use 28px circles: filled navy for the petitioner, outlined for court staff. The four steps keep their **full original wording**.
   - Below: "What this site is, and is not" and "Background" in two columns. Background is a ruled list of the three pages, each with "→".
   - Footer.
3. **Sign in (4c).**
   - The navy band runs full width from the top (padding 0 56px 140px). Inside it: masthead row (76px, 1px `--navy-2` bottom rule), a 56×5px gold bar, the serif h1 "Sign in to your filing" (court staff: "Court staff sign in") and the subline from `ROLES` in `app.js`.
   - The white card overlaps the band by 100px (520px wide, 8px radius, sign-in shadow, padding 32px 34px). It holds the two disabled fields, the note, primary "Continue as demo petitioner" and a "Back" text link.
   - To the right, below the band: the 911 text and "Work at a court? Court staff sign in" (or the petitioner equivalent).
4. **Prepare: question step.**
   - Parts card (padding 20px 24px): "PART 3 OF 6" eyebrow, the part name (18px weight 800), "Start over" link, and the 6-part segment bar. The `.st-chips` counts move into the part labels (" · 2" in `--gold-ink`).
   - Step card (padding 32px 34px): a 112px `--gold-soft` illustration tile beside a block holding an Optional/Required tag, the title, and the help text (17/27).
     - Tag: Required is navy-filled white text. Optional is a 1.5px `--muted` outline. Both are 12px uppercase at 4px radius.
   - A ruled row starting "Ask the guide:" holds the question links. This replaces the `.chips-hint` plus pill chips.
   - Then the field, and a nav row: secondary "Back", then on the right "Skip for now" or "I don't know yet" as a text link and primary "Next question".
   - `.ask-foot` stays under the card.
5. **Prepare: review.** Same parts card, then the step card.
   - Title and lead: "Check what is missing" / "Before you send, this page lists anything the court needs that is not there yet." These are placeholders; check them against the review step in `petition-data.js`.
   - A `--gold-soft` summary row: the count at 26px weight 800, then "requirements not met in …".
   - Requirement rows grouped by section.
   - Nav row: "Back" / "Continue to documents".
6. **Track your filing.** Title band, then the status card over it, then the Updates list.
   - Then "How you hear about updates": three option tiles in a row, plus the privacy note.
   - Then "What you can do now" on a `--gold-soft` box with primary "Send the fixed document". It shows only when the last event is U07 or U08.
   - Then the foot note. Guide on the right.
7. **Clerk review.** Staff nav row. h1 and note, then a filing summary strip: Filing number, Stage (gold dot) and "Filer's chosen updates" as small navy tags, with the turned-off one struck through in an outline.
   - Review card: Automatic check (ticked tiles on `--gold-soft`) and Also check by eye (unticked tiles), each under a 2px navy rule, plus the placeholder note.
   - Actions: primary "Accept and pass to the judge", secondary "Return for correction", and "Reject (limited by Rule 88)" on the right as a disabled, dashed-outline button with the existing title text.
   - The return form keeps its fields and previews in these styles.
   - "Sent to the filer" card underneath.
8. **Dashboard.** Staff nav row. h1 and lead, with a two-option switch at the right: 2px navy border, 4px radius, the selected side navy-filled. Then the "MADE UP" dashed tag line.
   - Four tiles with a 4px navy top border, numbers at 36/42 weight 800.
   - Chart grids: 3fr / 2fr (weekly lines and where filers stop), then three equal columns (most often missing, days to fix, how filers chose to hear).
   - Bars are 8px tall on `#eef0f5`.
   - **Before reusing the gold highlight and its note in "Days to fix", check the made-up "three business days" link with the team.**
9. **Background (pages 1 to 3).** Information-page chrome with Background selected, then the breadcrumb.
   - Left: a 260px side nav. Each page is a ruled row, and the current one gets a 4px gold inset bar and a `#f7f8fb` fill, with its `##` sections listed under it at 14px.
   - Right: an article (max 820px) with an eyebrow, the h1 and the intro at 19/30.
   - Each `##` section is a grid of minmax(0,1fr) and 300px: text on the left (with a "WHO USES IT" micro label) and the screenshot figure on the right with its caption. Sources go on a 14px `--muted` line.
   - The first section takes a 2px navy top rule, the rest 1px `--line`.
   - Pull quotes (`> … >> …`) become a `--gold-soft` block with the quote at 24/34 weight 700 and the attribution at 14px.
   - `:: Today` / `:: What this adds` pairs, `+++` details and tables keep their structure in these styles.

---

## Interactions & behaviour
These are unchanged from `src/app.js`, `prepare.js`, `tracker.js` and `clerk.js`, except for the following.
- The home page becomes two pages: landing and "How this site works". `goHome()` shows the landing page. The landing's "How this site works →" link and the masthead links show the information page (a new `part()` id, for example `#info`). The Background pages are reached from the information page and the landing masthead.
- `.at-home` still hides the tab row and the account controls. Hide the new nav row there too, except on the information and Background pages, where it shows the two information tabs.
- Sign in keeps one shared section. Swap the h1, subline and button text per role, as `ROLES` already does.
- The tabs move to a new `<nav>` under the header. Keep the ids `tab-prep`, `tab-track`, `tab-clerk` and `tab-dash` so `show()` and the tests still work.
- `.demo-note` becomes the top strip. `?controls=1` still shows `.proto` above everything.
- Hover states:
  - Primary button: `--navy-2`.
  - Secondary button and guide suggestion rows: `--gold-soft` background.
  - Text links: colour `--navy-2`.
  - Segment buttons: `--gold-soft` behind the selected segment (`.seg.sel`), as now.
- Responsive:
  - At 1000px and below: guide bottom sheet, as now.
  - At 900px and below: the nav row scrolls sideways.
  - At 820px and below: two-column grids, the hero and the Background grid stack, and the Fix-by block drops under the stage text.
  - At 640px and below: 16px gutters, segment labels hidden, h1 sizes −20%.

## Copy changes (light trims; everything else verbatim)
- "Time a rule or the deskbook sets" → **"Time limit"**.
- Track detail heading "4. Needs something from you" → **"Updates in stage 4"**. The stage name already heads the status card.
- Landing role card descriptions are one-line summaries of the four steps. The information page keeps the full steps.
- The information page h1 is **"How this site works"**, under the eyebrow "Orders for protection".
- The dashboard switch labels "Sample figures" and "This browser tab" are placeholders. Use the labels in `dashboard.js`.

## Assets
- `src/shots/*.jpg`: Background screenshots, unchanged.
- `sources/illustrations/assets/*.svg`: step and option illustrations, unchanged. They now sit on a `--gold-soft` tile with a 4px radius and no gold border.
- Indiana outline (gold SVG path) in the masthead. It replaces the dashed seal placeholder.
- No new icons. "?", "✓" and "→" are text glyphs.

## Accessibility
- Contrast against white: `--gold-ink` 5.9:1, `--muted` 5.6:1, `--ink-2` 9.6:1. On `--band`, `--muted` is about 5.1:1.
- Run `tests/a11y_page.py` after the restyle. Buttons that became text links must still be `<button>` elements where they act and `<a>` only where they navigate.

## Files
- `Final Pages.dc.html`: the final design canvas. Open it beside `support.js`.
- `support.js`: the runtime the canvas needs to open.
- `src/shots/`, `sources/illustrations/assets/`: the assets the canvas references.
