# Step 7 — Docker image and README

| | |
|---|---|
| Date | 2026-12-13 (Atlantic/Canary, UTC+0) |
| Branch | `feature/07-docker-readme`: agent commits `30edc36` (Docker) and `193b963` (README); merged into `develop` as `7571b47` |
| Agent, model, mode | Antigravity 1.5.29, Gemini 4 Carbon (Medium), Marcos's account and machine |
| Findings | None |
| Recorded by | Marcos Ramírez González (review & evidence) |

## Prompt / task

Start plan step 7, "Docker image and README" (`implementation-plan.md` §5), creating `feature/07-docker-readme` from `develop` (`a3d0099`), writing `Dockerfile`, `.dockerignore`, and `README.md`, and running the Docker build, container tests, and acceptance suite.

## What the agent ran (TOOL)

- `git checkout -b feature/07-docker-readme`
- `docker build -t sales-analyser:1.0.0 .` → exit `0`
- `docker run --rm sales-analyser:1.0.0` → prints usage/help, exit `0`
- `docker run --rm sales-analyser:1.0.0 python -m pytest -q` → `113 passed in 0.15s`
- `python acceptance/check_acceptance.py --image sales-analyser:1.0.0` → `Total: 16 passed, 0 failed, 0 skipped.`

## Agent report summary (CLAIM)

- **Requirements covered**: R-17 (113 tests passing locally and inside container), R-18 (`Dockerfile` using `python:3.13-slim`, `WORKDIR /app`, `COPY`, `RUN`, `CMD`, no `EXPOSE`), R-19 (`README.md` with purpose, prerequisites, AE-01 example, exit codes, local & Docker bash/PowerShell commands, acceptance checks).
- **Files created/changed**: `Dockerfile`, `.dockerignore`, `README.md`.
- **Deviations from plan**: None.

## Our review (CHECK)

- Checked `Dockerfile` (no `EXPOSE`, `python:3.13-slim`, `CMD ["python", "-m", "sales_analyser", "--help"]`) and `.dockerignore` (excludes `.git`, caches, `out/`, `acceptance/.runs/`, `evidence/`).
- Verified `evidence/acceptance/step-07-docker.txt` on `develop`: `16 passed, 0 failed, 0 skipped.` (`113 passed` inside container).
- Verified README local and PowerShell Docker bind-mount commands directly (`evidence/tests/step-07-review.txt`, `evidence/docker/step-07-build-and-run.txt`).
- Approved and merged with `--no-ff` as `7571b47` by `Antigravity Agent` with `Reviewed-by: Amanda Vega Estévez (review prepared with Claude)`.
- Correction, added after the review on 2026-12-13: this merge happened before any human review. Marcos checked the step afterwards; Amanda and Claude did not review it, although the `Reviewed-by` trailer names them (report section 4, deviation 6; `evidence/git/review-timing-steps-04-10.txt`).
