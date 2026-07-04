# StandardsLint

Multi-agency ICD/spec linter for the GCSP Multicultural flagship. Lint interface contracts covering **thermal**, **latency**, **connector derating**, and **autonomy** handoff against NASA NPR, ECSS, JAXA, and ISRO heritage rule packs. Surface cross-profile conflicts and optionally score proposals for review readiness.

> **Rule pack provenance:** All built-in profiles (`nasa_npr`, `ecss`, `jaxa_heritage`, `isro_heritage`) are **illustrative** rule packs styled after each agency's known heritage practices. They are **not** verbatim reproductions of published standards. Do not cite these YAML files as authoritative agency requirements.

## Install

```bash
cd StandardsLint
pip install -e ".[dev]"
```

## Quick start

Lint the rover thermal example against every built-in profile:

```bash
standardslint lint --spec examples/rover_thermal.yaml --profiles all
```

Tutorial mode runs the same spec against each agency profile separately:

```bash
standardslint lint --spec examples/rover_thermal.yaml --profiles all --tutorial
```

List available rule packs:

```bash
standardslint profiles
```

Explain cross-profile conflicts:

```bash
standardslint conflicts --spec examples/rover_thermal.yaml --profiles all
```

Score a proposal:

```bash
standardslint score --spec examples/autonomy_handoff.yaml --profiles all
```

## Interface spec format

YAML interface specs declare subsystem metadata and four lintable sections:

```yaml
name: Rover Avionics Thermal Interface
subsystem: mobility_avionics
thermal:
  max_operating_temp_c: 85
  min_operating_temp_c: -40
  heat_dissipation_w: 45
  thermal_margin_pct: 12
latency:
  max_latency_ms: 280
  jitter_ms: 35
connector:
  derating_factor: 0.72
  pin_count: 24
  current_per_pin_a: 1.8
autonomy:
  handoff_timeout_s: 25
  fallback_mode: degraded_ops
  human_override_latency_s: 6
```

## Severity levels

| Severity | Meaning |
|----------|---------|
| `blocker` | Integration stop; spec must be revised before joint review |
| `major` | Significant gap; waiver or redesign likely required |
| `info` | Heritage guidance; document rationale if deviating |

## Project layout

```
standardslint/
├── pyproject.toml
├── src/standardslint/
│   ├── parser.py           # YAML interface spec parser
│   ├── engine.py           # Lint engine and rule evaluation
│   ├── conflicts.py        # Cross-profile ConflictExplainer
│   ├── proposal_rubric.py  # Optional proposal scoring
│   ├── cli.py              # CLI entry point
│   └── profiles/
│       ├── nasa_npr.yaml
│       ├── ecss.yaml
│       ├── jaxa_heritage.yaml
│       └── isro_heritage.yaml
├── examples/
│   ├── rover_thermal.yaml
│   ├── comms_latency.yaml
│   └── autonomy_handoff.yaml
└── tests/
    └── test_standardslint.py
```

## Tests

```bash
pytest
```

## API usage

```python
from standardslint import LintEngine, ConflictExplainer, parse_spec_file

spec = parse_spec_file("examples/rover_thermal.yaml")
engine = LintEngine()
report = engine.lint(spec, ["nasa_npr", "ecss"])

explainer = ConflictExplainer(engine)
conflicts = explainer.explain(spec, ["all"])
```

## Rubric calibration

See [`docs/rubric_calibration.md`](docs/rubric_calibration.md) for how blocker/major/info severities and `ProposalRubric` weights encode cross-agency risk tolerance differences.

## License

MIT
