"""HTML to Markdown with markdownify, plus SEC table cleanup: one value per cell."""

import re

from bs4 import BeautifulSoup, Tag
from markdownify import ATX, MarkdownConverter

PREFIX = {"$", "(", "$(", "($"}
SUFFIX = {")", "%", ")%", "%)"}
HIDDEN = re.compile(r"display\s*:\s*none", re.I)


def cell_text(cell: Tag) -> str:
    text = cell.get_text(" ").replace("\u200b", "")
    return re.sub(r"\s+", " ", text).strip().replace("|", "\\|")


def merge_symbols(cells: list[list]) -> None:
    """Fold "$", "(" into the next value and ")", "%" into the previous one, in place."""
    filled = [i for i, c in enumerate(cells) if c[0]]
    for pos, i in enumerate(filled):
        text = cells[i][0]
        if text in SUFFIX and pos > 0:
            j = filled[pos - 1]
            if re.search(r"[\d)%]$", cells[j][0]):
                cells[j][0] += text
                cells[i][0] = ""
        elif text in PREFIX and pos + 1 < len(filled):
            j = filled[pos + 1]
            if re.match(r"[\d(.\-\u2014\u2013]", cells[j][0]):
                cells[j][0] = text + cells[j][0]
                cells[i][0] = ""


def _int(value) -> int:
    return int(value) if str(value).strip().isdigit() else 1


def table_rows(table: Tag) -> list[list[str]]:
    rows, below = [], {}  # below: column -> rows still covered by a rowspan from above
    for tr in table.find_all("tr"):
        col, cells = 0, []
        taken = {c for c, n in below.items() if n > 0}
        below = {c: n - 1 for c, n in below.items() if n > 1}
        for td in tr.find_all(["td", "th"]):
            while col in taken:
                col += 1
            span = max(_int(td.get("colspan")), 1)
            cells.append([cell_text(td), col, span])
            for c in range(col, col + span):
                if _int(td.get("rowspan")) > 1:
                    below[c] = _int(td.get("rowspan")) - 1
            col += span
        merge_symbols(cells)
        if any(c[0] for c in cells):
            rows.append(cells)
    if not rows:
        return []
    keep = {start for row in rows for text, start, span in row if text and span == 1}
    for row in rows:
        for text, start, span in row:
            if text and not keep & set(range(start, start + span)):
                keep.add(start)
    cols = sorted(keep)
    out = []
    for row in rows:
        line = [""] * len(cols)
        for text, start, span in row:
            if text:
                k = next(c for c in cols if start <= c < start + span)
                line[cols.index(k)] = text
        out.append(line)
    return out


class Converter(MarkdownConverter):
    def convert_table(self, el, text, parent_tags):
        rows = table_rows(el)
        if not rows:
            return "\n\n"
        lines = ["| " + " | ".join(r) + " |" for r in rows]
        lines.insert(1, "|" + " --- |" * len(rows[0]))
        return "\n\n" + "\n".join(lines) + "\n\n"


def unwrap_layout_tables(soup: BeautifulSoup) -> None:
    """A table that holds other tables is layout, not data: turn its own cells into divs."""
    for table in soup.find_all("table"):
        if table.find("table") is None:
            continue
        for el in table.find_all(["tr", "td", "th", "tbody", "thead", "tfoot"]):
            if el.find_parent("table") is table:
                el.name = "div"
        table.name = "div"


def to_markdown(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for el in soup.find_all(["script", "style", "head", "ix:header"]):
        el.decompose()
    for el in soup.find_all(style=HIDDEN):
        el.decompose()
    unwrap_layout_tables(soup)
    md = Converter(
        heading_style=ATX,
        strip=["a", "img"],
        escape_asterisks=False,
        escape_underscores=False,
    ).convert_soup(soup)
    md = md.replace("\xa0", " ")
    md = "\n".join(line.rstrip() for line in md.splitlines())
    return re.sub(r"\n{3,}", "\n\n", md).strip() + "\n"


def text_to_markdown(text: str) -> str:
    """Plain-text exhibits are kept as they are."""
    return "\n".join(line.rstrip() for line in text.strip().splitlines()) + "\n"
