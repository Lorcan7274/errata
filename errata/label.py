"""Answer key: numeric tokens of the original release that the revised release changed."""

import re
from bisect import bisect_left
from decimal import Decimal
from difflib import SequenceMatcher

from errata.numbers import Token, magnitude, numbers, tokens

REVIEW_SHARE = 0.15
DATE = re.compile(
    r"(January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+\d{1,2},?\s+\d{4}"
)
FORM_REF = re.compile(
    r"\b(Items?|Exhibits?|Rules?|Sections?|No\.|Pages?|Slides?|Footnotes?|Notes?)"
    r"\s+[\d.]+(\s*(,|and|or|through|-)\s*[\d.]+)*|\b(19|20)\d\d\b",
    re.I,
)
SCALES = (1, 10**3, 10**6, 10**9)
UNPAIRED = "some changed numbers have no single counterpart in the revision"
SCALE_WORD = re.compile(r"\s*(thousand|million|billion)\b", re.I)
SCALE_EXP = {"thousand": 3, "million": 6, "billion": 9}
LITERAL = re.compile(r"\d[\d,]*(?:\.\d+)?|\.\d+")


def context(text: str, start: int) -> str:
    """The table row a token sits in, or its sentence when it is in prose."""
    ls = text.rfind("\n", 0, start) + 1
    le = text.find("\n", start)
    line = text[ls : le if le != -1 else len(text)]
    if line.lstrip().startswith("|"):
        return line.strip()
    pos = start - ls
    bounds = [0] + [m.end() for m in re.finditer(r"[.!?]\s+(?=[A-Z(\"$])", line)] + [len(line)]
    s = max(b for b in bounds if b <= pos)
    e = min(b for b in bounds if b > pos)
    return line[s:e].strip()


def changed_numbers(orig: str, rev: str) -> list[tuple[Token, Token | None]]:
    """Pairs (original number, revised number or None when no single counterpart exists)."""
    a, b = tokens(orig), tokens(rev)
    sm = SequenceMatcher(None, [t.key for t in a], [t.key for t in b], autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        na = [t for t in a[i1:i2] if t.kind == "num"]
        nb = [t for t in b[j1:j2] if t.kind == "num"]
        inner = SequenceMatcher(None, [t.key for t in na], [t.key for t in nb], autojunk=False)
        for tag2, k1, k2, l1, l2 in inner.get_opcodes():
            if tag2 == "equal":
                continue
            if tag2 == "replace" and k2 - k1 == l2 - l1:
                out += list(zip(na[k1:k2], nb[l1:l2], strict=True))
            else:
                out += [(t, None) for t in na[k1:k2]]
    return out


def note_numbers(note: str) -> set[str]:
    """Magnitudes the explanatory note mentions, minus dates, years and form references."""
    note = FORM_REF.sub(" ", DATE.sub(" ", note))
    return {magnitude(t.key) for t in numbers(note)}


def scaled_in(value: str, values: set[str]) -> bool:
    """True if value, or value in thousands, millions or billions, is among values."""
    d = Decimal(value)
    return any(format((d * k).normalize(), "f") in values for k in SCALES) or any(
        format((d / k).normalize(), "f") in values for k in SCALES
    )


def rounds_to(new: Token, rev: str, evidence_sorted: list[Decimal]) -> bool:
    """Some evidence value rounds half-up to `new` at the precision the release wrote it.

    Evidence values are scaled down by thousands only as far as the release's own scale word
    (thousand, million, billion) allows.
    """
    m = LITERAL.search(new.text)
    lit = m.group().replace(",", "") if m else "0"
    places = len(lit.split(".")[1]) if "." in lit else 0
    n, half = Decimal(lit), Decimal("0.5").scaleb(-places)
    word = SCALE_WORD.match(rev, new.end)
    steps = SCALE_EXP[word.group(1).lower()] // 3 if word else 0
    for j in range(steps + 1):
        lo, hi = (n - half) * 10 ** (3 * j), (n + half) * 10 ** (3 * j)
        i = bisect_left(evidence_sorted, lo)
        if i < len(evidence_sorted) and evidence_sorted[i] < hi:
            return True
    return False


def label(orig: str, rev: str, evidence: str, note: str) -> dict:
    """The key holds changed numbers with a single counterpart; the rest are kept as unpaired."""
    evidence_values = {magnitude(t.key) for t in numbers(evidence)}
    evidence_sorted = sorted(Decimal(v) for v in evidence_values)
    entries, unpaired = [], []
    seen = {magnitude(t.key) for t in numbers(rev)}
    for old, new in changed_numbers(orig, rev):
        seen |= {magnitude(t.key) for t in (old, new) if t}
        where = {"start": old.start, "end": old.end, "old": old.text}
        if new is None:
            unpaired.append({**where, "context": context(orig, old.start)})
            continue
        entries.append(
            {
                **where,
                "new": new.text,
                "context": context(orig, old.start),
                "checkable": rounds_to(new, rev, evidence_sorted),
                "checkable_exact": magnitude(new.key) in evidence_values,
            }
        )
    n_numeric = len(numbers(orig))
    share = (len(entries) + len(unpaired)) / n_numeric if n_numeric else 0.0
    unexplained = sorted(n for n in note_numbers(note) if not scaled_in(n, seen))
    reasons = []
    if share > REVIEW_SHARE:
        reasons.append(f"{share:.0%} of numeric tokens changed")
    if unpaired:
        reasons.append(UNPAIRED)
    if not note.strip():
        reasons.append("no explanatory note found")
    if unexplained:
        reasons.append(
            "note mentions numbers in neither the diff nor the revision: " + ", ".join(unexplained)
        )
    return {
        "entries": entries,
        "unpaired": unpaired,
        "n_numeric_tokens": n_numeric,
        "share_changed": round(share, 4),
        "review_reasons": reasons,
    }


def explanatory_note(main_md: str) -> str:
    """Text after an "Explanatory Note" heading, else the Item 2.02 body, up to the next Item."""
    m = re.search(r"explanatory\s+note", main_md, re.I)
    m = m or re.search(r"^\W*Item\s+2\.02\b[^\n]*", main_md, re.I | re.M)
    if not m:
        return ""
    rest = main_md[m.end() :]
    stop = re.search(r"^\W*Item\s+\d", rest, re.I | re.M)
    return rest[: stop.start() if stop else len(rest)].strip(" :*#|-\n")
