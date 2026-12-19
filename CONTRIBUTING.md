# Contributing to Andaaz Se

Three people, one and a half days. The rules are short so they actually get followed.

## Branches

```
main                 protected, always deployable
feat/<area>-<what>   e.g. feat/api-presign-upload
fix/<area>-<what>    e.g. fix/ui-chip-overflow
docs/<what>          e.g. docs/video-script
```

Area is one of: `api`, `pipeline`, `ui`, `design`, `docs`, `infra`.

## Commits

Conventional commits, one idea per commit:

```
feat(pipeline): add frame sampler lambda
fix(api): return 404 for unknown job id
docs(design): add cook-along screen spec
chore(infra): bump sam cli in makefile
```

## Pull requests

1. Keep a PR under ~400 changed lines. Big PRs get ignored at 2 a.m.
2. Fill the PR template: **what changed, how you tested it, screenshots for UI**.
3. One reviewer, and it must not be you. Request review from the person who owns the adjacent area.
4. Never merge with a failing `make test`.
5. Never commit `.env`, credentials, or a video file over 5 MB. `.gitignore` covers these; check `git status` before you push.

## Ownership map

| Area | Reviewer |
|---|---|
| `backend/` | Chirag |
| `frontend/` | Arnav |
| `frontend/design-system.md`, `frontend/screens.md`, video assets | Avani |
| `docs/`, `README.md` | whoever wrote it, plus one other |

## Local checks before pushing

```bash
make lint     # python compile + yaml/json validation
make test     # unit tests
```

## If you are blocked

Do not sit on a blocker. Post it in the group with: what you tried, the exact error, and what you need. If the blocker is the pipeline, switch the frontend to `VITE_SAMPLE_MODE=true` and keep building. Nothing waits on AWS.
