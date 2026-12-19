<div align="center">

# Andaaz Se

**अंदाज़ से — "by feel", not by the book.**

Turn one phone video of your dadi cooking into a recipe a first-timer can actually follow.

`Winter Hacks 2026` · `Bharat Builds Tour` · built on AWS Builder Center

</div>

---

## The problem, in one line

Dadi has cooked the same gajar ka halwa for forty years and has never written a single line down.
Her recipe lives in her hands and in phrases like **"thoda sa daalna"**, **"jab tak rang gehra ho jaye"**, **"ek mutthi"**.
When she stops cooking, the recipe is gone.

## What we build

Andaaz Se takes **one short video** of someone cooking and returns a **structured, followable recipe**:

| It does this | So that |
|---|---|
| Transcribes the Hindi / Hinglish commentary with word timestamps | Her words become searchable text, not lost audio |
| Finds the vague "andaaz" phrases | The hard parts are surfaced, not smoothed over |
| Looks at the video frames around each vague phrase | "thoda sa" gets a measured range: *2 to 3 tbsp* |
| Saves the exact frame as a cue photo + her voice clip | You see and hear what "done" looks like |
| Adds a confidence level and a **"Confirm with dadi"** badge | Honest estimates instead of fake precision |
| Gives a family review screen to correct and approve | The family owns the recipe, the app does not guess alone |

One step of output looks like this:

```json
{
  "step": 4,
  "said": "doodh thoda sa daalna, jab gajar ka rang gehra ho jaye",
  "estimate": "2 to 3 tbsp milk",
  "confidence": "medium",
  "cue": "carrots deep orange and glossy",
  "frame": "s3://andaaz-artifacts/jobs/job1/frames/f_0142.jpg",
  "voiceClip": { "start": 142.0, "end": 146.5 },
  "verified": false
}
```

## Why this 

- **Emotional, not technical.** Everyone has a dadi, nani, amma or mausi whose food they cannot reproduce.
- **The hard AI problem is the brief's hard problem.** Aligning *what she says* with *what she does* in a video.
- **Our answer is honest.** We do not claim perfect measurement. We return a range, a confidence, a visual cue, and a human review step. That turns the model's weak spot into a product feature.
- **It demos in three minutes** and every screen is visually distinct.

## Architecture at a glance

![Andaaz Se architecture](docs/diagrams/architecture.svg)

Full written architecture: [`docs/02-architecture.md`](docs/02-architecture.md) · UML set: [`docs/03-uml-diagrams.md`](docs/03-uml-diagrams.md)

**Short version:** phone uploads video to S3 with a presigned URL → a job row goes into DynamoDB → Step Functions runs the pipeline (extract audio → Transcribe `hi-IN` → sample frames with ffmpeg → Bedrock agent estimates the andaaz phrases → assemble recipe) → the app polls `/jobs/{id}` and renders the recipe.

## Repository map

```
andaaz-se/
├── README.md                  ← you are here
├── LICENSE                    ← MIT, three contributors
├── CONTRIBUTING.md            ← branch, commit and PR rules
├── .env.example               ← every environment variable, documented
├── Makefile                   ← one-word commands for common tasks
│
├── docs/                      ← project documentation
│   ├── 01-idea-and-problem.md
│   ├── 02-architecture.md
│   ├── 03-uml-diagrams.md
│   ├── 04-data-contracts.md
│   ├── 05-ai-pipeline.md
│   ├── 06-demo-video-script.md
│   ├── 07-team-plan.md
│   ├── 08-setup-and-deployment.md
│   └── diagrams/architecture.svg
│
├── frontend/                  ← design system + screen specs (Figma-ready, no code)
│   ├── README.md
│   ├── design-system.md
│   ├── screens.md
│   ├── components.md
│   ├── figma-brief.md
│   └── tokens/design-tokens.json
│
├── backend/                   ← AWS SAM app, Step Functions pipeline, Lambda stages
│   ├── README.md
│   ├── template.yaml
│   ├── samconfig.toml
│   ├── statemachine/pipeline.asl.json
│   ├── src/api/...            ← API Lambdas
│   ├── src/stages/...         ← pipeline stage Lambdas
│   ├── src/shared/...         ← models, prompts, DynamoDB helpers
│   └── tests/
│
└── integration/               ← the contract between frontend and backend
    ├── README.md
    ├── openapi.yaml
    ├── postman_collection.json
    └── samples/               ← golden sample responses for offline frontend work
```

> **Why `integration/` is its own folder.** The frontend and backend are built by different people in parallel. This folder is the frozen contract: OpenAPI spec, Postman collection, and real sample JSON. The frontend develops against the samples, so nobody is blocked waiting for AWS.

## Quickstart

### 0. Prerequisites

| Tool | Version | Why |
|---|---|---|
| Node.js | 20+ | Frontend |
| Python | 3.12 | Lambdas and scripts |
| AWS SAM CLI | 1.100+ | Build and deploy the backend |
| AWS CLI v2 | latest | Credentials, S3, logs |
| ffmpeg | any recent | Local frame extraction testing |

You also need an AWS account with **AWS Builder Center student verification completed**, and Bedrock model access enabled in your region for the text and vision model you pick.

### 1. Clone and configure

```bash
git clone https://github.com/Chirag240105/andaaz-se.git
cd andaaz-se
cp .env.example .env        # then fill in the values you were given
```

### 2. Deploy the backend

```bash
cd backend
sam build
sam deploy --guided        # first time only; it writes samconfig.toml
```

`sam deploy` prints the outputs you need: `ApiBaseUrl`, `RawBucketName`, `ArtifactsBucketName`, `JobsTableName`, `PipelineStateMachineArn`. Copy them into `.env`.

### 3. Run the frontend

```bash
cd frontend
npm install
npm run dev
```

Set `VITE_SAMPLE_MODE=true` in `.env` to develop against `integration/samples/` with no AWS at all.

### 4. Test the pipeline without a phone

```bash
cd backend
python scripts/seed_job.py --video ../integration/samples/gajar-halwa.mp4
```

This creates a job and lets Step Functions run on real input. Watch it in the Step Functions console.

## Environment variables and secrets

Every variable is documented in [`.env.example`](.env.example). The important ones:

### Frontend (build-time, public — never put a secret here)

| Variable | Example | Meaning |
|---|---|---|
| `VITE_API_BASE_URL` | `https://abc123.execute-api.ap-south-1.amazonaws.com/prod` | API Gateway base URL |
| `VITE_SAMPLE_MODE` | `false` | `true` = read from `integration/samples/` |
| `VITE_POLL_INTERVAL_MS` | `2500` | How often the processing screen polls job status |
| `VITE_MAX_UPLOAD_MB` | `150` | Client-side size guard before upload |

> Anything starting with `VITE_` is **compiled into the browser bundle and is public**. Never put an AWS key, token or password in a `VITE_` variable.

### Backend (Lambda environment — injected by SAM)

| Variable | Example | Meaning |
|---|---|---|
| `AWS_REGION` | `ap-south-1` | Deployment region |
| `JOBS_TABLE` | `andaaz-jobs` | DynamoDB table for jobs and steps |
| `RAW_BUCKET` | `andaaz-raw-<account>-<region>` | Uploaded videos |
| `ARTIFACTS_BUCKET` | `andaaz-artifacts-<account>-<region>` | Frames, audio, transcripts |
| `PIPELINE_STATE_MACHINE_ARN` | `arn:aws:states:...` | Started by `create_job` |
| `BEDROCK_TEXT_MODEL_ID` | *(your enabled model id)* | Groups transcript into steps |
| `BEDROCK_VISION_MODEL_ID` | *(your enabled model id)* | Reads frames around vague phrases |
| `TRANSCRIBE_LANGUAGE_CODE` | `hi-IN` | Transcribe language |
| `MAX_UPLOAD_MB` | `150` | Server-side guard |
| `ALLOWED_ORIGINS` | `http://localhost:5173` | CORS allowlist |
| `LOG_LEVEL` | `INFO` | Lambda log verbosity |

### Secrets

**There are no API keys in this project.** That is deliberate:

- AWS access comes from **IAM roles** attached to the Lambdas by SAM. No keys in code, no keys in `.env`.
- On a developer machine, use `aws configure sso` or `AWS_PROFILE`. Never commit `~/.aws/credentials`.
- If you ever add a third-party key, put it in **AWS SSM Parameter Store (SecureString)** or **Secrets Manager** and read it at runtime. Do not add it to `.env` or to the repo.
- `.env` is git-ignored. If a secret is ever committed, rotate it immediately — rewriting history is not enough.

Full setup, IAM, troubleshooting and teardown: [`docs/08-setup-and-deployment.md`](docs/08-setup-and-deployment.md)

## Documentation index

| Doc | Read it when |
|---|---|
| [01 · Idea and problem](docs/01-idea-and-problem.md) | You need the pitch, the persona, or the judge narrative |
| [02 · Architecture](docs/02-architecture.md) | You are deploying, debugging, or explaining the system |
| [03 · UML diagrams](docs/03-uml-diagrams.md) | You need sequence, class, state, ER or component views |
| [04 · Data contracts](docs/04-data-contracts.md) | You are writing a Lambda or a screen that reads job data |
| [05 · AI pipeline](docs/05-ai-pipeline.md) | You are touching prompts, models, or the estimate logic |
| [06 · Demo video script](docs/06-demo-video-script.md) | You are shooting or editing the three-minute video |
| [07 · Team plan](docs/07-team-plan.md) | You want to know who owns what and what is cut first |
| [08 · Setup and deployment](docs/08-setup-and-deployment.md) | You are setting up the project from zero |

Design work lives in [`frontend/`](frontend/README.md) — design system, the five screens, component specs, and the Figma brief.

## Team

| | Name | GitHub | Owns |
|---|---|---|---|
| 🟠 | **Chirag Pandey** | [@Chirag240105](https://github.com/Chirag240105) | Backend and AWS infrastructure, Step Functions pipeline, data layer |
| 🟢 | **Arnav Gautam** | [@arnavgautam0209](https://github.com/arnavgautam0209) | Frontend implementation, AWS integration, API wiring |
| 🔵 | **Avani Sharma** | [@Avanisharma2005](https://github.com/Avanisharma2005) | Design system, screen design, AWS support, demo video |

Detailed ownership and the hour-by-hour plan: [`docs/07-team-plan.md`](docs/07-team-plan.md)

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md). Short version: branch off `main`, keep PRs small, one reviewer, never commit `.env`.

## License

MIT © 2026 Chirag Pandey, Arnav Gautam, Avani Sharma. See [`LICENSE`](LICENSE).
