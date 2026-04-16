"""Pydantic v2 models for kind: file_template YAML specs.

Renders managed configuration files from Jinja2 templates and variables.
Templates are rendered at plan time — the full rendered content appears in
step.file_content, making plans fully reviewable and deterministic.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from loft_cli_core.specs.bootstrap_schema import (
    CheckBlock,
    HostBlock,
    InventoryBlock,
    MetaBlock,
)


class TemplateFileBlock(BaseModel):
    """A single managed file rendered from a Jinja2 template."""

    model_config = ConfigDict(extra="forbid")

    src: str = Field(
        description="Local Jinja2 template path relative to the spec file.",
        json_schema_extra={"placeholder": "templates/config.yml.j2"},
    )
    dest: str = Field(
        description="Absolute remote path where the rendered file is uploaded.",
        json_schema_extra={"placeholder": "/etc/myapp/config.yml"},
    )
    mode: str = Field(
        default="0644",
        description="File permissions as an octal string, e.g. '0644'.",
        json_schema_extra={"placeholder": "0644"},
    )
    owner: str = Field(
        default="root",
        description="OS user that owns the uploaded file.",
        json_schema_extra={"placeholder": "root"},
    )
    group: str = Field(
        default="root",
        description="OS group that owns the uploaded file.",
        json_schema_extra={"placeholder": "root"},
    )


class FileTemplateLoginBlock(BaseModel):
    """Login defaults matching post-bootstrap convention (admin@2222)."""

    model_config = ConfigDict(extra="forbid")

    user: str = Field(
        default="admin",
        description="SSH username for connecting to the server.",
        json_schema_extra={"placeholder": "admin"},
    )
    private_key: str = Field(
        default="~/.ssh/id_ed25519",
        description="Path to the SSH private key for this connection.",
        json_schema_extra={"placeholder": "~/.ssh/id_ed25519"},
    )
    password: str | None = Field(
        default=None,
        description="SSH password. Use only when key auth is not available.",
        json_schema_extra={"placeholder": "Leave empty for key-based auth"},
    )
    port: int = Field(
        default=2222,
        description="SSH port on the server (post-bootstrap default is 2222).",
        json_schema_extra={"placeholder": "2222"},
    )


class FileTemplateLocalBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state_dir: str = Field(
        default="",
        description="Override the local state directory. Defaults to ~/.loft-cli/.",
        json_schema_extra={"placeholder": "~/.loft-cli/"},
    )
    inventory: InventoryBlock = Field(
        default_factory=InventoryBlock, description="Controls local inventory database recording."
    )


class FileTemplateSpec(BaseModel):
    """Spec for rendering and uploading managed configuration files."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["file_template"]
    meta: MetaBlock
    host: HostBlock
    login: FileTemplateLoginBlock = Field(default_factory=FileTemplateLoginBlock)
    templates: list[TemplateFileBlock] = Field(
        description="List of Jinja2 templates to render and upload. At least one required."
    )
    variables: dict[str, str] = Field(
        default_factory=dict,
        description="Variables available to all templates during rendering.",
        json_schema_extra={"placeholder": "KEY=value"},
    )
    local: FileTemplateLocalBlock = Field(default_factory=FileTemplateLocalBlock)
    checks: list[CheckBlock] = Field(default_factory=list)
