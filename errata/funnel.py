"""Print the case funnel and drop reasons as Markdown, from the files the pipeline wrote."""

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def main() -> None:
    disc = json.loads((ROOT / "data" / "discovery.json").read_text())
    drops = lines(ROOT / "data" / "drops.jsonl")
    manifest = lines(ROOT / "manifest.jsonl")
    metas = [json.loads(p.read_text()) for p in sorted((ROOT / "cases").glob("*/meta.json"))]
    excluded = sum("excluded" in r for r in lines(ROOT / "data" / "build.jsonl"))
    item_202 = disc["union"]["item_202"]
    paired = item_202 - sum(d["stage"] == "item_202" for d in drops)
    rows = [
        ("full-text search hits (documents, summed over queries)", disc["union"]["hits"]),
        ("distinct 8-K/A filings", disc["union"]["filings"]),
        ("with Item 2.02", item_202),
        ("paired with an original 8-K and a 10-Q/10-K", paired),
        ("with a full revised release", len(manifest)),
        ("excluded as rewritten releases (Liberty Global, Primis, Ashford)", excluded),
        ("with a non-empty answer key", len(metas)),
        ("of which needs_review", sum(m["needs_review"] for m in metas)),
    ]
    print("| stage | count |\n| --- | --- |")
    for name, n in rows:
        print(f"| {name} | {n} |")
    print("\n| dropped at | reason | count |\n| --- | --- | --- |")
    reasons = Counter((d["stage"], re.sub(r"\d+\.\d+x", "Nx", d["reason"])) for d in drops)
    for (stage, reason), n in reasons.most_common():
        print(f"| {stage} | {reason} | {n} |")
    review = Counter(
        re.sub(r"^[\d.]+%?", "N", r.split(":")[0]) for m in metas for r in m["review_reasons"]
    )
    print("\n| review reason | cases |\n| --- | --- |")
    for reason, n in review.most_common():
        print(f"| {reason} | {n} |")
    splits = Counter(m["split"] for m in metas)
    ciks = {s: len({m["cik"] for m in metas if m["split"] == s}) for s in splits}
    print("\n| split | cases | companies |\n| --- | --- | --- |")
    for s in sorted(splits):
        print(f"| {s} | {splits[s]} | {ciks[s]} |")


if __name__ == "__main__":
    main()
