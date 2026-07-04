"""Optional proposal scoring rubric for multi-agency ICD submissions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from standardslint.conflicts import ConflictExplainer
from standardslint.engine import LintEngine, LintReport, Severity
from standardslint.parser import InterfaceSpec


@dataclass
class RubricCriterion:
    name: str
    weight: float
    description: str


@dataclass
class RubricScore:
    total: float
    max_score: float
    grade: str
    breakdown: dict[str, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    @property
    def percentage(self) -> float:
        if self.max_score == 0:
            return 0.0
        return round(100.0 * self.total / self.max_score, 1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "max_score": self.max_score,
            "percentage": self.percentage,
            "grade": self.grade,
            "breakdown": self.breakdown,
            "notes": self.notes,
        }


DEFAULT_CRITERIA = [
    RubricCriterion("compliance", 0.40, "Pass rate across selected agency profiles"),
    RubricCriterion("severity_headroom", 0.25, "Margin below blocker thresholds"),
    RubricCriterion("cross_agency_alignment", 0.20, "Fewer cross-profile conflicts"),
    RubricCriterion("completeness", 0.15, "Required ICD sections populated"),
]


class ProposalRubric:
    """Score an interface proposal for multi-agency review readiness."""

    def __init__(
        self,
        engine: LintEngine | None = None,
        explainer: ConflictExplainer | None = None,
        criteria: list[RubricCriterion] | None = None,
    ) -> None:
        self.engine = engine or LintEngine()
        self.explainer = explainer or ConflictExplainer(self.engine)
        self.criteria = criteria or DEFAULT_CRITERIA
        total_weight = sum(c.weight for c in self.criteria)
        if abs(total_weight - 1.0) > 1e-6:
            raise ValueError(f"Rubric weights must sum to 1.0, got {total_weight}")

    def score(self, spec: InterfaceSpec, profile_names: list[str]) -> RubricScore:
        reports = {
            name: self.engine.lint(spec, [name])
            for name in self._resolve_names(profile_names)
        }
        merged = LintReport(spec_name=spec.name)
        for report in reports.values():
            merged = merged.merge(report)

        conflicts = self.explainer.explain(spec, profile_names)
        breakdown: dict[str, float] = {}
        notes: list[str] = []
        max_score = 100.0

        compliance = self._score_compliance(merged)
        breakdown["compliance"] = compliance * 100
        if merged.blocker_count:
            notes.append(f"{merged.blocker_count} blocker(s) across profiles")

        headroom = self._score_headroom(spec, profile_names)
        breakdown["severity_headroom"] = headroom * 100

        alignment = max(0.0, 1.0 - len(conflicts) / 10.0)
        breakdown["cross_agency_alignment"] = alignment * 100
        if conflicts:
            notes.append(f"{len(conflicts)} cross-profile conflict(s) detected")

        completeness = self._score_completeness(spec)
        breakdown["completeness"] = completeness * 100

        weighted_total = (
            compliance * self._weight("compliance")
            + headroom * self._weight("severity_headroom")
            + alignment * self._weight("cross_agency_alignment")
            + completeness * self._weight("completeness")
        ) * 100

        return RubricScore(
            total=round(weighted_total, 1),
            max_score=max_score,
            grade=self._grade(weighted_total * 100),
            breakdown=breakdown,
            notes=notes,
        )

    def _resolve_names(self, profile_names: list[str]) -> list[str]:
        return [pack.profile for pack in self.engine.resolve_profiles(profile_names)]

    def _weight(self, name: str) -> float:
        for criterion in self.criteria:
            if criterion.name == name:
                return criterion.weight
        raise KeyError(name)

    def _score_compliance(self, report: LintReport) -> float:
        if not report.findings:
            return 1.0
        penalty = (
            report.blocker_count * 0.25
            + report.major_count * 0.10
            + report.info_count * 0.02
        )
        return max(0.0, 1.0 - penalty)

    def _score_headroom(self, spec: InterfaceSpec, profile_names: list[str]) -> float:
        """Estimate margin on numeric fields relative to strictest max constraints."""
        packs = self.engine.resolve_profiles(profile_names)
        margins: list[float] = []

        for pack in packs:
            for section, field_rules in pack.rules.items():
                values = spec.section_dict(section)
                for field_name, rule in field_rules.items():
                    actual = values.get(field_name)
                    if actual is None or "max" not in rule:
                        continue
                    limit = rule["max"]
                    if limit <= 0:
                        continue
                    margin = (limit - actual) / limit
                    margins.append(max(0.0, min(1.0, margin)))

        if not margins:
            return 0.8
        return sum(margins) / len(margins)

    def _score_completeness(self, spec: InterfaceSpec) -> float:
        sections = ("thermal", "latency", "connector", "autonomy")
        populated = sum(1 for s in sections if spec.section_dict(s))
        return populated / len(sections)

    def _grade(self, percentage: float) -> str:
        if percentage >= 90:
            return "A"
        if percentage >= 80:
            return "B"
        if percentage >= 70:
            return "C"
        if percentage >= 60:
            return "D"
        return "F"
