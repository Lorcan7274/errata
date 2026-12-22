# errata

errata is a benchmark of real numeric errors in SEC earnings releases. Each case is an earnings release (the EX-99 exhibit to an 8-K under Item 2.02) that the company later corrected by filing an 8-K/A with a revised release. A checker reads the original release alongside the 10-Q or 10-K for the same period and flags the numbers it thinks are wrong. The answer key is the set of numbers the company changed.

There are 235 cases from 2019 to 2026, split by company: about 30% of companies are in dev and the rest in test.

## How it works

1. `errata.discover` searches EDGAR full-text search for 8-K/A filings under Item 2.02.
2. `errata.pair` finds the original 8-K for each amendment and the first 10-Q or 10-K that covers the same period.
3. `errata.build` converts the releases and the filing to Markdown, diffs the original and revised releases number by number, and writes one folder per case.

The key comes only from that diff, so it does not depend on any checker. A changed number is checkable when the 10-Q or 10-K contains a value that rounds to the corrected number at the precision the release used. Cases where the diff looks unreliable, for example because too many numbers changed or a number has no clear counterpart, are marked `needs_review` and left out of scoring.

Each case folder holds:

```
cases/<case_id>/
  document.md      the original release, which the checker sees
  evidence.md      the 10-Q or 10-K, which the checker checks against
  meta.json        company, filings, split and review status
  key/labels.json  the changed numbers, with character offsets into document.md
  key/revised.md   the corrected release
  key/note.md      the company's explanation of the correction
```

A checker should read only `document.md` and `evidence.md`.

## Usage

errata needs Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

A checker writes a JSON file that maps each case id to the character spans it flags in `document.md`:

```json
{"beyond-meat-inc-2026-04-09": [[1206, 1212]]}
```

Score it:

```bash
uv run python score.py flags.json --split dev
```

The scorer prints, per case and in total, how many checkable changed numbers had a flag over them and how many flags the checker raised. A flag catches a changed number when their spans overlap. Add `--include-review` to score the `needs_review` cases too.

`adapters/string_match.py` is a baseline that flags every number whose digits never appear in the filing:

```bash
uv run python -m adapters.string_match --split dev > flags.json
```

Tune on dev and run test once at the end.

## Rebuilding from EDGAR

The cases are checked in, so you only need this to rebuild them. SEC asks automated clients to identify themselves, so requests carry your `git config user.name` and the address in the `email` environment variable.

```bash
export email=you@example.com
uv run python -m errata.discover
uv run python -m errata.pair
uv run python -m errata.build
```

Requests are rate limited and cached under `data/raw/`, so every step can be rerun or resumed. `uv run python -m errata.relabel` recomputes every key from the case files without network access.

Run the tests with `uv run pytest`. `REPORT.md` has the funnel, example diffs, scoring results and every assumption behind the key.
