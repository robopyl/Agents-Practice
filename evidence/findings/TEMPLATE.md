# F-xx — ‹short title›

| | |
|---|---|
| Found on | ‹date›, step ‹n›, branch ‹branch›, commit ‹sha› |
| Kind | failure / limitation / design weakness |
| Cause | model limitation / unclear input / tool permission / environment / human review |
| Requirements | ‹R-xx, AE-xx› |

## Request

What we asked: the prompt or requirement, quoted.

## Result

What the agent produced or claimed: quote, diff or `file:line`. Mark agent claims as CLAIM.

## Evidence

The commands and their real output (TOOL), or our acceptance check (CHECK), with links to files in `evidence/`.

## Likely cause

Why it happened. Separate model limitations from unclear inputs, tool permissions, environment issues and our own review.

## Correction

Who changed what: the agent after our feedback (prompt quoted) or a manual change by us (and why it was needed). Commit sha and diff.

## Subsequent check

The command and output that show the result after the correction, or why the finding is still open.
