"""Command-line interface for standardslint."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click

from standardslint import __version__
from standardslint.conflicts import ConflictExplainer
from standardslint.engine import LintEngine, Severity
from standardslint.parser import parse_spec_file
from standardslint.proposal_rubric import ProposalRubric
from standardslint.tutorial_report import format_tutorial_thermal_table, tutorial_summary


def _format_finding(finding) -> str:
    return (
        f"[{finding.severity.value.upper():7}] {finding.profile:15} "
        f"{finding.section}.{finding.field}: {finding.message} "
        f"(actual={finding.actual!r}, expected {finding.expected})"
    )


@click.group()
@click.version_option(__version__, prog_name="standardslint")
def main() -> None:
    """Multi-agency ICD/spec linter for GCSP multicultural integration."""


@main.command("lint")
@click.option("--spec", "spec_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option(
    "--profiles",
    required=True,
    help="Comma-separated profile names or 'all' for every built-in pack",
)
@click.option("--tutorial", is_flag=True, help="Lint the spec against each built-in profile separately")
@click.option("--json", "as_json", is_flag=True, help="Emit machine-readable JSON")
def lint_cmd(spec_path: Path, profiles: str, tutorial: bool, as_json: bool) -> None:
    """Lint an interface spec against one or more agency rule packs."""
    spec = parse_spec_file(spec_path)
    engine = LintEngine()
    profile_list = [p.strip() for p in profiles.split(",") if p.strip()]

    if tutorial:
        reports = engine.lint_tutorial(spec)
        if as_json:
            payload = {
                name: {
                    "passed": report.passed,
                    "blockers": report.blocker_count,
                    "majors": report.major_count,
                    "infos": report.info_count,
                    "findings": [f.to_dict() for f in report.findings],
                }
                for name, report in reports.items()
            }
            click.echo(json.dumps(payload, indent=2))
        else:
            click.echo(f"Tutorial lint: {spec.name}\n")
            click.echo(tutorial_summary(reports))
            click.echo()
            click.echo(format_tutorial_thermal_table(spec, engine))
            click.echo()
            for name, report in reports.items():
                status = "PASS" if report.passed else "FAIL"
                click.echo(
                    f"=== {name} [{status}] "
                    f"(blockers={report.blocker_count}, major={report.major_count}, info={report.info_count}) ==="
                )
                if not report.findings:
                    click.echo("  No findings.")
                for finding in report.findings:
                    click.echo(f"  {_format_finding(finding)}")
                click.echo()
        sys.exit(0 if all(r.passed for r in reports.values()) else 1)

    report = engine.lint(spec, profile_list)
    if as_json:
        click.echo(
            json.dumps(
                {
                    "spec": spec.name,
                    "passed": report.passed,
                    "blockers": report.blocker_count,
                    "majors": report.major_count,
                    "infos": report.info_count,
                    "findings": [f.to_dict() for f in report.findings],
                },
                indent=2,
            )
        )
    else:
        status = "PASS" if report.passed else "FAIL"
        click.echo(f"Lint {spec.name}: {status}")
        click.echo(
            f"Profiles: {profiles} | "
            f"blockers={report.blocker_count} major={report.major_count} info={report.info_count}"
        )
        for finding in report.findings:
            click.echo(_format_finding(finding))

    sys.exit(0 if report.passed else 1)


@main.command("conflicts")
@click.option("--spec", "spec_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--profiles", default="all", help="Comma-separated profiles or 'all'")
@click.option("--json", "as_json", is_flag=True)
def conflicts_cmd(spec_path: Path, profiles: str, as_json: bool) -> None:
    """Explain cross-profile conflicts for a spec."""
    spec = parse_spec_file(spec_path)
    engine = LintEngine()
    explainer = ConflictExplainer(engine)
    profile_list = [p.strip() for p in profiles.split(",") if p.strip()]
    conflicts = explainer.explain(spec, profile_list)

    if as_json:
        click.echo(json.dumps([c.to_dict() for c in conflicts], indent=2))
    else:
        click.echo(f"Cross-profile conflicts for {spec.name}: {len(conflicts)}")
        for conflict in conflicts:
            click.echo(f"\n{conflict.section}.{conflict.field}")
            click.echo(f"  Profiles: {', '.join(conflict.profiles)}")
            click.echo(f"  Constraints: {conflict.constraint_summary}")
            click.echo(f"  {conflict.explanation}")
            click.echo(f"  Suggested resolution: {conflict.suggested_resolution}")


@main.command("score")
@click.option("--spec", "spec_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--profiles", default="all")
@click.option("--json", "as_json", is_flag=True)
def score_cmd(spec_path: Path, profiles: str, as_json: bool) -> None:
    """Score a proposal against the multi-agency rubric."""
    spec = parse_spec_file(spec_path)
    rubric = ProposalRubric()
    profile_list = [p.strip() for p in profiles.split(",") if p.strip()]
    result = rubric.score(spec, profile_list)

    if as_json:
        click.echo(json.dumps(result.to_dict(), indent=2))
    else:
        click.echo(f"Proposal score for {spec.name}: {result.total}/{result.max_score} ({result.grade})")
        for name, value in result.breakdown.items():
            click.echo(f"  {name}: {value:.1f}")
        for note in result.notes:
            click.echo(f"  note: {note}")


@main.command("profiles")
def profiles_cmd() -> None:
    """List available built-in rule packs."""
    for name in LintEngine().resolve_profiles(["all"]):
        click.echo(f"{name.profile:20} {name.agency:6} {name.description}")


if __name__ == "__main__":
    main()
