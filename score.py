"""Score a checker: flags are character spans in each case's document.md.

Usage: uv run python score.py FLAGS.json [--split dev|test|all] [--include-review]
FLAGS.json maps case_id to a list of [start, end] spans. Cases missing from it count as no flags.
Cases marked needs_review are left out unless --include-review is given.
"""

import argparse
import json
from pathlib import Path

CASES = Path(__file__).resolve().parent / "cases"
RULES = ("checkable", "checkable_exact")


def load_cases(split: str, include_review: bool) -> dict[str, dict]:
    out = {}
    for d in sorted(CASES.iterdir()):
        meta = json.loads((d / "meta.json").read_text())
        if split in ("all", meta["split"]) and (include_review or not meta["needs_review"]):
            out[d.name] = json.loads((d / "key" / "labels.json").read_text())
    return out


def score_case(labels: dict, spans: list[list[int]]) -> dict:
    out = {"flags": len(spans)}
    for rule in RULES:
        keyed = [e for e in labels["entries"] if e[rule]]
        hit = [e for e in keyed if any(s < e["end"] and e["start"] < t for s, t in spans)]
        out[rule] = len(keyed)
        out[rule + "_flagged"] = len(hit)
    return out


def score(flags: dict[str, list], split: str, include_review: bool = False) -> dict:
    cases = load_cases(split, include_review)
    per_case = {cid: score_case(lab, flags.get(cid, [])) for cid, lab in cases.items()}
    total = {k: sum(c[k] for c in per_case.values()) for k in next(iter(per_case.values()), {})}
    return {
        "split": split,
        "include_review": include_review,
        "cases": len(per_case),
        "missing_from_flags": sorted(set(cases) - set(flags)),
        **total,
        "flags_per_document": round(total["flags"] / len(per_case), 2) if per_case else 0.0,
        "per_case": per_case,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("flags")
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    ap.add_argument("--include-review", action="store_true")
    args = ap.parse_args()
    r = score(json.loads(Path(args.flags).read_text()), args.split, args.include_review)
    print("| case | checkable flagged | exact-match flagged | flags |\n| --- | --- | --- | --- |")
    for cid, c in r["per_case"].items():
        print(
            f"| {cid} | {c['checkable_flagged']}/{c['checkable']} | "
            f"{c['checkable_exact_flagged']}/{c['checkable_exact']} | {c['flags']} |"
        )
    which = "all" if args.include_review else "clean"
    print(
        f"\n{r['cases']} {which} {args.split} cases: flagged {r['checkable_flagged']} of "
        f"{r['checkable']} checkable changed numbers ({r['checkable_exact_flagged']} of "
        f"{r['checkable_exact']} under exact match); {r['flags']} flags, "
        f"{r['flags_per_document']} per document."
    )
    if r["missing_from_flags"]:
        print(f"{len(r['missing_from_flags'])} cases had no entry in {args.flags}.")


if __name__ == "__main__":
    main()
