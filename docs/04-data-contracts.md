# 04 · Data contracts

The frontend and backend are built in parallel, so the contract is frozen first. If you need to change a shape, change it here and in `integration/openapi.yaml` in the same PR.

## 1. API endpoints

Base URL: `https://<api-id>.execute-api.<region>.amazonaws.com/prod`

| Method | Path | Purpose | Auth |
|---|---|---|---|
| `GET` | `/health` | Liveness, returns `{ok: true, version}` | none |
| `POST` | `/upload-url` | Get a presigned S3 PUT URL | none (demo) |
| `POST` | `/jobs` | Create a job and start the pipeline | none (demo) |
| `GET` | `/jobs/{jobId}` | Job status, and the recipe once complete | none (demo) |
| `PATCH` | `/jobs/{jobId}/steps/{n}` | Correct a step, or mark it verified | none (demo) |
| `GET` | `/jobs/{jobId}/export` | Recipe as plain text / markdown | none (demo) |

> Demo has no auth on purpose. For production, add a Cognito authorizer — it is listed in the cut list, not the build list.

### POST /upload-url

Request:

```json
{ "filename": "halwa.mp4", "contentType": "video/mp4", "sizeBytes": 41234567 }
```

Response `200`:

```json
{
  "uploadUrl": "https://andaaz-raw....amazonaws.com/jobs/j_8f2/...&X-Amz-Signature=...",
  "s3Key": "jobs/j_8f2c1d/source.mp4",
  "expiresIn": 900
}
```

Errors: `400` unsupported content type, `413` above `MAX_UPLOAD_MB`.

### POST /jobs

Request:

```json
{ "s3Key": "jobs/j_8f2c1d/source.mp4", "dishName": "Gajar ka halwa" }
```

Response `201`:

```json
{ "jobId": "j_8f2c1d", "status": "QUEUED", "statusUrl": "/jobs/j_8f2c1d" }
```

### GET /jobs/{jobId}

While running:

```json
{
  "jobId": "j_8f2c1d",
  "dishName": "Gajar ka halwa",
  "status": "RUNNING",
  "stage": "WATCHING",
  "progress": 0.6,
  "elapsedSeconds": 74
}
```

When complete:

```json
{
  "jobId": "j_8f2c1d",
  "dishName": "Gajar ka halwa",
  "status": "COMPLETE",
  "stage": "DONE",
  "progress": 1.0,
  "videoUrl": "https://.../source.mp4",
  "summary": {
    "steps": 8,
    "andaazPhrases": 5,
    "unverified": 5,
    "language": "hi-IN"
  },
  "recipe": {
    "title": "Gajar ka halwa",
    "serves": "4",
    "totalMinutes": 45,
    "steps": [ /* RecipeStep[] */ ]
  }
}
```

When failed:

```json
{
  "jobId": "j_8f2c1d",
  "status": "FAILED",
  "failedAt": "TRANSCRIBE",
  "message": "Could not read the audio. Try a quieter room or a longer video.",
  "retryable": true
}
```

**Stage names the frontend maps to the processing animation:**

| `stage` | UI label | Icon |
|---|---|---|
| `QUEUED` | "Getting ready" | queue |
| `LISTENING` | "Sun rahe hain…" (listening) | waveform |
| `WATCHING` | "Dekh rahe hain…" (watching) | frames |
| `UNDERSTANDING` | "Samajh rahe hain…" (understanding) | spark |
| `WRITING` | "Lik rahe hain…" (writing) | pen |
| `DONE` | "Ready" | check |

## 2. The RecipeStep object

This is the single most important shape in the project. It appears in the API, in DynamoDB, and in the frontend types.

```jsonc
{
  "step": 4,                          // 1-based order
  "said": "doodh thoda sa daalna, jab gajar ka rang gehra ho jaye",
  "saidRoman": "doodh thoda sa daalna, jab gajar ka rang gehra ho jaye",
  "estimate": "2 to 3 tbsp milk",     // always a RANGE, never a single number
  "confidence": "medium",             // high | medium | low
  "cue": "carrots deep orange and glossy",
  "start": 142.0,                     // seconds, for video sync
  "end": 146.5,
  "frameKey": "jobs/j_8f2c1d/frames/f_0142.jpg",
  "frameUrl": "https://.../f_0142.jpg",   // presigned, added by get_job
  "andaazPhrase": "thoda sa",
  "verified": false,
  "approvedBy": null
}
```

Rules:

- `estimate` must contain a range word (`to`, `-`, `approx`). If the model returns `2 tbsp`, the assembler rewrites it to `1.5 to 2.5 tbsp` and downgrades confidence.
- `confidence` is `low` when no frame was found within ±4 s, or when the model's own reasoning was hedged.
- `verified` starts `false` for every step that carries an estimate.
- `frameUrl` is never stored; it is signed at read time with a 1-hour expiry.

## 3. Stage envelopes (internal, Step Functions)

Every stage takes and returns one envelope. Keeping this fixed is what lets three people work in parallel.

```jsonc
// Input to every stage
{
  "jobId": "j_8f2c1d",
  "s3Key": "jobs/j_8f2c1d/source.mp4",
  "dishName": "Gajar ka halwa",
  "language": "hi-IN",
  "attempt": 1
}
```

| Stage | Adds to the envelope |
|---|---|
| `extract_audio` | `audioKey`, `audioDurationSec` |
| `start_transcribe` | `transcriptionJobName` |
| `check_transcribe` | `transcriptKey`, `wordCount` (only when COMPLETED) |
| `sample_frames` | `frameKeys[]`, `frameTimestamps[]` |
| `agent_steps` | `steps[]`, `modelId`, `tokensUsed` |
| `assemble_recipe` | `recipeKey`, `summary` |

Each stage returns `{...input, ...its own additions}`. Never drop keys.

## 4. Transcript shape (Transcribe output, normalised)

```jsonc
{
  "language": "hi-IN",
  "durationSec": 242.6,
  "fullText": "आज हम गाजर का हलवा बनाएंगे ...",
  "words": [
    { "word": "आज", "start": 0.42, "end": 0.71 },
    { "word": "हम",  "start": 0.71, "end": 0.90 }
  ],
  "segments": [
    { "start": 0.42, "end": 6.10, "text": "आज हम गाजर का हलवा बनाएंगे" }
  ]
}
```

`segments` is produced by our own segmentation pass (pause > 700 ms), because Transcribe's default chunks are too long to map to a single cooking action.

## 5. Agent output shape (what the model must return)

Strict JSON, no prose around it:

```jsonc
{
  "steps": [
    {
      "step": 1,
      "said": "gajar ko chheel ke kaddukai mein daal do",
      "start": 12.4,
      "end": 18.9,
      "andaazPhrase": null,
      "estimate": null,
      "confidence": "high",
      "cue": "grated carrots filling half the kadai",
      "frameKey": "jobs/j_8f2c1d/frames/f_0012.jpg"
    }
  ]
}
```

Validation: `jsonschema` against `backend/src/shared/schemas.py`. A step that fails validation is dropped with a log line, never silently passed through.

## 6. DynamoDB item examples

Job meta:

```jsonc
{
  "PK": "JOB#j_8f2c1d", "SK": "META",
  "jobId": "j_8f2c1d", "dishName": "Gajar ka halwa",
  "status": "RUNNING", "stage": "WATCHING",
  "s3Key": "jobs/j_8f2c1d/source.mp4",
  "createdAt": 1766123456, "updatedAt": 1766123520,
  "ttl": 1768715456,
  "GSI1PK": "RECENT", "GSI1SK": "1766123456#j_8f2c1d"
}
```

Step item:

```jsonc
{
  "PK": "JOB#j_8f2c1d", "SK": "STEP#4",
  "step": 4, "said": "...", "estimate": "2 to 3 tbsp milk",
  "confidence": "medium", "cue": "carrots deep orange and glossy",
  "start": 142.0, "end": 146.5,
  "frameKey": "jobs/j_8f2c1d/frames/f_0142.jpg",
  "verified": false, "approvedBy": null,
  "GSI2PK": "UNVERIFIED", "GSI2SK": "j_8f2c1d#4"
}
```

## 7. Error codes

| HTTP | `error` | Meaning | UI behaviour |
|---|---|---|---|
| 400 | `BAD_REQUEST` | Missing field or bad content type | Inline message under the button |
| 404 | `JOB_NOT_FOUND` | Unknown job id | "This recipe link has expired" |
| 409 | `JOB_NOT_READY` | PATCH before COMPLETE | Ignore, keep polling |
| 413 | `TOO_LARGE` | Upload over limit | "That video is too big — trim it under 5 minutes" |
| 422 | `PIPELINE_FAILED` | Job failed | Show `failedAt` in plain words + Retry |
| 429 | `THROTTLED` | API Gateway throttle | Back off 2 s, retry once |
| 500 | `INTERNAL` | Unhandled | "Something went wrong on our side" |

## 8. Versioning

The response carries `"apiVersion": "1"`. Frontend checks it and warns if it is newer than expected. No breaking change inside a version.
