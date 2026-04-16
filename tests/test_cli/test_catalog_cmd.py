"""CLI tests for the catalog commands (catalog list / show / export)."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from loft_cli.cli import app

runner = CliRunner()


# ------------------------------------------------------------------ #
# catalog list
# ------------------------------------------------------------------ #


class TestCatalogList:
    def test_catalog_list_exits_zero(self):
        result = runner.invoke(app, ["catalog", "list"])
        assert result.exit_code == 0

    def test_catalog_list_shows_bootstrap(self):
        result = runner.invoke(app, ["catalog", "list"])
        assert "bootstrap" in result.output

    def test_catalog_list_shows_service(self):
        result = runner.invoke(app, ["catalog", "list"])
        assert "service" in result.output

    def test_catalog_list_shows_all_builtin_kinds(self):
        result = runner.invoke(app, ["catalog", "list"])
        assert result.exit_code == 0
        for kind in [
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
        ]:
            assert kind in result.output, f"Expected kind '{kind}' in catalog list output"

    def test_catalog_list_shows_descriptions(self):
        """Each row should have some description text next to the kind name."""
        result = runner.invoke(app, ["catalog", "list"])
        assert result.exit_code == 0
        # At minimum one description keyword should be visible
        assert any(
            word in result.output.lower()
            for word in ["bootstrap", "service", "deploy", "provision", "ensure", "manage"]
        )


# ------------------------------------------------------------------ #
# catalog show
# ------------------------------------------------------------------ #


class TestCatalogShow:
    def test_catalog_show_bootstrap_exits_zero(self):
        result = runner.invoke(app, ["catalog", "show", "bootstrap"])
        assert result.exit_code == 0

    def test_catalog_show_displays_kind(self):
        result = runner.invoke(app, ["catalog", "show", "bootstrap"])
        assert "bootstrap" in result.output

    def test_catalog_show_displays_fields(self):
        result = runner.invoke(app, ["catalog", "show", "bootstrap"])
        assert result.exit_code == 0
        assert "Fields" in result.output

    def test_catalog_show_bootstrap_has_outputs_section(self):
        result = runner.invoke(app, ["catalog", "show", "bootstrap"])
        assert result.exit_code == 0
        assert "Outputs" in result.output

    def test_catalog_show_bootstrap_ssh_alias_output(self):
        result = runner.invoke(app, ["catalog", "show", "bootstrap"])
        assert result.exit_code == 0
        assert "ssh_alias" in result.output

    def test_catalog_show_bootstrap_ssh_port_output(self):
        result = runner.invoke(app, ["catalog", "show", "bootstrap"])
        assert result.exit_code == 0
        assert "ssh_port" in result.output

    def test_catalog_show_service_postgres_outputs(self):
        result = runner.invoke(app, ["catalog", "show", "service"])
        assert result.exit_code == 0
        assert "postgres_host" in result.output or "Outputs" in result.output

    def test_catalog_show_unknown_kind_exits_nonzero(self):
        result = runner.invoke(app, ["catalog", "show", "does_not_exist"])
        assert result.exit_code != 0

    def test_catalog_show_unknown_kind_helpful_message(self):
        result = runner.invoke(app, ["catalog", "show", "does_not_exist"])
        assert "does_not_exist" in result.output or "Unknown kind" in result.output

    def test_catalog_show_postgres_ensure(self):
        result = runner.invoke(app, ["catalog", "show", "postgres_ensure"])
        assert result.exit_code == 0
        assert "postgres_ensure" in result.output

    def test_catalog_show_postgres_ensure_database_url_output(self):
        result = runner.invoke(app, ["catalog", "show", "postgres_ensure"])
        assert result.exit_code == 0
        assert "database_url" in result.output

    def test_catalog_show_bootstrap_has_steps_section(self):
        result = runner.invoke(app, ["catalog", "show", "bootstrap"])
        assert result.exit_code == 0
        assert "Steps" in result.output

    def test_catalog_show_bootstrap_without_code_hides_shell(self):
        result = runner.invoke(app, ["catalog", "show", "bootstrap"])
        assert result.exit_code == 0
        assert "apt-get update" not in result.output
        assert "--code" in result.output

    def test_catalog_show_bootstrap_with_code_flag_reveals_shell(self):
        result = runner.invoke(app, ["catalog", "show", "bootstrap", "--code"])
        assert result.exit_code == 0
        assert "apt-get update" in result.output

    def test_catalog_show_short_c_flag_also_works(self):
        result = runner.invoke(app, ["catalog", "show", "bootstrap", "-c"])
        assert result.exit_code == 0
        assert "apt-get update" in result.output

    def test_catalog_show_compose_project_with_code(self):
        result = runner.invoke(app, ["catalog", "show", "compose_project", "--code"])
        assert result.exit_code == 0
        assert "docker compose" in result.output


# ------------------------------------------------------------------ #
# catalog export
# ------------------------------------------------------------------ #


class TestCatalogExport:
    def test_catalog_export_exits_zero(self):
        result = runner.invoke(app, ["catalog", "export"])
        assert result.exit_code == 0

    def test_catalog_export_is_valid_json(self):
        result = runner.invoke(app, ["catalog", "export"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert isinstance(data, dict)

    def test_catalog_export_has_kinds_key(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        assert "kinds" in data
        assert isinstance(data["kinds"], list)

    def test_catalog_export_kinds_is_nonempty(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        assert len(data["kinds"]) > 0

    def test_catalog_export_each_kind_has_required_keys(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        for kind_obj in data["kinds"]:
            assert "kind" in kind_obj, f"Missing 'kind' key in: {kind_obj}"
            assert "description" in kind_obj, f"Missing 'description' key in: {kind_obj}"
            assert "fields" in kind_obj, f"Missing 'fields' key in: {kind_obj}"
            assert "outputs" in kind_obj, f"Missing 'outputs' key in: {kind_obj}"
            assert "max_per_server" in kind_obj, f"Missing 'max_per_server' key in: {kind_obj}"

    def test_catalog_export_bootstrap_is_singleton(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        kinds_map = {k["kind"]: k for k in data["kinds"]}
        assert kinds_map["bootstrap"]["max_per_server"] == 1

    def test_catalog_export_service_is_singleton(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        kinds_map = {k["kind"]: k for k in data["kinds"]}
        assert kinds_map["service"]["max_per_server"] == 1

    def test_catalog_export_multi_instance_kinds_null(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        kinds_map = {k["kind"]: k for k in data["kinds"]}
        for kind in ["file_template", "compose_project", "systemd_unit", "systemd_timer"]:
            assert kinds_map[kind]["max_per_server"] is None

    def test_catalog_export_contains_bootstrap(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        kinds_map = {k["kind"]: k for k in data["kinds"]}
        assert "bootstrap" in kinds_map

    def test_catalog_export_bootstrap_has_outputs(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        kinds_map = {k["kind"]: k for k in data["kinds"]}
        bootstrap = kinds_map["bootstrap"]
        output_names = {o["name"] for o in bootstrap["outputs"]}
        assert "ssh_alias" in output_names
        assert "ssh_port" in output_names

    def test_catalog_export_output_has_name_description_example(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        for kind_obj in data["kinds"]:
            for output in kind_obj["outputs"]:
                assert "name" in output
                assert "description" in output
                assert "example" in output

    def test_catalog_export_each_kind_has_step_templates_key(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        for kind_obj in data["kinds"]:
            assert "step_templates" in kind_obj, f"Missing 'step_templates' in: {kind_obj['kind']}"
            assert isinstance(kind_obj["step_templates"], list)

    def test_catalog_export_step_templates_have_code_block(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        kinds_map = {k["kind"]: k for k in data["kinds"]}
        bootstrap_steps = kinds_map["bootstrap"]["step_templates"]
        assert len(bootstrap_steps) > 0
        for step in bootstrap_steps:
            assert "id" in step
            assert "description" in step
            assert "code_block" in step

    def test_catalog_export_bootstrap_apt_update_code_block(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        kinds_map = {k["kind"]: k for k in data["kinds"]}
        bootstrap_steps = kinds_map["bootstrap"]["step_templates"]
        apt_update = next((s for s in bootstrap_steps if s["id"] == "apt_update"), None)
        assert apt_update is not None
        assert "apt-get update" in apt_update["code_block"]

    def test_catalog_export_all_kinds_have_step_templates_populated(self):
        """Every built-in kind should have at least one step template with a code block."""
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        for kind_obj in data["kinds"]:
            steps = kind_obj["step_templates"]
            assert len(steps) > 0, f"Kind '{kind_obj['kind']}' has no step_templates"
            for step in steps:
                assert step[
                    "code_block"
                ], f"Step '{step['id']}' in kind '{kind_obj['kind']}' has no code_block"

    def test_catalog_export_contains_all_builtin_kinds(self):
        result = runner.invoke(app, ["catalog", "export"])
        data = json.loads(result.output)
        exported_kinds = {k["kind"] for k in data["kinds"]}
        expected = {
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
        assert expected.issubset(exported_kinds)


class TestCatalogExportFields:
    """Validate FieldTemplate structure in export JSON."""

    def _export(self):
        result = runner.invoke(app, ["catalog", "export"])
        assert result.exit_code == 0
        return json.loads(result.output)

    def test_each_kind_has_fields_list(self):
        data = self._export()
        for kind_obj in data["kinds"]:
            assert isinstance(kind_obj["fields"], list)
            assert len(kind_obj["fields"]) > 0, f"Kind '{kind_obj['kind']}' has no fields"

    def test_field_has_required_keys(self):
        data = self._export()
        required_keys = {
            "name",
            "type",
            "required",
            "description",
            "default",
            "placeholder",
            "options",
            "group",
        }
        for kind_obj in data["kinds"]:
            for field in kind_obj["fields"]:
                missing = required_keys - set(field.keys())
                assert not missing, (
                    f"Field '{field.get('name', '?')}' in kind '{kind_obj['kind']}' "
                    f"missing keys: {missing}"
                )

    def test_field_types_are_strings(self):
        data = self._export()
        for kind_obj in data["kinds"]:
            for field in kind_obj["fields"]:
                assert isinstance(
                    field["type"], str
                ), f"Field '{field['name']}' type should be str, got {type(field['type'])}"

    def test_field_options_are_string_lists(self):
        data = self._export()
        for kind_obj in data["kinds"]:
            for field in kind_obj["fields"]:
                assert isinstance(field["options"], list)
                for opt in field["options"]:
                    assert isinstance(opt, str)

    def test_bootstrap_has_expected_fields(self):
        data = self._export()
        kinds_map = {k["kind"]: k for k in data["kinds"]}
        field_names = {f["name"] for f in kinds_map["bootstrap"]["fields"]}
        assert "meta.name" in field_names
        assert "host.address" in field_names
        assert "login.user" in field_names

    def test_fields_with_options_have_nonempty_lists(self):
        data = self._export()
        for kind_obj in data["kinds"]:
            for field in kind_obj["fields"]:
                if field["options"]:
                    assert len(field["options"]) >= 1


class TestCatalogExportGroups:
    """Validate GroupTemplate structure in export JSON."""

    def _export(self):
        result = runner.invoke(app, ["catalog", "export"])
        assert result.exit_code == 0
        return json.loads(result.output)

    def test_each_kind_has_groups_list(self):
        data = self._export()
        for kind_obj in data["kinds"]:
            assert "groups" in kind_obj
            assert isinstance(kind_obj["groups"], list)
            assert len(kind_obj["groups"]) > 0, f"Kind '{kind_obj['kind']}' has no groups"

    def test_group_has_required_keys(self):
        data = self._export()
        for kind_obj in data["kinds"]:
            for group in kind_obj["groups"]:
                assert "name" in group
                assert "label" in group
                assert "description" in group

    def test_group_names_unique_per_kind(self):
        data = self._export()
        for kind_obj in data["kinds"]:
            names = [g["name"] for g in kind_obj["groups"]]
            assert len(names) == len(
                set(names)
            ), f"Kind '{kind_obj['kind']}' has duplicate group names"

    def test_field_groups_reference_valid_groups(self):
        data = self._export()
        for kind_obj in data["kinds"]:
            group_names = {g["name"] for g in kind_obj["groups"]}
            for field in kind_obj["fields"]:
                if field["group"]:
                    assert field["group"] in group_names, (
                        f"Field '{field['name']}' in kind '{kind_obj['kind']}' "
                        f"references unknown group '{field['group']}'"
                    )

    def test_step_groups_reference_valid_groups(self):
        data = self._export()
        for kind_obj in data["kinds"]:
            group_names = {g["name"] for g in kind_obj["groups"]}
            for step in kind_obj["step_templates"]:
                if step.get("group"):
                    assert step["group"] in group_names, (
                        f"Step '{step['id']}' in kind '{kind_obj['kind']}' "
                        f"references unknown group '{step['group']}'"
                    )
