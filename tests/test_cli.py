"""CLI integration tests for standardslint commands."""

from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from standardslint.cli import main

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def test_cli_profiles_lists_builtin_packs():
    result = CliRunner().invoke(main, ["profiles"])
    assert result.exit_code == 0
    assert "nasa_npr" in result.output
    assert "ecss" in result.output
    assert "jaxa_heritage" in result.output
    assert "isro_heritage" in result.output


def test_cli_lint_rover_thermal_fails_nasa():
    spec = EXAMPLES / "rover_thermal.yaml"
    result = CliRunner().invoke(main, ["lint", "--spec", str(spec), "--profiles", "nasa_npr"])
    assert result.exit_code == 1
    assert "FAIL" in result.output
    assert "thermal.max_operating_temp_c" in result.output


def test_cli_lint_comms_latency_passes_nasa_json():
    spec = EXAMPLES / "comms_latency.yaml"
    result = CliRunner().invoke(
        main, ["lint", "--spec", str(spec), "--profiles", "nasa_npr", "--json"]
    )
    assert result.exit_code == 0
    assert '"passed": true' in result.output


def test_cli_lint_tutorial_mode_four_profiles():
    spec = EXAMPLES / "rover_thermal.yaml"
    result = CliRunner().invoke(
        main, ["lint", "--spec", str(spec), "--profiles", "all", "--tutorial"]
    )
    assert result.exit_code == 1
    assert "nasa_npr" in result.output
    assert "ecss" in result.output
    assert "jaxa_heritage" in result.output
    assert "isro_heritage" in result.output


def test_cli_conflicts_rover_thermal():
    spec = EXAMPLES / "rover_thermal.yaml"
    result = CliRunner().invoke(
        main, ["conflicts", "--spec", str(spec), "--profiles", "all", "--json"]
    )
    assert result.exit_code == 0
    assert "thermal" in result.output
    assert "max_operating_temp_c" in result.output


def test_cli_score_autonomy_handoff():
    spec = EXAMPLES / "autonomy_handoff.yaml"
    result = CliRunner().invoke(
        main, ["score", "--spec", str(spec), "--profiles", "all", "--json"]
    )
    assert result.exit_code == 0
    assert '"total"' in result.output
    assert '"grade"' in result.output
