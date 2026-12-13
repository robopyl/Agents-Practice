# Sales Analyser

A Python standard-library command-line tool that reads weekly sales exports, validates every record, aggregates quantities and revenues per product using exact `Decimal` arithmetic, and writes `summary.csv` and/or `summary.json` along with clear per-record warnings.

## Prerequisites

Choose one of the two supported ways to run the tool:

- **Local Python**: Python **3.11 or newer**, plus `pytest` (`requirements-dev.txt`) to run the test suite.
- **Docker**: Docker Desktop / Docker Engine (uses the official `python:3.13-slim` base image; opens no network port).

## Input and output formats

### Supported inputs

Input format is chosen by file extension (case-insensitive):

- **CSV (`.csv`)**: UTF-8 (with or without BOM), `,` delimiter, RFC 4180 `"` quoting, header row containing `product`, `quantity`, and `unit_price` in any order (extra columns ignored, blank lines skipped).
- **JSON (`.json`)**: UTF-8 (with or without BOM), top-level JSON array of objects containing `product`, `quantity`, and `unit_price` (extra keys ignored).
- **TSV (`.tsv`)**: UTF-8 (with or without BOM), tab (`\t`) delimiter, RFC 4180 `"` quoting (unquoted commas are allowed in field values), same required header columns and blank-line rules as CSV.

Validation rules per record:
- `product`: non-empty text after trimming surrounding whitespace (case-sensitive grouping).
- `quantity`: whole number from `1` to `1000000` (booleans and decimals like `2.0` are rejected).
- `unit_price`: decimal amount from `0` to `999999.99` with at most two decimal places (no signs, currency symbols, decimal commas, or exponents).

### Output files (`--output-dir DIR`)

For an input `sales_valid.csv`:

```csv
product,quantity,unit_price
Pen,10,1.20
Notebook,2,3.50
Pen,3,1.20
"Stapler, heavy duty",1,7.95
Notebook,3,3.50
```

Running the tool produces:

- `summary.csv` (UTF-8 without BOM, sorted by product Unicode code point, no totals row):
  ```csv
  product,quantity,revenue
  Notebook,5,17.50
  Pen,13,15.60
  "Stapler, heavy duty",1,7.95
  ```
- `summary.json` (UTF-8 without BOM, unescaped non-ASCII text, monetary amounts as 2-decimal strings):
  ```json
  {
    "products": [
      {"product": "Notebook", "quantity": 5, "revenue": "17.50"},
      {"product": "Pen", "quantity": 13, "revenue": "15.60"},
      {"product": "Stapler, heavy duty", "quantity": 1, "revenue": "7.95"}
    ],
    "totals": {"quantity": 19, "revenue": "41.05"},
    "records": {"read": 5, "valid": 5, "invalid": 0}
  }
  ```

Console output on success:
- **stdout**: `Read <R> records from <F> file(s): <V> valid, <I> invalid.` and one `Wrote <path>` line per generated file.
- **stderr**: one `WARNING <file> line <N>: <reason>` (or `record <N>`) per rejected record, and `WARNING no valid records` when zero records are valid.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Success (including when some or all records were invalid and skipped with `WARNING` lines) |
| `1` | File-level or output error (`ERROR <path>: <reason>` on stderr; no summary files written) |
| `2` | Command-line usage error (missing `INPUT` or `--output-dir`, unknown flag, invalid `--format`) |

## Running locally

Install the test dependency:

```bash
python -m pip install -r requirements-dev.txt
```

Run the tool:

```bash
python -m sales_analyser acceptance/inputs/sales_valid.csv --output-dir out/ae01
```

Optional `--format` flag (`csv`, `json`, or `both`, default `both`):

```bash
python -m sales_analyser acceptance/inputs/sales_valid.csv --output-dir out/ae08-csv --format csv
```

Run the automated test suite:

```bash
python -m pytest
```

## Running with Docker

Build the image:

```bash
docker build -t sales-analyser:1.1.0 .
```

Show CLI help (default container command):

```bash
docker run --rm sales-analyser:1.1.0
```

Run the automated tests inside the container:

```bash
docker run --rm sales-analyser:1.1.0 python -m pytest
```

Run the analyser on local files and keep outputs on the host:

- **Bash (Linux / macOS / Git Bash)**:
  ```bash
  docker run --rm -v "$(pwd)/acceptance/inputs:/data:ro" -v "$(pwd)/out:/out" sales-analyser:1.1.0 python -m sales_analyser /data/sales_valid.csv --output-dir /out
  ```
- **Windows PowerShell**:
  ```powershell
  docker run --rm -v "${PWD}/acceptance/inputs:/data:ro" -v "${PWD}/out:/out" sales-analyser:1.1.0 python -m sales_analyser /data/sales_valid.csv --output-dir /out
  ```

## Acceptance checks

The team's acceptance suite (`acceptance/README.md`) verifies AE-01 to AE-17 independently of the unit tests:

```bash
python acceptance/check_acceptance.py --local
python acceptance/check_acceptance.py --image sales-analyser:1.1.0
```
