# errata: report

errata is a benchmark of real numeric errors in SEC earnings releases. Each case is an original earnings release (8-K Item 2.02, EX-99) that the company later replaced with a revised release in an 8-K/A. A checker sees the original release and the 10-Q or 10-K for the same period. The answer key is every number in the original that the revision changed.

The dataset has 235 cases with a non-empty answer key, 82 in dev and 153 in test. 62 of them are marked `needs_review` and left out of scoring, which leaves 173 clean cases: 65 in dev and 108 in test. The clean cases hold 1,611 changed numbers. 1,036 of those are checkable, meaning the 10-Q or 10-K holds a value that rounds to the corrected number; 998 pass the stricter exact-match test.

## Changes after the first build

The first build had 253 cases. A read-through of the key (see "Manual check" below) led to these changes:

- One parenthesis now makes a number negative. Before, a number needed both "(" and ")", so a footnote marker written `( 3)`, `(1` or `1)` in one release and `(3)` or `(1)` in the other looked like a sign change. That put 91 false entries into 7 cases. Gulf Island went from 22 entries to 5 and NIQ from 134 to 76. Cato's only entry was one of these, so Cato dropped out.
- A changed number is checkable if the 10-Q/10-K contains a value that rounds to the corrected number at the precision the release wrote it. The exact-match flag from the first build stays as `checkable_exact`, and the scorer reports both.
- Liberty Global, Primis Financial (all three of its cases) and Ashford Hospitality Trust are excluded. Their 8-K/As rewrote the release instead of correcting it.
- Scoring leaves out cases marked `needs_review`.
- A changed number with no single counterpart in the revision now goes to a separate `unpaired` list in `labels.json` instead of the key. The case stays flagged, and unpaired numbers still count toward the 15% threshold. Twelve flagged cases had only unpaired numbers, so their keys are now empty and they dropped out. NIQ, Kopin and Thermon are among them.
- Month names in capitals now count as dates, so "JULY 24, 2024" is no longer a number. That took a release-date change out of Finward's key and the only unpaired number out of Gap's. Gap is now a clean case: its 8-K/A swaps two EPS ranges that the original had transposed.
- The 42 cases flagged only for unpaired numbers were read by hand. The 23 whose key holds only real corrections are back in scoring (see "Cases flagged only for unpaired numbers").

Three things stay as they were. The 37 hits with no original 8-K on the same report date and the 19 amendments with no EX-99 stay dropped. Corrections to dates are ignored, because dates are not numbers in this benchmark.

## Funnel

| stage | count |
| --- | --- |
| full-text search hits (documents, summed over queries) | 1125 |
| distinct 8-K/A filings | 976 |
| with Item 2.02 | 406 |
| paired with an original 8-K and a 10-Q/10-K | 362 |
| with a full revised release | 329 |
| excluded as rewritten releases (Liberty Global, Primis, Ashford) | 5 |
| with a non-empty answer key | 235 |
| of which needs_review | 62 |

| dropped at | reason | count |
| --- | --- | --- |
| item_202 | no earlier 8-K with Item 2.02 and the same report date | 37 |
| paired | 8-K/A has no HTML or text EX-99 | 19 |
| paired | revised exhibit is Nx the original's length | 14 |
| item_202 | no 10-Q/10-K filed on/after release for a period in the prior 120 days | 7 |

| review reason | cases |
| --- | --- |
| some changed numbers have no single counterpart in the revision | 44 |
| N of numeric tokens changed | 21 |
| note mentions numbers in neither the diff nor the revision | 21 |
| no explanatory note found | 4 |
| exhibit numbers differ | 2 |

| split | cases | companies |
| --- | --- | --- |
| dev | 82 | 75 |
| test | 153 | 141 |

## Scoring

The checkers ran on dev only, onus twice. The table counts the 65 clean dev cases.

| checker | checkable caught | exact-match caught | flags | flags per document |
| --- | --- | --- | --- | --- |
| string match | 232 of 292 (79%) | 229 of 286 | 12,168 | 187 |
| onus 0.1.0, `--no-llm` | 237 of 292 (81%) | 232 of 286 | 13,481 | 207 |
| onus 0.1.0, with its model tier | 237 of 292 (81%) | 232 of 286 | 13,667 | 210 |

String match flags every number in the release whose digits never appear in the 10-Q/10-K. onus ran at commit `73df447`, once with `--no-llm`, which runs only its deterministic tier for numbers, dates and small counts, and once with its model tier on its default model, Claude Sonnet 5.5. The model run used an API key the author supplied.

The model tier caught no extra changed numbers and added 186 flags on the clean dev cases. Across all 82 dev cases it raised 328 model findings (296 ONS101, a claim the evidence does not support, and 32 ONS102, a claim it contradicts) and cleared 36 small counts. Its claim extraction also changed which numbers count as claims, which removed 57 number findings. This matches onus's README: the model tier cannot clear a number that the deterministic tier failed. A model run is not deterministic, so a rerun can differ slightly.

onus catches five more changed numbers than string match and raises about 11% more flags, or 12% with the model tier. On these cases it does not catch a similar share with fewer flags. Both checkers flag about a third of every release: the clean dev releases average about 610 numbers, and string match flags 28% of them when the evidence is a 10-Q and 34% when it is a 10-K, against 31% and 38% for onus. Much of that is numbers a 10-K or 10-Q never prints in that form, such as Q4 figures (a 10-K reports only the full year), non-GAAP measures and margins.

Of the 17,413 findings onus raises with `--no-llm` across all 82 dev cases, 16,164 are ONS001 (a number not in the evidence), 643 are ONS002 (a date or period) and 606 are ONS003 (a small count). Counting ONS001 alone would cut its flags by about 7%.

Including the `needs_review` cases (82 dev cases), string match catches 558 of 728 checkable changed numbers at 189 flags per document, and onus catches 584 of 728 at 212 (215 with the model tier).

Per-case results are in `results/string_match_dev.md`, `results/onus_numbers_dev.md` and `results/onus_llm_dev.md`. No checker was run on test.

## Manual check

Claude did this reading, not the author. It checks the pipeline. It does not replace reading the cases yourself.

### Beyond Meat

The 8-K/A note names three corrections: the loss on write-down of assets held for sale, earnings allocated to participating securities, and full-year diluted weighted average shares. It also covers their effects on the statements, the reconciliations and the per-share figures. All 85 entries in `labels.json` trace back to one of the three.

- The write-down rose by 886 thousand, from 48,101 to 48,987. That moves operating expenses, loss from operations, income before taxes, net income, adjusted EBITDA and the margins built on them, in both the Q4 and full-year columns. On the balance sheet, assets held for sale, total assets and the accumulated deficit move by the same amount.
- Full-year earnings allocated to participating securities went from (41,178) to (41,012), and full-year diluted shares from 181,324,268 to 180,919,958. With the warrant lines of the diluted EPS reconciliation, diluted EPS moved from $(1.86) to $(1.83) for the year and from $(0.29) to $(0.28) for Q4.
- Three balance sheet and cash flow changes are not named in the note. Non-current prepaid lease costs went from 43,526 to 40,931 and other non-current assets from nil to 2,595, which sum to the same total. A cash flow row labelled "Taxes" went from $2 to nil.

None of the entries looked like a shifted table. The errors found by hand before this project are not in the repository, so this check could not compare the key against them. Any of them missing from `labels.json` is a miss.

### Ten dev cases

Five clean cases and five marked `needs_review`, none of them among the examples below. For each, a sample of entries was compared line by line with the revised release.

| case | flag | reading |
| --- | --- | --- |
| `dover-corp-2022-01-27` | clean | Q2 and Q3 bookings growth percentages corrected, as the note says. Real. |
| `gulf-island-fabrication-inc-2021-08-11` | clean | Q1 cost of revenue was overstated, which carried into gross profit, operating income and EBITDA. 17 of its 22 entries were footnote markers; the sign fix removed them and left 5 real entries. |
| `msg-knickerbockers-corp-2020-08-17` | clean | Discontinued operations were reclassified, with noncontrolling interests split out. The numbers did change, but this is a presentation restatement more than a typo. |
| `robinhood-markets-inc-2026-10-28` | clean | The tax effect of non-GAAP adjustments had the wrong sign, which changed adjusted net income. Real. |
| `cadre-holdings-inc-2026-08-07` | clean | The last-twelve-months adjusted EBITDA column was miscalculated. Real. |
| `altra-industrial-motion-corp-2021-02-16` | review | The segment reconciliation correction ($112.8 to $106.2) is real. The numbers with no counterpart, such as $204.2 and two dash cells, come from rows the revision restructured. They are now outside the key, and the case is back in scoring. |
| `traeger-inc-2023-08-08` | review | Real adjustments to other income, the cash flow hedge and net loss. The full read later found a renumbered footnote marker in the key, so it stays flagged. |
| `medtronic-plc-2021-06-25` | review | The currency impact line in the non-GAAP reconciliations had the wrong sign, as the note says. Real, but the full read later found one row paired across the wrong columns, so it stays flagged. |
| `thermon-group-holdings-inc-2024-02-01` | review | The note says only the headline wording changed. All 8 changed numbers are balance sheet numbers with no counterpart in the revision. Noise. Now that unpaired numbers are kept out of the key, its key is empty and the case is gone. |
| `ehealth-inc-2019-02-25` | review | Non-GAAP net income corrected from 33,593 to 35,659 thousand, as the note says, plus some unpaired noise. Back in scoring. |

In the sampled entries, every one with a counterpart in the revision was a real correction, and the numbers with no counterpart were mostly noise. Those numbers now sit in the `unpaired` list, outside the key.

A sweep of all cases for entries that differ only in parentheses or sign found 160 in 27 cases before the sign fix and 67 in 18 after. The remaining ones are real sign corrections (SolarEdge, Robinhood, Medtronic, SR Bancorp, E.W. Scripps and Blue Ridge's EPS among them), with two exceptions: Community Financial, where a footnote `(1)` became `1` (4 entries), and Eagle Bancorp, where a list number `1.` became `(1)` (1 entry).

### Cases flagged only for unpaired numbers

42 cases were flagged for one reason alone: some changed numbers had no single counterpart in the revision. All 42 were read against their revised release and note. A case went back into scoring when every entry in its key is a real correction paired with the right value, and no unpaired number is a correction to another number. Unpaired numbers that the revision deleted, moved, left unchanged or reformatted do not count against a case, because they have no corrected value to put in the key.

23 cases passed and are back in scoring, 10 in dev and 13 in test. These 19 stay flagged:

| case | split | reading |
| --- | --- | --- |
| `accuray-inc-2021-04-27` | test | Wrong version of the release: 7% backlog growth pairs with 16% order growth, and prior-year operating income with adjusted EBITDA. |
| `altra-industrial-motion-corp-2022-07-28` | dev | The key misses the tax impact correction from (15.3)-(16.5) to (13.3)-(14.5). |
| `caesars-entertainment-inc-2021-02-26` | dev | Added footnote columns shift the pairing: weighted average shares 26 pair with 208 and a dash with 78. |
| `cb-financial-services-inc-2019-05-07` | dev | The key misses commercial real estate paydowns, $10.2 to $4.1 million. |
| `cbl-associates-properties-inc-2020-03-11` | test | The key holds a table of contents page number, 23 to 22. |
| `cbl-associates-properties-inc-2020-08-18` | test | The key holds five renumbered footnote markers. |
| `community-financial-corp-md-2020-07-31` | dev | The key holds four footnote markers, (1) to 1. |
| `crossfirst-bankshares-inc-2020-02-24` | test | The headline pairs quarterly net income of $11.4 million with the prior year's $10.3 million. |
| `encompass-health-corp-2019-02-27` | test | The key holds slide page numbers and misses the per-share change, (0.35) to (0.50). |
| `equinix-inc-2025-07-31` | test | The key misses the net change in cash, 158 to 608, and ending cash, $3,240 to $3,690. |
| `evans-bancorp-inc-2020-02-18` | test | A 2019 tax credit loss of $0.8 million pairs with the 2018 loss of $0.9 million. |
| `guaranty-bancshares-inc-tx-2020-01-21` | test | The key misses "16 basis points" corrected to "seven basis points". |
| `jbt-marel-corp-2019-10-29` | dev | The key misses income guidance $127.0-$132.0 corrected to $132.0-$137.0. |
| `jetblue-airways-corp-2022-10-25` | test | The revision is plain text with new typos, and pairs shift, such as revenue per ASM pairing with passenger revenue per ASM. |
| `liveperson-inc-2023-03-16` | test | Several entries only re-round the same value, such as (18.5%) to (19%). |
| `medtronic-plc-2021-06-25` | dev | One currency impact row pairs the wrong columns, such as 10 with (336). |
| `ncr-atleos-corp-2024-03-26` | test | The key misses finance lease payments (1) to nil and (2) to (1). |
| `presurance-holdings-inc-2025-05-16` | test | The key holds page numbers, 8 to 7 and 9 to 8. |
| `traeger-inc-2023-08-08` | dev | The key holds a renumbered footnote marker, (1) to (6). |

Six of the 19 hold page numbers or footnote markers in their key. The others pair entries with the wrong value, lose a correction from the key, or (LivePerson) re-round values that did not change. `data/read_by_hand.json` has a line on each of the 42 cases.

## Ten example diffs

All ten are from dev. Each table shows the first three entries of the case's `labels.json`.

### 1. BEYOND MEAT, INC., 8-K/A filed 2026-04-09

`beyond-meat-inc-2026-04-09`: 85 changed numbers, 48 checkable (47 under exact match), needs_review false.

| old | new | checkable | exact match | context |
| --- | --- | --- | --- | --- |
| `$132.7` | `$133.6` | false | false | •Loss from operations was $132.7 million, or operating margin of -215.5%, compared to loss from operations ... |
| `-215.5%` | `-217.0%` | false | false | •Loss from operations was $132.7 million, or operating margin of -215.5%, compared to loss from operations ... |
| `$48.1` | `$49.0` | true | true | ◦Loss from operations included $48.1 million in non-cash charges related to the loss from write-down of ass... |

(82 more in labels.json.)

### 2. ACME UNITED CORP, 8-K/A filed 2024-07-22

`acme-united-corp-2024-07-22`: 1 changed numbers, 1 checkable (1 under exact match), needs_review false.

| old | new | checkable | exact match | context |
| --- | --- | --- | --- | --- |
| `$55,336` | `$53,336` | true | true | \| Net sales \| $55,425 \| $55,336 \| |

### 3. AGILYSYS INC, 8-K/A filed 2019-07-26

`agilysys-inc-2019-07-26`: 2 changed numbers, 2 checkable (2 under exact match), needs_review false.

| old | new | checkable | exact match | context |
| --- | --- | --- | --- | --- |
| `22,095` | `23,095` | true | true | \| Weighted average shares outstanding \| 23,212 \| 22,095 \| |
| `22,095` | `23,095` | true | true | \| Weighted average shares outstanding - diluted \| 23,212 \| 22,095 \| |

### 4. Hamilton Lane INC, 8-K/A filed 2019-05-29

`hamilton-lane-inc-2019-05-29`: 1 changed numbers, 1 checkable (1 under exact match), needs_review false.

| old | new | checkable | exact match | context |
| --- | --- | --- | --- | --- |
| `$11,622` | `$111,622` | true | true | Condensed Consolidated Statements of Cash Flows (Unaudited) Year Ended March 31, (Dollars in thousands) 201... |

### 5. HCW Biologics Inc., 8-K/A filed 2024-08-23

`hcw-biologics-inc-2024-08-23`: 1 changed numbers, 1 checkable (1 under exact match), needs_review false.

| old | new | checkable | exact match | context |
| --- | --- | --- | --- | --- |
| `95,101` | `3,595,101` | true | true | \| Cash and cash equivalents \| $ 95,101 \| $ 1,161,314 \| |

### 6. LIGHTPATH TECHNOLOGIES INC, 8-K/A filed 2019-09-13

`lightpath-technologies-inc-2019-09-13`: 4 changed numbers, 4 checkable (4 under exact match), needs_review false.

| old | new | checkable | exact match | context |
| --- | --- | --- | --- | --- |
| `5,118,364` | `518,364` | true | true | \| Deferred rent \| 5,118,364 \| 290,804 \| |
| `500,143` | `5,000,143` | true | true | \| Loans payable, less current portion \| 500,143 \| 5,119,796 \| |
| `12,614,054` | `12,514,054` | true | true | \| Total liabilities \| 12,614,054 \| 11,759,670 \| |

(1 more in labels.json.)

### 7. Monster Beverage Corp, 8-K/A filed 2024-02-29

`monster-beverage-corp-2024-02-29`: 1 changed numbers, 0 checkable (0 under exact match), needs_review false.

| old | new | checkable | exact match | context |
| --- | --- | --- | --- | --- |
| `983,372` | `938,372` | false | false | \| Gross profit¹ \| 983,372 \| 784,315 \| 3,794,206 \| 3,174,567 \| |

### 8. Prime Medicine, Inc., 8-K/A filed 2023-03-10

`prime-medicine-inc-2023-03-10`: 1 changed numbers, 1 checkable (1 under exact match), needs_review false.

| old | new | checkable | exact match | context |
| --- | --- | --- | --- | --- |
| `62,926` | `62,296` | true | true | \| Total liabilities \| 44,044 \| 62,926 \| |

### 9. LAS VEGAS SANDS CORP, 8-K/A filed 2024-02-07

`las-vegas-sands-corp-2024-02-07`: 11 changed numbers, 10 checkable (10 under exact match), needs_review false.

| old | new | checkable | exact match | context |
| --- | --- | --- | --- | --- |
| `$1.62` | `$1.60` | true | true | Net income from continuing operations was $1.43 billion, or $1.62 per diluted share, in 2023. |
| `$1.62` | `$1.60` | true | true | \| Net income (loss) from continuing operations \| $0.50 \| $(0.21) \| $1.62 \| $(1.40) \| |
| `$1.62` | `$1.60` | true | true | \| Net income (loss) per common share \| $0.50 \| $(0.22) \| $1.62 \| $2.40 \| |

(8 more in labels.json.)

### 10. Johnson Controls International plc, 8-K/A filed 2026-05-07

`johnson-controls-international-plc-2026-05-07`: 1 changed numbers, 1 checkable (1 under exact match), needs_review false.

| old | new | checkable | exact match | context |
| --- | --- | --- | --- | --- |
| `50%` | `45%` | true | true | ▪Operating leverage of ~50% |

## Assumptions

### Discovery

1. The search runs from 2019-01-01 to a fixed end date of 2026-12-19 (the day the pipeline ran), so reruns return the same hits.
2. A hit is kept when its `items` field includes 2.02. Filings are deduplicated by accession number.
3. Only the three starting queries were used. They produced 253 cases in the first build and 235 after the changes above, so I added none.

### Pairing

4. The company is the first CIK on the hit (`ciks[0]`).
5. The original is the 8-K with Item 2.02 and the same `reportDate` as the 8-K/A, accepted before it. When the 8-K/A has no report date, the EFTS `period_ending` stands in. If several originals qualify, the latest wins and the case is flagged (1 case).
6. Evidence is the first 10-Q or 10-K filed on or after the original release's filing date whose period ends within the 120 days before that date. The first version of this rule picked the filing with the latest period end before the release, which chose Beyond Meat's Q1 2026 10-Q for its late Q4 2025 release.
7. Evidence is the main document plus any EX-13. If a full submission will not download (SecureWorks's 10-K returned 504 for about 20 minutes), the pipeline falls back to the primary document alone.
8. Exhibit types are normalised: EX-99.01, EX-99..1 and a bare EX-99 all become EX-99.1. The revised and original exhibits are the lowest-numbered EX-99 type present in both filings. If no type matches, the lowest EX-99 on each side is paired and the case is flagged (2 cases).
9. Only .htm, .html and .txt exhibits are used. PDF and image-only releases are dropped.
10. "Full revised release" means the revised exhibit has between 0.8 and 1.25 times the original's token count. Fourteen 8-K/As failed this test, usually because they re-furnished only a page or a table.

### Conversion

11. HTML goes through markdownify 1.2.4 with a custom table converter. Within each row, "$" and "(" merge into the next cell and ")" and "%" into the previous one, but only when the neighbour is numeric. Colspan and rowspan are both laid out on a grid, and a column survives only if some cell occupies it alone. A table that contains another table is treated as layout and unwrapped. Hidden elements, `ix:header`, links and images are removed.
12. Unit captions such as "(In thousands)" are kept as they appear, whether above the table or inside it. Nothing reads them.
13. Plain-text exhibits are kept as text, so their tables are not pipe tables.

### Tokenizer and answer key

14. A number is a digit run with optional commas and decimals, with "$", parentheses, a leading minus and a trailing "%" attached. Either parenthesis or a minus makes it negative, so `(1`, `1)`, `( 1)` and `(1)` all read as -1.
15. A table cell holding only a dash ("—", "–", "-", "$—") is the value 0. Without this, a value revised to nil had no counterpart.
16. These are not numbers: dates (with the month in title case or capitals), clock times (including "8:30am"), phone numbers, lines holding only a page number, references such as "Exhibit 99.1", "Item 2.02", "Rule 424" and "Note 5", and bare four-digit years from 1980 to 2049 without "$", "%", commas or parentheses. Identifiers like 10-K, Q4 and COVID-19 are skipped too.
17. The diff aligns tokens of both releases with `difflib.SequenceMatcher` and runs a second, numbers-only alignment inside each changed block. A changed number with a single counterpart gets that as `new`. Otherwise it goes to the `unpaired` list, which is not part of the key, and the case is flagged. Formatting-only changes, such as "$1,000" to "1,000", count as unchanged because the canonical values match.
18. `checkable` is true when some number in the 10-Q/10-K rounds half-up to `new` at the number of decimals the release wrote. When the release puts a scale word after the number, evidence values are also tried at that scale, so "$133.6 million" is matched by 133.6, 133,612 (in thousands) or 133,612,000. Without a scale word nothing is rescaled, so a per-share "$(0.28)" is matched only by a value from 0.275 up to 0.285. Sign is ignored. `checkable_exact` keeps the first build's rule: the absolute value of `new` equals a number in the evidence once commas, "$", "%" and sign are stripped. Q4 figures are rarely checkable against a 10-K, which reports only the full year.
19. The explanatory note is the text after an "Explanatory Note" heading up to the next Item heading. Without that heading, the pipeline takes the body of Item 2.02.
20. A case is flagged `needs_review` when more than 15% of its numeric tokens changed (unpaired ones included), when no note was found, when a changed number has no single counterpart (unless the case was read by hand and found clean, see assumption 28), or when the note mentions a number that is in neither the diff nor the revised release. Before comparing, the note loses dates, years, and item, exhibit, rule, section, page, slide and note references. Note numbers may match at a scale of a thousand, a million or a billion, so "$3.37 million" matches 3,370.

### Layout and split

21. The case id is the company name slugged plus the 8-K/A filing date, with "-b" appended on a clash.
22. The split is by CIK. Beyond Meat (CIK 1655210) is always dev. Any other CIK is dev when sha256 of its decimal string, modulo 10, is below 3. The result is 82 dev cases (75 companies) and 153 test cases (141 companies).
23. `key/note.md` holds the extracted note next to `key/revised.md` and `key/labels.json`.
24. Liberty Global (CIK 1570585), Primis Financial (CIK 1325670, all three of its cases) and Ashford Hospitality Trust (CIK 1232582) are excluded by CIK in `errata/build.py`. Their 8-K/As rewrote the release instead of correcting it.
25. `errata/relabel.py` recomputes every key from the files in `cases/`, with no network access. The changes above were applied that way, so the 76 pairs whose key was empty in the first build were not re-checked. A rebuild with `errata.build` needs the SEC cache.
26. `score.py` leaves out `needs_review` cases unless given `--include-review`. A changed number counts as caught when any flag overlaps its span.
27. The onus adapter calls the `onus` command as an outside program and reads its JSON findings; errata imports no onus code. A number finding becomes the span of that number's text in the line onus names. When the text is not found in that line, the whole line is the span (32 of 17,413 findings on dev); a finding with no line becomes an empty span that counts as a flag but can catch nothing (none on dev). A model finding (ONS101, ONS102) names no number, so its span is the snippet onus quotes, or the whole line. With `--llm` the adapter keeps each case's findings under `data/raw/onus-llm/`, so an interrupted run resumes without paying again.
28. `data/read_by_hand.json` holds the verdict on each of the 42 cases read by hand, with the number of key entries and unpaired numbers each had when it was read. `review_reasons` in `errata/build.py` drops the unpaired reason for a clean verdict only while both counts still match, so a relabel that changes a key flags the case again.

## Open questions

- The `checkable` rule is the rule onus's deterministic tier uses to match numbers ("at the precision the claim was written with"), so the scored subset is defined by onus's own standard of support. The exact-match column does not depend on rounding, and onus leads string match by about the same margin there (232 against 229 of 286).
- Six of the cases that stay flagged hold page numbers or footnote markers in their key (see "Cases flagged only for unpaired numbers"). A tokenizer rule for table-of-contents and slide page numbers would remove some of them. It is not written.
- The clean cases that never had unpaired numbers were not read this way. Some may hold the same kind of noise, such as a renumbered footnote.
- The two leftover artifacts above (Community Financial, Eagle Bancorp) are still in the key. Both cases are flagged, so neither is scored.
- Some corrections are presentation restatements, such as MSG Sports reclassifying discontinued operations. They count as corrections here.
- Footnote markers written "(1)" after a label read as the number -1. Both releases usually have them, so they rarely enter the key, but both checkers flag them.
- The 76 pairs with an empty key in the first build were not re-checked after the sign fix (assumption 25).
- 21 cases have more than 15% of their numbers changed.

## Reproducing

```
uv sync
uv run python -m errata.discover
uv run python -m errata.pair
uv run python -m errata.build
uv run python -m errata.relabel
uv run python -m errata.funnel
uv run python -m adapters.string_match --split dev > results/string_match_dev.json
uv run python score.py results/string_match_dev.json --split dev
uv tool install git+https://github.com/scale-venture-partners/onus@73df447
uv run python -m adapters.onus --split dev > results/onus_numbers_dev.json
uv run python score.py results/onus_numbers_dev.json --split dev
ANTHROPIC_API_KEY=<key> uv run python -m adapters.onus --split dev --llm --jobs 4 > results/onus_llm_dev.json
uv run python score.py results/onus_llm_dev.json --split dev
```

Every SEC request goes through `errata/sec.py`, which sends the identifying User-Agent header, waits at least 0.25 seconds between requests, backs off on errors and caches each response under `data/raw/`. Once the cache is warm, every step reruns without network access. `errata.relabel` needs only the files in `cases/`.
