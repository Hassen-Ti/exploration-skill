# Round 01 — angle A1 (Exhaustiveness and saturation) — candidates

## C01.1 Saturation fires after two empty rounds while productive angles remain open
- Goal: G1 (also G4)
- Mechanism: `empty_rounds` is a single global counter, reset only by a non-empty round. An empty round closes its angle, and line 117 only schedules open angles, so two consecutive empty rounds always fall on two *different* angles. Line 134 then stops with "saturation" even though other angles are still open, each sampled once and productive in that round. Line 206 calls this exact inference invalid ("Two empty rounds on the first two angles prove nothing about the others"). The rule only moves it to after the first pass. The report then labels as "saturation" a run that left its productive angles unrevisited.
- Prediction: dry run with 6 angles A–F and one round per angle in rounds 1–6. Yields: A=6, B=4, C=0, D=3, E=2, F=0. After round 6 every angle has been tried and F is empty, so empty_rounds=1. Round 7 takes the least-filled open angle (E), which comes back empty, so empty_rounds=2 and stop="saturation" at round 7. A, B and D are still open after one productive round each, and 3 of the 10 rounds are unused.
- Locator: SKILL.v1.md:127-134 (rationale contradicted at :206)
- Fix idea: allow "saturation" only when every open angle has had an empty round since its last productive one; otherwise continue until the budget runs out.

## C01.2 One empty round, even all quality-rejected, closes an angle forever
- Goal: G1, G4
- Mechanism: one generator sample decides closure (line 128). Closed angles are never scheduled again (line 117 picks only open ones), and there is no rule for reopening them. Line 157 counts any batch "entirely rejected" as empty. So a batch rejected as NOTEST or NOMECH closes the angle just like a zero answer or an all-DUP batch, although those items were badly formed and the region was not exhausted. One stochastic draw or one sloppy generator removes a region from the search for good, and COVERAGE still lists that region as explored.
- Prediction: dry run where the generator on angle "regulation" returns 5 vague items, all judged NOTEST. The angle is closed in that round and never revisited, yet COVERAGE lists "regulation" as explored. Replaying that round several times flips the closure from run to run.
- Locator: SKILL.v1.md:117, :127-128, :157
- Fix idea: count only zero answers or all-DUP/ALREADY-REJECTED batches toward closure, require two such rounds per angle, and retry quality-rejected rounds with the judge's reasons.

## C01.3 Least-filled scheduling starves richest angles; cap-truncated angles never revisited
- Goal: G1
- Mechanism: after the first pass, line 117 (and line 174 in COMPLETE) picks "the least-filled open angle", the one with the fewest kept items. That is usually the angle closest to exhaustion. The highest-yield angle, the clearest sign of an unexhausted region, is served last. A round that hits the 10-item cap is cut to "the first 10" (line 207) with no flag that it overflowed, so the strongest sign that an angle is not saturated is thrown away. With a 10-round loop, the richest angles get one round only.
- Prediction: in a run log, angles whose first round returned 10 items get no second round before the stop, while angles with 0–2 kept items take the second-pass rounds. Items beyond the 10th appear nowhere in the log.
- Locator: SKILL.v1.md:117, :174, :207
- Fix idea: after the first pass, schedule angles by last-round yield (highest first), flag cap-hit rounds as "overflow", and split those angles into sub-angles.

## C01.4 Default round budget makes true saturation unreachable, impossible in COMPLETE
- Goal: G1 (and the honesty of the G3 report)
- Mechanism:
  - **Closing every angle costs too many rounds.** It needs at least (angles) + (angles productive in their first round) rounds. With line 40's 4–8 angles that is up to 16 rounds against `max_rounds` = 10. So the "all angles closed → no new angle" path never fires, and only the weak rule of C01.1 or "budget" can end the loop.
  - **COMPLETE cannot reach saturation.** It has 8 fixed angles plus up to 3 domain angles (lines 40, 168-170). With 2 or more domain angles, the first pass alone fills all 10 rounds, so `empty_rounds` can reach at most 1. Saturation is then impossible unless every round was empty. With 3 domain angles, one angle is never tried at all.
  - **EXPLORE leaves budget unspent.** It has no recursion, so the loop stops at 10 rounds while 14 of the 24 usable global rounds are never spent.
  - **Line 40 contradicts itself:** "4 to 8 categories" against 8 + 3 angles in COMPLETE.
- Prediction:
  - Every COMPLETE run with 3 domain angles ends with stop="budget" and one starting angle never tried.
  - Every EXPLORE run that does not hit C01.1 ends at round 10 with stop="budget" and total_rounds=10, below 24.
- Locator: SKILL.v1.md:39-40, :113, :168-172
- Fix idea: derive max_rounds from the angle count (e.g. at least 2 × angles, within the global cap) and let a loop without recursion use the global budget.

## C01.5 Missing regions of the angle partition are never searched for
- Goal: G1
- Mechanism:
  - **The starting angles are never checked.** The orchestrator alone picks them during framing (line 40), with no check for missing dimensions or overlaps. They split the space along a single dimension, so items that cut across angles (interactions, joint causes) belong to no angle.
  - **The missing-angle search almost never runs.** It is the only step that looks for missing angles (lines 132, 188), and it runs only when *all* angles are closed. C01.1 and C01.4 make that state nearly unreachable, and line 134 stops for saturation without ever calling it.
  - **When it does run, it is unspecified.** In EXPLORE/EXPLAIN it receives only the question: no object and no kept list. It has no prompt of its own (line 56 covers items), no "zero accepted" rule and no judge, so it can invent filler angles or rename existing ones.
  - **COVERAGE then measures against its own list.** It reports "angles not covered" only against this self-chosen list (lines 238-239), so a region outside every angle shows up as nothing missing.
- Prediction: logs of runs that stop on "saturation" contain no call for new angles. Two runs on the same question with different orchestrator-chosen angle lists give different kept sets, and both report no uncovered angle.
- Locator: SKILL.v1.md:40, :131-134, :188, :206, :238-239
- Fix idea: before phase 1, and before any saturation stop, run a judged angle-gap generator (object + angle list + kept labels, zero accepted) that includes an explicit "interactions between items" angle.

## C01.6 Exclusion removes independent samples, so the remainder is never estimated
- Goal: G1, G4
- Mechanism: every generator receives the exclusion list (line 118), so no round is an independent draw. Yet overlap between independent draws is the only signal for estimating how many items remain unseen (capture–recapture). So "saturation" only means that the same model, under exclusion pressure, twice produced nothing the judge accepted. That measures the model's recall ceiling, not how much of the space is left. COVERAGE still reports saturation as a stop reason, with no estimate of what remains.
- Prediction: after a run stops on "saturation", give each angle one fresh generator with no exclusion list and judge its output as usual. It returns valid items that are not in kept (a low recapture rate). The skill never runs this check, so its report cannot tell a saturated space from a saturated model.
- Locator: absent. It belongs in the stop test (SKILL.v1.md:131-134) and in COVERAGE (:237-241).
- Fix idea: before accepting saturation, run 1–2 unconstrained fresh generators and report in COVERAGE the share of their valid items that were already kept. Below a threshold, keep exploring.

## C01.7 Angle closure ignores object parts; no element-level coverage map
- Goal: G1
- Mechanism:
  - **Closure is decided on one part.** With a large object, each round gets one angle and one part (line 118), and no rule says how they are paired. Rotation only guarantees that each part is given "at least once" (line 37), not each part under each angle. One empty round still closes the angle for the whole object, though only one (angle, part) cell was searched.
  - **Whole objects have no coverage map.** When the object is given whole, nothing records which elements (sections, functions, cost lines, plan steps) any item touched. Generators converge on the salient elements, and the silent zones go unreported.
  - **COVERAGE overstates part coverage.** It counts a part as "examined" even if it was seen under one angle only.
- Prediction:
  - 3-file object: the "authentication" angle is paired with a file that has no auth code, comes back empty and is closed. The auth code in file 3 is never examined under that angle, yet COVERAGE says every part was examined and the angle explored.
  - Whole 285-line spec: mapping the kept items' locators shows sections with zero items, and COVERAGE does not mention them.
- Locator: SKILL.v1.md:37, :118, :128, :238-240
- Fix idea: keep an angle × part (or element) matrix, close angles per cell, and after phase 1 run one round on the elements that no kept item cites.

## C01.8 EXPLAIN stops for saturation regardless of the unexplained share
- Goal: G1
- Mechanism: in EXPLAIN with a measurable effect, the only quantitative coverage measure ("explained X of Y") is computed only for the report (lines 240-241, 249). The stop test (line 134) never uses it. So the loop can declare saturation with 40% of the effect unexplained and rounds still available, and the remainder is only listed in TO SETTLE.
- Prediction: dry run on a 30% price rise where the kept causes add up to 12 points. Two empty rounds give stop="saturation" around round 8–9, with rounds left in the loop and in the global budget. The report says "explained 12 of 30" and puts an "unexplained remainder" in TO SETTLE.
- Locator: SKILL.v1.md:134 vs :240-241, :249
- Fix idea: in EXPLAIN with a measurable effect, forbid "saturation" while the estimated unexplained share is above 20%, and spend the remaining rounds on a "what explains the remainder" angle.

## C01.9 COMPLETE closes angles on old idea versions; additions never re-audited
- Goal: G1
- Mechanism: in COMPLETE the object changes every round: kept gaps are integrated into a new version (line 181). But an angle closes for good after an empty round on the version it saw (lines 183-185), and "exclude = what the idea covers" (line 176) treats the integrated additions as covered ground. So the additions themselves (new steps, vendors, stakeholders) are never examined under angles that are already closed. Gaps the run itself introduced are missed while saturation is declared.
- Prediction: dry run. Rounds 1–2 close "dependencies" and "risks" on v1. Round 3 integrates "run a pilot with an external vendor" into v3. No later round targets dependencies or risks, so the final IDEA holds a vendor dependency nobody audited.
- Locator: SKILL.v1.md:176, :181, :183-185
- Fix idea: reopen a closed angle whenever an addition touches it, or end with one round per angle restricted to the additions.

## C01.10 Confirmed causes beyond the top three silently never deepened
- Goal: G1 (against the principle at :10)
- Mechanism: phase 3 deepens only "the top 3 confirmed, not actionable causes" (line 146). The 4th and later confirmed non-actionable causes, and every "consistent, not discriminated" cause, get no sub-investigation. Only the budget case is written to TO SETTLE (line 149). The depth of the space is cut without a trace, which contradicts "every failure, stop and gap in coverage is stated" (line 10).
- Prediction: EXPLAIN run with 5 confirmed non-actionable causes and budget left. Causes 4 and 5 appear in CONFIRMED with no sub-causes and no "not deepened" note, and COVERAGE lists sub-investigations for 3 causes only.
- Locator: SKILL.v1.md:146-149
- Fix idea: mark every cause that was not deepened as "not deepened (rank > 3)" in TO SETTLE and COVERAGE, or deepen by unexplained weight while the budget lasts.
