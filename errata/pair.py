"""Stage 3: pair each 8-K/A with its original 8-K and the 10-Q/10-K for the same period."""

import hashlib
import json
import re
from datetime import date, timedelta
from pathlib import Path

from errata import sec
from errata.convert import text_to_markdown, to_markdown
from errata.numbers import tokens

ROOT = Path(__file__).resolve().parent.parent
SUBMISSIONS = "https://data.sec.gov/submissions/"
ARCHIVES = "https://www.sec.gov/Archives/edgar/data/"
EVIDENCE_WINDOW = timedelta(days=120)
FULL_RATIO = (0.8, 1.25)
COLUMNS = ["accessionNumber", "filingDate", "reportDate", "acceptanceDateTime", "form", "items",
           "primaryDocument"]  # fmt: skip


def filing_url(cik: int, adsh: str) -> str:
    return f"{ARCHIVES}{cik}/{adsh.replace('-', '')}/{adsh}.txt"


def doc_url(cik: int, adsh: str, filename: str) -> str:
    return f"{ARCHIVES}{cik}/{adsh.replace('-', '')}/{filename}"


def company(cik: int) -> tuple[dict, list[dict]]:
    """Company header and every filing since 2018 from the submissions API."""
    j = sec.get_json(f"{SUBMISSIONS}CIK{cik:010d}.json")
    pages = [j["filings"]["recent"]]
    for f in j["filings"].get("files", []):
        if f["filingTo"] >= "2018-01-01":
            pages.append(sec.get_json(SUBMISSIONS + f["name"]))
    rows = [
        dict(zip(COLUMNS, vals, strict=True))
        for p in pages
        for vals in zip(*(p[c] for c in COLUMNS), strict=True)
    ]
    return {"name": j["name"], "tickers": j.get("tickers", [])}, rows


def decode(body: bytes) -> str:
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        return body.decode("cp1252", errors="replace")


def documents(cik: int, adsh: str, backoff: list[int] = sec.BACKOFF) -> list[dict]:
    """Documents of a full submission: type, filename and the text inside <TEXT>."""
    txt = decode(sec.get(filing_url(cik, adsh), backoff) or b"")
    out = []
    for block in re.findall(r"<DOCUMENT>(.*?)</DOCUMENT>", txt, re.S):
        typ = re.search(r"<TYPE>([^\n<]*)", block)
        name = re.search(r"<FILENAME>([^\n<]*)", block)
        text = re.search(r"<TEXT>(.*?)</TEXT>", block, re.S)
        out.append(
            {
                "type": exhibit_type(typ.group(1)) if typ else "",
                "filename": name.group(1).strip() if name else "",
                "text": text.group(1).strip() if text else "",
            }
        )
    return out


def exhibit_type(raw: str) -> str:
    """Normalise EX-99.01, EX-99..1 and a bare EX-99 to EX-99.1."""
    t = re.sub(r"\.+0*(\d)", r".\1", raw.strip().upper())
    return "EX-99.1" if t == "EX-99" else t


def evidence_documents(cik: int, adsh: str, primary: str, form: str) -> list[dict]:
    """Full submission of a 10-Q/10-K, or only its primary document when that fails to download."""
    try:
        return documents(cik, adsh, sec.BACKOFF[:2])
    except RuntimeError:
        body = sec.get(doc_url(cik, adsh, primary))
        return [{"type": form, "filename": primary, "text": decode(body or b"")}]


def readable(doc: dict) -> bool:
    return doc["filename"].lower().endswith((".htm", ".html", ".txt"))


def to_md(doc: dict) -> str:
    if doc["filename"].lower().endswith(".txt"):
        return text_to_markdown(doc["text"])
    return to_markdown(doc["text"])


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def exhibit_order(typ: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", typ))


def originals(rows: list[dict], amend: dict, report_date: str) -> list[dict]:
    return [
        r
        for r in rows
        if r["form"] == "8-K"
        and "2.02" in r["items"].split(",")
        and r["reportDate"] == report_date
        and r["acceptanceDateTime"] < amend["acceptanceDateTime"]
    ]


def evidence_filing(rows: list[dict], released: str) -> dict | None:
    """First 10-Q/10-K filed on or after the release for a period ending in the window before it."""
    hi = date.fromisoformat(released)
    lo = hi - EVIDENCE_WINDOW
    cands = [
        r
        for r in rows
        if r["form"] in ("10-Q", "10-K")
        and r["reportDate"]
        and r["filingDate"] >= released
        and lo <= date.fromisoformat(r["reportDate"]) < hi
    ]
    return min(cands, key=lambda r: (r["filingDate"], r["acceptanceDateTime"]), default=None)


def pair(hit: dict) -> tuple[dict | None, str, str]:
    """Return (manifest row or None, funnel stage reached, drop reason)."""
    cik, adsh = int(hit["ciks"][0]), hit["adsh"]
    info, rows = company(cik)
    amend = next((r for r in rows if r["accessionNumber"] == adsh), None)
    if amend is None:
        return None, "item_202", "8-K/A not in the submissions history"
    report_date = amend["reportDate"] or hit.get("period_ending") or ""
    origs = originals(rows, amend, report_date)
    if not origs:
        return None, "item_202", "no earlier 8-K with Item 2.02 and the same report date"
    orig = max(origs, key=lambda r: r["acceptanceDateTime"])
    ev = evidence_filing(rows, orig["filingDate"])
    if ev is None:
        return (
            None,
            "item_202",
            "no 10-Q/10-K filed on/after release for a period in the prior 120 days",
        )

    edocs = evidence_documents(cik, ev["accessionNumber"], ev["primaryDocument"], ev["form"])
    main = next((d for d in edocs if d["filename"] == ev["primaryDocument"]), None)
    main = main or next((d for d in edocs if d["type"] == ev["form"]), None)
    if main is None or not readable(main):
        return None, "item_202", "10-Q/10-K main document missing or not HTML/text"
    ex13 = [d for d in edocs if d["type"].startswith("EX-13") and readable(d)]

    adocs, odocs = documents(cik, adsh), documents(cik, orig["accessionNumber"])
    flags = []
    aex = sorted(
        (d for d in adocs if d["type"].startswith("EX-99") and readable(d)),
        key=lambda d: exhibit_order(d["type"]),
    )
    oex = sorted(
        (d for d in odocs if d["type"].startswith("EX-99") and readable(d)),
        key=lambda d: exhibit_order(d["type"]),
    )
    if not aex or not oex:
        side = "8-K/A" if not aex else "8-K"
        return None, "paired", f"{side} has no HTML or text EX-99"
    otypes = {d["type"]: d for d in oex}
    pairs = [(d, otypes[d["type"]]) for d in aex if d["type"] in otypes]
    if not pairs:
        pairs = [(aex[0], oex[0])]
        flags.append(f"exhibit numbers differ: {aex[0]['type']} paired with {oex[0]['type']}")
    rev_doc, orig_doc = pairs[0]
    ratio = len(tokens(to_md(rev_doc))) / max(1, len(tokens(to_md(orig_doc))))
    if not FULL_RATIO[0] <= ratio <= FULL_RATIO[1]:
        return None, "paired", f"revised exhibit is {ratio:.2f}x the original's length"
    amain = next((d for d in adocs if d["type"] == "8-K/A"), None)

    if len(origs) > 1:
        flags.append(f"{len(origs)} candidate original 8-Ks; took the latest")
    row = {
        "cik": cik,
        "company": info["name"],
        "tickers": info["tickers"],
        "report_date": report_date,
        "amendment": {
            "adsh": adsh,
            "filed": amend["filingDate"],
            "url": filing_url(cik, adsh),
            "exhibit": rev_doc["type"],
            "filename": rev_doc["filename"],
            "doc_url": doc_url(cik, adsh, rev_doc["filename"]),
            "sha256": sha(rev_doc["text"]),
            "main_filename": amain["filename"] if amain else None,
        },
        "original": {
            "adsh": orig["accessionNumber"],
            "filed": orig["filingDate"],
            "url": filing_url(cik, orig["accessionNumber"]),
            "exhibit": orig_doc["type"],
            "filename": orig_doc["filename"],
            "doc_url": doc_url(cik, orig["accessionNumber"], orig_doc["filename"]),
            "sha256": sha(orig_doc["text"]),
        },
        "evidence": {
            "adsh": ev["accessionNumber"],
            "form": ev["form"],
            "period": ev["reportDate"],
            "filed": ev["filingDate"],
            "url": filing_url(cik, ev["accessionNumber"]),
            "filename": main["filename"],
            "doc_url": doc_url(cik, ev["accessionNumber"], main["filename"]),
            "sha256": sha(main["text"]),
            "ex13": [d["filename"] for d in ex13],
        },
        "length_ratio": round(ratio, 3),
        "flags": flags,
        "queries": hit["queries"],
    }
    return row, "has_revised_release", ""


def main() -> None:
    hits = [json.loads(line) for line in open(ROOT / "data" / "hits.jsonl")]
    manifest, drops = [], []
    for i, hit in enumerate(hits, 1):
        try:
            row, stage, reason = pair(hit)
        except RuntimeError as e:
            row, stage, reason = None, "item_202", f"fetch failed: {e}"
        name = (hit.get("display_names") or ["?"])[0]
        print(f"[{i}/{len(hits)}] {hit['adsh']} {name[:40]}: {reason or 'kept'}", flush=True)
        if row:
            manifest.append(row)
        else:
            drops.append({"adsh": hit["adsh"], "company": name, "stage": stage, "reason": reason})
    with open(ROOT / "manifest.jsonl", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in manifest)
    with open(ROOT / "data" / "drops.jsonl", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in drops)
    print(f"{len(manifest)} kept, {len(drops)} dropped")


if __name__ == "__main__":
    main()
