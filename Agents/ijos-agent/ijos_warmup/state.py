"""The Warm-up state file: load, integrity, atomic save and history.

`<workspace>/ijos-warmup.json` is evidence, not a security boundary. Its integrity hash
detects an accidental or naive edit; a file whose hash does not match is rejected
(SPECIFICATION sections 4.6 and 8).
"""

from __future__ import annotations

import json
import os
import secrets
import tempfile
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

from .attestation import sha256_hex

STATE_KIND: Final[str] = "ijos-warmup-state"
STATE_SCHEMA: Final[int] = 1
INTEGRITY_KEY: Final[str] = "integrity"
TAMPERED: Final[str] = "state file was modified outside the controller"
BLOCKED_RECORD_DIRECTORY: Final[str] = "ijos-agent-warmup"

PENDING_ATTESTATION: Final[str] = "PENDING_ATTESTATION"
AUTHORIZED: Final[str] = "AUTHORIZED"
BLOCKED: Final[str] = "BLOCKED"

_KEY_ORDER: Final[tuple[str, ...]] = (
    "schema_version",
    "kind",
    INTEGRITY_KEY,
    "project",
    "workspace",
    "binding",
    "output",
    "authorization",
    "attested",
    "pending",
    "warmups",
    "history",
)


class StateError(RuntimeError):
    """The state file cannot be used."""


def timestamp() -> str:
    """The current time in UTC, as `YYYY-MM-DDTHH:MM:SSZ`."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_warmup_id(at: str) -> str:
    """`WU-<YYYYMMDDTHHMMSSZ>-<8 hex>` for a Warm-up that starts at `at`."""
    compact = at.replace("-", "").replace(":", "")
    return f"WU-{compact}-{secrets.token_hex(4)}"


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def integrity_of(state: Mapping[str, Any]) -> str:
    """SHA-256 of the canonical JSON of the state without its integrity key."""
    body = {key: value for key, value in state.items() if key != INTEGRITY_KEY}
    return sha256_hex(canonical_json(body).encode("utf-8"))


def write_text_atomic(path: Path, text: str) -> None:
    """Write through a temporary file in the same directory, then replace."""
    temporary = path.with_name(f".{path.name}.{secrets.token_hex(6)}.tmp")
    try:
        with temporary.open("x", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_json_atomic(path: Path, value: Any) -> None:
    write_text_atomic(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def new_authorization() -> dict[str, Any]:
    return {
        "status": BLOCKED,
        "warmup_id": None,
        "session": None,
        "stage": None,
        "authorized_stages": [],
        "authorized_at": None,
        "reason": None,
        "failed_attestations": 0,
        "protocol": None,
    }


def new_state(project: Path, workspace: Path) -> dict[str, Any]:
    """An empty state for a workspace that has none yet."""
    return {
        "schema_version": STATE_SCHEMA,
        "kind": STATE_KIND,
        INTEGRITY_KEY: "",
        "project": str(project),
        "workspace": str(workspace),
        "binding": None,
        "output": {"product_type": None, "depth_preset": None},
        "authorization": new_authorization(),
        "attested": {},
        "pending": None,
        "warmups": [],
        "history": [],
    }


def _well_formed(state: Any) -> bool:
    return (
        isinstance(state, dict)
        and state.get("kind") == STATE_KIND
        and state.get("schema_version") == STATE_SCHEMA
        and isinstance(state.get(INTEGRITY_KEY), str)
        and isinstance(state.get("authorization"), dict)
        and isinstance(state.get("output"), dict)
        and isinstance(state.get("attested"), dict)
        and isinstance(state.get("warmups"), list)
        and isinstance(state.get("history"), list)
        and (state.get("binding") is None or isinstance(state.get("binding"), dict))
        and (state.get("pending") is None or isinstance(state.get("pending"), dict))
    )


def load(path: Path) -> dict[str, Any] | None:
    """The state at `path`, or `None` when there is no state file.

    Raises `StateError` when the file is unreadable, malformed, or its integrity hash
    does not match its content.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as exc:
        raise StateError(f"{TAMPERED} (the file cannot be read)") from exc
    try:
        state = json.loads(text)
    except json.JSONDecodeError as exc:
        raise StateError(f"{TAMPERED} (not valid JSON)") from exc
    if not _well_formed(state):
        raise StateError(f"{TAMPERED} (unexpected structure)")
    if state[INTEGRITY_KEY] != integrity_of(state):
        raise StateError(TAMPERED)
    return state


def save(path: Path, state: dict[str, Any]) -> None:
    """Stamp the integrity hash and write the state atomically."""
    state[INTEGRITY_KEY] = integrity_of(state)
    ordered = {key: state[key] for key in _KEY_ORDER if key in state}
    ordered.update({key: value for key, value in state.items() if key not in ordered})
    write_json_atomic(path, ordered)


def add_event(state: dict[str, Any], at: str, event: str, detail: Mapping[str, Any]) -> None:
    """Append one entry to the append-only history."""
    state["history"].append({"at": at, "event": event, "detail": dict(detail)})


def save_blocked_record(record: Mapping[str, Any]) -> Path:
    """Keep the record of a blocked Warm-up outside the project, in the temp directory."""
    directory = Path(tempfile.gettempdir()) / BLOCKED_RECORD_DIRECTORY
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / f"{record['warmup_id']}.json"
    write_json_atomic(path, dict(record))
    return path
