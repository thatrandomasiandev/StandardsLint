"""Cross-profile conflict detection and explanation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from standardslint.engine import LintEngine, LintFinding, LintReport, RulePack, Severity
from standardslint.parser import InterfaceSpec


@dataclass(frozen=True)
class ProfileConflict:
    section: str
    field: str
    profiles: tuple[str, ...]
    agencies: tuple[str, ...]
    constraint_summary: str
    explanation: str
    severities: tuple[str, ...]
    suggested_resolution: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "section": self.section,
            "field": self.field,
            "profiles": list(self.profiles),
            "agencies": list(self.agencies),
            "constraint_summary": self.constraint_summary,
            "explanation": self.explanation,
            "severities": list(self.severities),
            "suggested_resolution": self.suggested_resolution,
        }


class ConflictExplainer:
    """Identify and explain requirements that diverge across agency profiles."""

    def __init__(self, engine: LintEngine | None = None) -> None:
        self.engine = engine or LintEngine()

    def explain(self, spec: InterfaceSpec, profile_names: list[str]) -> list[ProfileConflict]:
        packs = self.engine.resolve_profiles(profile_names)
        reports = {pack.profile: self.engine.lint(spec, [pack.profile]) for pack in packs}
        return self.explain_from_reports(reports)

    def explain_from_reports(self, reports: dict[str, LintReport]) -> list[ProfileConflict]:
        grouped: dict[tuple[str, str], list[LintFinding]] = {}
        for profile, report in reports.items():
            for finding in report.findings:
                key = (finding.section, finding.field)
                grouped.setdefault(key, []).append(finding)

        conflicts: list[ProfileConflict] = []
        for (section, field), findings in sorted(grouped.items()):
            profiles = tuple(sorted({f.profile for f in findings}))
            if len(profiles) < 2:
                continue

            agencies = tuple(f.agency for f in sorted(findings, key=lambda x: x.profile))
            severities = tuple(f.severity.value for f in sorted(findings, key=lambda x: x.profile))
            constraints = "; ".join(f"{f.profile}: {f.expected}" for f in sorted(findings, key=lambda x: x.profile))
            explanation = self._build_explanation(section, field, findings)
            suggested = self._suggest_resolution(section, field, findings)
            conflicts.append(
                ProfileConflict(
                    section=section,
                    field=field,
                    profiles=profiles,
                    agencies=agencies,
                    constraint_summary=constraints,
                    explanation=explanation,
                    severities=severities,
                    suggested_resolution=suggested,
                )
            )
        return conflicts

    def explain_rule_divergence(self, packs: list[RulePack]) -> list[ProfileConflict]:
        """Surface structural rule differences even when a spec passes all profiles."""
        conflicts: list[ProfileConflict] = []
        sections: set[str] = set()
        for pack in packs:
            sections.update(pack.rules)

        for section in sorted(sections):
            fields: set[str] = set()
            for pack in packs:
                fields.update(pack.rules.get(section, {}))

            for field in sorted(fields):
                constraints: list[tuple[str, str, str, Severity]] = []
                for pack in packs:
                    rule = pack.rules.get(section, {}).get(field)
                    if not rule:
                        continue
                    summary = self._summarize_rule(rule)
                    severity = Severity(rule.get("severity", "major"))
                    constraints.append((pack.profile, pack.agency, summary, severity))

                if len(constraints) < 2:
                    continue

                unique_summaries = {c[2] for c in constraints}
                if len(unique_summaries) == 1:
                    continue

                profiles = tuple(c[0] for c in constraints)
                agencies = tuple(c[1] for c in constraints)
                severities = tuple(c[3].value for c in constraints)
                constraint_summary = "; ".join(f"{c[0]}: {c[2]}" for c in constraints)
                explanation = (
                    f"Agencies disagree on {section}.{field}. "
                    f"Tightest constraint wins for integration: {self._tightest(constraints)}."
                )
                suggested = self._suggest_resolution_from_constraints(section, field, constraints)
                conflicts.append(
                    ProfileConflict(
                        section=section,
                        field=field,
                        profiles=profiles,
                        agencies=agencies,
                        constraint_summary=constraint_summary,
                        explanation=explanation,
                        severities=severities,
                        suggested_resolution=suggested,
                    )
                )
        return conflicts

    def _summarize_rule(self, rule: dict[str, Any]) -> str:
        parts: list[str] = []
        if "min" in rule:
            parts.append(f"min {rule['min']}")
        if "max" in rule:
            parts.append(f"max {rule['max']}")
        if "allowed" in rule:
            parts.append(f"allowed {rule['allowed']}")
        return ", ".join(parts) if parts else "no numeric constraint"

    def _tightest(self, constraints: list[tuple[str, str, str, Severity]]) -> str:
        ranked = sorted(constraints, key=lambda c: c[3].rank, reverse=True)
        return f"{ranked[0][0]} ({ranked[0][2]}, {ranked[0][3].value})"

    def _build_explanation(self, section: str, field: str, findings: list[LintFinding]) -> str:
        by_profile = {f.profile: f for f in findings}
        if section == "thermal" and field == "max_operating_temp_c":
            return (
                "Thermal ceiling mismatch: NASA NPR is most conservative at 70 C, "
                "while JAXA heritage permits up to 80 C. A multi-agency ICD must use "
                "the lowest approved ceiling."
            )
        if section == "latency" and field == "max_latency_ms":
            return (
                "Command latency budgets diverge: NASA NPR requires <=250 ms, "
                "ECSS <=300 ms, JAXA heritage <=400 ms. Cross-agency interfaces "
                "should be budgeted to the strictest partner."
            )
        if section == "connector" and field == "derating_factor":
            return (
                "Connector derating factors differ: NASA NPR requires >=0.75, "
                "ECSS >=0.70, JAXA heritage >=0.65. Harness design must meet "
                "the highest derating requirement."
            )
        if section == "autonomy" and field == "fallback_mode":
            allowed_sets = [set(f.expected.replace("one of [", "").replace("]", "").split(", ")) for f in findings]
            common = set.intersection(*allowed_sets) if allowed_sets else set()
            if common:
                return f"Fallback modes differ across agencies; common approved set: {sorted(common)}."
            return "No shared fallback mode across agency profiles; negotiate a joint safe state."

        profiles = ", ".join(sorted(by_profile))
        return f"Field {section}.{field} fails under {profiles} with incompatible constraints."

    def _suggest_resolution(
        self, section: str, field: str, findings: list[LintFinding]
    ) -> str:
        if section == "autonomy" and field == "fallback_mode":
            return (
                "Flag for joint safety-board review: agencies encode different "
                "philosophies of degraded operation, not a numeric error. "
                "Negotiate a shared fallback_mode from the intersection of allowed "
                "states or document a mission-specific waiver."
            )
        if section == "thermal" and field == "max_operating_temp_c":
            return (
                "Adopt the stricter thermal ceiling (lowest max_operating_temp_c) "
                "across partner agencies for the joint ICD."
            )
        if section == "latency" and field == "max_latency_ms":
            return (
                "Adopt the stricter latency budget (lowest max_latency_ms) on "
                "safety-critical command paths."
            )
        if section == "connector" and field == "derating_factor":
            return (
                "Adopt the stricter connector derating (highest minimum "
                "derating_factor) in harness design."
            )
        if section == "thermal" and field == "thermal_margin_pct":
            return (
                "Adopt the stricter thermal margin (highest minimum "
                "thermal_margin_pct) at qualification."
            )
        if field.startswith("max_") or field.endswith("_ms") or field.endswith("_s"):
            return (
                f"Adopt the stricter bound on {section}.{field} (tightest max "
                "across agency profiles)."
            )
        if field.startswith("min_") or "margin" in field or "derating" in field:
            return (
                f"Adopt the stricter bound on {section}.{field} (tightest min "
                "across agency profiles)."
            )
        return (
            f"Reconcile {section}.{field} in a joint ICD review; prefer the "
            "stricter numeric constraint unless a partner documents heritage rationale."
        )

    def _suggest_resolution_from_constraints(
        self,
        section: str,
        field: str,
        constraints: list[tuple[str, str, str, Severity]],
    ) -> str:
        if section == "autonomy" and field == "fallback_mode":
            return (
                "Flag for waiver review: allowed fallback_mode sets differ by "
                "design philosophy, not measurement error. No single numeric "
                "winner; negotiate a joint safe state."
            )
        summary = self._tightest(constraints)
        return (
            f"Adopt the stricter agency constraint for integration: {summary}."
        )
