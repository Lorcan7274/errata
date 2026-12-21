"""Recompute every case's answer key from the case's own files, without network access."""

import json
import shutil

from errata.build import CASES, EXCLUDED, ROOT, review_reasons
from errata.label import label


def main() -> None:
    manifest = [json.loads(x) for x in open(ROOT / "manifest.jsonl")]
    flags = {r["amendment"]["adsh"]: r["flags"] for r in manifest}
    log = [json.loads(x) for x in open(ROOT / "data" / "build.jsonl")]
    by_case = {r["case_id"]: r for r in log if r["case_id"]}
    for d in sorted(CASES.iterdir()):
        meta = json.loads((d / "meta.json").read_text())
        row = by_case[d.name]
        if meta["cik"] in EXCLUDED:
            shutil.rmtree(d)
            row.update(case_id=None, excluded=EXCLUDED[meta["cik"]])
            continue
        document = (d / "document.md").read_text()
        labels = label(
            document,
            (d / "key" / "revised.md").read_text(),
            (d / "evidence.md").read_text(),
            (d / "key" / "note.md").read_text().rstrip("\n"),
        )
        for x in labels["entries"]:
            assert document[x["start"] : x["end"]] == x["old"], x
        if not labels["entries"]:
            shutil.rmtree(d)
            row["case_id"] = None
            continue
        reasons = review_reasons(d.name, flags[meta["amendment"]["adsh"]], labels)
        meta.update(needs_review=bool(reasons), review_reasons=reasons)
        (d / "key" / "labels.json").write_text(json.dumps(labels, indent=2) + "\n")
        (d / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    with open(ROOT / "data" / "build.jsonl", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in log)
    print(f"{sum(r['case_id'] is not None for r in log)} cases with a non-empty key")


if __name__ == "__main__":
    main()
