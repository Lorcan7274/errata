# errata: report

errata is a benchmark of real numeric errors in SEC earnings releases. Each case is an original earnings release (8-K Item 2.02, EX-99) that the company later replaced with a revised release in an 8-K/A. A checker sees the original release and the 10-Q or 10-K for the same period. The answer key is every number in the original that the revision changed.

The dataset has 253 cases with a non-empty answer key, 92 in dev and 161 in test. Together they hold 7,439 changed numbers, and 3,260 of those are checkable (the corrected value appears in the 10-Q/10-K).

## Funnel

| stage | count |
| --- | --- |
| full-text search hits (documents, summed over queries) | 1125 |
| distinct 8-K/A filings | 976 |
| with Item 2.02 | 406 |
| paired with an original 8-K and a 10-Q/10-K | 362 |
| with a full revised release | 329 |
| with a non-empty answer key | 253 |
| of which needs_review | 103 |

| dropped at | reason | count |
| --- | --- | --- |
| item_202 | no earlier 8-K with Item 2.02 and the same report date | 37 |
| paired | 8-K/A has no HTML or text EX-99 | 19 |
| paired | revised exhibit is Nx the original's length | 14 |
| item_202 | no 10-Q/10-K filed on/after release for a period in the prior 120 days | 7 |

| review reason | cases |
| --- | --- |
| some changed numbers have no single counterpart in the revision | 83 |
| N of numeric tokens changed | 25 |
| note mentions numbers in neither the diff nor the revision | 25 |
| no explanatory note found | 4 |
| exhibit numbers differ | 2 |
| N candidate original 8-Ks; took the latest | 1 |

| split | cases | companies |
| --- | --- | --- |
| dev | 92 | 81 |
| test | 161 | 148 |

The 76 paired cases with an empty key are logged in `data/build.jsonl` and not written to `cases/`. The ones I looked at changed only words (Equifax replaced "local currency growth" with "growth"), changed only period labels such as "March 31" to "December 31" (TriCo), or inserted new numbers without changing any old one (Nikola).

Discovery counts match the December 2026 sanity checks: 36, 334 and 755 hits against roughly 36, 334 and 753. Pagination is a `from` offset with 100 hits per page; every page but the last came back full and no hit id repeated (see `discovery_log.md`). The Beyond Meat seed (8-K/A 0001655210-26-000027) was found by the first query, so it needed no special handling. It is case `beyond-meat-inc-2026-04-09` in dev. A second Beyond Meat correction (`beyond-meat-inc-2025-08-08`) is also in dev, since the split is by CIK.

## Baseline

The string-match adapter flags every number in `document.md` whose digits never appear in `evidence.md`. On dev it flagged 752 of the 997 checkable changed numbers and raised 22,073 flags, about 240 per document. Full per-case output is in `results/string_match_dev.md`. I did not run it on test.

## Ten example diffs

All ten are from dev. Each table shows the first three entries of the case's `labels.json`.

### 1. BEYOND MEAT, INC., 8-K/A filed 2026-04-09

`beyond-meat-inc-2026-04-09`: 85 changed numbers, 47 checkable, needs_review false.

| old | new | checkable | context |
| --- | --- | --- | --- |
| `$132.7` | `$133.6` | false | •Loss from operations was $132.7 million, or operating margin of -215.5%, compared to loss from operations ... |
| `-215.5%` | `-217.0%` | false | •Loss from operations was $132.7 million, or operating margin of -215.5%, compared to loss from operations ... |
| `$48.1` | `$49.0` | true | ◦Loss from operations included $48.1 million in non-cash charges related to the loss from write-down of ass... |

(82 more in labels.json.)

### 2. ACME UNITED CORP, 8-K/A filed 2024-07-22

`acme-united-corp-2024-07-22`: 1 changed numbers, 1 checkable, needs_review false.

| old | new | checkable | context |
| --- | --- | --- | --- |
| `$55,336` | `$53,336` | true | \| Net sales \| $55,425 \| $55,336 \| |

### 3. AGILYSYS INC, 8-K/A filed 2019-07-26

`agilysys-inc-2019-07-26`: 2 changed numbers, 2 checkable, needs_review false.

| old | new | checkable | context |
| --- | --- | --- | --- |
| `22,095` | `23,095` | true | \| Weighted average shares outstanding \| 23,212 \| 22,095 \| |
| `22,095` | `23,095` | true | \| Weighted average shares outstanding - diluted \| 23,212 \| 22,095 \| |

### 4. Hamilton Lane INC, 8-K/A filed 2019-05-29

`hamilton-lane-inc-2019-05-29`: 1 changed numbers, 1 checkable, needs_review false.

| old | new | checkable | context |
| --- | --- | --- | --- |
| `$11,622` | `$111,622` | true | Condensed Consolidated Statements of Cash Flows (Unaudited) Year Ended March 31, (Dollars in thousands) 201... |

### 5. HCW Biologics Inc., 8-K/A filed 2024-08-23

`hcw-biologics-inc-2024-08-23`: 1 changed numbers, 1 checkable, needs_review false.

| old | new | checkable | context |
| --- | --- | --- | --- |
| `95,101` | `3,595,101` | true | \| Cash and cash equivalents \| $ 95,101 \| $ 1,161,314 \| |

### 6. LIGHTPATH TECHNOLOGIES INC, 8-K/A filed 2019-09-13

`lightpath-technologies-inc-2019-09-13`: 4 changed numbers, 4 checkable, needs_review false.

| old | new | checkable | context |
| --- | --- | --- | --- |
| `5,118,364` | `518,364` | true | \| Deferred rent \| 5,118,364 \| 290,804 \| |
| `500,143` | `5,000,143` | true | \| Loans payable, less current portion \| 500,143 \| 5,119,796 \| |
| `12,614,054` | `12,514,054` | true | \| Total liabilities \| 12,614,054 \| 11,759,670 \| |

(1 more in labels.json.)

### 7. Monster Beverage Corp, 8-K/A filed 2024-02-29

`monster-beverage-corp-2024-02-29`: 1 changed numbers, 0 checkable, needs_review false.

| old | new | checkable | context |
| --- | --- | --- | --- |
| `983,372` | `938,372` | false | \| Gross profit¹ \| 983,372 \| 784,315 \| 3,794,206 \| 3,174,567 \| |

### 8. Prime Medicine, Inc., 8-K/A filed 2023-03-10

`prime-medicine-inc-2023-03-10`: 1 changed numbers, 1 checkable, needs_review false.

| old | new | checkable | context |
| --- | --- | --- | --- |
| `62,926` | `62,296` | true | \| Total liabilities \| 44,044 \| 62,926 \| |

### 9. LAS VEGAS SANDS CORP, 8-K/A filed 2024-02-07

`las-vegas-sands-corp-2024-02-07`: 11 changed numbers, 10 checkable, needs_review false.

| old | new | checkable | context |
| --- | --- | --- | --- |
| `$1.62` | `$1.60` | true | Net income from continuing operations was $1.43 billion, or $1.62 per diluted share, in 2023. |
| `$1.62` | `$1.60` | true | \| Net income (loss) from continuing operations \| $0.50 \| $(0.21) \| $1.62 \| $(1.40) \| |
| `$1.62` | `$1.60` | true | \| Net income (loss) per common share \| $0.50 \| $(0.22) \| $1.62 \| $2.40 \| |

(8 more in labels.json.)

### 10. Johnson Controls International plc, 8-K/A filed 2026-05-07

`johnson-controls-international-plc-2026-05-07`: 1 changed numbers, 1 checkable, needs_review false.

| old | new | checkable | context |
| --- | --- | --- | --- |
| `50%` | `45%` | true | ▪Operating leverage of ~50% |
## Assumptions

### Discovery

1. The search runs from 2019-01-01 to a fixed end date of 2026-12-19 (the day the pipeline ran), so reruns return the same hits.
2. A hit is kept when its `items` field includes 2.02. Filings are deduplicated by accession number.
3. Only the three starting queries were used. They produced 253 cases, above the target of 100, so I added none.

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

14. A number is a digit run with optional commas and decimals, with "$", parentheses, a leading minus and a trailing "%" attached. Parentheses or a minus make it negative.
15. A table cell holding only a dash ("—", "–", "-", "$—") is the value 0. Without this, a value revised to nil had no counterpart.
16. These are not numbers: dates, clock times (including "8:30am"), phone numbers, lines holding only a page number, references such as "Exhibit 99.1", "Item 2.02", "Rule 424" and "Note 5", and bare four-digit years from 1980 to 2049 without "$", "%", commas or parentheses. Identifiers like 10-K, Q4 and COVID-19 are skipped too.
17. The diff aligns tokens of both releases with `difflib.SequenceMatcher` and runs a second, numbers-only alignment inside each changed block. A changed number with a single counterpart gets that as `new`. Otherwise `new` is null and the case is flagged. Formatting-only changes, such as "$1,000" to "1,000", count as unchanged because the canonical values match.
18. `checkable` is true when the absolute value of `new` equals some number in the evidence after commas, "$", "%", sign and scale words are stripped. It does not rescale, so "$133.6 million" in a release does not match 133,612 in a 10-K reported in thousands. Q4 figures are rarely checkable against a 10-K, which reports only the full year.
19. The explanatory note is the text after an "Explanatory Note" heading up to the next Item heading. Without that heading, the pipeline takes the body of Item 2.02.
20. A case is flagged `needs_review` when more than 15% of its numeric tokens changed, when no note was found, when a changed number has no single counterpart, or when the note mentions a number that is in neither the diff nor the revised release. Before comparing, the note loses dates, years, and item, exhibit, rule, section, page, slide and note references. Note numbers may match at a scale of a thousand, a million or a billion, so "$3.37 million" matches 3,370.

### Layout and split

21. The case id is the company name slugged plus the 8-K/A filing date, with "-b" appended on a clash.
22. The split is by CIK. Beyond Meat (CIK 1655210) is always dev. Any other CIK is dev when sha256 of its decimal string, modulo 10, is below 3. The result is 92 dev cases (81 companies) and 161 test cases (148 companies).
23. `key/note.md` holds the extracted note next to `key/revised.md` and `key/labels.json`.

## For your review

- The 37 hits dropped for "no earlier 8-K with the same report date". In the cases I looked at, the 8-K/A's report date is the original's filing date while the original used the period end, or the original was tagged with another item (for example 2.01). A looser match, such as an Item 2.02 8-K filed within a few days before, would recover some of them. I kept the spec's rule.
- The 19 8-K/As with no EX-99. Several put the whole revised release in the 8-K/A body itself. They could be used, but the cover page and note would then show up in the diff.
- Whether `checkable` should allow rescaling with rounding, so that "$133.6 million" matches 133,612 thousand. I kept exact matching as the spec says. Only 3,260 of 7,439 changed numbers are checkable.
- Date-label corrections are invisible to the key, because dates are not numbers (TriCo: "March 31, 2020" to "December 31, 2019" in a column header).
- Footnote markers written as "(1)" after a label read as the number -1. They are identical in both releases, so they almost never enter the key, but the string-match baseline flags them.
- A few needs_review cases hold most of the null counterparts: Liberty Global (912 of 950 entries), Primis Financial (431), Ashford Hospitality Trust (190). These look like restructured releases rather than corrections and may need to go.
- The 25 cases where more than 15% of numeric tokens changed.

## Reproducing

```
uv sync
uv run python -m errata.discover
uv run python -m errata.pair
uv run python -m errata.build
uv run python -m errata.funnel
uv run python -m adapters.string_match --split dev > results/string_match_dev.json
uv run python score.py results/string_match_dev.json --split dev
```

Every SEC request goes through `errata/sec.py`, which sends the identifying User-Agent header, waits at least 0.25 seconds between requests, backs off on errors and caches each response under `data/raw/`. Once the cache is warm, every step reruns without network access.
