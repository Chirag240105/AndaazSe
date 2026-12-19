"""Step normalisation: the rules that make a step trustworthy."""

from shared.models import RecipeStep


def test_a_single_number_estimate_is_widened_and_confidence_drops():
    step = RecipeStep.from_agent(
        {"step": 1, "said": "doodh daalo", "start": 1, "end": 2, "estimate": "2 tbsp", "confidence": "high"},
        1,
    )
    assert step.estimate == "1.5 to 2.5 tbsp"
    assert step.confidence == "medium"


def test_a_range_keeps_its_confidence():
    step = RecipeStep.from_agent(
        {"step": 1, "said": "x", "start": 1, "end": 2, "estimate": "2 to 3 tbsp", "confidence": "high"},
        1,
    )
    assert step.confidence == "high"


def test_estimated_steps_start_unverified():
    step = RecipeStep.from_agent(
        {"step": 1, "said": "x", "start": 1, "end": 2, "estimate": "2 to 3 tbsp", "verified": True},
        1,
    )
    assert step.verified is False


def test_swapped_timings_are_repaired():
    step = RecipeStep.from_agent({"step": 1, "said": "x", "start": 9, "end": 4}, 1)
    assert (step.start, step.end) == (4, 9)


def test_unknown_confidence_falls_back_to_low():
    step = RecipeStep.from_agent({"step": 1, "said": "x", "start": 1, "end": 2, "confidence": "certain"}, 1)
    assert step.confidence == "low"


def test_api_shape_has_every_field_the_frontend_needs():
    step = RecipeStep.from_agent({"step": 4, "said": "doodh thoda sa", "start": 142, "end": 146.5}, 4)
    payload = step.to_api(frame_url="https://example/f.jpg")
    for key in ("step", "said", "estimate", "confidence", "cue", "start", "end", "frameKey", "frameUrl", "andaazPhrase", "verified"):
        assert key in payload
    assert payload["frameUrl"] == "https://example/f.jpg"


def test_ddb_key_layout():
    step = RecipeStep.from_agent({"step": 4, "said": "x", "start": 1, "end": 2}, 4)
    item = step.to_ddb("j_abc123")
    assert item["PK"] == "JOB#j_abc123"
    assert item["SK"] == "STEP#4"
    assert item["GSI2PK"] == "UNVERIFIED"
