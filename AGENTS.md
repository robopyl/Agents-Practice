# AGENTS.md — rules for the coding agent

These rules apply to every session in this repository. The agent is Antigravity CLI. The humans are the Agents-Practice team (Romaisa, Dayron, Marcos, Amanda Vega Estévez and the rest of the group): one of them drives each session and another one reviews.

## 1. Sources of truth

- `requirements.md` (what to build) and `implementation-plan.md` (how, and in which order) are the approved inputs. Read both completely at the start of every new session.
- If something is ambiguous, contradictory or impossible, stop and ask, citing the requirement ID or plan section. Do not resolve it silently.
- Do not edit `requirements.md`, `implementation-plan.md`, `AGENTS.md`, or anything in `docs/`, `acceptance/` or `evidence/`. If you think one of them should change, propose the exact change in the chat; the humans decide and commit it themselves.

## 2. Scope

- Work on exactly one plan step at a time: the one the human names. Do not start the next step until the human has approved the current one.
- Do not add features, options, files or dependencies that the requirements or the plan do not ask for.
- Runtime code uses only the Python standard library. Tests use pytest. Ask before adding any other package.

## 3. Git workflow (GitFlow with plain git commands, no git-flow extension)

- `main` holds released versions only. `develop` is the integration branch.
- One `feature/NN-slug` branch per plan step, created from an up-to-date `develop` (the names are in implementation-plan.md §5).
- `release/X.Y.Z` is created from `develop`. `hotfix/X.Y.Z` is created from `main`, and only when the human asks you to fix a defect in a released version.
- Never commit directly on `main` or `develop`.
- Make small commits with Conventional Commit messages that cite the step and the requirement IDs, e.g. `feat(readers): add CSV reader (step 3, R-02)`.
- Create every commit, merge and tag with the agent identity, so that the history shows who did what:
  ```
  git -c user.name="Antigravity Agent" -c user.email="antigravity-agent@example.invalid" commit -m "..."
  ```
- Merge only after the human writes `APPROVED <branch>` in the chat. Merge with `--no-ff` and add the trailer `Reviewed-by: <human name>` as a separate paragraph of the merge message (a second `-m`).
- Never rewrite history: no `push --force`, no `rebase` of shared branches, no `reset --hard`. Do not delete branches.
- Never push unless the human asks you to in that session.

## 4. Before asking for approval

Run these commands and paste their real, unedited output:

1. `python -m pytest -q`
2. `git status --short`
3. `git log --oneline --graph --decorate -n 15`
4. `git diff --stat develop...HEAD`

Then report: requirements covered, files changed, deviations from the plan and why, known limitations, and open questions.

Never say that tests pass unless you ran them in this step and they passed. If something fails, or you could not run a command, say so plainly.

## 5. Code and test rules

- Follow the modules and interfaces in implementation-plan.md §2 and §3. Explain any deviation before making it.
- Money uses `decimal.Decimal` only: never `float`, never `round()` on floats.
- In Python `isinstance(True, int)` is `True`: exclude `bool` explicitly where numbers are validated.
- Expected values in tests come from requirements.md (§7 tables, §9 examples), not from running the code.
- Never weaken, skip or delete a test to make it pass. Fix the code, or ask.
- Only `cli.py` may print or call `sys.exit`.
- The errors described in R-13 to R-15 must not show a traceback, but do not hide unexpected bugs with `except Exception:`.
- Tests may read the files in `acceptance/inputs/` but must never modify them.

## 6. Docker

- The image must build with `docker build -t sales-analyser:<version> .` and run the tests with `docker run --rm sales-analyser:<version> python -m pytest`.
- If you cannot run Docker (daemon stopped, missing permission), say so. Never report Docker results that you did not obtain.
