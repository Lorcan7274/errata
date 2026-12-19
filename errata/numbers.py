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
OTHER = re.compile(r"\w+|[^\w\s]+")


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
    neg = ("(" in text and ")" in text) or any(c in text for c in MINUS)
    return format((-d if neg else d).normalize(), "f")


def numbers(text: str) -> list[Token]:
    return [
        Token(m.start(), m.end(), m.group(), "num", canonical(m.group(), m.group("core")))
        for m in NUM.finditer(text)
    ]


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
