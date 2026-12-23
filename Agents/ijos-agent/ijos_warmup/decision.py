"""The owner decision that switches a run to another IJOS version (`rebind`).

`rebind` accepts a decision ID only when the Owner Decision Register holds exactly one
row for it, in a table that has an `ID` and a `Status` column, whose status is
`ACTIVE`, which is dated and filled in, and which names the version the run would be
bound to. The register and its vocabulary are defined by `Docs/ijos-process.md`
section 3b and `Templates/owner-decision-register.md`.

This is a check of form. It cannot tell what a decision means, and it never infers one.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Final

ACTIVE: Final[str] = "ACTIVE"
REGISTER_NAME: Final[str] = "Owner Decision Register"
ID_COLUMN: Final[str] = "id"
STATUS_COLUMN: Final[str] = "status"
DATE_COLUMN: Final[str] = "date"
DECISION_COLUMN: Final[str] = "decision"
# The cells in which the decision names the version it switches to.
VERSION_COLUMNS: Final[tuple[str, ...]] = ("topic", "decision", "scope")

_COMMENT: Final[re.Pattern[str]] = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
_FENCE: Final[re.Pattern[str]] = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_CELL_BREAK: Final[re.Pattern[str]] = re.compile(r"(?<!\\)\|")
_DIVIDER_CELL: Final[re.Pattern[str]] = re.compile(r"^:?-+:?$")
_DATE: Final[re.Pattern[str]] = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True, slots=True)
class Row:
    """One data row of a register table, with the header of its table."""

    header: tuple[str, ...]
    cells: tuple[str, ...]

    def cell(self, column: str) -> str | None:
        """The cell under the named column, or `None` when the table has no such column."""
        if column not in self.header:
            return None
        index = self.header.index(column)
        return self.cells[index] if index < len(self.cells) else ""


def _clean(cell: str) -> str:
    """A cell without backticks, asterisks and surrounding spaces."""
    return cell.replace("`", "").replace("*", "").strip()


def _cells(line: str) -> tuple[str, ...]:
    body = line.strip()
    body = body.removeprefix("|")
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    return tuple(_clean(cell) for cell in _CELL_BREAK.split(body))


def _without_comments_and_code(text: str) -> list[str]:
    """The lines of the register outside HTML comments and fenced code blocks."""
    lines: list[str] = []
    fence: str | None = None
    for line in _COMMENT.sub("", text).split("\n"):
        marker = _FENCE.match(line)
        if fence is not None:
            if marker is not None and marker.group(1).startswith(fence):
                fence = None
            continue
        if marker is not None:
            fence = marker.group(1)[:3]
            continue
        lines.append(line)
    return lines


def register_rows(text: str) -> list[Row]:
    """The data rows of every register table that has an `ID` and a `Status` column.

    A table is a run of consecutive lines that start with a pipe; its first line is
    the header. A table without both columns, such as a list of superseded decisions
    that carries no status, does not count.
    """
    rows: list[Row] = []
    header: tuple[str, ...] | None = None
    counts = False
    for line in _without_comments_and_code(text):
        if not line.strip().startswith("|"):
            header = None
            continue
        cells = _cells(line)
        if header is None:
            header = tuple(cell.casefold() for cell in cells)
            counts = ID_COLUMN in header and STATUS_COLUMN in header
            continue
        if not counts or all(_DIVIDER_CELL.match(cell) for cell in cells):
            continue
        rows.append(Row(header, cells))
    return rows


def _names_version(row: Row, version: str) -> bool:
    """True when the row names the version as a whole token, with an optional `v`."""
    pattern = re.compile(rf"(?<![0-9.])v?{re.escape(version)}(?![0-9])")
    columns = [column for column in VERSION_COLUMNS if column in row.header]
    if columns:
        cells = [row.cell(column) or "" for column in columns]
    else:
        excluded = (ID_COLUMN, STATUS_COLUMN, DATE_COLUMN)
        cells = [
            cell
            for index, cell in enumerate(row.cells)
            if index >= len(row.header) or row.header[index] not in excluded
        ]
    return any(pattern.search(cell) for cell in cells)


def row_problem(rows: list[Row], decision: str, version: str | None) -> str | None:
    """Why the rows hold no qualifying decision `decision`, or `None` when they do.

    `version` is the IJOS version the run would be bound to; without one the row is
    not required to name it.
    """
    found = [row for row in rows if row.cell(ID_COLUMN) == decision]
    if not found:
        return f"decision {decision} is not in the {REGISTER_NAME}"
    if len(found) > 1:
        return f"decision {decision} appears more than once in the register"
    row = found[0]
    if row.cell(STATUS_COLUMN) != ACTIVE:
        return f"decision {decision} is not {ACTIVE} in the {REGISTER_NAME}"
    date = row.cell(DATE_COLUMN)
    if date is not None and _DATE.match(date) is None:
        return f"decision {decision} is an unfilled template row (no date)"
    text = row.cell(DECISION_COLUMN)
    if text is not None and not text:
        return f"decision {decision} is an unfilled template row (no decision text)"
    if version is not None and not _names_version(row, version):
        return (
            f"decision {decision} does not name IJOS {version}: the decision that switches "
            "the run names the version it switches to"
        )
    return None


def decision_problem(register: Path, decision: str, version: str | None) -> str | None:
    """Why the register holds no qualifying decision `decision`, or `None` when it does."""
    try:
        text = register.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return f"the {REGISTER_NAME} {register} cannot be read"
    return row_problem(register_rows(text), decision, version)


def requirement(version: str | None) -> str:
    """What the register row of a decision that switches the version must contain."""
    named = f"IJOS {version}" if version is not None else "the IJOS version it switches to"
    return (
        "The register row of the decision needs: its ID once in the ID column, Status "
        f"{ACTIVE}, a Date of the form YYYY-MM-DD, a Decision text, and {named} named in its "
        "Topic, Decision or Scope cell (Docs/ijos-process.md sections 3b and 4c)."
    )
