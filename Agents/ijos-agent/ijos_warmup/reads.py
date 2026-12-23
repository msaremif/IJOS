"""Required reads, the output type and the read challenge of a cycle.

These helpers connect the state of a cycle with the files the session must read: which
files a stage and a product require, where each is read from (the working tree, or the
snapshot of the bound commit), and whether it was attested in this cycle with the
content it has now.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from . import attestation, checks
from . import state as state_io
from .binding import SOURCE_SNAPSHOT, SOURCE_WORKTREE
from .checks import Check
from .manifest import Manifest, profile_read_required
from .methodology import (
    FileFacts,
    SnapshotError,
    check_profiles,
    export_snapshot,
    facts_from_bytes,
    fingerprint_of,
    read_version_source,
    snapshot_path,
)
from .outcome import AUTHORIZED, Environment, record_of
from .project import RunState
from .release import PROTOCOL

PURPOSE_WARMUP: Final[str] = "warmup"
PURPOSE_GATE: Final[str] = "gate"
PURPOSE_REBIND: Final[str] = "rebind"

DEFAULT_PRODUCT: Final[str] = "ARTICLE"
DEPTH_PRODUCT: Final[str] = "DOSSIER"

FILE_CHANGED: Final[str] = "a file changed during the Warm-up; run warmup again"


def required_reads(manifest: Manifest, stage: str, product: str | None) -> list[str]:
    """The files a session must have read for a stage and a product.

    The first is the session's own protocol. A session that already follows the installed
    one has nothing to read there (`installed_protocol`).
    """
    reads = [
        PROTOCOL,
        manifest.governing.path,
        manifest.process.path,
        manifest.skill_for_stage(stage).path,
    ]
    reads.extend(
        spec.path for spec in manifest.profiles if profile_read_required(product, spec.product)
    )
    return reads


def recorded_output(
    state: Mapping[str, Any] | None, run_state: RunState
) -> tuple[str | None, str | None]:
    """The product and depth a run already has, from the state and `run-state.json`.

    An explicit `product_type` in `run-state.json` wins. Without one, an earlier
    declaration stands; without that, a run that has a `run-state.json` is an ARTICLE
    run, and any other run has no product yet.
    """
    declared = state["output"]["product_type"] if state is not None else None
    depth = state["output"]["depth_preset"] if state is not None else None
    if run_state.present and run_state.valid:
        if run_state.product_type is not None:
            product = run_state.product_type
            if run_state.depth_preset is not None:
                depth = run_state.depth_preset
            elif declared != product:
                depth = None
            return product, depth if product == DEPTH_PRODUCT else None
        if declared is None:
            return DEFAULT_PRODUCT, None
    return declared, depth if declared == DEPTH_PRODUCT else None


def sync_record(env: Environment, state: dict[str, Any]) -> None:
    """Complete the cycle's record once the output type is known."""
    record = record_of(state)
    binding = state.get("binding")
    if (
        record is None
        or binding is None
        or record.get("warmup_id") != state["authorization"].get("warmup_id")
    ):
        return
    fingerprint, effective = fingerprint_of(
        env.manifest, state["output"]["product_type"], binding["files"]
    )
    record["output"] = dict(state["output"])
    record["methodology"]["fingerprint"] = fingerprint
    record["methodology"]["effective"] = effective
    for profile in record.get("profiles", {}).values():
        profile["effective"] = profile["path"] in effective


def declare(
    env: Environment, state: dict[str, Any], product: str, depth: str | None, source: str
) -> None:
    """Record the output type; `PRODUCT_DECLARED` when it changes."""
    output = state["output"]
    if product != DEPTH_PRODUCT:
        depth = None
    elif depth is None and output["product_type"] == product:
        depth = output["depth_preset"]
    if output["product_type"] == product and output["depth_preset"] == depth:
        return
    previous = dict(output)
    output["product_type"] = product
    output["depth_preset"] = depth
    state_io.add_event(
        state,
        env.at,
        "PRODUCT_DECLARED",
        {"product_type": product, "depth_preset": depth, "previous": previous, "source": source},
    )
    sync_record(env, state)


def installed_protocol(env: Environment, named: str | None) -> str | None:
    """The hash of the installed protocol (`SKILL.md`) when the session follows it.

    A platform loads the protocol before the Warm-up runs, so an update can leave a session
    with that of an earlier release. A protocol names its release in the command it gives.
    """
    for source in env.manifest.version_sources:
        if source.path == PROTOCOL:
            installed, _reason = read_version_source(env.repository.root, source)
            if installed is not None and str(installed) == named:
                return attestation.sha256_hex((env.repository.root / PROTOCOL).read_bytes())
    return None


def always_current(manifest: Manifest, file: str) -> bool:
    """True for a file that every run reads as installed, whatever version it is bound to."""
    return file in (manifest.governing.path, PROTOCOL)


def read_path(env: Environment, binding: Mapping[str, Any], file: str) -> Path:
    """Where the session reads a file: the working tree, or the bound snapshot."""
    if always_current(env.manifest, file) or binding["source"] == SOURCE_WORKTREE:
        return env.repository.root / file
    return snapshot_path(str(binding["commit"]), file)


def current_hash(env: Environment, binding: Mapping[str, Any], file: str) -> str | None:
    """The hash a file must have been attested with: the bound or the installed content."""
    if not always_current(env.manifest, file):
        meta = binding["files"].get(file)
        return str(meta["sha256"]) if meta is not None else None
    try:
        return attestation.sha256_hex((env.repository.root / file).read_bytes())
    except OSError:
        return None


def issue(
    env: Environment, binding: Mapping[str, Any], files: Sequence[str]
) -> list[dict[str, Any]]:
    """A fresh challenge for each file; raises `FileChangedError` on changed content."""
    items: list[dict[str, Any]] = []
    for file in files:
        current = always_current(env.manifest, file)
        expected = None if current else current_hash(env, binding, file)
        if not current and expected is None:
            raise attestation.FileChangedError(f"{file} is not part of the bound methodology")
        items.append(attestation.build_item(file, read_path(env, binding, file), expected))
    return items


def unattested(env: Environment, state: Mapping[str, Any], files: Sequence[str]) -> list[str]:
    """The files not attested in this cycle with the content they have now."""
    binding = state["binding"]
    attested = state["attested"]
    followed = state["authorization"].get("protocol")
    missing: list[str] = []
    for file in files:
        expected = current_hash(env, binding, file)
        if file == PROTOCOL and followed is not None and followed == expected:
            continue
        entry = attested.get(file)
        if expected is None or not isinstance(entry, dict) or entry.get("sha256") != expected:
            missing.append(file)
    return missing


def item_changed(item: Mapping[str, Any]) -> bool:
    """True when a challenged file no longer has the content the challenge was drawn from."""
    try:
        current = attestation.sha256_hex(Path(str(item["read_path"])).read_bytes())
    except OSError:
        return True
    return current != item["sha256"]


def ensure_snapshot(env: Environment, binding: Mapping[str, Any]) -> None:
    """Make sure the snapshot files of a snapshot-bound run exist and match."""
    git = env.repository.git
    if binding["source"] != SOURCE_SNAPSHOT:
        return
    if git is None:
        raise SnapshotError("git is unavailable (R1)")
    export_snapshot(git, str(binding["commit"]), binding["files"])


def bound_facts(env: Environment, binding: Mapping[str, Any], path: str, role: str) -> FileFacts:
    """Facts of a bound file as the session reads it, verified against the binding."""
    meta = binding["files"].get(path)
    if meta is None:
        return FileFacts(path, role, False, None, 0, (), "missing")
    try:
        facts = facts_from_bytes(path, role, read_path(env, binding, path).read_bytes())
    except OSError as exc:
        return FileFacts(path, role, False, None, 0, (), f"unreadable ({exc.strerror})")
    if facts.sha256 != meta["sha256"]:
        return FileFacts(path, role, True, facts.sha256, facts.size, (), "changed since binding")
    return facts


def profile_check(env: Environment, binding: Mapping[str, Any], product: str) -> Check:
    """D3 for a product that is being declared, against the bound profile files."""
    profiles = {
        spec.product: bound_facts(env, binding, spec.path, "profile")
        for spec in env.manifest.profiles
    }
    return check_profiles(profiles, env.manifest, product)


def record_check(state: dict[str, Any], check: Check) -> None:
    """Put a re-evaluated check into the cycle's record and recompute its result.

    D3 is advisory until the product is known; once a declared product makes it
    mandatory, the record must show the check as it was decided.
    """
    record = record_of(state)
    if record is None or record.get("warmup_id") != state["authorization"].get("warmup_id"):
        return
    entries: list[dict[str, Any]] = record["checks"]
    for index, entry in enumerate(entries):
        if entry["id"] == check.id:
            entries[index] = check.to_json()
            break
    else:
        entries.append(check.to_json())
    record["failed"] = [
        entry["id"] for entry in entries if entry["mandatory"] and entry["status"] == checks.FAIL
    ]
    record["result"] = checks.BLOCKED if record["failed"] else checks.VERIFIED


def authorize(env: Environment, state: dict[str, Any], purpose: str, stage: str) -> None:
    """Record the authorization of a stage and close the read challenge."""
    authorization = state["authorization"]
    authorization["status"] = AUTHORIZED
    authorization["stage"] = stage
    authorization["authorized_at"] = env.at
    authorization["reason"] = None
    if stage not in authorization["authorized_stages"]:
        authorization["authorized_stages"].append(stage)
    state["pending"] = None
    event = "GATE_AUTHORIZED" if purpose == PURPOSE_GATE else "AUTHORIZED"
    state_io.add_event(state, env.at, event, {"purpose": purpose, "stage": stage})
