# F-03 — The agent's weekly quota ran out during step 3

| | |
|---|---|
| Found on | 2026-12-13 00:12 UTC, step 3, branch `feature/03-readers`, right after commit `3665050` |
| Kind | limitation |
| Cause | environment: the weekly quota of Antigravity's free individual plan, not the model's code or our inputs |
| Requirements | process: GitFlow in plan §6 and the merge rule in AGENTS.md (the agent merges after `APPROVED <branch>`) |

## Request

The feedback prompt for F-02 (quoted in `evidence/prompts/step-03-readers.md`): a failing test, the fix, the full test run and two commits, then wait for our review.

## Result

The agent did all of the requested work: the failing test, the fix, the full test run and its git checks (conversation steps 234 to 260). When it was about to write its report, the CLI stopped with this message (TOOL, terminal and conversation step 261):

```
RESOURCE_EXHAUSTED (code 429): Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 165h49m10s.
```

The server response was dated `Sun, 13 Dec 2026 00:12:09 GMT`, so the quota returns at about 2026-12-19 22:01 UTC.

## Evidence

- `evidence/findings/F-03-agy-quota-reached.png`: the terminal at the moment the quota ran out (TOOL).
- Conversation record, step 261: the same message, with HTTP status 429 (TOOL).
- `agy usage` in a normal terminal at 00:30 (TOOL, `evidence/findings/F-03-agy-usage.png`): `Gemini Models  Weekly Limit Remaining  0%  2026-12-19 22:01 GMT`. No other model group is listed, so switching to another model would not help.
- One conversation covered steps 0 to 3 (262 recorded steps). It began on the evening of 12 December (our step 0 record was committed at 22:08, `a14d0f8`) and the quota ran out at 00:12 on 13 December, with pauses while we reviewed. We know of no other use of this account in the same week.
- The assignment warns that the free plan has a weekly quota, that complex tasks and repeated corrections use more of it, and that Google publishes no fixed number (assignment, "Setup - Antigravity CLI", item 4).

## Likely cause

The weekly limit of the free plan. Possible contributing factors, which we did not measure: one long conversation for four steps, the model's High setting, the complete requirements and plan read in step 0, and two correction cycles (F-01, F-02). We did not run `/usage` before this point, so we cannot say how fast the quota went.

## Correction

- So that no agent work was lost, a human merged step 3 (`33c12d1`), with the reason in the merge message. This is a deviation from AGENTS.md, where the agent merges.
- Open: how the remaining steps get an agent. `agy usage` shows no model with quota left, so the options are another team member's own account or waiting for the reset.

## Subsequent check

Steps 4 to 10 continued cleanly on Marcos Ramírez González's computer and Google account (`evidence/00-setup/environment-step04-marcos.md`), using Antigravity `1.5.29` and model `Gemini 4 Carbon (Medium)`. All remaining steps, Docker releases (`v1.0.0`, `v1.1.0`), and acceptance checks passed without hitting quota limits.
