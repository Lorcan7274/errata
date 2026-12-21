"""Run onus, an external claim checker, on each case and turn its findings into spans.

Needs the `onus` command on PATH (uv tool install git+https://github.com/scale-venture-partners/onus).
Usage: uv run python -m adapters.onus [--split dev] [--llm] [--jobs N] > flags.json
Without --llm onus runs its deterministic number and date tier only. With --llm it needs
ANTHROPIC_API_KEY, and each case's findings are kept under data/raw/onus-llm/ so a rerun resumes.
"""

import argparse
import json
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases"
LLM_CACHE = ROOT / "data" / "raw" / "onus-llm"


def run_onus(case: Path, llm: bool) -> list[dict]:
    cached = LLM_CACHE / f"{case.name}.json"
    if llm and cached.exists():
        return json.loads(cached.read_text())
    cmd = ["onus", str(case / "document.md"), "--evidence", str(case / "evidence.md")]
    cmd += ["--format", "json", "-q"] + ([] if llm else ["--no-llm"])
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode not in (0, 1):
        raise RuntimeError(f"onus failed on {case.name}: {p.stderr.strip()}")
    findings = json.loads(p.stdout)[0]["findings"]
    if llm:
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_text(json.dumps(findings))
    return findings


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
    ap.add_argument("--jobs", type=int, default=1)
    args = ap.parse_args()
    split_of = {d: json.loads((d / "meta.json").read_text())["split"] for d in CASES.iterdir()}
    cases = [d for d in sorted(split_of) if args.split in ("all", split_of[d])]

    def one(d: Path) -> list[dict]:
        findings = run_onus(d, args.llm)
        print(f"{d.name}: {len(findings)} findings", file=sys.stderr, flush=True)
        return findings

    flags, stats = {}, Counter()
    with ThreadPoolExecutor(args.jobs) as pool:
        for d, findings in zip(cases, pool.map(one, cases), strict=True):
            flags[d.name] = to_spans((d / "document.md").read_text(), findings, stats)
    print(dict(stats), file=sys.stderr)
    print(json.dumps(flags))


if __name__ == "__main__":
    main()
