# Acceptance checks (ours, not the agent's)

This folder holds **our own** acceptance checks: the input files and the expected summaries of `requirements.md` §9, and a script that runs every example against the application. We wrote them from the requirements before the application existed, so they are independent of the tests that the coding agent writes. The agent must not modify anything here (`AGENTS.md` §1).

| Path | Content |
|---|---|
| `inputs/` | input files of AE-01 to AE-15 (including deliberately broken ones) |
| `expected/` | expected `summary.csv` and `summary.json`, calculated by hand from the requirements |
| `check_acceptance.py` | runs AE-01 to AE-16 and reports PASS / FAIL / SKIP for each |
| `.runs/` | outputs of each run, kept for inspection (ignored by git) |

## How to run

Run from the repository root. The script needs Python 3.11 or newer and only the standard library. Use `python3` instead of `python` on macOS or Linux if needed.

During development, with the local Python (AE-16 is skipped):

```
python acceptance/check_acceptance.py --local
```

Against the Docker image (build it first):

```
docker build -t sales-analyser:1.0.0 .
python acceptance/check_acceptance.py --image sales-analyser:1.0.0 --report evidence/acceptance/v1.0.0-docker.txt
```

Other options: `--only AE-04,AE-05` runs a subset of the examples. The exit code is 0 only when no example fails.

In Docker mode, each example runs in a new container started with `--rm`; `inputs/` is mounted read-only at `/data` and the run folder at `/out`. The script reads the summaries from the host after the container has been removed, which also shows that the results survive the container (AE-16).

## What each example checks

| Example | Checks |
|---|---|
| AE-01, AE-02, AE-03 | exit 0, exact report line, two `Wrote` lines, no warnings, summaries equal to `expected/` |
| AE-04, AE-05 | exact report line; one `WARNING` per invalid record with the right line or record number and field; summaries |
| AE-06 | BOM accepted, no BOM in the output, `Bolígrafo` written as UTF-8 |
| AE-07 | empty summaries and `WARNING no valid records` |
| AE-08 | `--format csv` and `--format json` write only the chosen file |
| AE-09 to AE-14 | exit 1, an `ERROR` line with the expected details, no summaries written (AE-14: an existing file is left untouched) |
| AE-15 | exit 2 and a usage message |
| AE-16 (Docker only) | the help is the default command, `python -m pytest` passes inside the image, outputs remain on the host |
| all | no Python traceback on standard error |

Comparisons are tolerant where the requirements allow it: CSV line endings (`\n` or `\r\n`), CSV quoting style, and JSON indentation and key order. Money values must be JSON strings with two decimals (R-10).

## Before trusting a PASS

A PASS means only that these examples behave as specified. Also read the generated code (implementation-plan.md §4.11), open some summaries yourself, and try a few inputs that are not in this folder. Save the report of each version in `evidence/acceptance/`.

If you need to change an example, do it as a revision of `requirements.md` (and record it in its revision history), never to make a failing implementation pass.

On Linux without Docker Desktop, files written by the containers in `.runs/` may belong to `root`; delete them with `sudo rm -rf acceptance/.runs` if needed.
