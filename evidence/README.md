# Evidence

Selected evidence for the report and the presentation. Save outputs here while you work; do not paste whole transcripts.

Label every item with its type, because the report must keep them apart:

- **CLAIM** — what the agent said (quote it), e.g. "All tests pass".
- **TOOL** — the unedited output of a command: tests, git, Docker.
- **CHECK** — our own acceptance check or code inspection.

## Folders

| Folder | What goes in it |
|---|---|
| `00-setup/` | `agy --version`, the model shown by `/model`, operating system, `docker --version`, `git show --stat spec-1.0` |
| `prompts/` | the prompts we actually sent and the relevant part of each answer, one file per step, e.g. `step-03-readers.md` |
| `tests/` | pytest outputs, local and in Docker |
| `acceptance/` | reports of `acceptance/check_acceptance.py` (`--report`) |
| `git/` | `git log --graph` outputs and the diffs we reviewed before each merge |
| `docker/` | build and run outputs |
| `findings/` | one file per finding, copied from `findings/TEMPLATE.md` |

Useful commands (run from the repository root; create the folder first):

```
git log --oneline --graph --decorate --all > evidence/git/after-step-03.txt
git log --format="%h %an %s" > evidence/git/authors-after-step-03.txt
git diff develop...feature/03-readers > evidence/git/review-step-03.diff
python -m pytest -q > evidence/tests/step-03-local.txt 2>&1
```

## Index

| ID | Date | Type | File | Requirement or finding | Note |
|---|---|---|---|---|---|
| E-00 | 2026-12-12 | TOOL | `00-setup/environment.md` | — | Agent, model, mode, Python, Docker and sandbox limits |
| E-01 | 2026-12-12 | CHECK | `acceptance/spec-1.0-baseline.txt` | AE-01 to AE-16 | 15 failed, 1 skipped before any code: our checks can fail |
| E-02 | 2026-12-12 | CLAIM, TOOL, CHECK | `prompts/step-00-ambiguities.md` | requirements §11 | Step 0: ten ambiguities, including a real typo in AE-06; revision 1.0.1 |
| E-03 | 2026-12-12 | CLAIM, TOOL, CHECK | `prompts/step-01-skeleton.md` | R-11, R-15, R-17 | Step 1 approved; the sandbox blocked writes to `.git` and the agent left it with automatic approval |
| E-04 | 2026-12-12 | TOOL | `git/review-step-01.diff` | step 1 | Diff reviewed before the merge |
| E-05 | 2026-12-12 | CHECK | `tests/step-01-review.txt` | R-11, R-15 | Independent run: 11 passed; exit codes 0 and 2 |
| E-06 | 2026-12-12 | TOOL | `git/after-step-01.txt` | GitFlow | History after the step 1 merge, including the back-merge of `main` |
| E-07 | 2026-12-13 | CLAIM, TOOL, CHECK | `prompts/step-02-validation.md` | R-04 to R-06 | Step 2: review, feedback prompt, fix cycle, approval |
| E-08 | 2026-12-13 | CHECK | `findings/F-01-large-numbers.md` | R-04, R-07, R-16 | Very large numbers crashed validation; fixed after requirements 1.0.2 |
| E-09 | 2026-12-13 | CHECK | `tests/step-02-review.txt` | R-04 | Before and after: exceptions on e3fa5cc, invalid records on 314473c |
| E-10 | 2026-12-13 | TOOL | `git/review-step-02.diff` | step 2 | Diff reviewed before the merge |
| E-11 | 2026-12-13 | TOOL | `git/after-step-02.txt` | GitFlow | History after the step 2 merge |
| E-12 | 2026-12-13 | CLAIM, TOOL, CHECK | `prompts/step-03-readers.md` | R-01 to R-03, R-13 | Step 3: review, feedback prompt, fix cycle; merged by a human because the agent had no quota left |
| E-13 | 2026-12-13 | CHECK | `findings/F-02-deep-json.md` | R-13 d, R-16 | Deeply nested JSON let a `RecursionError` escape; fixed by the agent after feedback |
| E-14 | 2026-12-13 | TOOL | `findings/F-03-agent-quota.md`, `findings/F-03-agy-quota-reached.png`, `findings/F-03-agy-usage.png` | process, GitFlow | The agent's weekly quota ran out (HTTP 429); `agy usage` shows 0% until 2026-12-19 22:01 GMT and no other model group |
| E-15 | 2026-12-13 | CHECK | `tests/step-03-review.txt` | R-01 to R-03, R-13 | Independent runs: acceptance inputs, malformed files, before and after the fix for F-02 |
| E-16 | 2026-12-13 | TOOL | `git/review-step-03.diff` | step 3 | Diff reviewed before the merge |
| E-17 | 2026-12-13 | TOOL | `git/after-step-03.txt` | GitFlow | History after the step 3 merge (`33c12d1`, by a human) |
| E-18 | 2026-12-13 | TOOL | `00-setup/environment-step04-marcos.md` | F-03 | New machine & account setup (Marcos, Python 3.13.14, agy 1.5.29, Gemini 4 Carbon (Medium), 75 passed baseline) |
| E-19 | 2026-12-13 | CLAIM, TOOL, CHECK | `prompts/step-04-analyser.md` | R-06 to R-08, R-13, R-14 | Step 4 approved and merged (`5c27424`) |
| E-20 | 2026-12-13 | CHECK | `tests/step-04-review.txt` | R-06 to R-08, R-13 | Independent run: 85 passed, Decision 5 folder/missing check, AE-01/03/04 totals |
| E-21 | 2026-12-13 | TOOL | `git/review-step-04.diff` | step 4 | Diff reviewed before the merge |
| E-22 | 2026-12-13 | TOOL | `git/after-step-04.txt` | GitFlow | History after the step 4 merge (`5c27424`) |
| E-23 | 2026-12-13 | CLAIM, TOOL, CHECK | `prompts/step-05-exporters.md` | R-09 to R-11, R-13 | Step 5 approved and merged (`2b6f8d3`) |
| E-24 | 2026-12-13 | CHECK | `tests/step-05-review.txt` | R-09 to R-11 | Independent run: 93 passed; AE-01 & AE-06 outputs verified |
| E-25 | 2026-12-13 | TOOL | `git/review-step-05.diff` | step 5 | Diff reviewed before the merge |
| E-26 | 2026-12-13 | TOOL | `git/after-step-05.txt` | GitFlow | History after the step 5 merge (`2b6f8d3`) |
| E-27 | 2026-12-13 | CLAIM, TOOL, CHECK | `prompts/step-06-cli.md` | R-05, R-12 to R-17 | Step 6 approved and merged (`5c3be07`) |
| E-28 | 2026-12-13 | CHECK | `tests/step-06-review.txt` | AE-01 to AE-15 | Independent run: 113 passed; local acceptance 15 passed, 1 skipped |
| E-29 | 2026-12-13 | TOOL | `git/review-step-06.diff` | step 6 | Diff reviewed before the merge |
| E-30 | 2026-12-13 | TOOL | `git/after-step-06.txt` | GitFlow | History after the step 6 merge (`5c3be07`) |
| E-31 | 2026-12-13 | CLAIM, TOOL, CHECK | `prompts/step-07-docker-readme.md` | R-17 to R-19 | Step 7 approved and merged (`7571b47`) |
| E-32 | 2026-12-13 | CHECK | `acceptance/step-07-docker.txt` | AE-01 to AE-16 | Docker acceptance suite: 16 passed, 0 failed, 0 skipped |
| E-33 | 2026-12-13 | TOOL | `docker/step-07-build-and-run.txt` | R-18, R-19 | `docker build`, default `--help`, container pytest, PowerShell bind mount |
| E-34 | 2026-12-13 | CHECK | `tests/step-07-review.txt` | R-17, R-19 | Local pytest, container pytest, and local README command check |
| E-35 | 2026-12-13 | TOOL | `git/review-step-07.diff` | step 7 | Diff reviewed before the merge |
| E-36 | 2026-12-13 | TOOL | `git/after-step-07.txt` | GitFlow | History after the step 7 merge (`7571b47`) |
| E-37 | 2026-12-13 | CLAIM, TOOL, CHECK | `prompts/step-08-release-1.0.0.md` | step 8, v1.0.0 | Release 1.0.0 built, verified, merged to `main` (`eaf5249`), tagged `v1.0.0` |
| E-38 | 2026-12-13 | CHECK | `acceptance/v1.0.0-release.txt` | AE-01 to AE-16 | Official release 1.0.0 Docker acceptance: 16 passed, 0 failed, 0 skipped |
| E-39 | 2026-12-13 | TOOL | `git/release-1.0.0.txt` | GitFlow | Full graph after `v1.0.0` release and back-merge (`ff3324e`) |
| E-40 | 2026-12-13 | TOOL | `git/authors-release-1.0.0.txt` | GitFlow | Commit authors through release `v1.0.0` |
| E-41 | 2026-12-13 | CLAIM, TOOL, CHECK | `prompts/step-09-tsv-input.md` | R-01, R-13, R-20, AE-17 | Step 9 (`spec-1.1` + TSV implementation) approved and merged (`b6431ce`) |
| E-42 | 2026-12-13 | CHECK | `tests/step-09-review.txt` | R-20, AE-17, OCP | Independent run: 118 passed; local acceptance 16 passed, 1 skipped; only `readers.py` changed |
| E-43 | 2026-12-13 | TOOL | `git/review-step-09.diff` | step 9 | Diff `spec-1.1...feature/09-tsv-input` reviewed before merge |
| E-44 | 2026-12-13 | TOOL | `git/after-step-09.txt` | GitFlow | History after the step 9 merge (`b6431ce`) |
| E-45 | 2026-12-13 | CLAIM, TOOL, CHECK | `prompts/step-10-release-1.1.0.md` | step 10, v1.1.0 | Release 1.1.0 built, verified, merged to `main` (`0d98143`), tagged `v1.1.0` |
| E-46 | 2026-12-13 | CHECK | `acceptance/v1.1.0-release.txt` | AE-01 to AE-17 | Official release 1.1.0 Docker acceptance: 17 passed, 0 failed, 0 skipped |
| E-47 | 2026-12-13 | TOOL | `docker/release-1.1.0-build-and-run.txt` | R-18, v1.1.0 | `docker build`, default `--help`, and container pytest (`118 passed`) |
| E-48 | 2026-12-13 | TOOL | `git/release-1.1.0.txt` | GitFlow | Full graph after `v1.1.0` release and back-merge (`fe7907a`) |
| E-49 | 2026-12-13 | TOOL | `git/authors-release-1.1.0.txt` | GitFlow | Commit authors through release `v1.1.0` |
| E-50 | 2026-12-13 | TOOL | `git/diff-v1.0.0-v1.1.0.txt` | plan §4.2, §7 | `git diff --stat v1.0.0 v1.1.0` showing OCP (`readers.py` + `__init__.py` only) |
| E-51 | 2026-12-13 | CHECK | `tests/final-edge-cases.txt` | R-01 to R-20 | Final edge-case audit by Claude on v1.1.0: 16 cases outside `acceptance/`, all as the requirements say |
| E-52 | 2026-12-13 | TOOL | `git/review-timing-steps-04-10.txt` | GitFlow, plan §6 | Commit times of steps 4 to 10: merges 2 to 13 s after the agent's commits; reviews after the merge (report section 4, deviation 6) |
