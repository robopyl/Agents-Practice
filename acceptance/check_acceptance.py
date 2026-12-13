#!/usr/bin/env python3
"""Our own acceptance checks for the Sales Analyser (requirements.md §9).

Written by the team from the requirements, before the implementation existed.
The coding agent must not modify this file (AGENTS.md §1).

Run from the repository root:

    python acceptance/check_acceptance.py --local
    python acceptance/check_acceptance.py --image sales-analyser:1.0.0

Options:
    --only AE-04,AE-05                         run only some examples
    --report evidence/acceptance/v1.0.0.txt    also save the report to a file

Exit code: 0 when every example passes (skipped ones allowed), 1 otherwise.
Only the Python standard library is used.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import difflib
import io
import json
import os
import platform
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUTS = ROOT / "acceptance" / "inputs"
EXPECTED = ROOT / "acceptance" / "expected"
RUNS = ROOT / "acceptance" / ".runs"

SUMMARIES = ("summary.csv", "summary.json")
BOM = b"\xef\xbb\xbf"
WARNING_RE = re.compile(r"^WARNING (?P<file>.+?) (?P<kind>line|record) (?P<n>\d+): (?P<reason>.+)$")


# --------------------------------------------------------------------------- running the application

@dataclass
class Run:
    command: list[str]
    exit_code: int
    stdout: str
    stderr: str

    def out_lines(self) -> list[str]:
        return [line.rstrip("\r") for line in self.stdout.splitlines()]

    def err_lines(self) -> list[str]:
        return [line.rstrip("\r") for line in self.stderr.splitlines()]


def execute(command: list[str], cwd: Path | None = None, env: dict | None = None, timeout: int = 300) -> Run:
    try:
        done = subprocess.run(command, cwd=cwd, env=env, capture_output=True, timeout=timeout)
    except FileNotFoundError as exc:
        return Run(command, 127, "", f"cannot start {command[0]}: {exc}")
    except subprocess.TimeoutExpired:
        return Run(command, 124, "", f"timed out after {timeout} s")
    return Run(command, done.returncode,
               done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace"))


class LocalRunner:
    """Runs `python -m sales_analyser` with this interpreter, from the repository root."""

    label = "local"

    def __init__(self, run_dir: Path) -> None:
        self.run_dir = run_dir

    def app(self, args: list[str]) -> Run:
        command = [sys.executable, "-m", "sales_analyser", *(self._map(a) for a in args)]
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        return execute(command, cwd=ROOT, env=env)

    def _map(self, arg: str) -> str:
        if arg.startswith("IN:"):
            return (INPUTS / arg[3:]).relative_to(ROOT).as_posix()
        if arg.startswith("OUT:"):
            return (self.run_dir / arg[4:]).relative_to(ROOT).as_posix()
        return arg


class DockerRunner:
    """Runs the application inside a new container (--rm) of the given image.

    acceptance/inputs is mounted read-only at /data and the run folder at /out.
    """

    def __init__(self, run_dir: Path, image: str) -> None:
        self.run_dir = run_dir
        self.image = image
        self.label = f"docker image {image}"

    def docker(self, *args: str) -> Run:
        return execute(["docker", *args])

    def app(self, args: list[str]) -> Run:
        return self.docker(
            "run", "--rm",
            "--mount", f"type=bind,source={INPUTS},target=/data,readonly",
            "--mount", f"type=bind,source={self.run_dir},target=/out",
            self.image, "python", "-m", "sales_analyser", *(self._map(a) for a in args),
        )

    @staticmethod
    def _map(arg: str) -> str:
        if arg.startswith("IN:"):
            return "/data/" + arg[3:]
        if arg.startswith("OUT:"):
            return "/out/" + arg[4:]
        return arg


# --------------------------------------------------------------------------- one acceptance example

@dataclass
class Check:
    id: str
    title: str
    problems: list[str] = field(default_factory=list)
    commands: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    skipped: str | None = None

    @property
    def status(self) -> str:
        if self.skipped:
            return "SKIP"
        return "FAIL" if self.problems else "PASS"

    def expect(self, condition: bool, message: str) -> None:
        if not condition:
            self.problems.append(message)


class Context:
    def __init__(self, runner, run_dir: Path) -> None:
        self.runner = runner
        self.run_dir = run_dir

    def out(self, name: str) -> Path:
        return self.run_dir / name

    def run(self, check: Check, args: list[str]) -> Run:
        result = self.runner.app(args)
        check.commands.append(f"{' '.join(result.command)}  -> exit {result.exit_code}")
        expect_no_traceback(check, result)
        return result


def show(text: str, limit: int = 15) -> str:
    lines = text.splitlines() or ["(empty)"]
    if len(lines) > limit:
        lines = lines[:limit] + [f"... ({len(lines) - limit} more lines)"]
    return "\n".join("        | " + line for line in lines)


def expect_exit(check: Check, run: Run, code: int) -> None:
    check.expect(run.exit_code == code,
                 f"exit code {run.exit_code}, expected {code}\n"
                 f"      stdout:\n{show(run.stdout)}\n      stderr:\n{show(run.stderr)}")


def expect_no_traceback(check: Check, run: Run) -> None:
    check.expect("Traceback (most recent call last)" not in run.stderr,
                 f"a Python traceback was printed (R-16)\n{show(run.stderr)}")


def expect_report(check: Check, run: Run, line: str, wrote: int) -> None:
    check.expect(line in [l.strip() for l in run.out_lines()],
                 f"standard output lacks the line {line!r} (R-12)\n{show(run.stdout)}")
    count = sum(1 for l in run.out_lines() if l.startswith("Wrote "))
    check.expect(count == wrote, f"{count} 'Wrote' lines on standard output, expected {wrote} (R-12)")


def warning_lines(run: Run) -> list[str]:
    return [l for l in run.err_lines() if l.startswith("WARNING")]


def expect_no_warnings(check: Check, run: Run) -> None:
    found = warning_lines(run)
    check.expect(not found, "unexpected WARNING lines:\n" + show("\n".join(found)))


def expect_record_warnings(check: Check, run: Run, file_name: str, kind: str, expected: dict[int, str]) -> None:
    """expected maps a line/record number to a text that its reason must contain."""
    seen: dict[int, str] = {}
    for line in warning_lines(run):
        match = WARNING_RE.match(line)
        if match and match["kind"] == kind and match["file"].endswith(file_name):
            seen[int(match["n"])] = match["reason"]
    record_warnings = [l for l in warning_lines(run) if l != "WARNING no valid records"]
    check.expect(len(record_warnings) == len(expected),
                 f"{len(record_warnings)} record WARNING lines, expected {len(expected)} (R-05)\n"
                 + show("\n".join(record_warnings)))
    for n, fragment in expected.items():
        if n not in seen:
            check.expect(False, f"no line 'WARNING <file> {kind} {n}: <reason>' for {file_name} (R-05)")
        else:
            check.expect(fragment.lower() in seen[n].lower(),
                         f"{kind} {n}: the reason {seen[n]!r} does not mention {fragment!r} (R-05)")
    extra = sorted(set(seen) - set(expected))
    check.expect(not extra, f"warnings for {kind}s that are valid: {extra} (R-04)")


def expect_error(check: Check, run: Run, *fragments: str) -> None:
    errors = [l for l in run.err_lines() if l.startswith("ERROR")]
    ok = any(all(f.lower() in line.lower() for f in fragments) for line in errors)
    check.expect(ok, f"no ERROR line containing {list(fragments)} (R-13)\n      stderr:\n{show(run.stderr)}")


def expect_no_summaries(check: Check, folder: Path) -> None:
    present = [name for name in SUMMARIES if (folder / name).exists()]
    check.expect(not present, f"{folder.name}: summary files were written although the run failed: {present} (R-13)")


def expect_csv(check: Check, actual: Path, expected: Path) -> None:
    if not actual.exists():
        check.expect(False, f"{actual.name} was not written in {actual.parent.name}")
        return
    raw = actual.read_bytes()
    check.expect(not raw.startswith(BOM), f"{actual.parent.name}/{actual.name} starts with a BOM (R-09)")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        check.expect(False, f"{actual.parent.name}/{actual.name} is not valid UTF-8 (R-09)")
        return
    rows = [r for r in csv.reader(io.StringIO(text, newline="")) if r]
    wanted = [r for r in csv.reader(io.StringIO(expected.read_text(encoding="utf-8"), newline="")) if r]
    check.expect(rows == wanted,
                 f"{actual.parent.name}/{actual.name} differs from {expected.parent.name}/{expected.name} (R-09)\n"
                 f"      expected rows: {wanted}\n      actual rows:   {rows}")


def expect_json(check: Check, actual: Path, expected: Path) -> None:
    if not actual.exists():
        check.expect(False, f"{actual.name} was not written in {actual.parent.name}")
        return
    try:
        data = json.loads(actual.read_bytes().decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        check.expect(False, f"{actual.parent.name}/{actual.name} is not UTF-8 JSON without BOM: {exc} (R-10)")
        return
    wanted = json.loads(expected.read_text(encoding="utf-8"))
    if data != wanted:
        diff = difflib.unified_diff(
            json.dumps(wanted, indent=2, sort_keys=True, ensure_ascii=False).splitlines(),
            json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False).splitlines(),
            "expected", "actual", lineterm="")
        check.expect(False, f"{actual.parent.name}/{actual.name} differs from "
                            f"{expected.parent.name}/{expected.name} (R-10)\n" + show("\n".join(diff), 40))


def expect_summaries(check: Check, folder: Path, expected_id: str, formats=("csv", "json")) -> None:
    if "csv" in formats:
        expect_csv(check, folder / "summary.csv", EXPECTED / expected_id / "summary.csv")
    if "json" in formats:
        expect_json(check, folder / "summary.json", EXPECTED / expected_id / "summary.json")


# --------------------------------------------------------------------------- the examples of requirements.md §9

def ae01(ctx: Context) -> Check:
    c = Check("AE-01", "Valid CSV file")
    run = ctx.run(c, ["IN:sales_valid.csv", "--output-dir", "OUT:ae01"])
    expect_exit(c, run, 0)
    expect_report(c, run, "Read 5 records from 1 file(s): 5 valid, 0 invalid.", 2)
    expect_no_warnings(c, run)
    expect_summaries(c, ctx.out("ae01"), "AE-01")
    return c


def ae02(ctx: Context) -> Check:
    c = Check("AE-02", "Valid JSON file")
    run = ctx.run(c, ["IN:sales_valid.json", "--output-dir", "OUT:ae02"])
    expect_exit(c, run, 0)
    expect_report(c, run, "Read 5 records from 1 file(s): 5 valid, 0 invalid.", 2)
    expect_no_warnings(c, run)
    expect_summaries(c, ctx.out("ae02"), "AE-01")
    return c


def ae03(ctx: Context) -> Check:
    c = Check("AE-03", "Several files and different prices")
    run = ctx.run(c, ["IN:sales_valid.csv", "IN:sales_extra.json", "--output-dir", "OUT:ae03"])
    expect_exit(c, run, 0)
    expect_report(c, run, "Read 7 records from 2 file(s): 7 valid, 0 invalid.", 2)
    expect_no_warnings(c, run)
    expect_summaries(c, ctx.out("ae03"), "AE-03")
    return c


def ae04(ctx: Context) -> Check:
    c = Check("AE-04", "CSV with invalid records")
    run = ctx.run(c, ["IN:sales_mixed.csv", "--output-dir", "OUT:ae04"])
    expect_exit(c, run, 0)
    expect_report(c, run, "Read 12 records from 1 file(s): 5 valid, 7 invalid.", 2)
    expect_record_warnings(c, run, "sales_mixed.csv", "line", {
        5: "quantity", 6: "product", 7: "unit_price", 8: "quantity",
        9: "unit_price", 11: "unit_price", 12: "wrong number of fields"})
    expect_summaries(c, ctx.out("ae04"), "AE-04")
    return c


def ae05(ctx: Context) -> Check:
    c = Check("AE-05", "JSON with invalid records")
    run = ctx.run(c, ["IN:sales_mixed.json", "--output-dir", "OUT:ae05"])
    expect_exit(c, run, 0)
    expect_report(c, run, "Read 10 records from 1 file(s): 3 valid, 7 invalid.", 2)
    expect_record_warnings(c, run, "sales_mixed.json", "record", {
        3: "quantity", 4: "unit_price", 5: "product", 6: "unit_price",
        7: "not an object", 9: "quantity", 10: "product"})
    expect_summaries(c, ctx.out("ae05"), "AE-05")
    return c


def ae06(ctx: Context) -> Check:
    c = Check("AE-06", "UTF-8 with BOM and accents")
    run = ctx.run(c, ["IN:sales_bom.csv", "--output-dir", "OUT:ae06"])
    expect_exit(c, run, 0)
    expect_report(c, run, "Read 2 records from 1 file(s): 2 valid, 0 invalid.", 2)
    expect_no_warnings(c, run)
    expect_summaries(c, ctx.out("ae06"), "AE-06")
    json_file = ctx.out("ae06") / "summary.json"
    if json_file.exists():
        c.expect("Bolígrafo".encode("utf-8") in json_file.read_bytes(),
                 "summary.json does not contain the text 'Bolígrafo' written as UTF-8 (R-10)")
    return c


def ae07(ctx: Context) -> Check:
    c = Check("AE-07", "No records")
    run = ctx.run(c, ["IN:header_only.csv", "--output-dir", "OUT:ae07"])
    expect_exit(c, run, 0)
    expect_report(c, run, "Read 0 records from 1 file(s): 0 valid, 0 invalid.", 2)
    c.expect("WARNING no valid records" in run.err_lines(),
             f"standard error lacks the line 'WARNING no valid records' (R-14)\n{show(run.stderr)}")
    expect_summaries(c, ctx.out("ae07"), "AE-07")
    return c


def ae08(ctx: Context) -> Check:
    c = Check("AE-08", "Choosing the output format")
    for choice, present, absent in (("csv", "summary.csv", "summary.json"), ("json", "summary.json", "summary.csv")):
        folder = f"ae08-{choice}"
        run = ctx.run(c, ["IN:sales_valid.csv", "--output-dir", f"OUT:{folder}", "--format", choice])
        expect_exit(c, run, 0)
        expect_report(c, run, "Read 5 records from 1 file(s): 5 valid, 0 invalid.", 1)
        c.expect(not (ctx.out(folder) / absent).exists(), f"--format {choice} also wrote {absent} (R-11)")
        expect_summaries(c, ctx.out(folder), "AE-01", formats=(choice,))
    return c


def ae09(ctx: Context) -> Check:
    c = Check("AE-09", "Unsupported format")
    run = ctx.run(c, ["IN:sales.xml", "--output-dir", "OUT:ae09"])
    expect_exit(c, run, 1)
    expect_error(c, run, "sales.xml", ".xml", ".csv", ".json", ".tsv")
    expect_no_summaries(c, ctx.out("ae09"))
    return c


def ae10(ctx: Context) -> Check:
    c = Check("AE-10", "Malformed JSON")
    for name, folder in (("malformed.json", "ae10a"), ("not_a_list.json", "ae10b")):
        run = ctx.run(c, [f"IN:{name}", "--output-dir", f"OUT:{folder}"])
        expect_exit(c, run, 1)
        expect_error(c, run, name)
        expect_no_summaries(c, ctx.out(folder))
    return c


def ae11(ctx: Context) -> Check:
    c = Check("AE-11", "CSV without the required columns")
    run = ctx.run(c, ["IN:semicolon.csv", "--output-dir", "OUT:ae11"])
    expect_exit(c, run, 1)
    expect_error(c, run, "semicolon.csv", "quantity", "unit_price")
    expect_no_summaries(c, ctx.out("ae11"))
    return c


def ae12(ctx: Context) -> Check:
    c = Check("AE-12", "File not in UTF-8")
    run = ctx.run(c, ["IN:latin1.csv", "--output-dir", "OUT:ae12"])
    expect_exit(c, run, 1)
    errors = [l for l in run.err_lines() if l.startswith("ERROR") and "latin1.csv" in l]
    c.expect(any(re.search(r"utf-?8", l, re.IGNORECASE) for l in errors),
             f"no ERROR line naming latin1.csv and mentioning UTF-8 (R-13 c)\n{show(run.stderr)}")
    expect_no_summaries(c, ctx.out("ae12"))
    return c


def ae13(ctx: Context) -> Check:
    c = Check("AE-13", "Missing input file")
    run = ctx.run(c, ["IN:does_not_exist.csv", "--output-dir", "OUT:ae13"])
    expect_exit(c, run, 1)
    expect_error(c, run, "does_not_exist.csv")
    expect_no_summaries(c, ctx.out("ae13"))
    return c


def ae14(ctx: Context) -> Check:
    c = Check("AE-14", "All-or-nothing with several files")
    folder = ctx.out("ae14")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "summary.csv").write_text("sentinel\n", encoding="utf-8")
    run = ctx.run(c, ["IN:sales_valid.csv", "IN:malformed.json", "--output-dir", "OUT:ae14"])
    expect_exit(c, run, 1)
    expect_error(c, run, "malformed.json")
    c.expect((folder / "summary.csv").read_text(encoding="utf-8", errors="replace").strip() == "sentinel",
             "the existing summary.csv was changed although the run failed (R-13)")
    c.expect(not (folder / "summary.json").exists(), "summary.json was created although the run failed (R-13)")
    return c


def ae15(ctx: Context) -> Check:
    c = Check("AE-15", "Usage errors")
    cases = (
        [],
        ["IN:sales_valid.csv", "--output-dir", "OUT:ae15", "--format", "xml"],
        ["IN:sales_valid.csv"],
    )
    for args in cases:
        run = ctx.run(c, args)
        expect_exit(c, run, 2)
        c.expect("usage" in run.stderr.lower(), f"standard error does not contain 'usage' (R-15)\n{show(run.stderr)}")
    expect_no_summaries(c, ctx.out("ae15"))
    return c


def ae16(ctx: Context) -> Check:
    c = Check("AE-16", "Docker: help, tests in the container, outputs kept on the host")
    runner = ctx.runner
    if not isinstance(runner, DockerRunner):
        c.skipped = "only with --image"
        return c
    inspect = runner.docker("image", "inspect", "--format", "{{.Id}}", runner.image)
    c.commands.append(f"docker image inspect {runner.image}  -> exit {inspect.exit_code}")
    if inspect.exit_code != 0:
        c.expect(False, f"image {runner.image} not found; build it first with: docker build -t {runner.image} .")
        return c
    help_run = runner.docker("run", "--rm", runner.image)
    c.commands.append(f"docker run --rm {runner.image}  -> exit {help_run.exit_code}")
    expect_exit(c, help_run, 0)
    c.expect("usage" in help_run.stdout.lower(), f"the default command does not print the help (R-18)\n{show(help_run.stdout)}")
    tests = runner.docker("run", "--rm", runner.image, "python", "-m", "pytest", "-q")
    c.commands.append(f"docker run --rm {runner.image} python -m pytest -q  -> exit {tests.exit_code}")
    expect_exit(c, tests, 0)
    summary = [l for l in tests.out_lines() if re.search(r"\d+ (passed|failed|error)", l)]
    c.expect(bool(summary) and "failed" not in summary[-1] and "error" not in summary[-1],
             f"pytest in the container did not report that all tests passed (R-17)\n{show(tests.stdout)}")
    if summary:
        c.notes.append(f"pytest in the container: {summary[-1].strip()}")
    run = ctx.run(c, ["IN:sales_valid.csv", "--output-dir", "OUT:ae16"])
    expect_exit(c, run, 0)
    expect_summaries(c, ctx.out("ae16"), "AE-01")
    c.notes.append("the last container was started with --rm; its summaries were read from the host folder")
    return c


def ae17(ctx: Context) -> Check:
    c = Check("AE-17", "Valid TSV file (v1.1)")
    run = ctx.run(c, ["IN:sales_valid.tsv", "--output-dir", "OUT:ae17"])
    expect_exit(c, run, 0)
    expect_report(c, run, "Read 5 records from 1 file(s): 5 valid, 0 invalid.", 2)
    expect_no_warnings(c, run)
    expect_summaries(c, ctx.out("ae17"), "AE-01")
    return c


EXAMPLES = (ae01, ae02, ae03, ae04, ae05, ae06, ae07, ae08, ae09, ae10, ae11, ae12, ae13, ae14, ae15, ae16, ae17)


# --------------------------------------------------------------------------- report

def git(*args: str) -> str:
    result = execute(["git", *args], cwd=ROOT)
    return result.stdout.strip() if result.exit_code == 0 else "(unavailable)"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the acceptance examples of requirements.md §9.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--local", action="store_true", help="run python -m sales_analyser with this interpreter")
    mode.add_argument("--image", metavar="IMAGE", help="run inside Docker, e.g. sales-analyser:1.0.0")
    parser.add_argument("--only", metavar="IDS", help="comma-separated examples to run, e.g. AE-04,AE-05")
    parser.add_argument("--report", metavar="FILE", help="also write the report to this file")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = RUNS / f"{stamp}-{'local' if args.local else 'docker'}"
    run_dir.mkdir(parents=True, exist_ok=True)
    runner = LocalRunner(run_dir) if args.local else DockerRunner(run_dir, args.image)
    ctx = Context(runner, run_dir)

    selected = EXAMPLES
    if args.only:
        wanted = {s.strip().upper() for s in args.only.split(",") if s.strip()}
        selected = tuple(f for f in EXAMPLES if f.__name__.replace("ae", "AE-") in wanted)

    header = [
        "Sales Analyser - acceptance checks (requirements.md section 9)",
        f"Date:        {dt.datetime.now().isoformat(timespec='seconds')}",
        f"Mode:        {runner.label}",
        f"Git:         {git('describe', '--tags', '--always', '--dirty')} on branch {git('rev-parse', '--abbrev-ref', 'HEAD')}",
        f"Commit:      {git('rev-parse', 'HEAD')}",
        f"Checker:     Python {platform.python_version()} on {platform.system()} {platform.release()}",
        f"Run folder:  {run_dir.relative_to(ROOT).as_posix()}",
    ]
    if isinstance(runner, DockerRunner):
        image_id = runner.docker("image", "inspect", "--format", "{{.Id}}", runner.image)
        header.insert(3, f"Image ID:    {image_id.stdout.strip() or '(image not found)'}")
    lines = header + [""]
    print("\n".join(lines), flush=True)

    results = []
    for example in selected:
        check = example(ctx)
        results.append(check)
        block = [f"[{check.status}] {check.id} {check.title}"]
        if check.skipped:
            block.append(f"    skipped: {check.skipped}")
        for command in check.commands:
            block.append(f"    $ {command}")
        for note in check.notes:
            block.append(f"    - {note}")
        for problem in check.problems:
            block.append(f"    x {problem}")
        print("\n".join(block), flush=True)
        lines += block

    counts = {s: sum(1 for r in results if r.status == s) for s in ("PASS", "FAIL", "SKIP")}
    total = f"\nTotal: {counts['PASS']} passed, {counts['FAIL']} failed, {counts['SKIP']} skipped."
    print(total)
    lines.append(total)

    if args.report:
        report = Path(args.report)
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Report saved to {report}")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
