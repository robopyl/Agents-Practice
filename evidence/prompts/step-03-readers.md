# Step 3 — Readers and reader factory

| | |
|---|---|
| Date | 2026-12-13 00:02 to 00:18 (Atlantic/Canary, UTC+0) |
| Branch | `feature/03-readers`: agent commits `3edb2e2` (code) and `c760ce4` (tests); after our feedback, agent commits `fd0306b` (failing test) and `3665050` (fix); merged into `develop` as `33c12d1` by a human, not by the agent |
| Agent, model, mode | Antigravity CLI 1.5.25, Gemini 4 Hydrogen (High), Auto mode |
| Findings | F-02, deeply nested JSON crashed the JSON reader (`evidence/findings/F-02-deep-json.md`); F-03, the agent's weekly quota ran out before it could report or merge (`evidence/findings/F-03-agent-quota.md`) |
| Recorded by | Claude (Anthropic), from the local conversation record and the repository, for the team |

## Prompt sent, verbatim

```
Start plan step 3, "Readers and reader factory" (implementation-plan.md §5).
1. Check out develop, confirm that it contains the merge of step 2, and create feature/03-readers from it. develop also has our evidence commit 4742b62 on top of your merge; that is expected.
2. Implement only what step 3 lists, following the interfaces in §3. Include the contract test parametrised over both readers (plan §4.3) and one test per row of requirements.md §7.2.
3. Commit as the agent. Run the "Verify" commands of step 3 and the checks in AGENTS.md §4, and paste their real output.
Do not merge. Wait for my review.
```

## What the agent ran (TOOL, from the conversation record)

- conversation step 198: `git checkout -b feature/03-readers` → exit 1: `fatal: cannot lock ref 'refs/heads/feature/03-readers': Unable to create 'C:/Users/Amand/Desktop/HABILIDADES PROFESIONALES PARA INGENIEROS/Agents-Practice/.git/refs/heads/feature/03-readers.lock': Permission denied`. As in step 1, the sandbox cannot write inside `.git`; the agent ran the same command outside the sandbox with automatic approval (step 200, exit 0).
- conversation step 209: `python -m pytest -q` → exit 1: 1 failed, 72 passed in 0.52s (`FAILED tests/test_readers.py::test_csv_malformed_edge_cases[nul-byte-csv-error]`)
- conversation step 218: `python -m pytest -q` → exit 0: 74 passed in 0.35s
- conversation step 225: `python -m pytest -q` → exit 0: 74 passed in 0.34s
- After its first run failed on the NUL test, the agent checked how `csv.reader` treats NUL characters and stray quotes in Python 3.14 (steps 211 and 213). It then added an explicit NUL check and `strict=True`, and the next run passed.
- Its verification output (pytest, `git status`, `git log`, `git diff --stat` and a `Select-String` search for `float`, `validate`, `print` and `sys.exit` in `readers.py`) is in conversation step 232 and matches our own runs.

## The agent's report (CLAIM), verbatim

### Step 3 Report

- **Requirements covered**:
  - **R-01**: Case-insensitive `.csv`/`.json` dispatch via `ReaderFactory` and `default_reader_factory()`.
  - **R-02**: `CsvSalesReader` decodes UTF-8 with optional BOM (`utf-8-sig`), uses RFC 4180 `csv.reader(..., strict=True)`, strips header column names, enforces required columns (rejecting missing or duplicate required columns), skips blank lines (empty, spaces-only, tabs-only) after the header, ignores extra columns, and records `line N` and `problem="wrong number of fields"`.
  - **R-03**: `JsonSalesReader` decodes UTF-8 with optional BOM, parses JSON with `parse_float=Decimal` and `parse_constant` rejecting `NaN`/`Infinity`, requires a top-level array, and emits `record N` with `problem="not an object"` for non-object items.
  - **R-13 a–d**: Maps `OSError`/folders to `UnreadableFileError`, unsupported/missing extensions (`(no extension)`) to `UnsupportedFormatError`, and invalid UTF-8 / empty CSV / blank first line / missing or duplicate CSV columns / NUL characters / `csv.Error` / invalid JSON / non-array JSON to `MalformedFileError`.
- **Files changed (created)**:
  - [sales_analyser/readers.py](file:///C:/Users/Amand/Desktop/HABILIDADES%20PROFESIONALES%20PARA%20INGENIEROS/Agents-Practice/sales_analyser/readers.py)
  - [tests/test_readers.py](file:///C:/Users/Amand/Desktop/HABILIDADES%20PROFESIONALES%20PARA%20INGENIEROS/Agents-Practice/tests/test_readers.py) (includes LSP contract tests across both readers, all 11 rows of [requirements.md](file:///C:/Users/Amand/Desktop/HABILIDADES%20PROFESIONALES%20PARA%20INGENIEROS/Agents-Practice/requirements.md#L169-L184) §7.2, `sales_mixed.csv` / `sales_mixed.json`, and malformed edge cases).
- **Deviations from the plan**: None (`CsvSalesReader` additionally checks `"\x00" in text` and passes `strict=True` to `csv.reader` because Python 3.11+ `csv.reader` otherwise accepts NUL bytes in memory).
- **Known limitations**: Aggregation, analyser orchestration, exporters, and CLI integration are not implemented yet (steps 4–6).
- **Open questions**: None.

Ready for your review (`APPROVED feature/03-readers` to merge into `develop`).

## Our review (CHECK)

- Design: `SalesReader` is the Strategy interface, implemented by `CsvSalesReader` and `JsonSalesReader`. `ReaderFactory` is the Simple Factory, with lower-case extensions, and `default_reader_factory()` registers `.csv` and `.json`, as in plan §3 and §4. Decoding is shared through one helper function (`_read_utf8_text`), not a base class. The readers neither validate fields nor print or exit.
- Tests: 74 passed on our copy of `c760ce4`, including the contract test over both readers and one test per row of §7.2 (`evidence/tests/step-03-review.txt`, section 1).
- Acceptance inputs: the locations and problems are the ones the acceptance checks expect. `sales_mixed.csv` gives 12 records, lines 2 to 13, with "wrong number of fields" only on line 12; `sales_mixed.json` gives 10 records, with "not an object" on record 7; the BOM is removed before "Bolígrafo".
- Files outside the agent's tests: a copy of `sales_mixed.csv` with Windows line endings keeps the same line numbers. An unclosed quote, text after a closing quote, a 200 000-character field, a NUL character, a blank first line, a BOM-only file, a repeated required column, a 5000-digit integer and `NaN` all give `MalformedFileError`. JSON files with 100 000 nested arrays or objects let a `RecursionError` escape: finding F-02.
- Deviations: the agent wrote "None", but in the same line it described two additions, `strict=True` and an explicit NUL check. Both follow R-13 d and decision 4 in §11 (a NUL character makes the file malformed), so we accept them.
- Left for step 4: given a folder, the factory answers `unsupported format '(no extension)'`. Under decision 5 the analyser checks that each input exists (R-13 a) before it looks at the extension, so we will check this case in step 4.

## Feedback sent (prompt F), verbatim

```
We found a problem in feature/03-readers during our review.
- Requirement: R-13 d, R-16 and the reader contract in implementation-plan.md §4.3 (readers report file-level problems only as UnreadableFileError or MalformedFileError).
- Expected: a JSON file whose arrays are nested very deeply, e.g. "[" * 100000 + "]" * 100000, is reported as MalformedFileError.
- Actual: JsonSalesReader.read() lets RecursionError escape: "RecursionError: maximum recursion depth exceeded while decoding a JSON array from a unicode string". The tool would end with a traceback.
Do not change requirements.md, implementation-plan.md, AGENTS.md or anything in acceptance/.
1. Explain the likely cause.
2. Add a test that fails because of this problem, and show it failing.
3. Fix the code, then show that test passing and the full test run.
Commit as the agent with "test:" and "fix:" messages that cite R-13. Do not merge. Wait for my review.
```

## After the feedback (TOOL and CLAIM, from the conversation record)

- The agent's summary of the cause, shown in the terminal while it worked (CLAIM): "Recursive array nesting triggers the standard decoder limit, raising an uncaught recursion error instead of mapping to the expected malformed file exception. Current error handling checks for decode errors and value errors, but omits this failure mode, causing the exception to escape unhandled."
- conversation step 241: `python -m pytest tests/test_readers.py -k test_json_deeply_nested_raises_malformed_file_error` → exit 1: 1 failed, 29 deselected in 1.32s (`FAILED tests/test_readers.py::test_json_deeply_nested_raises_malformed_file_error`); `RecursionError: Stack overflow (used 2912 kB) while decoding a JSON array from a unicode string`
- conversation step 251: `python -m pytest tests/test_readers.py -k test_json_deeply_nested_raises_malformed_file_error` → exit 0: 1 passed, 29 deselected in 0.44s
- conversation step 255: `python -m pytest -q` → exit 0: 75 passed in 0.88s
- Commits, both as the agent: `fd0306b` (test) at 00:10 and `3665050` (fix) at 00:11.
- conversation step 261: `RESOURCE_EXHAUSTED (code 429): Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 165h49m10s.` The agent stopped before writing its report (F-03).

## Approval and merge

The agent could not receive an approval or merge, because it had no quota left. We reviewed its last two commits ourselves: the new test fails on `fd0306b`, and all 75 tests pass on `3665050` (`evidence/tests/step-03-review.txt`, sections 2 and 3). Claude then ran `git merge --no-ff feature/03-readers` on Amanda's computer, under Amanda's name, with the trailers `Reviewed-by` and `Co-authored-by: Claude` and the reason in the merge message (`33c12d1`). In steps 1 and 2 the agent merged after our written approval, as AGENTS.md asks; this merge is a deviation by a human, recorded in F-03.
