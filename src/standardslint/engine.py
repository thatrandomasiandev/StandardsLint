"""Lint engine applying agency rule packs to interface specs.

Built-in rule packs are illustrative heritage-style thresholds for GCSP portfolio
demonstration. They are not verbatim reproductions of published agency standards.
See README "Rule pack provenance" and each profile YAML header comment.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

import yaml

from standardslint.parser import InterfaceSpec

PROFILES_DIR = Path(__file__).parent / "profiles"
BUILTIN_PROFILES = ("nasa_npr", "ecss", "jaxa_heritage", "isro_heritage")


class Severity(str, Enum):
    BLOCKER = "blocker"
    MAJOR = "major"
    INFO = "info"

    @property
    def rank(self) -> int:
        return {Severity.BLOCKER: 3, Severity.MAJOR: 2, Severity.INFO: 1}[self]


@dataclass(frozen=True)
class LintFinding:
    profile: str
    agency: str
    section: str
    field: str
    severity: Severity
    message: str
    actual: Any
    expected: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "profile": self.profile,
            "agency": self.agency,
            "section": self.section,
            "field": self.field,
            "severity": self.severity.value,
            "message": self.message,
            "actual": self.actual,
            "expected": self.expected,
        }


@dataclass
class LintReport:
    spec_name: str
    findings: list[LintFinding] = field(default_factory=list)

    @property
    def blocker_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.BLOCKER)

    @property
    def major_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.MAJOR)

    @property
    def info_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.INFO)

    @property
    def passed(self) -> bool:
        return self.blocker_count == 0

    def merge(self, other: LintReport) -> LintReport:
        return LintReport(
            spec_name=self.spec_name,
            findings=self.findings + other.findings,
        )


@dataclass
class RulePack:
    profile: str
    agency: str
    description: str
    rules: dict[str, dict[str, dict[str, Any]]]


def _parse_severity(value: str) -> Severity:
    try:
        return Severity(value.lower())
    except ValueError as exc:
        raise ValueError(f"Invalid severity {value!r}; expected blocker, major, or info") from exc


def load_profile(name: str, profiles_dir: Path | None = None) -> RulePack:
    """Load a rule pack by profile name."""
    base = profiles_dir or PROFILES_DIR
    path = base / f"{name}.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"Profile not found: {name} (looked for {path})")

    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Profile {name} must be a YAML mapping")

    return RulePack(
        profile=raw["profile"],
        agency=raw.get("agency", "Unknown"),
        description=raw.get("description", ""),
        rules=raw.get("rules", {}),
    )


def list_profiles(profiles_dir: Path | None = None) -> list[str]:
    base = profiles_dir or PROFILES_DIR
    return sorted(p.stem for p in base.glob("*.yaml"))


class LintEngine:
    """Apply one or more agency profiles to an interface specification."""

    def __init__(self, profiles_dir: Path | None = None) -> None:
        self.profiles_dir = profiles_dir or PROFILES_DIR

    def resolve_profiles(self, names: list[str]) -> list[RulePack]:
        if not names:
            raise ValueError("At least one profile is required")
        if len(names) == 1 and names[0].lower() == "all":
            names = list_profiles(self.profiles_dir)
        return [load_profile(name, self.profiles_dir) for name in names]

    def lint(self, spec: InterfaceSpec, profile_names: list[str]) -> LintReport:
        report = LintReport(spec_name=spec.name)
        for pack in self.resolve_profiles(profile_names):
            report.findings.extend(self._lint_against_profile(spec, pack))
        return report

    def lint_tutorial(self, spec: InterfaceSpec) -> dict[str, LintReport]:
        """Lint the same spec against all built-in profiles (tutorial mode)."""
        return {
            name: self.lint(spec, [name])
            for name in BUILTIN_PROFILES
        }

    def _lint_against_profile(self, spec: InterfaceSpec, pack: RulePack) -> list[LintFinding]:
        findings: list[LintFinding] = []
        for section, field_rules in pack.rules.items():
            section_values = spec.section_dict(section)
            for field_name, rule in field_rules.items():
                findings.extend(
                    self._evaluate_rule(
                        pack=pack,
                        section=section,
                        field_name=field_name,
                        actual=section_values.get(field_name),
                        rule=rule,
                    )
                )
        return findings

    def _evaluate_rule(
        self,
        pack: RulePack,
        section: str,
        field_name: str,
        actual: Any,
        rule: dict[str, Any],
    ) -> list[LintFinding]:
        severity = _parse_severity(rule.get("severity", "major"))
        message = rule.get("message", f"{section}.{field_name} violates {pack.profile}")
        findings: list[LintFinding] = []

        if actual is None:
            if rule.get("required"):
                findings.append(
                    LintFinding(
                        profile=pack.profile,
                        agency=pack.agency,
                        section=section,
                        field=field_name,
                        severity=severity,
                        message=f"Missing required field: {section}.{field_name}",
                        actual=None,
                        expected="present",
                    )
                )
            return findings

        if "min" in rule and actual < rule["min"]:
            findings.append(
                LintFinding(
                    profile=pack.profile,
                    agency=pack.agency,
                    section=section,
                    field=field_name,
                    severity=severity,
                    message=message,
                    actual=actual,
                    expected=f">= {rule['min']}",
                )
            )

        if "max" in rule and actual > rule["max"]:
            findings.append(
                LintFinding(
                    profile=pack.profile,
                    agency=pack.agency,
                    section=section,
                    field=field_name,
                    severity=severity,
                    message=message,
                    actual=actual,
                    expected=f"<= {rule['max']}",
                )
            )

        if "allowed" in rule and actual not in rule["allowed"]:
            allowed = ", ".join(str(v) for v in rule["allowed"])
            findings.append(
                LintFinding(
                    profile=pack.profile,
                    agency=pack.agency,
                    section=section,
                    field=field_name,
                    severity=severity,
                    message=message,
                    actual=actual,
                    expected=f"one of [{allowed}]",
                )
            )

        return findings
