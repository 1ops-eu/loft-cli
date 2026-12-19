"""Catalog registry — the 8th registry in the loft-cli registry series.

Maps kind strings to ``CatalogEntry`` objects that describe each kind's
fields, step templates, and observable outputs.  This registry makes
loft-cli self-describing: ``loft-cli catalog list/show/export`` all draw
from this registry.

Models
------
- ``FieldTemplate`` — flat field descriptor with type, default, options.
- ``GroupTemplate`` — logical grouping of fields (maps to a form section in UIs).
- ``StepTemplate`` — conditional step blueprint with optional group assignment.
- ``OutputTemplate`` — declares what a kind produces after apply.
- ``CatalogEntry`` — top-level self-description of a registered kind.

Extending the catalog from an external addon
---------------------------------------------
External addons register catalog entries the same way they register spec
kinds, planners, etc.:

    # In my_addon/register.py:
    from loft_cli_core.registry import register_catalog_entry, CatalogEntry, OutputTemplate

    def register():
        register_catalog_entry("custom_deploy", CatalogEntry(
            name="custom_deploy",
            kind="custom_deploy",
            description="Custom deployment via external addon.",
            outputs=[
                OutputTemplate(
                    name="deploy_url",
                    description="Public URL of the deployed application.",
                    example="https://myapp.example.com",
                ),
            ],
        ))

``list_catalog_entries()`` returns built-in entries first (in registration
order) followed by addon-registered entries — this is the natural result of
``load_addons()`` loading built-ins before external addons.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class FieldTemplate(BaseModel):
    """Flat field descriptor extracted from a Pydantic spec model.

    Contains only data-level metadata — no UI concerns (ui_type, depends_on).
    UI layers infer widget types from ``type``, ``options``, and ``default``.
    """

    model_config = ConfigDict(extra="forbid")

    name: str  # dot-path: "timer.timer_name"
    type: str  # Python type: "str", "bool", "int", "dict[str, str]", "list[str]"
    required: bool = False
    required_when: dict | None = None  # condition DSL: field is required only when this matches
    description: str = ""
    default: Any = None  # JSON-serializable default value
    placeholder: str = ""  # hint text from json_schema_extra
    options: list[str] = []  # preset choices from json_schema_extra
    group: str = ""  # derived from model nesting prefix


class GroupTemplate(BaseModel):
    """Logical grouping of fields — maps to a form section in UIs."""

    model_config = ConfigDict(extra="forbid")

    name: str  # machine key: "timer", "admin_user"
    label: str  # human label: "Timer Settings", "Admin User"
    description: str = ""


class OutputTemplate(BaseModel):
    """Declares what a kind produces after apply."""

    model_config = ConfigDict(extra="forbid")

    name: str
    description: str
    example: str = ""


class StepTemplate(BaseModel):
    """A named step blueprint that can be conditionally included in a plan."""

    model_config = ConfigDict(extra="forbid")

    id: str
    description: str
    condition: dict | None = None  # evaluated by Condition DSL (see conditions.py)
    code_block: str | None = None  # shell template; {{field.path}} for interpolation
    group: str = ""  # links step to a GroupTemplate.name


class ServiceArtifact(BaseModel):
    """A deployment artifact shipped with a first-class catalog entry.

    Artifacts are real files stored under ``catalog/<kind>/`` in the loft-cli
    repository.  Their content is loaded at export time so that downstream
    consumers (the website, API) receive the full file content without needing
    filesystem access to the loft-cli repo.
    """

    model_config = ConfigDict(extra="forbid")

    path: str  # relative path within the service folder, e.g. "docker-compose.yml"
    description: str  # what this file is for
    content: str = ""  # file content — populated at export time by catalog export


class ResourceTemplate(BaseModel):
    """Default child resource in a first-class service stack.

    Each template describes one resource that the stack bundles — e.g. a
    postgres_ensure for the database, a compose_project for the app, and an
    http_check for the health probe.  The ``config`` dict uses dot-notation
    keys matching the child kind's spec fields (same format as
    ``StackResourceBlock.config``).
    """

    model_config = ConfigDict(extra="forbid")

    name: str  # e.g. "n8n-db"
    kind: str  # e.g. "postgres_ensure"
    config: dict[str, Any] = {}  # dot-notation keys matching the child kind's spec
    depends_on: list[str] = []
    artifacts: list[str] = []  # artifact paths this resource uses, e.g. ["docker-compose.yml"]


class CatalogEntry(BaseModel):
    """Full self-description of a registered kind."""

    model_config = ConfigDict(extra="forbid")

    name: str  # unique registry key — equals kind for generic entries, service name for first-class
    kind: str  # the spec kind this entry uses (e.g. "compose_project")
    description: str
    max_per_server: int | None = None  # None = unlimited, 1 = singleton
    fields: list[FieldTemplate] = []
    groups: list[GroupTemplate] = []
    step_templates: list[StepTemplate] = []
    outputs: list[OutputTemplate] = []
    artifacts: list[ServiceArtifact] = []  # deployment files for first-class services
    default_resources: list[ResourceTemplate] = []  # child resources for first-class service stacks


# ---------------------------------------------------------------------------
# Internal registry store
# ---------------------------------------------------------------------------

_CATALOG_REGISTRY: dict[str, CatalogEntry] = {}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def register_catalog_entry(name: str, entry: CatalogEntry) -> None:
    """Register a catalog entry keyed by *name*, replacing any previous entry."""
    _CATALOG_REGISTRY[name] = entry


def get_catalog_entry(name: str) -> CatalogEntry | None:
    """Return the ``CatalogEntry`` for *name*, or ``None`` if not registered."""
    return _CATALOG_REGISTRY.get(name)


def list_catalog_entries() -> list[CatalogEntry]:
    """Return all registered catalog entries in registration order."""
    return list(_CATALOG_REGISTRY.values())


def list_catalog_kinds() -> list[CatalogEntry]:
    """Return catalog entries that are base kinds (name == kind)."""
    return [e for e in _CATALOG_REGISTRY.values() if e.name == e.kind]


def list_catalog_services() -> list[CatalogEntry]:
    """Return catalog entries that are first-class services (name != kind)."""
    return [e for e in _CATALOG_REGISTRY.values() if e.name != e.kind]
