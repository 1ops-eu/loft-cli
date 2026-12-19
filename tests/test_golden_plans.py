"""Golden dry-run tests: verify plan output stays stable across refactors."""

import subprocess
from pathlib import Path

import pytest

GOLDEN_DIR = Path(__file__).parent / "golden"


def golden_cases():
    """Discover all golden test directories."""
    if not GOLDEN_DIR.exists():
        return []
    return sorted(
        d for d in GOLDEN_DIR.iterdir() if d.is_dir() and (d / "expected_plan.txt").exists()
    )


@pytest.mark.parametrize(
    "golden_case",
    golden_cases(),
    ids=lambda d: d.name,
)
def test_golden_plan(golden_case):
    """Plan output for a spec must match the golden snapshot."""
    # Find the YAML spec file
    yamls = list(golden_case.glob("*.yaml")) + list(golden_case.glob("*.yml"))
    assert yamls, f"No YAML spec found in {golden_case}"
    spec_file = yamls[0]

    expected = (golden_case / "expected_plan.txt").read_text()

    result = subprocess.run(
        ["loft-cli", "plan", str(spec_file)],
        capture_output=True,
        text=True,
        timeout=30,
    )

    actual = result.stdout
    assert actual.strip() == expected.strip(), (
        f"Golden plan mismatch for {golden_case.name}.\n"
        f"To update: make golden-update\n"
        f"--- EXPECTED ---\n{expected[:500]}\n"
        f"--- ACTUAL ---\n{actual[:500]}"
    )
