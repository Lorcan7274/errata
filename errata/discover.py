"""Stage 2: full-text search for 8-K/A filings, keep Item 2.02, dedupe by accession."""

import json
from pathlib import Path
from urllib.parse import quote

from errata import sec

ROOT = Path(__file__).resolve().parent.parent
START, END = "2019-01-01", "2026-12-19"
PAGE = 100
QUERIES = [
    '"revised earnings release"',
    '"corrected press release" OR "corrected earnings release" OR "revised press release"',
    '"typographical error" OR "clerical error" OR "inadvertent error"',
]


def search_url(query: str, offset: int) -> str:
    return (
        f"https://efts.sec.gov/LATEST/search-index?q={quote(query)}&forms=8-K/A"
        f"&dateRange=custom&startdt={START}&enddt={END}&from={offset}"
    )


def search(query: str) -> tuple[int, list[dict], list[int]]:
    """All hits for a query, the reported total and the size of each page fetched."""
    hits, sizes, offset, total = [], [], 0, None
    while total is None or offset < total:
        page = sec.get_json(search_url(query, offset))["hits"]
        total = page["total"]["value"]
        sizes.append(len(page["hits"]))
        hits += page["hits"]
        if not page["hits"]:
            break
        offset += PAGE
    return total, hits, sizes


def main() -> None:
    filings: dict[str, dict] = {}
    log = [
        "# Discovery log",
        "",
        f"EDGAR full-text search, forms=8-K/A, {START} to {END}. "
        "A hit is one document; a filing can have several.",
        "",
        "| query | reported hits | hits fetched | filings | filings with Item 2.02 |",
        "| --- | --- | --- | --- | --- |",
    ]
    notes, summary = [], []
    for q in QUERIES:
        total, hits, sizes = search(q)
        ids = [h["_id"] for h in hits]
        notes.append(f"- `{q}`: page sizes {sizes}; {len(ids)} hits, {len(set(ids))} distinct ids.")
        mine = {}
        for h in hits:
            s = h["_source"]
            mine[s["adsh"]] = s
            row = filings.setdefault(s["adsh"], {**s, "queries": []})
            if q not in row["queries"]:
                row["queries"].append(q)
        with_202 = sum("2.02" in (s.get("items") or []) for s in mine.values())
        log.append(f"| `{q}` | {total} | {len(hits)} | {len(mine)} | {with_202} |")
        summary.append({"query": q, "reported": total, "hits": len(hits), "filings": len(mine),
                        "item_202": with_202})  # fmt: skip
    keep = [f for f in filings.values() if "2.02" in (f.get("items") or [])]
    log += [
        f"| union | | | {len(filings)} | {len(keep)} |",
        "",
        "## Pagination",
        "",
        f"`from` is an offset; each page returns at most {PAGE} hits. "
        "A query is complete when every page but the last is full and no hit id repeats.",
        "",
        *notes,
        "",
    ]
    (ROOT / "discovery_log.md").write_text("\n".join(log))
    out = ROOT / "data" / "hits.jsonl"
    out.parent.mkdir(exist_ok=True)
    fields = ["adsh", "ciks", "display_names", "file_date", "items", "period_ending", "queries"]
    with open(out, "w") as f:
        for row in sorted(keep, key=lambda r: (r["file_date"], r["adsh"])):
            f.write(json.dumps({k: row.get(k) for k in fields}) + "\n")
    total = {
        "hits": sum(x["hits"] for x in summary),
        "filings": len(filings),
        "item_202": len(keep),
    }
    (ROOT / "data" / "discovery.json").write_text(
        json.dumps({"queries": summary, "union": total}, indent=2) + "\n"
    )
    print(f"{len(filings)} filings, {len(keep)} with Item 2.02 -> {out}")


if __name__ == "__main__":
    main()
