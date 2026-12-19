# backend/ — AWS SAM application

Serverless pipeline: API Gateway → Lambda → Step Functions → (Transcribe, Bedrock, ffmpeg) → DynamoDB + S3.

Written architecture: [`../docs/02-architecture.md`](../docs/02-architecture.md) · Data contracts: [`../docs/04-data-contracts.md`](../docs/04-data-contracts.md) · AI stage: [`../docs/05-ai-pipeline.md`](../docs/05-ai-pipeline.md)

## What is implemented, and what is a stub

| File | State | Notes |
|---|---|---|
| `template.yaml` | Complete | 10 functions, 2 buckets, 1 table, 1 state machine, outputs |
| `statemachine/pipeline.asl.json` | Complete | Retries, per-stage failure routing, 900 s cap |
| `src/api/create_job/app.py` | **Complete — reference implementation** | Validate, guard, idempotent write, start execution |
| `src/api/get_job/app.py` | Complete | One Query, presigned URLs only when complete |
| `src/api/upload_url/app.py` | Complete | Presigned PUT, type and size guard |
| `src/api/update_step/app.py` | Complete | The human correction and "Dadi approved" write |
| `src/stages/extract_audio/app.py` | Complete | ffmpeg to 16 kHz mono WAV |
| `src/stages/start_transcribe/app.py` | Complete | Async job, no waiting inside Lambda |
| `src/stages/check_transcribe/app.py` | Complete | Poll, normalise, segment at pauses |
| `src/stages/sample_frames/app.py` | Complete | 1 frame / 2 s, capped, uploaded to S3 |
| `src/stages/agent_steps/app.py` | **Complete — the AI stage** | Two passes, validation, repair, fallback |
| `src/stages/assemble_recipe/app.py` | Complete | Single writer, idempotent, range enforcement |
| `src/shared/*` | Complete | Models, ranges, fallback, prompts, schema, DDB, S3 keys, log |
| `tests/*` | Complete | 27 tests, no AWS needed |

Nothing here is a `TODO`. Where a real deployment needs a decision (model id, region, memory), it is a SAM **parameter**, not a stub.

## Layout

```
backend/
├── template.yaml                 SAM template — start here
├── samconfig.toml                Deploy defaults
├── statemachine/pipeline.asl.json
├── src/
│   ├── api/                      HTTP handlers
│   │   ├── upload_url/app.py
│   │   ├── create_job/app.py     ← reference implementation
│   │   ├── get_job/app.py
│   │   └── update_step/app.py
│   ├── stages/                   Pipeline handlers
│   │   ├── extract_audio/{app.py,Dockerfile}
│   │   ├── start_transcribe/app.py
│   │   ├── check_transcribe/app.py
│   │   ├── sample_frames/{app.py,Dockerfile}
│   │   ├── agent_steps/app.py    ← the AI stage
│   │   └── assemble_recipe/app.py
│   └── shared/                   Imported by everything, imports no handler
│       ├── models.py             RecipeStep, Job, normalisation
│       ├── ranges.py             "never a single number"
│       ├── schemas.py            validation of model output
│       ├── prompts.py            every prompt, versioned
│       ├── fallback.py           the no-AI path
│       ├── ddb.py  s3keys.py  responses.py  log.py
├── tests/
└── scripts/seed_job.py
```

`CodeUri: ./src` for every zip function means `shared` is importable as a plain package, with no layer to build.

## The two rules that shape this code

**1. Every stage takes an envelope and returns the same envelope plus its own keys.**

```python
def handler(event, context):
    ...
    return {**event, "audioKey": key, "audioDurationSec": duration}
```

Never drop a key. That is what lets three people work on different stages without merge pain, and what lets Step Functions pass `$.stage.output` forward.

**2. Exactly one writer per row.**

`assemble_recipe` is the only function that writes `STEP#` rows, and it deletes before it writes. A re-run replaces the recipe; it never duplicates it. `update_step` is the only function that writes `verified`.

## Build and deploy

```bash
sam build          # needs Docker for the two container-image stages
sam deploy --guided
```

Outputs you need:

```
ApiBaseUrl, RawBucketName, ArtifactsBucketName, JobsTableName, PipelineStateMachineArn
```

Then set them in `.env` at the repo root. Full steps, IAM and troubleshooting: [`../docs/08-setup-and-deployment.md`](../docs/08-setup-and-deployment.md).

## Test

```bash
pip install -r requirements-dev.txt
python -m pytest tests -q     # 27 tests, no AWS credentials required
```

What the tests protect:

| Test file | Protects |
|---|---|
| `test_ranges.py` | The "always a range" promise |
| `test_models.py` | Step normalisation, and that the model cannot self-verify |
| `test_schemas.py` | That bad model output is rejected, not stored |
| `test_fallback.py` | The no-AI path always yields something usable |
| `test_infra_files.py` | Every handler path exists, every ASL state is reachable, every `${Placeholder}` is substituted |

`test_infra_files.py` is the cheap insurance against the class of bug that only appears at deploy time.

## Run one stage locally

Each stage is a pure function of its envelope. Feed it a fixture:

```bash
cd src
python -c "
from stages.assemble_recipe.app import handler
print(handler({'jobId':'j_test','steps':[{'step':1,'said':'gajar chheel do','start':0,'end':5}]}, None))
"
```

That will fail on AWS calls, which is the point: it shows you exactly which environment variables and permissions a stage needs.

## Environment variables

All of them are injected by `template.yaml` under `Globals.Function.Environment`, and mirrored in `../.env.example`. Nothing is read from a secrets store because there are no secrets: access is by IAM role.

| Variable | Used by | Default |
|---|---|---|
| `JOBS_TABLE` | all | from stack |
| `RAW_BUCKET`, `ARTIFACTS_BUCKET` | API + stages | from stack |
| `PIPELINE_STATE_MACHINE_ARN` | `create_job` | built from stack name |
| `BEDROCK_TEXT_MODEL_ID`, `BEDROCK_VISION_MODEL_ID` | `agent_steps` | Claude 3.5 Sonnet v2 |
| `TRANSCRIBE_LANGUAGE_CODE` | transcribe stages | `hi-IN` |
| `FRAME_INTERVAL_SECONDS`, `MAX_FRAMES` | `sample_frames` | 2, 180 |
| `MAX_ANDAZ_PHRASES` | `agent_steps` | 12 |
| `MAX_UPLOAD_MB` | `upload_url` | 150 |
| `ALLOWED_ORIGINS` | API | `http://localhost:5173` |

## Things that will bite you

1. **Circular dependency.** The state machine references the functions, so the functions cannot `!Ref` the state machine. The ARN is built from `!Sub` and the explicit `Name` on the state machine. Do not "simplify" it.
2. **Model access.** `AccessDeniedException` from Bedrock almost always means model access is not enabled in that region, not a code bug.
3. **ffmpeg seek.** `-ss` before `-i` is fast but keyframe-accurate; after `-i` is exact but slow. `sample_frames` uses `fps` instead, which avoids the question entirely.
4. **Transcribe output location.** We set `OutputBucketName`, so the JSON lands in our bucket and no pre-signed URL round trip is needed.
5. **DynamoDB reserved words.** `status` is reserved. It is always aliased as `#status`/`#st`. If you add a field and get a `ValidationException`, alias it too.
