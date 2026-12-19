"""Small numeric tokenizer shared by labelling and the baseline adapter."""

import re
from dataclasses import dataclass
from decimal import Decimal

MINUS = "-\u2212\u2013"
NUM = re.compile(
    r"(?<![A-Za-z0-9.,])(?<![A-Za-z]-)"
    rf"\(?\$?\(?[{MINUS}]?"
    r"(?P<core>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)"
    r"\)?%?\)?"
    r"(?![A-Za-z0-9]|-[A-Za-z]|,\d|\.\d)"
)
# A table cell holding only a dash is a nil value.
DASH_CELL = re.compile(r"(?<=\| )\$? ?[\u2014\u2013-](?= \|)")
OTHER = re.compile(r"\w+|[^\w\s]+")
MONTHS = (
    r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?"
    r"|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
)
MONTH = rf"(?:{MONTHS}|{MONTHS.upper()})\.?"
# Dates, times, phones, page numbers, document references and bare years are not values.
NOT_VALUE = re.compile(
    rf"\b{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?\b"
    rf"|\b{MONTH},?\s+\d{{4}}\b"
    r"|\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b"
    r"|\b\d{1,2}:\d{2}(?!\d)"
    r"|(?i:\b(?:Exhibits?|Items?|Rules?|Sections?|(?:Foot)?notes?)\s+\d+(?:\.\d+)*)"
    r"|(?m:^[^\w\n|$%]*(?:Page\s+)?\d{1,3}[^\w\n|$%.,]*$)"
    r"|(?:\+?1[-. ])?\(?\b\d{3}\)?[-. ]\d{3}[-.]\d{4}\b"
    r"|(?<![$\d,.(\u2212])(?<![^\d]-)\b(?:19[89]\d|20[0-4]\d)\b(?![%\d]|[.,]\d|\))"
)


@dataclass(frozen=True)
class Token:
    start: int
    end: int
    text: str
    kind: str  # "num" or "word"
    key: str  # canonical signed value for numbers, the text itself for words


def canonical(text: str, core: str) -> str:
    d = Decimal(core.replace(",", ""))
    if d == 0:
        return "0"
    # One parenthesis is enough, so "(1", "1)" and "(1)" all read the same.
    neg = "(" in text or ")" in text or any(c in text for c in MINUS)
    return format((-d if neg else d).normalize(), "f")


def numbers(text: str) -> list[Token]:
    skip = [(m.start(), m.end()) for m in NOT_VALUE.finditer(text)]
    out = [
        Token(m.start(), m.end(), m.group(), "num", canonical(m.group(), m.group("core")))
        for m in NUM.finditer(text)
        if not any(s < m.end() and m.start() < e for s, e in skip)
    ]
    out += [Token(m.start(), m.end(), m.group(), "num", "0") for m in DASH_CELL.finditer(text)]
    return sorted(out, key=lambda t: t.start)


def tokens(text: str) -> list[Token]:
    """Numbers plus the word and punctuation runs between them, in order."""
    out, pos = [], 0
    for n in numbers(text):
        out += [
            Token(pos + m.start(), pos + m.end(), m.group(), "word", m.group())
            for m in OTHER.finditer(text[pos : n.start])
        ]
        out.append(n)
        pos = n.end
    out += [
        Token(pos + m.start(), pos + m.end(), m.group(), "word", m.group())
        for m in OTHER.finditer(text[pos:])
    ]
    return out


def magnitude(key: str) -> str:
    return key.lstrip("-")
