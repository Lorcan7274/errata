"""Score a checker: flags are character spans in each case's document.md.

Usage: uv run python score.py FLAGS.json [--split dev|test|all]
FLAGS.json maps case_id to a list of [start, end] spans. Cases missing from it count as no flags.
"""

import argparse
import json
from pathlib import Path

CASES = Path(__file__).resolve().parent / "cases"


def load_cases(split: str) -> dict[str, dict]:
    out = {}
    for d in sorted(CASES.iterdir()):
        meta = json.loads((d / "meta.json").read_text())
        if split in ("all", meta["split"]):
            out[d.name] = json.loads((d / "key" / "labels.json").read_text())
    return out


def score_case(labels: dict, spans: list[list[int]]) -> dict:
    checkable = [e for e in labels["entries"] if e["checkable"]]
    hit = [e for e in checkable if any(s < e["end"] and e["start"] < t for s, t in spans)]
    return {"checkable": len(checkable), "checkable_flagged": len(hit), "flags": len(spans)}


def score(flags: dict[str, list], split: str) -> dict:
    cases = load_cases(split)
    per_case = {cid: score_case(lab, flags.get(cid, [])) for cid, lab in cases.items()}
    n_check = sum(c["checkable"] for c in per_case.values())
    n_hit = sum(c["checkable_flagged"] for c in per_case.values())
    n_flags = sum(c["flags"] for c in per_case.values())
    return {
        "split": split,
        "cases": len(per_case),
        "missing_from_flags": sorted(set(cases) - set(flags)),
        "checkable_flagged": n_hit,
        "checkable": n_check,
        "flags_total": n_flags,
        "flags_per_document": round(n_flags / len(per_case), 2) if per_case else 0.0,
        "per_case": per_case,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("flags")
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    args = ap.parse_args()
    result = score(json.loads(Path(args.flags).read_text()), args.split)
    print("| case | checkable flagged | flags |\n| --- | --- | --- |")
    for cid, c in result["per_case"].items():
        print(f"| {cid} | {c['checkable_flagged']}/{c['checkable']} | {c['flags']} |")
    print(
        f"\n{result['cases']} {args.split} cases: flagged {result['checkable_flagged']} of "
        f"{result['checkable']} checkable changed numbers; {result['flags_total']} flags, "
        f"{result['flags_per_document']} per document."
    )
    if result["missing_from_flags"]:
        print(f"{len(result['missing_from_flags'])} cases had no entry in {args.flags}.")


if __name__ == "__main__":
    main()
