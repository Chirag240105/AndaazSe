"""Every prompt in one file, with a version suffix.

If a prompt changes, bump the version. The version is written onto the job row
so a regression can be traced back to the prompt that caused it.
"""

SEGMENT_PROMPT_VERSION = "v3"
VISION_PROMPT_VERSION = "v2"

SEGMENT_SYSTEM_V3 = """\
You are helping document an Indian home recipe that was never written down.
The cook speaks Hindi or Hinglish. She describes quantities by feel.

Rules:
- Group the transcript into 6 to 12 cooking steps, in order. Never invent a step.
- Each step's "said" must be verbatim from the transcript, only trimming filler
  words. Keep her Hindi as-is in "said".
- Put a Roman transliteration of the same sentence in "saidRoman".
- Flag a phrase as andaaz ONLY if it encodes a quantity, a duration, a
  temperature, or a doneness test that a beginner could not reproduce.
  Examples: "thoda sa", "ek mutthi", "jab tak rang gehra ho", "garam hone tak".
- Do not flag ordinary words, ingredients, or dish names.
- Return JSON only. No commentary, no markdown fences.
"""

SEGMENT_USER_V3 = """\
Dish: {dish_name}
Video duration: {duration} seconds.

Transcript segments (index, start-end seconds, text):
{segments}

Return exactly this JSON shape:
{{
  "steps": [
    {{
      "step": 1,
      "said": "verbatim Hindi sentence",
      "saidRoman": "roman transliteration",
      "start": 12.4,
      "end": 18.9,
      "andaazPhrase": "thoda sa" or null
    }}
  ]
}}
"""

VISION_SYSTEM_V2 = """\
You are looking at frames from a home cooking video shot on a phone.
You are careful and you never overstate what you can see.

Rules:
- Never return a single number for a quantity. Always a range.
- If you cannot see a reference object (spoon, katori, bowl, hand, fist),
  set confidence to "low" and say what is missing in "reasoning".
- The "cue" must describe what a beginner should LOOK FOR, not what you see.
- Return JSON only. No commentary, no markdown fences.
"""

VISION_USER_V2 = """\
The cook said: "{said}"
The vague phrase is: "{phrase}" at {at} seconds.

Frame timestamps: {timestamps}

1. Describe what is happening in each frame in one short phrase. Mention the
   container, the food, its colour and texture, and any tool or hand visible.
   If a spoon, katori, bowl or fist is visible, say so and estimate its size
   relative to the container.
2. Using that visual evidence, estimate what "{phrase}" means here, as a
   quantity or a doneness test.

Return exactly this JSON shape:
{{
  "frames": [{{"ts": 142.0, "description": "..."}}],
  "estimate": "2 to 3 tbsp milk",
  "unit": "tbsp",
  "low": 2,
  "high": 3,
  "cue": "carrots deep orange and glossy",
  "confidence": "high",
  "reasoning": "one sentence, name the reference object you used",
  "bestFrameTs": 142.0
}}
"""

# Kept short on purpose: the repair prompt is a second chance, not a lecture.
REPAIR_PROMPT = """\
Your previous answer was not valid JSON matching the required shape.
Problems found: {problems}

Return ONLY the JSON object, with the same content, corrected. No prose.
"""


def segment_user_prompt(dish_name: str, duration: float, segments: list[dict]) -> str:
    lines = [
        f"{i}. {seg['start']:.1f}-{seg['end']:.1f}s  {seg['text']}"
        for i, seg in enumerate(segments, start=1)
    ]
    return SEGMENT_USER_V3.format(
        dish_name=dish_name or "unknown dish",
        duration=round(duration or 0, 1),
        segments="\n".join(lines),
    )


def vision_user_prompt(said: str, phrase: str, at: float, timestamps: list[float]) -> str:
    return VISION_USER_V2.format(
        said=said,
        phrase=phrase,
        at=round(at, 1),
        timestamps=", ".join(f"{t:.1f}" for t in timestamps),
    )
