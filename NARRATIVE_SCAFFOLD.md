# Narrative Scaffold — Multicultural

Chosen Grand Challenge for this whole application: Engineer the tools of scientific discovery
(see GCSP_MASTER_PROMPT.md Section 3.1 for why this is the single chosen challenge, and
GCSP_PORTFOLIO_OVERVIEW.md for how all five mindsets connect to it.)

## Part 1: WHAT (1-2 paragraphs, first person, Joshua writes this)
[ ] What specific activity/project did you do? Name it plainly.
[ ] What was your role — architect, sole builder, what decisions were yours?
[ ] What was the concrete state before vs. after your work?
[ ] Anchor activity for THIS narrative (avoid double-dipping, Section 2.2.1):
    [one or two activities unique to this mindset narrative — check the inventory in
    Section 12.6 to confirm this activity isn't already the anchor of another narrative]

## Part 2: HOW IT RELATES TO THE CHOSEN GRAND CHALLENGE (1 paragraph, Joshua writes this)
[ ] Explain the tie to "Engineer the tools of scientific discovery" in your own words —
    don't just restate the Grand Challenge title. Section 3.1's table gives a starting
    mechanism per repo; make it yours, not a copy of that sentence.
[ ] Be specific about the mechanism: what does this project actually change about
    the challenge's underlying problem, even at small/prototype scale?

## Part 3: THE WOVEN CONNECTION (1 short paragraph, Joshua writes this — this is what makes
## it "woven" rather than "silo," per the GCSP office's own guidance)
[ ] Which other mindset/project led you here, or did this one lead you to realize you
    needed to engage with another? Name the specific other repo/mindset and the real
    reason, not the illustrative hypothesis in Section 3.2 unless it's actually true for you.
[ ] If Section 3.2's draft thread doesn't match what actually happened, say what did.

## Part 4: WHAT I LEARNED + HANDOFF (1-2 paragraphs, Joshua writes this — the most
## important part; the application specifically asks for both a learning reflection
## AND a recommendation for where someone else could pick up where you left off)
[ ] A technical thing you learned that surprised you.
[ ] A judgment call you got wrong initially and had to revise. Be specific and honest —
    reviewers respond to genuine struggle far better than a clean success story.
[ ] How this changed how you'd approach the next project in this space.
[ ] Recommendation for where someone else could pick up where you left off — be
    concrete (a specific unfinished roadmap item from this repo's README is a strong,
    literal answer to this prompt, not a vague "someone could take this further").

## Evidence bullets (agent-generated — third person; cite in Part 1, do not copy as reflection)

See `GCSP_EVIDENCE_PACKET.md` (StandardsLint section). Headline numbers: **25 tests**; **4 illustrative agency packs**; tutorial thermal table shows rover spec at **85 °C** fails NASA **70 °C** ceiling; conflict explainer + proposal rubric; packs labeled non-authoritative in README.

## Artifacts to cite (pre-filled — verify each is still true before submitting)
- `src/standardslint/profiles/isro_heritage.yaml` — fourth illustrative rule pack with disclosure (Task 10.3.1)
- `src/standardslint/conflicts.py` — `suggested_resolution` on cross-profile conflicts (`tests/test_standardslint.py`, Task 10.3.2)
- `docs/rubric_calibration.md` — severity threshold reasoning per agency (Task 10.3.3)
- `.github/workflows/standardslint-example.yml` — multi-agency CI lint on interface-spec PRs (Task 10.3.4)
- `src/standardslint/tutorial_report.py` — tutorial thermal comparison table (Task 10.3.7)
- `tests/test_profile_coverage.py` — every profile covers thermal/latency/connector/autonomy (Task 10.3.5)
- `tests/test_profile_coverage.py` — pinned score 73.0 for `autonomy_handoff.yaml` (Task 10.3.6)
