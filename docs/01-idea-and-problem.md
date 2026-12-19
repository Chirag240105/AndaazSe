# 01 · Idea and problem

## 1. The moment we are building for

A family kitchen. Someone is cooking a dish that has been cooked in that house for forty years. A phone is propped against a jar, recording. Nobody is taking notes, because nobody thinks it needs notes.

Years later the dish is gone. Not the recipe — the *technique*. The moment to add the milk. The colour the carrots must reach. The sound the ghee makes.

This is the loss Andaaz Se addresses.

## 2. What "andaaz" means

**Andaaz** (अंदाज़) means estimate, sense, judgement, style. In an Indian kitchen it is the entire cooking grammar:

| Her phrase | Literal | What it encodes |
|---|---|---|
| thoda sa | a little | A quantity, unknown outside her hand |
| jab tak rang gehra ho jaye | until the colour deepens | A visual doneness test |
| ek mutthi | one fistful | A volume unit calibrated to her palm |
| garam hone tak | until hot | A temperature, sensed not measured |
| andaza se namak | salt by feel | A proportion, adjusted per batch |

A written recipe flattens all of this into "2 tbsp" and loses the truth. Our product does the opposite: it **keeps her words, and attaches an honest estimate plus a picture to each one.**

## 3. The problem statement

> Oral recipes die with the person who holds them. Text notes lose the technique. Video keeps everything but is unusable in a kitchen: you cannot scrub to the right moment with wet hands, and a first-timer cannot convert "thoda sa" into a number.

## 4. The product

**Input:** one phone video, 1–5 minutes, of one dish being cooked, with the cook talking.

**Output:** a recipe of 6–12 steps. Each step has:

1. **Her words** — the transcript segment, verbatim, in Devanagari or Roman Hinglish.
2. **A measured range** — `2 to 3 tbsp milk`, never a false-precision single number.
3. **A confidence level** — `high`, `medium`, `low`.
4. **A cue photo** — the exact frame from her video at that moment, so "deep orange and glossy" is visible.
5. **Her voice clip** — the audio span, playable in cook-along mode.
6. **A verification flag** — `verified: false` until the family approves it.

Plus a **review screen** where the family corrects quantities and taps *Dadi approved*, and a **cook-along mode** with large type, one step at a time, and her voice.

## 5. Why this is the right scope

The hackathon brief names the hard problem as *aligning what she says with what she does in the video*. We do not dodge it and we do not claim to solve it perfectly.

Our position, stated plainly to judges:

> A vision model cannot know that her fist is 40 grams of ghee. So we never claim it does. We return a **range**, a **confidence**, a **picture of the moment**, and a **human approval step**. The family's correction is the ground truth, and it is stored.

That is an honest product. It also happens to be the version that can be built and demoed in 36 hours.

## 6. What we deliberately do not build

| Not building | Why |
|---|---|
| A social feed of recipes | Scope. We are one recipe, done well. |
| Automatic perfect measurement | Not possible from monocular video. We would be lying. |
| Multi-language at launch | Hindi/Hinglish only. English is a stretch goal. |
| Login and accounts | A shareable job link is enough for a demo. |
| Nutrition calculation | Requires accurate weights we do not have. |

## 7. Personas

**Dadi (the source).** 60s–80s, cooks daily, speaks Hindi, is not going to type a recipe into an app. Her only job is to cook while a phone records.

**Riya, 24 (the keeper).** Granddaughter, lives in another city, wants the halwa. She records, uploads, reviews, and cooks from cook-along mode. This is our demo user.

**The judge (the evaluator).** Watches a three-minute video. Needs to understand the problem in 20 seconds and see one feature work end to end.

## 8. Judging alignment

| Criterion | How we answer it |
|---|---|
| Problem relevance | Oral-recipe loss is real, personal and unaddressed |
| Use of AWS | Transcribe, Bedrock (text + vision), Step Functions, S3, DynamoDB, Lambda, API Gateway, Polly |
| Technical difficulty | Multimodal grounding: speech timestamps aligned to sampled frames |
| Design | A distinct warm kitchen visual language, not a dashboard |
| Feasibility | Fully serverless, one dish, one golden sample, offline fallback |
| Presentation | A shot-by-shot three-minute video with a real kitchen and a real first-timer |

## 9. The one-line pitch

> **Andaaz Se turns one video of your dadi cooking into a recipe you can actually follow — her words, a measured range, the picture of the moment, and her voice.**
