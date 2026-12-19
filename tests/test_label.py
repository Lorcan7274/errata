from errata.label import changed_numbers, context, explanatory_note, label, note_numbers

ORIG = """Revenue was $70.2 million. Net loss was $(25.5) million.

| Net revenues | $70,212 | $76,668 |
| Net loss | $(25,456) | $(44,947) |
| Shares | 76,123 | 68,000 |
"""
REV = ORIG.replace("$(25,456)", "$(52,456)").replace("76,123", "76,312")


def test_changed_numbers_pairs_positions():
    pairs = changed_numbers(ORIG, REV)
    assert [(a.text, b.text) for a, b in pairs] == [
        ("$(25,456)", "$(52,456)"),
        ("76,123", "76,312"),
    ]
    a, _ = pairs[0]
    assert ORIG[a.start : a.end] == "$(25,456)"


def test_formatting_only_change_is_not_a_change():
    assert changed_numbers("Loss of $(1.50) today", "Loss of (1.5) today") == []


def test_deleted_number_has_no_counterpart():
    pairs = changed_numbers("Sales 10 and 20 and 30 units", "Sales 10 and 30 units")
    assert [(a.text, b) for a, b in pairs] == [("20", None)]


def test_context_row_and_sentence():
    i = ORIG.index("76,123")
    assert context(ORIG, i) == "| Shares | 76,123 | 68,000 |"
    j = ORIG.index("$(25.5)")
    assert context(ORIG, j) == "Net loss was $(25.5) million."


def test_label_checkable_and_review():
    evidence = "Net loss (52,456) and 76,000 shares"
    out = label(ORIG, REV, evidence, note="Corrects net loss to $(52,456) thousand.")
    assert [(e["old"], e["new"], e["checkable"]) for e in out["entries"]] == [
        ("$(25,456)", "$(52,456)", True),
        ("76,123", "76,312", False),
    ]
    assert out["review_reasons"] == ["25% of numeric tokens changed"]


def test_note_numbers_ignore_dates_and_items():
    note = "On March 31, 2026, under Item 2.02 and Exhibit 99.1, EPS should be $(0.21) not $(0.12)."
    assert note_numbers(note) == {"0.21", "0.12"}


def test_explanatory_note():
    md = "# 8-K/A\n\n**EXPLANATORY NOTE**\n\nThis amends the release.\n\n**Item 2.02** Results"
    assert explanatory_note(md) == "This amends the release."


def test_note_falls_back_to_item_202_body():
    md = "8-K/A\n\nItem 2.02 | Results |\n| --- | --- |\n\nWe fixed a typo.\n\nItem 9.01 Other"
    assert explanatory_note(md) == "We fixed a typo."


def test_note_numbers_drop_page_and_plural_refs():
    note = "Items 2.02 and 9.01, page 11 and Slide 12, exhibits 99.1 and 99.2: $3.37 million."
    assert note_numbers(note) == {"3.37"}


def test_scaled_note_numbers_match():
    from errata.label import scaled_in

    assert scaled_in("3.37", {"3370"}) and scaled_in("2496253000", {"2496253"})
    assert not scaled_in("3.37", {"337"})


def checkable(orig, rev, evidence):
    entries = label(orig, rev, evidence, "x")["entries"]
    return [(e["checkable"], e["checkable_exact"]) for e in entries]


def test_rounded_and_scaled_value_is_checkable():
    orig, rev = "Loss was $132.7 million today.", "Loss was $133.6 million today."
    assert checkable(orig, rev, "| Loss from operations | (133,612) |") == [(True, False)]
    assert checkable(orig, rev, "| Loss | (133,6) | 133.65 |") == [(False, False)]
    assert checkable(orig, rev, "Loss of $133.6 million") == [(True, True)]


def test_no_scale_word_means_no_rescaling():
    orig, rev = "EPS was $(0.29) today.", "EPS was $(0.28) today."
    assert checkable(orig, rev, "| Shares | 281 |") == [(False, False)]
    assert checkable(orig, rev, "| EPS | (0.28) |") == [(True, True)]


def test_rounding_respects_written_precision():
    orig, rev = "Margin of 12.4% today.", "Margin of 12.5% today."
    assert checkable(orig, rev, "| Margin | 12.46 |") == [(True, False)]
    assert checkable(orig, rev, "| Margin | 12.44 |") == [(False, False)]


def test_dash_cell_new_value_is_zero():
    assert checkable("| Taxes | $2 |", "| Taxes | $— |", "| Taxes | — |") == [(True, True)]


def test_unpaired_numbers_leave_the_key_but_flag_the_case():
    out = label("Sales 10 and 20 and 30 units", "Sales 10 and 30 units", "10 30", "Removes 20.")
    assert out["entries"] == []
    assert [u["old"] for u in out["unpaired"]] == ["20"]
    assert out["review_reasons"] == [
        "33% of numeric tokens changed",
        "some changed numbers have no single counterpart in the revision",
    ]
