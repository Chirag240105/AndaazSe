# 05 · The AI pipeline

This is the technical heart of the project. Read it before touching `backend/src/stages/agent_steps`.

## 1. The problem in AI terms

Given:

- a transcript with word-level timestamps, in Hindi/Hinglish
- a set of frames with timestamps

Produce: an ordered list of cooking steps, where each **vague quantitative phrase** is grounded to a **visual moment** and resolved to a **range** with a **confidence**.

Two sub-problems:

1. **Segmentation** — where does one step end and the next begin? (language problem)
2. **Grounding** — what was in the kadai when she said "thoda sa"? (vision problem)

## 2. Why four stages and not one big prompt

| Approach | Problem |
|---|---|
| Send transcript + 180 frames to one model | Way over the context budget, expensive, and the model loses the thread |
| One prompt per step with all frames | Slow, and no control over which frames matter |
| **Two-pass: text segmentation, then targeted vision** | **Chosen.** Cheap text pass, then 10–20 frames total across the whole video |

Cost comparison for a 4-minute video: naive ≈ 180 image tokens-heavy calls; ours ≈ 1 text call + 1 call per andaaz phrase (capped at 12).

## 3. Stage 3a — segmentation (text only)

**Model:** any Bedrock text model with a decent context window (`BEDROCK_TEXT_MODEL_ID`).

**Input:** the normalised transcript segments, numbered, with timestamps.

**Task:** group them into 6–12 cooking steps, and flag vague phrases.

Prompt contract (full text in `backend/src/shared/prompts.py`):

```
You are helping document an Indian home recipe that was never written down.
The cook speaks Hindi or Hinglish. She describes quantities by feel.

Rules:
- Group the transcript into 6 to 12 steps, in order. Never invent a step.
- Each step's "said" must be verbatim from the transcript, only trimming filler.
- Keep her Hindi as-is in "said". Put a Roman transliteration in "saidRoman".
- Flag a phrase as andaaz ONLY if it encodes a quantity, a duration, a
  temperature or a doneness test that a beginner could not reproduce.
  Examples: "thoda sa", "ek mutthi", "jab tak rang gehra ho", "garam hone tak".
- Do NOT flag ordinary words.
- Return JSON only. No commentary.
```

**Output:** `steps[]` with `start`, `end`, `said`, `andaazPhrase` (or `null`).

**Guardrail:** if the model returns fewer than 3 steps or more than 14, we retry once with a stronger instruction, then fall back.

## 4. Stage 3b — frame selection

For each andaaz phrase:

1. Take frames whose timestamp is in `[start - 4s, end + 4s]`.
2. If more than 4 frames qualify, keep the ones nearest the phrase midpoint and the one at `end` (the "result" moment).
3. Always include one frame from the *start* of the step as context.

That gives roughly 3–4 frames per phrase, and 12 phrases max = 48 frames worst case, typically 20.

## 5. Stage 3c — vision grounding

**Model:** `BEDROCK_VISION_MODEL_ID`.

Two questions in one call, because two calls doubled the latency for no gain:

```
You are looking at frames from a home cooking video.
The cook said: "{said}" — the vague phrase is "{phrase}" at {t} seconds.
Frame timestamps: {timestamps}

1. Describe what is happening in each frame, in one short phrase.
   Mention the container, the food, its colour and texture, and any tool
   or hand visible. If a spoon, katori, bowl or fist is visible, say so
   and estimate its size relative to the container.
2. Using the visual evidence, estimate what "{phrase}" means here as a
   QUANTITY or a DONENESS TEST.

Return JSON:
{
  "frames": [{"ts": 142.0, "description": "..."}],
  "estimate": "2 to 3 tbsp milk",
  "unit": "tbsp",
  "low": 2, "high": 3,
  "cue": "carrots deep orange and glossy",
  "confidence": "high|medium|low",
  "reasoning": "one sentence, mention the reference object you used",
  "bestFrameTs": 142.0
}

Never return a single number. Always a range. If you cannot see a reference
object, set confidence to "low" and say what is missing.
```

**Why the range is enforced in the prompt and again in code:** models love to answer "2 tbsp". The prompt forbids it, and `assemble_recipe` rewrites any single number into a ±25% range and drops confidence one level. Belt and braces.

## 6. Confidence rubric (fixed, so it is explainable to judges)

| Level | Condition |
|---|---|
| `high` | A reference object (spoon, katori, hand) is visible in the frame, and the model's reasoning names it |
| `medium` | A frame is visible but no clear reference object; estimate is proportional ("about a quarter of the kadai") |
| `low` | No frame within ±4 s, or the model hedged, or the fallback parser produced it |

This rubric is what makes the *Confirm with dadi* badge trustworthy rather than decorative.

## 7. The fallback parser

If Bedrock is throttled, unavailable, or returns invalid JSON twice, we still ship a recipe.

`src/shared/fallback.py` does:

1. Split the transcript at pauses > 700 ms into 8–14 chunks.
2. Match a small lexicon of andaaz phrases (regex, Hindi + Roman).
3. For each match, use a static table of common kitchen equivalences:

| Phrase | Fallback estimate | Confidence |
|---|---|---|
| thoda sa | a small amount, about 1 to 2 tsp | low |
| ek mutthi | one fistful, about 30 to 50 g | low |
| ek katori | one katori, about 100 to 150 ml | medium |
| ek chammach | one spoon, about 5 to 8 ml | medium |
| jab tak rang gehra ho | until the colour deepens (2 to 4 min more) | low |

Every fallback step is `confidence: low` and `verified: false`, and the recipe header shows a banner: *"Generated without AI — please confirm with dadi."*

This is not a hack; it is a real degradation path, and it is the reason the demo cannot fail on stage.

## 8. Orchestration inside the stage

The Strands agent (or plain boto3 if Strands is fighting you) gets three tools:

```python
tools = [
    get_transcript_window(start, end),   # returns text + word timings
    get_frames(start, end, limit),       # returns presigned image bytes
    save_step(step_json),                # validates and writes to DynamoDB
]
```

Keep the loop bounded: `max_turns=12`. A free-roaming agent is not worth debugging in 36 hours. The deterministic sequence above is the plan; the agent only decides *which* frames to look at when the automatic window is ambiguous.

## 9. Prompt versioning

Every prompt lives in `src/shared/prompts.py` as a module-level constant with a version suffix (`SEGMENT_PROMPT_V3`). The `agent_steps` output records `promptVersion` on the job row. When something regresses, you can see which prompt did it.

## 10. Evaluation, cheaply

We do not have a labelled dataset. We have one golden sample: `integration/samples/recipe_golden.json`, hand-checked by a human against the real video.

`backend/tests/test_agent_contract.py` checks:

- the output validates against the schema
- every `estimate` contains a range
- every `start`/`end` pair is inside the video duration
- no step has an empty `said`
- steps are ordered and contiguous

Run it on the golden transcript. It is not a benchmark; it is a smoke alarm.

## 11. What we would do with more time

1. A hand-labelled set of 20 andaaz phrases to measure the range error in grams.
2. Depth or a reference-object calibration step ("place a 1-rupee coin next to the kadai").
3. Speaker diarisation, so a second person's comments do not become steps.
4. Feeding the family's corrections back as few-shot examples per household — the real moat.
