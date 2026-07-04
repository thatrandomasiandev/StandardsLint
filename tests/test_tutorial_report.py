"""Tutorial thermal comparison table (Task 10.3.7)."""

from __future__ import annotations

from pathlib import Path

from standardslint.engine import LintEngine
from standardslint.parser import parse_spec_file
from standardslint.tutorial_report import format_tutorial_thermal_table, tutorial_summary

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def test_tutorial_thermal_table_names_stricter_agency():
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    table = format_tutorial_thermal_table(spec, LintEngine())
    assert "Thermal comparison" in table
    assert "nasa_npr" in table
    assert "ecss" in table
    assert "85" in table
    assert "too hot" in table.lower() or "no" in table.lower()
    assert "Stricter agencies" in table


def test_tutorial_summary_lists_profiles():
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    reports = LintEngine().lint_tutorial(spec)
    summary = tutorial_summary(reports)
    assert "nasa_npr" in summary
    assert "isro_heritage" in summary
