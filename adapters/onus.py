"""Run onus, an external claim checker, on each case and turn its findings into spans.

Needs the `onus` command on PATH (uv tool install git+https://github.com/scale-venture-partners/onus).
Usage: uv run python -m adapters.onus [--split dev] [--llm] > flags.json
Without --llm onus runs its deterministic number and date tier only.
"""

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

CASES = Path(__file__).resolve().parent.parent / "cases"


def run_onus(case: Path, llm: bool) -> list[dict]:
    cmd = ["onus", str(case / "document.md"), "--evidence", str(case / "evidence.md")]
    cmd += ["--format", "json", "-q"] + ([] if llm else ["--no-llm"])
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode not in (0, 1):
        raise RuntimeError(f"onus failed on {case.name}: {p.stderr.strip()}")
    return json.loads(p.stdout)[0]["findings"]


def to_spans(document: str, findings: list[dict], stats: Counter) -> list[list[int]]:
    """One span per finding: the flagged text within its line, else the whole line."""
    lines = document.splitlines(keepends=True)
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    used: set[int] = set()
    out = []
    for f in findings:
        stats[f["code"]] += 1
        kind, _, num = f["label"].partition(" ")
        if kind != "line" or not num.isdigit() or not 0 < int(num) <= len(lines):
            stats["unmapped"] += 1
            out.append([0, 0])
            continue
        base, line = starts[int(num) - 1], lines[int(num) - 1]
        text = f["message"].split(": ", 1)[0] if f["code"][:4] == "ONS0" else f["snippet"]
        i = line.find(text)
        while i != -1 and base + i in used:
            i = line.find(text, i + 1)
        if i == -1:
            stats["whole_line"] += 1
            out.append([base, base + len(line.rstrip("\n"))])
        else:
            used.add(base + i)
            out.append([base + i, base + i + len(text)])
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    ap.add_argument("--llm", action="store_true")
    args = ap.parse_args()
    flags, stats = {}, Counter()
    for d in sorted(CASES.iterdir()):
        if args.split not in ("all", json.loads((d / "meta.json").read_text())["split"]):
            continue
        findings = run_onus(d, args.llm)
        flags[d.name] = to_spans((d / "document.md").read_text(), findings, stats)
        print(f"{d.name}: {len(findings)} findings", file=sys.stderr, flush=True)
    print(dict(stats), file=sys.stderr)
    print(json.dumps(flags))


if __name__ == "__main__":
    main()
