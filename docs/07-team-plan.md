# 07 · Team plan

## 1. Who owns what

| Area | Lead | Support | Deliverable |
|---|---|---|---|
| Product framing, pitch, judge narrative | Chirag | Avani | `docs/01`, pitch script |
| AWS infrastructure, SAM, Step Functions | Chirag | Arnav | `backend/template.yaml`, deployed stack |
| Pipeline stage Lambdas | Chirag | Arnav | `backend/src/stages/*` |
| Data layer, DynamoDB, contracts | Chirag | Arnav | `docs/04`, `src/shared` |
| Frontend implementation | Arnav | Avani | `frontend/` screens built in React |
| API wiring and polling client | Arnav | Chirag | `src/api/client.ts` |
| Design system, tokens, screen design | Avani | Arnav | `frontend/design-system.md`, `screens.md` |
| Sample footage, golden sample | Avani | Chirag | `integration/samples/` |
| Demo video, edit, submission form | Avani | Chirag (script), Arnav (screen capture) | final MP4 |

Everyone touches the demo. Nobody owns "polish" alone.

## 2. The parallel tracks

The point of the frozen contract in `integration/` is that these three tracks never block each other.

```mermaid
flowchart LR
    subgraph T1["Track 1 · Chirag"]
        A1["SAM template + buckets"] --> A2["extract_audio<br/>sample_frames"]
        A2 --> A3["Step Functions wiring"]
        A3 --> A4["agent_steps + fallback"]
        A4 --> A5["assemble_recipe<br/>DynamoDB writes"]
    end
    subgraph T2["Track 2 · Arnav"]
        B1["Vite + Tailwind shell"] --> B2["Upload + Processing"]
        B2 --> B3["Recipe view + video sync"]
        B3 --> B4["Review + cook-along"]
        B4 --> B5["wire to real API"]
    end
    subgraph T3["Track 3 · Avani"]
        C1["Design tokens + Figma"] --> C2["5 screens, all states"]
        C2 --> C3["Component specs"]
        C3 --> C4["Shoot kitchen footage"]
        C4 --> C5["Golden sample + video edit"]
    end
    C2 -.->|"specs"| B3
    A5 -.->|"real JSON"| B5
```

## 3. Timeline

Assume the form closes at midnight IST on Sunday.

### Saturday (today)

| Time | Chirag | Arnav | Avani |
|---|---|---|---|
| till 14:00 | SAM skeleton, buckets, table, IAM | Vite + Tailwind + router + fonts | Design tokens, colour and type lock |
| 14:00–17:00 | `extract_audio`, `sample_frames` with ffmpeg containers | Upload screen + Processing screen with fake stages | Screen 3 and 4 specs, all states |
| 17:00–20:00 | `start_transcribe` / `check_transcribe` loop | Recipe view with sample JSON, video sync | Shoot kitchen footage with dadi |
| 20:00–23:00 | `agent_steps` first real run on the golden video | Step detail sheet: chip, cue photo, voice | Golden sample hand-checked against footage |
| 23:00 | **Gate: one real video produces ≥6 steps** | | |

### Sunday

| Time | Chirag | Arnav | Avani |
|---|---|---|---|
| 08:00–11:00 | `assemble_recipe`, error paths, `failedAt` | Review editor + Dadi approved | Cook-along screen spec + build |
| 11:00–13:00 | Deploy, CORS, presign verified from a phone | Wire to real API, fix contract drift | README, docs polish, screenshots |
| 13:00–15:00 | Load test once with a second video, note failures | Polish, empty states, error states | **Record video** with Arnav's screen capture |
| 15:00–17:00 | CloudWatch dashboard screenshot for the video | Final bug fixes, freeze | Edit video, subtitles, music |
| 17:00–19:00 | Review the video for technical accuracy | Upload the video | Submit the form |
| 19:00 | Buffer. Do not use it for a new feature. | | |

## 4. Definition of done

A feature is done when:

1. It works from a phone-sized browser, not just a laptop.
2. Its failure state is designed, not a white screen.
3. The other two people can run it from the README without asking you.
4. It is merged to `main` and deployed.

## 5. Cut list, in order

Cut from the top. Never cut the last three.

1. Cognito login → use a shareable link
2. Share card screen
3. English translation of the recipe
4. Polly voice generation → play the raw audio clip instead
5. Family notes / comments on a step
6. CloudWatch dashboard
7. **Never cut:** the recipe view, the cue photo, the voice clip

## 6. Rituals

- **11:00 and 20:00, five minutes.** What shipped, what is stuck, what changed in the contract.
- **Contract changes** are announced in the group before the code is pushed. If the contract changes, `integration/openapi.yaml` changes in the same PR.
- **No feature after 17:00 Sunday.** Only fixes and the video.
