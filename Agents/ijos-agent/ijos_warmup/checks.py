"""Check objects, statuses and helpers shared by every Warm-up check.

A check has an ID, a title, a `mandatory` flag and a status. The Warm-up result is
`VERIFIED` only when no mandatory check has failed. A check that cannot be evaluated
because another mandatory check already failed is `SKIP`, so the failed list names
causes rather than consequences.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Final, Literal

type Status = Literal["PASS", "FAIL", "WARN", "SKIP"]

PASS: Final = "PASS"  # noqa: S105 - a check status, not a credential
FAIL: Final = "FAIL"
WARN: Final = "WARN"
SKIP: Final = "SKIP"

VERIFIED: Final = "VERIFIED"
BLOCKED: Final = "BLOCKED"

REPOSITORY_ORDER: Final[tuple[str, ...]] = ("R1", "R2", "R3", "R4", "R5", "R6")
IDENTITY_ORDER: Final[tuple[str, ...]] = ("R1", "R2", "R3", "R4")
CANON_ORDER: Final[tuple[str, ...]] = (
    "V1",
    "V2",
    "V3",
    "G1",
    "G2",
    "G3",
    "S0",
    "S1",
    "S2",
    "S3",
    "S4",
    "D1",
    "D2",
    "D3",
    "D4",
    "D5",
)
PROJECT_ORDER: Final[tuple[str, ...]] = ("P1", "P2", "P3", "P4", "P5", "P6")
SELFCHECK_ORDER: Final[tuple[str, ...]] = (*REPOSITORY_ORDER, *CANON_ORDER)
WARMUP_ORDER: Final[tuple[str, ...]] = (
    *REPOSITORY_ORDER,
    "R7",
    *CANON_ORDER,
    *PROJECT_ORDER,
    "B1",
)

# Working-tree checks that become advisory when a run reads from a snapshot.
SNAPSHOT_ADVISORY: Final[frozenset[str]] = frozenset(
    {"V1", "V2", "S0", "S1", "S2", "S3", "S4", "D1", "D2", "D3"}
)
# Working-tree checks a snapshot-bound run skips.
SNAPSHOT_SKIPPED: Final[frozenset[str]] = frozenset({"V3", "D4"})

TITLES: Final[dict[str, str]] = {
    "R1": "Repository located from the launcher's real path; git available",
    "R2": "Repository root is a git working tree whose top level equals the root",
    "R3": "Identity: manifest id, environment and root commit match",
    "R4": "Registration: local/registration.json names this root",
    "R5": "Required repository paths exist and are readable",
    "R6": "Linked repository of earlier versions can be read",
    "R7": "New investigation: the newest release is installed, unchanged",
    "V1": "IJOS version declarations parse and agree",
    "V2": "Declared version is inside the agent's supported range",
    "V3": "Governing and methodology files are tracked and identical to HEAD",
    "G1": "Governing file present, with its role statement and its pointer to the process",
    "G2": "Process document declares exactly the expected checkpoints",
    "G3": "Stage vocabulary of the run-state template equals the manifest's stages",
    "S0": "Skills table of the process document agrees with the manifest",
    "S1": "Skill 01: file exists, is not truncated, carries its identity header",
    "S2": "Skill 02: file exists, is not truncated, carries its identity header",
    "S3": "Skill 03: file exists, is not truncated, carries its identity header",
    "S4": "Methodology directory holds no file the manifest does not know",
    "D1": "Templates and Knowledge files exist; the run-state template is valid JSON",
    "D2": "Repository paths referenced by governing and methodology files exist",
    "D3": "Product profile present with its identity header",
    "D4": "Canonical conformance suite exits 0",
    "D5": "Researcher configuration can be read",
    "P1": "Project path exists, is a directory, is readable",
    "P2": "Project path is outside this repository",
    "P3": "Workspace identified",
    "P4": "Workspace location is writable",
    "P5": "Required source folders exist and are readable",
    "P6": "Resume: run-state.json parses; recorded ijos_version and stage read",
    "B1": "Binding established without a silent version change",
}

REMEDIATION: Final[dict[str, str]] = {
    "R1": "Install git if it is missing, and start IJOS only through its installed entry point.",
    "R2": "Owner action: install IJOS from a git clone of its repository; a downloaded archive or a nested copy is not accepted.",
    "R3": "Owner action: this is not a complete clone of the canonical IJOS repository. For a shallow clone, run git fetch --unshallow --tags. Do not look for another copy.",
    "R4": "Owner action: run install.py in the installation folder. A session never registers an installation.",
    "R5": "Owner action: restore the missing repository paths.",
    "R6": "Owner action: link the repository again with install.py history PATH.",
    "R7": "Owner action: a new investigation starts only from an unchanged release of IJOS. Restore changed files, or install a release with install.py update --to X.Y.Z, as the detail says.",
    "V1": "Owner action: make the IJOS version declarations agree.",
    "V2": "Owner action: this agent does not support the declared IJOS version; update the agent.",
    "V3": "Owner action: commit or restore the listed files; a run that reads the working tree needs them identical to HEAD.",
    "G1": "Owner action: restore the governing file.",
    "G2": "Owner action: the process document and the agent disagree on the checkpoints; do not proceed.",
    "G3": "Owner action: align the run-state template's stage vocabulary and the agent manifest.",
    "S0": "Owner action: align the Skills table of the process document and the agent manifest.",
    "S1": "Owner action: restore the Discovery Skill file.",
    "S2": "Owner action: restore the Synthesis Skill file.",
    "S3": "Owner action: restore the Writing Skill file.",
    "S4": "Owner action: remove the unknown file from the methodology directory, or add it to the agent manifest.",
    "D1": "Owner action: restore the missing template or knowledge file.",
    "D2": "Owner action: restore the referenced path, or correct the reference.",
    "D3": "Owner action: restore the product profile the detail names; a run whose product needs it cannot be authorized without it.",
    "D4": "Owner action: make the canonical conformance suite pass.",
    "D5": "Owner action: repair the researcher configuration the detail names, or remove the setting that names it.",
    "P1": "Give the project path the owner supplied; ask the owner if it is unavailable.",
    "P2": "Use a project folder outside the IJOS installation.",
    "P3": "Name the workspace as the detail says, or resume the existing run.",
    "P4": "Owner action: make the workspace location writable.",
    "P5": "Ask the owner for the missing required source folder.",
    "P6": "Owner action: repair run-state.json in the workspace.",
    "B1": "Do not migrate the run. Report the detail to the owner; switching versions needs an owner decision (rebind).",
}


@dataclass(frozen=True, slots=True)
class Check:
    """One Warm-up check and its outcome."""

    id: str
    title: str
    mandatory: bool
    status: Status
    detail: str = ""

    @property
    def blocks(self) -> bool:
        """True when this check prevents authorization."""
        return self.mandatory and self.status == FAIL

    def to_json(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "mandatory": self.mandatory,
            "status": self.status,
            "detail": self.detail,
        }


def _title(check_id: str, title: str | None) -> str:
    return title if title is not None else TITLES.get(check_id, check_id)


def passed(
    check_id: str, detail: str = "", *, mandatory: bool = True, title: str | None = None
) -> Check:
    return Check(check_id, _title(check_id, title), mandatory, PASS, detail)


def failed(
    check_id: str, detail: str, *, mandatory: bool = True, title: str | None = None
) -> Check:
    """A failed check: `FAIL` when mandatory, `WARN` when advisory."""
    return Check(check_id, _title(check_id, title), mandatory, FAIL if mandatory else WARN, detail)


def warned(
    check_id: str, detail: str, *, mandatory: bool = True, title: str | None = None
) -> Check:
    """An advisory finding that does not block, whatever the mandatory flag says."""
    return Check(check_id, _title(check_id, title), mandatory, WARN, detail)


def skipped(
    check_id: str, detail: str, *, mandatory: bool = True, title: str | None = None
) -> Check:
    return Check(check_id, _title(check_id, title), mandatory, SKIP, detail)


def decide(
    check_id: str,
    problems: Sequence[str],
    ok_detail: str = "",
    *,
    mandatory: bool = True,
    title: str | None = None,
) -> Check:
    """`PASS` without problems; otherwise a failed check that lists them."""
    if problems:
        return failed(check_id, "; ".join(problems), mandatory=mandatory, title=title)
    return passed(check_id, ok_detail, mandatory=mandatory, title=title)


def advisory(check: Check) -> Check:
    """The same check as advisory: it can no longer block."""
    status: Status = WARN if check.status == FAIL else check.status
    return replace(check, mandatory=False, status=status)


def guarded(check_id: str, run: Callable[[], Check], *, title: str | None = None) -> Check:
    """Run one check; an unexpected error is a `FAIL` of that check, never a pass."""
    try:
        return run()
    except Exception as exc:
        return failed(
            check_id, f"unexpected error: {type(exc).__name__}: {exc}", mandatory=True, title=title
        )


def failed_ids(checks: Iterable[Check]) -> list[str]:
    """IDs of the mandatory checks that failed."""
    return [check.id for check in checks if check.blocks]


def result_of(checks: Iterable[Check]) -> str:
    """`VERIFIED` only when no mandatory check has failed."""
    return BLOCKED if failed_ids(checks) else VERIFIED


def ordered(found: Mapping[str, Check], order: Sequence[str]) -> list[Check]:
    """The checks in specification order; unknown IDs follow in insertion order."""
    known = [found[check_id] for check_id in order if check_id in found]
    extra = [check for check_id, check in found.items() if check_id not in order]
    return [*known, *extra]


def totals(checks: Iterable[Check]) -> dict[str, int]:
    counts = {PASS: 0, FAIL: 0, WARN: 0, SKIP: 0}
    for check in checks:
        counts[check.status] += 1
    return counts
