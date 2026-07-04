"""Pedagogical side-by-side tables for tutorial lint mode (Task 10.3.7)."""

from __future__ import annotations

from typing import Any

from standardslint.engine import LintEngine, LintReport
from standardslint.parser import InterfaceSpec


def _thermal_limits(engine: LintEngine) -> list[tuple[str, str, float | None, float | None]]:
    """Return (profile, agency, max_temp_c, min_margin_pct) per pack."""
    rows: list[tuple[str, str, float | None, float | None]] = []
    for pack in engine.resolve_profiles(["all"]):
        thermal = pack.rules.get("thermal", {})
        max_rule = thermal.get("max_operating_temp_c", {})
        margin_rule = thermal.get("thermal_margin_pct", {})
        max_temp = max_rule.get("max") if isinstance(max_rule, dict) else None
        min_margin = margin_rule.get("min") if isinstance(margin_rule, dict) else None
        rows.append((pack.profile, pack.agency, max_temp, min_margin))
    return rows


def format_tutorial_thermal_table(spec: InterfaceSpec, engine: LintEngine | None = None) -> str:
    """Cross-agency thermal comparison for tutorial output."""
    engine = engine or LintEngine()
    spec_thermal = spec.section_dict("thermal")
    spec_max = spec_thermal.get("max_operating_temp_c")
    spec_margin = spec_thermal.get("thermal_margin_pct")

    lines = [
        "Thermal comparison (spec vs agency ceilings)",
        "",
        f"Spec: max_operating_temp_c={spec_max!r}, thermal_margin_pct={spec_margin!r}",
        "",
        "| Agency profile | Agency | Max temp limit (°C) | Spec passes? | Min margin (%) | Spec passes? |",
        "|----------------|--------|---------------------|--------------|----------------|--------------|",
    ]

    for profile, agency, max_temp, min_margin in _thermal_limits(engine):
        max_pass = "—"
        if spec_max is not None and max_temp is not None:
            max_pass = "yes" if spec_max <= max_temp else "no (too hot)"
        margin_pass = "—"
        if spec_margin is not None and min_margin is not None:
            margin_pass = "yes" if spec_margin >= min_margin else "no (thin margin)"
        max_cell = f"{max_temp}" if max_temp is not None else "n/a"
        margin_cell = f"{min_margin}" if min_margin is not None else "n/a"
        lines.append(
            f"| {profile} | {agency} | {max_cell} | {max_pass} | {margin_cell} | {margin_pass} |"
        )

    if spec_max is not None:
        temps = [t for _p, _a, t, _m in _thermal_limits(engine) if t is not None]
        if temps:
            strictest = min(temps)
            loosest = max(temps)
            lines.extend(
                [
                    "",
                    f"Stricter agencies cap max operating temperature at {strictest}°C; "
                    f"the loosest illustrative ceiling here is {loosest}°C. "
                    f"At {spec_max}°C the spec fails every pack whose limit is below that value.",
                ]
            )
    return "\n".join(lines)


def tutorial_summary(reports: dict[str, LintReport]) -> str:
    """One-line pass/fail summary per profile."""
    parts = [f"{name}: {'PASS' if r.passed else 'FAIL'}" for name, r in reports.items()]
    return "Summary — " + ", ".join(parts)
