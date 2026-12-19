from pathlib import Path

import pytest

from errata.convert import to_markdown

FIXTURES = sorted((Path(__file__).parent / "fixtures").glob("*.html"))


@pytest.mark.parametrize("html", FIXTURES, ids=lambda p: p.stem)
def test_real_tables(html):
    assert to_markdown(html.read_text()) == html.with_suffix(".md").read_text()


def test_rowspan_keeps_year_headers_over_values():
    md = (Path(__file__).parent / "fixtures" / "workiva_beyond_meat.md").read_text()
    lines = md.splitlines()
    assert lines[2] == "|  | 2025 | 2024 | 2025 | 2024 |"
    assert "| Net income (loss) | $409,850 | $(44,862) | $219,910 | $(160,278) |" in lines


def test_symbols_merge_and_caption_kept():
    html = (
        "<p>(In thousands)</p><table><tr><td>Margin</td><td>(</td><td>12.5</td><td>)%</td>"
        "<td></td><td>$</td><td>1,234</td></tr></table>"
    )
    assert (
        to_markdown(html)
        == "(In thousands)\n\n| Margin | (12.5)% | $1,234 |\n| --- | --- | --- |\n"
    )
