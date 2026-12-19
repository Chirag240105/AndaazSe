# 06 · The three-minute demo video

Medium length, easy to follow: **3:00**, 12 shots. Written so it can be shot in one afternoon and edited in an hour.

## 1. Rules

- One dish, one kitchen, one cook. Gajar ka halwa.
- Shoot on a phone, 1080p, landscape for screen recording and portrait for the kitchen — do not mix orientations inside one segment.
- Every number on screen must be real. Do not show a recipe the app did not produce.
- Never show a spinner longer than two seconds. Use the pre-processed golden sample.
- Put the *Confirm with dadi* idea on screen by 1:40. That is the idea judges remember.

## 2. Shot list and timing

| # | In | Out | Shot | Content | Where the diagram goes |
|---|---|---|---|---|---|
| 1 | 0:00 | 0:08 | Kitchen, close | Hands grating carrots. Sizzle. No text. | — |
| 2 | 0:08 | 0:20 | Kitchen, medium | Dadi's face, speaking Hindi. Subtitle: *"thoda sa doodh, jab rang gehra ho jaye"* | — |
| 3 | 0:20 | 0:32 | Title card | **Andaaz Se** + one line: *Her recipe lives in her hands. Let's write it down.* | — |
| 4 | 0:32 | 0:45 | Screen capture | Phone in hand, tapping Upload. Show the 4:02 duration and 41 MB. | — |
| 5 | 0:45 | 1:00 | Screen capture | Processing screen: Sun rahe hain → Dekh rahe hain → Samajh rahe hain → Lik rahe hain | small pipeline icon row |
| 6 | 1:00 | 1:20 | Screen capture | Recipe view appears. Scroll the 8 steps. Tap step 4: video seeks, step highlights. | — |
| 7 | 1:20 | 1:40 | Screen capture | The andaaz chip. "thoda sa" → *2 to 3 tbsp milk*, medium, cue photo of glossy carrots, play her voice. | — |
| 8 | 1:40 | 2:00 | Screen capture | Review editor. Correct 2 tbsp → 3 tbsp. Tap **Dadi approved**. Badge turns green. | — |
| 9 | 2:00 | 2:15 | Split screen | Left: dadi saying the line. Right: the cue frame the model picked. | — |
| 10 | 2:15 | 2:40 | Diagram | Architecture, animated left to right | **`docs/diagrams/architecture.svg`** — animate one arrow per beat |
| 11 | 2:40 | 2:55 | Kitchen | Riya, 24, cooking from cook-along mode. Phone propped. Her voice clip plays. | — |
| 12 | 2:55 | 3:00 | End card | "Andaaz Se — her words, a measured range, the picture of the moment." Team names + repo URL | — |

## 3. Voice-over script

> **(shot 1–2, natural kitchen sound, no VO)**
>
> **(shot 3)** Every family has one dish nobody can make like them. And nobody wrote it down.
>
> **(shot 4)** So we record four minutes of dadi cooking. That is the only input.
>
> **(shot 5)** The app listens to her Hindi, watches the video, and works out where each step begins.
>
> **(shot 6)** And it writes the recipe — with her own words, in order.
>
> **(shot 7)** This is the hard part. She said *"thoda sa"*. A little. The app looks at the frame at that second, sees a spoon against the kadai, and gives us **two to three tablespoons** — a range, not a guess dressed up as precision.
>
> **(shot 8)** And it is not sure. So it asks. The family corrects it, and taps *Dadi approved*.
>
> **(shot 9)** Her voice stays attached to every step. You hear her, you see what she saw.
>
> **(shot 10)** Under the hood: Step Functions, Transcribe for the Hindi, Bedrock for the reading of the frames, DynamoDB for the recipe. Serverless, so it costs about thirty rupees a recipe.
>
> **(shot 11)** And then someone who has never made halwa… makes halwa.
>
> **(shot 12)** Andaaz Se. Because the recipe was never in a book.

## 4. How the diagram is animated

Build the diagram as one SVG (`docs/diagrams/architecture.svg`), then in the editor:

1. Place the full SVG at 2:15, scale to fit, with all arrows hidden.
2. Reveal one arrow per ~1.5 s in pipeline order, left to right.
3. At 2:35, dim everything except Step Functions and Bedrock, and hold.

That is three keyframes, not an animation project.

## 5. Recording the app

```bash
# Browser at 420x900 (phone size), 2x zoom, clean profile, no bookmarks bar
npm run dev -- --host
```

- Use `VITE_SAMPLE_MODE=false` for the real upload, but have the golden job **already complete** in a second tab, so if the pipeline is slow you cut to the finished recipe instead of waiting.
- Record at 60 fps if your tool allows. Slow-motion 0.5× on the chip tap looks deliberate.
- Hide the cursor when it is not doing something meaningful.

## 6. Editing notes

- Music: one soft tanpura or harmonium bed, −22 LUFS under VO. No drops, no whooshes.
- Subtitles burned in for the Hindi lines, always. Judges may not read Devanagari.
- Colour: warm. The palette of the app (`#FFF6E5`, `#E2662B`) should feel like the same world as the kitchen footage.
- Hard cut between segments. No cross-fades except into the title card and the end card.

## 7. Submission checklist

- [ ] Video under 3:00, under 100 MB, 1080p, MP4 (H.264)
- [ ] First frame shows the dish, not a logo
- [ ] Repo public, README renders, architecture image loads
- [ ] LICENSE has all three names
- [ ] AWS Builder Center student verification complete
- [ ] Form submitted before midnight IST Sunday
