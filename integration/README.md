# integration/ — the contract between frontend and backend

This folder exists so that the frontend and the backend can be built at the same time by different people, with no waiting and no guessing.

**Rule:** if a shape changes anywhere, it changes here first, in the same PR. `docs/04-data-contracts.md` explains the reasoning; this folder is the machine-readable version.

| File | Use it for |
|---|---|
| `openapi.yaml` | The API definition. Import into Postman, Insomnia, or generate a typed client. |
| `postman_collection.json` | Click-through testing of the live API. |
| `samples/job_running.json` | What the processing screen polls into, mid-run. |
| `samples/job_complete.json` | The full recipe response — the shape the recipe screen renders. |
| `samples/job_failed.json` | The failure shape, with `failedAt`. |
| `samples/transcript_hi.json` | A real Transcribe-shaped transcript with word timings. |
| `samples/recipe_golden.json` | The hand-checked golden recipe. The demo's ground truth. |

## Sample mode

The frontend runs entirely on these files when `VITE_SAMPLE_MODE=true`. That means:

- design work never needs AWS,
- the demo video never depends on live model latency,
- a broken pipeline cannot block the UI work.

```ts
// frontend/src/api/sample.ts (behaviour, not the file itself)
if (import.meta.env.VITE_SAMPLE_MODE === 'true') {
  await sleep(1200);              // so the processing screen is demoable
  return SAMPLE_JOBS[stage];
}
```

## Using the Postman collection

1. Import `postman_collection.json`.
2. Set the collection variable `baseUrl` to your `ApiBaseUrl` output.
3. Run **1 · Health**, then **2 · Upload URL**, then **3 · Create job**.
4. The collection stores `jobId` automatically; **4 · Get job** polls it.

The video upload step is a real `PUT` to the presigned URL. Postman can do it: choose *Binary* body and pick an mp4.

## Using the OpenAPI file

```bash
# generate a typed client (optional)
npx openapi-typescript openapi.yaml -o ../frontend/src/api/schema.d.ts
```

If you generate types, **do not hand-edit** the output. Change `openapi.yaml` and regenerate.

## The five shapes that matter

1. `POST /upload-url` → `{ uploadUrl, s3Key, jobId, expiresIn }`
2. `POST /jobs` → `{ jobId, status, statusUrl }`
3. `GET /jobs/{jobId}` while running → `{ status, stage, progress, elapsedSeconds }`
4. `GET /jobs/{jobId}` when complete → `{ recipe: { steps: RecipeStep[] } }`
5. `GET /jobs/{jobId}` when failed → `{ status: "FAILED", failedAt, message, retryable }`

Everything else is decoration around these five.

## Changing the contract

1. Edit `openapi.yaml` and the relevant sample.
2. Update `docs/04-data-contracts.md`.
3. Post in the group before you push the backend change.
4. The frontend adapts in the same day, or it breaks at the worst moment.
