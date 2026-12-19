"""Contract tests for ``StepTemplate.code_block`` placeholders.

Every ``StepTemplate.code_block`` string published through the catalog
must use a single placeholder convention — Jinja-style ``{{dotted.field.path}}``
referencing the kind's own spec fields — so that downstream consumers
(the 1ops website SpecEditor, docs renderers, external addons) can
faithfully interpolate user-entered values into the displayed code block.

These tests run against the live catalog after ``load_addons()`` so that
all built-in kinds (and any registered first-class services) are covered
automatically.
"""

from __future__ import annotations

import re

import pytest

from loft_cli_core.registry import list_catalog_entries, load_addons

# Angle-bracket pseudo-tokens like ``<url>`` look like placeholders but
# cannot be interpolated.  Real shell tokens such as ``</dev/null`` or
# redirections start with a different character class and are not matched.
_PSEUDO_TOKEN = re.compile(r"<[a-z_][a-z0-9_.]*>")

# Jinja-style placeholders; we only look at simple dotted paths here —
# anything involving filters, function calls, or whitespace-wrapped
# expressions is not part of the contract this test enforces.
_JINJA_TOKEN = re.compile(r"{{\s*([a-zA-Z_][a-zA-Z0-9_.]*)\s*}}")


def _catalog_entries():
    load_addons()
    return list_catalog_entries()


@pytest.fixture(scope="module")
def catalog_entries():
    return _catalog_entries()


def _iter_code_blocks(entries):
    for entry in entries:
        for step in entry.step_templates:
            if step.code_block:
                yield entry, step


def test_no_angle_bracket_pseudo_tokens_in_code_blocks(catalog_entries):
    """Requirement 1: reject any ``<identifier>`` token in ``code_block`` strings.

    Shell redirections like ``</dev/null`` and printf format specifiers like
    ``'%{http_code}'`` are untouched because they do not match the pseudo-token
    pattern (identifier starting with a lowercase letter or underscore).
    """
    offenders: list[str] = []
    for entry, step in _iter_code_blocks(catalog_entries):
        matches = _PSEUDO_TOKEN.findall(step.code_block)
        if matches:
            offenders.append(f"{entry.name}.{step.id}: {matches}")
    assert not offenders, (
        "Found angle-bracket pseudo-tokens in code_block "
        "(use {{field.path}} instead):\n" + "\n".join(offenders)
    )


def _path_resolves(path: str, field_names: set[str]) -> bool:
    """True if *path* matches a known field or is a prefix of a nested one."""
    if path in field_names:
        return True
    prefix = path + "."
    return any(fn.startswith(prefix) for fn in field_names)


def test_jinja_placeholders_resolve_to_spec_fields(catalog_entries):
    """Requirement 2: every ``{{path}}`` resolves to a real field on the entry.

    Walks the placeholder paths against ``CatalogEntry.fields`` (name matching
    only — no runtime instantiation needed).  A placeholder is valid when it
    either matches a field name exactly or is a prefix of at least one nested
    field (e.g. ``admin_user`` is valid because ``admin_user.name`` exists).
    """
    offenders: list[str] = []
    for entry, step in _iter_code_blocks(catalog_entries):
        field_names = {f.name for f in entry.fields}
        for path in _JINJA_TOKEN.findall(step.code_block):
            if not _path_resolves(path, field_names):
                offenders.append(f"{entry.name}.{step.id}: {{{{{path}}}}}")
    assert (
        not offenders
    ), "Found Jinja placeholders that do not map to a real spec field:\n" + "\n".join(offenders)
