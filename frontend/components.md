# Component specifications

Every component below is what gets built. Props are described as TypeScript types so the implementation can be written straight from this page.

## Type contract (the only source of truth for data)

```ts
type Confidence = 'high' | 'medium' | 'low';

interface RecipeStep {
  step: number;
  said: string;            // verbatim, Devanagari or Hinglish
  saidRoman?: string;
  estimate: string | null; // always a range, e.g. "2 to 3 tbsp milk"
  confidence: Confidence;
  cue: string;             // text description of the frame
  start: number;           // seconds
  end: number;
  frameUrl?: string;       // presigned, 1 h expiry
  andaazPhrase: string | null;
  verified: boolean;
  approvedBy?: string | null;
  low?: number; high?: number; unit?: string;
}

interface Job {
  jobId: string;
  dishName: string;
  status: 'QUEUED' | 'RUNNING' | 'COMPLETE' | 'FAILED';
  stage?: 'QUEUED' | 'LISTENING' | 'WATCHING' | 'UNDERSTANDING' | 'WRITING' | 'DONE';
  progress?: number;
  failedAt?: string;
  message?: string;
  videoUrl?: string;
  summary?: { steps: number; andaazPhrases: number; unverified: number; language: string };
  recipe?: { title: string; serves: string; totalMinutes: number; steps: RecipeStep[] };
}
```

---

## `PrimaryButton`

```ts
{ label: string; onClick(): void; icon?: ReactNode; loading?: boolean; disabled?: boolean; tone?: 'haldi' | 'cardamom' }
```

- Height 56, radius 14, full width minus gutters.
- `haldi` fill `#E9A23B`, text `#2B2320` (haldi is never a text colour, so the label is dark).
- `cardamom` fill `#4F6B4A`, text `#FFFDF8` — reserved for approval actions.
- Pressed: scale 0.98, `shadow.press` removed. Loading: label hidden, 20 px spinner, width locked.
- Disabled: 40% opacity, `cursor: not-allowed`, no press state.

## `SecondaryButton`

Outline only: 1.5 px `line.hair`, text `ink.primary`, height 52. Used for the second choice on a screen, never for the primary.

## `TextButton`

`ink.secondary`, 14 px, underline on hover only. Used for `Sample dekho →`, `Cancel`, `Trim karein`.

## `StepCard`

```ts
{ step: RecipeStep; active: boolean; onSelect(): void; onChip(): void }
```

- Container: 16 px padding, 1 px `line.hair` bottom border, radius 0 (list rows, not cards).
- Active: background `#FDF0DC`, left border 3 px `accent.gajar`.
- Layout: number (Fraunces 20, `ink.muted`, becomes `accent.gajar` when active) → title line (Inter 15, 600) → her words (Caveat 22, `ink.secondary`) → meta row.
- Meta row: `~2 to 3 tbsp` (13 px) · `<AndaazChip>` · `<ConfidenceDot>`.
- If `estimate` is null, the meta row shows only the timestamps — never an empty badge.

## `AndaazChip`

```ts
{ phrase: string; onClick(): void; size?: 'sm' | 'md' }
```

- Pill, radius 8, background `#FCEADF`, 1 px border `#E2662B`, text `#B04A1E`, 12 px, 600.
- Prefix: a 6 px dot in `accent.gajar`.
- `sm` = in the step card; `md` = in the detail sheet header.
- Contains the phrase exactly as she said it, in the original script.

## `ConfidenceDot`

```ts
{ level: Confidence; withLabel?: boolean }
```

- 8 px dot: high `#4F6B4A`, medium `#C8791C`, low `#B23A2E`.
- `withLabel` adds `medium confidence` in 12 px `ink.secondary`.
- **Always pair the dot with a word** in any context where colour alone would be ambiguous (screen readers get `aria-label="medium confidence"`).

## `CuePhoto`

```ts
{ src?: string; alt: string; ratio?: '16:9' | '4:3'; onClick?(): void }
```

- `radius.md`, 1 px `line.hair`, `object-fit: cover`.
- `alt` is the `cue` text — never empty, never "image".
- Loading: `bg.sunken` with a soft shimmer. Error: `bg.sunken` with the cue text centred in `ink.muted`.
- A 1 px inner shadow at the top edge gives it the look of a photo in a card.

## `VideoPane`

```ts
{ src: string; currentTime: number; onSeek(t: number): void; caption?: string; sticky?: boolean }
```

- 16:9, `bg.sunken` letterbox, controls hidden (we draw our own scrubber).
- `caption` renders bottom-left in a 60% charcoal pill, 13 px, max two lines.
- `sticky` pins it under the header with a 1 px hairline and a small shadow once scrolled.
- Own scrubber: 4 px track `#E8D8BE`, filled `accent.gajar`, 14 px thumb, 44 px touch area.

## `VoiceButton`

```ts
{ start: number; end: number; label?: string; size?: 'md' | 'lg'; audioSrc?: string }
```

- Plays `[start, end]` of the source video, or `audioSrc` (Polly clip) when present.
- While playing, three bars animate in the button and the label becomes `Ruk jao`.
- `lg` is 64 px tall — the cook-along variant.
- Fires `onPlay` once per playback for the analytics counter in the demo.

## `ProcessingStage`

```ts
{ stage: Job['stage']; elapsedSeconds: number }
```

- Four dots with connecting track. Completed = filled haldi, current = pulsing haldi, upcoming = `line.hair`.
- Labels under the dots at 11 px, tracking 1.6, uppercase: `LISTEN · WATCH · SAMAJH · LIK`.
- Heading cross-fades on change (600 ms). Never shows a numeric percentage that can regress.

## `VerifyBanner`

```ts
{ state: 'pending' | 'approved'; onConfirm(): void }
```

- `pending`: 2 px **dashed** `accent.haldi` border, warn icon, text `Confirm with dadi`.
- `approved`: solid `accent.cardamom` border, `#EDF1EA` fill, check icon, text `Dadi approved`.
- This is the only dashed border in the whole product. It is the product's signature.

## `QuantityEditor`

```ts
{ low: number; high: number; unit: string; onChange(v: {low:number;high:number;unit:string}): void }
```

- Two 72 px numeric fields with `inputmode="decimal"`, plus a unit `<select>`.
- Layout: `[low] se [high] [unit ▾]`.
- If `high < low` on blur, swap. Never show an error for this.

## `Toast`

```ts
{ message: string; tone?: 'ok' | 'warn' | 'error'; durationMs?: number }
```

Bottom, 20 px above the safe area, `bg.raised`, 1 px hairline, radius 14, `shadow.sheet`. Slides up 320 ms. Not used for errors that need a decision.

## `EmptyState`

```ts
{ icon: ReactNode; title: string; body: string; action?: { label: string; onClick(): void } }
```

Centred, 240 px max width, icon 40 px in `ink.muted`, title Fraunces 20, body Inter 15 `ink.secondary`.

## `SheetHeader` / `BottomSheet`

- Backdrop `rgba(43,35,32,.4)`, tap to close.
- Panel `bg.raised`, `radius.sheet` top corners, drag handle 40 × 4 px `line.hair`.
- Snaps at 60% and 92% of viewport height. Focus is trapped; `Esc` closes.

## Layout primitives

| Component | Spec |
|---|---|
| `Screen` | `min-height: 100dvh`, `bg.base`, gutter 20, `padding-bottom: 96px` |
| `AppHeader` | 56 px tall, back button 44 × 44, title Fraunces 20, optional right slot |
| `SectionLabel` | 11 px, 600, tracking 1.6, uppercase, `ink.muted` |
| `MetaRow` | 13 px, `ink.secondary`, separated by a 3 px dot |
| `Card` | `bg.raised`, radius 20, `shadow.card`, 16 px padding |

## State management rules

- One `useJob(jobId)` hook owns polling and the job object. No component polls on its own.
- Optimistic updates on `PATCH` step: update local state, then reconcile on response, roll back on error with a toast.
- `VITE_SAMPLE_MODE=true` swaps the fetch layer for the fixtures in `integration/samples/`, with a 1.2 s artificial delay so the processing screen is demoable.
- No global state library. Context + a reducer is enough for one job.

## File structure for the build

```
frontend/
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── api/{client.ts,sample.ts,types.ts}
│   ├── hooks/{useJob.ts,useVideoSync.ts,useWakeLock.ts}
│   ├── components/          ← everything above
│   ├── screens/{Upload,Processing,Recipe,StepDetail,Review,CookAlong}.tsx
│   └── styles/tokens.css
├── index.html
├── tailwind.config.ts       ← generated from tokens/design-tokens.json
└── vite.config.ts
```
