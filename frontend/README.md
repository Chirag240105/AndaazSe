# frontend/ — design and build specification

This folder is the **design contract** for the app. It contains no application code by design: the specs here are written so a developer can build the screens without asking the designer anything, and so the designer can review a build against a written standard.

| File | What it is |
|---|---|
| [`design-system.md`](design-system.md) | Colour, type, spacing, elevation, motion, iconography, accessibility rules |
| [`screens.md`](screens.md) | The five screens: layout, wireframe, states, interactions, copy |
| [`components.md`](components.md) | Every component with props, variants, and behaviour |
| [`figma-brief.md`](figma-brief.md) | How the Figma file is structured, named and handed off |
| [`tokens/design-tokens.json`](tokens/design-tokens.json) | The same decisions as machine-readable tokens (Tailwind-ready) |

## The one-sentence design thesis

> It should feel like a handwritten family recipe card that came to life — warm paper, haldi and gajar colours, her handwriting for her words — never like a dashboard.

## Non-negotiables

1. **Mobile first.** 420 × 900 is the design frame. Desktop is a centred column, never a stretched layout.
2. **Her words are sacred.** Transcript text is never paraphrased, never truncated with an ellipsis inside the sentence, never machine-rewritten. If it must be clipped, it expands.
3. **Every estimate shows its confidence.** No estimate is ever displayed as a bare number without a confidence level and a way to confirm.
4. **One primary action per screen.** Big, thumb-reachable, bottom of the viewport.
5. **No spinner longer than it needs to be.** The processing screen narrates itself in four named stages.

## Handoff order

Build in this order. It matches how the demo video is shot, so the most-seen screens exist first.

1. Recipe view (screen 3) — the hero, on screen for 40 of the 180 seconds
2. Processing (screen 2) — cheap to build, looks impressive
3. Upload (screen 1)
4. Review editor (screen 4)
5. Cook-along (screen 5)
