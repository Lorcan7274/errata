from adapters.string_match import check
from score import score_case

LABELS = {
    "entries": [
        {"start": 10, "end": 15, "checkable": True, "checkable_exact": True},
        {"start": 30, "end": 35, "checkable": True, "checkable_exact": False},
        {"start": 50, "end": 55, "checkable": False, "checkable_exact": False},
    ]
}


def test_overlap_counts_once_per_entry():
    spans = [[12, 13], [14, 20], [50, 55], [90, 95]]
    assert score_case(LABELS, spans) == {
        "flags": 4,
        "checkable": 2,
        "checkable_flagged": 1,
        "checkable_exact": 1,
        "checkable_exact_flagged": 1,
    }


def test_touching_span_is_not_overlap():
    assert score_case(LABELS, [[15, 30]])["checkable_flagged"] == 0


def test_string_match_flags_unsupported_numbers():
    doc = "Revenue $1,234 and loss $(56.7) on 99 units"
    spans = check(doc, "| Revenue | 1234 | (56.7) |")
    assert [doc[s:e] for s, e in spans] == ["99"]


def test_onus_findings_map_to_spans():
    from collections import Counter

    from adapters.onus import to_spans

    doc = "Title\nRevenue $5 and $5 again\n| Loss | (7) |\n"
    findings = [
        {"code": "ONS001", "label": "line 2", "message": "$5: no number like it", "snippet": ""},
        {"code": "ONS001", "label": "line 2", "message": "$5: no number like it", "snippet": ""},
        {"code": "ONS001", "label": "line 3", "message": "7: no number like it", "snippet": ""},
        {"code": "ONS101", "label": "slide 1", "message": "unsupported", "snippet": "x"},
    ]
    stats = Counter()
    spans = to_spans(doc, findings, stats)
    assert [doc[s:e] for s, e in spans] == ["$5", "$5", "7", ""]
    assert spans[0] != spans[1] and stats["unmapped"] == 1
