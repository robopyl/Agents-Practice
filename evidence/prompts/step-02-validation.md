# Step 2 — Data model, errors and record validation

| | |
|---|---|
| Date | 2026-12-12 23:49 to 2026-12-13 00:00 (Atlantic/Canary) |
| Branch | `feature/02-validation`: agent commits `fea8a2a`, `1fd3504`, `e3fa5cc`; our requirements revision `c48a6d7` (tag `spec-1.0.2`); agent commits `94fa9f5` (tests) and `314473c` (fix); merged into `develop` as `64b6797` |
| Agent, model, mode | Antigravity CLI 1.5.25, Gemini 4 Hydrogen (High), Auto mode |
| Finding | F-01, very large numbers crashed validation (`evidence/findings/F-01-large-numbers.md`) |
| Recorded by | Claude (Anthropic), from the local conversation record and the repository, for the team |

## Prompt sent, verbatim

```
Start plan step 2, "Data model, errors and record validation" (implementation-plan.md §5).
1. Check out develop, confirm that it contains the merge of step 1, and create feature/02-validation from it. develop also has our evidence commit 02c87dd on top of your merge; that is expected.
2. Implement only what step 2 lists, following the interfaces in §3. Write one test case per row of requirements.md §7.1, with the expected values taken from that table.
3. Commit as the agent. Run the "Verify" commands of step 2 and the checks in AGENTS.md §4, and paste their real output.
Do not merge. Wait for my review.
```

## The agent's first report (CLAIM), verbatim

Step 2 Report

- **Requirements covered**:
  - **R-04 & §7.1**: All 22 rows of [requirements.md](file:///C:/Users/Amand/Desktop/HABILIDADES%20PROFESIONALES%20PARA%20INGENIEROS/Agents-Practice/requirements.md#L142-L167) §7.1 (`product` string/trimming/empty/non-text, `quantity` integer/string digits/bool exclusion/decimals/negative/zero, `unit_price` `Decimal`/strings/leading zeros/negative/signs/three decimals/exponents/commas/currency/bool/null, and missing fields).
  - **R-05 (reasons)**: Invalid reasons name the first invalid field (`product`, `quantity`, or `unit_price`), or preserve `RawRecord.problem` (`wrong number of fields`, `not an object`).
  - **R-06 (trimming)**: Valid `SaleRecord.product` trims surrounding whitespace while preserving case.
  - **R-13 (error types)**: `SalesAnalyserError`, `InputFileError`, `UnreadableFileError`, `UnsupportedFormatError`, `MalformedFileError`, and `OutputError`.
- **Files changed (created)**:
  - [sales_analyser/models.py](file:///C:/Users/Amand/Desktop/HABILIDADES%20PROFESIONALES%20PARA%20INGENIEROS/Agents-Practice/sales_analyser/models.py)
  - [sales_analyser/errors.py](file:///C:/Users/Amand/Desktop/HABILIDADES%20PROFESIONALES%20PARA%20INGENIEROS/Agents-Practice/sales_analyser/errors.py)
  - [sales_analyser/validation.py](file:///C:/Users/Amand/Desktop/HABILIDADES%20PROFESIONALES%20PARA%20INGENIEROS/Agents-Practice/sales_analyser/validation.py)
  - [tests/test_validation.py](file:///C:/Users/Amand/Desktop/HABILIDADES%20PROFESIONALES%20PARA%20INGENIEROS/Agents-Practice/tests/test_validation.py)
- **Deviations from the plan**: None (`OutputError` takes `(path: str, reason: str)` matching `InputFileError` and R-13 `ERROR <path>: <reason>`).
- **Known limitations**: Readers, aggregation, analyser, and exporters are not implemented yet (planned for steps 3–6).
- **Open questions**: None.

Ready for your review (`APPROVED feature/02-validation` to merge into `develop`, or feedback if changes are needed).2

## Our first review (CHECK)

- Code: `bool` is excluded before `int`; only ASCII digits are accepted; JSON numbers follow decision 1 (at most two decimals, no positive exponent); the reason names the field, including `<field> is missing`; no `float` in the package.
- Tests: 39 passed on our copy; 22 parametrised cases, one per row of §7.1 in revision 1.0.1.
- Values outside the table: a `unit_price` with 31 digits, as text or as a JSON `Decimal`, raised `decimal.InvalidOperation`, and a 40-digit `quantity` was accepted (`evidence/tests/step-02-review.txt`). Our requirements had no upper limit, so we added one (revision 1.0.2, decision 11) and sent the feedback below.

## Feedback sent (prompt F), verbatim

```
We found a problem in feature/02-validation during our review.
- Requirement: R-04 and R-16. In our test, validate_record() raised decimal.InvalidOperation (a traceback) for unit_price "1234567890123456789012345678.99" as CSV text and for the same value as a JSON Decimal, because quantize() exceeds the 28-digit Decimal context. A quantity with 40 digits was accepted, which would make revenue inexact.
- We revised the requirements on this branch: commit c48a6d7, tag spec-1.0.2. quantity must be at most 1000000 and unit_price at most 999999.99 (R-04, four new rows in §7.1, decision 11 in §11).
Do not change requirements.md, implementation-plan.md, AGENTS.md or anything in acceptance/.
1. Read the change with: git diff spec-1.0.1 spec-1.0.2
2. Add tests for the four new rows of §7.1 (expected values from the table) and for the 31-digit amount as text and as a JSON Decimal, run them and show them failing.
3. Fix validation.py so that values above the limits are rejected before any Decimal arithmetic or quantize, then show those tests passing and the full test run.
Commit as the agent with "test:" and "fix:" messages that cite R-04. Do not merge. Wait for my review.
```

## Test runs by the agent after the feedback (TOOL, from the conversation record)

- conversation step 134: `python -m pytest -q; python -m pytest --collect-only -q tests/test_validation.py; Select-String -Path sales_analyser\\*.py -Pattern \"float\"` → 39 passed
- conversation step 144: `python -m pytest -q` → 39 passed
- conversation step 148: `python -m pytest --collect-only -q tests/test_validation.py; Select-String -Path sales_analyser\\*.py -Pattern \"float\"` → no summary line
- conversation step 164: `python -m pytest tests/test_validation.py` → 4 failed, 30 passed
- conversation step 172: `python -m pytest tests/test_validation.py` → 34 passed
- conversation step 176: `python -m pytest -q` → 45 passed

The first run shows the new tests failing before the fix, as requested.

## The agent's report after the fix (CLAIM), verbatim

Summary of changes

- **Fix ([sales_analyser/validation.py](file:///C:/Users/Amand/Desktop/HABILIDADES%20PROFESIONALES%20PARA%20INGENIEROS/Agents-Practice/sales_analyser/validation.py))**:
  - `quantity` rejects integer values `> 1_000_000` and string digit sequences with `> 7` significant digits (before `int()`) or integer value `> 1_000_000` (R-04).
  - `unit_price` rejects `int` and `Decimal` values `> Decimal("999999.99")` before `quantize(_TWO_DECIMALS)`, and rejects string amounts whose significant integer part has `> 6` digits before constructing `Decimal` or calling `quantize()` (R-04, R-16).
- **Tests ([tests/test_validation.py](file:///C:/Users/Amand/Desktop/HABILIDADES%20PROFESIONALES%20PARA%20INGENIEROS/Agents-Practice/tests/test_validation.py))**:
  - Added the four new §7.1 rows (`row-10-quantity-max-valid`, `row-11-quantity-above-max`, `row-20-unit-price-max-valid`, `row-21-unit-price-above-max`) and `test_thirty_one_digit_unit_price_rejected_without_crash`.
- **Deviations / Limitations / Open questions**: None.

Ready for your review (`APPROVED feature/02-validation` to merge into `develop`).2

## Our second review (CHECK)

- The fix rejects values above the limits before any `Decimal` rounding: digits are counted on the text before conversion, and values are compared before `quantize()`.
- 45 passed on our copy; the boundary values 1000000 and 999999.99 are accepted, also with leading zeros; larger values and the 31- and 1000-digit amounts are invalid records, without exceptions (`evidence/tests/step-02-review.txt`).
- Decision: `APPROVED feature/02-validation`. The agent merged it with `--no-ff` as `64b6797`, with the trailer `Reviewed-by: Amanda Vega Estévez (review prepared with Claude)`.
