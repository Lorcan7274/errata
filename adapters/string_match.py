"""Baseline checker: flag every number in document.md whose digits never appear in evidence.md.

Usage: uv run python -m adapters.string_match [--split dev] > flags.json
"""

import argparse
import json
import re
from pathlib import Path

from errata.numbers import numbers

CASES = Path(__file__).resolve().parent.parent / "cases"


def digits(text: str) -> str:
    return re.sub(r"[^\d.]", "", text)


def check(document: str, evidence: str) -> list[list[int]]:
    seen = {digits(t.text) for t in numbers(evidence)}
    return [[t.start, t.end] for t in numbers(document) if digits(t.text) not in seen]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    args = ap.parse_args()
    flags = {}
    for d in sorted(CASES.iterdir()):
        if args.split not in ("all", json.loads((d / "meta.json").read_text())["split"]):
            continue
        flags[d.name] = check((d / "document.md").read_text(), (d / "evidence.md").read_text())
    print(json.dumps(flags))


if __name__ == "__main__":
    main()
