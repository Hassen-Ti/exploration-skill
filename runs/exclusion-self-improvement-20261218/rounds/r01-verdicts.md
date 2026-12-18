# Round 01 — verdicts

## Kept

### K01.1 Global empty-round counter declares saturation while productive angles stay open [A1]
- From: C01.1
- Goal: G1, G4
- Mechanism: `empty_rounds` is one global counter, reset only by a non-empty round. An empty round closes its angle and only open angles are scheduled (:117), so two consecutive empty rounds always fall on two different angles. Line 134 then stops with "saturation" while angles that were productive in their only round are still open and never revisited. That is the inference :206 itself calls invalid ("prove nothing about the others"), only moved to after the first pass.
- Prediction: dry run, 6 angles A–F, one round each in rounds 1–6, yields A=6 B=4 C=0 D=3 E=2 F=0 → empty_rounds=1 after round 6; round 7 takes least-filled open angle E, empty → empty_rounds=2 → stop="saturation" at round 7 with A, B, D open and 3 of 10 rounds unused.
- Locator: SKILL.v1.md:127-134 (contradicts :206)
- Fix idea: allow "saturation" only when every open angle has had an empty round since its last productive round; otherwise continue until the budget.

### K01.2 One empty round, even an all-NOTEST/NOMECH batch, closes an angle for good [A1]
- From: C01.2
- Goal: G1, G4
- Mechanism: a single generator draw decides closure (:128). Closed angles are never scheduled again (:117) and no rule reopens them. :157 counts a batch "entirely rejected" as empty, so a batch rejected for poor form (NOTEST, NOMECH) closes the angle exactly like a zero answer or an all-DUP batch, although the region was not shown to be exhausted. COVERAGE still lists the angle as explored.
- Prediction: generator on angle "regulation" returns 5 vague items, all judged NOTEST → angle closed in that round, never revisited, COVERAGE lists "regulation" as explored. Replaying that round several times flips the closure from run to run.
- Locator: SKILL.v1.md:117, :127-128, :157
- Fix idea: count only zero answers or all-DUP/ALREADY-REJECTED batches toward closure; require two such rounds per angle; retry a quality-rejected round once with the judge's reasons.

### K01.3 Least-filled scheduling starves high-yield angles; cap overflow dropped without trace [A1]
- From: C01.3
- Goal: G1
- Mechanism: after the first pass, :117 (and :174 in COMPLETE) picks the least-filled open angle, i.e. the lowest-yield one, usually the closest to exhaustion. The highest-yield angle, the clearest sign of an unexhausted region, is served last. A round that overflows the 10-item cap is cut to "the first 10" (:207) with no overflow flag and no effect on scheduling, so the strongest non-saturation signal is discarded. Under a 10-round loop the richest angles get one round.
- Prediction: in run logs, angles whose first round hit 10 items get no second round before the stop, while angles with 0–2 kept items take the second-pass rounds; items beyond the 10th are never judged and appear nowhere in kept/rejected.
- Locator: SKILL.v1.md:117, :174, :207
- Fix idea: after the first pass, schedule by last-round yield (highest first); flag cap-hit rounds as "overflow" in the log and split those angles into sub-angles.

### K01.4 Round budget too small for the angle count: saturation unreachable, COMPLETE angles untried [A3]
- From: C01.4
- Goal: G1 (and honesty of the stop reason, G3)
- Mechanism:
  - Closing every angle needs at least (#angles) + (#angles productive in their first round) rounds: up to 16 with line 40's 8 angles, against `max_rounds` = 10. The "all angles closed → ask for new angles" path therefore almost never fires; only K01.1's rule or "budget" ends the loop.
  - COMPLETE has 8 fixed angles + up to 3 domain angles (:40, :168-170). With ≥2 domain angles the first pass fills all 10 rounds, so `empty_rounds` reaches at most 1 and saturation is impossible unless every round was empty; with 3 domain angles one angle is never tried.
  - EXPLORE has no recursion, so the loop stops at 10 rounds while 14 of the 24 usable global rounds stay unspent.
  - Line 40 contradicts itself: "4 to 8 categories" vs 8 + 3 angles in COMPLETE.
- Prediction: every COMPLETE run with 3 domain angles ends stop="budget" with one starting angle never tried; every EXPLORE run not stopped by K01.1 ends at round 10, stop="budget", total_rounds=10 < 24.
- Locator: SKILL.v1.md:39-40, :113, :168-172
- Fix idea: derive max_rounds from the angle count (e.g. ≥ 2 × angles, within the global cap) and let a loop without recursion draw on the global budget; fix the angle-count range in :40.

### K01.5 Angle partition never validated; missing-angle search rare, unspecified and unjudged [A1]
- From: C01.5
- Goal: G1
- Mechanism:
  - The orchestrator alone picks the starting angles (:40), with no check for missing dimensions or overlaps; a single-dimension split leaves cross-cutting items (interactions, joint causes) in no angle.
  - The only missing-angle search (:132, :188) runs only when all angles are closed, a state K01.1/K01.4 make nearly unreachable; :134 stops on saturation without ever calling it.
  - When it does run, in EXPLAIN/EXPLORE it gets only the question (no object, no kept list), has no prompt of its own, no "zero accepted" rule and no judge, so it can invent filler angles or rename existing ones.
  - COVERAGE reports "angles not covered" only against this self-chosen list (:238-239), so a region outside every angle shows as nothing missing.
- Prediction: logs of runs stopped on "saturation" contain no new-angle call; two runs on the same question with different orchestrator-chosen angle lists give different kept sets, and both report no uncovered angle.
- Locator: SKILL.v1.md:40, :131-134, :188, :206, :238-239
- Fix idea: before phase 1 and before any saturation stop, run a judged angle-gap generator (object + angle list + kept labels, zero accepted) that includes an explicit "interactions between items" angle.

### K01.6 Saturation never checked by an independent draw; the remainder is never estimated [A1]
- From: C01.6
- Goal: G1, G4
- Mechanism: every generator receives the exclusion list (:118), so no round is an independent draw, and overlap between independent draws is the only signal for how much remains unseen (capture–recapture). "Saturation" thus means the same model, under exclusion pressure, twice produced nothing the judge accepted: a recall ceiling of the model, not an exhausted space. COVERAGE reports it with no estimate of what remains.
- Prediction: after a run stops on "saturation", one fresh generator per angle with no exclusion list, judged as usual, returns valid items absent from kept (low recapture rate). The skill never runs this check, so its report cannot tell a saturated space from a saturated model.
- Locator: absent; belongs in the stop test (SKILL.v1.md:131-134) and COVERAGE (:237-241)
- Fix idea: before accepting saturation, run 1–2 unconstrained fresh generators and report in COVERAGE the share of their valid items already kept; below a threshold, keep exploring.

### K01.7 Closure and coverage tracked per angle, not per angle × object part or element [A1]
- From: C01.7
- Goal: G1
- Mechanism:
  - Large object: each round gets one angle and one part (:118) with no pairing rule; rotation only guarantees each part is given "at least once" (:37), not under each angle. One empty round on one (angle, part) cell still closes the angle for the whole object (:128).
  - Whole object: nothing records which elements (sections, functions, cost lines, plan steps) any item touched; generators converge on salient elements and silent zones go unreported.
  - COVERAGE counts a part as "examined" even if seen under one angle only (:238-240).
- Prediction: 3-file object, angle "authentication" paired with a file without auth code → empty → closed; the auth code in file 3 is never examined under that angle, yet COVERAGE says all parts examined and the angle explored. Whole 285-line spec: mapping kept items' locators shows sections with zero items; one round on those sections yields new kept items, and COVERAGE never mentioned them.
- Locator: SKILL.v1.md:37, :118, :128, :238-240
- Fix idea: keep an angle × part (or element) matrix, close per cell; after phase 1, run one round on the elements no kept item cites.

### K01.8 EXPLAIN stop test ignores the measured unexplained share of the effect [A1]
- From: C01.8
- Goal: G1
- Mechanism: in EXPLAIN with a measurable effect, the only quantitative coverage measure ("explained X of Y") is computed for the report only (:240-241, :249); the stop test (:134) never uses it. The loop can declare saturation with most of the effect unexplained and rounds still available; the remainder only lands in TO SETTLE. Note: weights are known only after phase 2, so the fix needs an estimated share or a verify-then-resume step.
- Prediction: dry run on a 30% price rise where kept causes sum to 12 points: two empty rounds give stop="saturation" around round 8–9 with loop and global budget left; report says "explained 12 of 30" with an "unexplained remainder" in TO SETTLE.
- Locator: SKILL.v1.md:134 vs :240-241, :249
- Fix idea: in EXPLAIN with a measurable effect, forbid "saturation" while the estimated unexplained share exceeds 20%, and spend remaining rounds on a "what explains the remainder" angle.

### K01.9 COMPLETE: angles closed on an old idea version are never reopened; additions unaudited [A1]
- From: C01.9
- Goal: G1
- Mechanism: in COMPLETE the object changes every round (kept gaps integrated, :181), but an angle closes for good after an empty round on the version it saw (:183-185), and "exclude = what the idea covers" (:176) treats integrated additions as covered ground. The run's own additions (new steps, vendors, stakeholders) are never examined under already-closed angles, while saturation is declared.
- Prediction: dry run: rounds 1–2 close "dependencies" and "risks" on v1; round 3 integrates "run a pilot with an external vendor" into v3; no later round targets dependencies or risks, so the final IDEA holds an unaudited vendor dependency.
- Locator: SKILL.v1.md:176, :181, :183-185
- Fix idea: reopen a closed angle whenever an addition touches it, or end with one round per angle restricted to the additions.

### K01.10 Confirmed causes ranked below the top three are silently never deepened [A1]
- From: C01.10
- Goal: G1 (against the principle at :10)
- Mechanism: phase 3 deepens only "the top 3 confirmed, not actionable causes" (:146). The 4th and later confirmed non-actionable causes get no sub-investigation and no trace; only the budget case is written to TO SETTLE (:149). Depth is cut silently, contradicting "every failure, stop and gap in coverage is stated" (:10).
- Prediction: EXPLAIN run with 5 confirmed non-actionable causes and budget left: causes 4 and 5 appear in CONFIRMED with no sub-causes and no "not deepened" note; COVERAGE lists sub-investigations for 3 causes only.
- Locator: SKILL.v1.md:146-149
- Fix idea: mark every non-deepened cause "not deepened (rank > 3)" in TO SETTLE and COVERAGE, or deepen by unexplained weight while the budget lasts.

## Merges into earlier items
- (none)

## Rejected
- (none)

## New angles
- (none)
