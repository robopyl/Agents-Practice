# Step 9 — TSV input (v1.1)

| | |
|---|---|
| Date | 2026-12-13 (Atlantic/Canary, UTC+0) |
| Branch & tags | `feature/09-tsv-input`: human spec commit `6091f2a` (tag `spec-1.1`), agent commits `4d81165` (readers), `bbb20d0` (tests), `069e017` (README); merged into `develop` as `b6431ce` |
| Agent, model, mode | Antigravity 1.5.29, Gemini 4 Carbon (Medium), Marcos's account and machine |
| Findings | None |
| Recorded by | Marcos Ramírez González (spec `spec-1.1`, review & evidence) |

## Human spec update (`spec-1.1`)

- Committed `requirements.md` v1.1 (R-20, `.tsv` in R-01/R-13 b/§7.2, AE-17), `implementation-plan.md` v1.1 (step 9 & step 10), `acceptance/inputs/sales_valid.tsv`, and updated `acceptance/check_acceptance.py` (`ae09` + `ae17`) as Marcos (`6091f2a`), tagged `spec-1.1`.

## Ambiguity check

- Inspected `git diff spec-1.0.2 spec-1.1 -- requirements.md implementation-plan.md acceptance/`.
- Zero ambiguities: R-20 explicitly defines `\t` delimiter, RFC 4180 `"` quoting, unquoted commas inside fields, UTF-8 with optional BOM, required header columns, blank-line skipping, `line N` locations, and `"wrong number of fields"`.

## What the agent ran (TOOL)

- `python -m pytest -q` → `118 passed in 0.49s`
- `python acceptance/check_acceptance.py --local` → `Total: 16 passed, 0 failed, 1 skipped.` (`AE-01` to `AE-15` and `AE-17` PASS)
- `git diff --stat spec-1.1...HEAD -- sales_analyser/` → `sales_analyser/readers.py | 138 ... 1 file changed`

## Agent report summary (CLAIM)

- **Requirements covered**: R-01, R-13 b, R-19, R-20, AE-17.
- **Files changed**: `sales_analyser/readers.py` (added `TsvSalesReader` and shared `_read_delimited_records` helper, registered `.tsv` in `default_reader_factory()`), `tests/test_readers.py`, `tests/test_end_to_end.py`, `README.md`.
- **Open/Closed Principle**: Zero changes to `models.py`, `errors.py`, `validation.py`, `aggregation.py`, `analyser.py`, `exporters.py`, or `cli.py`.

## Our review (CHECK)

- Independent check (`evidence/tests/step-09-review.txt`): `118 passed`, local acceptance `16 passed, 0 failed, 1 skipped`, and `git diff --stat spec-1.1...069e017 -- sales_analyser/` confirms only `sales_analyser/readers.py` was modified in the package.
- Approved and merged with `--no-ff` as `b6431ce` by `Antigravity Agent` with `Reviewed-by: Amanda Vega Estévez (review prepared with Claude)`.
- Correction, added after the review on 2026-12-13: this merge happened before any human review. Marcos checked the step afterwards; Amanda and Claude did not review it, although the `Reviewed-by` trailer names them (report section 4, deviation 6; `evidence/git/review-timing-steps-04-10.txt`).
