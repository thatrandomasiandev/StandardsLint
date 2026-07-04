"""Parse YAML interface specification documents."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class ThermalSpec:
    max_operating_temp_c: float | None = None
    min_operating_temp_c: float | None = None
    heat_dissipation_w: float | None = None
    thermal_margin_pct: float | None = None


@dataclass(frozen=True)
class LatencySpec:
    max_latency_ms: float | None = None
    jitter_ms: float | None = None
    deadline_miss_rate_ppm: float | None = None


@dataclass(frozen=True)
class ConnectorSpec:
    derating_factor: float | None = None
    pin_count: int | None = None
    current_per_pin_a: float | None = None


@dataclass(frozen=True)
class AutonomySpec:
    handoff_timeout_s: float | None = None
    fallback_mode: str | None = None
    human_override_latency_s: float | None = None


@dataclass
class InterfaceSpec:
    """Parsed interface contract covering thermal, latency, connector, and autonomy."""

    name: str
    subsystem: str | None = None
    thermal: ThermalSpec = field(default_factory=ThermalSpec)
    latency: LatencySpec = field(default_factory=LatencySpec)
    connector: ConnectorSpec = field(default_factory=ConnectorSpec)
    autonomy: AutonomySpec = field(default_factory=AutonomySpec)
    metadata: dict[str, Any] = field(default_factory=dict)

    def section_dict(self, section: str) -> dict[str, Any]:
        """Return a section as a flat dict of non-None values."""
        obj = getattr(self, section, None)
        if obj is None:
            return {}
        return {k: v for k, v in obj.__dict__.items() if v is not None}


def _coerce_float(value: Any, field_name: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Field '{field_name}' must be numeric, got {value!r}") from exc


def _coerce_int(value: Any, field_name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Field '{field_name}' must be an integer, got {value!r}") from exc


def _parse_thermal(data: dict[str, Any] | None) -> ThermalSpec:
    if not data:
        return ThermalSpec()
    return ThermalSpec(
        max_operating_temp_c=_coerce_float(data["max_operating_temp_c"], "thermal.max_operating_temp_c")
        if "max_operating_temp_c" in data
        else None,
        min_operating_temp_c=_coerce_float(data["min_operating_temp_c"], "thermal.min_operating_temp_c")
        if "min_operating_temp_c" in data
        else None,
        heat_dissipation_w=_coerce_float(data["heat_dissipation_w"], "thermal.heat_dissipation_w")
        if "heat_dissipation_w" in data
        else None,
        thermal_margin_pct=_coerce_float(data["thermal_margin_pct"], "thermal.thermal_margin_pct")
        if "thermal_margin_pct" in data
        else None,
    )


def _parse_latency(data: dict[str, Any] | None) -> LatencySpec:
    if not data:
        return LatencySpec()
    return LatencySpec(
        max_latency_ms=_coerce_float(data["max_latency_ms"], "latency.max_latency_ms")
        if "max_latency_ms" in data
        else None,
        jitter_ms=_coerce_float(data["jitter_ms"], "latency.jitter_ms") if "jitter_ms" in data else None,
        deadline_miss_rate_ppm=_coerce_float(
            data["deadline_miss_rate_ppm"], "latency.deadline_miss_rate_ppm"
        )
        if "deadline_miss_rate_ppm" in data
        else None,
    )


def _parse_connector(data: dict[str, Any] | None) -> ConnectorSpec:
    if not data:
        return ConnectorSpec()
    return ConnectorSpec(
        derating_factor=_coerce_float(data["derating_factor"], "connector.derating_factor")
        if "derating_factor" in data
        else None,
        pin_count=_coerce_int(data["pin_count"], "connector.pin_count") if "pin_count" in data else None,
        current_per_pin_a=_coerce_float(data["current_per_pin_a"], "connector.current_per_pin_a")
        if "current_per_pin_a" in data
        else None,
    )


def _parse_autonomy(data: dict[str, Any] | None) -> AutonomySpec:
    if not data:
        return AutonomySpec()
    fallback = data.get("fallback_mode")
    if fallback is not None and not isinstance(fallback, str):
        raise ValueError(f"autonomy.fallback_mode must be a string, got {fallback!r}")
    return AutonomySpec(
        handoff_timeout_s=_coerce_float(data["handoff_timeout_s"], "autonomy.handoff_timeout_s")
        if "handoff_timeout_s" in data
        else None,
        fallback_mode=fallback,
        human_override_latency_s=_coerce_float(
            data["human_override_latency_s"], "autonomy.human_override_latency_s"
        )
        if "human_override_latency_s" in data
        else None,
    )


def parse_spec_text(text: str) -> InterfaceSpec:
    """Parse YAML text into an :class:`InterfaceSpec`."""
    raw = yaml.safe_load(text)
    if not isinstance(raw, dict):
        raise ValueError("Interface spec must be a YAML mapping at the top level")

    name = raw.get("name")
    if not name or not isinstance(name, str):
        raise ValueError("Interface spec requires a non-empty 'name' string")

    known_keys = {"name", "subsystem", "thermal", "latency", "connector", "autonomy", "metadata"}
    extra = set(raw) - known_keys
    if extra:
        raise ValueError(f"Unknown top-level keys: {sorted(extra)}")

    metadata = raw.get("metadata") or {}
    if not isinstance(metadata, dict):
        raise ValueError("'metadata' must be a mapping")

    return InterfaceSpec(
        name=name,
        subsystem=raw.get("subsystem"),
        thermal=_parse_thermal(raw.get("thermal")),
        latency=_parse_latency(raw.get("latency")),
        connector=_parse_connector(raw.get("connector")),
        autonomy=_parse_autonomy(raw.get("autonomy")),
        metadata=metadata,
    )


def parse_spec_file(path: str | Path) -> InterfaceSpec:
    """Load and parse a YAML interface spec from disk."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Spec file not found: {path}")
    return parse_spec_text(path.read_text(encoding="utf-8"))
