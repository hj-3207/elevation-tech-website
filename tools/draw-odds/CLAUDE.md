# Draw Odds — project context

Draw Odds is a big game draw odds tool, one page per state. It replaces the spreadsheets
the owner kept by hand for years (`OneDrive\Documents\Hunting\DrawOdds2025.xlsx`,
`ElkDrawOdds2026.xlsx` and older).
- **Pages:**
  - `draw-odds.html` (https://elevationtechsolutions.net/draw-odds.html) is the **state picker**: a map of the West plus Kansas, and a list.
  - Each working state has its own page, e.g. `draw-odds-utah.html`, so it can be linked directly.
- **Scope (2026-11-25):** Utah works. Colorado, Wyoming, Arizona, New Mexico, Nevada, Montana, Idaho, Kansas and Oregon (added the same day) show as "Coming later". The owner's plan is to add them **one state at a time**; Colorado and Wyoming are the likely first ones (the owner tracks those points).
- **Old links:** before 2026-11-25 Utah lived at `draw-odds.html`. The picker forwards any link carrying view settings (`?sp=`, `q=`, `h=`, …) to `draw-odds-utah.html` with them, so old shared links still open the right view.
- **History:** built Nov 2026 in `OneDrive\Documents\Hunting\DrawOdds`, then **moved into this repo on 2026-11-24** so it lives in one place. That OneDrive folder is now only an archive; don't build from it.

## Build and run

```
pip install pdfplumber pillow                   # pillow only needed for icon work
python tools/draw-odds/build_utah.py            # rebuild from cached downloads (~10 s)
python tools/draw-odds/build_utah.py --refresh  # re-download PDFs and current-year JSON (~5 min). Cached JSON
                                                # for PAST years (e.g. utah_2026_*.json once 2027 is current)
                                                # is never re-fetched; utahdraws only serves the current year.
```

- **What it writes:**
  - `draw-odds-<state>.html` at the repo root for each state marked `live` in `states.json`: the template with that state's data inlined (~900 KB for Utah).
  - `draw-odds.html`: the picker, from `picker.html`, with the map, the state list, and the nav and footer copied from the template.
  - `data/draw-odds/utah-<year>.json`.
  - It also prunes `data/draw-odds/raw/` to a **rolling 5 years** and refreshes `data/draw-odds/README.md`.
- **No git:** it never runs git. Commit and push like any other change; pushing `main` publishes (see the root `CLAUDE.md`).
- **How changes have been published** (owner's standing rules):
  - Work on the local `draw-odds` branch (no upstream set). Before pushing: `git fetch origin`, check `git merge-base --is-ancestor origin/main HEAD`, then `git push origin draw-odds:main`. The local `main` branch is stale; don't use it.
  - **Ask before every push to main**; approval for one push doesn't carry to the next.
  - **No `Co-Authored-By: Claude` or other AI attribution** in commit messages or PR text. Old ones were stripped from main's history on 2026-11-24 (force-push; commit IDs from before then changed).
  - After pushing, wait for GitHub Pages and confirm the live page has the change.
- **Inline data:** the draw data is inlined because browsers block `fetch()` over `file://`. The same file works opened from disk and on the site. All paths are relative.
- **Windows console:** build output must stay ASCII (no `→`), or Python's cp1252 console crashes. Or set `PYTHONIOENCODING=utf-8`.
- **Never hand-edit `draw-odds.html` or `draw-odds-*.html`.** Edit `tools/draw-odds/template.html` (markup, CSS and all the JS odds math), `picker.html` (the map page), `states.json` or `build_utah.py` (data), then rebuild.
- **Template rules:** the page links the site's `style.css` and `nav.js`, so its nav and footer match every other page. Avoid `<section>` and `.container` in the template, which `style.css` restyles; the page uses `div.panel` and `.do-container`. Its page styles are inline and come after `style.css`.

## Files

| Path | What |
|---|---|
| `tools/draw-odds/template.html` | A state page: styling, markup, all JS (analysis, projection, drop-ins, rendering). The build replaces `/*__DATA__*/[]` (that state's data), `/*__STATELIST__*/[]` (states.json, for the switcher) and `__PAGE__` / `__STATENAME__` / `__OGIMAGE__` in the head. |
| `tools/draw-odds/picker.html` | The state picker page. The build fills `<!--__MAP__-->`, `<!--__LIST__-->`, `<!--__NAV__-->`, `<!--__FOOTER__-->`. |
| `tools/draw-odds/states.json` | **The state list:** code, name, page file, `live`, draw system blurb. Flip `live` to true when a state's data and page are ready. Drives the map, the list and every page's switcher. |
| `tools/draw-odds/west-map.json` | State outlines (SVG paths, Albers) for the map. Made by `make_map.py` from us-atlas (US Census, public domain); only rerun to add or drop a state. |
| `tools/draw-odds/build_utah.py` | Downloads and parses Utah, fits drop-ins, writes the data JSON, builds every state page and the picker (`build_page`, `build_picker`), prunes old years. A new state will need its own fetch/parse script that writes `data/draw-odds/<code>-<year>.json`. |
| `tools/draw-odds/og-card.html` | Source of the link-preview images: `img/drawodds-og-utah.jpg`, and with `?states`, `?colorado` or `?wyoming` the picker's, Colorado's and Wyoming's (`img/drawodds-og-<name>.jpg`). |
| `tools/draw-odds/README.md` | Shorter how-to notes. Keep in sync with this file. |
| `draw-odds.html`, `draw-odds-utah.html` | **Generated.** The published picker and Utah page. |
| `data/draw-odds/utah-2026.json` | Compact data the page uses (what `build_page()` injects). |
| `data/draw-odds/utah-tags-2027.csv` | **Fill in each spring** with next year's tag numbers (blank = not released). Auto-generated template. |
| `data/draw-odds/utah-hunt-notes.csv` | Owner's own hunt badges (`hunt_code,badge,note`), e.g. "Stag". Empty so far. |
| `data/draw-odds/raw/` | Downloads and caches, rolling 5 years: `utah_<year>_<typeId>.json` (utahdraws), `utah_odds_<year>_{0,1}.pdf` plus `.parsed.json`, `utah_harvest_<year>.pdf`. About 36 MB, committed on purpose as the backup. |
| `img/drawodds-*.png` | Species button icons: white PNGs from `C:\Users\hayden.j\Desktop\RackScore\rackscoreflutter\assets`, cropped and resized to 64 px tall. Bear is that folder's `BearPawWhite128.png`; turkey is the owner's `turkeyFan512.png` (added 2026-11-25). |
| `img/drawodds-icon.png`, `img/drawodds-screenshot.jpg` | App icon (orange notched tag, black antler, transparent; source `tools/draw-odds/drawodds-icon.svg`) and screenshot used on `apps.html` and `index.html`. |

## Data sources

- **Current draw (2026):** JSON endpoint behind utahdraws.com's official Draw Odds page:
  `https://www.utahdraws.com/internetsales/Home/DrawOddsData?drawName=Big%20Game&licenseYear=2026&masterHuntTypeID=N`.
  Only the current year is served (2025 returns empty).
  - **Type IDs:** 9 LE elk, 8 LE deer, 5 general-season deer (preference), 10 pronghorn, 11 moose, 13 desert bighorn, 14 Rocky bighorn, 12 bison, 15 goat; and since 2026-11-25 **1 black bear** (`drawName=Black Bear`) and **3 turkey** (`drawName=Turkey`). `DRAW_NAME` in the build maps the non-"Big Game" draws. `https://www.utahdraws.com/internetsales/Home/DrawOddsSupplementData` lists every draw name and type ID.
  - **Skipped:** CWMU, Bonus Point and Preference Point categories, plus youth rows (except turkey), and bear restricted pursuit (type 16, not a harvest permit).
  - **Bear** (90 hunts): bonus points, split by residency like big game. DWR lists every bear hunt as "Any Legal Weapon", so hunts are labelled and filtered by **season** from `SpeciesSubtypeName`: Spring, Summer, Fall, Multi-Season, plus one Spot and stalk. Fall hunts have two windows and are flagged multi-season, but stay "Fall". Season windows keep DWR's "Any Legal Weapon" wording, not "Rifle".
  - **Turkey** (5 limited-entry hunts; 2 CWMU skipped): **one pool**. No resident/nonresident quotas; youth get a 15% first pass and then compete in the main draw. The build merges all rows (residents, nonresidents, youth) into one table used for both residency views, and the quota is `QuotaQuantity` split by the usual half-to-bonus rule. That matched 2026's bonus-round draws within a tag per hunt; the difference is the youth round, which the odds don't model. The species carries `"pooled": true`; the page then drops "resident" from the summary and adds a "One pool" note.
  - **Checks:** the points + 1 random-draw weighting fits bear about as well as elk (2026 random winners by point level). Drop-ins: bear uses them (average miss 1.34 → 1.31); turkey doesn't (0.40 → 0.75).
  - **Harvest (added 2026-11-25):** each comes from its own DWR report (`SPECIES_HARVEST` in the build, cached as `raw/utah_<bear|turkey>_harvest_<year>.pdf`). Each species carries `harvestYear` and `harvestSource`, and the page's harvest column, subtitle, notes and sources line use them (`harvYear(sp)`).
    - **Bear:** annual black bear report, `pdf/annual-reports/bear/<yy>_black_bear_report.pdf`, 2025. It has spring, summer, fall and multi-season tables by hunt number. It counts **permits filled**, not hunters afield, so `h.harvest[1]` is null and the page says "x of y permits" / "% of permits filled". 83 of 90 hunts match; the 7 others are new 2026 hunts (Dolores Triangle, the split La Sal Mtns). **Skip the report's conservation-permit table (Table 8):** it reuses limited-entry hunt numbers, and before 2026-11-25 its rows overwrote four multi-season hunts (e.g. Nebo BR7305 showed 0% instead of 100%). The parser tracks each "Table N." title and drops conservation rows. 0% hunts are real (e.g. Boulder/Kaiparowits fall BR7215: 11 permits, 0 bears).
    - **Turkey:** upland game annual report, `pdf/annual-reports/upland/<yyyy-1>-<yy>.pdf`, table "Spring wild turkey harvest statistics by hunt". It is the **2026** spring season, right after the 2026 draw, so turkey's harvest year is one later than the other species'. All 5 match.
  - **Residency:** `ResidencyTypeID` 1 = resident, 2 = nonresident.
  - **Fields used:** `SuccessfulCount` (first choice) and `SuccessfulByMaxPointRoundCount` (bonus round).
  - **Hunt labels:** `SpeciesSubtypeName` / `HuntCategoryName` drive the automatic badges.
- **Earlier draws:** a rolling 5 years total. `HIST_YEARS = 4`, currently 2022–2025.
  - **Files:** DWR PDFs `https://wildlife.utah.gov/pdf/bg/<yyyy>/<yy>_bg-odds.pdf` (limited-entry and once-in-a-lifetime) and `<yy>_deer_odds.pdf` (general-season deer). Also `EXTRA_HIST`: bear `https://wildlife.utah.gov/pdf/bear/<yy>_drawing_odds.pdf` and turkey `https://wildlife.utah.gov/pdf/uplandgame/turkey/<yyyy>_turkey_bonus_points_draw_results.pdf`. They use the same layout and parse with `parse_hist_pdf`. Each is cached as `raw/utah_<bear|turkey>_odds_<year>.pdf` plus `.parsed.json`. The owner said 5 years is enough; don't add more.
  - **Layout:** one page per hunt (`Hunt: CODE ...`), with resident and nonresident tables side by side, parsed by regex.
  - **What they give:** permits *drawn*, not quota.
  - **From 2026 on,** a year's history comes from its cached utahdraws JSON (`history_from_json`), not a PDF.
- **Harvest:** `2025_gs_buck_deer_hr-preliminary.pdf`. Despite its name it covers all big game, by hunt number, and gives percent success of hunters afield. It's the newest available; DWR lists reports at wildlife.utah.gov/biggame/reports.
- **Hunt codes** are stable across years and are how everything joins.
- **Next year's tags:** DWR approves permit numbers in the spring. They're entered by hand in the CSV; the bonus/random split is derived automatically.

## Odds logic (all in `template.html`; the build mirrors the parts it needs)

Data rows are `[points, applicants, drew (all rounds), drew in bonus round]`. Quotas are `[total, bonus, random]`.

- **Utah bonus draw:** half the tags, rounded up, go to the bonus round. A single tag goes to the random round. This rule matched all 646 hunts in 2026.
- **Random round:** each applicant holds **points + 1 entries**, drawn without replacement.
  - **Evidence:** fitting this against 2026 random winners beat unweighted and squared weighting by far, and the model reproduced 6,566 vs 6,567 actual resident tags drawn.
  - **Odds formula:** P = 1 − e^(−w·τ), with τ solved so expected winners = tags.
- **Guaranteed (2026 column):** **split + 1** whenever the split group drew some tags (bonus tags for bonus hunts; any for preference hunts), even if nobody held that level. Only when tags ran out exactly at a level (nobody below drew) is that level the answer.
  - This is the owner's rule: 10 people at 25 points with 8 bonus tags → 26.
  - **Changed 2026-11-26.** It used to be the lowest level that actually drew, which overstated thin hunts that skip levels (EB3165 resident: split 23, nobody at 24–28, old 29 → now 24). Changed in 131 of 3,758 hunt × residency rows (Utah and Colorado), always down; the projected column changed in 16. JS `analyze()`/`drawModel()` and Python `_bonus_round()`/`_actual_guar()` all use it. The refit backtest improved: LE elk exact 206 → 214 of 510, average miss 1.05 → 0.99.
  - **Everyone drew = 0 (the owner's rule, 2026-12-06, all states):** when every applicant drew (`a.drew >= a.apps`, by points or at random), guaranteed is 0, not the lowest level that happened to apply (Wyoming deer 8-3: 9 licenses, 1 applicant at 1 point, showed "1"). The projection's "all would draw" is 0 too (`m.all`). Mirrored in `build_utah._actual_guar` / `_bonus_round` (Colorado uses them) and `build_wyoming.actual_guar` / `bonus_guar`. Utah's drop-in refit then flipped LE deer nonresidents to plain (2.06 vs 2.06); Colorado's choices didn't change.
  - Preference hunts (general deer): walking up from the lowest level, the first level where 90% or more drew is guaranteed and the level below it is the split (`analyze`; literally "the highest level under 90%" would differ on 145 pools with odd high levels, e.g. DB1612).
  - The owner's sheet sometimes used the stricter "everyone at that level drew". Example: Manti archery 2025, sheet 10 vs page 9, because 34 of 35 drew at 9. The page's rule was kept.
- **Next-year projection (2027):**
  1. Everyone who missed comes back with +1 point.
  2. Winners are removed.
  3. New applicants at 0 points = last year's 0-point count.
  4. Add drop-ins (below).
  5. Run the bonus round, then the random round with weights.
  6. Use 2027 tags if loaded, else 2026.
- **Drop-ins:** high-point applicants who appear each year and weren't in that hunt's pool before (switching hunts, point-only buyers returning).
  - **How they're measured:** from the 5-year history, as extra applicants at +1, +2, +3 and +4+ points above the projected split, **per bonus tag**.
  - **Example:** LE elk is about 0.66 per bonus tag, so Manti archery's 73 bonus tags get ~48.
  - **Which method won:** fitted and **backtested leave-one-year-out**. Per bonus tag beat per-applicant, a flat +1 bump, and no adjustment. LE elk exact hits: 206 of 510 per bonus tag, 158 plain, 152 for the bump.
  - **Where it's used:** only where it lowers mean absolute error, compared unrounded. After the everyone-drew rule, LE deer nonresidents scored 2.06 vs 2.06 rounded; a rounded tie turned drop-ins off and dropped 28 projections by a point. The user wanted jumpers kept, so the unrounded comparison is used and leaves them on (2026-12-07). In 2026 that was LE elk, LE deer, desert sheep, bison and goat. Pronghorn, general deer, moose and Rocky sheep stay plain. The build prints the rates and backtest.
  - **Matching code:** JS `withDropins` and Python `_with_dropins` must stay identical; they were cross-checked with 0 mismatches over 140 elk hunts.
- **"2026 vs projected" column:** the owner's old spreadsheet check, where blue meant people jumped in and yellow meant people left.
  - **How it's computed:** project 2026 from 2025 the same way as 2027 (with drop-ins), using 2026's actual bonus/random split, then take actual − projected.
  - **Labels:** 0 = as projected, +1 or more = jumped in, −1 or less = left. The tooltip gives projected (including drop-ins), actual and why.
  - The drop-in rates include 2026, so this check isn't fully independent.
- **Trend columns:**
  - **Tag change** compares permits drawn, because the PDFs have no quotas. Undersubscribed hunts can show drops that aren't quota changes. Once 2027 tags are loaded, it compares quota to quota.
  - **Point creep** is guaranteed points 2026 − 2025, with 2026 − 2024 shown underneath.
- **Your odds:** the 2027 modelled odds at the active hunter's points. The small line shows "15 of 21,453 entries"; the owner asked for this instead of "1 in N". Small odds show real values (0.07%), never "<1%".

## UI decisions the owner made (keep these)

- **Styled like the website** because it *is* a site page: it uses `style.css`, `nav.js`, the shared nav and footer, and the title `<State> Draw Odds | Elevation Technology`. Dark only, with no light theme.
- **Top of the page:**
  - Species are **buttons with icons**, not a dropdown. Labels spell out "(Once-in-a-lifetime)", not OIAL. With bear and turkey (12 buttons including Starred) the row and the points panel were tightened to stay on one line at 1,400 px. Check both if a species is added.
  - **No state dropdown** while there's one state.
  - Weapon-type buttons (Archery, Muzzleloader, Rifle, Multi-Season, HAMSS) are in the filter bar under the species buttons. They allow more than one.
  - **"Rifle", not DWR's "Any Legal Weapon"**, everywhere on the page (buttons, hunt names, seasons), because it's the common term (owner, 2026-11-24). `plain_weapon()` in the build does the rename; "Restricted Rifle" is unchanged.
- **Hunters (profiles):** the panel is titled **"Your points"** (the owner's pick, 2026-11-24). Each hunter has a name and points per species. They're saved in **localStorage** only, separate per browser, device and address, with Export/Import of JSON (`draw-odds-points.json`, version 2: `profiles` plus `stars`; import merges hunters by name and adds stars without removing any; version 1 files still import). No real family data is embedded; the owner's sheets hold private points.
  - The default hunter is named **"Hunter"** (it was "Me"; browsers that already saved "Me" keep it).
- **Starred tab** (added 2026-11-24). The page **reopens where it was left**, Starred included (`starView` in localStorage); only a first visit, with nothing saved, opens on LE elk. It is a "★" button before the species buttons (first, at the far left) with a count and no "Starred" word (the owner's request, to save room; `aria-label`/`title` say "Starred hunts"). It replaces the filters and table with one list of every starred hunt across species (`starredHunts`, `renderStarred`).
  - **Columns:** species, hunt, tags, guaranteed, projected guaranteed and split, then one 2027-odds column **per hunter**, each at that hunter's points for the hunt's species. It has its own residency toggle.
  - **Actions:** clicking a row switches to that species, clears search and filters, and opens the hunt. The ★ unstars it.
  - **Mechanics:** `analyze()` reads drop-in rates through `curSpecies()`, so `renderStarred` sets `spOverride` while it analyzes each species' hunts. Stars are stored as `UT:<code>`.
- **Table:**
  - Columns: Hunt · 2026 tags · 2026 applicants · 2026 guaranteed at · 2026 split group · 2025 harvest success · [trend columns] · 2027 projected guaranteed · 2027 projected split · **<Name>'s 2027 odds (far right)**.
  - Every header carries its year.
  - **Trend columns** (Tag change, Point creep, 2026 vs projected) are **hidden by default** behind a "Show trend columns" link in the summary line, beside Copy link (moved out of the filter bar on 2026-11-25 to make room for the points-to-draw button). Turning it off clears their filters and sort.
  - Removed at the owner's request: the top group column and the average random-odds column.
  - Units are **grouped** (collapsible) when sorted by Hunt. Weapon buttons, search and the unit picker keep the grouping. Sorting by another column or a number filter makes the list flat.
  - **Points-to-draw slider** (owner's request, 2026-11-25): "2027 pts to draw", a two-handle range slider. On desktop it's a "Pts to draw · Any" button at the right end of the filter row (orange with the range once set) that drops the slider down in a small box with a Clear link; it closes on an outside click or Escape. The owner found a full row for the slider too big. On phones there's no button; the slider sits in the Filters fold, label above a full-width track. It *is* the projected-guaranteed column filter (`ui.filters.proj`), so the header filter, the chip and the `f=proj:min:max` link parameter all stay in sync. It runs from 0 to the species' highest projected guaranteed points, and a handle at either end means no limit. Random-only hunts drop out while it's set, and like any number filter it makes the list flat. Code: `renderPRange`/`prPaint`/`onPRange`.
  - **Season dates sort** (owner's request, 2026-11-25): a "· Season dates" button in the Hunt header (phones: "Season dates" in the Sort menu). Sort key `season`: earliest opening day, then unit name A–Z, then latest end date and hunt code. Hunts with no dates go last in either direction. The list is flat, and each row shows its dates in orange. Multi-season hunts are one row (one tag) with several windows. They show the whole span, first opening day to last closing day (e.g. Aug 15 – Nov 15), with no per-window list in the row (the detail view's season list already has it; the owner removed a row list and a "(+4 more)" note).
  - Every column has a **filter button**: min/max for numbers, a unit multi-select for Hunt.
  - The **header row is frozen**: the table scrolls inside its own pane.
  - The table must fit at **1,400 px** width. Check `.tbl-wrap` scrollWidth vs clientWidth after adding anything.
  - **Projections look different** (added 2026-11-24): the next-year projected guaranteed and split numbers are *italic* (`td.is-proj`, `th.is-proj`, column flag `proj:true`), with italic headers. The numbers are also **orange** (`--orange-bright`), on desktop and phones, because they're the ones the eye should catch first (owner, 2026-11-24). No dimmer color, no key in the summary line, no tooltip. The odds pill is also a next-year figure but keeps its colors; its header says "2027 odds".
  - **Phones (680 px and under) get cards, not the table** (added 2026-11-24). It's CSS only, on the same rows: every cell has a `k-<column>` class and, for the card's numbers, a `data-label` from the column's `short` label.
    - **Each card:** hunt name, code and dates across the top, star at the top right, then **every desktop column**: the four key numbers (tags, guaranteed, projected guaranteed, the active hunter's odds), a thin line, a smaller row (applicants, split, projected split, harvest: the split sits beside its projection, and the two projections stack in the third column, the owner's request), and, when "Trend columns" is on, a third row (tag change, point creep, vs projected). CSS `order` on the `k-*` cells arranges them; the DOM keeps table order. Tapping the card opens the full detail underneath. The owner asked for the hidden columns to be reachable on phones.
    - **Sorting and filters:** the header row is hidden, so a phone-only bar (`#mBar`, `renderMobileBar`, inside the folded Filters panel) has a Sort menu, a direction button and a "Filter a column" menu that opens the same popover.
    - The Starred list uses the same card layout, with one odds box per hunter.
    - **Numbers line up:** every label is clamped to exactly two lines, and every number, odds pill or "add points" sits in one 1.3rem line.
    - **Opened card:** the detail fills the card width with tighter tables. The share-drawn bars and their legend colors are hidden (the split-group key stays). Year-by-year cells don't wrap; the split's "(1 of 5)" sits under its number. Hunt facts put each label above its value. The desktop orange row marker is hidden and the whole card is tinted instead. Checked at 375 px in an iframe (headless Edge won't go below about 525 px).
    - **Folding sections in the opened card:** "draw by point level" and "year by year" are `<details class="dsec">` built by `dsec(key, title, inner)`. On phones they start **closed** and stay as toggled while the page is open (`ui.dsecOpen`); on desktop they're always open and a click on the heading is ignored.
    - **App suggestions on phones** stay 2x2 (icon, name, pitch clamped to four lines) instead of one column.
    - **Card extras (added 2026-11-24):**
      - A small "Close ▴" at the bottom of an opened card (`.d-close`, `data-close`) closes it and scrolls back to it.
      - The star's tap area is about 40 px; the look is unchanged.
      - A 3px left edge colored by the active hunter's odds (`data-odds` = `p-good`/`p-mid`/`p-bad` on the row): orange, faded orange, gray. The owner skipped "x pts short".
      - Unit headings put the counts on their own small line.
      - Starred cards get the same second row (applicants, split, projected split, harvest) via phone-only `td.m-only` cells; other hunters' odds sit in a row of their own.
      - **Pinned strip** (`#mPin`, `renderPin`): fixed under the nav once the species buttons scroll out of view, showing the species and "Hunter · 12 pts" (or "★ Starred"). Tapping it scrolls back up.
    - **Testing scroll in headless Edge:** the site sets `html{scroll-behavior:smooth}`, so use `window.scrollTo({top, behavior:"instant"})` in test scripts or nothing moves. The template's functions live inside an IIFE, so test scripts can't call them directly.
    - **Keep the card CSS scoped with `>`** (`table.main>tbody>tr.row>td`): the hunt detail has its own tables inside the row, and descendant selectors broke them.
- **Badges** come from DWR labels:
  - Management buck (rule R657-5-45: 3 points or less on at least one antler, eye guards don't count), Cactus buck, Premium, Restricted (restricted rifle: open or peep sights, no semi-auto, per R657-5-48), HAMSS, and bison Cow only / Hunter's choice.
  - **Bear method badges** (owner's request, 2026-11-25, `bear_notes()`), from DWR's 2025 black bear guidebook, pp. 42–47:
    - **Hounds:** spring and fall; dogs allowed, up to 16 in a pursuit, no bait.
    - **Bait:** summer; bait station registration required, no early baiting, no dogs. "The only bear season that allows bait is the summer limited-entry season."
    - **Hounds or bait:** multi-season; each season's rules apply while you hunt it.
    - **No hounds or bait:** the one spot-and-stalk hunt.
    - Re-check the guidebook each year: these rules come from it, not from the draw data. They are unchanged in the 2026 edition, pp. 73–80.
  - **Over-the-counter (harvest-objective) bear hunts** (owner's request, 2026-11-25, `apply_bear_ho()`): these are permits bought without drawing, good on a unit until its quota is met.
    - **History:** first built as an "OTC hunt on this unit" badge. The owner removed it the same day because 21 of the units have one. **Don't bring the badge back.**
    - **Now:** its own section, "Over-the-counter bear hunts" (`#otcWrap`, bear only), **above** "How the numbers are calculated" and in the same format. It's short, so it's always shown in full, with no Read more. (It was briefly an item inside "How the numbers are calculated"; the owner moved it out and dropped a "Didn't draw?" opener.) It gives the number of units, the fee ($93 R / $600 NR) and sale date (March 10), "good until the quota is taken", "no bait, most no dogs", and "not if you drew a limited-entry bear permit".
    - **Links:** DWR's live list, `BEAR_HO_STATUS_URL` = https://wildlife.utah.gov/bear/harvest (units, quota, harvest to date, remaining, open/closed, method, updated daily during the season; the guidebook's "wildlife.utah.gov/bearharvest" was a 404), and the guidebook's hunt tables.
    - **Source:** parsed from the "Harvest-objective hunts" table in DWR's combined black bear, cougar and furbearer guidebook. Its URL has no year (`BEAR_GUIDEBOOK_URL`); it's cached as `raw/utah_bear_guidebook_<year on cover>.pdf`. The 2026 edition has 21 units. `parse_bear_ho()` still reads each unit's quotas, dates and method (a two-season unit prints one date line above its row and one below), but only the summary in `sp.ho` reaches the page.
    - **Yearly:** the build reuses the saved guidebook. Use `--refresh`, or delete `raw/utah_bear_guidebook_*.pdf`, once DWR posts the next year's.
  - Explain notes can contain links: an item's third element `true` means its text is HTML, not escaped. `.assume a` styles them orange.
  - The cactus buck and HAMSS wording is plain-language, unconfirmed against DWR, and says to check the guidebook.
- **Hunt detail view:** shows the 2026 table by point level with 2027 estimates, the year-by-year table (5 draws plus the 2027 projection), each hunter's 2027 odds, the random-draw entry count, notes, season dates, harvest and the projection text.
- **Notes at the bottom:**
  - "How the numbers are calculated". Since 2026-11-25 it uses the **same format** as the projections notes (owner's request): `.assume-wrap.explain-wrap` with an orange left rule, small mono heading, `<p><b>Lead.</b> text</p>` paragraphs, and a faded preview with "Read more ↓". It replaced a boxed two-column `<details>` card. Both "Read more" buttons share one handler (`.assume-more`).
  - "About the 2027 projections", **collapsed by default** to a faded preview of its first few lines with a "Read more ↓" button (`.assume-wrap`). It covers the assumptions, the guaranteed = split + 1 example, and drop-in applicants with the per-bonus-tag rate table, examples and backtest. Below that, an **"All species" table** (added 2026-11-25 at the owner's request, `dropinAllSpecies`): every species' rates per 10 bonus tags at +1/+2/+3/+4+, the total, the backtest's average miss without → with drop-ins, and whether that species uses them. The species on screen is highlighted, and the residency follows the switch. It fits a 375 px phone (tightened padding, "+4+" header).
- **On the rest of the site:** Draw Odds is listed as the fifth app, **outside** the Sort → View → Track → Score workflow. See the root `CLAUDE.md`.
- **Advertising the paid apps** (added 2026-11-24). The page is free, and the owner wants it to show off the paid apps without being annoying. The owner chose three placements:
  1. **Maker row** (`.maker-strip`): one quiet row under the intro, "Check out these other useful apps:", then each app's icon and name as a link, then "See the apps →". The owner picked this icon row over a featured card or a dismissible bar.
  2. **Hunt detail suggestions** (`promoHtml` / `promoFor`): **all four apps** in a compact 2x2 grid (2x2 on phones too) at the bottom of a hunt's right-hand column, in Sort → View → Track → Score order, with one short line each worded for that species. The owner chose all four over a per-species pick.
     - The lead line is "Looks like you may draw this one. Get ready with:" when the active hunter's 2027 odds are 90% or better, otherwise "Getting ready for this hunt?".
     - **Only claim what each app supports:** Scorer covers elk, mule deer, whitetail, bighorn, pronghorn, bear and lion; Tracker covers elk, mule deer, whitetail, bighorn and bear; Detector identifies elk and deer.
     - Where an app doesn't cover the hunt's species, its line uses generic wording that names no species (Scorer lists the species it does cover). Recheck this if an app adds species.
  3. **"After the draw" section** (`.after-draw`): four cards in Sort → View → Track → Score order with the `apps.html` verbs, a one-line pitch and the price. **Prices are duplicated here**, so update them when a product page's price changes.
  - **Declined:** a pop-up (annoying, and it lands before the tool has given anything), a sidebar (the table needs the full width), and a "you'll draw" toast (held in reserve).
  - Icons are the 64px `img/menu-*.png` used by the nav dropdown. None of this shows when printing.
- **Click counters to the apps** (built 2026-11-24). Every app link on the page carries `data-ref="<app>:<placement>"`: the top row (`top`, including "See the apps" as app `apps`), the hunt-detail grid (`detail`) and the After the draw cards (`after`).
  - **How it records:** one document click listener at the end of the template calls `dlCount("referrals_drawodds", {app, placement})` from the site's `downloads.js` (so the key lives in one place), with `keepalive` because these links navigate in the same tab.
  - **The table:** `referrals_drawodds(id, created_at, app, placement)`, with check constraints on both values. Anyone may insert; only the admin may read. `tools/draw-odds/referrals_drawodds.sql` creates it and copies the admin read rule from the `downloads` table, so no email is in the repo. The owner **ran it on 2026-11-24**, so the table exists. If it's ever recreated, run the same file; until a table exists the inserts fail silently and nothing breaks.
  - **Where to see counts:** `license-admin.html`, **Statistics** tab, row "Draw Odds > app clicks" (one all-time box per app), which links to `download-log.html`, tab "Draw Odds → apps": a table by app page × placement (all rows are loaded, so it's a true total), plus every click.
  - **Disclosure:** the sources line at the bottom of the page says hunters and points stay in the browser and that app-link clicks are counted anonymously. Adding a new app link means adding a `data-ref`, and a new app or placement value means changing the table's check constraint.
  - **Testing:** over `file://` the insert fails on CORS (harmless). Over `http://localhost` it writes real rows. To test the tagging, stub `window.fetch` in a temp copy.
- **Tag-number note:** "2027 tag numbers aren't out yet, so projections use 2026 tags" (or "Projections use the released 2027 tag numbers") is at the **bottom**, starting the sources line. The owner moved it out of the intro.
- **Order at the top:** intro, app icon row, **"Your points" panel**, then the species buttons (Starred first), then the filter bar. The owner moved the points panel above the species buttons.
- **Filter bar** (restyled 2026-11-24): no panel box and no field labels, just one compact row of buttons in the species-bar style (transparent, thin border, orange border and tint when on): weapon buttons, a Resident/Nonres pair, a search box, and three toggle buttons ("Within 1 pt", "Starred only", "Trend columns", checkboxes inside `label.tog`, lit with `:has(input:checked)`). At 1,400 px it fits **on one line for every species** (tightened 2026-11-24), with the **search box first, at the far left** (`order:-3`), so it's the first thing seen (the owner's request). Below about 1,300 px it wraps for LE elk and LE deer, which have the most weapon buttons. On phones the search box still comes first, beside the Filters button. Labels live in `aria-label`s.
- **Species buttons fit on one line at 1,400 px** (tightened 2026-11-24: 0.78rem side padding, 0.4rem gap). Below about 1,300 px they wrap.
- **Phone top of page** (680 px and under, added 2026-11-24), to cut what sat above the first hunt from about 14 rows to 4:
  - **Hunter panel folds to one line:** the hunter buttons plus a toggle (`#hToggle`) reading "12 PTS · EDIT" or, in orange, "ADD POINTS · EDIT" ("Edit" because rename and delete are inside too). Adding a hunter opens it so the new one can be named. It opens the name and points (`#hunterMore`). Open/closed is remembered (`hunterOpen`). Desktop always shows the full panel.
  - **Summary line shrinks** to "145 hunts in 28 units · 3,051 tags · 50,869 applicants"; the draw-type line and the "enter points" prompt are hidden (`.d-only`).
  - **Species buttons are one swipeable row** with a fade at the right edge until scrolled to the end (`.at-end`); `showCurrentSpecies()` keeps the selected one in view.
  - **Filters fold behind a "Filters" button** beside the search box, with a count of what's on ("Filters · 2": weapons, the two toggles and column filters). The open panel holds the weapon buttons, residency, toggles, and the Sort / Filter-a-column bar (`#mBar`, moved inside `.controls`).
- **Desktop extras (added 2026-11-24):**
  - **Shareable link** (`writeURL` after every render, `readURL` on load): the address carries the view, e.g. `?sp=le-elk&res=N&q=manti&w=Archery,Rifle&run=1&trends=1&sort=proj:-1&f=guar:5:10&u=Manti|Boulder&h=EB3142` (`sp=starred` for the Starred list). A link wins over what the browser saved. **Hunters, points and "Starred only" are never in it.** "Copy link" buttons sit in the summary line and the Starred list (clipboard needs https, so it only works on the live site).
  - **Point creep chart** (`creepChart`) at the top of the year-by-year section: guaranteed points per draw, then a dashed orange line to next year's projection. Inline SVG, theme colors via CSS vars.
  - **Odds edge on desktop rows**: the same orange / faded / gray left edge as the phone cards, on the row's first cell (`tr.row[data-odds]`).
  - **"/" jumps to the search box** from anywhere outside a text field.
  - Done from the owner's list; "all hunters' odds in the table", a "best odds" panel and CSV download were offered and skipped for now.
- **Copy voice:** plain, concrete, and honest about limitations, like the website.

## Yearly / seasonal tasks

- **Spring (DWR approves permit numbers):** fill in `res_2027` and `nonres_2027` in `data/draw-odds/utah-tags-2027.csv`, then rebuild, optionally with `--tags-source <url>`.
- **After the 2027 draw (late May/June):** run `python tools/draw-odds/build_utah.py --year 2027 --harvest-year 2026 --harvest-url <newest harvest PDF>`, then commit and push.
  - **Don't add `--refresh`**, and don't delete `data/draw-odds/raw/utah_2026_*.json`.
  - **Why:** DWR stopped making odds PDFs in 2026 (there is no `26_bg-odds.pdf`), and utahdraws only serves the current year. So the cached 2026 JSON is the **only** record of the 2026 draw.
  - **How it's used:** `history_from_json()` reads it automatically for that year. Tested: 478 of 478 hunts identical.
  - **Also do the same each year after:** keep each year's `utah_<year>_*.json`.
  - The history window moves to 2023–2026, the drop-ins are refit, and 2022's files are pruned automatically (they stay in git history). To force fresh current-year data, delete just `utah_2027_*.json` instead of using `--refresh`.
  - Also update the "2026"/"2027" wording on `apps.html` / `index.html` if any of it names years. It currently doesn't.
  - **Bear and turkey harvest:** bump the years in `SPECIES_HARVEST` once DWR posts the newer reports: bear to the newest `<yy>_black_bear_report.pdf` (2026's is likely out by spring 2027), turkey to the newest upland report (`2026-27.pdf` has spring 2027). Bear and turkey draw history needs nothing extra: 2026 comes from the cached `utah_2026_1.json` / `_3.json` like the big game types.

## Testing approach used

There's no test suite. Checks are done by:
- Extracting the JS analysis functions from `template.html` with Node (split on the `// ---------- last year's draw ----------` and `// ---------- columns, sorting, filtering ----------` markers) and running them against `data/draw-odds/utah-2026.json`.
- Headless Edge (`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe --headless=new`):
  - `--screenshot` for visuals and `--dump-dom` with an injected script for measurements.
  - Seed localStorage with a `<script>` injected before `const STATES` in a temp copy (e.g. `_t.html` in the repo root, so `style.css` resolves), then delete the temp file.
  - Headless enforces a minimum width of about 525 px. To see a real phone width, load the temp page in an `<iframe style="width:375px">` from a second temp file and screenshot that.
  - To look at part of the page, hide the elements before it in the injected script (scrolling a screenshot is unreliable); see the scroll note under "Phones" above.
- The owner's spreadsheets may be open in Excel (file locked). Copy to a scratch folder before reading with openpyxl.

## Colorado (in progress, started 2026-11-25)

The owner's decisions:
- Species: elk, deer, pronghorn, moose, bighorn (Rocky Mountain and desert), mountain goat, bear.
- Hunts: **antlered or either-sex only** (sex letter M or E); youth-only (K) hunts are left out.
- Show **all valid units** for multi-unit hunt codes.
- Note when a tag was **available to draw as a 2nd choice**.
- **Filters** to hide private-land-only (P) and Ranching for Wildlife (W/J) hunts.
- The large PDFs stay **out of the repo**.
- Harvest is added after the draw data works.

**Stage 1, `tools/draw-odds/build_colorado.py` (written):**
- **Links:** finds recap links on CPW's statistics pages (cpw.widen.net shares, `discover()`).
- **Storage:** downloads PDFs to `C:\Users\hayden.j\OneDrive\Documents\Hunting\DrawOddsData\colorado\` and writes parsed JSON to `data/draw-odds/raw/colorado_<species>_<year>_<recap|drawnout>.json`, `colorado_w2_units_2026.json` and `colorado_sources.json`.
- **Recaps:** 2022, 2023, 2025 and 2026 for every species, plus desert bighorn 2024. CPW posts no 2024 recap for the others, so `parse_drawnout` fetches the "Drawn Out At" report only where a year has no recap.
- **Recap parser:** checked by `verify_recap` against CPW's own Total Choice 1 lines. 2026 elk: 1,039 codes, 0 mismatches. Per hunt it keeps the quota; post-draw # drawn (adult R/N, youth R/N, landowner); hybrid licenses drawn; the nonresident cap; first-choice applicants and draws by point level; and totals by choice 1–4 (choice 2+ draws mean a 2nd-choice tag).
- **Result of the first full run (2026-11-25):** 10,616 hunt tables across 7 species × 4–5 years, **0 parse errors**. 89 minutes, mostly the large elk and deer PDFs; parsed JSON is cached, so reruns only redo what's asked (`--only <species> --year <year> --reparse`). Layout variants the parser handles:
  - **Old vs new layout:** 2022 (capitalized headers, numbers on label lines) vs 2026.
  - **Letter units:** goat and sheep codes use letter units (`GEG01O1A`, `SMS03O1R`).
  - **Weighted species:** moose, goat and Rocky Mountain bighorn have two key columns, preference points (0–3) plus weighted points. Their rows are keyed `"3w24"`, and the species decides which row pattern applies (`WEIGHTED`), because a 1-point weighted row looks like a choice-labelled plain row.
  - **Combined hunts:** 2022 has several codes sharing one quota and table. They're keyed `"EF003O2R+EF003O3R"` with `shared: [...]`.
  - **CPW's extra-applicant quirk:** 41 hunts, all sheep, moose and goat plus 1 pronghorn. CPW's total counts 1–6 more applicants than its point rows show, and the "drew" columns always match. It was checked by hand (SMS06O1A 2026: rows 28, total 29). `verify_recap()` lists these separately, not as errors.
  - **Retries:** the first run died on a DNS failure for cpw.widen.net, so `get()` now retries 4 times with back-off.
- **Valid units:** from CPW **Chapter W-2** (as approved May 2026) via pdfplumber `extract_tables()`. The merged unit cell carries down a group of code rows and across pages. All 422 non-RFW antlered/either-sex elk codes get units, including CPW's qualifiers ("82 public lands only"). Ranching for Wildlife codes aren't in W-2, so they show the code's GMU plus a badge.

**Hunt codes** (2026 brochure p. 20) read species, sex, GMU, season, method:
- **Species:** E elk, D deer, A pronghorn, M moose, B bear (sheep and goat codes start with S and G).
- **Sex:** M male, F female, E either.
- **Season:** O1–O6 regular seasons; P private land only; E early; L late; K youth only; S special/split; U unlimited; V1 nonresident only; W or J Ranching for Wildlife (residents only).
- **Method:** A archery, M muzzleloader, R rifle.

**Draw systems** (CPW primary draw page; 2026 brochure pp. 13–19):
- **Elk, deer, pronghorn, bear:** preference points (top points first). Nonresident caps: 20% on codes that took 6+ resident points (3-year average with a lag), 25% otherwise (CPW 2026 big game brochure p. 14; was wrongly noted as 35% until 2026-12-05). No cap on private-land-only and Ranching for Wildlife. The cap only binds while residents want the licenses, so leftover hunts can have more nonresident than resident draws (EE080O1A: 1,461 vs 447).
- **Hybrid draw:** on codes that took 10+ resident points the year before and have 5+ licenses, up to 20% go to a random draw among first-choice applicants with 5+ points who applied individually.
- **Moose, Rocky Mountain bighorn, goat:** need 3 points to enter, then **weighted** points. The random application number is divided by (weighted points + 1); lowest numbers win.
- **Desert bighorn:** pure random, no points.
- **Coming:** from 2028 Colorado replaces the hybrid draw with a split draw.

**Stage 2 (written 2026-11-25/26), `build_colorado.py --assemble`:**
- **Output:** `data/draw-odds/co-2026.json` in Utah's shape (rows `[pts, apps, drew, drew by preference]`, quotas `[tags, preference tags, random tags]`), plus a local preview `_preview-colorado.html` (gitignored, via `build_utah.build_preview`).
- **Odds:** the species field `rand` picks the random rule in the template's `drawModel` (`RAND`):
  - `hybrid`: flat chance for 5+ points;
  - `weighted`: chance proportional to points − 2 for 3+ (points = 3 preference + weighted);
  - `flat`: everyone the same;
  - `utah` (default): points + 1, exponential.

  Utah's odds were compared before and after and are identical.
- **2024:** CPW's full 2024 recaps are named `2024-primary-<species>-post-draw-report` (no "recap"); `discover()` finds them now. The "Drawn Out At" record (`out` in `h.hist[y]`, guaranteed and split only, no applicants) is the fallback when a year has no recap; the year-by-year table, creep chart and trend columns handle both.
- **Season dates** (`season_dates()`, cached `raw/colorado_dates_2026.json`):
  - **Sources:** CPW's 2026 big game brochure and 2026 sheep and goat brochure (state library copies in PDF_DIR): row dates ("Oct. 14–18 Cow E-F-018-O1-R") and table-title dates ("Archery — … — Season Dates: Sept. 2–30").
  - **Title dates:** apply only to codes of the same weapon. A muzzleloader code printed on an archery page once got archery dates.
  - **Standard dates:** codes without a readable date get their species/season/weapon's most common dates, only where ≥ 80% of ≥ 3 dated codes agree (`stdDates`, said on the page). RFW, sheep, goat and some private-land seasons vary, so they get none.
  - **Second pass (2026-12-02):** pypdfium2's text fills what pdfplumber scrambles (bear 5th-season windows, goat "Weekdays only", RFW first windows); see the second review below. Delete the cache to re-read.
  - **Coverage:** 1,506 of 1,533 hunts (98%) have dates, 54 of them standard.
- **Harvest** (`hunt_harvest()`, cached `raw/colorado_<species>_harvest_2023.json`):
  - **Source:** CPW's newest harvest survey is **2023**. It's by game management unit and season, not hunt code.
  - **Per hunt:** the season's table, summed over the hunt's valid units. Antlered harvest is used for antlered hunts, total harvest for either-sex; moose, sheep and goat use their single all-seasons table. All license types in those units are mixed in, and the page says so.
  - **Layout quirks:** some deer percent-success pages number every row ("33 22 12 14 87" = row 33, unit 22), so each table type has a known column count (6 for percent-success, 7 for recreation-days). Withheld small samples ("su5m") are skipped.
  - **Bear:** CPW's bear report has no hunter counts, so bear has no success rate.

**Done as of 2026-11-26:**
- Stage 1 for every species.
- The odds model for all three draw types, checked against 2026.
- `co-2026.json`.
- The page:
  - Species keys are plain (`elk`): saved points are stored per state (`CO:elk`), so they can't clash with Utah's.
  - Hunt names read "Unit 41 · 1st rifle", with all valid units under them.
  - "Hide private land" and "Hide RFW" toggles.
  - Badges: Private land only, Ranching for Wildlife, Nonresident only, 2nd choice.
  - Colorado wording in the notes.
- 2024 history, season dates and harvest.

**Full verification (2026-11-27/28; the owner wants the whole Colorado build at 100% before go-live):**
- **Fixed, not committed yet: points-only table merge.** Each recap ends with CPW's statewide "preference points only" table (`EP99999P`, `DP99999P`, ...). The parser's `CODE` pattern didn't match it, so it was merged into the last real hunt (35 hunt-years; on the page EM851O4R, DM951P5R, AM951O1R, MM551O1X, SMS80O1R, BE851O5R). `parse_recap` now starts a hunt on `START` (`^[A-Z]{2}[A-Z0-9]{5}[A-Z]$`), and `verify_recap` also flags a hunt whose adult post-draw drawn count ≠ the sum of choice 1–4 drew. All 40 recaps were re-parsed; only those hunts changed and all pass. `co-2026.json` still needs `--assemble`.
- **Fixed 2026-11-28/30 (uncommitted until the owner approves):**
  1. **Hybrid quota.** Assembly used to count every draw below the 90% split as hybrid, even on hunts CPW didn't put in the hybrid draw (elk 66 hunts / 2,275 tags, deer 66 / 902, pronghorn 11 / 220, bear 2 / 9). Now `set_hybrid()` uses CPW's own per-hunt count (`hybrid` = [max %, count]; none = 0), adults only = min(CPW, below-split draws at 5+ points), split R/N and over point levels by those draws. Quota = [tags, draws at/above the split, hybrid]; other below-split draws (likely group applications; CPW doesn't say) are in neither part, so the parts can sum to less than tags. Result: random tags elk 2,395 → 115 (CPW 123 incl. youth), deer 970 → 67 (70), pronghorn 316 → 61 (61), bear 9 → 1 (1); no non-hybrid hunt gets random tags. Counting those group draws as by-points instead was tried and rejected: it dropped guaranteed reproduction from 430 to 365 of 449 elk hunts.
  2. **W-2 units on 21 hunts.** The PDF lacks a border on some groups (deer 62, 70; elk 61), so pdfplumber gives those rows no unit cell. `parse_w2_units` now uses `find_tables()` cell boxes and reads the unit column's text over an uncovered span; it also accepts "That portion…/Those portions…" (11 wilderness deer hunts). Re-parse changed exactly those codes (plus antlerless twins). `unit_tokens` skips elevations ("10,000 feet") for harvest.
  3. **Sheep/goat units** from the sheep and goat brochure: `parse_sg_units()` (word positions; nearest unit list to the left within 40 pt containing the code's unit), cached `raw/colorado_sg_units_2026.json`, 16 codes, checked by hand. Letter units now print as CPW does ("Unit S1", not "S01"). MM025G1X (1 license, 1 applicant) is in neither W-2 nor the brochure, so it stays unit 25 with no dates.
  4. **Moose season choice (X):** `_ROW3` reads the three windows; 48 of 49 X hunts (all but MM025G1X) show archery Sept 12–30, muzzleloader Sept 12–20, rifle Oct 1–14. Date cache entries for those are `[[s,e],[s,e],[s,e]]`.
  5. **Page:** a residency with 0 tags (`a.noTags`, `m.noTags`) shows "no tags for nonresidents" instead of a guaranteed level (53 Colorado rows, 0 Utah); hybrid gets its own random-only label; "Within 1 pt" and "Pts to draw" are hidden and not applied on weighted/flat species; "0 of 0" → `Math.max(m.n, m.k, 1)`; units sort naturally (Unit 2 before Unit 10; this was wrong for every Colorado species); deer's controls fit one line at 1,400 px ("Hide private", search box min 96 px).
- **Model reproduction (2026 pool + 2026 licenses through `drawModel`):** guaranteed reproduced exactly on elk 430/449 (15 off by 1), deer 684/716 (27), pronghorn 208/219 (7), bear 87/89 (2). Weighted species by band are within a few draws except goat's top band (x16+: 19 drew, model 28) — small numbers, left as is. Desert bighorn exact.
- **Before/after:** Utah identical on every hunt, residency and point level (0 changes). Colorado guaranteed/projected changed only on the 6 points-only merge hunts and the 53 no-tags rows; odds changed below the split where false hybrid odds were removed.
- **Verified OK:** parser totals for every species and year; quota = drawn + balance; rows and quotas match CPW; filtering (cow/doe, youth out; moose "combined" codes are cow hunts); weighted-species mismatches are the known CPW quirk; harvest 14 of 14 hand checks; dates 29 of 30 (the miss is item 4); page has no JS errors or NaN and fits 1,400 px.
- **Projection backtest (2026-11-30, after go-live push f87316e):** project year Y from Y−1 (nextPool + drop-ins + drawModel with Y's real split), years 2023–2026, **only hunts competitive both years** (not all-drew, not random-only). Script was the scratchpad `cobacktest.js`; it reproduces the build's `fit_dropins` numbers when given the build's broad sample, so JS and Python agree.

  | Colorado | Exact | Within 1 | Avg miss | Bias (actual − proj) | "Same as last year" avg miss |
  |---|---|---|---|---|---|
  | Elk | 45% | 80% | 0.96 | +0.53 | 0.98 |
  | Deer | 49% | 82% | 0.88 | +0.46 | 0.78 |
  | Pronghorn | 45% | 80% | 1.02 | +0.41 | 1.05 |
  | Bear | 64% | 95% | 0.44 | +0.12 | 0.33 |

  - Elk by residency: residents avg miss 0.69, bias +0.26; **nonresidents 1.25, bias +0.82**.
  - Utah on the same test: bias ≈ 0 for elk/deer, and the model beats "same as last year" on nearly every species (LE elk 1.14 vs 1.18, moose 0.24 vs 0.83).
  - **So Colorado projections run about half a point low (optimistic), mostly for nonresidents, and for deer and bear don't beat last year's number.** Not fixed yet; options offered to the owner.
  - **Refit experiment (2026-12-01, scratchpad `refit.py`, leave-one-year-out, scored on hunts competitive the year before):** fitting the drop-in rates on competitive hunts only changes almost nothing (rates elk R 0.22 → 0.22, N 0.36 → 0.40; avg miss −0.00 to −0.03), because `fit_dropins` already skips samples with no projected split. Weighting every hunt equally: mixed. A flat-per-hunt + per-tag (affine) fit: worse everywhere. **Blend** = round((model + last year's guaranteed) / 2): best for elk N 1.29 → 1.16, deer N 1.14 → 1.02, pronghorn N 1.48 → 1.29, pronghorn R 0.82 → 0.78, elk R 0.71 → 0.70; deer R and bear R do best with last year's level alone (0.58, 0.35); bear N best plain (0.49). Not applied; owner deciding.
  - **Why low (2026-12-01, scratchpad `diagnose.py`):** applicants in year Y vs the plain projection from Y−1, by offset from the projected split:
    - **At and below the split only ~82–93% come back** (nonresidents ~82–86%); the model assumes 100%.
    - **Above it, far more show up than projected:** about 3× at +2, 5–6× at +3, 8–11× at +5 and up (elk N: 13.6 extra applicants per hunt-year).
    - **The jumper count tracks demand more than tags:** it correlates with last year's misses near the split at 0.52–0.72, against 0.36–0.58 for tags. Last year's 2nd–4th choice applicants are no better a predictor than total applicants.
    - **Growth:** statewide nonresident elk first-choice applicants went 31,310 (2024) → 43,546 (2026), +39%, and 10+ point holders +30%; resident elk 10+ point holders +24%.
    - **Nonresidents** have few licenses per hunt (the 20/25% cap), so the same jumpers move the level more.
  - **Option A tested (2026-12-01): jumpers sized by demand instead of by-points tags — rejected.** Two measures: returning applicants at/above projected split − 2 ("near"), and last year's total applicants ("apps"). Both cut the bias but raised the average miss nearly everywhere (elk R 0.71 → 0.75 / 0.92, elk N 1.29 → 1.36 / 1.48, pronghorn R 0.82 → 0.88 / 1.00, pronghorn N 1.48 → 1.55 / 1.53; deer N 1.14 → 1.16 / 1.15). Jumpers vary a lot hunt to hunt, so sizing them up on busy hunts overshoots as often as it fixes. "Same as last year" doing well suggests the flow is hunt-specific and persistent.
  - **Option E tested (2026-12-01, scratchpad `refit_e.py`): per-hunt jumper history** — each hunt's own extra applicants per by-points tag in its training years, shrunk toward the species rate with weight K tags. Strict forecast (earlier years only, scored 2024–2026), K = 10, average miss now → E (same as last year):
    - Elk R 0.69 → 0.66 (0.77); elk N 1.32 → 1.21 (1.36). Best of all three for elk.
    - Pronghorn R 0.82 → 0.81 (0.90); pronghorn N 1.57 → 1.50 (1.39).
    - Deer R 0.64 → 0.63 (0.59); deer N 1.18 → 1.15 (1.08).
    - Bear R 0.56 → 0.51 (0.34); bear N 0.61 → 0.61 (no-jumper model 0.51).
    - Bias roughly halves (elk N +0.82 → +0.58). K between 5 and 25 all similar; K = 0 (no shrink) worse. Not applied yet.
  - **E + B and D tested (2026-12-01, scratchpad `refit_eb.py`, strict forecast):** a return rate for unsuccessful applicants (fixed 0.8–0.95 or fitted; fitted values ~0.77–0.88, bear N ~0.53) on top of E changes the average miss by ±0.03 for elk, deer and pronghorn and makes nonresident deer/pronghorn slightly worse; only bear gains (R 0.51 → 0.47, N 0.61 → 0.48 with the fitted rate), still behind last year's level (0.34) or the plain model (0.51). D (adding the average yearly climb, rounded, to last year's level or to E) gave no gain: the average climb rounds to 0 for most, and adding a whole point to every hunt overshoots as often as it fixes (pronghorn N 1.39 → 1.49). **Conclusion:** the remaining error is per-hunt noise, not a fixable bias. Best: E (K = 10, no return rate) for elk R/N and pronghorn R; last year's level is best for deer R/N, pronghorn N and bear R; plain model for bear N.
  - **Built 2026-12-01, pushed live in commit b860c0e (Colorado still "building"): per-species projection method for Colorado.**
    - **Build:** `choose_projection()` in build_colorado.py (after `fit_dropins`) scores four methods per preference species × residency by the strict forecast and keeps the lowest average miss: `species` (one jumper rate per by-points tag), `E` (hunt's own jumpers, `PROJ_K` = 10), `last` (this year's guaranteed carried forward), `plain`. It writes `sp.proj[res] = {method, d, mae, bias, n, years}` and, for E, `h.jd[res]` per hunt. It reruns every build, so the choice follows new draws.
    - **2026 picks:** elk R/N and pronghorn R → E; deer R/N, pronghorn N, bear R → last; bear N → plain. (Changed 2026-12-02 with CPW's cut-off rule; see the second review below.) Moose, sheep and goat have no guaranteed level and aren't affected.
    - **Page:** `projectModel()` (used by `analyze()` and `trend()`) applies the method. `jumperRates()` gives `h.jd` or `sp.proj.d`; Utah (no `sp.proj`) keeps `dropinFor()`. For `last`, `toTarget()` reshapes the projected pool so the by-points tags run out one point below the target, with the split group drawing last year's share (clamped 10–90%), then checks `drawModel` lands exactly on it; otherwise the plain projection stays. It's skipped when 2027 tags are loaded and differ from 2026's by-points tags. All 854 eligible Colorado rows land exactly.
    - **Text:** the detail's projection text says which method; the "vs projected" tooltip says when it's last year's level; Colorado's notes replace the drop-in section with `coProjSummary`/`coProjAll` (method descriptions plus every species' average miss per method, the one used highlighted).
    - **Checks:** Utah's projections, odds and trend identical on all 987 rows (dumped by the scratchpad `dump.js` and compared with `cmpdump.js` against HEAD).
  - **Split-rule fix (2026-12-01):** for preference draws, when no point level reached 90% drawn, the split fell back to the top level even if that level drew nobody (one odd top applicant, likely a group). Now the split is the highest level where anyone drew. Fixed in JS `analyze()`, Python `_actual_guar()` and `split_index()` (so the license split and hybrid count follow). It affects 33 Colorado hunt-years and no Utah ones. The 2026 guaranteed changed on 3 rows: AM004W1R R 26 → 24, AM101O1R R 7 → 6, AM081O1A N 9 → 7. Pronghorn reproduction went 208 → 210 of 219.
  - **By license count** (Colorado, same test): 1 license avg miss elk 1.62, deer 2.50, pronghorn 1.83 (within 1 point only 50–74%); 2–3 licenses 1.46–1.88; 4+ licenses 0.73–0.90. Utah never has a guaranteed level on 1-tag hunts (the single tag goes to the random draw).
  - **"1 tag" flag (2026-11-30, owner's request):** `oneTagNote(a)` in the template. When next year's tags for the shown residency = 1 and the projection has a points-based guaranteed (not random-only, no-tags or all-draw), the hunt gets a "1 tag" badge and the projected guaranteed cell reads "points · volatile" (table and starred view), both with a tooltip. The detail's projection text adds the same sentence, and the Colorado Badges note explains it. Colorado-only numbers in the tooltip. 77 Colorado rows (elk 3 R / 15 N, deer 11 / 15, pronghorn 6 / 25, bear 0 / 2), 0 in Utah.
  - The build's printed backtest (and the page's notes) use the broad sample including all-drew hunts, which looks better (elk R avg miss 0.52) than competitive hunts really are.
- **Second review (2026-12-02; independent code review + a 25-hunt check against CPW's PDFs with a from-scratch extractor).** Every applicant/draw count, license total, hybrid count, unit (9/9) and harvest figure (8/8) checked matched CPW. Fixed:
  1. **100% odds in a gap below guaranteed.** When the by-points tags ran out exactly at a level with empty levels below it, `oddsAt` returned 100% for every point total above the split. Now 100% only at or above `guarPts`; the gap gets the random/hybrid chance. 3 Colorado and 17 Utah rows (e.g. DM851O1R N, 16–21 pts; Utah EB3020 N).
  2. **Desert bighorn 2027 odds were halved.** `nextPool` gave a no-points species a "+1 point" returning group plus the same number of new applicants (2× the pool). For `rand: "flat"` the pool is now this year's applicants.
  3. **`choose_projection` counted by-points tags differently from the page** (included below-split group draws). Now the draws at/above the split, as the page's quota does; "last" is only scored where the year before had draws.
  4. **Split = guaranteed when the top group uses every tag (owner's rule).** If a level's group drew all of the last tags and nobody below drew by points, that level is the split ("22 pts, 10 of 10 drew") and equals guaranteed, instead of the empty level below. `a.exact` / `m.exact`; `a.splitShare` keeps the old share for `toTarget`. Guaranteed and odds unchanged; split cells changed on 288 + 13 Colorado and 234 + 56 Utah rows.
  5. **CPW's cut-off rule on hunts with no hybrid draw (owner approved).** The 90% rule matched CPW's 2024 "drawn out at" report on 92% of non-hybrid hunt-rows and **0 of 104** where most draws fell below its split (e.g. EM007O1R N 2026: 21 of 65 drew at 0 points, but split 4, 2 of 69 licenses by points, 0% odds at 0–4). Misses above CPW's level are group applications (a group draws at its lowest member's points). Now hunt-years with no CPW hybrid count get `cpwCut` (on `h` and `h.hist[y]`) and use the lowest level drawn: Python `split_index(rows, cpw=True)` (so `set_hybrid`'s below-split count is 0 and all tags are by points), `choose_projection` (via build_utah's "bonus" branch, which is that rule when by-points = all draws), JS `analyze()` (`system === "bonus" || h.cpwCut`, also passed in `pastDraw`, `trend` and the year-by-year table). Hybrid hunt-years keep the 90% rule (86% vs 47% for lowest-level). Result: 2024 page guaranteed = CPW on 2,195 of 2,220 non-hybrid rows (99%) and 102 of 118 hybrid; page vs build agree on 11,915 hunt-years; about 270 of 2026's guaranteed values changed (most by 1, both directions). Backtest average miss improved: elk N 1.02 → 0.85, deer N 1.05 → 0.86, bear N 0.39 → 0.31; picks now elk R last, elk N E, deer R/N last, pronghorn R E, pronghorn N last, bear R/N last.
  6. **Season dates.** A second pass over pypdfium2's text (pdfplumber scrambles stacked dates and rotated ranch names): bear 5th-season codes get all 4 windows (Oct 14–18, Oct 24–Nov 1, Nov 7–15, Nov 18–22; 21 hunts); goat "Weekdays only" units (G7, G10, G16) and Ranching for Wildlife first windows are read; a 3–4-window run counts only if it isn't part of a longer run (plains deer X tables stack six dates); windows ending before they start are dropped. 410 page hunts now carry their own brochure dates (284 same as the old standard guess, 15 corrected, 111 previously undated). RFW **second** windows are not read: pdfium's order in those tables produced nonsense (Dec 12 – Dec 1). About 27 hunts still have no dates.
  - **Checks:** Utah's guaranteed, projections and trend identical (only the split display and gap odds changed); Colorado invariants clean (scratchpad `invariants.js`, updated for split = guaranteed); headless Edge: no JS errors or NaN, every species fits 1,400 px.
  - **Fixed 2026-12-03:** the detail's point-level table for weighted (moose, Rocky bighorn, goat) and flat (desert bighorn) species has one "Drew" column, random-colored bars and a "Drew in the weighted random draw (3+ points)" / "Drew in the random draw" legend, instead of "Bonus drew / Random drew" (`allRandom`/`twoCol` in `detailHtml`). Utah unchanged.
  - **Fixed 2026-12-03 (owner picked option 2 of 3): tags but no 1st-choice applicants.** 29 Colorado rows (elk 9, deer 16, pronghorn 2, bear 2; 20 nonresident; 12 private-land-only; all with the "2nd choice" badge) and 4 Utah nonresident rows (LE deer DB1101, DB1103, DB1107; bear BR7211) used to show "—" everywhere. Now `analyze()` sets `a.noFirst` with `guarPts = 0`: the 2026 guaranteed cell reads "0 · no 1st choice" (a 1st-choice application at any points would have drawn); projected guaranteed and odds read "not projected" (no pool to project from; one hunter switching would change it), all with a tooltip (`noFirstText`). The detail's point-level section says so in a sentence, and the year-by-year row shows the tags and 0. Only rows with the "2nd choice" badge (`a.second`, Colorado) say the tags went to 2nd-or-later choices; Utah's data doesn't say. Rejected: projecting 2027 at 0 pts / ~100% odds with a volatile flag (too strong a claim on 1–3-tag hunts that had first-choice applicants in earlier years). "Within 1 pt" leaves them out.
- **Third round (edited 2026-12-04; a restart interrupted it, rebuilt and checked 2026-12-05, pushed live in commit 802e645 with Colorado still `"building": true` at the owner's request):**
  1. **CPW's printed cut-off on hybrid hunts.** `parse_cutoffs()` reads each recap's "Drawn Out At" box as a table (adult Res/NonRes; columns 1–2 in 2026, 3–4 in 2022–2025) into `raw/colorado_<species>_<year>_cutoff.json` (elk, deer, pronghorn, bear). `apply_cutoff()` then marks draws at or above the cut-off as by points (`r[3]`) and below-cut draws at 5+ points as hybrid (capped at CPW's count), and the hunt-year gets `cpwCut`. It falls back to `set_hybrid`'s 90% rule only when neither residency prints a point level ("Choice 2", "None Drawn" and so on). This fixed 11 hunts where the 90% rule missed CPW's level. Check: all 1,665 2026 rows with a printed point cut-off have their lowest by-points level equal to CPW's (scratchpad `chk_cut.py`).
  2. **"Last year's level" never adds applicants (owner's rule, 2026-12-04: show the data we have).** `toTarget()` only thins the group at or above the target. With nobody at the split level, or too few to use the tags, it returns null and the plain projection shows. `projectModel()` fits the pool under last year's by-points tags (`ref.bonusTags`) and then draws with next year's, so more tags can never raise the result. The `sameTags` argument is gone.
  3. **View settings per state** (`vstore`): species, the Starred tab, Starred only and the Hide toggles are stored as `CO:…` / `UT:…`, so one page's Starred tab no longer opens the other on an empty list. Utah falls back to the old unprefixed keys. Hunters, points, stars and residency stay shared.
  4. **Labels:** X hunts read "Season choice" (CPW's term), not "Any method". `G` season = "Fire-affected". Private-land P1–P6 lose the ordinal, since the number isn't a season.
  5. **Copy:** Colorado's notes cover the nonresident caps (20% / 25%, a rolling three-year average; none on private-land-only or Ranching for Wildlife), moose and sheep/goat nonresident shares, separate notes for split and projected columns, and tag change and point creep. Each species gets its own "About the 2027 projections" (desert bighorn: applicants only; weighted species: weighted points). The "split draw in 2028" note is removed. Also: singular "hunter"/"point", "3-point chance".
  - **Checks:** 2026 projection picks unchanged from 12-02. Headless Edge on both pages: no JS errors or NaN, and every species and residency fits 1,400 px. `data/draw-odds/utah-2026.json` unchanged.
- **Fourth review (2026-12-05, pushed live in commit d79fa80; Colorado stays `"building": true` until the owner has reviewed it): three independent reviews (data vs CPW's PDFs with a from-scratch extractor over all 1,533 hunts; code; the page as a visitor), then fixes.** Scripts in that session's scratchpad (`review_data/`, `review_code/`, `review_ui/`, `chk_new.js`, `pagecheck.py`).
  1. **"Last year's level" removed (owner's decision).** The owner wants every hunt projected one way: 2026's winners out, everyone else back with +1 point, the same number of new 0-point applicants, then the 2027 draw, with jumpers only where they help. `choose_projection` now picks among `plain` / `species` / `E` only (ties go to the simpler one); `projectModel`, `toTarget`, `sameTags` and the "last" texts are gone. Why: the page's "last" fell back to model + jumpers on about 300 rows when it couldn't land exactly, which was worse than the accuracy it advertised (deer N 1.19 vs 0.85). New picks: elk, deer and pronghorn R/N use **E**; bear R/N use **plain**.
  2. **Leftover hunts: guaranteed 0 (owner's decision).** When CPW's cut-off reads "Choice N" or "Leftover" for a residency, every 1st choice could draw, so guaranteed = 0 even where a few 0-point applicants missed (EM007O2R 2026: 194 of 200). Build: `cutoff_kind()`, `leftover()` → `h.leftover` / `h.hist[y].leftover` = `{res: n}` (the choice reached, 0 = Leftover); `choose_projection` scores those years as 0. Page: `analyze()` sets `a.leftover` and `allDrew`; cell "0 · to 2nd choice" / "0 · left over" with a tooltip; the year table shows the same. All 3,735 such hunt-years show 0.
  3. **"None Drawn" on a hybrid hunt** means none of that residency's draws were by points: its 5+ point draws are hybrid (EE001O1A N 2026: quota N [1, 0, 1]). `apply_cutoff` handles each label kind; it returns None only when neither residency has a label.
  4. **Split under CPW's rule reads by-points draws** (`splitDrew` uses `r[3]` when `h.cpwCut`): hybrid draws at the level below no longer move the split (7 history rows). Result: **all 8,080 printed point cut-offs (2022–2026) match the page's split, or its guaranteed when the group used the tags exactly or everyone drew.**
  5. **2022 shared tables** (one CPW table for several codes, 65 hunt-years) are marked `shared` on `h.hist[y]`; the year table stars them with a note; the backtest and "vs projected" leave them out.
  6. **Projected split text** (`splitDrawText`): jumpers make fractional people, so where whole numbers would read "0 of 2" or "2 of 2" for a group that only partly draws, it shows the share ("88% of 1"; DE441W1R).
  7. **Season dates:** `_SEX` accepts "Early"/"Late" before the sex word (wilderness early rifle, private-land late), and `_iso` puts January–March openers in the next year (late elk, RFW cow, sheep: Jan. 2027). 95 more hunts are dated, 11 corrected; 4 page hunts are undated (EE004P1M, EE012P1M; MM025G1X and SMS59G1R aren't in the brochures). Multi-window hunts show their span and "(N windows)" in the row.
  8. **Page:** "1 point/tag/applicant" singular; bear (no harvest data) has no harvest column or harvest wording; search finds unit names ("Bosque"); desert bighorn has no points box ("no points" in the grid; `ptsOf` is always 0); the name box follows the hunter shown (`dataset.prof`); the season sort sets `aria-sort`; "no 1st choice" hunts read "not projected" in the detail's hunter table too; RFW badge renamed "RFW" (the row already says Ranching for Wildlife). With the trend columns on, shorter labels keep 1,400 px ("12 hybrid", no "drew", "hybrid: 5 for 918", "ent."); that also fixed a 4 px overflow Utah already had.
  9. **Phones:** the species line wraps before the state button; two-line labels in cards ("weighted draw") grow instead of overlapping.
  10. **Copy:** nonresident cap caveat; clearer group-application sentence; stale 2024 "drawn out at" sentence removed; "vs projected", point creep, harvest (all-seasons species), badges and Hide toggles worded per species; "CPW brochure" instead of "guidebook"; method names lower-case mid-sentence; the projection notes describe the one draw and the three jumper options.
  - **Checks:** Utah analyze/projection/odds/trend identical to the live version on all 1,146 rows. Colorado: 3,066 rows, odds in [0, 1] and rising with points everywhere. Headless Edge on both pages, every species and residency, trend columns off and on, points entered: no JS errors, NaN, "1 points" or "0 of N", and all fit 1,400 px. A phone screenshot was checked.
- **Known and accepted:** no 2024 "drawn out at" records are used (every 2024 recap exists); `_TITLE` dates use a page's first title only; private-land archery harvest mixes in public-land numbers.

**To go live:** set Colorado `"live": true` (drop `building`/`notice`) in `states.json`, make an `og-card` image (`img/drawodds-og-colorado.jpg`), rebuild, check the page, and update the apps and home page copy, which still says Utah only.

**Clean-up rule:** `prune_raw` in build_utah deletes raw files older than draw year − 4 by the year in the name. That includes `colorado_*` files, which is fine while both states run the same 5-year window.

## Wyoming (in progress, started 2026-12-05)

The owner's decisions (2026-12-05):
- **Species:** elk, deer, antelope (pronghorn), moose, bighorn sheep, mountain goat, bison. Black bear and mountain lion aren't drawn in Wyoming.
- **Pools:** a three-way switch, **Resident · Nonres regular · Nonres special**, in place of Resident/Nonres. Special and regular are separate nonresident draws for elk, deer and antelope.
- **License types:** antlered/any only (like Colorado), **plus the nonresident general regions** (elk Regions E/S/W since 2024, one statewide general before; deer Regions A–Y). Leave out cow/calf, doe/fawn, ewe/lamb and the reduced-price types 6, 7 and 8.
- **Landowner draws:** left out. Landowner licenses come off the top before the public quota; the page should say so.
- Published under construction (`"building": true`) until the owner has reviewed it, like Colorado.

**Rules** (WGFD Ch. 44, https://wgfd.wyo.gov/media/34010/download; 2026 application booklet https://wgfd.wyo.gov/media/31721/download):
- **Who has points:** preference points only for nonresident elk, deer and antelope, and for resident and nonresident moose and full-price sheep. Resident elk, deer and antelope are pure random with 3 choices; goat and bison are random for everyone. No bonus points.
- **The split:** 75% of each hunt's licenses go top points down (rounded up; checked on elk 1-1 7→6+1, 1-4 11→9+2, 7-1 92→69+23, sheep 1 13→10+3). The other 25% are random, and points-draw losers join the random draw with no advantage.
- **Points:** they count for the 1st choice only; drawing the 1st choice wipes them. Parties average their points to 4 decimals, which gives the reports' "< N" rows. Missing 2 years in a row loses all points.
- **Nonresident shares:**
  - Elk: 16%.
  - Deer and antelope: 20%.
  - Sheep, moose, goat and bison: 10% (HB0043, from 2023; 2022 used the old split).
  - For elk, deer and antelope, landowner licenses come out first, then up to 40% goes to the special draw and the rest to the regular draw, and each pool splits 75/25. When the special draw has fewer applicants than its share, the unused licenses move to the regular draw (488 of 1,794 hunt-years, second review); special never gets more than 40%.
- **Once-in-a-lifetime:** sheep types 1/2, moose type 1, goat types 1/2 and bison type 1. Moose and bison type 4 have a 5-year wait.

**Data** (https://wgfd.wyo.gov/licenses-applications/draw-results-odds): one PDF per species, draw and residency, 2021–2026, at `https://wgfd.wyo.gov/media/<id>/download`. The IDs are arbitrary; scrape them from the page.
- **Points reports:** columns `Hunt Area | Type | Description | Quota | Issued | Pref Points | First Choice Applicants | Odds`. The first row of a hunt carries the code and the points-draw quota; later rows start with the remaining quota. "< N" rows are party averages; the last row ("0 < N" / "0 <= N") lumps everyone below. Moose adds a 2nd-choice column. A continuation row can start with a 3-digit number, so a hunt area needs description text after it.
- **Random reports:** `Hunt Area | Type | Description | Total Quota | 1st/2nd/3rd Choice Applicants` only, with **no issued counts**. Random odds have to be computed.
- **Harvest:** https://wgfd.wyo.gov/hunting-trapping/harvest-reports-surveys has one PDF per species and year (2025 newest), with success by hunt area and type.
- **Seasons and quotas:** in the season chapters per species (elk Ch. 7 etc.) on https://wgfd.wyo.gov/regulations.
- **Research files:** the 2026-12-05 session scratchpad, `wy_research/`.

### First build (2026-12-05; pushed 2026-12-06 with season dates and harvest, still `"building": true`)

**Build:** `tools/draw-odds/build_wyoming.py`.
- **Stage 1** (`python -P tools/draw-odds/build_wyoming.py`):
  - Scrapes the report IDs from the odds page (h4 year > h2 species > `<strong>` category > links).
  - Downloads 135 PDFs (2022–2026) to OneDrive `DrawOddsData\wyoming\<year>_<species>_<pts|rand>_<R|N|S>.pdf`.
  - Parses them to `data/draw-odds/raw/wyoming_<species>_<year>.json` (about 870 KB); `--reparse` redoes it.
- **Stage 2** (`--assemble`): writes `data/draw-odds/wy-2026.json` and `_preview-wyoming.html`. `build_utah.py` then builds `draw-odds-wyoming.html` (states.json: `"building": true` plus a notice).

**Parsing:**
- **Draws per level** come from the remaining-quota column (this row's remaining minus the next row's), **except at the split row, where the "Issued" column is used when it's higher** (fixed 2026-12-06; the first build ignored Issued as "wrong"). When the draw picks a party with the last licenses, every member gets one, even past the quota, and the extra isn't taken from the next step (WGFD, "Understanding the Draw"). Example: 2026 NR antelope 47-1 at 9 points has 29 left and 31 issued to all 31 applicants, so 9 is guaranteed, not 10. WGFD's odds column is just remaining ÷ applicants, so it doesn't show this. 829 hunt-pools over 5 years have such a row (never more than one per hunt, never more than 5 over). Moose and sheep have none, since they allow no parties.
- **Cross-checks:**
  - The points quota is 75% of the hunt's total, rounded up, on 4,061 of 4,065 points pools. That includes moose and sheep in 2022, so HB0043's 90/10 isn't this split. The 4 exceptions are deer Region J special 2022–25 (263+12, then 218+0, 217+0, 217+0): undersubscribed, so WGFD put the whole quota in the points draw. The page reproduces them.
  - The random report's 1st-choice applicants equal the points-draw losers on 4,062 of 4,064 pools; the other 2 differ by 1.
- **Codes:** species letter + area-type, e.g. `E-007-1`, `S-005-1`. General regions: `E-W`, `D-A` (deer A–Y); elk was a statewide `GEN` in 2022–23. WGFD's numbers repeat across species, and the page keys stars by code; without the letter, starring sheep 005-1 starred elk, antelope and moose 005-1 too.
- **Filter:** descriptions starting ANTLERLESS (and WGFD's typo ANTERLESS), SPIKE OR ANTLERLESS, COW, DOE or EWE are dropped. Residents' general licenses (over the counter) are skipped.
- **Small-bull elk dropped (owner's decision, 2026-12-06):** elk licenses whose main limitation is "four (4) points or less" or "five (5) points or less" (`SMALL_BULL`, checked on the 2026 limitation) aren't on the page: E-022-2, E-100-2, E-111-2, E-122-2 and E-124-2. Any-elk licenses with one small-bull window (E-022-1, E-111-1) stay, and so does E-007-2 (any elk in 2026, five points or less in 2023 and 2025). Elk went to 94 hunts.

**Page data (rows `[pts, apps, drew, drew by points, (hidden levels)]`):**
- **Party rows:** "< N" is stored at N − 0.5 and shown as "<N", with a tooltip.
- **Lumped last row:** "< 14" means 13 and under, "<= 3" means 3 and under. It's stored at its top level, shown as "13 and under", and carries `r[4]`, an estimated spread over the levels (`hidden_levels`):
  - Each level down grows by the ratio of the two lowest listed levels, at most 3× and at least flat.
  - Party rows count with the level above (ceil). With floor, elk Region W special's lowest bucket was a party row alone (49 people against 228 at 4).
  - The backtest beat flat, 2–3-level averages, floor and whole-points-only.
  - **Thin case (second review, 2026-12-06):** when that rule leaves more than half the lump at 0 points, the lump is spread flat at the size of the biggest listed level instead. See "Second review" below.
- **Random winners** aren't reported by level, so they're spread by points-draw losers (`_spread`). The legend says "Random (spread estimate)".
- **No-points pools** (residents' elk, deer and antelope; goat and bison) are one row `[0, apps, min(quota, apps), 0]` with quota `[q, 0, q]`.
- `sp.rand` is `"wy"` (points species) or `"flat"` (goat, bison). `sp.pools` lists the pools; `sp.noPts` lists the no-points pools. `st.pools` is `[["R","Resident"],["N","Nonres regular"],["S","Nonres special"]]`.

**Projection** (`choose_projection`; JS `nextPool` mirrors `next_pool`):
- The draw itself, as the owner asked for Colorado: winners out, the rest +1 point, the lump spread by its estimate.
- New 0-point applicants: as many as drew (the pool keeps its size) when the 0 row is hidden in the lump. Otherwise the listed 0-point count. Using the spread's leftover 0 level shrank big pools: elk Region W special went from 1,690 applicants to about 630, for 1,074 licenses ("all would draw").
- **Jumpers: always E**, each hunt's own history (`PROJ_K` = 10), for every species and pool. This is the owner's decision (2026-12-06): one method everywhere instead of picking per pool. Plain and species are still scored, printed and shown in the notes table for comparison.
- **Fixed number of jumpers per hunt, tested and rejected (2026-12-06, scratchpad `flat_jumpers.py`):** the owner asked whether a set number per hunt would do better than a number per license. Tested 1, 2, 3, 4, 6, 8, 10 and 15 people per hunt (spread over +1 to +4 like the species average), the species' own average per hunt, and each hunt's own average (pulled toward the species).
  - **Result:** the averages did worse everywhere (elk N 2.01 vs 1.45). A small fixed number matched the per-license methods at best. It did nothing for the special pools: elk S best 1.95 vs "same as last year" 1.45, and antelope S 2.47 vs 1.96.
  - **Close calls:** moose R (2 people: 0.70 vs 0.71) and moose N (1 person: 0.67 vs 0.78) come out slightly ahead, on 79 and 36 samples. Picking the best of 13 options on samples that small is luck, so nothing was changed.
- 2026 average misses after the second review (thin-lump rule, everyone drew = 0), E (used) against the best of the other two:

  | Species | Pool | E | Best other |
  |---|---|---|---|
  | Elk | N | 1.44 | species 1.35 |
  | Elk | S | 1.77 | species 1.71 |
  | Deer | N | 1.35 | species 1.42 |
  | Deer | S | 2.40 | species 2.41 |
  | Antelope | N | 0.93 | species 0.89 |
  | Antelope | S | 2.58 | species 2.58 |
  | Moose | R | 0.70 | species 0.71 |
  | Moose | N | 0.81 | species 0.78 |
  | Sheep | R | 0.92 | plain 0.84 |
  | Sheep | N | 0.56 | plain 0.39 |

- **Rules of thumb:** "same as last year" and "+1 a year" are scored for comparison and shown in the notes. They do better on the special pools (elk S same 1.49, antelope S same 2.17), antelope N (+1 0.86) and sheep N (+1 0.13), because small hunts swing by 6 to 10 points when a few high-point applicants move (elk 054-1: 17, then 11, then 20). The owner decided on 2026-12-06 to keep the draw everywhere.

**Template changes (Utah and Colorado identical to HEAD on all 1,146 and 3,066 rows):**
- **Residency:** `curRes()` replaces `ui.res` in the data paths; it falls back to a pool the species has (S → N). `resWho()` and `resAdj()` give the wording. `renderSeg()` builds the buttons from `st.pools` and disables pools the species lacks.
- **Points:** `noPtsPool()` covers residents' elk, deer and antelope.
- **Draw:** `RAND.wy` = `{w: 1, linear}`.
- **Half levels:** `Math.floor(split) + 1` / `Math.ceil(guar)` in `analyze` and `drawModel`; jumpers are added from `floor(split)`.
- **`oddsAt`:** `p > split` counts as drawn (a 14.5 party row over a 14-point split).
- **`nextPool`:** handles `r[4]`.
- **Notes:** Wyoming explain items, `wyProjSummary` and `wyProjAll` (with the rules-of-thumb columns), and the hunt-detail tag line per pool.

**Checks:**
- **JS vs Python:** 2026 and 2027 guaranteed on all 679 points hunt-pools, with 0 mismatches.
- **Odds:** all between 0 and 1.
- **Pages:** headless check on all three; every species and pool, trends off and on: no JS errors, fits 1,400 px.
- **Phone:** screenshots checked.

### Season dates and harvest (2026-12-06)

Both live in `build_wyoming.py` ("harvest and seasons" section). Each year, put in the new media IDs (`HARVEST_IDS`/`HARVEST_YEAR`, `SEASON_IDS`/`SEASON_YEAR`) and delete the caches `raw/wyoming_harvest_<year>.json` and `raw/wyoming_seasons_<year>.json`. The PDFs go to OneDrive `DrawOddsData\wyoming\harvest` and `\seasons`.

**Season dates** (`_season_chapter`, `hunt_seasons`): the 2026 chapters 5 antelope, 6 deer, 7 elk, 8 moose, 9 sheep and goat, 15 bison.
- Columns come from the header words' x positions (data sits up to ~26 pt left of its header). The first Opens/Closes pair is the special archery season; bison has one pair. A limitation wraps onto the next lines; "25, 27" rows date both areas.
- Windows are labelled "Archery" or "Regular season"; type 9 "archery only" counts as Archery. Jan.–Mar. dates are the next year.
- **Labels when windows differ:** the hunt's main limitation is its most common (ties: shortest). Other windows add how they differ: "Regular season · antlerless elk", or just "valid off national forest" when the animal is the same. A window whose limitation is the start of the main one gets nothing.
- **Coverage:** every area-type hunt on the page is dated. Nonresident general regions get no dates (they follow each area's general season); their General note says so.
- **Descriptions:** `season_desc` swaps WGFD's 20-character report text for the chapter's wording when it starts the same way, e.g. "Any ram less than three-quarter (3/4) curl".

**Harvest** (`harvest_tables`, `hunt_harvest`; `h.harvest = [licenses or null, hunters afield, harvested, success %]`): 2025 reports.
- **Elk, deer, antelope** (`_harvest_big`): "Harvest Statistics by Hunt Area", one row per area and license type. Elk has 4 harvest columns, deer and antelope 3; general (GEN) rows have no sold column. A license valid in several areas ("(111) 1") gets no license count, because WGFD's sold count covers every area.
- **General regions** (`_harvest_regions`): elk Table 5, deer Tables 11/12.
- **Moose, sheep, goat, bison** (`_harvest_small`): rows by residency under centred "Type N" and area labels. Rows run in groups ending at a Total row, and each row takes the nearest label in its group. Residents and nonresidents are summed. Handles "1Resident", "Type1", the lone "21", bison's bare type number and the "Nonresidnet" typo.
- **Deer:** WGFD splits mule and white-tailed deer into separate tables. The column shows mule deer success. White-tailed licenses (type 3) use the white-tailed table, and `hv[4] = [white-tail hunters, white-tails taken]` adds the white-tails in the detail.
- **Missing:** 10 hunts (elk 124-2, also new, was later dropped with the small-bull licenses). 6 are new for 2026 (antelope 32-2, 62-2, 84-2, 86-1, 91-2; deer 87-2), sheep 8-1 had no hunters, sheep 21-2 (added 2026-12-06) and 26-2 have no rows, and moose closed areas have no rows. The detail says "No 2025 harvest record".
- **Page:** `wyHarvestText()` writes the detail line, and the explain notes have WY versions for harvest and season dates. `noTagsCell` uses the short pool names ("for regular draw"), because "for regular-draw nonresidents" pushed elk and deer nonresidents past 1,400 px once the harvest column appeared.
- **Checked:** spot checks against the PDFs (elk 7-1, 22-1; deer 34-1, Region A; antelope 1-1, 32-2 dates; sheep 5-1; bison 2-1; elk 100-2 dates) all match. Headless check: 110 views on the three pages, no errors, all fit 1,400 px. Utah and Colorado pages differ from before only by the new template lines.

### First review and fixes (2026-12-06)

Three independent reviewers checked the page against WGFD's PDFs (all ~4,830 hunt-pool-years matched, row by row), WGFD's rules (Ch. 44, the 2026 booklet) and the page itself. Fixes:
- **Split row:** Issued for party overruns (above). 32 hunt-pools' 2026 guaranteed dropped by one.
- **Moose harvest:** `_harvest_small` gave areas 24–26 the wrong rows: a name wrapping onto two lines ("24 Big Piney-On Nat'l / Forest") sits outside the label window, and the nearest label was the next area's. Now the last label above the group is used when none is in the window. Only moose 24-1, 25-1, 26-1 (and type 4) changed.
- **Season chapters:** a wrapped area list ("110," then "111" on the next line) is the same license (`wrap` flag: only when the area column above ends with a comma; a closed area is a lone number too, "7 Closed"). The row's quota is read too (only a hunt's first window prints it). Several more area-types are dated (deer 111-1, 113-1, 114-1, many type 3 white-tail rows, elk 64-1/2/3).
- **License names:** always the chapter's main limitation, animal part (`season_desc` via `main_limitation`). The report's 20 characters were cut ("Limited quota, any e"), had typos ("Antelered") and could name a minority window (elk 100-2 "ANY ELK" is only its Farson-Eden window). Where the main limitation also says where it's valid, a **"Where valid"** badge carries the full wording (antelope 23-2: private land only; the page didn't say so before).
- **Notes added by the build:** "Changed" when an earlier year's license differs in kind (any vs antlered, or a points limit added or dropped; elk 7-2, 100-2, deer 118-1, 165-1), and "Over quota" when the three pools add up to more than the chapter quota by >10% and >5 (20 deer and antelope hunts, e.g. antelope 23-2: 3,230 against 1,500, mostly nonresident; smaller overruns are each pool rounding up). The cause isn't documented by WGFD, so the note just states the numbers.
- **Sheep 21-2:** in the resident random report only (1 license, no points row); now shown.
- **History quotas:** `hist[y].q` is kept (also for years nobody applied). The page's Tag change and year table compare quota to quota for Wyoming (they compared licenses drawn, which differ on undersubscribed hunts). Years with no license for the pool say so.
- **Once-in-a-lifetime** wording is per license type (cow/calf moose, ewe/lamb, goat Type A are separate). The deer general note no longer says "statewide before 2024" (elk only).
- **Page:** the lumped row's estimate is a range; "more tags than applicants"; "would have drawn" in the odds column for no-1st-choice hunts; the points box shows the saved points on the Resident pool (it snapped to 0); Starred tab "nonresidents only" and plain random labels; no point creep / vs projected on no-points pools; the phone summary names the pool; season regulations linked in the sources; one word for jumpers (Utah keeps "drop-ins"); notes rewritten for points per person, nonresident shares, "X of X" splits, new applicants, the "est." column and every badge.
- **Checks after:** JS vs Python 679/679, odds in [0, 1] and never falling with points, all three pages error-free and within 1,400 px in every species, pool and trends view (`pagecheck2.py` now takes page names; the Wyoming page must be named), Utah and Colorado data unchanged (only template lines differ).

### Second review and fixes (2026-12-06)

Three independent reviewers again (data against the PDFs, math, page). The data reviewer's own column-position parser matched all 4,794 hunt-pool-years and 15,161 rows; the math reviewer's independent code matched 2026 guaranteed and split on every pool and JS vs Python on all 659 projections. Fixes:
- **Thin lumped rows** (`hidden_levels`): elk 19-2 nonresident's lowest listed level held 1 person, so the lump ("10 and under", 64) was spread 1 per level and 54 at 0, and 2027 projected 4 against 11–12 every year. Now, when the usual rule leaves more than half the lump at 0, the lump is spread flat at the biggest listed level's size. 19-2 projects 12.
  - Backtest (E, with the everyone-drew rule): better than before in every pool. Elk N 1.53 → 1.44, elk S 1.78 → 1.77, deer N 1.36 → 1.35, deer S 2.54 → 2.40, antelope N 0.98 → 0.93, antelope S 2.66 → 2.58, moose R 0.71 → 0.70, moose N 0.81, sheep R 0.98 → 0.92, sheep N 1.09 → 0.56.
  - **Tried and dropped** (scratchpad of that session): last year's misses one point up as the spread, which the owner first approved, was worse everywhere (elk S 1.85 → 2.41); filling the lump with last year's shape, worse; last year's printed levels only in the thin case, worse and didn't fix 19-2; last year's rows including its own lump estimate scored well but snowballed (sheep 17-2 resident: 74 people put at 2 points); the mean listed level instead of the biggest, worse than the biggest.
  - **Jumpers inside the lump:** `extras()` counts projected people at levels hidden in this year's lump as having left. Leaving those levels out on both sides was no better (sheep R 1.08 → 1.11, deer N 1.34 → 1.36), so it stays.
- **Everyone drew = 0** in all three states (see Odds logic). 50 Wyoming 2027 projections changed with the lump fix; the remaining 3+-point drops are tiny special pools where almost everyone drew (e.g. antelope 52-1 special).
- **Licenses valid in several areas** (30, from the chapter's "25, 27" rows; season records now carry the area list as a 6th item): `h.units` lists them ("Valid in areas 25, 27" on the page, and search finds them by any area), and harvest sums hunters and harvest over the areas' rows, as WGFD reports a cross-area license under each area (elk 25-1 62.4% → 53.5%, deer 119-3 53.3% → 38.4%). A hunter who hunted in two areas counts in each; the detail says so. Licenses sold is blank for these (WGFD's count covers all areas).
- **Where valid by season:** where a license's seasons have different wording, the badge lists each with its dates (elk 23-1: only Nov–Dec is also valid in Area 128; 61-1; 78-2).
- **2026 split count** for Wyoming is by points (`splitN`: r[3]), like the projected split; it included the random draw's spread estimate (deer Region A: 456 → 32 of 1,514). Utah and Colorado unchanged.
- **Starred tab, special pool:** the row's own species decides the pool (`curRes()`/`resAdj()` read under `spOverride`). Moose, sheep, goat and bison show their regular-draw numbers, as the main table does; they said "no special-draw tags" next to regular numbers. Phone split shows "<4", not "3.5".
- **Wording:** special draw "up to 40%", unused licenses move to regular; the rule-of-thumb reason names which rule won ("+1 a year": steady creep; "same as last year": small hunts swing); the Resident all-species table says why elk, deer and antelope are missing; the 0-point assumption mentions the lumped-row case; the no-points summary no longer repeats itself; "Bighorn Sheep" (S-007-1 is any bighorn).
- **Left as is:** "tag" in the UI (the owner is fine with it); antelope 107-0 sits under Muzzleloader, but its name says "handguns and muzzle-loading firearms only"; "48% of 1" for one-license projections; resident E-059-9's chart of 0s.

### Results only, no projection (2026-12-12, the owner's decision)

**Why.** WGFD's reports lump every level below about the split into one row, and only statewide point-holder counts exist beyond that (see below), so a projection has to guess the hidden levels. Strict forecast over 2024–2026 (each year from the year before, 1,526 hunt-pool-years), average miss in guaranteed points:

| Pool | Draw re-run (E) | Last year's guaranteed | Last year + 1 |
|---|---|---|---|
| Elk N / S | 1.44 / 1.77 | 1.47 / 1.49 | 1.40 / 1.57 |
| Deer N / S | 1.35 / 2.40 | 1.38 / 2.26 | 1.40 / 2.25 |
| Antelope N / S | 0.93 / 2.58 | 1.16 / 2.17 | 0.86 / 2.25 |
| Moose R / N | 0.70 / 0.81 | 0.79 / 1.06 | 0.87 / 0.67 |
| Sheep R / N | 0.92 / 0.56 | 1.08 / 1.04 | 1.16 / 0.13 |
| Weighted, all | 1.53 | 1.49 | 1.42 |

The owner: "For now let's just report last years guaranteed and that's all. And then show for each hunt how many people were at each draw level, the only info we really ever get."

**What changed:**
- `wy-2026.json` carries `"noProj": true` (build_wyoming `assemble`). `choose_projection` still runs, so the page can quote the comparison above from `sp.proj`.
- Template, when `st.noProj`:
  - `analyze` sets no `a.model`.
  - `columns()` drops `PROJ_KEYS` (vs projected, 2027 projected guaranteed and split, the odds column), and their filters and sort are cleared.
  - The "Pts to draw" slider is hidden. "Within 1 pt" falls back to the 2026 guaranteed.
  - The hunt detail has no "2027 est." column, hunters' odds, random-draw line or projection line. It gains **"Every draw by point level"** (`levelHistHtml`): point levels × draw years, "drew by points / applied". The split is orange, the lumped row says "and under", and levels inside a year's lump are shaded.
  - The Starred tab shows 2026 guaranteed, split and applicants instead of projections and odds.
  - Notes: the projection, odds and entries items are removed. "About the projections" becomes "Why there's no 2027 projection", with the Wyoming-wide and per-species backtest; no-points pools get a short "About these numbers".
  - The subtitle, summary and trend-button wording are updated.
- `build_page` rewrites the meta and og descriptions for `noProj` states. The states.json notice and `og-card.html?wyoming` text are updated, and `img/drawodds-og-wyoming.jpg` was re-rendered.
- **Checks:**
  - Utah and Colorado render identically to HEAD: every species and residency, the first two hunts opened, notes and summary, with a hunter at 12 points everywhere (`samecheck.py` in that session's scratchpad).
  - Wyoming has no JS errors, and the table fits 1,400 px (1280/1280).
  - At 500 px the new table fits.

**WGFD's statewide point-holder counts** (found 2026-12-07): "Preference Point Totals" on https://wgfd.wyo.gov/hunting-trapping/preference-points.
- `media/29462` covers elk, deer and antelope, nonresidents; `media/2649` covers moose and sheep, residents and nonresidents.
- WGFD overwrites them each year. 2024 and 2025 came from the Internet Archive, 2026 from WGFD; 2022–2023 weren't found (the archive was partly offline).
- They're statewide, not per hunt, so they can't fill a hunt's lumped row directly. As a lump shape (each hunt's biggest listed level, then the statewide level-to-level growth going down), they cut the draw re-run's miss from 1.52 to 1.47 on 2025–2026. That's still no better than last year +1, so they weren't used.

### Hunter answers without a projection (2026-12-12, the owner asked for all four)

All are facts from past draws. Template only when `st.noProj`; Utah and Colorado render identically to HEAD (`samecheck.py`).
- **"<Name>'s points vs past draws" column** (`past`, far right; hidden in no-points pools).
  - The pill compares the hunter's points to 2026's guaranteed: "would draw", "split group" (at the split level and some of it drew), or "N pts short".
  - Underneath: "drew N of M years", by points, over every draw year with a points draw for that pool (`pastDraws`). A year with a quota and no 1st-choice applicants counts as guaranteed 0. The tooltip lists each year.
  - Sort and filter use points to spare over 2026's guaranteed; ties go to more years drawn. The phone card's coloured edge follows the pill.
- **"2026 random-draw chance" column** (`rnd`): random licenses ÷ the 1st-choice applicants who didn't draw by points (`lastRandom`). WGFD's random report lists exactly those (4,062 of 4,064 pools). In no-points pools it's licenses ÷ all applicants. It shows "no random tags" (a 1–3 license pool whose 25% rounds to 0), "everyone drew by points", or "all drew" when licenses ≥ applicants. The hunt detail repeats it as a "2026 random draw" line.
- **Regular vs special** (`regSpecHtml`): the hunt detail for nonresidents (N or S) shows both draws' guaranteed points, tags and applicants for every year, with one line on how they compared in 2026. Example: E-019-2, regular 11 and special 8 in 2026.
- **Where you stand statewide** (`standHtml`, `#stand` in the points panel; a short line in the summary):
  - **Shows:** a bar chart of WGFD's point totals going into the draw year, with the hunter's level in orange, and "more than X of Y (Z%)".
  - **Data:** `build_wyoming.point_totals(year)` downloads `media/29462` and `media/2649` to OneDrive `DrawOddsData\wyoming\points\<year>_points_{aed,sm}.pdf`. It checks the sheet's "Going into the <year> Draw" and skips a sheet for any other year. It caches `raw/wyoming_points_<year>.json`, and writes `sp.ptTotals = {year, pools: {R|N|S: [[pts, hunters]]}, source}`. The special draw (S) uses the nonresident sheet.
  - **Limits:** 0 points isn't counted. The totals are a year behind the points a hunter enters, and the note says so.
- **Notes:** "How the numbers are calculated" gains an item for each.
- **Starred tab (Wyoming):** after applicants, the "2026 random-draw chance" column and one "<Name>'s points vs past draws" column per hunter ("no points" in no-points pools). Each row reads its own species' pool under `spOverride`; the phone card's coloured edge follows the active hunter's pill.

### Third review and fixes (2026-12-12)

Three independent reviewers again (data vs PDFs, an independent recompute of the math, the page in headless Edge). Core numbers matched everywhere: 2026 guaranteed 718/718 points pools and 2,568 history pool-years, random-draw chance 998/998, points vs past draws 17,232/17,232, statewide totals 184/184 numbers, 276 rows spot-checked against the PDFs. Fixes:
- **2022 goat (R, N) and nonresident bison were WGFD's 2020 reports.** WGFD's odds page links media 16745/16746/16751 (dated 5/1/2020) under 2022. The real 2022 reports (dated 4/25/2022) are on WGFD's site but not linked: media 22160 (goat N), 22171 (goat R), 22166 (bison N), found next to the other 2022 moose/sheep/bison ids. `WRONG_LINKS` in build_wyoming overrides them, and `report_year()` now skips any report whose printed date isn't its year. A corrected link moves the old PDF aside as `<name>.replaced.pdf` and re-parses that species-year.
- **Guaranteed 0 ("everyone drew"), all three states (the owner's decision, 2026-12-12):** 0 only if a 0-point applicant was sure to draw too: everyone drew **by points**, or there were **more tags than applicants**. Where the random round handed out exactly the last tag, one more applicant would have missed, so guaranteed is the points draw's level.
  - **Examples:** WY D-036-1 special 2026 now 2 (10 licenses, 11 applicants; 2 of 3 at 1 point by points, the third at random); E-011-2 special 2025 now 5 (4 for 4); elk Region E special 2025 stays 0 (380 for 357). UT La Sal elk residents 2026 (EB3182, 9 tags for 9) shows the bonus-round level.
  - **Counts:** Utah 2026 had 59 pools where everyone drew with random help: 48 with spare tags (0 stays), 7 exact (changed; incl. 1-tag hunts, now "random only"), and 4 oddities where DWR shows more drawn than tags (3 general deer, DB1106 N). Wyoming 2022–26 points pools: 46 spare (0), 23 exact (changed), 14 party overruns. Colorado: none (its 2 are weighted draws).
  - **History without quotas** (Utah's and Colorado's PDF years: permits drawn only) can't tell spare from exact, so they keep the old rule (`h.drawnQuota` from `histAnalyze`). Wyoming's history uses its quotas (`e.q`).
  - **By points** = r[3] for bonus systems and Colorado hybrid species, r[2] otherwise. Pure random draws (no points, weighted) keep "everyone drew".
  - **Mirrors:** `analyze()`, `build_utah._actual_guar(rows, system, tags, by_pts)` (also used by build_colorado) and `build_wyoming.actual_guar(rows, tags)`. Utah's drop-in rates and where they're used are unchanged; only the backtest scores in the notes moved slightly. Colorado's data is unchanged.
- **Page:** "Every draw by point level" colours every year's split orange (also when all of it drew); Regular vs special says "no tags" for closed years and stacks on phones; the statewide line never shows "100.0%" (`pct()` caps at 99.9% in all states, and 9.96% reads "10%"), drops trailing empty levels (moose N tops at 30), and has its own wording at the lowest level and when nobody held more; pools with no applicants and no licenses are `noTags`; "Within 1 pt" keeps no-1st-choice hunts in Wyoming; Starred rows for hunts the residency lacks open in a pool that has them and show "—" applicants; moose/sheep "no tags for nonresidents"; phone points button "No points needed" in no-points pools and "1 pt"; app suggestions map Colorado/Wyoming species keys (`PROMO_KEY`).
- **Wording:** "Mountain goat" (`cap(plainName())`), the random-draw line (`randLine`) without "whatever their points" in no-points pools and with one-applicant grammar, "2026 draw (residents)" as the no-points heading, no "2027 numbers not released yet" on results-only pages, the "4 for 64" example, the no-projection note gives last year + 1 too, the "Regular vs special" note only for species with a special draw, the points-vs-past filter chip in words ("2 pts short to at guaranteed"), and "How Wyoming's draw works" limits the special draw to elk, deer and antelope.
- **Checks after:** 63 views × no errors, fit 1,400 px; 1,034 hunt details with no errors, overflow or empty sections; Utah renders identically to HEAD; Colorado differs only by the app suggestions and desert bighorn's detail heading.

**"How <State>'s draw works" (2026-12-12, owner's request):** `DRAW_HOW` in the template, one short paragraph per state in `#drawHow`, above the "Results from the 2026 draw…" line. The owner wants it very concise, just the rules that decide who gets a tag:
- **Utah:** half to the most bonus points, half random with points + 1 entries; general deer by preference points.
- **Colorado:** 1st choice by preference points plus the hybrid draw; weighted draw for moose, Rocky bighorn and goat; 2nd–4th choices don't use points.
- **Wyoming:** 75% by points and 25% random; random-only pools; regular vs special.
- **Upkeep:** update it if a state changes its rules (e.g. Colorado's 2028 split draw).

**Link preview (2026-12-06):** `img/drawodds-og-wyoming.jpg`, from `og-card.html?wyoming`: the nonresident regular-draw elk table for Area 16 type 1 (everyone at 19–20 points drew, 3 of 10 at 18, then the random draw), chosen because its cut-off sits in the top rows.

### Fourth review and fixes (2026-12-13)

Four independent reviewers (data vs PDFs with a fresh parser, an independent recompute, the page in headless Edge, and the page's wording vs WGFD's Ch. 44, booklet and statute Title 23). Core numbers matched again: 4,700/4,702 hunt-pool-years and 15,151 rows against the PDFs (the 2 were the reviewer's parser), 998/998 pools on guaranteed, split and random chance, 4,200/4,200 points-vs-past cases, 244/244 statewide totals. Fixes:
- **Mojibake (live since f57b1b3):** 10 lines of `build_wyoming.py` were saved double-encoded ("Â·", "â€œ", "â€“"), so 494 strings on the page read "Type 1 Â· Any elk". Two were in the harvest parser (`_num`, `_harvest_small`) and would have broken a re-parse. Repaired; the data was identical apart from those characters. **Check for it after any edit:** `grep -c $'\xc3\x82\|\xc3\xa2\xe2\x82\xac'` on the .py files and `\\u00c2` in `wy-2026.json` should both be 0. The live check after the 12-13 push missed it because local and live were equally wrong.
- **Import dropped Wyoming stars:** the import filter rejected codes with hyphens (all 364). Now `^[A-Z]{2}:[A-Z0-9][A-Z0-9-]{1,11}$`.
- **Phone cards:** `k-past` (two columns wide) joins the key numbers, `k-rnd` sits in the smaller row with a top border.
- **No-1st-choice hunts get trends** where `st.noProj` (quota to quota): 9 hidden tag changes (deer 23-3 special 122 -> 111) and 1 point creep. Utah/Colorado keep none (their history is permits drawn).
- **Harvest "also valid in" areas:** a cross row "(23) 1" under area 128 now keeps its list (5th item in the harvest table) and is added to that license's harvest when area 128 has no type-1 license of its own in the harvest year (`hunt_harvest(..., licensed)`). E-023-1 64.3% -> 60.0% (150 hunters), E-054-9 35.3% -> 33.3%. Where both areas have the type, WGFD lumps both licenses' holders in one row, so nothing is claimed. The re-parse matched the old cache on every other row.
- **"Changed" notes:** "LIMITED QUOTA:" (2022 bison) is stripped too, so B-002-1 has no false note; the note names only what those years feed (trends if within the two years before the draw, harvest if `HARVEST_YEAR` is among them): D-118-1, D-165-1 now "Those years' draws are for that license."
- **Wording vs WGFD:** Type 9 needs no archery license; 2nd/3rd choices only for elk, deer, antelope (goat 2nd only; moose, sheep, bison one choice); landowner licenses only for elk, deer, antelope; "40% are offered in the special draw; any it can't fill go to the regular draw"; "Under Wyoming's statute and WGFD's rules" (16%/20% are Commission rule); `DRAW_HOW.WY` adds 1st-choice-only and drawing costs points, and "goat and bison for everyone"; sheep note adds ewe/lamb's 5-year wait (statute 23-1-703(b)); meta/og "every antlered and any-sex" (og image re-rendered).
- **Points box (the owner's call):** "Enter the points you hold now" on results-only pages; the statewide line says WGFD's totals are a year behind them.
- **Weapon buttons (the owner's call):** a species with one weapon type shows no weapon buttons (Wyoming deer, moose, sheep, goat, bison; also Utah moose and turkey, Colorado desert bighorn).
- **Small:** "1 pt"/"1 point"/"1 license" (`ptsU`, `pointsU`; filter chips too, all states), minus signs in the detail tables (all states), "Mountain goat has no special draw", the ram note without "...", the no-projection backtest sentence, the resident "About these numbers" sentence, no statewide chart on the Starred tab.
- **Left as is (the owner, 2026-12-13):** no "Changed" note for deer 37-1, 119-1, 119-2, 120-1, 125-1 ("Antlered deer" 2022–24 -> "antlered mule deer or any white-tailed").
- **Checks after:** 34 views × 2 hunter states and 998 hunt details × 2, no JS errors, no overflow at 1,400 px, no garbling or bad plurals; phone cards checked by screenshot; Utah and Colorado data byte-identical, every species with trends on and off fits with no errors.

### Fifth review and fixes (2026-12-13)

Four reviewers again. Core numbers: 4,833 hunt-pool-years and 15,165 rows vs the PDFs, harvest/seasons/names/badges for every hunt, 1,037 pools of guaranteed/split/random chance, 7,898 points-vs-past cases, 360 statewide cases, no mojibake. Fixes:
- **Zero quotas in history:** a year where a pool had applicants but no licenses now stores `q: [0, 0, 0]` (build), so Tag change compares quota to quota (A-062-1 special vs 2024: +4 -> +3, the +4 was a party overrun). `pastDraw` gives no guaranteed for a 0 quota; the year table says "no tags". 23 pool-years.
- **Starred tab:** the guaranteed cells (no tags / no 1st choice wording) are built under the row's species override.
- **Phone:** the pinned strip uses `noPtsPool` ("no points in this draw" on resident elk/deer/antelope); the hunter button on the Starred tab says "Points · Edit"; with trend columns on, cards keep "84 by points · 27 random" (`.tl-m`/`.tl-d`).
- **Hunter's row:** in the 2026 table the lumped row is marked when the hunter's points are in it; "Every draw by point level" outlines the cell holding their points each year (`lh-mine`, with a line in the note).
- **Plurals and units:** `ptsU`/`pointsU` agree with the number shown (a party level 0.5 is "<1 pt"); projected split (Utah/Colorado main and Starred) uses them; Utah `hatText`/entries plurals, and "2 tags for 1 applicant left after the bonus round, so everyone in it draws". Filter chips: ranges "0 to 1 pts", minus signs.
- **Wording (WGFD):** DRAW_HOW: one hunt choice for moose and sheep, and drawing a moose or full-price sheep license costs points (ewe/lamb doesn't); "Hunts shown" says rams and any bighorn sheep and lists antlerless (full-price elk and moose) as left out; meta/og "Wyoming's antlered, ram and any-sex big game hunts" (og image re-rendered); the no-1st-choice tooltip drops "2027 isn't projected" where `st.noProj`; party wording (split, guaranteed, lumped-row tooltip) only for elk, deer and antelope; "the last point group to draw" (all states); the points prompt uses `plainName` ("elk"); no "Random" legend key where a hunt had no random winners.
- **Owner's picks:** phone tag line (above); **harvest rows that also count another license's holders** get a line in the detail (`h.harvestMix`, from cross rows listing an area with its own license of the type: E-022-1, E-055-1, E-062-1, E-065-1, E-111-1, D-066-3, A-008-1, A-011-1); **B-002-1 Where valid** (`where_note` also finds "also valid in" after another clause; no other hunt changed); **import** names what it added vs updated, drops an empty default "Hunter" and switches to the first imported hunter, and says plainly when a file isn't a points file; **Copy link** leaves out the hunter-relative filters (`past`, `mine`); **split says "drew by points"** in Wyoming (`splitDrewWord`).
- **Skipped by the owner (2026-12-13):** "WGFD's reports show this" on special-to-regular; "new for nonresidents"; "issued since 2022" on once-in-a-lifetime. **Explained, then decided the same day:**
  - **D (done):** the detail's success column is kept. Below Wyoming's split, every level's real chance is the hunt's random-draw chance; only the per-level winner counts are an even spread. So `detailHtml` gives the "<year> success" header a Wyoming-only tooltip, and each row with spread random winners (`ran > 0`) gets `td.rnd-est`: a dotted underline and a tooltip naming the chance ("3 licenses for 591"). Rows with by-points winners say how many drew by points first. The owner asked whether to drop the percentage instead; the answer was to keep it, because it's the real chance and not a guess.
  - **F (skipped):** "(or apply in the draw)" on the General badge.
  - **G (done):** in `sortVal`, `case "rnd"` treats "everyone drew by points" (random licenses with nobody left for them) as 100%, like "all drew", so a "50% or better" filter keeps those hunts.

## Sixth review (2026-12-13)

- **Checked:** WGFD's 2026 demand reports against the page line by line for E-016-1 (nonresident points and random) and M-001-1 (resident points): every level, applicant count and random license matched. Every pool-year's draws agree with its quota; the ~740 that go over are party applications (WGFD licenses every party member past the quota, whole-point parties included).
- **Fixed:** with trend columns on, desktop showed both tag-split lines ("2 random" and "6 by points · 2 random"): `.small` (later in the CSS) overrode `.tl-m{display:none}`. Now `.small.tl-m{display:none}`.
- **Declined by the owner:** hiding the empty "guaranteed at"/"split group" columns (and the year-by-year table's) in no-points pools. Blank columns are fine; keep the same columns in every pool.

## Idaho (in progress, started 2026-12-13)

The owner's decisions (2026-12-13):
- **Species:** deer, elk, pronghorn, moose, bighorn sheep, mountain goat, bear, turkey.
- **Hunts:** antlered and either-sex only. No antlerless, youth-only or outfitter-allocated hunts.
- **Pools:** Resident / Nonresident. **Results only**, no projection (`noProj`).
- Under construction (`"building": true`) until the owner has reviewed it.

**Build:** `python -P tools/draw-odds/build_idaho.py` downloads what's missing; `--assemble` writes `data/draw-odds/id-2026.json` and a local preview. `build_utah.py` then builds `draw-odds-idaho.html`. The sources and the typed bear and turkey tables are described in the script. The booklet PDFs are in `OneDrive\Documents\Hunting\DrawOddsData\idaho`, not in the repo.

**Rules** (IDFG 2026 big game booklet p108-110; 2025-26 moose/sheep/goat booklet p39-40):
- **Draw:** random, no points, 1st and 2nd choice; 2nd choices only get tags the 1st choices left. Then a second drawing without the nonresident cap (not turkey or spring bear, whose leftovers are sold).
- **Nonresident cap:** 10% of a hunt's tags for big game, and at most 1 in hunts of **19 or fewer**. Moose, sheep and goat: 10% per species, and at most 1 in hunts of **10 or fewer**. Turkey: 10%.
- **Unlimited hunts:** the hunt list gives 99999/999999 permits, which matched the booklet's 21 exactly (20 are on the page). `PermitAvailable` is only the tags drawn. `FIRST_ONLY` and `NR_LIMIT` in the build are typed from the booklet; **recheck both each year**.
- **Waiting period:** one year after drawing a limited antlered-only deer or elk hunt, or any limited pronghorn hunt; two years for moose, sheep and goat (goat: if not filled).
- **2nd-choice applicants** include hunters who had already drawn their 1st choice (elk 2142: 136 applied, 140 tags, 85 drew), so the page says "at least x%" or "tags to spare", not a plain percentage.

**Page:** `st.noPoints` hides the hunters panel and the guaranteed, split, creep and "vs past" columns, and swaps in Idaho's draw-step table, year-by-year table, notes and phone card layout (`table.nopts`).

**History:** hunt numbers move between areas, so `match_history` matches on area, kind, weapon and opening day. Earlier turkey hunts need the same number and area. Bear has no success rate (IDFG gives harvest but not hunters) and turkey's harvest table stops at 2021.

**Checked 2026-12-16:**
- Applicants and tags against a fresh download from IDFG: 1,755 hunt-years, 0 wrong.
- Tag counts of all 205 limited deer, elk and pronghorn hunts against the hunt list: 0 different.
- Harvest for all 365 hunts that have it: counts all match. IDFG's own success % disagrees with its counts for moose 3059 and 3060; the page works from the counts.
- All 8 species in both pools at 1,400 and 500 px: no errors or sideways scroll. Utah, Colorado and Wyoming render the same text as before.

### First review and fixes (2026-12-16, after the first push, 927a87f)

**Checked:** every hunt's dates, tags, area, weapon and sex against tables read separately from the booklets (moose, sheep, goat, bear and turkey included; spring 2026 bear against the 2025 booklet p74). All 8,796 numbers shown on the rendered page (tags, applicants, odds, tag change, harvest, year by year, 2nd choice, second drawing) recomputed from IDFG's raw files.

**Fixed:**
- **Mixed windows:** deer 1056 and 1060 are archery-only, then any weapon; they were filed under Archery. Windows now carry their own label, and the hunt goes under the widest weapon.
- **Elk 2145** was missing: either sex in November, antlerless in December. One antlered or either-sex window is enough to be shown.
- **History** no longer matches outfitter or youth hunts (deer 1008 in 2022, deer 1059 in 2022-23) or an opening day more than 23 days off (elk 2139 in 2022).
- **Notes added:** "Whitetail only" (6 deer hunts), "Limited access", and the hound permit on bear 8001.
- **Areas:** the draw odds call deer 1074 "41-2", turkey 9007 "54" and 9008 "60-2"; the booklet's names are shown (`BOOK_AREA`). Matching still uses the odds names.
- **Weapon buttons** for short-range weapons and archery or muzzleloader.
- **Harvest %** was rounded twice (49 of 58 showed 85%, not 84%).

### Second review and fixes (2026-12-23)

**Checked:** headless Chrome (driven over the DevTools protocol; headless Edge wrote no output that day) rendered all 8 species × both pools at 1,400 px (trend columns on and off) and 500 px with every hunt open: no JS errors, no sideways scroll, no NaN/undefined/mojibake. Every number in the rows, draw-step tables, year-by-year tables, tags lines and harvest (19,698 values) recomputed from the raw IDFG files: 0 wrong. IDFG's 2026 odds re-downloaded: unchanged. Every hunt in the odds files that isn't shown is antlerless, doe/fawn, youth-only or extra antlerless.

**Fixed:**
- **Nonresident view lists every hunt:** Idaho has no per-pool quota, so a hunt no nonresident applied for is still open to them (`st.noPoints` in the row filter).
- **"No one applied" vs "all missed":** a pool with 0 tags but applicants (deer 1016 nonresidents, 0 of 21; moose 3008 and 3059 residents, whose single tag went to a nonresident) shows 0% and "0 for N", sorts and filters as 0, and its 2026 year-by-year row shows the numbers. "No resident/nonresident applied" only when nobody did.
- **Deer 1085:** IDFG's 2025 odds call its area 29-2; the 2025 hunt list and booklet say 29-1 (same dates and 63 tags). `match_history` now also accepts the hunt list's area for a same-number match, which brings back its 2025 year and harvest. Nothing else changed.
- **Goat 6005 (27-2) was missing:** the booklet prints "Aug 30 -Nov 12"; the brochure pattern now allows a missing space around the dash. Nothing else changed.
- **Moose, sheep and goat rules** (booklet p39-40): second-drawing and leftover tags (and Super Hunt for moose) are exempt from both the lifetime rule and the two-year wait; the hunt notes and the notes section now say so.
- Smaller: the year-by-year "*" also marks rows where nobody in the pool applied; bear and turkey say why there's no success rate; "1 permit"; Idaho's trend button tooltip drops point creep; dash style in the bear dog notes.

**Known gaps:** booklet notes on the motorized rule, disease testing and short-range-only corners aren't shown (the page says so). Hunts that changed from either sex to antlered or bucks start fresh. Turkey history is thin, since hunts were renumbered and older season details aren't loaded. `ACCESS`, `BOOK_AREA`, `FIRST_ONLY`, `NR_LIMIT` and `BEAR_TURKEY` are typed; recheck them each year.

## Nevada (built 2026-12-23, under construction until the owner reviews it)

The owner's decisions (2026-12-23):
- **Start now on the 2025 draw** (NDOW's 2026 results by bonus point aren't published yet; the 2025 ones went up 2026-01-05). Show 2026 quotas and season dates. Switch to 2026 when NDOW posts it (expected January 2027). Under construction (`"building": true`) until the owner has reviewed it.
- **Species:** mule deer, elk, pronghorn, bighorn sheep (desert, California, Rocky Mountain), mountain goat, moose, black bear.
- **Hunts:** antlered and rams only: buck deer, bull elk, pronghorn horns longer than ears, rams, goat, bear, moose. No antlerless, ewe, spike, junior, depredation, management/1-horn ram, PIW, Silver State, Dream, Heritage, landowner or guided-nonresident hunts.
- **Pools:** Resident / Nonresident (separate quotas).
- **Forecast odds at each hunter's points** (not results only), backtested on 2022-2025 before it's shown.

**Rules** (2026 NV Big Game guide p10-14, 20; NAC 502.4189):
- **Draw:** a pure weighted lottery, no tags reserved by points: b² + 1 draw numbers, only the lowest counts. No guaranteed level.
- **Choices:** up to 5. Each draw number runs through that applicant's 1st-5th choices before the next number (2025 Res bull elk 061/071 late: 382 1st choices for 18 tags, yet 7 tags went to 2nd choices).
- **Waiting periods:** ram 10 seasons, bull elk 7, pronghorn horns-longer 3, goat 10, moose once in a lifetime, bear 5 if harvested; deer none.

**Sources** (ndow.org is WordPress; `wp-json/wp/v2/media?search=<text>` finds uploads):
- Bonus Point and Application Choice Trends PDFs (https://www.ndow.org/blog/bonus-point-data/), 2022-2025: per hunt (class + residency + weapon + unit group + season, no hunt numbers), successful and applicants by point level and choice 1-5. Blank cells are omitted in the text, so columns go by x-position.
- Nevada Big Game Hunt Data xlsx per year: quota, tags, unique apps, hunters afield, success.
- Quotas: CR 26-11 (2026, with 2026-27 seasons and hunt numbers). Seasons: CR 25-07 (+ amendment 1). Harvest: the 2025 hunt data xlsx and Harvest by Unit Group PDFs.
- Bear: CR 26-12 (its own regulation; hunt 6151 R / 6251 N, 38 / 4 tags, Sept 15 - Dec 1). Typed into `BEAR_2026` in the build; recheck each year.
- NDOW also posts a list of winners' names. It's personal data: never download or use it.

**Build** (`tools/draw-odds/build_nevada.py`; PDFs and xlsx cached in `OneDrive\Documents\Hunting\DrawOddsData\nevada`, parsed caches in `data/draw-odds/raw/nevada_bp_<year>.json`):
```
python -P tools/draw-odds/build_nevada.py              # download + parse the bonus point PDFs
python -P tools/draw-odds/build_nevada.py --assemble   # data/draw-odds/nv-2025.json + local preview
python -P tools/draw-odds/build_utah.py                # builds draw-odds-nevada.html with the other states
```
- **Checks built in:** each parsed hunt's point rows add up to its Total row (0 problems 2022-2025); the PDFs match the hunt data xlsx on applicants (0 differences 2023-2025; 2022's xlsx "Apps" is a different measure). xlsx quotas differ on 67 hunts because tags were added after the draw; the PDF quota is used.
- **Page hunts = the 2026 quota rows** (R and N rows of the same species, weapon, units, portion and season make one hunt), each matched to its 2025 hunt, then 2025 to 2024 to 2023 to 2022 (`match_all`: same unit set and dates within 25 days first, then a looser pass). 371 hunts; 3 new in 2026 (California ram 011/013 and 014, Rocky ram 091).
- **Split hunts:** a 2025 hunt split into several 2026 seasons (pronghorn 141, 143, 151-156 ALW: 300 resident tags Aug 22 - Sep 7 became two seasons of 169) gives its 2025 results to every piece, badge "Split in 2026", and `h.share` (tags share) divides its applicants in the forecast.
  A 2026 season that overlaps the 2025 one also counts as a piece (California ram 068: Sep 1 - Oct 31 became Aug 20 - Sep 30 and Oct 1 - Nov 10).
- **Portion pass** (`portion_match`, third pass of `match_all`): same units, weapon and dates when only the portion wording differs, the closest-dated candidate, and only when neither year has a sibling portion opening the same day. It joins the hunt data xlsx's "104, 108, 121" to the draw report's "104, 121, North portion of 108" (14 elk/pronghorn hunts had no harvest without it), and desert ram 173 (northwest portion in 2025, whole unit in 2026). It keeps desert 181 East from taking 2022's whole-unit 181.
- **"Changed in 2026" note** (`change_note`): a hunt matched to a 2025 hunt with other units, another portion or an opening more than 10 days apart says what 2025 was (desert 131 had 164; desert 173 was the northwest portion; pronghorn muzzleloader 141 ran Aug 15-21). Split hunts get the split note instead.
- **Harvest tags** count pools where nobody went afield (deer 201 NR muzzleloader). Desert ram 213 R issued 0 tags in 2025 (xlsx), so it has no harvest.
- **Unit labels** are rebuilt from the unit set when they're plain numbers (`unit_label`), so R and N tables that space or order them differently group as one unit.
- **Season years:** CR 26-11 covers the 2026-27 seasons; a season opening January-June is in 2027.

**Page (`st.lottery`):** columns are Hunt · 2026 tags · 2025 applicants (1st choice) · 2025 1st-choice draw rate · 2025 harvest · [Tag change] · <Name>'s 2026 odds. Guaranteed, split, point creep, vs projected and projected columns are hidden (`LOTTERY_HIDE`): no level is ever sure. Data per pool: `rows` = 1st-choice `[points, applicants, drew, 0]`; `quota = [2025 quota, 0, 1st-choice winners]`; `next = [2026 quota, 0, expected 1st-choice tags]`; `choices` = the 2025 totals by choice 1-5. `RAND.nv` weight p² + 1 (non-linear). Badges: 10-year wait (rams, goat), Once in a lifetime (moose), Split in 2026, New in 2026, Weapon limits (deer 203), footnote notes.

**Forecast (chosen 2026-12-23 by backtest):** roll forward like Utah (2025 winners out, everyone else +1 point, the same new 0-point applicants), 1st-choice tags = 2025's 1st-choice winners scaled by the quota change (species' average share where 2025's 1st choices drew none), then solve P = 1 − e^(−(p²+1)·t). Weight fit on 2023-2025 1st-choice winners: p²+1 log-likelihood −18,760 vs p+1 −19,625, p³+1 −19,794, flat −22,560. Among forecast methods (same competition × quota ratio, roll forward, 2-year mean), roll forward had the lowest draw-rate error and least bias. `backtest()` runs on every build and the page shows it: at point levels with a real chance (10%+), 2023-2025, the forecast missed by 8.9 percentage points on average vs 13.7 for last year's rate at the same points (73% vs 58% within 10 points; better in every species with data). Verified: the page's odds match an independent Python solve on all 1,306 rendered cells; every hunt's 2025 rows equal a row set in NDOW's 2025 report.

**Review 2026-12-29** (independent scripts, not the build's own parsers): CR 26-11 re-parsed from its text matched every page quota and season (647 hunt-pools; 0 quota, date or year differences, no in-scope row missing). Each hunt's 2025 rows trace to exactly one NDOW 2025 hunt, and the 1,866 earlier-year pools to one 2022-2024 hunt with the same units and weapon (date moves are NDOW rotating seasons). Harvest matches the 2025 xlsx on all 365 comparable hunts. Rules checked in the 2026 guide and NAC 502.345/.364/.4189: waiting periods (per ram subspecies), points² + 1, lowest number, five choices, points forfeited after two years without applying.

**Second review 2026-12-30:** NDOW had posted nothing new (no 2026 bonus point data, no CR 26-11/26-12 amendment); all 78 in-scope PDFs linked on the bonus point page are used. Every number in every hunt's row and detail (point table and its forecast column, year by year, hunter odds, draw-numbers sentence, tags lines, harvest; 123,294 values over 649 hunt views) recomputed from the data with an independent solve: 0 wrong. Fixed:
- **California ram 035 history:** NDOW renamed the portions (035D/E "West/East Portion" in 2024, "Jacksons/Bloody Runs" from 2025; CR 26-11 defines D as west of Bottle Creek Road). `PORTION_ALIAS` maps them for matching only (hunt codes unchanged), which brings back both hunts' 2024 resident year.
- **"No tags that year" vs not linked:** a year linked for one pool only, where NDOW did draw the other pool in overlapping units (035 residents, whole unit in 2022-23), is marked `hist[y].nolink` and the page says "not comparable: that year's resident hunt covered other units or portions". Desert 243 nonresidents really had no tags before 2025 and still say so.
- **Fractional 1st-choice tags:** 101 pools expect under one tag for 1st choices (117 use the species' share because 2025's 1st choices drew none). The detail said "about 0 tags" next to 32% odds; it now says "about 0.4 of a tag" (`nvTags`), and the forecast text says when the species' share was used.
- Known and left as is: elk muzzleloader 4156 (075) shows "1 tag issued" for a 3-tag 2025 hunt; that's NDOW's xlsx (quota 3, tags issued 1), while the draw report shows 3 drawn.

**Third review 2026-12-30 (after pushing ca8977e):** every CR 26-11 footnote checked against the hunts it marks. Fixed: the parser only read lettered "That portion / This unit" footnotes, so these were missing and now show as hunt notes: "Interstate hunt with Utah" on elk 091 (ALW, archery; `*`) and Rocky ram 091 (`A`, Box Elder/Pilot Mtn Unit); NTTR requirements on desert 280-282 (`***`: background check, age 14, Nellis briefing, party of 5); NAS Fallon on desert 181 East (`*`); "mature ram numbers unknown" on desert 271/242 (`**`); limited access across private land on California 022 (`*`); the 5-day moose skull check (starred `Hunt 10151*` header, `hstar`); the questionnaire deadline on Rocky 115. Star keys match an exact star count on the row (`(?<!\*)\*{n}(?!\*)`); only a key's first block is kept; deer 203's firearm footnote stays the "Weapon limits" note. Antlerless, depredation and management-ram footnotes (066 A, 113 D, 081 A) belong to hunts not shown. UI driven headless (`cdp_ui_nv.mjs` in the scratchpad): species and pool buttons, points, every sort both ways, search, weapon buttons, the odds filter, adding/renaming a hunter, stars and only-starred, and reload persistence all work; a number filter is kept in the URL, so it survives a reload and a species switch (with blank points the odds column says "add points" and the filter hides every row; the filter chip and "Clear filters" stay visible).

**After NDOW posts the 2026 bonus point data (~January 2027):** set `YEARS = range(2023, 2027)`, `DRAW_YEAR = 2026`, `DRAW_YEAR_NEXT = 2027`, add the 2027 quota regulation (`QUOTA_2026` → next year's CR) and bear regulation, rerun download, parse and assemble. Delete the old `nv-2025.json` only after checking the new one.

## New Mexico (built 2026-12-30, under construction)

`tools/draw-odds/build_newmexico.py` builds `data/draw-odds/nm-2026.json`, and `build_utah.py` builds it into `draw-odds-new-mexico.html`. `states.json` has NM `"building": true` until the owner reviews it.

```
python -P tools/draw-odds/build_newmexico.py             # download any missing sources, parse anything not yet in data/draw-odds/raw
python -P tools/draw-odds/build_newmexico.py --reparse   # re-parse every source into raw/ (--refresh also re-downloads)
python -P tools/draw-odds/build_newmexico.py --assemble  # raw/ -> nm-2026.json + local _preview-new-mexico.html
```

**The owner's decisions (2026-12-30):**
- **Basis:** the 2027-28 hunts. NMDOW renamed every hunt code for 2027 (`DER-2B-R3-FAD-PUB`; pronghorn's prefix went from ANT to PRG). Each 2027 hunt is matched to its 2026 hunt (old codes like `DER-1-101`), and back to 2022. Switch to 2027 results after the April 2027 draw.
- **Species:** deer, elk, pronghorn, bighorn sheep (rams), oryx, ibex, Barbary sheep, javelina, bear, turkey. Oryx, ibex, Barbary sheep and javelina have no icon.
- **Hunts:** public draw (`PUB`), antlered and either-sex bags only. No antlerless, youth, mobility-impaired, military, private-land or veteran hunts, and no OTC hunts.
- **Odds:** a 2027 estimate of the 1st-choice chance per pool, with 2026's actual 1st-choice odds beside it.

**Draw facts the page relies on:**
- **The draw:** random, with no points. Up to 3 choices; deer and elk can add a 4th, which is any hunt for the same weapon with licenses left. Applications are drawn in random order, and each runs down its own choices before the next.
- **Pools:** the statute gives at least 84% to residents, 10% to an outfitter pool (residents or nonresidents with a registered outfitter) and 6% to nonresidents. WMA hunts are residents only.
- **The split rule used for 2027:** R = ceil(0.84 L), O = ceil(0.10 L - 0.5) clamped, N = the rest. A hunt is residents only if the booklet text matches /Residents? Only/i.
  - **Residents-only hunts** keep the outfitter pool, for residents applying with an outfitter: O = ceil(0.10 L - 0.5), N = 0, R = the rest.
    - This matches NMDOW's 2026 draw on 60 of 77 residents-only hunts; the other 17 had no outfitter licenses drawn because the pool went unfilled.
    - Over 2022-2026 it's exact on 366 of 433 such hunts with outfitter demand, against 234 for the first version (all to residents).
  - The backtest's "pool rule exact" is now 1,842 of 2,080 fully drawn hunts. It counts a different set of hunts than the first version's 2,024 of 2,223; the rule for other hunts didn't change.
- **Fee tiers:** S standard, Q quality, HD high demand. Q and HD hunts get notes.

**Sources** (cached in `OneDrive\Documents\Hunting\DrawOddsData\newmexico`; `FILES` in the builder lists each with its wpdmdl id):
- **Drawing odds reports 2022-2026:** xlsx, read by header names. Per hunt: licenses, 1st/2nd/3rd-choice applicants per pool, and licenses drawn per pool by choice (1st-4th).
- **Bear and turkey reports:** separate files.
  - From 2023 on, they give only the licenses each pool drew, not which choice drew them (`byChoice` false). For those hunts the page counts every license as a 1st choice and marks the odds "≤", at 100% too.
  - The 2023 file is a PDF (`parse_bt_pdf`).
    - Wrapped descriptions start on the lines above the code line, and the parser joins them.
    - Pool totals come from the R%/NR%/O% columns × licenses. For turkey, the three "drawn" columns before them are by choice, not by pool (TUR-1-105 showed 6 "NR" licenses with no nonresident applicants); for bear the two agree.
- **The 2027-28 booklet** (`book27`): code, unit, area, weapon, dates, fee tier, licenses (None = TBD, "U" = unlimited) and bag.
  - Wrapped codes and dates are rejoined.
  - Header footnote marks are stripped: units run 2-59, so "Unit 82" is unit 8.
  - Bighorn area tables are on pp. 116-118 (`bhs_areas`). Some bighorn areas are "TBD", so `lic27` is null.
  - **Wrapped codes:** a code can wrap with a qualifier before the type ("ELK-53ECP-R1-MB- S 80" + "Cerro portion PUB").
  - **Qualifier lines:** a row's qualifier lines ("Mimbres" + "WMA only / NM" + "Resident Only") are joined, at most two such lines and never across a page ("\f" marks page breaks).
  - **Area limits:** `area_limit()` turns the qualifier into `place` text on the page, e.g. "Unit 24 · Mimbres WMA only" and oryx "Rhodes Canyon"/"Stallion Range". `clean_area()` drops booklet cross-references ("see page 45", "CWD detected …").
  - **Youth hunts:** bear codes have no type, so a youth bear hunt is spotted by "Youth Only" in its weapon text (BER-1-100) and left out.
- **The 2026 booklet** (`book26`): used for links. Pronghorn codes are listed twice (public and private tables); `pick26` chooses the listing by licenses. A page's legend box ("Youth Only Season Dates") stops a row's qualifiers; before that fix, DER-1-433 read as a youth hunt.
- **2025-26 harvest reports** (`parse_harvest`):
  - **Lines:** rebuilt from characters with `pdf_lines`.
  - **Pronghorn:** has public and private rows under one code; the row whose licenses match the 2025 draw is used.
  - **Bighorn:** read with `extract_tables` (public ram rows only) because the text layer is out of order.
  - **Swapped rows:** an antlered-only hunt whose row shows 0 males, more than 0 females and licenses that don't match the 2025 draw is a row NMDOW swapped. ELK-1-244's row is really the antlerless 1-245's, so ELK-7-R1 shows no harvest rather than another hunt's.
  - **Turkey:** the report is by unit, so turkey shows no harvest.
  - **Bear:** there is no bear harvest report.
- **Parsed copies:** everything is parsed into `data/draw-odds/raw/newmexico_{odds_2022..2026,hunts_2027,hunts_2026,harvest_2025}.json`, which are kept in git.

**Linking** (`link_2026`, then `chain`):
- **2027 → 2026:**
  - **Bear:** keeps its codes.
  - **Bighorn:** `BHS_LINK` maps RM to BHS-1-201 and desert to BHS-1-204.
  - **Everything else:** same species, weapon and bag, and a 2026 PUB hunt.
    - With the same units: opening within 14 days, or within 25 days if the licenses are also the same.
    - With the same units and licenses, a season moved up to 30 days still links, with a "Season moved" note (pronghorn bow C21/C22/C25: Aug 15 → Sept 11).
    - With different units: the units must overlap (or one side is statewide), with the same licenses and opening within 14 days.
  - Ties are settled greedily by score.
  - **Crossed links:** links must keep season order within a unit, weapon and bag. Where two cross (elk 49 R2 and 4HR R2 → 2026 Oct 10), the one with the bigger date gap is dropped, as in the other units where 2026's Oct 10 rifle hunt has no 2027 match.
  - **Split hunts:** a 2026 hunt split into parts on the same dates, whose units add up to its units and whose licenses add up to its licenses, links every part (`SPLIT`).
    - Barbary sheep "GMUs 29, 30" became unit 29 and unit 30 hunts: 25 + 50 = 75 and 75 + 125 = 200.
    - The parts get `split` = [total licenses, codes] and a "Split hunt" note. The estimate scales by the parts' total, and the 2026 numbers are the combined hunt's.
  - **Turkey bag:** 2026 bag `2VB` maps to BT. TUR-8 (Sandia) is the one draw hunt with a limit of two bearded turkeys in both years; the page says "Two bearded turkeys".
  - Hunts without a match are "New for 2027", with no history and no estimate.
- **Back years:**
  - **2023-2025:** the same code with a similar description (`similar` ignores the "Permit bag limit is ..." sentence), and the same bag or else the same licenses. NMDOW's 2023 bag column is scrambled for some deer hunts (DER-3-325 "ES", FAMD/FAWTD swapped).
  - **2022** (`link_2022`): another rule cycle, which renumbered and reused most codes. The page marks those rows "*". A 2022 hunt links only with the same species and weapon prefix, the 2026 bag, and the same `area_words` (unit set plus place words, keeping "except"). Then, in order:
    1. **Same code:** the same code with the same licenses and applicants within half. Pronghorn kept most codes; oryx didn't (2022's ORX-1-120 isn't 2023's).
    2. **Whole groups:** whole groups zipped in code order, against *all* of 2023's hunts with that key, not only those still running. The license lists must agree and every pair's resident 1st-choice applicants must be within 60%. This settles elk 21B (290/291/292 = 10/15/25 = R1/R2/R3) and deer 24 bow whitetail.
    3. **Mutual best:** otherwise a mutual best match by applicants (within 40%, licenses within 25%, clearly closer than the next both ways) across all of 2023's hunts with the key.
  - **Unclear 2022 matches get no 2022 year.** A hunt that split later (ELK-1-370, 60 licenses, became two of 30) matches neither part.
  - **2022 coverage:** 475 hunts. Three independent rounds on 2026-12-31 checked the earlier versions hunt by hunt and every flagged error was fixed. The final rule changed no reviewed match; it dropped 24 unclear ones and added 8 whole-group matches.
- **Full review 2026-12-31:** three independent agents, each with its own parsers, covered the hunt list and links, every draw and harvest number, and the page against the data. Their findings were fixed, re-checked over two more rounds, and the checks came back clean.
- **Second full review 2026-12-31 (after the first was pushed):** the same three-agent split. Numbers: every draw, harvest, license and estimate figure matched NMDOW. Fixed:
  - **Weapon type is `"Any weapon"`**, not `"Any Legal Weapon"`: the template's `WTYPE_ORDER` only knows the first, so rifle hunts had no weapon button at all. A new wtype must be in `WTYPE_ORDER`.
  - **Two-digit hunt numbers** (ORX-STW-R10) didn't parse, so that hunt was missing. `NEW_CODE` allows `\d{0,2}`; inside an `rf""` pattern write `\d{{0,2}}` (a bare `{0,2}` is read as an f-string expression and silently broke seven hunts during the fix).
  - **Summary applicants** count a split hunt's combined 2026 applicants once (Barbary sheep R 14,639 → 9,407).
  - **Tag change** for New Mexico is the hunt's total licenses (2027 vs 2026, and vs 2025's `hist.lic`), computed for every pool; a pool's drawn count moved with leftovers (JAV-STW-R1 residents showed −98 with 1,100 licenses both years). The page's notes explain it.
  - **Links:** the crossed-link group key includes `area_limit()` of the weapon text, so oryx Rhodes Canyon and Stallion Range (both unit 19W) no longer cancel each other; ORX-19W-R2-ES and -BHO now link ("Season moved").
  - **Area text:** headers wrapped after a comma are joined (BER-1-104 "…WMAs, and Valle Vidal"); a weapon line ending in "," takes the next line (JAV "Statewide, except GMU 28"); `area_limit()` keeps a "Statewide … except" limit; oryx statewide hunts show "Statewide / Off-range". Bighorn area rows join a wrapped name ("San Francisco River / Turkey Creek") and label youth-only dates ", youth hunters only" (the booklet lists them under the public code).
  - **Text:** the draw box says most (not all) WMA hunts are residents only (BER-1-104 is open to all); Utah's "Bear seasons" note now only shows where bear hunts use season types (it also showed on Idaho); "outfitter pool" wording; "capped at 100%" only when the scaling passed 100%; hunter/hunters plural; the Licenses TBD note no longer dates itself; search also matches the 2026 code when the query looks like one ("ELK-1-2", a digit after the second dash; "ELK-2-" stays the new unit-2 prefix).
  - **Left as is:** the 2026 odds column shows "0% · 0 for 23" where a pool had no 2026 licenses (true; the estimate column says "—"); the ELK rifle restructure and ELK-51-M1 (season moved 8 weeks) stay "new"; unit 12 elk links by date, not license order.
  - **Draw numbers:** match on 8,658 pool records.
  - **Harvest:** 619 of 619 match.
  - **Booklet:** the list (677 hunts since the second review added ORX-STW-R10) and every field match.
  - **Display:** no rendering errors.
  - **Scripts:** `rev_links/`, `rev_nums/` and `rev_page/` in that session's scratchpad.
- **Checked 2026-12-30** by an independent agent against the source files: 2026 and history numbers matched on all 675 hunts, `lic27` on all 636 readable lines, 40 sampled links were plausible, and harvest matched 525 of 525. Two known oddities remain:
  - In the 2024 report, the BHS-1-204 nonresident 2nd-choice drawn cell is the letter "a"; it's read as 0 (the pool total of 1 comes from the total columns and is right).
  - The BHS-RM area label loses its wrapped "Turkey Creek)".

**The estimate** (`estimate`; JS `estOf` and `estText`):
- **Formula:** est = min(1, rate26 × lic27 / lic26), where rate26 = 1st choices drawn ÷ 1st-choice applicants for the pool. It assumes 2026's applicants again.
- **Edge cases:** a pool with no 2027 licenses shows "no tags". TBD licenses use 2026's number.
- **Backtest, 2022→2023 … 2025→2026** (mean miss in percentage points):

  | Pool | Estimate | Repeat last year's rate | Pools tested |
  |---|---|---|---|
  | Residents | 5.8 | 5.8 | 2,847 |
  | Nonresidents | 7.0 | 6.9 | 1,966 |
  | Outfitter | 12.5 | 12.6 | 1,670 |

  Scaling by each pool's own licenses was worse (nonresidents 10.2), so the estimate scales by the hunt's total licenses. The page shows this backtest in "About the 2027 estimate".
- **Estimate kinds** (`est[p][2]`):
  - `rate`: the formula above.
  - `open`: every 1st choice drew and the hunt had licenses left over in 2026, and 2027 has at least as many licenses as were drawn in 2026 (changed 2026-12-31 from "at least 90% of 2026's licenses", which scaled DER-25-M1 to 88.9% with 40 licenses for 31 drawn). The estimate is 100% rather than scaled down. Estimates are stored to 7 decimals, so the table never shows 3.5% beside a 2026 rate of 3.6% with the same licenses.
  - `nofirst`: no 1st-choice applicants in 2026.
  - `nolic26`: the pool had no licenses in 2026. No rate and no estimate, shown as "—" rather than 0%. A pool with no 2026 licenses **and** no 1st-choice applicants is `nofirst` instead ("no 1st choices in 2026"); only pools that had 1st choices but no licenses are `nolic26`.
  - `none`: no licenses for the pool in 2027.
  - `new`: no 2026 hunt.
- **Small lines in the table:**
  - Under 2027 tags: "2026 drew: x". It's what the pool drew, not a license change, so it has no up/down colour.
  - Under harvest: "about x taken · y licenses". NMDOW's % is among hunters who reported, so "x of hunters" didn't always agree with it.

**Template** (all behind `st.est`, so the other states are unaffected; their rendered text was diffed before and after with no changes):
- **Pools:** a third pool, "O" (Outfitter).
- **Columns:** an est column "2027 est. 1st-choice odds", with "2026 1st-choice odds" beside it.
- **Detail view:** a choice table (`nmDrawHtml`), a year-by-year table plus a 2027 est. row (`nmYbyHtml`), tag lines with the estimated split, harvest text, bighorn areas, and `h.place` (the booklet's area wording, shown under the hunt when it says more than the unit).
- **Starred view:** `renderStarredNM`.

**Testing:**
- Scratch scripts `nm/cdp_check_nm.mjs` (10 species × R/N/O × 1400/500 px: errors, overflow, bad tokens) and `nm/cdp_ui_nm.mjs` (pool switch, every sort, search, weapons, est filter, stars, reload, every species and pool).
- Both passed on 2026-12-30. The only console error is `site.webmanifest`, which fails over `file://`, as on every page.

**After the April 2027 draw:** add the 2027 odds report to `FILES` and `ODDS_XLSX`, set DRAW_YEAR 2027 and NEXT_YEAR 2028, and use the 2028-29 booklet. The 2027 codes then link to themselves, so `link_2026` is only needed again if NMDOW renames codes.

## Backlog / ideas (owner agreed to "later")

- **Owner to look up by hand (2026-12-06): Wyoming deer 130-1 and 141-1.** WGFD's 2025–26 draw reports call them "ANTLERED MULE DEER F…" (2022–23: "…MULE DEER O…"), while the 2026 season chapter (p14) says "Antlered mule deer or any white-tailed deer", which the page follows. If the license is really "four (4) points or more", it changed in kind and should get a "Changed" note.

- Possibly calibrate pronghorn and general deer differently, since drop-ins didn't help there.
- A flat-number-per-hunt drop-in variant was never backtested. The owner asked; it was offered, not done.
- **Drop-ins per weapon type: tested 2026-11-25, not worth it.** The same leave-one-year-out backtest compared rates per species × weapon type (and weapon rates shrunk toward the species rate, K = 25–200 bonus tags) against one rate per species.
  - Residents, average miss: LE elk 1.053 vs 1.053, LE deer 0.963 vs 0.955; worse for bison, goat and sheep, whose small weapon groups (7–17 cases) are noisy.
  - Nonresidents: worse for LE elk (1.66 → 1.74).
  - Pronghorn improved slightly (0.725 → 0.697) but still lost to no drop-ins (0.660).
  - The owner agreed (2026-11-25): keep one rate per species; don't revisit without new data.
- **Link preview:** `og:`/`twitter:` tags in the template head point at `img/drawodds-og-<state>.jpg` (1200×630), and the picker's at `img/drawodds-og-states.jpg`. Both are rendered from `tools/draw-odds/og-card.html` with headless Edge (see the comment in that file). Re-render them if the pages' look changes a lot. The static `<title>` is "<State> Draw Odds | Elevation Technology", so crawlers that don't run JS get the right name.
- **State picker and switcher (built 2026-11-25, owner's design):**
  - **Picker:** the map covers the West only plus Kansas. Washington and California are dim outlines for context, not clickable, with no label. Any map state not in `states.json` shows that way, so adding one to the list is all it takes to label it. Working states are orange links; the others say "Coming later". A list beside the map (below it on phones) repeats the states with their draw system. If this browser has hunters with points, Utah's row says "Your points are saved". Under the intro it has the same "Check out these other useful apps:" strip as the state pages (added 2026-11-25). Its clicks count in `referrals_drawodds` as placement `top`, mixed with the state pages' top strip, because the table's check constraint only allows top/detail/after. A separate `map` placement would need the constraint changed in Supabase first.
  - **Switcher:** each state page has a "State: Utah ▾" button at the top right of the title (on phones a compact "Utah ▾" beside the eyebrow). It lists working states, the coming ones (greyed) and "All states (map) →".
  - **Under construction** (owner's request, 2026-11-25): a state with `"building": true` in `states.json` (Colorado now) is clickable on the map (orange dashed outline, "Under construction") and in the list. Clicking shows its `notice` text above the state list instead of opening a page; `draw-odds.html#co` opens it on arrival. The state pages' switcher lists it as "Under construction", linking to that. When the state goes live, set `"live": true` and drop `building`/`notice`.
  - **Published while under construction** (owner's request, 2026-11-26): a `building` state that has data is built to its page (`draw-odds-colorado.html`) so visitors can reach it.
    - **Map:** the notice gains a "Continue to Colorado →" button.
    - **Page:** shows a dashed "Colorado is under construction…" banner (`#buildBanner`, from `states.json`) under the title.
    - **Until the owner reviews it:** keep `building: true`. The local-only `_preview-*.html` is no longer needed for Colorado.
  - **Saved points:** hunters and points sit in one localStorage (`drawodds:` keys) shared by every state page. Utah's species keys (`le-elk`, …) are unprefixed. A new state's species keys must not clash, so prefix them (e.g. `co-elk`).
  - **Site copy:** apps.html and index.html still say "Utah" (true while it's the only working state). Update them when the second state goes live.
- Separate Colorado and Wyoming pages. Colorado uses preference points; Wyoming uses preference plus random.
- Offered 2026-11-24 and skipped "for now": every hunter's odds as columns in the main table, a "best odds" panel (the active hunter's top hunts across species), and a CSV download of the filtered table.
- Phone ideas offered and skipped: "x pts short" under the odds; a "(DWR: any legal weapon)" note on Rifle hunts.
