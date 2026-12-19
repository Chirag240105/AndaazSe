"""The no-AI path must always produce something usable."""

from shared.fallback import fallback_steps, find_phrase, split_segments


def words(*pairs):
    return [{"word": w, "start": s, "end": e} for w, s, e in pairs]


def test_segments_split_on_a_pause():
    data = words(
        ("gajar", 0.0, 0.4), ("chheel", 0.4, 0.9), ("ke", 0.9, 1.1), ("daal", 1.1, 1.5), ("do", 1.5, 1.7),
        ("doodh", 3.0, 3.4), ("daalna", 3.4, 4.0), ("ab", 4.0, 4.2), ("dheere", 4.2, 4.6),
    )
    segments = split_segments(data, pause_seconds=0.7)
    assert len(segments) == 2
    assert segments[0]["text"] == "gajar chheel ke daal do"


def test_lexicon_finds_the_phrase():
    hit = find_phrase("doodh thoda sa daalna")
    assert hit is not None
    assert hit[0] == "thoda sa"
    assert "1 to 2 tsp" in hit[1]


def test_fallback_produces_low_confidence_steps_with_ranges():
    segments = [
        {"start": 0.0, "end": 5.0, "text": "gajar ko chheel ke kadai mein daal do"},
        {"start": 5.0, "end": 9.0, "text": "ab doodh thoda sa daalna hai"},
    ]
    payload = fallback_steps(segments)
    assert len(payload["steps"]) == 2
    assert payload["source"] == "fallback"
    for step in payload["steps"]:
        assert step["confidence"] in ("low", "medium")
        if step["estimate"]:
            assert "to" in step["estimate"]
    assert payload["steps"][1]["andaazPhrase"] == "thoda sa"


def test_fallback_with_no_segments_returns_empty_not_a_crash():
    assert fallback_steps([])["steps"] == []
