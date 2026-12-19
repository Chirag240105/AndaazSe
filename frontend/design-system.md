# Design system

## 1. Concept

A **recipe card from a family tin box**, brought to life. Three references, in order of importance:

1. A cream index card with a ballpoint pen and a turmeric stain.
2. A steel kadai on a gas flame — warm, metallic, slightly imperfect.
3. Modern iOS-grade clarity: generous type, obvious tap targets, no decoration that blocks reading.

What we are **not**: a SaaS dashboard, a purple-gradient AI product, a food-delivery app.

## 2. Colour

| Token | Hex | Name | Use |
|---|---|---|---|
| `bg.base` | `#FFF6E5` | cream | App background, always |
| `bg.raised` | `#FFFDF8` | warm white | Cards, sheets |
| `bg.sunken` | `#F6E7CE` | aged paper | Video letterbox, disabled areas |
| `accent.haldi` | `#E9A23B` | turmeric | Primary button, progress, focus ring |
| `accent.gajar` | `#E2662B` | carrot | The andaaz chip, highlights, active step |
| `accent.cardamom` | `#4F6B4A` | cardamom green | Verified / success only |
| `ink.primary` | `#2B2320` | kadai charcoal | Body text |
| `ink.secondary` | `#6B5D52` | — | Labels, meta, timestamps |
| `ink.muted` | `#A2937F` | — | Placeholders, disabled text |
| `line.hair` | `#DCC9AC` | — | 1.5 px borders, dividers |
| `state.warn` | `#C8791C` | — | Medium confidence |
| `state.error` | `#B23A2E` | — | Failed job |

**Confidence colours** (used on the badge and the chip underline):

| Level | Colour | Never used for |
|---|---|---|
| high | `#4F6B4A` cardamom | anything except confidence and verified |
| medium | `#C8791C` | — |
| low | `#B23A2E` | — |

Contrast: `ink.primary` on `bg.base` is 12.6:1. `ink.secondary` on `bg.base` is 5.1:1 — passes AA for body. `haldi` on cream is 2.1:1, so **haldi is never used for text**, only for fills behind dark text.

## 3. Typography

| Role | Font | Size / line | Weight | Notes |
|---|---|---|---|---|
| Display | **Fraunces** (variable serif) | 34 / 38 | 600 | Screen titles, recipe title |
| Heading | Fraunces | 22 / 28 | 600 | Step numbers, section heads |
| Body | **Inter** | 16 / 24 | 400 | Everything readable |
| Body Devanagari | **Noto Sans Devanagari** | 17 / 28 | 400 | Hindi transcript. Line height larger: Devanagari needs it |
| Her words | **Caveat** 600 | 22 / 30 | 600 | Only dadi's quoted phrases — never UI text |
| Numeric / meta | Inter | 13 / 18 | 500 | Timestamps, confidence, counts |
| Cook-along | Inter | 26 / 36 | 500 | Screen 5 only, deliberately huge |

Rules:

- Two font families per screen maximum, plus Devanagari as a script fallback.
- `font-family: 'Fraunces', 'Noto Serif', Georgia, serif` for display; `'Inter', 'Noto Sans Devanagari', system-ui, sans-serif` for body. **Always put the Devanagari font in the stack** so mixed Hindi/English lines render without a font swap mid-sentence.
- Never letter-space lowercase body text. Small caps only for the `ANDAAZ` eyebrow labels at 11 px, 1.6 px tracking.

## 4. Spacing and grid

4 px base. Scale: `4, 8, 12, 16, 20, 24, 32, 40, 56`.

- Screen gutter: **20 px**.
- Card padding: **16 px** (20 px for the hero card).
- Vertical rhythm between cards: **16 px**.
- Bottom safe area: **96 px** reserved for the sticky primary action.
- Frame: 420 × 900. Content column max-width 480 px on desktop, centred, with the cream background extending full width.

## 5. Shape and elevation

| Token | Value | Use |
|---|---|---|
| `radius.sm` | 8 px | Chips, badges |
| `radius.md` | 14 px | Inputs, buttons |
| `radius.lg` | 20 px | Cards |
| `radius.sheet` | 28 px top corners | Bottom sheets |
| `shadow.card` | `0 2px 10px rgba(43,35,32,.06)` | Cards |
| `shadow.sheet` | `0 -8px 32px rgba(43,35,32,.14)` | Bottom sheets |
| `shadow.press` | `inset 0 1px 0 rgba(255,255,255,.35)` | Primary button, top highlight |

A **2 px dashed haldi border** marks anything the family must confirm. This is the only dashed border in the system.

## 6. Motion

| Interaction | Duration | Easing | Notes |
|---|---|---|---|
| Screen push | 280 ms | `cubic-bezier(.2,.8,.2,1)` | Slide from right |
| Sheet up | 320 ms | `cubic-bezier(.2,.8,.2,1)` | Backdrop fades to 40% |
| Chip tap | 180 ms | ease-out | Scale 0.97 → 1, background to gajar |
| Step highlight on video sync | 220 ms | ease-out | Background wash `#FDF0DC` |
| Processing stage change | 600 ms | ease-in-out | Icon cross-fade, dot pulse |
| Confidence badge appear | 200 ms delay 120 ms | ease-out | Fade + 4 px rise |

Reduced motion: all transforms become opacity-only, and the processing pulse becomes a static dot. Honour `prefers-reduced-motion`.

## 7. Iconography

- 24 px line icons, 1.75 px stroke, rounded caps. Lucide set, no mixing.
- Icons needed: `mic`, `upload`, `play`, `pause`, `check`, `check-circle`, `chevron-right`, `chevron-down`, `pencil`, `volume-2`, `camera`, `alert-triangle`, `sparkles`, `share`, `arrow-left`, `x`.
- No emoji anywhere in the UI. Confidence uses colour + word, never an emoji face.

## 8. Imagery

- The cue photo is the only photographic element. It is displayed at 16:9, `radius.md`, with a 1 px hairline border, never cropped to a circle, never with a filter.
- A subtle paper grain (2% opacity, tiled PNG) sits over `bg.base` only. Not over cards, not over video.

## 9. Voice and copy

| Do | Don't |
|---|---|
| "Sun rahe hain…" / "Listening…" | "Processing audio with ASR" |
| "2 to 3 tbsp milk" | "≈2.4 tbsp" |
| "Confirm with dadi" | "Low confidence, verify output" |
| "Dadi approved" | "Verification complete" |
| "That video is a bit long — try under 5 minutes" | "413 Payload Too Large" |

Sentence case everywhere. No exclamation marks. Hinglish is used for the four processing stage names and for anything spoken to the cook; English for errors and settings.

## 10. Accessibility

- Minimum tap target 44 × 44 px.
- Focus ring: `2px solid #E9A23B`, `2px` offset, always visible on keyboard focus.
- Every icon-only button has an `aria-label`.
- The video element is not the only carrier of information: every cue has a text description.
- Audio clips have a visible transcript of the same words.
- Colour is never the only signal: confidence shows a word as well as a colour.
- Respects `prefers-reduced-motion` and `prefers-color-scheme` (we stay light; there is no dark mode in v1).
