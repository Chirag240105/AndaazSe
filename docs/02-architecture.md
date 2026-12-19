# 02 · Architecture

> Diagrams in this document are Mermaid and render directly on GitHub. A hand-drawn SVG version of the hero diagram lives at [`diagrams/architecture.svg`](diagrams/architecture.svg) and is embedded in the root README.

## 1. Design principles

1. **Serverless and event-driven.** No server to babysit. Every stage is a Lambda or a managed service.
2. **Each stage is independently testable.** A stage takes a fixed JSON envelope and returns a fixed JSON envelope. You can run it locally with a fixture.
3. **Never push the whole video through a model.** Split by purpose: audio to Transcribe, a handful of frames to the vision model, text to the LLM.
4. **Degrade, never block.** If Bedrock is unavailable, the deterministic fallback parser still produces a usable recipe with low confidence. If the pipeline is broken, the frontend runs on `integration/samples/`.
5. **The human is part of the loop.** Every uncertain estimate carries a *Confirm with dadi* flag.

## 2. System context

```mermaid
flowchart TB
    subgraph people["People"]
        COOK["Cook (dadi)<br/>records on a phone"]
        KEEPER["Family member (Riya)<br/>uploads, reviews, cooks"]
    end

    subgraph system["Andaaz Se"]
        APP["Web app<br/>React PWA"]
        PIPE["Recipe pipeline<br/>Step Functions + Lambda"]
    end

    subgraph aws["AWS"]
        S3[("S3<br/>video, frames, audio")]
        DDB[("DynamoDB<br/>jobs, steps")]
        TR["Transcribe<br/>hi-IN"]
        BR["Bedrock<br/>text + vision"]
        POL["Polly<br/>Hindi voice"]
    end

    COOK -->|"cooks on camera"| KEEPER
    KEEPER -->|"uploads video"| APP
    APP -->|"presigned PUT"| S3
    APP -->|"POST /jobs"| PIPE
    PIPE --> S3
    PIPE --> TR
    PIPE --> BR
    PIPE --> DDB
    PIPE --> POL
    APP -->|"GET /jobs/:id (poll)"| DDB
    APP -->|"follows recipe"| KEEPER
```

## 3. Container view

```mermaid
flowchart LR
    subgraph browser["Browser (React + Vite + Tailwind)"]
        S1["1 Record / Upload"]
        S2["2 Processing"]
        S3["3 Recipe view"]
        S4["4 Review editor"]
        S5["5 Cook-along"]
    end

    subgraph api["API layer"]
        APIGW["API Gateway (HTTP API)<br/>CORS + throttling"]
        L_CREATE["create_job Lambda"]
        L_GET["get_job Lambda"]
        L_UPLOAD["upload_url Lambda"]
    end

    subgraph orchestration["Orchestration"]
        SFN["Step Functions<br/>pipeline.asl.json"]
    end

    subgraph stages["Pipeline stages (Lambda)"]
        ST1["extract_audio<br/>ffmpeg"]
        ST2["start_transcribe<br/>+ check_transcribe"]
        ST3["sample_frames<br/>ffmpeg"]
        ST4["agent_steps<br/>Bedrock + Strands"]
        ST5["assemble_recipe"]
    end

    subgraph data["Data"]
        S3R[("S3 raw")]
        S3A[("S3 artifacts")]
        DDB[("DynamoDB")]
    end

    S1 --> L_UPLOAD --> S3R
    S1 --> L_CREATE --> DDB
    L_CREATE --> SFN
    S2 -->|"poll every 2.5s"| L_GET
    L_GET --> DDB
    SFN --> ST1 --> S3A
    ST1 --> ST2 --> ST3 --> ST4 --> ST5
    ST3 --> S3A
    ST5 --> DDB
    S3 --> S4 --> S5
```

## 4. The pipeline, step by step

| # | Stage | Type | Input | Output | Notes |
|---|---|---|---|---|---|
| 0 | `upload_url` | Lambda | `{filename, contentType, sizeBytes}` | `{uploadUrl, s3Key}` | Presigned PUT, 15 min expiry, content-length enforced |
| 1 | `create_job` | Lambda | `{s3Key, dishName}` | `{jobId, statusUrl}` | Writes job row, starts Step Functions |
| 2 | `extract_audio` | Lambda (container, ffmpeg) | `jobId, s3Key` | `audioKey` | 16 kHz mono WAV. 40 MB video → ~2 MB audio |
| 3 | `start_transcribe` | Lambda | `audioKey` | `transcriptionJobName` | `hi-IN`, word-level timestamps |
| 4 | `check_transcribe` | Lambda | `transcriptionJobName` | `status`, `transcriptKey` | Polled by Step Functions `Wait` loop |
| 5 | `sample_frames` | Lambda (container, ffmpeg) | `jobId, s3Key` | `frameKeys[]` | 1 frame / 2 s, capped at 180 |
| 6 | `agent_steps` | Lambda | transcript + frames | `steps[]` | The AI stage. See `05-ai-pipeline.md` |
| 7 | `assemble_recipe` | Lambda | `steps[]` | `recipe` | Validates, sorts, writes to DynamoDB |
| 8 | — | Step Functions | — | `status: COMPLETE` | Frontend poll sees the recipe |

## 5. State machine

```mermaid
stateDiagram-v2
    [*] --> ValidateJob
    ValidateJob --> ExtractAudio
    ExtractAudio --> StartTranscribe
    StartTranscribe --> WaitForTranscript
    WaitForTranscript --> CheckTranscribe
    CheckTranscribe --> WaitForTranscript: IN_PROGRESS
    CheckTranscribe --> SampleFrames: COMPLETED
    CheckTranscribe --> Failed: FAILED
    SampleFrames --> AgentSteps
    AgentSteps --> AssembleRecipe
    AssembleRecipe --> MarkComplete
    MarkComplete --> [*]
    Failed --> [*]
```

Retry policy: every stage retries twice with exponential backoff (2 s, 8 s) on Lambda service errors only. Any `Catch` routes to `MarkFailed`, which writes `status: FAILED` and `failedAt: <stage>` so the frontend can show *"Could not read the audio"* rather than a spinner forever.

## 6. Why this shape and not a big server

| Option | Verdict |
|---|---|
| One Express/FastAPI server on EC2/ECS | Rejected. Needs patching, a load balancer, and cannot pause between stages. |
| Everything inside one giant Lambda | Rejected. 15-minute limit, ffmpeg + Bedrock in one function is fragile and impossible to test per stage. |
| **Step Functions + small Lambdas** | **Chosen.** Each stage has a contract, retries and failures are visible in one graph, and the console is a demo asset in itself. |
| Queue-based (SQS) fan-out | Overkill for one video at a time. Noted as the scaling path. |

## 7. Data model summary

One DynamoDB table, single-table design:

| PK | SK | Holds |
|---|---|---|
| `JOB#<jobId>` | `META` | status, dish, s3 keys, timings, error |
| `JOB#<jobId>` | `STEP#<n>` | one recipe step (the JSON in the README) |

Read patterns: `Query PK = JOB#<jobId>` returns the job and all steps in one call. See [`04-data-contracts.md`](04-data-contracts.md).

## 8. S3 layout

```
s3://andaaz-raw/jobs/<jobId>/source.mp4          # uploaded by browser, presigned
s3://andaaz-artifacts/jobs/<jobId>/audio.wav      # stage 2
s3://andaaz-artifacts/jobs/<jobId>/transcript.json# stage 3
s3://andaaz-artifacts/jobs/<jobId>/frames/f_0001.jpg ... f_0180.jpg  # stage 5
s3://andaaz-artifacts/jobs/<jobId>/recipe.json    # stage 7
```

Lifecycle: artifacts expire after 30 days. Raw video after 7. Keeps the free tier comfortable.

## 9. Security

- S3 buckets block all public access. The browser gets **time-limited presigned URLs only**.
- Lambdas get least-privilege IAM policies scoped to their own bucket prefix and table.
- API Gateway CORS allowlist from `ALLOWED_ORIGINS`. No wildcard in production.
- Upload guard: content type must be `video/mp4` or `video/quicktime`, size capped by both client and a Lambda check.
- No API keys anywhere. See the Secrets section of the README.

## 10. Cost estimate (one demo run, ap-south-1)

| Service | Usage | Rough cost |
|---|---|---|
| S3 | 40 MB in, ~60 MB frames out | ₹1 |
| Transcribe | 4 min audio | ₹5 |
| Bedrock text | ~8k tokens in, 2k out | ₹8 |
| Bedrock vision | ~14 frames | ₹12 |
| Lambda + Step Functions | 9 transitions, 3 min compute | ₹2 |
| Polly | 12 short clips | ₹1 |
| **Total per job** | | **under ₹30** |

Free-tier credits cover hundreds of demo runs.

## 11. Observability

- Every Lambda logs one structured JSON line per stage: `{jobId, stage, durationMs, outcome}`.
- Step Functions execution history is the timeline. Screenshot it for the submission.
- A CloudWatch dashboard with three widgets: jobs started, jobs failed, average pipeline seconds. Cheap and looks professional in the video.
