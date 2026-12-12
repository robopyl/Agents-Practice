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
| E-01 | | TOOL | `00-setup/versions.txt` | — | |
