# Figma brief

If the team has 45 minutes for design tooling, spend it here. Everything else is written in `screens.md`.

## 1. File structure

One file, `Andaaz Se — v1`. Pages in this order:

| Page | Contents |
|---|---|
| `00 · Cover` | Project name, one-line thesis, palette strip, the three contributors |
| `01 · Foundations` | Colour styles, text styles, spacing scale, elevation, icon set |
| `02 · Components` | Every component in `components.md`, with all variants and states |
| `03 · Screens` | Five screens + the step detail sheet, each at 420 × 900 |
| `04 · States` | Empty, loading, error, offline, fallback-recipe for each screen |
| `05 · Motion` | Keyframes for the four processing stages and the chip tap |
| `06 · Video frames` | The 16:9 frames used in the demo video: title card, diagram beat, end card |
| `07 · Scratch` | Anything in progress. Never link to this page from the app |

## 2. Naming

```
Screens:    03 / Recipe view / Default
            03 / Recipe view / Scrolled
            03 / Step detail / Medium confidence
Components: AndaazChip / sm / Default
            AndaazChip / sm / Pressed
Frames:     01 · Foundations / Colour
```

Never `Frame 427`, `Group 12`, `Rectangle copy 3`. If a layer survives to handoff, it has a name.

## 3. Frames

- Mobile frame: **420 × 900**, no device chrome inside the artboard (add chrome only in the video composition).
- Desktop: **1440 × 900** with the same 480 px centred column. Design it once, at the end, in 10 minutes.
- Every screen frame has a title above it in 14 px, `#6B5D52`, so a screenshot is self-explanatory.

## 4. Styles to create before drawing anything

Colour styles (exactly the token names from `design-system.md`):

```
bg/base, bg/raised, bg/sunken,
accent/haldi, accent/gajar, accent/cardamom,
ink/primary, ink/secondary, ink/muted,
line/hair, state/warn, state/error
```

Text styles:

```
display/34, heading/22, body/16, body-deva/17,
herwords/22, meta/13, eyebrow/11, cookalong/30
```

Effects: `shadow/card`, `shadow/sheet`. Radii as local styles: `8, 14, 20, 28`.

## 5. Components to make as real Figma components

Only these. Everything else can be a group.

1. `PrimaryButton` — default, pressed, loading, disabled, two tones
2. `SecondaryButton` — default, pressed, disabled
3. `StepCard` — default, active, no-estimate, verified
4. `AndaazChip` — sm, md
5. `ConfidenceDot` — high, medium, low, with and without label
6. `CuePhoto` — loaded, loading, error
7. `VerifyBanner` — pending, approved
8. `ProcessingStage` — four stages
9. `VoiceButton` — idle, playing, two sizes
10. `QuantityEditor` — default, focused, error

## 6. Handoff

- Set the frame to **Dev Mode** and mark spacing with the 4 px scale only.
- Every component gets a short description in the Figma component description field, copied from `components.md`.
- Export the palette as a PNG strip for the video's foundations beat.
- Export the architecture SVG at 2× for the diagram beat: `docs/diagrams/architecture.svg` → PNG 2320 × 1760.

## 7. The 45-minute path

If time is short, this is the minimum that unblocks the build:

1. Foundations page: 12 colour styles, 8 text styles (10 min)
2. Screen 3 at 420 × 900, default state only (15 min)
3. `StepCard`, `AndaazChip`, `VerifyBanner` as components (12 min)
4. Screen 2 with four stage variants (8 min)

The rest can be built directly from `screens.md` wireframes. That is why they are drawn so precisely.

## 8. What not to spend time on

- Prototyping. It does not ship.
- Dark mode. Not in v1.
- Desktop layouts beyond the centred column.
- Illustration or mascots. The photography is the warmth.
