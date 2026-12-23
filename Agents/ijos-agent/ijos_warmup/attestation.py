"""Read attestation: line normalization, the challenge and its verification.

The controller picks random lines of each file the session must read and stores only
the SHA-256 of each normalized line. The session reads the file and submits the exact
text of those lines. This proves access to the current file at the sampled lines; it
cannot prove a complete read or comprehension (SPECIFICATION section 4.5).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import random
import re
import secrets
import unicodedata
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

MIN_LENGTH: Final[int] = 30
MAX_LENGTH: Final[int] = 300
SMALL_FILE_LINES: Final[int] = 400
SMALL_FILE_COUNT: Final[int] = 2
LARGE_FILE_COUNT: Final[int] = 3
MIN_WORD_CHARACTERS: Final[int] = 12
MAX_FAILED_ATTESTATIONS: Final[int] = 3
ANSWER_HEADER_PREFIX: Final[str] = "@@"

# Zero-width and bidirectional control characters, removed before hashing:
# U+200B to U+200F, U+202A to U+202E, U+2066 to U+2069 and U+FEFF.
_INVISIBLE_RANGES: Final[tuple[tuple[int, int], ...]] = (
    (0x200B, 0x200F),
    (0x202A, 0x202E),
    (0x2066, 0x2069),
    (0xFEFF, 0xFEFF),
)
BYTE_ORDER_MARK: Final[str] = chr(0xFEFF)
# The Read tool separates its line number from the text with a tab or U+2192.
_ARROW: Final[str] = chr(0x2192)
_INVISIBLE: Final[re.Pattern[str]] = re.compile(
    "[" + "".join(f"{chr(first)}-{chr(last)}" for first, last in _INVISIBLE_RANGES) + "]"
)
_WHITESPACE: Final[re.Pattern[str]] = re.compile(r"\s+")
# The line-number prefix the Read tool puts before each line.
_READ_PREFIX: Final[re.Pattern[str]] = re.compile(r"^\s*\d+[\t" + _ARROW + r"]\s?")
_HEADER: Final[re.Pattern[str]] = re.compile(r"^@@\s+(.+?):(\d+)\s*$")


class AnswerFormatError(ValueError):
    """The submitted answers are not in either accepted form."""


class FileChangedError(RuntimeError):
    """A file that must be read no longer has the expected content."""


@dataclass(frozen=True, slots=True)
class Answer:
    file: str
    line: int
    text: str


@dataclass(frozen=True, slots=True)
class Verification:
    """Outcome of one submission, per challenged file."""

    passed: tuple[str, ...]
    failed: tuple[str, ...]
    unanswered: tuple[str, ...]


def split_lines(text: str) -> list[str]:
    """Lines as the Read tool numbers them: split on line feeds only."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalize(text: str) -> str:
    """NFC, invisible characters removed, whitespace runs collapsed, stripped."""
    composed = unicodedata.normalize("NFC", text)
    visible = _INVISIBLE.sub("", composed)
    return _WHITESPACE.sub(" ", visible).strip()


def digest(text: str) -> str:
    """SHA-256 of the normalized line."""
    return sha256_hex(normalize(text).encode("utf-8"))


def matches(submitted: str, expected_digest: str) -> bool:
    """True when the submitted text is the challenged line.

    The text is accepted as given, and also with a leading Read-tool line-number
    prefix removed.
    """
    candidates = {digest(submitted), digest(_READ_PREFIX.sub("", submitted, count=1))}
    return any(hmac.compare_digest(candidate, expected_digest) for candidate in candidates)


def _is_printable_ascii(text: str) -> bool:
    return all(32 <= ord(char) < 127 for char in text)


def _is_distinctive(text: str) -> bool:
    words = sum(1 for char in text if char.isalnum())
    return words >= MIN_WORD_CHARACTERS and not text.startswith(ANSWER_HEADER_PREFIX)


def _pick(pool: Sequence[int], count: int, rng: random.Random) -> list[int]:
    """One random member of each of `count` consecutive segments of the pool."""
    size = len(pool)
    return [
        rng.choice(pool[size * part // count : size * (part + 1) // count]) for part in range(count)
    ]


def choose_lines(lines: Sequence[str], rng: random.Random | None = None) -> list[int]:
    """Line numbers (1-based) to challenge, spread across the file.

    Eligible lines have a stripped length of 30 to 300 characters. Printable ASCII
    lines are preferred, and among them lines that occur once and carry words, so that
    a separator or a repeated line is not asked for when better lines exist. A file
    with too few eligible lines falls back to its longest lines.
    """
    generator = rng if rng is not None else secrets.SystemRandom()
    count = SMALL_FILE_COUNT if len(lines) <= SMALL_FILE_LINES else LARGE_FILE_COUNT
    normalized = [normalize(line) for line in lines]
    eligible = [
        index
        for index, line in enumerate(lines)
        if MIN_LENGTH <= len(line.strip()) <= MAX_LENGTH and normalized[index]
    ]
    frequency = Counter(normalized[index] for index in eligible)
    ascii_lines = [index for index in eligible if _is_printable_ascii(normalized[index])]
    distinctive = [
        index
        for index in ascii_lines
        if frequency[normalized[index]] == 1 and _is_distinctive(normalized[index])
    ]
    for pool in (distinctive, ascii_lines, eligible):
        if len(pool) >= count:
            return sorted(index + 1 for index in _pick(pool, count, generator))

    chosen = set(eligible)
    longest = sorted(
        (index for index in range(len(lines)) if index not in chosen and normalized[index]),
        key=lambda index: (-len(normalized[index]), index),
    )
    chosen.update(longest[: count - len(chosen)])
    return sorted(index + 1 for index in chosen)


def build_item(
    file: str,
    read_path: Path,
    expected_sha256: str | None = None,
    rng: random.Random | None = None,
) -> dict[str, Any]:
    """The challenge for one file: the lines to quote and the digest of each.

    Raises `FileChangedError` when the file is unreadable, is not UTF-8, holds no
    line that can be quoted, or does not hash to `expected_sha256`.
    """
    try:
        data = read_path.read_bytes()
    except OSError as exc:
        raise FileChangedError(f"{file} cannot be read: {exc.strerror or exc}") from exc
    sha256 = sha256_hex(data)
    if expected_sha256 is not None and sha256 != expected_sha256:
        raise FileChangedError(f"{file} does not have the expected content")
    try:
        lines = split_lines(data.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise FileChangedError(f"{file} is not valid UTF-8") from exc
    numbers = choose_lines(lines, rng)
    if not numbers:
        raise FileChangedError(f"{file} holds no line that can be quoted")
    return {
        "file": file,
        "read_path": str(read_path),
        "sha256": sha256,
        "lines": [{"line": number, "digest": digest(lines[number - 1])} for number in numbers],
    }


def _parse_json(text: str) -> list[Answer]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AnswerFormatError(f"the answers are not valid JSON: {exc.msg}") from exc
    entries = data.get("answers") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise AnswerFormatError('the JSON answers need an "answers" list')
    answers: list[Answer] = []
    for position, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            raise AnswerFormatError(f"answer {position} is not an object")
        file = entry.get("file")
        line = entry.get("line")
        text_value = entry.get("text")
        if (
            not isinstance(file, str)
            or isinstance(line, bool)
            or not isinstance(line, int)
            or not isinstance(text_value, str)
        ):
            raise AnswerFormatError(
                f'answer {position} needs "file" (string), "line" (integer) and "text" (string)'
            )
        answers.append(Answer(file.strip(), line, text_value))
    return answers


def _parse_plain(text: str) -> list[Answer]:
    answers: list[Answer] = []
    rows = [row.rstrip("\r") for row in text.split("\n")]
    position = 0
    while position < len(rows):
        row = rows[position]
        position += 1
        if not row.strip():
            continue
        header = _HEADER.match(row.strip())
        if header is None:
            raise AnswerFormatError(
                f"row {position} of the answers is not a header of the form '@@ <file>:<line>'"
            )
        body = rows[position] if position < len(rows) else ""
        position += 1
        answers.append(Answer(header.group(1).strip(), int(header.group(2)), body))
    return answers


def parse_answers(raw: str) -> list[Answer]:
    """Answers in the plain `@@ <file>:<line>` form, or JSON when the input starts with `{`."""
    text = raw.lstrip(BYTE_ORDER_MARK)
    if not text.strip():
        return []
    if text.lstrip().startswith("{"):
        return _parse_json(text)
    return _parse_plain(text)


def _names(item: Mapping[str, Any]) -> set[str]:
    names = {str(item["file"]), str(item["read_path"])}
    return names | {f"./{item['file']}"}


def verify(items: Sequence[Mapping[str, Any]], answers: Sequence[Answer]) -> Verification:
    """Compare a submission with the open challenge, file by file.

    A file passes when every challenged line was answered correctly, fails when it was
    answered and at least one line is wrong or missing, and stays unanswered when the
    submission holds nothing for it. A repeated answer for one line counts once: the
    last one.
    """
    passed: list[str] = []
    failed: list[str] = []
    unanswered: list[str] = []
    for item in items:
        names = _names(item)
        supplied = {answer.line: answer.text for answer in answers if answer.file in names}
        file = str(item["file"])
        if not supplied:
            unanswered.append(file)
            continue
        correct = all(
            int(entry["line"]) in supplied
            and matches(supplied[int(entry["line"])], str(entry["digest"]))
            for entry in item["lines"]
        )
        (passed if correct else failed).append(file)
    return Verification(tuple(passed), tuple(failed), tuple(unanswered))
