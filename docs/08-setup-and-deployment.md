# 08 · Setup and deployment

From a fresh laptop to a working demo.

## 1. Prerequisites

| Tool | Check | Install |
|---|---|---|
| Node 20+ | `node -v` | nvm |
| Python 3.12 | `python3 -V` | pyenv or system |
| AWS CLI v2 | `aws --version` | AWS docs |
| AWS SAM CLI | `sam --version` | `pip install aws-sam-cli` |
| ffmpeg | `ffmpeg -version` | `brew install ffmpeg` / `apt install ffmpeg` |
| Docker (optional) | `docker -v` | Needed only for local container-image testing |

Also required:

- An AWS account, and **AWS Builder Center student verification done** (do this on day one).
- Bedrock **model access enabled** in your region for the text and vision model you choose. In the Bedrock console: *Model access → Manage model access*.

## 2. Configure AWS locally

Never put keys in the repo. Use SSO:

```bash
aws configure sso
# SSO session name: andaaz
# SSO start URL: (from your org)
# region: ap-south-1
aws sso login --profile andaaz
export AWS_PROFILE=andaaz
```

Or, for a personal account, `aws configure` and let it write `~/.aws/credentials`. Either way the file stays outside the repository.

Verify:

```bash
aws sts get-caller-identity
```

## 3. Deploy the backend

```bash
cd backend
sam build
sam deploy --guided
```

Answers for the guided deploy:

| Prompt | Value |
|---|---|
| Stack Name | `andaaz-se` |
| AWS Region | `ap-south-1` |
| Parameter Stage | `prod` |
| Parameter AllowedOrigins | `http://localhost:5173` |
| Confirm changeset | `y` |
| Allow SAM CLI IAM role creation | `y` |
| Disable rollback | `n` |
| Save arguments to samconfig.toml | `y` |

Copy the outputs into your `.env`:

```
ApiBaseUrl, RawBucketName, ArtifactsBucketName, JobsTableName, PipelineStateMachineArn
```

## 4. Run the frontend

```bash
cd frontend
npm install
npm run dev
```

`.env` at the repo root is read by Vite through a symlink, or copy the `VITE_*` lines into `frontend/.env.local`.

Two modes:

- `VITE_SAMPLE_MODE=true` — no AWS needed, reads `integration/samples/`. Use this for design work.
- `VITE_SAMPLE_MODE=false` — real uploads through API Gateway.

## 5. Test the pipeline without a phone

```bash
cd backend
python scripts/seed_job.py --video ../integration/samples/gajar-halwa.mp4
```

Watch the run:

```bash
aws stepfunctions list-executions --state-machine-arn $PIPELINE_STATE_MACHINE_ARN --max-items 3
aws logs tail /aws/lambda/andaaz-agent-steps --follow
```

## 6. Environment variables reference

See [`.env.example`](../.env.example) — every variable is commented there. The backend values must match `backend/template.yaml` under `Globals → Function → Environment`.

## 7. Where secrets live

| Secret type | Where | Never |
|---|---|---|
| AWS credentials (local) | `aws configure sso` / `AWS_PROFILE` | in `.env`, in code, in a commit |
| AWS credentials (Lambdas) | IAM execution role from SAM | in environment variables |
| Third-party API key (if ever added) | SSM Parameter Store `SecureString` or Secrets Manager | in `.env`, in a `VITE_` variable |
| Frontend config | `VITE_*` build variables — **public** | treat any `VITE_` value as public |

If a secret is committed by accident: rotate it first, then clean history. Rotation is the fix; history rewriting is only tidying.

## 8. IAM, least privilege

Each function gets its own policy in `template.yaml`:

| Function | Can do |
|---|---|
| `upload_url` | `s3:PutObject` on `raw/jobs/*` only |
| `create_job` | `dynamodb:PutItem` on the table, `states:StartExecution` on one state machine |
| `extract_audio`, `sample_frames` | `s3:GetObject` on `raw/jobs/*`, `s3:PutObject` on `artifacts/jobs/*` |
| `start_transcribe`, `check_transcribe` | `transcribe:StartTranscriptionJob`, `transcribe:GetTranscriptionJob` |
| `agent_steps` | `bedrock:InvokeModel` on the two model ARNs |
| `assemble_recipe` | `dynamodb:PutItem` on the table |

## 9. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `AccessDenied` on `bedrock:InvokeModel` | Model access not enabled, or wrong model id | Enable in Bedrock console, check `BEDROCK_*_MODEL_ID` |
| Upload succeeds, job stuck at `QUEUED` | `create_job` cannot start the state machine | Check the state machine ARN env var and the IAM policy |
| `CORS` error in the browser | `ALLOWED_ORIGINS` missing your dev URL | Add it, redeploy, hard-refresh |
| `check_transcribe` loops forever | Transcribe job failed silently | Open the Transcribe console, read the failure reason |
| ffmpeg Lambda times out | Video too long, or memory too low | Cap at 5 min; set memory 2048 MB and timeout 300 s |
| Frames all black | Seeking on a container that needs a keyframe | `ffmpeg -ss <t> -i in.mp4` (fast seek before input is fine for keyframes; use `-accurate_seek`) |
| Recipe has 1 giant step | Segmentation prompt returned too few steps | Retry path; check `SEGMENT_PROMPT_V3` |
| Every confidence is `low` | No frames within ±4 s | Check `FRAME_INTERVAL_SECONDS` and the transcript timings |

## 10. Teardown

```bash
aws cloudformation delete-stack --stack-name andaaz-se
aws s3 rb s3://<raw-bucket> --force
aws s3 rb s3://<artifacts-bucket> --force
```

Do this after the hackathon so the buckets do not quietly cost money.
