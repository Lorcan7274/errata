"""Stages 4-5: convert each manifest entry, compute its answer key and write cases/<case_id>/."""

import hashlib
import json
import re
import shutil
from pathlib import Path

from errata.label import UNPAIRED, explanatory_note, label
from errata.pair import documents, evidence_documents, to_md

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases"
DEV_CIKS = {1655210}
DEV_SHARE = 3  # out of 10 buckets
REWRITTEN = "rewritten release, not a correction"
EXCLUDED = {1570585: REWRITTEN, 1325670: REWRITTEN, 1232582: REWRITTEN}
READ_BY_HAND = json.loads((ROOT / "data" / "read_by_hand.json").read_text())


def split(cik: int) -> str:
    if cik in DEV_CIKS:
        return "dev"
    bucket = int(hashlib.sha256(str(cik).encode()).hexdigest(), 16) % 10
    return "dev" if bucket < DEV_SHARE else "test"


def review_reasons(case_id: str, flags: list[str], labels: dict) -> list[str]:
    """A case read by hand and found clean loses the unpaired reason while its key is unchanged."""
    reasons = flags + labels["review_reasons"]
    read = READ_BY_HAND.get(case_id)
    if (
        read
        and read["clean"]
        and read["entries"] == len(labels["entries"])
        and read["unpaired"] == len(labels["unpaired"])
    ):
        reasons = [r for r in reasons if r != UNPAIRED]
    return reasons


def find(docs: list[dict], filename: str | None) -> dict | None:
    return next((d for d in docs if d["filename"] == filename), None)


def build(row: dict) -> tuple[dict, dict]:
    cik, a, o, e = row["cik"], row["amendment"], row["original"], row["evidence"]
    adocs = documents(cik, a["adsh"])
    edocs = evidence_documents(cik, e["adsh"], e["filename"], e["form"])
    document = to_md(find(documents(cik, o["adsh"]), o["filename"]))
    revised = to_md(find(adocs, a["filename"]))
    evidence = "\n\n".join(to_md(find(edocs, f)) for f in [e["filename"], *e["ex13"]])
    main = find(adocs, a["main_filename"])
    note = explanatory_note(to_md(main)) if main else ""
    labels = label(document, revised, evidence, note)
    for x in labels["entries"]:
        assert document[x["start"] : x["end"]] == x["old"], x
    files = {
        "document.md": document,
        "evidence.md": evidence,
        "key/revised.md": revised,
        "key/note.md": note + "\n",
    }
    return files, labels


def main() -> None:
    rows = [json.loads(line) for line in open(ROOT / "manifest.jsonl")]
    shutil.rmtree(CASES, ignore_errors=True)
    log, used = [], set()
    for i, row in enumerate(rows, 1):
        a = row["amendment"]
        if row["cik"] in EXCLUDED:
            log.append({"adsh": a["adsh"], "company": row["company"], "case_id": None,
                        "excluded": EXCLUDED[row["cik"]]})  # fmt: skip
            continue
        files, labels = build(row)
        print(f"[{i}/{len(rows)}] {row['company'][:40]}: {len(labels['entries'])} entries")
        if not labels["entries"]:
            log.append({"adsh": a["adsh"], "company": row["company"], "case_id": None})
            continue
        base = re.sub(r"[^a-z0-9]+", "-", row["company"].lower()).strip("-") + "-" + a["filed"]
        case_id = base
        while case_id in used:
            case_id += "-b"
        used.add(case_id)
        reasons = review_reasons(case_id, row["flags"], labels)
        meta = {
            "case_id": case_id,
            "company": row["company"],
            "tickers": row["tickers"],
            "cik": row["cik"],
            "report_date": row["report_date"],
            "original": row["original"],
            "amendment": row["amendment"],
            "evidence": row["evidence"],
            "split": split(row["cik"]),
            "needs_review": bool(reasons),
            "review_reasons": reasons,
        }
        out = CASES / case_id
        (out / "key").mkdir(parents=True)
        for name, text in files.items():
            (out / name).write_text(text)
        (out / "key" / "labels.json").write_text(json.dumps(labels, indent=2) + "\n")
        (out / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
        log.append({"adsh": a["adsh"], "company": row["company"], "case_id": case_id})
    with open(ROOT / "data" / "build.jsonl", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in log)
    n = sum(r["case_id"] is not None for r in log)
    print(f"{n} cases with a non-empty key, {len(log) - n} with an empty key")


if __name__ == "__main__":
    main()
