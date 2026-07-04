"""Profile section coverage and rubric score regression (Tasks 10.3.5–10.3.6)."""

from __future__ import annotations

from pathlib import Path

from standardslint.engine import LintEngine
from standardslint.parser import parse_spec_file
from standardslint.proposal_rubric import ProposalRubric

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"

LINTABLE_SECTIONS = ("thermal", "latency", "connector", "autonomy")

# Deliberately update if a legitimate rule-pack edit shifts readiness scoring.
PINNED_AUTONOMY_HANDOFF_SCORE = 73.0


def test_every_profile_covers_all_lintable_sections():
    """Each agency pack must model thermal, latency, connector, and autonomy."""
    engine = LintEngine()
    packs = engine.resolve_profiles(["all"])
    for pack in packs:
        for section in LINTABLE_SECTIONS:
            assert section in pack.rules, (
                f"{pack.profile} missing section '{section}' — "
                "cross-profile comparison would treat omission as 'no concern'."
            )
            section_rules = pack.rules[section]
            assert section_rules, f"{pack.profile}.{section} has no rules"
            for field, rule in section_rules.items():
                assert "severity" in rule, (
                    f"{pack.profile}.{section}.{field} missing severity"
                )


def test_autonomy_handoff_rubric_score_regression():
    spec = parse_spec_file(EXAMPLES / "autonomy_handoff.yaml")
    score = ProposalRubric().score(spec, ["all"])
    assert score.percentage == PINNED_AUTONOMY_HANDOFF_SCORE
    assert score.grade == "A"
