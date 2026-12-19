# Screens

Five screens. Frame 420 × 900. Each entry has: purpose, wireframe, states, interactions, copy, and acceptance criteria.

Navigation: 1 → 2 → 3 → 4 → 5, with 3b (step detail sheet) available from 3.

---

## Screen 1 · Record / Upload

**Purpose:** get a video into the app in under three taps, with zero configuration.

```
┌──────────────────────────────────────────┐
│                                          │
│  (  Andaaz Se  )              [i]        │  ← 24px wordmark, serif, left
│                                          │
│                                          │
│   Ek video. Bas itna.                    │  ← Fraunces 34/38, ink.primary
│   One video. That's all we need.         │  ← Inter 16/24, ink.secondary
│                                          │
│  ┌────────────────────────────────────┐  │
│  │                                    │  │
│  │            ⬆  (dashed)             │  │  ← drop zone / preview area
│  │                                    │  │     260px tall, radius.lg
│  │      Video chuno ya record karo    │  │     bg.sunken, 2px dashed line.hair
│  │                                    │  │
│  └────────────────────────────────────┘  │
│                                          │
│  ✓ Kadai aur haath frame mein rakhein    │  ← tips, 14px, check icons
│  ✓ Poora process, ek hi shot mein        │
│  ✓ 1 se 5 minute, 720p kaafi hai         │
│                                          │
│  ┌────────────────────────────────────┐  │
│  │        (camera)  Record karo       │  │  ← primary, haldi fill, 56px
│  └────────────────────────────────────┘  │
│  ┌────────────────────────────────────┐  │
│  │        (upload)  Gallery se chuno  │  │  ← secondary, outline
│  └────────────────────────────────────┘  │
│                                          │
│      Sample dekho →                      │  ← text button, loads golden job
└──────────────────────────────────────────┘
```

### States

| State | Appearance |
|---|---|
| Empty | As drawn |
| Video chosen | Drop zone becomes a 16:9 thumbnail with a play overlay, filename + `4:02 · 41 MB` beneath, primary button becomes **"Recipe banao"** |
| Too large | Thumbnail shown, primary disabled, inline warning under it: *"Yeh video thodi badi hai — 5 minute se kam rakhein"* + "Trim karein" hint |
| Wrong type | Drop zone shakes 1× (200 ms), message: *"MP4 ya MOV chahiye"* |
| Uploading | Progress bar inside the thumbnail, % centred, cancel (×) top-right |
| Upload failed | Thumbnail dimmed, *"Upload nahi hua. Dobara try karein"* + Retry button |

### Interactions

- `Record karo` opens the native camera (`<input capture="environment">`).
- `Gallery se chuno` opens the file picker, `accept="video/mp4,video/quicktime"`.
- `Sample dekho` loads the pre-processed golden job and jumps to screen 3. This exists so the demo never waits on AI.
- Drag-and-drop is supported on desktop but is not the primary path.

### Copy (verbatim)

- Title: **Ek video. Bas itna.**
- Sub: One video. That's all we need.
- Tips: `Kadai aur haath frame mein rakhein` · `Poora process, ek hi shot mein` · `1 se 5 minute, 720p kaafi hai`
- Primary: **Record karo** · Secondary: **Gallery se chuno** · Tertiary: `Sample dekho →`

### Acceptance criteria

- [ ] One tap reaches the camera, two taps reach a chosen file
- [ ] Size and type are validated before upload, with a human message
- [ ] The primary action is fully inside the thumb zone (bottom 40% of the screen)
- [ ] Works with the keyboard closed and the address bar expanded

---

## Screen 2 · Processing

**Purpose:** make a 60–120 second wait feel like watching someone work, not like waiting for a spinner.

```
┌──────────────────────────────────────────┐
│  ←                                       │
│                                          │
│        ┌────────────────────┐            │
│        │   (waveform icon)  │            │  ← 72px circle, haldi 12% fill
│        │      ◜◝◜◝◜◝        │            │     animated bars, 3 bars
│        └────────────────────┘            │
│                                          │
│        Sun rahe hain…                    │  ← Fraunces 26, changes per stage
│        Listening to her voice            │  ← Inter 15, ink.secondary
│                                          │
│   ●━━━━━●━━━━━○━━━━━○━━━━━○              │  ← 4 dots, 2px track, filled = done
│   Listen  Watch  Samajh  Lik             │  ← 11px labels
│                                          │
│   ┌────────────────────────────────────┐ │
│   │  Step 1 of 8                       │ │  ← appears only after stage 3
│   │  "gajar ko chheel ke daal do"      │ │     live-filling preview
│   └────────────────────────────────────┘ │
│                                          │
│   1 min 12 sec · usually 1–2 minutes     │  ← Inter 13, ink.muted
│                                          │
│              Cancel                      │
└──────────────────────────────────────────┘
```

### Stage mapping

| API `stage` | Icon animation | Heading | Subline |
|---|---|---|---|
| `QUEUED` | dot pulse | "Shuru kar rahe hain…" | Getting ready |
| `LISTENING` | 3 bars, staggered | "Sun rahe hain…" | Listening to her voice |
| `WATCHING` | frame flicker (3 thumbnails cycling) | "Dekh rahe hain…" | Watching what her hands do |
| `UNDERSTANDING` | sparkle pulse | "Samajh rahe hain…" | Understanding "thoda sa" |
| `WRITING` | pen line drawing | "Lik rahe hain…" | Writing the recipe |
| `DONE` | check, green | — | navigate to screen 3 |

### States

- **Running:** as drawn. Polls `GET /jobs/{id}` every 2.5 s (`VITE_POLL_INTERVAL_MS`).
- **Long wait (>90 s):** an extra muted line appears: *"Thoda time lagega — video lambi hai."* No new screen.
- **Failed:** icon becomes `alert-triangle` in `state.error`; heading *"Ruk gaya"*; body names the failed stage in plain words (from the `failedAt` → copy table below); buttons **Dobara try karein** and **Doosri video chuno**.
- **Offline:** banner *"Internet nahi hai — wapas aate hi resume hoga"*, polling pauses, resumes on `online`.

### `failedAt` → human copy

| `failedAt` | Message |
|---|---|
| `TRANSCRIBE` | "Awaaz padh nahi paaye. Shor kam karke dobara try karein." |
| `EXTRACT_AUDIO` | "Video se awaaz nahi nikli. Kya video mein aawaz hai?" |
| `SAMPLE_FRAMES` | "Video ke frames nahi ban paye. File kharab ho sakti hai." |
| `AGENT` | "Recipe samajh nahi paaye. Ek aur koshish karein." |
| `ASSEMBLE` | "Recipe save nahi hui. Dobara try karein." |

### Interactions

- `Cancel` stops polling and returns to screen 1. It does not kill the Step Functions execution (it may already be done).
- The screen **never** shows a percentage that goes backwards.

### Acceptance criteria

- [ ] Stage names change at least every 8 seconds during a real run
- [ ] A failure shows the correct human sentence, never a stack trace or a raw enum
- [ ] Polling stops when the tab is hidden and resumes on visibility change
- [ ] Works entirely on sample data when `VITE_SAMPLE_MODE=true`

---

## Screen 3 · Recipe view (the hero)

**Purpose:** the recipe, with the video, so you can see the moment behind each step. This screen carries the demo.

```
┌──────────────────────────────────────────┐
│ ←  Gajar ka halwa            [⋯] [⇪]    │  ← title in Fraunces 22
├──────────────────────────────────────────┤
│ ┌──────────────────────────────────────┐ │
│ │                                      │ │
│ │        (video, 16:9)                 │ │  ← sticky, plays inline
│ │                                      │ │     current step overlaid
│ │   ┌────────────────────────────┐     │ │     bottom-left as a caption
│ │   │ 4 · doodh thoda sa daalna  │     │ │
│ │   └────────────────────────────┘     │ │
│ └──────────────────────────────────────┘ │
│  ▶ ━━━━━━━━●──────────────────  2:22/4:02│  ← scrubber, 4px
│                                          │
│  8 steps · 45 min · 5 andaaz             │  ← meta row, 13px
│  ⚠ 5 steps need dadi's confirmation      │  ← warn row, tap → filter
│                                          │
│ ┌──────────────────────────────────────┐ │
│ │ 1  Gajar chheel kar daalein          │ │  ← active step: bg #FDF0DC
│ │    "gajar ko chheel ke daal do"      │ │  ← Caveat 22, her words
│ │    0:12 – 0:18                       │ │
│ ├──────────────────────────────────────┤ │
│ │ 2  Ghee garam karein                 │ │
│ │    "ghee garam hone tak"             │ │
│ │    ~2 min · [thoda sa]  ⚠           │ │  ← chip + confidence dot
│ ├──────────────────────────────────────┤ │
│ │ 3  Doodh daalein                     │ │
│ │    "doodh thoda sa daalna"           │ │
│ │    ~2 to 3 tbsp · [thoda sa]  ⚠     │ │
│ └──────────────────────────────────────┘ │
│                                          │
│ ┌──────────────────────────────────────┐ │
│ │        Start cooking                 │ │  ← sticky primary → screen 5
│ └──────────────────────────────────────┘ │
└──────────────────────────────────────────┘
```

### Behaviour

- The video is `sticky top-0` and stays visible while the step list scrolls.
- On `timeupdate`, the step whose `[start, end]` contains `currentTime` becomes active: background wash, number turns gajar, list auto-scrolls it into view (but **stops auto-scrolling for 8 seconds after the user scrolls manually** — do not fight the user).
- Tapping a step seeks the video to `step.start` and pauses.
- Tapping an `andaaz` chip opens **3b · step detail sheet**.

### 3b · Step detail sheet

```
┌──────────────────────────────────────────┐
│              ▁▁▁▁                        │  ← drag handle
│                                          │
│  "doodh thoda sa daalna,                 │  ← Caveat 24
│   jab gajar ka rang gehra ho jaye"       │
│                                          │
│  ┌────────────────────────────────────┐  │
│  │        (cue photo 16:9)            │  │  ← the frame at 2:22
│  └────────────────────────────────────┘  │
│  "gajar gehra orange aur chamakdar"      │  ← cue text, Inter 15 italic
│                                          │
│  ANDAAZ · THODA SA                       │  ← eyebrow 11px, tracking 1.6
│  ┌────────────────────────────────────┐  │
│  │  2 to 3 tbsp doodh                 │  │  ← Fraunces 28
│  │  ● medium confidence               │  │  ← warn dot + word
│  │  Spoon ke hisaab se andaza         │  │  ← reasoning, 13px muted
│  └────────────────────────────────────┘  │
│                                          │
│  ┌──────────────┐  ┌──────────────┐      │
│  │ ▶ Sun lo     │  │ ✎ Theek karo │      │  ← play her clip / edit
│  └──────────────┘  └──────────────┘      │
│                                          │
│  ┌────────────────────────────────────┐  │
│  │   ⚠  Confirm with dadi             │  │  ← dashed haldi border
│  └────────────────────────────────────┘  │
└──────────────────────────────────────────┘
```

- `Sun lo` plays the audio span `[start, end]` from the source video (or the Polly clip if generated), with the button showing a live waveform.
- `Theek karo` opens screen 4 focused on this step.
- The dashed **Confirm with dadi** block is a button: tapping it marks `verified: true, approvedBy: "family"` and turns into a green **Dadi approved** pill.

### States

| State | Appearance |
|---|---|
| Complete | As drawn |
| No andaaz phrases found | Meta row shows `0 andaaz`; a single muted note: *"Sab kuch naapa gaya tha — badhiya."* |
| Fallback recipe (no AI) | Top banner, warn fill: *"AI se nahi bana — dadi se confirm karein"* |
| Video unavailable | Video area collapses to a 120 px card with the cue photo of step 1 and a note |

### Acceptance criteria

- [ ] Scroll position and video time stay in sync in both directions
- [ ] Auto-scroll yields to the user for 8 s after manual scroll
- [ ] Every estimate is visible with a confidence word, not only a colour
- [ ] Chip is reachable by keyboard and opens the sheet with focus trapped
- [ ] On a 420 × 900 frame, at least 2.5 steps are visible below the video

---

## Screen 4 · Review editor

**Purpose:** the family fixes what the model guessed, and the recipe becomes theirs.

```
┌──────────────────────────────────────────┐
│ ←  Review               3 of 5  [Save]   │
├──────────────────────────────────────────┤
│                                          │
│  ┌────────────────────────────────────┐  │
│  │   (cue photo 16:9)                 │  │
│  └────────────────────────────────────┘  │
│                                          │
│  Step 3 · Doodh daalein                  │  ← Fraunces 22
│  "doodh thoda sa daalna"                 │  ← Caveat 22
│                                          │
│  AI ka andaza                            │  ← label 13px secondary
│  ┌────────────┐ ┌────────────┐           │
│  │ 2          │ │ tbsp    ▾  │           │  ← number input + unit select
│  └────────────┘ └────────────┘           │
│  se  ┌────────────┐                      │
│      │ 3          │                      │  ← range end
│      └────────────┘                      │
│                                          │
│  ● medium confidence · "spoon ke hisaab  │
│    se"                                   │
│                                          │
│  Kya badalna hai?  (chips)               │
│  [ 2 se 3 tbsp ] [ 1 katori ] [ 3 tbsp ] │  ← one-tap common corrections
│                                          │
│  Note (optional)                         │
│  ┌────────────────────────────────────┐  │
│  │                                    │  │
│  └────────────────────────────────────┘  │
│                                          │
│  ┌────────────────────────────────────┐  │
│  │      ✓  Dadi approved              │  │  ← primary, cardamom fill
│  └────────────────────────────────────┘  │
└──────────────────────────────────────────┘
```

### Behaviour

- Opens at the first unverified step, not step 1.
- The range is two inputs, `low` and `high`. If `high < low`, they swap silently on blur.
- The three correction chips are generated: the AI estimate, "one katori", and the AI estimate rounded up by one unit. One tap fills the inputs.
- `Dadi approved` saves `PATCH /jobs/{id}/steps/{n}` with `{low, high, unit, note, verified: true}`, then advances to the next unverified step. On the last one, it returns to screen 3 with a toast: *"Recipe dadi approved ✓"*.
- `Save` (top right) saves without verifying.

### States

- **All verified:** screen is replaced by a green card: *"Sab steps confirm ho gaye. Recipe taiyar hai."* + button to screen 5.
- **Save in flight:** button shows a spinner and is disabled; edits are kept locally.
- **Save failed:** inline red line under the button, edits preserved, Retry.

### Acceptance criteria

- [ ] A quantity can be corrected in ≤ 3 taps
- [ ] Numeric keyboard opens for the number fields (`inputmode="decimal"`)
- [ ] Unsaved-changes guard on back navigation
- [ ] Optimistic update: the recipe screen shows the new value immediately

---

## Screen 5 · Cook-along

**Purpose:** actually cook. One step, huge type, her voice, wet hands.

```
┌──────────────────────────────────────────┐
│  ✕                        Step 3 of 8    │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━   │  ← 6px progress
│                                          │
│                                          │
│   3                                      │  ← Fraunces 64, gajar, 30% opacity
│                                          │
│   Doodh daalein                          │  ← Inter 30/40, 500
│                                          │
│   ┌────────────────────────────────────┐ │
│   │        (cue photo 4:3)             │ │  ← 4:3, larger crop
│   └────────────────────────────────────┘ │
│                                          │
│   2 se 3 tbsp                            │  ← Fraunces 28
│                                          │
│   ┌────────────────────────────────────┐ │
│   │  ▶  Sun lo — dadi ki awaaz         │ │  ← 64px tall, full width
│   └────────────────────────────────────┘ │
│                                          │
│   "doodh thoda sa daalna, jab gajar      │  ← Caveat 22, muted
│    ka rang gehra ho jaye"                │
│                                          │
│  ┌────────────────┐  ┌────────────────┐  │
│  │  ← Pichla      │  │  Aage →        │  │  ← 56px each
│  └────────────────┘  └────────────────┘  │
└──────────────────────────────────────────┘
```

### Behaviour

- Screen wake lock is requested while this screen is open (fall back silently if unsupported).
- `Sun lo` plays the audio span. Big, because it is the main affordance.
- `Aage` advances; on the last step it shows the share card.
- A long-press on the step number toggles a "keep screen on / torch" hint — optional, cut first.
- No auto-advance. Cooking is not a slideshow.

### States

- **Verified step:** a small green `✓ Dadi approved` line under the estimate.
- **Unverified step:** a dashed haldi line: `⚠ Dadi se confirm karna baaki hai`.
- **Audio unavailable:** the play button is replaced by the cue text only, no error.

### Acceptance criteria

- [ ] Body text ≥ 26 px; the estimate ≥ 28 px
- [ ] The primary action is reachable with a thumb without scrolling
- [ ] Screen does not sleep while this screen is open
- [ ] Every step can be understood without playing the audio (text alternative present)

---

## Screen map

```
1 Upload ──▶ 2 Processing ──▶ 3 Recipe ──▶ 3b Step detail ──▶ 4 Review
                   │              │
                   ▼              └──▶ 5 Cook-along ──▶ Share card
               2b Error
```

## Shared chrome

- Back arrow top-left on 2, 3, 4; ✕ on 5 (closing cook-along returns to the recipe).
- No bottom tab bar. This is a linear task, not an app with sections.
- Every screen has a `data-screen` attribute for the demo recording automation.
