# Sales Analyser — Implementation Plan

| | |
|---|---|
| Version | 1.1 |
| Implements | `requirements.md` v1.1 (R-01 to R-20, AE-01 to AE-17) |
| Status | Approved input — git tags `spec-1.0`, `spec-1.0.1`, `spec-1.0.2` and `spec-1.1` |
| Authors | Agents-Practice team: Romaisa, Dayron, Marcos, Amanda, Ezequiel |
| Executed by | Antigravity CLI, one step per feature branch; every merge is approved by a human |

## 1. Overview

The tool is a four-stage pipeline: **read → validate → aggregate → export**. Each stage lives in its own module. The two places where change is expected, input formats and output formats, use the Strategy pattern and are chosen through a small factory. Everything else is plain functions or data classes. The command-line module is the only place that prints, exits or creates the concrete objects.

```mermaid
flowchart LR
    U([User]) -->|arguments| CLI["cli.main()<br/>options · messages · exit codes"]
    CLI -->|paths| AN["SalesAnalyser.analyse()"]
    AN -->|path| RF["ReaderFactory.reader_for()"]
    RF -.-> CR[CsvSalesReader]
    RF -.-> JR[JsonSalesReader]
    AN -->|RawRecord| VA["validate_record()"]
    AN -->|SaleRecord| AG["summarise()"]
    AN -->|AnalysisResult| CLI
    CLI -->|--format| EF["exporters_for()"]
    EF -.-> CE[CsvSummaryExporter]
    EF -.-> JE[JsonSummaryExporter]
    CE --> F1[(summary.csv)]
    JE --> F2[(summary.json)]
```

Data passed between the stages:

`path` → `list[RawRecord]` → `SaleRecord` or `InvalidRecord` → `list[ProductSummary]` → `AnalysisResult` → summary files and console report.

## 2. Responsibilities and dependencies

| Module | Single responsibility (its one reason to change) | Depends on |
|---|---|---|
| `sales_analyser/models.py` | Data passed between the stages | — |
| `sales_analyser/errors.py` | Error types for file-level and output problems | — |
| `sales_analyser/readers.py` | Turning one file into raw records; file-level checks (R-01 to R-03, R-13 a–d) | models, errors |
| `sales_analyser/validation.py` | Field rules for one record (R-04, reasons for R-05) | models |
| `sales_analyser/aggregation.py` | Grouping, sums with decimal money, order (R-06 to R-08) | models |
| `sales_analyser/analyser.py` | Running one analysis: read every file first, then validate and summarise (R-13 all-or-nothing, counts for R-12 and R-14) | the reader abstractions, validation, aggregation, models |
| `sales_analyser/exporters.py` | Preparing the output folder and writing the summary files (R-09 to R-11) | models, errors |
| `sales_analyser/cli.py` | Options, console messages and exit codes; creates the concrete objects (composition root) (R-05 output, R-11 to R-16) | all of the above |
| `sales_analyser/__main__.py` | Entry point for `python -m sales_analyser` | cli |
| `tests/` | pytest tests: one file per module plus end-to-end tests | the package |

Rules that keep these responsibilities apart:
- Only `cli.py` prints or exits.
- Readers and exporters never validate fields; validation never opens files.
- No module except `cli.py` and `readers.default_reader_factory()` names a concrete reader.

External dependencies:
- Runtime: Python standard library only (`argparse`, `csv`, `json`, `decimal`, `pathlib`, `dataclasses`, `abc`, `re`).
- Tests: `pytest`, pinned as `pytest==9.2.0` in `requirements-dev.txt`.
- Docker base image: `python:3.13-slim`.
- No other packages.

## 3. Interfaces

The agent implements these signatures. Bodies, private helpers and message wording are up to the agent, as long as the requirements hold.

```python
# models.py
from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)
class RawRecord:
    source: str                          # path as given on the command line
    location: str                        # "line 5" (CSV) or "record 3" (JSON)
    values: dict[str, object] | None     # field name -> value as read; None when `problem` is set
    problem: str | None = None           # "wrong number of fields" or "not an object"

@dataclass(frozen=True)
class SaleRecord:
    product: str                         # trimmed, not empty
    quantity: int                        # at least 1
    unit_price: Decimal                  # at least 0, at most two decimals

@dataclass(frozen=True)
class InvalidRecord:
    source: str
    location: str
    reason: str                          # names the field, e.g. "quantity must be a whole number of at least 1"

@dataclass(frozen=True)
class ProductSummary:
    product: str
    quantity: int
    revenue: Decimal

@dataclass(frozen=True)
class AnalysisResult:
    products: list[ProductSummary]       # already in R-08 order
    invalid_records: list[InvalidRecord] # in input order
    records_read: int
    files_read: int
    # read-only properties: records_valid, total_quantity, total_revenue
```

```python
# errors.py
class SalesAnalyserError(Exception): ...          # base class; its message follows "ERROR "
class InputFileError(SalesAnalyserError): ...     # knows the input path
class UnreadableFileError(InputFileError): ...    # R-13 a
class UnsupportedFormatError(InputFileError): ... # R-13 b
class MalformedFileError(InputFileError): ...     # R-13 c and d
class OutputError(SalesAnalyserError): ...        # output folder cannot be created or written
```

```python
# readers.py
class SalesReader(ABC):
    @abstractmethod
    def read(self, path: str) -> list[RawRecord]:
        """Every record of the file, in file order, with its location.
        Raises UnreadableFileError or MalformedFileError. Never prints."""

class CsvSalesReader(SalesReader): ...
class JsonSalesReader(SalesReader): ...
class TsvSalesReader(SalesReader): ...

class ReaderFactory:
    def __init__(self, readers_by_extension: dict[str, SalesReader]) -> None: ...
    def reader_for(self, path: str) -> SalesReader: ...   # raises UnsupportedFormatError

def default_reader_factory() -> ReaderFactory: ...        # {".csv": CsvSalesReader(), ".json": JsonSalesReader(), ".tsv": TsvSalesReader()}
```

```python
# validation.py
def validate_record(raw: RawRecord) -> SaleRecord | InvalidRecord: ...

# aggregation.py
def summarise(records: Iterable[SaleRecord]) -> list[ProductSummary]: ...

# analyser.py
class SalesAnalyser:
    def __init__(self, reader_factory: ReaderFactory) -> None: ...
    def analyse(self, paths: Sequence[str]) -> AnalysisResult: ...
    # 0. per path: UnreadableFileError if it is not an existing file, checked before reader_for() (R-13 a before b)
    # 1. read every file (an InputFileError propagates before anything is written)
    # 2. validate every record   3. summarise the valid records
```

```python
# exporters.py
class SummaryExporter(ABC):
    file_name: str                                   # "summary.csv" or "summary.json"
    @abstractmethod
    def export(self, result: AnalysisResult, output_dir: Path) -> Path: ...

class CsvSummaryExporter(SummaryExporter): ...
class JsonSummaryExporter(SummaryExporter): ...

def exporters_for(choice: str) -> list[SummaryExporter]: ...   # "csv" | "json" | "both" (CSV first)
def prepare_output_dir(output_dir: Path) -> None: ...          # creates parents; raises OutputError

# cli.py
def build_parser() -> argparse.ArgumentParser: ...
def main(argv: Sequence[str] | None = None) -> int: ...       # returns the exit code; catches argparse's SystemExit (--help, usage errors) and returns its code

# __main__.py
raise SystemExit(main())
```

## 4. Design decisions: SOLID principles and patterns

### 4.1 Single Responsibility Principle (SRP)

- **Problem:** one script that parses, validates, calculates, writes and prints would change for five different reasons, and a bug in CSV parsing could break the revenue calculation.
- **Participants:** the modules in §2 — readers, `validate_record`, `summarise`, exporters, `cli`.
- **Benefit:** each set of rules is tested on its own (validation tests need no files), and a change in a file format cannot touch the calculation.
- **Simpler alternative:** a single module with five functions. That would be acceptable at this size; we keep separate modules because the plan steps and the feature branches follow them, which makes each review smaller.

### 4.2 Open/Closed Principle (OCP)

- **Problem:** new formats (TSV, Excel, another export) are the most likely future change.
- **Participants:** `SalesReader` with the `ReaderFactory` registry; `SummaryExporter` with `exporters_for`.
- **Benefit:** adding a format means one new class and one registry entry; validation, aggregation and the analyser stay unchanged.
- **Simpler alternative:** an `if/elif` on the extension inside one `read_file()` function. Fine for two formats, but every new format edits code that is already tested.
- **How we check it:** if the v1.1 change (§7) adds a format, its diff shows whether existing classes had to change.

### 4.3 Liskov Substitution Principle (LSP)

- **Problem:** the analyser must use any reader, and the CLI any exporter, without knowing which one it is.
- **Contract:** `read()` returns every record in file order with correct locations, never prints or exits, and reports file-level problems only as `UnreadableFileError` or `MalformedFileError` (never as `json.JSONDecodeError` or `UnicodeDecodeError`). `export()` writes exactly one file named `file_name` and returns its path.
- **Participants:** `CsvSalesReader`, `JsonSalesReader`; `CsvSummaryExporter`, `JsonSummaryExporter`.
- **Benefit:** one parametrised contract test runs against every implementation.
- **Simpler alternative:** none needed; LSP is a rule for the implementations, not extra code.

### 4.4 Interface Segregation Principle (ISP)

Each abstraction has a single method (`read`, `export`), so every client depends only on what it uses. No further action is needed; it is listed so that the agent does not create a broad "file handler" interface that both reads and writes.

### 4.5 Dependency Inversion Principle (DIP)

- **Problem:** if `SalesAnalyser` created `CsvSalesReader` itself, its tests would need real files and it would change with every new format.
- **Participants:** the high-level `SalesAnalyser` depends on the abstractions `ReaderFactory`/`SalesReader`; the concrete readers implement them; `cli.main()` is the composition root that builds `default_reader_factory()` and passes it in.
- **Benefit:** analyser tests inject an in-memory fake reader and need no files; formats are added without touching the analyser.
- **Simpler alternative:** `analyse()` calls the concrete readers directly and the tests use temporary files (`tmp_path`). Acceptable; we apply DIP only at this one boundary. `validate_record` and `summarise` are pure functions with a single implementation, so they are called directly, not injected.

### 4.6 Strategy pattern — input formats

- **Problem:** the step "read the sales of a file" has one algorithm per format.
- **Participants:** strategy interface `SalesReader`; concrete strategies `CsvSalesReader` and `JsonSalesReader`; context `SalesAnalyser`.
- **Benefit:** format-specific parsing is isolated and tested alone; new formats plug in without changes elsewhere (OCP).
- **Simpler alternative:** a dictionary of two functions, `{".csv": read_csv, ".json": read_json}`; functions are valid strategies in Python. We use classes so that the participants are explicit in this practice.

### 4.7 Strategy pattern — output formats

Same structure: strategy interface `SummaryExporter`; concrete strategies `CsvSummaryExporter` and `JsonSummaryExporter`; context `cli.main()`; selected by `exporters_for()`. Simpler alternative: two `write_*` functions called from an `if` in the CLI.

### 4.8 Simple Factory — choosing the strategy

- **Problem:** the choices "extension → reader" and "option → exporters" must live in one place, and unknown formats must always be rejected the same way (R-13 b).
- **Participants:** `ReaderFactory` (a registry dictionary) and `exporters_for()`.
- **Benefit:** one lookup table; the unsupported-format error is produced in one place.
- **Simpler alternative:** an `if/elif` in the CLI.
- **Note:** this is a *Simple Factory*, not the GoF *Factory Method* (no subclass decides what to create). A Factory Method or Abstract Factory hierarchy would not be justified here.

### 4.9 Considered and rejected

| Option | Why not |
|---|---|
| Template Method for the readers | CSV and JSON share only "open the file and decode UTF-8". A helper function is enough; a base class with hook methods would couple the two parsers. |
| Repository | There is no persistence (requirements §8). |
| Singleton | No shared global state is needed; the factory is created once in `main()`. |
| Observer, Command | One command and no events; `argparse` is enough. |
| `RecordValidator` and `SalesAggregator` classes injected into the analyser | One implementation each and no input/output; injecting them adds ceremony without any testing benefit. |
| Dependency-injection container or plugin discovery | Out of proportion for two formats. |

### 4.10 Error handling

File-level problems are exceptions (`InputFileError` and its subclasses) because the run must stop (R-13). Record-level problems are values (`InvalidRecord`) because they are expected data and the run continues (R-05). `cli.main()` is the only place that turns exceptions into `ERROR …` lines and exit codes.

### 4.11 Review checklist: signs that the design was applied poorly

We look for these in the generated code before approving each merge:

1. An `if/elif` on extensions or format names outside `ReaderFactory` or `exporters_for` (OCP not achieved).
2. Field validation inside readers or exporters, or totals recalculated in exporters (SRP broken, duplication).
3. `float` or `round()` anywhere in money handling (R-07).
4. `isinstance(value, int)` without excluding `bool` (R-04: `True` is an `int` in Python).
5. Readers that print, call `sys.exit`, or let `JSONDecodeError` or `UnicodeDecodeError` escape (LSP broken).
6. Abstractions with a single implementation that nothing substitutes, or layers that this plan does not mention.
7. Tests whose expected values were produced by running the code, or tests weakened to make them pass.
8. `except Exception:` blocks that would hide real bugs.

## 5. Implementation steps

Each step is done by the agent on its own feature branch created from `develop`, with its tests, and is merged only after a human review (§6). "Verify" lists the checks that a human runs before approving; the agent must paste the real output of the same commands. To see an exit code, run `echo $?` (bash) or `$LASTEXITCODE` (PowerShell) right after the command.

| Step | Branch | Requirements | Main files |
|---|---|---|---|
| 0 | `develop` (humans) | — | approved inputs |
| 1 | `feature/01-skeleton` | R-11, R-15 | package, `cli.py` (options only), `requirements-dev.txt`, pytest configuration |
| 2 | `feature/02-validation` | R-04, R-05 (reasons), R-06 (trimming) | `models.py`, `errors.py`, `validation.py` |
| 3 | `feature/03-readers` | R-01, R-02, R-03, R-13 a–d | `readers.py` |
| 4 | `feature/04-analyser` | R-06, R-07, R-08, R-13 (all-or-nothing), R-14 | `aggregation.py`, `analyser.py` |
| 5 | `feature/05-exporters` | R-09, R-10, R-11 (output folder) | `exporters.py` |
| 6 | `feature/06-cli` | R-05, R-12, R-13, R-14, R-15, R-16 | `cli.py`, end-to-end tests |
| 7 | `feature/07-docker-readme` | R-17, R-18, R-19 | `Dockerfile`, `.dockerignore`, `README.md` |
| 8 | `release/1.0.0` | all | version number, defect fixes only; tag `v1.0.0` |

### Step 0 — Approved inputs (humans)

- Commit `requirements.md`, `implementation-plan.md`, `AGENTS.md`, `docs/`, `acceptance/`, `evidence/`, `.gitignore` and `.gitattributes` on `develop`, then tag `spec-1.0`.
- Verify: `git show --stat spec-1.0` lists these files. `python acceptance/check_acceptance.py --local` runs and every example fails, because there is no application yet. This shows that our checks are able to fail.

### Step 1 — Skeleton and command-line options

- Build: `sales_analyser/__init__.py` (`__version__ = "1.0.0.dev0"`), `sales_analyser/__main__.py`, and `sales_analyser/cli.py` with `build_parser()` and `main()`. In this step `main()` only parses the options and returns 0. Add `requirements-dev.txt` with `pytest==9.2.0`, and the pytest configuration (`pyproject.toml`, section `[tool.pytest.ini_options]`, `testpaths = ["tests"]` and `pythonpath = ["."]`).
- Tests (`tests/test_cli_options.py`): valid option combinations are parsed; `--format` defaults to `both`; AE-15 a–c exit with code 2.
- Verify:
  ```
  python -m pip install -r requirements-dev.txt
  python -m pytest -q                                            → all tests pass
  python -m sales_analyser --help                                → usage lists INPUT, --output-dir, --format; exit 0
  python -m sales_analyser                                       → usage error; exit 2
  python -m sales_analyser a.csv --output-dir out --format xml   → usage error; exit 2
  ```

### Step 2 — Data model, errors and record validation

- Build: `models.py` and `errors.py` as in §3, and `validation.py` with `validate_record()`.
- Tests (`tests/test_validation.py`): one parametrised case per row of requirements §7.1, with CSV-style values (strings) and JSON-style values (`int`, `Decimal`, `str`, `bool`, `None`), including JSON numbers as `Decimal` (`Decimal('1.20')` valid, `Decimal('1.200')` and `Decimal('1E+3')` invalid); a `RawRecord` with `problem` set gives an `InvalidRecord` with that reason; product names are trimmed; `unit_price` is a `Decimal`.
- Verify: `python -m pytest -q`; count the cases against the rows of §7.1; `grep -rn "float" sales_analyser/` shows no money handled as `float`.

### Step 3 — Readers and reader factory

- Build: `readers.py` as in §3.
  - CSV: decode as UTF-8 accepting a BOM (`utf-8-sig`), parse with the `csv` module, strip header names, check the required columns, skip blank lines, location `line N`, `problem="wrong number of fields"`.
  - JSON: decode as UTF-8 accepting a BOM, parse numbers without creating binary floats (`json.loads(text, parse_float=Decimal)`), require a top-level array, location `record N`, `problem="not an object"` for elements that are not objects.
  - Map `OSError`, `UnicodeDecodeError` and `json.JSONDecodeError` to the error types in §3.
- Tests (`tests/test_readers.py`): a contract test parametrised over both readers (records in order, locations, file-level errors raised as our types); every row of requirements §7.2; reading `acceptance/inputs/sales_mixed.csv` returns 12 records with locations `line 2` to `line 13` and a `problem` only on `line 12`.
- Verify: `python -m pytest -q`; read `readers.py` and check that it contains no field validation.

### Step 4 — Aggregation and analyser

- Build: `aggregation.py` with `summarise()` and `analyser.py` with `SalesAnalyser`. The analyser reads all files first, then validates, then summarises; it returns the counts for R-12 and R-14 and never writes or prints.
- Tests: `tests/test_aggregation.py` — the AE-01, AE-03 (different prices) and AE-04 totals, written from the requirement values; the order `Marker, Notebook, Pen, pen`; zero records. `tests/test_analyser.py` — a fake `ReaderFactory` with an in-memory reader (no files) to check the counts, and that a failing second file raises before any result is returned.
- Verify: `python -m pytest -q`; `analyser.py` imports no concrete reader class.

### Step 5 — Exporters

- Build: `exporters.py` as in §3, including `prepare_output_dir()`.
- Tests (`tests/test_exporters.py`, using `tmp_path`): the AE-01 summaries (line endings may be `\n` or `\r\n`); quoting of `Stapler, heavy duty`; no BOM; money as JSON strings with two decimals; non-ASCII text written as UTF-8; folder created with its parents; existing files overwritten; `exporters_for("both")` returns the CSV exporter and then the JSON exporter.
- Verify: `python -m pytest -q`; open a generated `summary.json` and check that `"revenue": "17.50"` is a string.

### Step 6 — Command-line integration and end-to-end tests

- Build: complete `cli.main()`: run the analyser, print the `WARNING` lines (R-05, R-14), prepare the folder, export, print the report (R-12), turn `SalesAnalyserError` into an `ERROR …` line and exit code 1 (R-13), and keep the `argparse` exit code 2 (R-15).
- Tests (`tests/test_end_to_end.py`): call `main([...])` with `capsys` and `tmp_path` for AE-01 to AE-15, reading the files in `acceptance/inputs/` without modifying them.
- Verify: `python -m pytest -q`; `python acceptance/check_acceptance.py --local` reports PASS for AE-01 to AE-15 (AE-16 is skipped without Docker).

### Step 7 — Docker image and README

- Build: a `Dockerfile` that uses the instructions seen in class:
  - `FROM python:3.13-slim`, `LABEL description="Sales Analyser CLI"`, `WORKDIR /app`;
  - `ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1`;
  - `COPY requirements-dev.txt .` then `RUN pip install --no-cache-dir -r requirements-dev.txt`;
  - `COPY` the package, the tests, `acceptance/inputs/` (the end-to-end tests read it) and the pytest configuration;
  - `CMD ["python", "-m", "sales_analyser", "--help"]`;
  - no `EXPOSE`, because the tool opens no port.

  Also a `.dockerignore` that excludes `.git`, caches, `out/`, `acceptance/.runs/` and `evidence/`, and a `README.md` as required by R-19.
- Verify:
  ```
  docker build -t sales-analyser:1.0.0 .
  docker run --rm sales-analyser:1.0.0                                → help; exit 0
  docker run --rm sales-analyser:1.0.0 python -m pytest -q            → all tests pass
  python acceptance/check_acceptance.py --image sales-analyser:1.0.0  → every example PASS
  ```
  Then follow the README commands literally, as a new user would.

### Step 8 — Release 1.0.0

- Agent: create `release/1.0.0` from `develop`, set `__version__ = "1.0.0"`, rebuild the image and run the tests in Docker. Only defect fixes are allowed on this branch.
- Humans: run `check_acceptance.py --image sales-analyser:1.0.0`, inspect the code with the checklist in §4.11, try the README commands, and save the evidence.
- Agent, after `APPROVED release/1.0.0`: merge into `main` with `--no-ff`, create the annotated tag `v1.0.0` on `main`, and merge `release/1.0.0` back into `develop` with `--no-ff`.
- Verify: `git log --oneline --graph --decorate --all` shows the feature merges on `develop`, the release merge on `main` and the tag.

### Step 9 — TSV input (v1.1, `feature/09-tsv-input`)

- Humans: commit `requirements.md` v1.1 (R-20, AE-17), `implementation-plan.md` v1.1, `acceptance/inputs/sales_valid.tsv`, and the AE-17 check in `acceptance/check_acceptance.py` on `feature/09-tsv-input`, then tag `spec-1.1`.
- Agent: implement `TsvSalesReader(SalesReader)` and register `.tsv` in `default_reader_factory()` inside `readers.py` (following OCP §4.2 without changing `models.py`, `errors.py`, `validation.py`, `aggregation.py`, `analyser.py`, `exporters.py`, or `cli.py`), add unit/contract and AE-17 end-to-end tests, and update `README.md`.
- Verify:
  ```
  python -m pytest -q                                  → all tests pass
  python acceptance/check_acceptance.py --local        → AE-01 to AE-15 and AE-17 PASS
  git diff --stat spec-1.1...HEAD -- sales_analyser/   → only sales_analyser/readers.py changed
  ```

### Step 10 — Release 1.1.0 (`release/1.1.0`)

- Agent: create `release/1.1.0` from `develop`, set `__version__ = "1.1.0"`, rebuild `sales-analyser:1.1.0` and run the tests in Docker.
- Humans: run `check_acceptance.py --image sales-analyser:1.1.0` (`17 passed`) and record `git diff --stat v1.0.0 v1.1.0`.
- Agent, after `APPROVED release/1.1.0`: merge into `main` with `--no-ff`, tag `v1.1.0`, and merge `release/1.1.0` back into `develop` with `--no-ff`.

## 6. GitFlow conventions

| Item | Rule |
|---|---|
| `main` | Released versions only; each commit on it is a release (or hotfix) merge with a tag. |
| `develop` | Integration branch; receives `--no-ff` merges of feature and release branches. |
| `feature/NN-slug` | One per plan step, created from `develop`; merged back with `--no-ff` after approval. |
| `release/X.Y.Z` | Created from `develop` when all the steps of a version are merged; defect fixes only; merged into `main` and back into `develop`. |
| `hotfix/X.Y.Z` | Created from `main` only for a defect found in a released version; merged into `main` and `develop`. Not used otherwise. |
| Tags | Annotated: `spec-1.0` (approved inputs), `v1.0.0`; later `spec-1.1` and `v1.1.0`. |
| Commit messages | Conventional Commits with the step and requirement IDs, e.g. `feat(readers): add CSV reader (step 3, R-02)`. |
| Authors | The agent creates every commit, merge and tag with its own identity: `git -c user.name="Antigravity Agent" -c user.email="antigravity-agent@example.invalid" <command>`. Human commits use the human's own git identity. `git log --format="%h %an %s"` then shows who did what. |
| Review gate | A human reviews the diff, the test output and (from step 6) the acceptance checks, then writes `APPROVED <branch>` in the chat. Merge messages carry the trailer `Reviewed-by: <name>`. |
| Push | Only when a human asks. Nothing is force-pushed and no branch is deleted. |

In each session one of us drives the agent and the other reviews the diff before approving.

## 7. The later change (v1.1)

After `v1.0.0` we add one small requirement:

1. Humans create `feature/09-<slug>` from `develop` and commit `requirements.md` v1.1 (new requirement R-20 and example AE-17), this plan v1.1 (new step 9) and the AE-17 files in `acceptance/`; then tag `spec-1.1`.
2. The agent reads the revised inputs, lists ambiguities, implements step 9 with its tests on the same branch and asks for approval.
3. After approval: merge into `develop`, create `release/1.1.0`, run the acceptance checks in Docker, merge into `main` and tag `v1.1.0`.
4. We compare the `v1.0.0..v1.1.0` diff with §4.2: which existing files had to change, and why?

## 8. Verification strategy

| Level | Who | What | Type of evidence |
|---|---|---|---|
| Unit and end-to-end tests | The agent writes and runs them; we re-run them | `python -m pytest`, locally and in Docker | Tool result. The tests were written by the agent, so they are not independent. |
| Acceptance checks | Us, written before the implementation | `acceptance/check_acceptance.py` (AE-01 to AE-16) | Our own check |
| Code inspection | Us | Checklist §4.11; interfaces §3 compared with the code | Our own check |
| Agent statements | The agent | "All tests pass", "R-xx is implemented" | Agent claim; accepted only when a tool result backs it |

## 9. Traceability

| Requirement | Step(s) | Acceptance examples |
|---|---|---|
| R-01 | 3 | AE-03, AE-09 |
| R-02 | 3 | AE-01, AE-04, AE-06, AE-11 |
| R-03 | 3 | AE-02, AE-05, AE-10 |
| R-04 | 2 | AE-04, AE-05 |
| R-05 | 2, 6 | AE-04, AE-05 |
| R-06 | 2, 4 | AE-04 |
| R-07 | 4 | AE-01, AE-03 |
| R-08 | 4 | AE-03, AE-04 |
| R-09 | 5 | AE-01, AE-06 |
| R-10 | 5 | AE-01, AE-06, AE-07 |
| R-11 | 1, 5 | AE-08, AE-15 |
| R-12 | 6 | AE-01 to AE-08 |
| R-13 | 3, 4, 6 | AE-09 to AE-14 |
| R-14 | 4, 6 | AE-07 |
| R-15 | 1, 6 | AE-15 |
| R-16 | 6 | AE-09 to AE-15 |
| R-17 | all | AE-16 |
| R-18 | 7 | AE-16 |
| R-19 | 7 | review of the README |
| R-20 | 9 | AE-17 |

## 10. Revision history

| Version | Date | Change | Authors |
|---|---|---|---|
| 1.0 | 2026-12-12 | First approved version | Agents-Practice team |
| 1.0.1 | 2026-12-12 | Answers to the agent's step 0 questions: `SystemExit` in `main()`, order of file checks in the analyser, pytest pin and `pythonpath`, JSON `Decimal` cases (requirements §11) | Agents-Practice team, decisions prepared with Claude |
| 1.0.2 | 2026-12-12 | Upper limits for `quantity` and `unit_price`, checked in `validation.py` before any `Decimal` rounding (requirements §11, decision 11) | Agents-Practice team |
| 1.1 | 2026-12-13 | Added step 9 (`TsvSalesReader` in `readers.py`, `AE-17`) and step 10 (`release/1.1.0`) | Agents-Practice team (Marcos) |
