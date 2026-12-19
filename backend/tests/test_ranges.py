"""The product promise, tested: never a single number."""

from shared.ranges import downgrade, ensure_range, is_range


def test_single_number_becomes_a_range():
    text, rewritten = ensure_range("2 tbsp milk")
    assert rewritten is True
    assert text == "1.5 to 2.5 tbsp milk"
    assert is_range(text)


def test_an_existing_range_is_left_alone():
    text, rewritten = ensure_range("2 to 3 tbsp milk")
    assert rewritten is False
    assert text == "2 to 3 tbsp milk"


def test_hindi_style_range_is_recognised():
    assert is_range("2 se 3 tbsp") is True
    assert is_range("2-3 katori") is True


def test_qualitative_phrase_is_flagged_not_invented():
    text, rewritten = ensure_range("ek mutthi")
    assert rewritten is True
    assert text == "ek mutthi"  # we do not fabricate a number


def test_empty_input_is_flagged():
    assert ensure_range(None) == (None, True)
    assert ensure_range("") == ("", True)


def test_downgrade_walks_one_level_and_stops():
    assert downgrade("high") == "medium"
    assert downgrade("medium") == "low"
    assert downgrade("low") == "low"
    assert downgrade("nonsense") == "low"
