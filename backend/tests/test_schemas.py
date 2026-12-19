"""Validation must catch the model's realistic mistakes."""

from shared.schemas import is_usable, validate_steps


def good_payload():
    return {
        "steps": [
            {"step": 1, "said": "gajar chheel do", "start": 0.0, "end": 6.0, "estimate": None, "confidence": "high"},
            {"step": 2, "said": "doodh thoda sa", "start": 6.0, "end": 12.0, "estimate": "2 to 3 tbsp", "confidence": "medium"},
            {"step": 3, "said": "rang gehra hone tak", "start": 12.0, "end": 20.0, "estimate": "2 to 4 min", "confidence": "low"},
        ]
    }


def test_a_good_payload_passes():
    assert validate_steps(good_payload(), 242.0) == []


def test_a_single_number_estimate_is_rejected():
    payload = good_payload()
    payload["steps"][1]["estimate"] = "2 tbsp"
    problems = validate_steps(payload)
    assert any("not a range" in p for p in problems)


def test_empty_said_is_rejected():
    payload = good_payload()
    payload["steps"][0]["said"] = "   "
    assert any("empty 'said'" in p for p in validate_steps(payload))


def test_out_of_order_steps_are_rejected():
    payload = good_payload()
    payload["steps"][0]["step"], payload["steps"][2]["step"] = 3, 1
    assert any("ascending" in p for p in validate_steps(payload))


def test_timings_after_the_video_are_rejected():
    payload = good_payload()
    payload["steps"][2]["start"] = 900.0
    payload["steps"][2]["end"] = 940.0
    assert any("after the video ends" in p for p in validate_steps(payload, 242.0))


def test_garbage_in_is_not_usable():
    assert is_usable(None) is False
    assert is_usable({"steps": []}) is False
    assert is_usable({"steps": [{}] * 20}) is False
    assert is_usable(good_payload()) is True
