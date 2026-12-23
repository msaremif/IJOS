"""Manifest dataclasses, and loading and validation of `manifest.json`.

The manifest declares the repository identity, the effective methodology set, the
stage vocabulary and the versions this agent supports. Loading validates the shape and
raises `ManifestError` with the offending key on a missing or mistyped value.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Final

MANIFEST_NAME: Final[str] = "manifest.json"
SCHEMA_VERSION: Final[int] = 1
UNCERTAIN: Final[str] = "UNCERTAIN"

_COMMIT: Final[re.Pattern[str]] = re.compile(r"^[0-9a-f]{40}$")
_VERSION: Final[re.Pattern[str]] = re.compile(r"^v?\d+\.\d+(?:\.\d+)?$")
_LEGACY_KEY: Final[re.Pattern[str]] = re.compile(r"^\d+\.\d+(?:\.\d+)?$")
_SOURCE_KINDS: Final[frozenset[str]] = frozenset({"regex", "json"})
# The Skill checks are S1, S2 and S3 (SPECIFICATION section 4.1).
_SKILL_NUMBERS: Final[tuple[str, ...]] = ("01", "02", "03")


class ManifestError(ValueError):
    """`manifest.json` is missing, unreadable or does not have the required shape."""


@dataclass(frozen=True, slots=True)
class AgentInfo:
    name: str
    version: str


@dataclass(frozen=True, slots=True)
class RepositorySpec:
    id: str
    environment: str
    root_commit: str
    release_source: str
    required_paths: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SupportedVersions:
    minimum: str
    below: str


@dataclass(frozen=True, slots=True)
class VersionSource:
    path: str
    kind: str
    pattern: str | None
    key: str | None


@dataclass(frozen=True, slots=True)
class GoverningSpec:
    path: str
    anchors: tuple[str, ...]
    min_lines: int


@dataclass(frozen=True, slots=True)
class ProcessSpec:
    path: str
    skills_heading: str
    checkpoints_heading: str
    checkpoints: tuple[int, ...]
    min_lines: int


@dataclass(frozen=True, slots=True)
class SkillSpec:
    key: str
    number: str
    short_name: str
    english: str
    path: str
    min_lines: int


@dataclass(frozen=True, slots=True)
class ProfileSpec:
    product: str
    path: str
    title: str
    min_lines: int


@dataclass(frozen=True, slots=True)
class Dependencies:
    templates: tuple[str, ...]
    knowledge: tuple[str, ...]
    run_state_template: str
    conformance: str


@dataclass(frozen=True, slots=True)
class LegacyVersion:
    version: str
    commit: str
    source: str


@dataclass(frozen=True, slots=True)
class RetiredProduct:
    """A product type of an earlier build. It is recognized, and never translated."""

    product: str
    commit: str
    source: str

    @property
    def problem(self) -> str:
        return (
            f"{self.product} is a retired product type of the build at commit {self.commit[:7]} "
            f"({self.source}). It is not another name for a current product and the run is not "
            "migrated: the owner decides"
        )


@dataclass(frozen=True, slots=True)
class WorkspaceSpec:
    name_pattern: str
    run_state: str
    state: str
    report: str
    decision_register: str


@dataclass(frozen=True, slots=True)
class Manifest:
    """The validated content of `manifest.json`."""

    schema_version: int
    agent: AgentInfo
    repository: RepositorySpec
    supported: SupportedVersions
    version_sources: tuple[VersionSource, ...]
    governing: GoverningSpec
    process: ProcessSpec
    skills: tuple[SkillSpec, ...]
    profiles: tuple[ProfileSpec, ...]
    methodology_ignore: tuple[str, ...]
    dependencies: Dependencies
    stages: dict[str, str]
    products: tuple[str, ...]
    retired_products: tuple[RetiredProduct, ...]
    depth_presets: tuple[str, ...]
    legacy_versions: tuple[LegacyVersion, ...]
    source_folder_names: tuple[str, ...]
    workspace: WorkspaceSpec

    @property
    def stage_names(self) -> tuple[str, ...]:
        """The stage vocabulary, in pipeline order."""
        return tuple(self.stages)

    @property
    def first_stage(self) -> str:
        return self.stage_names[0]

    def next_stage(self, stage: str) -> str | None:
        """The stage after `stage`, or `None` after the last one."""
        names = self.stage_names
        index = names.index(stage)
        return names[index + 1] if index + 1 < len(names) else None

    def skill(self, key: str) -> SkillSpec:
        for spec in self.skills:
            if spec.key == key:
                return spec
        raise KeyError(key)

    def skill_for_stage(self, stage: str) -> SkillSpec:
        return self.skill(self.stages[stage])

    def retired(self, product: Any) -> RetiredProduct | None:
        """The retired product a value names, if any."""
        return next((item for item in self.retired_products if item.product == product), None)

    @property
    def methodology_paths(self) -> tuple[str, ...]:
        """Process document, Skills and profiles: every file a run can be bound to."""
        return (
            self.process.path,
            *(spec.path for spec in self.skills),
            *(spec.path for spec in self.profiles),
        )

    def role_of(self, path: str) -> str:
        """`governing`, `process`, `skill` or `profile` for a governing or methodology path."""
        if path == self.governing.path:
            return "governing"
        if path == self.process.path:
            return "process"
        if any(spec.path == path for spec in self.skills):
            return "skill"
        if any(spec.path == path for spec in self.profiles):
            return "profile"
        raise KeyError(path)


def profile_read_required(product: str | None, profile_product: str) -> bool:
    """True when a declared product makes the profile required reading."""
    return product in (profile_product, UNCERTAIN)


def profile_effective(product: str | None, profile_product: str) -> bool:
    """True when the profile belongs to the effective set.

    Before the product is declared the widest set applies, as for `UNCERTAIN`.
    """
    return product is None or profile_read_required(product, profile_product)


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #


def _member(obj: Any, key: str, where: str) -> Any:
    if not isinstance(obj, dict):
        raise ManifestError(f"{where} must be an object")
    if key not in obj:
        raise ManifestError(f"missing key {where}.{key}")
    return obj[key]


def _text(obj: Any, key: str, where: str) -> str:
    value = _member(obj, key, where)
    if not isinstance(value, str) or not value:
        raise ManifestError(f"{where}.{key} must be a non-empty string")
    return value


def _integer(obj: Any, key: str, where: str) -> int:
    value = _member(obj, key, where)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ManifestError(f"{where}.{key} must be a non-negative integer")
    return value


def _object(obj: Any, key: str, where: str) -> dict[str, Any]:
    value = _member(obj, key, where)
    if not isinstance(value, dict):
        raise ManifestError(f"{where}.{key} must be an object")
    return value


def _strings(obj: Any, key: str, where: str) -> tuple[str, ...]:
    value = _member(obj, key, where)
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ManifestError(f"{where}.{key} must be a list of non-empty strings")
    return tuple(value)


def _repo_path(value: str, where: str) -> str:
    pure = PurePosixPath(value)
    if (
        pure.is_absolute()
        or "\\" in value
        or ".." in pure.parts
        or str(pure) != value
        or value == "."
    ):
        raise ManifestError(f"{where} must be a normalized repository-relative path: {value!r}")
    return value


def _path(obj: Any, key: str, where: str) -> str:
    return _repo_path(_text(obj, key, where), f"{where}.{key}")


def _paths(obj: Any, key: str, where: str) -> tuple[str, ...]:
    return tuple(_repo_path(item, f"{where}.{key}") for item in _strings(obj, key, where))


def _file_name(obj: Any, key: str, where: str) -> str:
    value = _text(obj, key, where)
    if "/" in value or "\\" in value or value in (".", ".."):
        raise ManifestError(f"{where}.{key} must be a plain file name")
    return value


def _commit(obj: Any, key: str, where: str) -> str:
    value = _text(obj, key, where)
    if not _COMMIT.match(value):
        raise ManifestError(f"{where}.{key} must be a 40-character lowercase commit ID")
    return value


def _version(obj: Any, key: str, where: str) -> str:
    value = _text(obj, key, where)
    if not _VERSION.match(value):
        raise ManifestError(f"{where}.{key} must be a version (X.Y or X.Y.Z)")
    return value


def _version_source(item: Any, where: str) -> VersionSource:
    path = _path(item, "path", where)
    kind = _text(item, "kind", where)
    if kind not in _SOURCE_KINDS:
        raise ManifestError(f"{where}.kind must be one of {sorted(_SOURCE_KINDS)}")
    if kind == "regex":
        pattern = _text(item, "pattern", where)
        try:
            compiled = re.compile(pattern, re.MULTILINE)
        except re.error as exc:
            raise ManifestError(f"{where}.pattern is not a valid regular expression") from exc
        if compiled.groups < 1:
            raise ManifestError(f"{where}.pattern needs one capturing group for the version")
        return VersionSource(path, kind, pattern, None)
    return VersionSource(path, kind, None, _text(item, "key", where))


def _skills(data: dict[str, Any]) -> tuple[SkillSpec, ...]:
    raw = _object(data, "skills", "manifest")
    if not raw:
        raise ManifestError("manifest.skills must name at least one Skill")
    skills: list[SkillSpec] = []
    for key, item in raw.items():
        where = f"manifest.skills.{key}"
        number = _text(item, "number", where)
        if number not in _SKILL_NUMBERS:
            raise ManifestError(f"{where}.number must be one of {', '.join(_SKILL_NUMBERS)}")
        skills.append(
            SkillSpec(
                key=key,
                number=number,
                short_name=_text(item, "short_name", where),
                english=_text(item, "english", where),
                path=_path(item, "path", where),
                min_lines=_integer(item, "min_lines", where),
            )
        )
    if len({spec.number for spec in skills}) != len(skills):
        raise ManifestError("manifest.skills numbers must be distinct")
    if len({spec.path for spec in skills}) != len(skills):
        raise ManifestError("manifest.skills paths must be distinct")
    return tuple(skills)


def _profiles(data: dict[str, Any], products: tuple[str, ...]) -> tuple[ProfileSpec, ...]:
    raw = _object(data, "profiles", "manifest")
    profiles: list[ProfileSpec] = []
    for product, item in raw.items():
        where = f"manifest.profiles.{product}"
        if product not in products or product == UNCERTAIN:
            raise ManifestError(f"{where} does not name a product of manifest.products")
        profiles.append(
            ProfileSpec(
                product=product,
                path=_path(item, "path", where),
                title=_text(item, "title", where),
                min_lines=_integer(item, "min_lines", where),
            )
        )
    return tuple(profiles)


def _stages(data: dict[str, Any], skills: tuple[SkillSpec, ...]) -> dict[str, str]:
    raw = _object(data, "stages", "manifest")
    if not raw:
        raise ManifestError("manifest.stages must name at least one stage")
    keys = {spec.key for spec in skills}
    stages: dict[str, str] = {}
    for stage, skill_key in raw.items():
        if not isinstance(skill_key, str) or skill_key not in keys:
            raise ManifestError(f"manifest.stages.{stage} must name a Skill of manifest.skills")
        stages[stage] = skill_key
    return stages


def parse_legacy(data: dict[str, Any]) -> tuple[LegacyVersion, ...]:
    """The earlier versions a manifest or a linked history names."""
    raw = _object(data, "legacy_versions", "manifest")
    legacy: list[LegacyVersion] = []
    for version, item in raw.items():
        where = f"manifest.legacy_versions.{version}"
        if not _LEGACY_KEY.match(version):
            raise ManifestError(f"{where} must be keyed by a version (X.Y or X.Y.Z)")
        legacy.append(
            LegacyVersion(
                version=version,
                commit=_commit(item, "commit", where),
                source=_text(item, "source", where),
            )
        )
    return tuple(legacy)


def parse_retired(data: dict[str, Any], products: tuple[str, ...]) -> tuple[RetiredProduct, ...]:
    """The product types of earlier builds, which are never read as current ones."""
    raw = _object(data, "retired_products", "manifest")
    retired: list[RetiredProduct] = []
    for product, item in raw.items():
        where = f"manifest.retired_products.{product}"
        if product in products:
            raise ManifestError(f"{where} is still a product of manifest.products")
        retired.append(
            RetiredProduct(
                product=product,
                commit=_commit(item, "commit", where),
                source=_text(item, "source", where),
            )
        )
    return tuple(retired)


def parse_manifest(data: Any) -> Manifest:
    """Validate parsed manifest content and return the typed manifest."""
    if not isinstance(data, dict):
        raise ManifestError("manifest must be a JSON object")
    schema_version = _integer(data, "schema_version", "manifest")
    if schema_version != SCHEMA_VERSION:
        raise ManifestError(f"manifest.schema_version must be {SCHEMA_VERSION}")

    agent = _object(data, "agent", "manifest")
    repository = _object(data, "repository", "manifest")
    supported = _object(data, "supported_ijos_versions", "manifest")
    governing = _object(data, "governing", "manifest")
    process = _object(data, "process", "manifest")
    dependencies = _object(data, "dependencies", "manifest")
    workspace = _object(data, "workspace", "manifest")

    sources = _member(data, "version_sources", "manifest")
    if not isinstance(sources, list) or not sources:
        raise ManifestError("manifest.version_sources must be a non-empty list")

    checkpoints = _member(process, "checkpoints", "manifest.process")
    if (
        not isinstance(checkpoints, list)
        or not checkpoints
        or not all(isinstance(n, int) and not isinstance(n, bool) for n in checkpoints)
    ):
        raise ManifestError("manifest.process.checkpoints must be a non-empty list of integers")

    products = _strings(data, "products", "manifest")
    if not products:
        raise ManifestError("manifest.products must not be empty")
    skills = _skills(data)

    name_pattern = _text(workspace, "name_pattern", "manifest.workspace")
    try:
        re.compile(name_pattern)
    except re.error as exc:
        raise ManifestError("manifest.workspace.name_pattern is not a valid pattern") from exc

    return Manifest(
        schema_version=schema_version,
        agent=AgentInfo(
            name=_text(agent, "name", "manifest.agent"),
            version=_text(agent, "version", "manifest.agent"),
        ),
        repository=RepositorySpec(
            id=_text(repository, "id", "manifest.repository"),
            environment=_text(repository, "environment", "manifest.repository"),
            root_commit=_commit(repository, "root_commit", "manifest.repository"),
            release_source=_text(repository, "release_source", "manifest.repository"),
            required_paths=_paths(repository, "required_paths", "manifest.repository"),
        ),
        supported=SupportedVersions(
            minimum=_version(supported, "minimum", "manifest.supported_ijos_versions"),
            below=_version(supported, "below", "manifest.supported_ijos_versions"),
        ),
        version_sources=tuple(
            _version_source(item, f"manifest.version_sources[{index}]")
            for index, item in enumerate(sources)
        ),
        governing=GoverningSpec(
            path=_path(governing, "path", "manifest.governing"),
            anchors=_strings(governing, "anchors", "manifest.governing"),
            min_lines=_integer(governing, "min_lines", "manifest.governing"),
        ),
        process=ProcessSpec(
            path=_path(process, "path", "manifest.process"),
            skills_heading=_text(process, "skills_heading", "manifest.process"),
            checkpoints_heading=_text(process, "checkpoints_heading", "manifest.process"),
            checkpoints=tuple(checkpoints),
            min_lines=_integer(process, "min_lines", "manifest.process"),
        ),
        skills=skills,
        profiles=_profiles(data, products),
        methodology_ignore=_paths(data, "methodology_ignore", "manifest"),
        dependencies=Dependencies(
            templates=_paths(dependencies, "templates", "manifest.dependencies"),
            knowledge=_paths(dependencies, "knowledge", "manifest.dependencies"),
            run_state_template=_path(dependencies, "run_state_template", "manifest.dependencies"),
            conformance=_path(dependencies, "conformance", "manifest.dependencies"),
        ),
        stages=_stages(data, skills),
        products=products,
        retired_products=parse_retired(data, products),
        depth_presets=_strings(data, "depth_presets", "manifest"),
        legacy_versions=parse_legacy(data),
        source_folder_names=_strings(data, "source_folder_names", "manifest"),
        workspace=WorkspaceSpec(
            name_pattern=name_pattern,
            run_state=_file_name(workspace, "run_state", "manifest.workspace"),
            state=_file_name(workspace, "state", "manifest.workspace"),
            report=_file_name(workspace, "report", "manifest.workspace"),
            decision_register=_file_name(workspace, "decision_register", "manifest.workspace"),
        ),
    )


def load_manifest(agent_dir: Path) -> Manifest:
    """Read and validate `<agent_dir>/manifest.json`."""
    path = agent_dir / MANIFEST_NAME
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ManifestError(f"{MANIFEST_NAME} cannot be read: {exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ManifestError(f"{MANIFEST_NAME} is not valid JSON: {exc.msg}") from exc
    return parse_manifest(data)
