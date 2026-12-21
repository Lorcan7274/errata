from errata.build import READ_BY_HAND, review_reasons
from errata.label import UNPAIRED


def test_read_by_hand_clears_unpaired_reason_only_while_key_is_unchanged(monkeypatch):
    monkeypatch.setitem(READ_BY_HAND, "a", {"clean": True, "entries": 1, "unpaired": 1})
    monkeypatch.setitem(READ_BY_HAND, "b", {"clean": False, "entries": 1, "unpaired": 1})
    labels = {"entries": [{}], "unpaired": [{}], "review_reasons": [UNPAIRED]}
    assert review_reasons("a", ["exhibit numbers differ"], labels) == ["exhibit numbers differ"]
    assert review_reasons("b", [], labels) == [UNPAIRED]
    assert review_reasons("c", [], labels) == [UNPAIRED]
    labels["unpaired"].append({})
    assert review_reasons("a", [], labels) == [UNPAIRED]
