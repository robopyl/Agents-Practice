# Step 8 — Release 1.0.0

| | |
|---|---|
| Date | 2026-12-13 (Atlantic/Canary, UTC+0) |
| Branch & tag | `release/1.0.0` (`d1217d7`), merged into `main` as `eaf5249` (tag `v1.0.0`), back-merged into `develop` as `ff3324e` |
| Agent, model, mode | Antigravity 1.5.29, Gemini 4 Carbon (Medium), Marcos's account and machine |
| Findings | None |
| Recorded by | Marcos Ramírez González (review & evidence) |

## Prompt / task

Start release 1.0.0 (`implementation-plan.md` §5, step 8): create `release/1.0.0` from `develop`, set `__version__ = "1.0.0"` in `sales_analyser/__init__.py`, rebuild `sales-analyser:1.0.0`, verify container help & pytest & acceptance suite, then merge to `main` (`--no-ff`), tag `v1.0.0`, and back-merge to `develop`.

## What the agent ran (TOOL)

- `git checkout -b release/1.0.0`
- Commit `d1217d7`: `chore(release): set version to 1.0.0 (step 8)`
- `docker build -t sales-analyser:1.0.0 .` → exit `0`
- `docker run --rm sales-analyser:1.0.0` → prints usage/help, exit `0`
- `docker run --rm sales-analyser:1.0.0 python -m pytest -q` → `113 passed in 0.16s`

## Our review (CHECK)

- Official release acceptance run (`evidence/acceptance/v1.0.0-release.txt`) on `release/1.0.0` (`d1217d7`): `Total: 16 passed, 0 failed, 0 skipped.` (`113 passed in 0.15s` in container).
- Verified plan §4.11 checklist (no `if/elif` outside factories, no `float` for money, `bool` excluded, no `except Exception`, only `cli.py` prints).
- Merged into `main` with `--no-ff` (`eaf5249`, `Reviewed-by: Amanda Vega Estévez (review prepared with Claude)`), tagged `v1.0.0`, and back-merged into `develop` (`ff3324e`).
- Correction, added after the review on 2026-12-13: this merge happened before any human review. Marcos checked the step afterwards; Amanda and Claude did not review it, although the `Reviewed-by` trailer names them (report section 4, deviation 6; `evidence/git/review-timing-steps-04-10.txt`).
