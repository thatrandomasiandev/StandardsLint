"""Tests for the standardslint package."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from standardslint.conflicts import ConflictExplainer
from standardslint.engine import LintEngine, Severity, load_profile
from standardslint.parser import parse_spec_file, parse_spec_text
from standardslint.proposal_rubric import ProposalRubric

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def test_parse_rover_thermal_spec():
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    assert spec.name == "Rover Avionics Thermal Interface"
    assert spec.thermal.max_operating_temp_c == 85
    assert spec.connector.derating_factor == 0.72
    assert spec.autonomy.fallback_mode == "degraded_ops"


def test_parse_rejects_missing_name():
    with pytest.raises(ValueError, match="requires a non-empty 'name'"):
        parse_spec_text("thermal:\n  max_operating_temp_c: 50\n")


def test_load_all_builtin_profiles():
    engine = LintEngine()
    packs = engine.resolve_profiles(["all"])
    names = {p.profile for p in packs}
    assert names == {"nasa_npr", "ecss", "jaxa_heritage", "isro_heritage"}


def test_nasa_npr_flags_rover_thermal_blockers():
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    report = LintEngine().lint(spec, ["nasa_npr"])
    assert not report.passed
    assert report.blocker_count >= 2
    fields = {(f.section, f.field) for f in report.findings if f.severity == Severity.BLOCKER}
    assert ("thermal", "max_operating_temp_c") in fields


def test_comms_latency_passes_nasa_npr():
    spec = parse_spec_file(EXAMPLES / "comms_latency.yaml")
    report = LintEngine().lint(spec, ["nasa_npr"])
    assert report.passed
    assert report.blocker_count == 0


def test_tutorial_mode_lints_same_spec_against_four_profiles():
    """Tutorial mode runs the same spec against NASA, ECSS, JAXA, and ISRO profiles."""
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    reports = LintEngine().lint_tutorial(spec)
    assert set(reports) == {"nasa_npr", "ecss", "jaxa_heritage", "isro_heritage"}
    assert not reports["nasa_npr"].passed
    assert not reports["ecss"].passed
    assert reports["jaxa_heritage"].blocker_count == 0


def test_lint_all_profiles_combined():
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    report = LintEngine().lint(spec, ["all"])
    profiles_in_findings = {f.profile for f in report.findings}
    assert profiles_in_findings == {"nasa_npr", "ecss", "jaxa_heritage", "isro_heritage"}
    assert report.findings


def test_conflict_explainer_detects_cross_profile_issues():
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    explainer = ConflictExplainer()
    conflicts = explainer.explain(spec, ["all"])
    assert conflicts
    fields = {(c.section, c.field) for c in conflicts}
    assert ("thermal", "max_operating_temp_c") in fields
    assert any("NASA" in c.explanation or "conservative" in c.explanation for c in conflicts)


def test_conflict_suggested_resolution_stricter_wins_for_thermal():
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    conflicts = ConflictExplainer().explain(spec, ["all"])
    thermal = next(c for c in conflicts if c.section == "thermal" and c.field == "max_operating_temp_c")
    assert thermal.suggested_resolution
    assert "stricter" in thermal.suggested_resolution.lower()


def test_conflict_suggested_resolution_philosophy_divergence_for_fallback():
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    conflicts = ConflictExplainer().explain(spec, ["all"])
    fallback = next(c for c in conflicts if c.section == "autonomy" and c.field == "fallback_mode")
    assert fallback.suggested_resolution
    lowered = fallback.suggested_resolution.lower()
    assert "waiver" in lowered or "joint" in lowered or "philosophy" in lowered


def test_proposal_rubric_scores_rover_thermal():
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    score = ProposalRubric().score(spec, ["all"])
    assert 0 <= score.total <= 100
    assert score.grade in {"A", "B", "C", "D", "F"}
    assert "compliance" in score.breakdown
    assert score.total < 80


def test_autonomy_handoff_passes_strict_profiles():
    spec = parse_spec_file(EXAMPLES / "autonomy_handoff.yaml")
    report = LintEngine().lint(spec, ["nasa_npr", "ecss"])
    assert report.passed


def test_isro_heritage_profile_loads_and_lints_rover():
    pack = load_profile("isro_heritage")
    assert pack.agency == "ISRO"
    assert "illustrative" in pack.description.lower()
    spec = parse_spec_file(EXAMPLES / "rover_thermal.yaml")
    report = LintEngine().lint(spec, ["isro_heritage"])
    assert report.findings


def test_profile_yaml_structure():
    pack = load_profile("ecss")
    assert pack.agency == "ESA"
    assert "thermal" in pack.rules
    assert pack.rules["latency"]["max_latency_ms"]["max"] == 300


def test_section_dict_omits_none_values():
    spec = parse_spec_file(EXAMPLES / "comms_latency.yaml")
    thermal = spec.section_dict("thermal")
    assert "max_operating_temp_c" in thermal
    assert "min_operating_temp_c" not in thermal
