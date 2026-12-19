from errata.numbers import numbers, tokens


def texts(s):
    return [(t.text, t.key) for t in numbers(s)]


def test_money_and_parentheses():
    assert texts("Net loss of $(0.12) per share, or $1,234.50 total") == [
        ("$(0.12)", "-0.12"),
        ("$1,234.50", "1234.5"),
    ]
    assert texts("| Revenue | (1,234) | 12.5% |") == [("(1,234)", "-1234"), ("12.5%", "12.5")]


def test_skips_identifiers():
    assert texts("Form 8-K, Q4, FY2025, COVID-19, 10-K, 1st, version 1.2.3") == []


def test_dates_times_phones_years_are_not_values():
    s = "On March 31, 2026 at 5:00 p.m., dial 412-902-4255 or (800) 555-1212; Dec. 2025, 2025-2026"
    assert texts(s) == []
    assert texts("FOR IMMEDIATE RELEASE JULY 24, 2024") == []
    assert texts("fiscal 2025 revenue of $2,025 and 2025% and (2025)") == [
        ("$2,025", "2025"),
        ("2025%", "2025"),
        ("(2025)", "-2025"),
    ]


def test_signs_and_zero():
    assert texts("down -5% to (0) and 0.0") == [("-5%", "-5"), ("(0)", "0"), ("0.0", "0")]
    assert texts("(see page 5)") == [("5)", "-5")]


def test_one_parenthesis_reads_like_two():
    keys = {t.key for s in ["( 3)", "(3", "3)", "(3)", "$(3)"] for t in numbers(s)}
    assert keys == {"-3"}


def test_sentence_end_and_offsets():
    s = "Revenue was $75.3 million."
    [t] = numbers(s)
    assert (t.text, s[t.start : t.end]) == ("$75.3", "$75.3")


def test_tokens_cover_words_and_numbers():
    ks = [(t.kind, t.text) for t in tokens("Loss was $(5) on 10-K.")]
    assert ks == [
        ("word", "Loss"),
        ("word", "was"),
        ("num", "$(5)"),
        ("word", "on"),
        ("word", "10"),
        ("word", "-"),
        ("word", "K"),
        ("word", "."),
    ]


def test_dash_cell_is_zero():
    assert texts("| --- | --- |\n| Taxes | $— | — | - | 6 |  — wait") == [
        ("$—", "0"),
        ("—", "0"),
        ("-", "0"),
        ("6", "6"),
    ]


def test_page_number_lines_and_am_times_are_not_values():
    assert texts("Call at 8:30am ET.\n\n- 2 -\n\n3\n\nPage 4\n\n| 5 |") == [("5", "5")]
    assert texts("• 12%\n$7") == [("12%", "12"), ("$7", "7")]


def test_document_references_are_not_values():
    assert texts("Exhibit 99.1, Items 2.02, Rule 424, Note 5 and footnote 1 of $5") == [("$5", "5")]
