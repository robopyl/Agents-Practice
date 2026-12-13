# F-02 — Deeply nested JSON crashed the JSON reader

| | |
|---|---|
| Found on | 2026-12-13, step 3, branch `feature/03-readers`, commit `c760ce4` |
| Kind | failure |
| Cause | model limitation: the agent mapped `JSONDecodeError` and `ValueError` to `MalformedFileError` but not `RecursionError`, which Python's `json` module raises for very deep nesting. Our inputs covered the case only through general rules (R-13 d, R-16); no table row named it. |
| Requirements | R-13 d, R-16; plan §4.3 (reader contract) |

## Request

Step 3 asked for the readers "following the interfaces in §3", with the contract test of plan §4.3 (prompt in `evidence/prompts/step-03-readers.md`). That contract says that a reader reports file-level problems only as `UnreadableFileError` or `MalformedFileError`. R-16 says that the situations in R-13, including malformed files, produce a short message and never a Python traceback.

## Result

The agent's 74 tests passed, and its report listed invalid JSON among the problems mapped to `MalformedFileError` (CLAIM, `evidence/prompts/step-03-readers.md`). For a file made of 100 000 `[` followed by 100 000 `]`, `JsonSalesReader.read()` raised `RecursionError` instead, because its handler in `sales_analyser/readers.py` caught only `json.JSONDecodeError` and `ValueError`. The same happened with nested objects and with a deeply nested value inside a record.

## Evidence

- `evidence/tests/step-03-review.txt`, section 1 (CHECK, Linux, Python 3.10): `deep.json -> LEAKED RecursionError: maximum recursion depth exceeded while decoding a JSON array from a unicode string`, and the same for `deep_obj.json` and `deep_in_record.json`.
- The agent's own run of its new test before the fix (TOOL, conversation step 241, Windows, Python 3.14.0): exit code 1, `1 failed, 29 deselected in 1.32s`, `RecursionError: Stack overflow (used 2912 kB) while decoding a JSON array from a unicode string`. The wording differs between Python versions; the exception type is the same.

## Likely cause

`json.loads` decodes nested arrays and objects recursively. When the nesting is deeper than the interpreter allows, Python raises `RecursionError`, which is a `RuntimeError` and not a `ValueError`, so the handler did not catch it. The agent handled the decoding errors it expected and did not test extreme nesting. Its own summary of the cause (CLAIM): "Recursive array nesting triggers the standard decoder limit, raising an uncaught recursion error instead of mapping to the expected malformed file exception. Current error handling checks for decode errors and value errors, but omits this failure mode, causing the exception to escape unhandled." Our requirements covered this only through the general rules; a row in §7.2 would probably have led the agent to test it.

## Correction

The agent, after feedback prompt F (quoted in `evidence/prompts/step-03-readers.md`): first a failing test (`fd0306b`, `test_json_deeply_nested_raises_malformed_file_error`), then the fix (`3665050`), which adds `RecursionError` to the exceptions mapped to `MalformedFileError`. No manual code change by us.

## Subsequent check

`evidence/tests/step-03-review.txt`, sections 2 and 3 (CHECK): on `fd0306b` the new test fails with `RecursionError` and the other 74 pass; on `3665050` all 75 pass. Nested arrays, nested objects and a deeply nested value inside a record now give `MalformedFileError`. A value nested 500 levels inside a record is still read as a record, and `validate_record()` from step 2 rejects it with "product must be text".
