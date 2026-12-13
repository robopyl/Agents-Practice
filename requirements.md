# Sales Analyser — Requirements

| | |
|---|---|
| Version | 1.1 |
| Status | Approved input for the Agents Practice (HPI, Unit 3) |
| Authors and approvers | Agents-Practice team: Romaisa, Dayron, Marcos, Amanda, Ezequiel |
| Approved on | 2026-12-13 — git tags `spec-1.0`, `spec-1.0.1`, `spec-1.0.2` and `spec-1.1` |
| Implemented by | Antigravity CLI (coding agent), following `implementation-plan.md` v1.1 |

## 1. Purpose

Sales Analyser is a command-line tool that reads sales records from CSV and JSON files, validates every record, groups the valid sales by product and calculates the quantity sold and the revenue of each product. It writes the summary as CSV and/or JSON and reports which records were rejected and why.

## 2. Intended user

A small-shop owner or office assistant who downloads weekly sales exports (CSV or JSON) from a point-of-sale system and needs per-product totals without building a spreadsheet. The user can type one command in a terminal, or copy it from the README, but does not program. They need to trust the numbers: every rejected record must be reported with its location, and a file that cannot be read must stop the run instead of producing a partial summary.

## 3. Interface, language and commands

| Item | Decision |
|---|---|
| Interface | Command-line interface (CLI), run as a Python module |
| Language | Python 3.13 in Docker (base image `python:3.13-slim`); local runs need Python 3.11 or newer |
| Runtime dependencies | Python standard library only |
| Test framework | pytest, exact version pinned in `requirements-dev.txt` |
| Run (local) | `python -m sales_analyser INPUT [INPUT ...] --output-dir DIR [--format {csv,json,both}]` |
| Test (local) | `python -m pytest` |
| Build (Docker) | `docker build -t sales-analyser:1.0.0 .` |
| Run (Docker) | `docker run --rm -v "$(pwd)/acceptance/inputs:/data:ro" -v "$(pwd)/out:/out" sales-analyser:1.0.0 python -m sales_analyser /data/sales_valid.csv --output-dir /out` |
| Test (Docker) | `docker run --rm sales-analyser:1.0.0 python -m pytest` |
| Our acceptance checks | `python acceptance/check_acceptance.py --image sales-analyser:1.0.0` |

On Windows PowerShell, write `${PWD}` instead of `$(pwd)`. On macOS or Linux, use `python3` if `python` is not available.

## 4. Terms

- **Record**: one sale — one CSV line after the header, or one element of the JSON array.
- **Valid record**: a record whose `product`, `quantity` and `unit_price` all satisfy R-04.
- **Invalid record**: any other record. It is skipped and reported (R-05); the run continues.
- **File-level error**: a problem that prevents reading a whole file (R-13). The run stops and writes nothing.
- **Location**: `line N` for CSV (the header is line 1) or `record N` for JSON (the first element is record 1).

## 5. Functional requirements

**R-01 Input files.** The user passes one or more input file paths. Each file's format is chosen by its extension, ignoring letter case: `.csv` is read as CSV (R-02), `.json` as JSON (R-03), and `.tsv` as TSV (R-20). All files of one run are combined into one summary.

**R-02 CSV input.** A CSV input file:
- is UTF-8 text; a byte-order mark (BOM) at the start is allowed and ignored;
- uses `,` as delimiter and `"` for quoting (RFC 4180), so `"Stapler, heavy duty"` is one value;
- has a header on its first line containing the columns `product`, `quantity` and `unit_price` (names are compared after removing surrounding spaces; letter case must match), in any order; other columns are allowed and ignored;
- has one record on each following non-blank line; blank lines (empty, or containing only spaces) are ignored and are not records.

A line whose number of fields differs from the number of header columns is an invalid record with the reason "wrong number of fields".

**R-03 JSON input.** A JSON input file is UTF-8 text (a BOM is allowed and ignored) whose top-level value is an array. Each element is one record and must be an object with the keys `product`, `quantity` and `unit_price`; other keys are ignored. An element that is not an object is an invalid record with the reason "not an object". An empty array is a valid file with no records.

**R-04 Record validation.** A record is valid only if all three fields are valid. The tables in §7 are part of this requirement.
- `product`: text. After removing leading and trailing whitespace it has at least one character. In JSON it must be a string.
- `quantity`: a whole number from 1 to 1000000, written with digits only; spaces around a text value are ignored. In JSON it is an integer number (`3`) or a string of digits (`"3"`); booleans, numbers written with a decimal point (`2.5`, `2.0`), `null` and other types are invalid.
- `unit_price`: an amount from 0 to 999999.99, written as digits with an optional decimal point followed by one or two digits (`3`, `0.5`, `1.20`); spaces around a text value are ignored. In JSON it is a number or a string of that form; booleans, `null` and other types are invalid. Signs, currency symbols, thousands separators, decimal commas and exponents (`1e3`) are invalid. A JSON number is judged by its exact decimal value: at most two decimal places (`1.200` and `2.255` are invalid) and no positive exponent (`1e3` is invalid); other exponent forms such as `1.5e-1` are out of scope.

A missing field (CSV) or missing key (JSON) makes the record invalid. A value above the upper limit makes the record invalid and never causes a crash; the limits keep every calculation exact.

**R-05 Reporting invalid records.** Invalid records are skipped and contribute to no total. For each one, the tool writes one line to standard error:

```
WARNING <file> line <N>: <reason>        (CSV)
WARNING <file> record <N>: <reason>      (JSON)
```

`<file>` is the path as given on the command line. `<reason>` names the invalid field (`product`, `quantity` or `unit_price`) and what is wrong with it; if several fields are invalid, naming the first one in that order is enough. For the structural problems in R-02 and R-03, the reason contains "wrong number of fields" or "not an object". Processing then continues with the next record.

**R-06 Grouping.** Valid records are grouped by product name after removing leading and trailing whitespace. Comparison is exact and case-sensitive: `" Pen "` and `"Pen"` are the same product; `"pen"` and `"Pen"` are different products.

**R-07 Calculations.** For each product, quantity is the sum of the quantities of its records, and revenue is the sum of `quantity × unit_price` over its records (the same product may be sold at different prices). The totals are the sum of all product quantities and the sum of all product revenues. Money is calculated with exact decimal arithmetic, never binary floating point, and shown with exactly two decimals, e.g. `15.60` or `0.00`.

**R-08 Order.** Products are listed in ascending order of their names by Unicode code point (Python's default string order), so uppercase letters come before lowercase: `Marker`, `Notebook`, `Pen`, `pen`.

**R-09 CSV summary.** `summary.csv` is UTF-8 without BOM, with the header `product,quantity,revenue` and one row per product in R-08 order. Revenue has two decimals. Values are quoted when CSV requires it, e.g. a name that contains a comma. There is no totals row.

**R-10 JSON summary.** `summary.json` is a UTF-8 JSON object with exactly these keys:

```
{
  "products": [ {"product": <string>, "quantity": <integer>, "revenue": <money string>}, ... ],
  "totals":   {"quantity": <integer>, "revenue": <money string>},
  "records":  {"read": <integer>, "valid": <integer>, "invalid": <integer>}
}
```

Products are in R-08 order. Money values are JSON strings with exactly two decimals (e.g. `"17.50"`) so they keep their exact decimal form; quantities and counts are JSON integers. `records.read` counts all records, valid and invalid, but not the CSV header or blank lines. Non-ASCII characters are written as UTF-8 characters, not as `\u` escapes. Indentation and key order are not significant.

**R-11 Command-line options.**

```
python -m sales_analyser INPUT [INPUT ...] --output-dir DIR [--format {csv,json,both}]
```

- `INPUT`: one or more input files (R-01).
- `--output-dir DIR` (required): folder for the summaries. It is created, with any missing parent folders, if it does not exist. Existing summary files are overwritten when the run succeeds.
- `--format`: `csv` writes only `summary.csv`, `json` writes only `summary.json`, `both` (the default) writes both. Other files in the folder, including a summary of the other format left by an earlier run, are not touched.
- `--help`: prints the usage and exits with code 0.

**R-12 Console report.** On success, the tool prints to standard output:

```
Read <R> records from <F> file(s): <V> valid, <I> invalid.
Wrote <path of summary.csv>
Wrote <path of summary.json>
```

with one `Wrote` line per file written, and exits with code 0, also when some records were invalid. Each path is printed as the operating system writes it (for example `out\ae01\summary.csv` on Windows).

**R-13 File-level errors.** The run stops with exit code 1, prints a line `ERROR <file>: <reason>` to standard error, and creates or changes no summary file when any input file:

- a) does not exist or cannot be read (for example, it is a folder);
- b) has an unsupported extension — the reason names the extension and the supported ones (`.csv`, `.json`, `.tsv`);
- c) is not valid UTF-8 — the reason says so;
- d) is malformed: an empty CSV file, a CSV header without one or more required columns (the reason lists the missing columns) or that names a required column more than once, CSV text that the `csv` module cannot parse (for example a NUL character), invalid JSON syntax, or a JSON top-level value that is not an array.

The checks run in that order for each file: a path that does not exist or is a folder is reported as a), whatever its extension; a file without extension is reported as b) with the extension `(no extension)`.

All input files are read and checked before any summary is written, and the output folder is created only after every input file has been read successfully. If one of several files fails, nothing is written (all-or-nothing) and existing files in the output folder stay as they were. If the output folder cannot be created or written, the tool prints `ERROR <path>: <reason>` and exits with code 1.

**R-14 No valid records.** If the inputs contain no valid records (for example a CSV with only its header, or an empty JSON array), the tool still writes the summaries (no product rows; totals `0` and `"0.00"`), prints `WARNING no valid records` to standard error and exits with code 0. If some records were invalid and none was valid, the `WARNING` lines of R-05 come first and `WARNING no valid records` last.

**R-15 Usage errors.** If no input is given, `--output-dir` is missing, or an option or value is unknown (e.g. `--format xml`), the tool prints a usage message to standard error and exits with code 2 (standard `argparse` behaviour).

**R-16 No tracebacks for expected errors.** The situations in R-05 and R-13 to R-15 produce only the short messages described there, never a Python traceback. Unexpected internal errors are not hidden.

**R-20 TSV input (v1.1).** A TSV input file (`.tsv`) follows the same rules as CSV (R-02), except that it uses the tab character (`\t`) as field delimiter instead of `,`. Unquoted commas inside a field (such as `Stapler, heavy duty`) are part of the field value. RFC 4180 `"` quoting is supported, header names are trimmed and required (`product`, `quantity`, `unit_price`), extra columns are ignored, blank lines (empty or spaces-only) are ignored, locations use `line N`, and a row with a wrong field count is reported as `"wrong number of fields"`.

## 6. Delivery requirements

**R-17 Automated tests.** pytest tests cover R-01 to R-16, including every row of the tables in §7 and the acceptance examples AE-01 to AE-15. They pass with `python -m pytest`, locally and inside the Docker image. Expected values in the tests come from this document, not from running the code.

**R-18 Docker image.** A `Dockerfile` at the repository root builds the image `sales-analyser:<version>` from `python:3.13-slim`, containing the application and its tests. The build, run and test commands in §3 work as written. Running the image without a command (`docker run --rm sales-analyser:1.0.0`) prints the help. The application opens no network port.

**R-19 README.** `README.md` explains the purpose, prerequisites, input and output formats (with a short example) and exit codes. It gives the exact commands to install the test dependency, run the tool and run the tests, both locally and in Docker (bash and PowerShell variants), and explains how to run our acceptance checks (`acceptance/README.md`).

## 7. Valid and invalid inputs

### 7.1 Field values (R-04)

| Field | Value in the file | Valid? | Result or reason |
|---|---|---|---|
| product | `Pen` | yes | `Pen` |
| product | `Pen` with spaces before and after it | yes | `Pen`, the same product as above |
| product | `"Stapler, heavy duty"` (CSV, quoted) | yes | `Stapler, heavy duty` |
| product | `Bolígrafo` | yes | non-ASCII text is allowed |
| product | empty, or only spaces | no | product is empty |
| product | JSON `42` (a number) | no | product must be text |
| quantity | `3`, `03`, or `3` with spaces around it | yes | 3 |
| quantity | JSON `3`, JSON `"3"` | yes | 3 |
| quantity | `0`, `-2` | no | must be a whole number of at least 1 |
| quantity | `1000000` | yes | 1000000 |
| quantity | `1000001`, a number with 40 digits | no | must be at most 1000000 |
| quantity | `2.5`, JSON `2.0` | no | must be a whole number without decimal point |
| quantity | `abc`, empty | no | not a whole number |
| quantity | JSON `true`, JSON `null` | no | not a whole number |
| unit_price | `1.20`, `7.95`, `0.5`, `3`, `0`, `03.50` | yes | 1.20, 7.95, 0.50, 3.00, 0.00, 3.50 |
| unit_price | JSON `1.20`, JSON `"1.20"` | yes | 1.20 |
| unit_price | JSON `1.200`, JSON `1e3` | no | more than two decimals; exponent not allowed |
| unit_price | `-7.95` | no | must be at least 0 |
| unit_price | `+1.20`, `-0` | no | not a plain decimal amount (signs are not allowed) |
| unit_price | `999999.99` | yes | 999999.99 |
| unit_price | `1000000.00`, an amount with 31 digits (text or JSON number) | no | must be at most 999999.99 |
| unit_price | `2.255` | no | more than two decimals |
| unit_price | `"1,20"` (decimal comma) | no | not a plain decimal amount |
| unit_price | `€1.20`, `1e3`, `abc`, empty | no | not a plain decimal amount |
| unit_price | JSON `true`, JSON `null` | no | not a plain decimal amount |
| any | field or key missing | no | `<field> is missing`, naming the field, e.g. `unit_price is missing` |

### 7.2 Files (R-01 to R-03, R-13)

| Situation | Valid? | Result |
|---|---|---|
| `sales.csv`, `SALES.CSV`, `sales.json`, `sales.tsv`, `SALES.TSV` | yes | read as CSV, CSV, JSON, TSV and TSV |
| UTF-8 file with or without BOM | yes | read normally |
| CSV header with the three columns in any order, plus extra columns such as `date` | yes | extra columns ignored |
| CSV with only the header line; JSON `[]` | yes | no records, see R-14 |
| `sales.xml`, `sales.txt`, a file without extension | no | ERROR unsupported format, exit 1 |
| A path that does not exist, or a folder | no | ERROR cannot read, exit 1 |
| Text saved as Windows-1252/Latin-1 with accents (e.g. `Bolígrafo`) | no | ERROR not valid UTF-8, exit 1 |
| Empty CSV file (0 bytes) | no | ERROR malformed, no header, exit 1 |
| CSV header without `quantity` or `unit_price`, e.g. a semicolon-delimited export `product;quantity;unit_price` | no | ERROR missing columns, exit 1 |
| Truncated or otherwise invalid JSON | no | ERROR invalid JSON, exit 1 |
| JSON whose top-level value is an object, not an array | no | ERROR malformed, exit 1 |

## 8. Persistence

The tool keeps no state between runs and uses no database. Its only outputs are the summary files in `--output-dir` and the console messages. When it runs in Docker, `--output-dir` must be inside a bind-mounted host folder (e.g. `-v "$(pwd)/out:/out"` with `--output-dir /out`), so that the summaries remain on the host after the container, started with `--rm`, has been removed (AE-16).

## 9. Acceptance examples

All input files are in `acceptance/inputs/` and the expected summaries in `acceptance/expected/`. Commands are shown for a local run from the repository root; `acceptance/check_acceptance.py` runs the same examples inside Docker. "No summaries" means that afterwards the output folder contains neither `summary.csv` nor `summary.json`.

### AE-01 Valid CSV file — R-01, R-02, R-06 to R-10, R-12

Input `sales_valid.csv`:

```
product,quantity,unit_price
Pen,10,1.20
Notebook,2,3.50
Pen,3,1.20
"Stapler, heavy duty",1,7.95
Notebook,3,3.50
```

Command: `python -m sales_analyser acceptance/inputs/sales_valid.csv --output-dir out/ae01`

Expected: exit code 0; standard output contains `Read 5 records from 1 file(s): 5 valid, 0 invalid.` and two `Wrote` lines; no `WARNING` lines.

`summary.csv`:

```
product,quantity,revenue
Notebook,5,17.50
Pen,13,15.60
"Stapler, heavy duty",1,7.95
```

`summary.json`:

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

### AE-02 Valid JSON file — R-03, R-07 to R-10

Input `sales_valid.json`, the same five sales as AE-01:

```json
[
  {"product": "Pen", "quantity": 10, "unit_price": 1.20},
  {"product": "Notebook", "quantity": 2, "unit_price": 3.50},
  {"product": "Pen", "quantity": 3, "unit_price": 1.20},
  {"product": "Stapler, heavy duty", "quantity": 1, "unit_price": 7.95},
  {"product": "Notebook", "quantity": 3, "unit_price": 3.50}
]
```

Command: `python -m sales_analyser acceptance/inputs/sales_valid.json --output-dir out/ae02`

Expected: exactly the same report line and summaries as AE-01.

### AE-03 Several files and different prices — R-01, R-07, R-08

Inputs `sales_valid.csv` and `sales_extra.json`:

```json
[
  {"product": "Pen", "quantity": 5, "unit_price": 1.00},
  {"product": "Marker", "quantity": 4, "unit_price": 2.25}
]
```

Command: `python -m sales_analyser acceptance/inputs/sales_valid.csv acceptance/inputs/sales_extra.json --output-dir out/ae03`

Expected: exit code 0; `Read 7 records from 2 file(s): 7 valid, 0 invalid.`

`summary.csv`:

```
product,quantity,revenue
Marker,4,9.00
Notebook,5,17.50
Pen,18,20.60
"Stapler, heavy duty",1,7.95
```

`summary.json`: the same products, totals quantity `28` and revenue `"55.05"`, records read 7, valid 7, invalid 0. Pen is 13 × 1.20 + 5 × 1.00 = 20.60, not 18 × 1.20.

### AE-04 CSV with invalid records — R-02, R-04 to R-08

Input `sales_mixed.csv` (line numbers are shown here for reference; they are not in the file):

```
 1  product,quantity,unit_price,date
 2  Pen,10,1.20,2026-11-02
 3   Pen ,2,1.20,2026-11-02
 4  pen,1,1.20,2026-11-03
 5  Notebook,0,3.50,2026-11-03
 6  ,4,2.00,2026-11-04
 7  Stapler,1,-7.95,2026-11-04
 8  Marker,2.5,2.25,2026-11-05
 9  Marker,2,2.255,2026-11-05
10  Marker,2,2.25,2026-11-06
11  Eraser,3,abc,2026-11-06
12  Notebook,2
13  Notebook,1,3.50,
```

Command: `python -m sales_analyser acceptance/inputs/sales_mixed.csv --output-dir out/ae04`

Expected: exit code 0; `Read 12 records from 1 file(s): 5 valid, 7 invalid.`; exactly 7 `WARNING` lines:

| Line | The reason names |
|---|---|
| 5 | `quantity` (0 is not at least 1) |
| 6 | `product` (empty) |
| 7 | `unit_price` (negative) |
| 8 | `quantity` (2.5 is not whole) |
| 9 | `unit_price` (three decimals) |
| 11 | `unit_price` (not a number) |
| 12 | wrong number of fields |

`summary.csv`:

```
product,quantity,revenue
Marker,2,4.50
Notebook,1,3.50
Pen,12,14.40
pen,1,1.20
```

`summary.json`: the same products, totals quantity `16` and revenue `"23.60"`, records read 12, valid 5, invalid 7.

### AE-05 JSON with invalid records — R-03 to R-05

Input `sales_mixed.json`:

```json
[
  {"product": "Pen", "quantity": 2, "unit_price": 1.20},
  {"product": "Pen", "quantity": "3", "unit_price": "1.20"},
  {"product": "Pen", "quantity": true, "unit_price": 1.20},
  {"product": "Notebook", "quantity": 1, "unit_price": null},
  {"product": 42, "quantity": 1, "unit_price": 1.00},
  {"product": "Marker", "quantity": 3},
  "Pen,1,1.20",
  {"product": "Stapler", "quantity": 1, "unit_price": 7.95, "note": "gift wrap"},
  {"product": "Marker", "quantity": 2.0, "unit_price": 2.25},
  {"product": "   ", "quantity": 1, "unit_price": 1.00}
]
```

Command: `python -m sales_analyser acceptance/inputs/sales_mixed.json --output-dir out/ae05`

Expected: exit code 0; `Read 10 records from 1 file(s): 3 valid, 7 invalid.`; exactly 7 `WARNING` lines, for record 3 (`quantity`), 4 (`unit_price`), 5 (`product`), 6 (`unit_price`), 7 (not an object), 9 (`quantity`) and 10 (`product`).

`summary.csv`:

```
product,quantity,revenue
Pen,5,6.00
Stapler,1,7.95
```

`summary.json`: the same products, totals quantity `6` and revenue `"13.95"`, records read 10, valid 3, invalid 7.

### AE-06 UTF-8 with BOM and accents — R-02, R-09, R-10

Input `sales_bom.csv`, saved as UTF-8 with BOM (as Excel's "CSV UTF-8" option does):

```
product,quantity,unit_price
Bolígrafo,2,0.85
Cuaderno,1,2.40
```

Command: `python -m sales_analyser acceptance/inputs/sales_bom.csv --output-dir out/ae06`

Expected: exit code 0; `Read 2 records from 1 file(s): 2 valid, 0 invalid.`

`summary.csv` (without BOM):

```
product,quantity,revenue
Bolígrafo,2,1.70
Cuaderno,1,2.40
```

`summary.json`: the same products, totals quantity `3` and revenue `"4.10"`, records read 2, valid 2, invalid 0; the file contains the text `Bolígrafo`, not the escaped form `Bol\u00edgrafo`.

### AE-07 No records — R-14

Input `header_only.csv`, which contains only the line `product,quantity,unit_price`.

Command: `python -m sales_analyser acceptance/inputs/header_only.csv --output-dir out/ae07`

Expected: exit code 0; `Read 0 records from 1 file(s): 0 valid, 0 invalid.`; standard error contains `WARNING no valid records`; `summary.csv` contains only the header line; `summary.json` is:

```json
{"products": [], "totals": {"quantity": 0, "revenue": "0.00"}, "records": {"read": 0, "valid": 0, "invalid": 0}}
```

### AE-08 Choosing the output format — R-11

Commands:
- `python -m sales_analyser acceptance/inputs/sales_valid.csv --output-dir out/ae08-csv --format csv`
- `python -m sales_analyser acceptance/inputs/sales_valid.csv --output-dir out/ae08-json --format json`

Expected: exit code 0 for both; `out/ae08-csv` contains only `summary.csv` and `out/ae08-json` only `summary.json`, each with the AE-01 content; one `Wrote` line per run.

### AE-09 Unsupported format — R-13 b

Command: `python -m sales_analyser acceptance/inputs/sales.xml --output-dir out/ae09`

Expected: exit code 1; an `ERROR` line naming `sales.xml`, the extension `.xml` and the supported extensions `.csv` and `.json`; no summaries.

### AE-10 Malformed JSON — R-13 d

Two runs:
- a) `malformed.json` — the array is never closed;
- b) `not_a_list.json` — the top-level value is a single object.

Commands: `python -m sales_analyser acceptance/inputs/malformed.json --output-dir out/ae10a` and the same with `not_a_list.json` and `out/ae10b`.

Expected for each: exit code 1; an `ERROR` line naming the file; no summaries.

### AE-11 CSV without the required columns — R-13 d

Input `semicolon.csv`, a semicolon-delimited export, so its header is a single column:

```
product;quantity;unit_price
Pen;1;1,20
```

Command: `python -m sales_analyser acceptance/inputs/semicolon.csv --output-dir out/ae11`

Expected: exit code 1; an `ERROR` line naming the file and listing the missing columns, including `quantity` and `unit_price`; no summaries.

### AE-12 File not in UTF-8 — R-13 c

Input `latin1.csv`: the same content as `sales_bom.csv` but saved in Windows-1252, without BOM, so `í` is the single byte `0xED`.

Command: `python -m sales_analyser acceptance/inputs/latin1.csv --output-dir out/ae12`

Expected: exit code 1; an `ERROR` line naming the file and mentioning UTF-8; no summaries; no traceback.

### AE-13 Missing input file — R-13 a

Command: `python -m sales_analyser acceptance/inputs/does_not_exist.csv --output-dir out/ae13`

Expected: exit code 1; an `ERROR` line naming `does_not_exist.csv`; no summaries; no traceback.

### AE-14 All-or-nothing with several files — R-13

Before the run, `out/ae14/summary.csv` exists and contains the single line `sentinel`.

Command: `python -m sales_analyser acceptance/inputs/sales_valid.csv acceptance/inputs/malformed.json --output-dir out/ae14`

Expected: exit code 1; an `ERROR` line naming `malformed.json`; `out/ae14/summary.csv` still contains only `sentinel`; no `summary.json` is created.

### AE-15 Usage errors — R-15

Three runs:
- a) `python -m sales_analyser` (no arguments);
- b) `python -m sales_analyser acceptance/inputs/sales_valid.csv --output-dir out/ae15 --format xml`;
- c) `python -m sales_analyser acceptance/inputs/sales_valid.csv` (no `--output-dir`).

Expected for each: exit code 2; standard error contains `usage`.

### AE-16 Docker — R-17, R-18 and §8

1. `docker build -t sales-analyser:1.0.0 .` succeeds.
2. `docker run --rm sales-analyser:1.0.0` prints the help (it contains `usage`) and exits with code 0.
3. `docker run --rm sales-analyser:1.0.0 python -m pytest` exits with code 0 and reports that all tests passed.
4. AE-01 run in a container started with `--rm` and `-v "$(pwd)/out:/out"` leaves `summary.csv` and `summary.json`, with the AE-01 content, in `out/` on the host after the container has been removed.

### AE-17 Valid TSV file (v1.1) — R-01, R-20

Input `sales_valid.tsv` (tab-separated, with unquoted `Stapler, heavy duty`):

```
product	quantity	unit_price
Pen	10	1.20
Notebook	2	3.50
Pen	3	1.20
Stapler, heavy duty	1	7.95
Notebook	3	3.50
```

Command: `python -m sales_analyser acceptance/inputs/sales_valid.tsv --output-dir out/ae17`

Expected: exit code 0; standard output contains `Read 5 records from 1 file(s): 5 valid, 0 invalid.` and two `Wrote` lines; no `WARNING` lines; `summary.csv` and `summary.json` match AE-01 exactly.

## 10. Scope exclusions (v1.0 / v1.1)

- No graphical or web interface, no database, no state kept between runs.
- No dates or periods: extra columns such as `date` are ignored; there is no filtering by date.
- One currency without symbols; no taxes, discounts, refunds (negative quantities) or currency conversion.
- No other formats: semicolon-delimited CSV, decimal commas, Excel (`.xlsx`) and XML are not supported, nor encodings other than UTF-8.
- No product-name normalisation beyond trimming surrounding spaces: no case folding and no fuzzy matching.
- No detection of duplicate records within or across files; a file given twice is counted twice.
- Files are loaded into memory; the tool is meant for exports of up to about 100 000 records. There is no performance target.
- For CSV records that contain quoted line breaks, the reported line number may be any line of that record.
- If writing the second summary file fails after the first one was written, the first file is not rolled back.

## 11. Open questions and decisions

Ambiguities raised by the coding agent or by the team, and the decision taken, are recorded here in later revisions.

| # | Raised by | Question | Decision | Revision |
|---|---|---|---|---|
| 1 | Agent, step 0 | JSON numbers are parsed as `Decimal`: how to treat `1.5e-1`, `1e3` and `1.200`? | Judge the decimal value: at most two decimals and no positive exponent, so `1e3` and `1.200` are invalid; other exponent forms are out of scope (R-04). | 1.0.1 |
| 2 | Agent, step 0 | `unit_price` strings such as `03.50`, `+1.20` and `-0`? | `03.50` is valid (3.50). Signs are invalid with the reason "not a plain decimal amount"; negative values keep "must be at least 0" (§7.1). | 1.0.1 |
| 3 | Agent, step 0 | §7.1 said "the field is missing", but R-05 asks to name the field. | The reason is `<field> is missing`, e.g. `unit_price is missing` (§7.1). | 1.0.1 |
| 4 | Agent, step 0 | Duplicate header names, a blank first line, a BOM-only or blank-only CSV, `csv.Error`? | Malformed file, exit 1 (R-13 d). Lines with only spaces or tabs after the header are ignored (R-02). | 1.0.1 |
| 5 | Agent, step 0 | A folder, or a missing file with a bad extension: R-13 a or b? Files without extension? | Existence first (a), then extension (b); a file without extension is reported as `(no extension)` (R-13). | 1.0.1 |
| 6 | Agent, step 0 | Path style in the `Wrote` lines; may the output folder be created when an input fails? | Paths as the operating system writes them; the folder is created only after every input was read (R-12, R-13). | 1.0.1 |
| 7 | Agent, step 0 | All records invalid: per-record warnings and also "no valid records"? | Both: the R-05 lines first, then `WARNING no valid records` (R-14). | 1.0.1 |
| 8 | Agent, step 0 | AE-06 said "not `Bolígrafo`" with the same word twice. | Typo fixed: the second form is the escape `Bol\u00edgrafo` (AE-06). | 1.0.1 |
| 9 | Agent, step 0 | `main()` returns an int, but argparse raises `SystemExit`. | `main()` catches the `SystemExit` raised by argparse and returns its code (plan §3). | 1.0.1 |
| 10 | Agent, step 0 | Exact pytest pin, and `pythonpath` in `pyproject.toml`? | `pytest==9.2.0` and `pythonpath = ["."]` (plan §2 and step 1). | 1.0.1 |
| 11 | Our review, step 2 | A `unit_price` with more than 28 significant digits made validation raise `decimal.InvalidOperation` (a traceback), and a `quantity` with 40 digits was accepted, which would make revenue inexact. | Upper limits: `quantity` at most 1000000 and `unit_price` at most 999999.99; larger values are invalid records (R-04, §7.1). | 1.0.2 |

## 12. Revision history

| Version | Date | Change | Authors |
|---|---|---|---|
| 1.0 | 2026-12-12 | First approved version | Agents-Practice team |
| 1.0.1 | 2026-12-12 | Answers to the agent's step 0 questions (§11): JSON numbers, signs and leading zeros, missing-field reason, CSV header and parse errors, order of file checks, `Wrote` paths and output folder timing, warnings when no record is valid, AE-06 typo | Agents-Practice team, decisions prepared with Claude |
| 1.0.2 | 2026-12-12 | Upper limits for `quantity` and `unit_price` (§11, decision 11) | Agents-Practice team, found in the step 2 review prepared with Claude |
| 1.1 | 2026-12-13 | Added TSV input support: R-20, `.tsv` in R-01/R-13 b/§7.2, and AE-17 | Agents-Practice team (Marcos) |
