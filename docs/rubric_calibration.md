# Rubric calibration notes

This document records why `ProposalRubric` weights severities the way it does, and how agency rule packs encode different institutional risk tolerances.

## What the rubric measures

`proposal_rubric.py` scores an interface spec on four axes (weights sum to 1.0):

| Criterion | Weight | Meaning |
|-----------|--------|---------|
| `compliance` | 0.40 | Fraction of profile checks passed, penalized by blocker/major/info findings |
| `severity_headroom` | 0.25 | Average normalized margin below strictest `max` limits across profiles |
| `cross_agency_alignment` | 0.20 | Penalty for cross-profile conflicts (`1 - conflicts/10`, floored at 0) |
| `completeness` | 0.15 | Fraction of four ICD sections populated (thermal, latency, connector, autonomy) |

Compliance dominates because a joint program cannot integrate an interface that fails any partner's blocker. Headroom and alignment capture *how much negotiation room* remains after compliance. Completeness is a smaller weight: missing sections are visible in lint output, but a sparse spec with no blockers still scores partially.

## Severity as cultural encoding

Each illustrative rule pack (`nasa_npr`, `ecss`, `jaxa_heritage`, `isro_heritage`) assigns `blocker`, `major`, or `info` per field. The severity is not a universal physical truth; it reflects how each agency heritage practice treats a deviation:

- **NASA NPR (illustrative):** Tight command-path latency and human-override bounds are `blocker` because Class A flight-software heritage treats timing faults as integration stoppers. Thermal ceiling at 70 C is also a blocker: avionics qualification margins are historically conservative relative to commercial parts.
- **ECSS (illustrative):** Similar structure with slightly relaxed numeric limits (75 C max, 300 ms latency). Several autonomy handoff fields are `major` rather than `blocker`, reflecting European interface discipline that often routes disagreements through waiver boards before hard stops.
- **JAXA heritage (illustrative):** More fields at `major`/`info` severity with wider latency budgets (400 ms). The pack models operational heritage where routine links tolerate more jitter if monitored, and fallback-mode enumeration is broader (`hold`, `degraded_ops`).
- **ISRO heritage (illustrative):** Intermediate strictness on thermal and latency (72 C, 275 ms) with blockers on autonomy handoff timing. Added in Task 10.3.1 to widen the cross-cultural sample beyond US/Europe/Japan.

When the same physical field (e.g. `thermal.max_operating_temp_c`) carries `blocker` under NASA and `major` under JAXA, the linter is encoding a *process* difference: one partner stops the review; another documents rationale. `ConflictExplainer.suggested_resolution` (Task 10.3.2) then recommends adopting the stricter numeric bound while flagging philosophy-only divergences (e.g. `fallback_mode`) for joint safety-board review.

## Penalty weights inside compliance

```text
penalty = 0.25 × blockers + 0.10 × majors + 0.02 × infos
compliance_score = max(0, 1 - penalty)
```

Blockers cost 2.5× majors because they represent stop-ship findings in partner workflow. Info findings are cheap (0.02) so heritage guidance does not dominate the score when numeric limits are satisfied.

## Headroom calculation

For each profile and each numeric field with a `max` rule, headroom is `(limit - actual) / limit`, clipped to [0, 1]. The rubric averages these margins. A spec at 69 C against a 70 C NASA ceiling scores nearly zero headroom on that field; the same spec against 80 C JAXA scores higher. This rewards designs with negotiation margin under the strictest partner, not just pass/fail under one agency.

## Grading thresholds

| Grade | Percentage |
|-------|------------|
| A | ≥ 90 |
| B | ≥ 80 |
| C | ≥ 70 |
| D | ≥ 60 |
| F | < 60 |

These cutoffs are coarse readiness bands for portfolio demonstration, not calibrated to a real joint review board. Deliberately update pinned regression scores in `tests/test_standardslint.py` when rule packs change legitimately (Task 10.3.6).

## Illustrative rule packs

All YAML profiles are **illustrative** heritage-style thresholds, not verbatim agency standards. See README "Rule pack provenance." Calibration reasoning here describes *encoded design intent*, not official NASA/ESA/JAXA/ISRO policy.
