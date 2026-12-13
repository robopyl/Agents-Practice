"""Exception types for file-level and output errors (R-13)."""

from __future__ import annotations


class SalesAnalyserError(Exception):
    """Base error for expected file-level or output failures."""


class InputFileError(SalesAnalyserError):
    """Error tied to a specific input file path."""

    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(f"{path}: {reason}")


class UnreadableFileError(InputFileError):
    """Raised when an input file does not exist or cannot be read (R-13 a)."""


class UnsupportedFormatError(InputFileError):
    """Raised when an input file extension is not supported (R-13 b)."""


class MalformedFileError(InputFileError):
    """Raised when an input file is invalid UTF-8 or malformed (R-13 c, d)."""


class OutputError(SalesAnalyserError):
    """Raised when the output folder or a summary file cannot be written (R-13)."""

    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(f"{path}: {reason}")
