# F-01 — Very large numbers crashed validation

| | |
|---|---|
| Found on | 2026-12-12, step 2, branch `feature/02-validation`, commit `e3fa5cc` |
| Kind | failure |
| Cause | unclear input (requirements 1.0.1 set no upper limit) and model limitation (the agent did not consider the 28-digit limit of the default `Decimal` context) |
| Requirements | R-04, R-07, R-16; §7.1; decision 11 in §11 |

## Request

Step 2 asked for `validate_record()` following R-04 and one test per row of §7.1 (prompt in `evidence/prompts/step-02-validation.md`). Requirements 1.0.1 gave no upper limit for `quantity` or `unit_price`.

## Result

The agent's 39 tests passed and its report said that all rows of §7.1 were covered (CLAIM). They were, but the table had no large values. With a `unit_price` of 31 digits, as CSV text or as a JSON `Decimal`, `validate_record()` raised `decimal.InvalidOperation` instead of returning an invalid record, and a 40-digit `quantity` was accepted, which would make revenue inexact (R-07).

## Evidence

- `evidence/tests/step-02-review.txt`, "Before the fix" (CHECK): three `EXCEPTION decimal.InvalidOperation` lines and two oversized values accepted.
- The agent's own run before the fix: `python -m pytest tests/test_validation.py` → 4 failed, 30 passed (TOOL, conversation record, quoted in the step 2 evidence).

## Likely cause

Mainly our input: nothing in the requirements asked for limits, so nothing in the agent's tests looked for them. The agent did not anticipate the `Decimal` context limit either, although it used `Decimal` on purpose.

## Correction

- Us: requirements and plan 1.0.2 (`c48a6d7`, tag `spec-1.0.2`): `quantity` at most 1000000, `unit_price` at most 999999.99, four new rows in §7.1, decision 11.
- The agent, after feedback prompt F: failing tests first (`94fa9f5`), then the fix (`314473c`), which checks the limits before any `Decimal` rounding. No manual code change by us.

## Subsequent check

`evidence/tests/step-02-review.txt`, "After the fix": 45 passed; the limits are accepted; larger values, including 31 and 1000 digits, are invalid records without exceptions.
