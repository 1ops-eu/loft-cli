"""Tests for the catalog registry (loft-cli/registry/catalog.py)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from loft_cli_core.registry.catalog import (
    CatalogEntry,
    FieldTemplate,
    GroupTemplate,
    OutputTemplate,
    StepTemplate,
    get_catalog_entry,
    list_catalog_entries,
    register_catalog_entry,
)

# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #


def _isolated_registry(monkeypatch):
    """Monkeypatch the catalog registry dict to be empty for the duration of a test."""
    monkeypatch.setattr("loft_cli_core.registry.catalog._CATALOG_REGISTRY", {})


# ------------------------------------------------------------------ #
# Models
# ------------------------------------------------------------------ #


class TestModels:
    def test_catalog_entry_minimal(self):
        entry = CatalogEntry(name="my_kind", kind="my_kind", description="Does something.")
        assert entry.kind == "my_kind"
        assert entry.description == "Does something."
        assert entry.fields == []
        assert entry.step_templates == []
        assert entry.outputs == []
        assert entry.max_per_server is None

    def test_catalog_entry_max_per_server(self):
        entry = CatalogEntry(
            name="singleton", kind="singleton", description="Once only.", max_per_server=1
        )
        assert entry.max_per_server == 1

    def test_catalog_entry_max_per_server_none_means_unlimited(self):
        entry = CatalogEntry(name="multi", kind="multi", description="Many.")
        assert entry.max_per_server is None

    def test_output_template(self):
        out = OutputTemplate(
            name="connection_string", description="DB URL.", example="postgres://..."
        )
        assert out.name == "connection_string"
        assert out.example == "postgres://..."

    def test_output_template_empty_example(self):
        out = OutputTemplate(name="foo", description="bar")
        assert out.example == ""

    def test_step_template(self):
        step = StepTemplate(id="setup", description="Set up the service.")
        assert step.id == "setup"
        assert step.condition is None

    def test_step_template_with_condition(self):
        step = StepTemplate(
            id="wg_setup",
            description="Set up WireGuard.",
            condition={"field_present": "wireguard.enabled"},
        )
        assert step.condition == {"field_present": "wireguard.enabled"}

    def test_catalog_entry_extra_forbid(self):
        with pytest.raises(ValidationError):
            CatalogEntry(name="foo", kind="foo", description="bar", unexpected_field="oops")

    def test_output_template_extra_forbid(self):
        with pytest.raises(ValidationError):
            OutputTemplate(name="foo", description="bar", bad_field="oops")

    def test_step_template_extra_forbid(self):
        with pytest.raises(ValidationError):
            StepTemplate(id="foo", description="bar", bad_field="oops")


# ------------------------------------------------------------------ #
# register_catalog_entry / get_catalog_entry
# ------------------------------------------------------------------ #


class TestRegisterAndGet:
    def test_register_and_retrieve(self, monkeypatch):
        _isolated_registry(monkeypatch)
        entry = CatalogEntry(name="bootstrap", kind="bootstrap", description="Harden a host.")
        register_catalog_entry("bootstrap", entry)
        result = get_catalog_entry("bootstrap")
        assert result is entry

    def test_unknown_kind_returns_none(self, monkeypatch):
        _isolated_registry(monkeypatch)
        assert get_catalog_entry("nonexistent") is None

    def test_overwrite_existing_entry(self, monkeypatch):
        _isolated_registry(monkeypatch)
        e1 = CatalogEntry(name="my_kind", kind="my_kind", description="First version.")
        e2 = CatalogEntry(name="my_kind", kind="my_kind", description="Second version.")
        register_catalog_entry("my_kind", e1)
        register_catalog_entry("my_kind", e2)
        assert get_catalog_entry("my_kind") is e2

    def test_multiple_kinds_independent(self, monkeypatch):
        _isolated_registry(monkeypatch)
        e1 = CatalogEntry(name="a", kind="a", description="A.")
        e2 = CatalogEntry(name="b", kind="b", description="B.")
        register_catalog_entry("a", e1)
        register_catalog_entry("b", e2)
        assert get_catalog_entry("a") is e1
        assert get_catalog_entry("b") is e2


# ------------------------------------------------------------------ #
# list_catalog_entries
# ------------------------------------------------------------------ #


class TestListCatalogEntries:
    def test_empty_registry(self, monkeypatch):
        _isolated_registry(monkeypatch)
        assert list_catalog_entries() == []

    def test_single_entry(self, monkeypatch):
        _isolated_registry(monkeypatch)
        entry = CatalogEntry(name="bootstrap", kind="bootstrap", description="Harden.")
        register_catalog_entry("bootstrap", entry)
        result = list_catalog_entries()
        assert len(result) == 1
        assert result[0] is entry

    def test_multiple_entries_in_registration_order(self, monkeypatch):
        _isolated_registry(monkeypatch)
        e1 = CatalogEntry(name="first", kind="first", description="First.")
        e2 = CatalogEntry(name="second", kind="second", description="Second.")
        e3 = CatalogEntry(name="third", kind="third", description="Third.")
        register_catalog_entry("first", e1)
        register_catalog_entry("second", e2)
        register_catalog_entry("third", e3)
        result = list_catalog_entries()
        assert [e.kind for e in result] == ["first", "second", "third"]

    def test_returns_list_not_view(self, monkeypatch):
        _isolated_registry(monkeypatch)
        result = list_catalog_entries()
        assert isinstance(result, list)


# ------------------------------------------------------------------ #
# With outputs and step templates
# ------------------------------------------------------------------ #


class TestCatalogEntryWithOutputs:
    def test_entry_with_outputs(self, monkeypatch):
        _isolated_registry(monkeypatch)
        entry = CatalogEntry(
            name="postgres_ensure",
            kind="postgres_ensure",
            description="Ensure PostgreSQL resources.",
            outputs=[
                OutputTemplate(
                    name="database_url",
                    description="Connection string.",
                    example="postgres://user:***@localhost:5432/mydb",
                )
            ],
        )
        register_catalog_entry("postgres_ensure", entry)
        result = get_catalog_entry("postgres_ensure")
        assert len(result.outputs) == 1
        assert result.outputs[0].name == "database_url"
        assert result.outputs[0].example == "postgres://user:***@localhost:5432/mydb"

    def test_entry_with_step_templates(self, monkeypatch):
        _isolated_registry(monkeypatch)
        entry = CatalogEntry(
            name="bootstrap",
            kind="bootstrap",
            description="Bootstrap.",
            step_templates=[
                StepTemplate(
                    id="wireguard_setup",
                    description="Configure WireGuard.",
                    condition={"field_present": "wireguard.enabled"},
                )
            ],
        )
        register_catalog_entry("bootstrap", entry)
        result = get_catalog_entry("bootstrap")
        assert len(result.step_templates) == 1
        assert result.step_templates[0].id == "wireguard_setup"


# ------------------------------------------------------------------ #
# Addon simulation — addon registers an entry after built-ins
# ------------------------------------------------------------------ #


class TestAddonRegistration:
    def test_addon_entry_appears_in_list(self, monkeypatch):
        """Simulate an addon registering a catalog entry after built-ins."""
        _isolated_registry(monkeypatch)

        # Register a built-in first
        builtin = CatalogEntry(name="bootstrap", kind="bootstrap", description="Built-in kind.")
        register_catalog_entry("bootstrap", builtin)

        # Then an addon registers its own entry
        addon_entry = CatalogEntry(
            name="custom_deploy",
            kind="custom_deploy",
            description="Custom deployment via external addon.",
            outputs=[
                OutputTemplate(
                    name="deploy_url",
                    description="Public URL of the deployed application.",
                    example="https://myapp.example.com",
                )
            ],
        )
        register_catalog_entry("custom_deploy", addon_entry)

        result = list_catalog_entries()
        kinds = [e.kind for e in result]
        assert "bootstrap" in kinds
        assert "custom_deploy" in kinds
        # Built-in should appear before addon (registration order)
        assert kinds.index("bootstrap") < kinds.index("custom_deploy")

    def test_addon_entry_accessible_via_get(self, monkeypatch):
        _isolated_registry(monkeypatch)
        addon_entry = CatalogEntry(
            name="custom_deploy", kind="custom_deploy", description="Addon kind."
        )
        register_catalog_entry("custom_deploy", addon_entry)
        assert get_catalog_entry("custom_deploy") is addon_entry


# ------------------------------------------------------------------ #
# Integration — built-in kinds visible after load_addons()
# ------------------------------------------------------------------ #


class TestBuiltinCatalogEntries:
    def test_bootstrap_registered_after_load_addons(self):
        from loft_cli_core.registry import load_addons

        load_addons()
        entry = get_catalog_entry("bootstrap")
        assert entry is not None
        assert entry.kind == "bootstrap"

    def test_all_builtin_kinds_registered(self):
        from loft_cli_core.registry import load_addons

        load_addons()
        entries = list_catalog_entries()
        kinds = {e.kind for e in entries}
        expected_kinds = {
            "bootstrap",
            "service",
            "file_template",
            "compose_project",
            "stack",
            "http_check",
            "backup_job",
            "systemd_unit",
            "systemd_timer",
            "postgres_ensure",
            "package",
        }
        assert expected_kinds.issubset(kinds)

    def test_bootstrap_has_outputs(self):
        from loft_cli_core.registry import load_addons

        load_addons()
        entry = get_catalog_entry("bootstrap")
        output_names = {o.name for o in entry.outputs}
        assert "ssh_alias" in output_names
        assert "ssh_port" in output_names

    def test_all_outputs_have_nonempty_example(self):
        from loft_cli_core.registry import load_addons

        load_addons()
        for entry in list_catalog_entries():
            for output in entry.outputs:
                assert (
                    output.example
                ), f"OutputTemplate '{output.name}' on kind '{entry.kind}' has empty example"

    def test_output_names_unique_per_kind(self):
        from loft_cli_core.registry import load_addons

        load_addons()
        for entry in list_catalog_entries():
            names = [o.name for o in entry.outputs]
            assert len(names) == len(
                set(names)
            ), f"Kind '{entry.kind}' has duplicate output names: {names}"

    def test_registry_symbols_accessible_from_init(self):
        """Verify addon API surface: all symbols accessible from registry __init__."""
        from loft_cli_core.registry import (
            CatalogEntry,
            OutputTemplate,
            StepTemplate,
            get_catalog_entry,
            list_catalog_entries,
            register_catalog_entry,
        )

        assert callable(register_catalog_entry)
        assert callable(get_catalog_entry)
        assert callable(list_catalog_entries)
        assert CatalogEntry is not None
        assert StepTemplate is not None
        assert OutputTemplate is not None


# ------------------------------------------------------------------ #
# FieldTemplate and GroupTemplate model tests
# ------------------------------------------------------------------ #


class TestFieldTemplate:
    def test_field_template_minimal(self):
        ft = FieldTemplate(name="host.address", type="str")
        assert ft.name == "host.address"
        assert ft.type == "str"
        assert ft.required is False
        assert ft.description == ""
        assert ft.default is None
        assert ft.placeholder == ""
        assert ft.options == []
        assert ft.group == ""

    def test_field_template_full(self):
        ft = FieldTemplate(
            name="firewall.provider",
            type="str",
            required=True,
            description="Firewall provider to use.",
            default="ufw",
            placeholder="e.g. ufw",
            options=["ufw", "nftables"],
            group="firewall",
        )
        assert ft.required is True
        assert ft.default == "ufw"
        assert ft.options == ["ufw", "nftables"]
        assert ft.group == "firewall"

    def test_field_template_extra_forbid(self):
        with pytest.raises(ValidationError):
            FieldTemplate(name="x", type="str", bad_field="oops")


class TestGroupTemplate:
    def test_group_template_minimal(self):
        gt = GroupTemplate(name="meta", label="Meta")
        assert gt.name == "meta"
        assert gt.label == "Meta"
        assert gt.description == ""

    def test_group_template_with_description(self):
        gt = GroupTemplate(
            name="timer", label="Timer Settings", description="Configure the schedule."
        )
        assert gt.description == "Configure the schedule."

    def test_group_template_extra_forbid(self):
        with pytest.raises(ValidationError):
            GroupTemplate(name="x", label="X", bad_field="oops")


class TestStepTemplateGroup:
    def test_step_template_has_group_field(self):
        step = StepTemplate(id="setup", description="Set up.", group="security")
        assert step.group == "security"

    def test_step_template_group_defaults_empty(self):
        step = StepTemplate(id="setup", description="Set up.")
        assert step.group == ""


class TestCatalogEntryWithFieldsAndGroups:
    def test_entry_with_fields(self):
        entry = CatalogEntry(
            name="test",
            kind="test",
            description="Test.",
            fields=[
                FieldTemplate(name="host.address", type="str", required=True, group="host"),
                FieldTemplate(name="ssh.port", type="int", default=2222, group="ssh"),
            ],
        )
        assert len(entry.fields) == 2
        assert entry.fields[0].name == "host.address"
        assert entry.fields[1].default == 2222

    def test_entry_with_groups(self):
        entry = CatalogEntry(
            name="test",
            kind="test",
            description="Test.",
            groups=[
                GroupTemplate(name="host", label="Host"),
                GroupTemplate(name="ssh", label="SSH Settings"),
            ],
        )
        assert len(entry.groups) == 2
        assert entry.groups[0].name == "host"


# ------------------------------------------------------------------ #
# Integration — validate structure of all built-in catalog entries
# ------------------------------------------------------------------ #


class TestBuiltinCatalogStructure:
    """Validate that all built-in catalog entries have well-formed fields, groups, and steps."""

    @pytest.fixture(autouse=True)
    def _load(self):
        from loft_cli_core.registry import load_addons

        load_addons()

    def test_all_kinds_have_fields(self):
        for entry in list_catalog_entries():
            assert len(entry.fields) > 0, f"Kind '{entry.kind}' has no fields"

    def test_all_kinds_have_groups(self):
        for entry in list_catalog_entries():
            assert len(entry.groups) > 0, f"Kind '{entry.kind}' has no groups"

    def test_all_fields_have_type(self):
        for entry in list_catalog_entries():
            for field in entry.fields:
                assert field.type, f"Field '{field.name}' in kind '{entry.kind}' has no type"

    def test_field_names_unique_per_kind(self):
        for entry in list_catalog_entries():
            names = [f.name for f in entry.fields]
            assert len(names) == len(set(names)), (
                f"Kind '{entry.kind}' has duplicate field names: "
                f"{[n for n in names if names.count(n) > 1]}"
            )

    def test_group_names_unique_per_kind(self):
        for entry in list_catalog_entries():
            names = [g.name for g in entry.groups]
            assert len(names) == len(set(names)), f"Kind '{entry.kind}' has duplicate group names"

    def test_field_groups_reference_valid_groups(self):
        """Every field.group value should match a GroupTemplate.name (or be empty)."""
        for entry in list_catalog_entries():
            group_names = {g.name for g in entry.groups}
            for field in entry.fields:
                if field.group:
                    assert field.group in group_names, (
                        f"Field '{field.name}' in kind '{entry.kind}' references "
                        f"group '{field.group}' which doesn't exist. "
                        f"Available: {group_names}"
                    )

    def test_step_groups_reference_valid_groups(self):
        """Every step.group value should match a GroupTemplate.name (or be empty)."""
        for entry in list_catalog_entries():
            group_names = {g.name for g in entry.groups}
            for step in entry.step_templates:
                if step.group:
                    assert step.group in group_names, (
                        f"Step '{step.id}' in kind '{entry.kind}' references "
                        f"group '{step.group}' which doesn't exist. "
                        f"Available: {group_names}"
                    )

    def test_all_fields_have_description(self):
        """Every field extracted from Pydantic models should have a description."""
        for entry in list_catalog_entries():
            for field in entry.fields:
                # Skip structural fields (kind, meta) that may not have descriptions
                if field.name in ("kind", "meta") or field.type.startswith("Literal["):
                    continue
                # Nested model references (capitalized type) may lack descriptions
                if field.type[0].isupper() and "." not in field.name:
                    continue
                assert (
                    field.description
                ), f"Field '{field.name}' in kind '{entry.kind}' has no description"

    def test_fields_with_options_have_nonempty_lists(self):
        for entry in list_catalog_entries():
            for field in entry.fields:
                if field.options:
                    assert len(field.options) > 0
                    assert all(isinstance(o, str) for o in field.options)

    def test_field_types_are_known_python_types(self):
        """Field types should be recognizable Python type strings."""
        known_prefixes = ("str", "int", "bool", "float", "list[", "dict[", "Literal[")
        for entry in list_catalog_entries():
            for field in entry.fields:
                # Nested model types (e.g. MetaBlock) are also valid
                if field.type[0].isupper():
                    continue
                assert any(field.type.startswith(p) for p in known_prefixes), (
                    f"Field '{field.name}' in kind '{entry.kind}' has "
                    f"unexpected type '{field.type}'"
                )

    def test_bootstrap_is_singleton(self):
        entry = get_catalog_entry("bootstrap")
        assert entry.max_per_server == 1

    def test_service_is_singleton(self):
        entry = get_catalog_entry("service")
        assert entry.max_per_server == 1

    def test_no_angle_bracket_pseudo_tokens_in_code_blocks(self):
        """Contract: code_block placeholders use `{{field.path}}`, not `<foo>` pseudo-tokens.

        Consumers of the catalog (e.g. the website) substitute `{{field.path}}` tokens
        against spec data at render time. Angle-bracket pseudo-tokens like `<owner>` look
        like placeholders but cannot be interpolated, so they show up verbatim in the UI.
        """
        import re

        pseudo_token = re.compile(r"<[a-z_][a-z0-9_.]*>")
        offenders: list[str] = []
        for entry in list_catalog_entries():
            for step in entry.step_templates:
                if step.code_block and pseudo_token.search(step.code_block):
                    matches = pseudo_token.findall(step.code_block)
                    offenders.append(f"{entry.kind}.{step.id}: {matches}")
        assert not offenders, (
            "Found angle-bracket pseudo-tokens in code_block (use {{field.path}} instead):\n"
            + "\n".join(offenders)
        )

    def test_multi_instance_kinds_have_no_limit(self):
        multi_kinds = [
            "file_template",
            "compose_project",
            "stack",
            "http_check",
            "backup_job",
            "systemd_unit",
            "systemd_timer",
            "postgres_ensure",
            "package",
        ]
        for kind in multi_kinds:
            entry = get_catalog_entry(kind)
            assert (
                entry.max_per_server is None
            ), f"Kind '{kind}' should have max_per_server=None but got {entry.max_per_server}"
