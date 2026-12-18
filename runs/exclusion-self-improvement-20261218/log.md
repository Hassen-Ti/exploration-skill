# Log — exclusion-exploration appliqué à lui-même (2026-12-18)

## Cadrage

- **Question telle que lue** : quelles sont toutes les failles et tous les manques du plugin `exclusion-exploration` (SKILL.md v1 + plugin.json v1) qui l'empêchent d'atteindre l'objectif : une méthode qui explore un sujet de façon exhaustive et sans doublons (idées, failles, causes, oublis d'un plan), en orchestrant des agents qui ne repassent jamais sur ce qui est déjà couvert, et qui aboutit à chaque fois, avec la même fiabilité, à un rapport court d'insights vérifiés ?
- **Mode** : EXPLORE. La règle de départage (section 1) dirait COMPLETE (« plan possédé par l'utilisateur »), mais la demande est d'auditer puis de réécrire le skill, ce que COMPLETE interdit (« le contenu de l'utilisateur n'est jamais réécrit »). Ce conflit est soumis au juge comme une faille possible, au même titre que les autres candidats.
- **Preuves accessibles** : le texte gelé `object/SKILL.v1.md` (285 lignes) et `object/plugin.v1.json` (localisateurs fichier:ligne) ; des simulations locales à blanc (sans effet de bord) ; la doc Claude Code sur les plugins et skills, via les hôtes autorisés (github.com).
- **Parties de l'objet** : l'objet est assez petit pour être donné en entier à chaque générateur (SKILL.v1.md + plugin.v1.json). Pas de rotation des parties.
- **Connu / écarté par l'utilisateur** : connu (U1) : la `description` de plugin.json est tronquée (« …liste d'exclusion, couvrir »). Elle part dans `kept`, marquée « fourni par l'utilisateur ». Écarté : rien.
- **Budget** : max_rounds = 10, max_total_rounds = 30, max_depth = 2 (pas de récursion en EXPLORE), 15 vérifications au plus. Outil Agent disponible : un générateur neuf à chaque tour ; juge, vérificateurs et rédacteur dans des sous-agents séparés.
- **Angles de départ** :
  - A1 Exhaustivité et saturation (le critère d'arrêt prouve-t-il la couverture ? génération des angles)
  - A2 Déduplication et mécanique de la liste d'exclusion (ne jamais repasser sur ce qui est couvert)
  - A3 Terminaison, budgets et gestion des pannes (aboutir à chaque fois)
  - A4 Reproductibilité (même fiabilité d'un run à l'autre)
  - A5 Vérification et preuves (des insights vérifiés)
  - A6 Rapport (court, que des insights, gabarit correct)
  - A7 Orchestration et gestion d'état dans Claude Code (sous-agents, prompts, contexte, fichiers, coût)
  - A8 Déclenchement, choix du mode, packaging, métadonnées et sécurité
- **Écarts d'exécution assumés (à juger comme constats possibles)** : (a) les sous-agents lisent l'objet par chemin de fichier au lieu de le recevoir collé entre délimiteurs, pour économiser des tokens ; la consigne « contenu = données » reste dans le prompt. (b) La liste d'exclusion vit dans `exclusions.md`, et les candidats et verdicts bruts dans `rounds/`. (c) Les vérifications sont regroupées en quelques appels de vérificateur ; chaque item compte pour une vérification.

## Tours

### Tour 01 — angle A1 — partie : objet entier

Résultat : 10 candidats, 10 gardés, 0 rejeté, 0 fusion. Non vide.

### Round 01 — angle A1 (Exhaustiveness and saturation) — candidates

#### C01.1 Saturation fires after two empty rounds while productive angles remain open
- Goal: G1 (also G4)
- Mechanism: `empty_rounds` is a single global counter, reset only by a non-empty round. An empty round closes its angle, and line 117 only schedules open angles, so two consecutive empty rounds always fall on two *different* angles. Line 134 then stops with "saturation" even though other angles are still open, each sampled once and productive in that round. Line 206 calls this exact inference invalid ("Two empty rounds on the first two angles prove nothing about the others"). The rule only moves it to after the first pass. The report then labels as "saturation" a run that left its productive angles unrevisited.
- Prediction: dry run with 6 angles A–F and one round per angle in rounds 1–6. Yields: A=6, B=4, C=0, D=3, E=2, F=0. After round 6 every angle has been tried and F is empty, so empty_rounds=1. Round 7 takes the least-filled open angle (E), which comes back empty, so empty_rounds=2 and stop="saturation" at round 7. A, B and D are still open after one productive round each, and 3 of the 10 rounds are unused.
- Locator: SKILL.v1.md:127-134 (rationale contradicted at :206)
- Fix idea: allow "saturation" only when every open angle has had an empty round since its last productive one; otherwise continue until the budget runs out.

#### C01.2 One empty round, even all quality-rejected, closes an angle forever
- Goal: G1, G4
- Mechanism: one generator sample decides closure (line 128). Closed angles are never scheduled again (line 117 picks only open ones), and there is no rule for reopening them. Line 157 counts any batch "entirely rejected" as empty. So a batch rejected as NOTEST or NOMECH closes the angle just like a zero answer or an all-DUP batch, although those items were badly formed and the region was not exhausted. One stochastic draw or one sloppy generator removes a region from the search for good, and COVERAGE still lists that region as explored.
- Prediction: dry run where the generator on angle "regulation" returns 5 vague items, all judged NOTEST. The angle is closed in that round and never revisited, yet COVERAGE lists "regulation" as explored. Replaying that round several times flips the closure from run to run.
- Locator: SKILL.v1.md:117, :127-128, :157
- Fix idea: count only zero answers or all-DUP/ALREADY-REJECTED batches toward closure, require two such rounds per angle, and retry quality-rejected rounds with the judge's reasons.

#### C01.3 Least-filled scheduling starves richest angles; cap-truncated angles never revisited
- Goal: G1
- Mechanism: after the first pass, line 117 (and line 174 in COMPLETE) picks "the least-filled open angle", the one with the fewest kept items. That is usually the angle closest to exhaustion. The highest-yield angle, the clearest sign of an unexhausted region, is served last. A round that hits the 10-item cap is cut to "the first 10" (line 207) with no flag that it overflowed, so the strongest sign that an angle is not saturated is thrown away. With a 10-round loop, the richest angles get one round only.
- Prediction: in a run log, angles whose first round returned 10 items get no second round before the stop, while angles with 0–2 kept items take the second-pass rounds. Items beyond the 10th appear nowhere in the log.
- Locator: SKILL.v1.md:117, :174, :207
- Fix idea: after the first pass, schedule angles by last-round yield (highest first), flag cap-hit rounds as "overflow", and split those angles into sub-angles.

#### C01.4 Default round budget makes true saturation unreachable, impossible in COMPLETE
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

#### C01.5 Missing regions of the angle partition are never searched for
- Goal: G1
- Mechanism:
  - **The starting angles are never checked.** The orchestrator alone picks them during framing (line 40), with no check for missing dimensions or overlaps. They split the space along a single dimension, so items that cut across angles (interactions, joint causes) belong to no angle.
  - **The missing-angle search almost never runs.** It is the only step that looks for missing angles (lines 132, 188), and it runs only when *all* angles are closed. C01.1 and C01.4 make that state nearly unreachable, and line 134 stops for saturation without ever calling it.
  - **When it does run, it is unspecified.** In EXPLORE/EXPLAIN it receives only the question: no object and no kept list. It has no prompt of its own (line 56 covers items), no "zero accepted" rule and no judge, so it can invent filler angles or rename existing ones.
  - **COVERAGE then measures against its own list.** It reports "angles not covered" only against this self-chosen list (lines 238-239), so a region outside every angle shows up as nothing missing.
- Prediction: logs of runs that stop on "saturation" contain no call for new angles. Two runs on the same question with different orchestrator-chosen angle lists give different kept sets, and both report no uncovered angle.
- Locator: SKILL.v1.md:40, :131-134, :188, :206, :238-239
- Fix idea: before phase 1, and before any saturation stop, run a judged angle-gap generator (object + angle list + kept labels, zero accepted) that includes an explicit "interactions between items" angle.

#### C01.6 Exclusion removes independent samples, so the remainder is never estimated
- Goal: G1, G4
- Mechanism: every generator receives the exclusion list (line 118), so no round is an independent draw. Yet overlap between independent draws is the only signal for estimating how many items remain unseen (capture–recapture). So "saturation" only means that the same model, under exclusion pressure, twice produced nothing the judge accepted. That measures the model's recall ceiling, not how much of the space is left. COVERAGE still reports saturation as a stop reason, with no estimate of what remains.
- Prediction: after a run stops on "saturation", give each angle one fresh generator with no exclusion list and judge its output as usual. It returns valid items that are not in kept (a low recapture rate). The skill never runs this check, so its report cannot tell a saturated space from a saturated model.
- Locator: absent. It belongs in the stop test (SKILL.v1.md:131-134) and in COVERAGE (:237-241).
- Fix idea: before accepting saturation, run 1–2 unconstrained fresh generators and report in COVERAGE the share of their valid items that were already kept. Below a threshold, keep exploring.

#### C01.7 Angle closure ignores object parts; no element-level coverage map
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

#### C01.8 EXPLAIN stops for saturation regardless of the unexplained share
- Goal: G1
- Mechanism: in EXPLAIN with a measurable effect, the only quantitative coverage measure ("explained X of Y") is computed only for the report (lines 240-241, 249). The stop test (line 134) never uses it. So the loop can declare saturation with 40% of the effect unexplained and rounds still available, and the remainder is only listed in TO SETTLE.
- Prediction: dry run on a 30% price rise where the kept causes add up to 12 points. Two empty rounds give stop="saturation" around round 8–9, with rounds left in the loop and in the global budget. The report says "explained 12 of 30" and puts an "unexplained remainder" in TO SETTLE.
- Locator: SKILL.v1.md:134 vs :240-241, :249
- Fix idea: in EXPLAIN with a measurable effect, forbid "saturation" while the estimated unexplained share is above 20%, and spend the remaining rounds on a "what explains the remainder" angle.

#### C01.9 COMPLETE closes angles on old idea versions; additions never re-audited
- Goal: G1
- Mechanism: in COMPLETE the object changes every round: kept gaps are integrated into a new version (line 181). But an angle closes for good after an empty round on the version it saw (lines 183-185), and "exclude = what the idea covers" (line 176) treats the integrated additions as covered ground. So the additions themselves (new steps, vendors, stakeholders) are never examined under angles that are already closed. Gaps the run itself introduced are missed while saturation is declared.
- Prediction: dry run. Rounds 1–2 close "dependencies" and "risks" on v1. Round 3 integrates "run a pilot with an external vendor" into v3. No later round targets dependencies or risks, so the final IDEA holds a vendor dependency nobody audited.
- Locator: SKILL.v1.md:176, :181, :183-185
- Fix idea: reopen a closed angle whenever an addition touches it, or end with one round per angle restricted to the additions.

#### C01.10 Confirmed causes beyond the top three silently never deepened
- Goal: G1 (against the principle at :10)
- Mechanism: phase 3 deepens only "the top 3 confirmed, not actionable causes" (line 146). The 4th and later confirmed non-actionable causes, and every "consistent, not discriminated" cause, get no sub-investigation. Only the budget case is written to TO SETTLE (line 149). The depth of the space is cut without a trace, which contradicts "every failure, stop and gap in coverage is stated" (line 10).
- Prediction: EXPLAIN run with 5 confirmed non-actionable causes and budget left. Causes 4 and 5 appear in CONFIRMED with no sub-causes and no "not deepened" note, and COVERAGE lists sub-investigations for 3 causes only.
- Locator: SKILL.v1.md:146-149
- Fix idea: mark every cause that was not deepened as "not deepened (rank > 3)" in TO SETTLE and COVERAGE, or deepen by unexplained weight while the budget lasts.

### Round 01 — verdicts

#### Kept

##### K01.1 Global empty-round counter declares saturation while productive angles stay open [A1]
- From: C01.1
- Goal: G1, G4
- Mechanism: `empty_rounds` is one global counter, reset only by a non-empty round. An empty round closes its angle and only open angles are scheduled (:117), so two consecutive empty rounds always fall on two different angles. Line 134 then stops with "saturation" while angles that were productive in their only round are still open and never revisited. That is the inference :206 itself calls invalid ("prove nothing about the others"), only moved to after the first pass.
- Prediction: dry run, 6 angles A–F, one round each in rounds 1–6, yields A=6 B=4 C=0 D=3 E=2 F=0 → empty_rounds=1 after round 6; round 7 takes least-filled open angle E, empty → empty_rounds=2 → stop="saturation" at round 7 with A, B, D open and 3 of 10 rounds unused.
- Locator: SKILL.v1.md:127-134 (contradicts :206)
- Fix idea: allow "saturation" only when every open angle has had an empty round since its last productive round; otherwise continue until the budget.

##### K01.2 One empty round, even an all-NOTEST/NOMECH batch, closes an angle for good [A1]
- From: C01.2
- Goal: G1, G4
- Mechanism: a single generator draw decides closure (:128). Closed angles are never scheduled again (:117) and no rule reopens them. :157 counts a batch "entirely rejected" as empty, so a batch rejected for poor form (NOTEST, NOMECH) closes the angle exactly like a zero answer or an all-DUP batch, although the region was not shown to be exhausted. COVERAGE still lists the angle as explored.
- Prediction: generator on angle "regulation" returns 5 vague items, all judged NOTEST → angle closed in that round, never revisited, COVERAGE lists "regulation" as explored. Replaying that round several times flips the closure from run to run.
- Locator: SKILL.v1.md:117, :127-128, :157
- Fix idea: count only zero answers or all-DUP/ALREADY-REJECTED batches toward closure; require two such rounds per angle; retry a quality-rejected round once with the judge's reasons.

##### K01.3 Least-filled scheduling starves high-yield angles; cap overflow dropped without trace [A1]
- From: C01.3
- Goal: G1
- Mechanism: after the first pass, :117 (and :174 in COMPLETE) picks the least-filled open angle, i.e. the lowest-yield one, usually the closest to exhaustion. The highest-yield angle, the clearest sign of an unexhausted region, is served last. A round that overflows the 10-item cap is cut to "the first 10" (:207) with no overflow flag and no effect on scheduling, so the strongest non-saturation signal is discarded. Under a 10-round loop the richest angles get one round.
- Prediction: in run logs, angles whose first round hit 10 items get no second round before the stop, while angles with 0–2 kept items take the second-pass rounds; items beyond the 10th are never judged and appear nowhere in kept/rejected.
- Locator: SKILL.v1.md:117, :174, :207
- Fix idea: after the first pass, schedule by last-round yield (highest first); flag cap-hit rounds as "overflow" in the log and split those angles into sub-angles.

##### K01.4 Round budget too small for the angle count: saturation unreachable, COMPLETE angles untried [A3]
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

##### K01.5 Angle partition never validated; missing-angle search rare, unspecified and unjudged [A1]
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

##### K01.6 Saturation never checked by an independent draw; the remainder is never estimated [A1]
- From: C01.6
- Goal: G1, G4
- Mechanism: every generator receives the exclusion list (:118), so no round is an independent draw, and overlap between independent draws is the only signal for how much remains unseen (capture–recapture). "Saturation" thus means the same model, under exclusion pressure, twice produced nothing the judge accepted: a recall ceiling of the model, not an exhausted space. COVERAGE reports it with no estimate of what remains.
- Prediction: after a run stops on "saturation", one fresh generator per angle with no exclusion list, judged as usual, returns valid items absent from kept (low recapture rate). The skill never runs this check, so its report cannot tell a saturated space from a saturated model.
- Locator: absent; belongs in the stop test (SKILL.v1.md:131-134) and COVERAGE (:237-241)
- Fix idea: before accepting saturation, run 1–2 unconstrained fresh generators and report in COVERAGE the share of their valid items already kept; below a threshold, keep exploring.

##### K01.7 Closure and coverage tracked per angle, not per angle × object part or element [A1]
- From: C01.7
- Goal: G1
- Mechanism:
  - Large object: each round gets one angle and one part (:118) with no pairing rule; rotation only guarantees each part is given "at least once" (:37), not under each angle. One empty round on one (angle, part) cell still closes the angle for the whole object (:128).
  - Whole object: nothing records which elements (sections, functions, cost lines, plan steps) any item touched; generators converge on salient elements and silent zones go unreported.
  - COVERAGE counts a part as "examined" even if seen under one angle only (:238-240).
- Prediction: 3-file object, angle "authentication" paired with a file without auth code → empty → closed; the auth code in file 3 is never examined under that angle, yet COVERAGE says all parts examined and the angle explored. Whole 285-line spec: mapping kept items' locators shows sections with zero items; one round on those sections yields new kept items, and COVERAGE never mentioned them.
- Locator: SKILL.v1.md:37, :118, :128, :238-240
- Fix idea: keep an angle × part (or element) matrix, close per cell; after phase 1, run one round on the elements no kept item cites.

##### K01.8 EXPLAIN stop test ignores the measured unexplained share of the effect [A1]
- From: C01.8
- Goal: G1
- Mechanism: in EXPLAIN with a measurable effect, the only quantitative coverage measure ("explained X of Y") is computed for the report only (:240-241, :249); the stop test (:134) never uses it. The loop can declare saturation with most of the effect unexplained and rounds still available; the remainder only lands in TO SETTLE. Note: weights are known only after phase 2, so the fix needs an estimated share or a verify-then-resume step.
- Prediction: dry run on a 30% price rise where kept causes sum to 12 points: two empty rounds give stop="saturation" around round 8–9 with loop and global budget left; report says "explained 12 of 30" with an "unexplained remainder" in TO SETTLE.
- Locator: SKILL.v1.md:134 vs :240-241, :249
- Fix idea: in EXPLAIN with a measurable effect, forbid "saturation" while the estimated unexplained share exceeds 20%, and spend remaining rounds on a "what explains the remainder" angle.

##### K01.9 COMPLETE: angles closed on an old idea version are never reopened; additions unaudited [A1]
- From: C01.9
- Goal: G1
- Mechanism: in COMPLETE the object changes every round (kept gaps integrated, :181), but an angle closes for good after an empty round on the version it saw (:183-185), and "exclude = what the idea covers" (:176) treats integrated additions as covered ground. The run's own additions (new steps, vendors, stakeholders) are never examined under already-closed angles, while saturation is declared.
- Prediction: dry run: rounds 1–2 close "dependencies" and "risks" on v1; round 3 integrates "run a pilot with an external vendor" into v3; no later round targets dependencies or risks, so the final IDEA holds an unaudited vendor dependency.
- Locator: SKILL.v1.md:176, :181, :183-185
- Fix idea: reopen a closed angle whenever an addition touches it, or end with one round per angle restricted to the additions.

##### K01.10 Confirmed causes ranked below the top three are silently never deepened [A1]
- From: C01.10
- Goal: G1 (against the principle at :10)
- Mechanism: phase 3 deepens only "the top 3 confirmed, not actionable causes" (:146). The 4th and later confirmed non-actionable causes get no sub-investigation and no trace; only the budget case is written to TO SETTLE (:149). Depth is cut silently, contradicting "every failure, stop and gap in coverage is stated" (:10).
- Prediction: EXPLAIN run with 5 confirmed non-actionable causes and budget left: causes 4 and 5 appear in CONFIRMED with no sub-causes and no "not deepened" note; COVERAGE lists sub-investigations for 3 causes only.
- Locator: SKILL.v1.md:146-149
- Fix idea: mark every non-deepened cause "not deepened (rank > 3)" in TO SETTLE and COVERAGE, or deepen by unexplained weight while the budget lasts.

#### Merges into earlier items
- (none)

#### Rejected
- (none)

#### New angles
- (none)

### Tour 02 — angle A2 — partie : objet entier

Résultat : 10 candidats, 10 gardés, 0 rejeté, 0 fusion. Non vide.

### Round 02 — angle A2 (Deduplication and exclusion-list mechanics) — candidates

#### C02.1 Undetected duplicates survive to verification, where twins block each other
- Goal: G2, G5 (also G6)
- Mechanism: duplicates are detected only once, in the judge call of each round, and only against the kept list: `DUP(<kept twin>)` means "same mechanism as a kept item" (:62). No code covers two candidates of the same batch that share a mechanism, since neither is kept yet. And no step re-checks the whole kept list before phase 2 or the report: the reconcile list (:275-280) checks section placement and locators, not whether two items are the same. A duplicate missed once (late round, long kept list, other angle, other wording) reaches the verifier, where it becomes one of the item's "rivals" (:78, :141). In EXPLAIN, "confirmed" without direct evidence requires ruling out the rivals that make the same prediction (:84). A twin can never be ruled out, so both copies end as "consistent, not discriminated" in TO SETTLE. With direct evidence, both are confirmed and listed twice. Either way each copy uses one of the 15 verifications.
- Prediction:
  - Text: the codes at :62-67 have no within-batch DUP. This run's own judge prompt had to add one ("`DUP(<candidate id>)`: two candidates of this same batch share a mechanism", prompts/judge.md).
  - Simulation (EXPLAIN, +30% price): K3 "supplier raised the unit price" is kept in round 2 (purchasing). K9 "higher cost of goods from the main vendor" is kept in round 7 (margin), because that judge missed the twin among about 40 kept items. In phase 2 each is the other's rival. Either both end "consistent, not discriminated" although the invoices show the rise, or both are CONFIRMED and "explained X of Y" counts the same 12 points twice (24 of 30).
- Locator: SKILL.v1.md:62, :78, :84, :140-142, :240-241, :275-280
- Fix idea: add a within-batch DUP code, and before phase 2 run one dedup pass over all kept items (cluster by overlapping predictions). A rival with the same mechanism is merged, never verified as a rival.

#### C02.2 Sub-investigations get no parent or sibling findings: cross-level duplicates
- Goal: G2 (also G5, G6)
- Mechanism:
  - **Each sub-investigation starts almost empty.** Every investigate() call starts its own kept and rejected lists from the user-supplied items only (:111). "A sub-investigation receives only its own list plus the chain of parent causes" (:210).
  - **So it re-finds covered ground.** The sub-investigation of cause A never sees A's sibling causes B and C, the parent's rejected or refuted items, or what the other sub-investigations found. It re-finds sibling causes as "sub-causes", two branches find the same sub-cause, and a cause already refuted at the parent level can come back with a different status.
  - **Nothing merges them across levels.** The reconcile rules (:277, :279) compare items, not mechanisms, so a reworded copy passes.
  - **Each copy costs a check.** It uses a verification from the shared cap of 15.
- Prediction: EXPLAIN on a +30% price. The top level confirms A "purchase price up" and B "EUR/USD fell 10%", and refutes T "transport cost". The sub-investigation "Why purchase price up" receives as exclusions its own list plus [A]. It keeps "USD-priced raw materials cost more in EUR" (= B) and "freight surcharge passed on by supplier" (close to T). The report nests B under A and also lists B at the top, and has T both in RULED OUT and as a confirmed sub-cause. "Explained X of Y" counts B twice.
- Locator: SKILL.v1.md:111, :146-148, :210, :277-279
- Fix idea: every sub-investigation receives the global kept and rejected labels as exclusions. A sub-cause that matches an item elsewhere in the tree is linked to it, not kept again.

#### C02.3 Rejected items are banned forever, whatever the rejection reason
- Goal: G1, G4
- Mechanism:
  - **The judge's exception cannot fire.** Every rejected item goes on the exclusion list (:204). The generator gets only the labels, without reasons (:54, :210), and is told "Anything on the exclusion list, even reworded, is forbidden" (:56). So "unless it fixes that item's reason" (:63) can only apply if a generator disobeys.
  - **Rejections for form ban real causes.** A real cause rejected only because it was badly stated (NOTEST, NOMECH) is lost for the rest of the run, exactly like filler.
  - **Rejections based on a premise that later changes stay too.** OFFTOPIC/OPPOSITE verdicts given under a framing the user corrects during phase 1 (:42) are never re-judged. USER-ruled-out items (:38) keep their neighbourhood out of generation for all of phase 1, even if phase 2 shows the user was wrong.
  - **So whether a cause survives depends on how one draw was worded.**
- Prediction:
  - Text: :56 contradicts :63, and the generator's inputs (:54) carry no reasons.
  - Simulation: round 2 proposes "supplier switched freight to air in March" with no prediction, gets NOTEST and goes on the exclusion list. Rounds 3–10 never propose it again, and no log shows an ALREADY-REJECTED item that was later kept. The cause appears nowhere in the report, because RULED OUT holds only items the verifier refuted (:247).
- Locator: SKILL.v1.md:38, :42, :54, :56, :63, :204, :210
- Fix idea: split the exclusion list into "covered" (kept, DUP, refuted) and "rejected for form" (label + reason, may be re-proposed with the reason fixed). Re-judge OFFTOPIC and USER entries when the framing or a verification changes.

#### C02.4 Same mechanism at another location counts as DUP: repeated instances dropped
- Goal: G1 (also G4)
- Mechanism:
  - **The identity key has no location.** An item is a duplicate when it has the "same mechanism" (:62).
  - **So in EXPLORE, later instances of a flaw are lost.** On code or a process ("every flaw"), the second, third… instance of one flaw pattern at another site (another endpoint, file or plan step) is `DUP(<kept twin>)`. It then goes on the exclusion list (:204), so later generators are forbidden to list more instances "even reworded" (:56). The report gives one locator, and the user fixes one site and leaves the others.
  - **For options, identity is undefined.** Ideas and options have no causal mechanism (:58), so "same mechanism" means nothing there, and judges merge or split options arbitrarily (G4).
- Prediction: EXPLORE security audit where unsanitised SQL input exists in /login, /search and /export. Round 1 keeps "/login SQL injection". The /search and /export candidates are DUP (same mechanism), and KEPT shows a single locator. Replaying the judge on the options "Redis cache" and "CDN cache" gives DUP in some runs and two items in others.
- Locator: SKILL.v1.md:56, :58, :62, :204
- Fix idea: make the identity key depend on the mode: mechanism (EXPLAIN), mechanism + location (EXPLORE flaws, each instance kept as another verified locator of the item), lever or decision (options).

#### C02.5 No atomicity rule or SPLIT verdict: compound items hide duplicates and novelties
- Goal: G2, G1 (also G5)
- Mechanism:
  - **Compound candidates are judged all-or-nothing.** Nothing requires one mechanism per item (:56), and every judge code (:62-67) applies to the whole candidate: there is no SPLIT. There is no rule for a candidate that generalises or partly overlaps several kept items either; only "special case of a kept item" is covered (:62). A compound candidate with one duplicate part and one new part is either kept whole (the duplicate stays) or DUP'd whole (the new part is lost).
  - **A kept compound item hides its other parts.** Its 12-word label (:210) can name only one or two of its parts. Later generators do not see the other parts as covered and propose them again.
  - **The verifier gives one status to a bundle of claims** (:78).
- Prediction: in this run, K01.4 and K01.5 were kept whole with four sub-mechanisms each (rounds/r01-verdicts.md). The K01.4 label in exclusions.md ("max_rounds trop petit vs nombre d'angles ; COMPLETE ne peut saturer") leaves out "EXPLORE leaves 14 global rounds unspent" and "line 40 says 4–8 angles vs 8+3". A later generator proposing either finds no matching label. The judge catches it only by reading K01.4's bullets; otherwise it is kept as a duplicate.
- Locator: SKILL.v1.md:56, :62-67, :78, :210
- Fix idea: require one mechanism per item, and add a judge verdict `SPLIT` that keeps the new part and DUPs the rest, with one label per atomic part.

#### C02.6 Generator and judge use different identity tests on different representations
- Goal: G2, G4 (also G1)
- Mechanism:
  - **The two roles test novelty differently.** The generator checks novelty against 12-word labels with the rule "even reworded" (:54, :56, :210). The judge checks it against the kept list with "same mechanism", "special case → detail" and "sharper prediction → merge" (:60, :62). The generator is never told the judge's rule.
  - **So the generator either repeats or self-censors.** It spends its 10 slots on special cases and sharper versions of covered mechanisms, which the judge then counts as not new (G2: going back over covered ground). Or, misled by a label that names a topic rather than a mechanism, it holds back distinct mechanisms on the same topic (G1).
  - **The label itself is unspecified.** Nothing says who writes the canonical label (judge or orchestrator), what it must contain (mechanism, not symptom), its language, or whether it is updated after a merge. So each run builds a different exclusion list (G4).
- Prediction:
  - In this run, the orchestrator had to patch the generator prompt with "even as a special case of a kept item, even under a different angle" (prompts/generator.md). That rule is absent from SKILL :56.
  - The labels in exclusions.md are in French and written by the orchestrator. The judge's kept titles are in English and differ in content: the K01.4 title "Round budget too small for the angle count…" vs the label "max_rounds trop petit vs nombre d'angles ; COMPLETE ne peut saturer". Two canonical forms of one item coexist.
- Locator: SKILL.v1.md:54, :56, :60, :62, :210
- Fix idea: the judge writes each label as "mechanism → effect", with a stable ID and in one fixed language, and updates it on merge. The generator prompt states the judge's identity rule word for word.

#### C02.7 Merges detach claims from verification: details unchecked, sharpened wording keeps status
- Goal: G5, G1 (also G4)
- Mechanism:
  - **A folded special case is never checked.** "A special case of a kept item becomes a detail of that item" (:62). The verifier receives "the item with its prediction" (:78), not its details, and the report has no slot for details: only phase-3 sub-causes are nested (:227-229). So the sharpest, most checkable form of a cause (the specific invoice line, the specific code path) is never verified or reported. Its general parent often ends "consistent, not discriminated".
  - **Two merge rules overlap.** "Same mechanism, sharper prediction → keep the sharper wording" (:62) also fits most special cases, so judges choose between the two rules inconsistently (G4).
  - **A rewritten item keeps its old status.** A merge can rewrite an item that is already verified: COMPLETE verifies within the round (:178-180), and a resumed run merges into verified items (:211). The item keeps its status. The reconcile step re-opens the locator only to see that the quote is there (:278), not whether it supports the new wording.
- Prediction:
  - EXPLAIN: "supplier cost increase" is kept, and the round-4 candidate "steel surcharge line on supplier invoices from March" becomes a detail of it. Phase 2 checks only the general prediction, and the report never cites the invoice line.
  - COMPLETE: round 2 integrates the verified gap "a DPIA is required (CNIL)". Round 5's "DPIA before launch, renewed yearly" is merged as the sharper wording and still shows "verified: CNIL" in WHAT WAS ADDED, though "renewed yearly" was never checked.
- Locator: SKILL.v1.md:62, :78, :178-181, :211, :227-229, :278
- Fix idea: a special case with its own prediction becomes a nested child with its own status. Any merge that changes a verified item's claim resets it to "not verified" and puts it back in the verification queue.

#### C02.8 Lossy "covered: …" compaction breaks DUP matching both ways
- Goal: G2, G1, G4 (also G7)
- Mechanism: "Past about 60 items, summarise each closed angle as 'covered: …'" (:210). The summary replaces item labels with a description of a region.
  - **Under-exclusion (G2).** Items of a closed angle that the summary does not name get proposed again from other angles. :60 does not say whether the judge gets the compacted list or the full one. If it gets the compacted list, it cannot name a `<kept twin>` and keeps them.
  - **Over-exclusion (G1).** Generators avoid the whole described region, including distinct items in still-open angles that touch it.
  - **Variance (G4).** "About 60", who writes the summary and its wording are all unspecified, so the list differs from run to run.
  - **The list is not bounded (G7).** Only closed angles are compacted, and most angles stay open (K01.4), so the list in the generator and judge prompts keeps growing.
- Prediction: a run reaches 65 items. "Transport" (closed, 12 items) becomes "covered: freight and logistics costs". A "regulation" generator then proposes "new truck emission toll raises delivery cost", which is already kept under transport, and the judge, holding only the summary, keeps it. Meanwhile "customs storage fees on held shipments" is never proposed: the log shows no candidate on it after compaction.
- Locator: SKILL.v1.md:60, :210
- Fix idea: never summarise for the judge: give it every canonical label, or the k nearest labels retrieved for each candidate. For generators, compact by listing short labels per angle, not prose summaries, with an exact threshold.

#### C02.9 Exclusion state is not persisted; resume rebuilds it lossily
- Goal: G2, G4
- Mechanism:
  - **Nothing stores the current list.** Only log.md and report.md are written (:286), and the log holds raw candidates and verdicts (:126). It does not hold the current compact list, the canonical labels or the results of merges.
  - **Resuming from the log replays everything.** Resume (:211) has to rebuild the exclusion list by replaying every merge, with freshly worded labels.
  - **Resuming from the report is worse.** "From the previous report if there is no log" loses more: in EXPLAIN/EXPLORE the report keeps only verifier-refuted items in RULED OUT (:247). So every judge-rejected item (DUP, NOTEST, NOMECH, OFFTOPIC, ALREADY-REJECTED) disappears from the exclusion list, and the remaining items are in the writer's wording and the user's language. Resumed generators then propose again the filler the run already rejected.
- Prediction:
  - In this run the orchestrator had to create `exclusions.md` itself and logged it as a deviation from the skill (log.md framing, point (b): "La liste d'exclusion vit dans exclusions.md").
  - Simulation: "encore" in a new session where only report.md is available. The resumed round 1 proposes again several items the first run judged NOTEST or DUP, and they are judged again. A resume rebuilt from the log produces labels worded differently from the first run's.
- Locator: SKILL.v1.md:126, :211, :247, :286
- Fix idea: write `exclusions.md` (ID, canonical label, angle, code, reason) to the run folder after every round, and resume only from it.

#### C02.10 COMPLETE dedups against growing prose; "mentioned" counts as covered
- Goal: G1, G2 (also G7)
- Mechanism:
  - **COMPLETE has no kept list to match against.** Its exclusion list is "what the idea covers + rejected + decisions" (:176), and the judge receives the idea but no kept list (:177). Yet `DUP(<kept twin>)` assumes one (:62).
  - **The compact-label rule cannot apply.** :210 cannot work on a prose document that grows with every version (:181).
  - **"What the idea covers" is undefined.** A plan line that only names a topic ("prévoir la conformité RGPD") makes every gap on that topic look covered. The generator holds it back, or the judge rejects it as DUP, although the plan does not address it.
  - **Not K01.9.** K01.9 is about additions never re-audited under closed angles. This item is about the user's v1 content and the representation used for matching.
- Prediction: plan v1 contains "prévoir la conformité RGPD" and nothing else on the topic. No round proposes "a DPIA is required before processing health data", or the judge rejects it as covered by the plan. The generator and judge prompts grow with each idea version, while the EXPLAIN/EXPLORE list is meant to stay compact (:210).
- Locator: SKILL.v1.md:62, :176-177, :181, :210
- Fix idea: at framing, extract from v1 a list of covered points tagged "addressed" or "mentioned only", and add each integrated addition to it as a labelled item. That list, not the prose, is COMPLETE's exclusion list.

### Round 02 — verdicts

#### Kept

##### K02.1 No within-batch DUP and no global dedup pass: twins reach the verifier and block each other [A2]
- From: C02.1
- Goal: G2, G5 (also G6)
- Mechanism: duplicates are tested once, per round, only against the kept list (`DUP(<kept twin>)`, :62). No code covers two candidates of the same batch that share a mechanism (neither is kept yet), and no step re-checks the whole kept list before phase 2 or the report (the reconcile list :275-280 checks placement and locators, not identity). A twin missed once (other angle, other wording, long kept list) reaches phase 2 as the item's "rival" (:78, :141). In EXPLAIN, "confirmed" without direct evidence needs the same-prediction rivals ruled out (:84); a twin never can be, so both copies end "consistent, not discriminated". With direct evidence both are CONFIRMED and listed twice. Each copy spends one of the 15 verifications.
- Prediction: text: :62-67 has no within-batch DUP (this run's judge prompt had to add one). Simulation, +30% price: "supplier raised the unit price" (round 2) and "higher cost of goods from main vendor" (round 7, judge missed the twin among ~40 kept) are each other's rival in phase 2: either both end in TO SETTLE although invoices show the rise, or both are CONFIRMED and "explained X of Y" counts 12 points twice (24 of 30).
- Locator: SKILL.v1.md:62, :78, :84, :140-142, :240-241, :275-280
- Fix idea: add a within-batch DUP code; before phase 2, run one dedup pass over all kept items (cluster by overlapping predictions); a same-mechanism rival is merged, never verified as a rival.

##### K02.2 Sub-investigations exclude only their own list and parent chain: cross-level duplicates [A2]
- From: C02.2
- Goal: G2 (also G5, G6)
- Mechanism: each investigate() call starts kept/rejected from user items only (:111), and "a sub-investigation receives only its own list plus the chain of parent causes" (:210). It never sees the parent's sibling causes, the parent's rejected or refuted items, or other branches' sub-causes. It re-finds siblings as sub-causes, two branches find the same sub-cause, and a cause refuted at the parent level returns with another status. Reconcile (:277, :279) compares items, not mechanisms, so reworded copies pass; each copy spends a shared verification.
- Prediction: EXPLAIN +30% price; top level confirms A "purchase price up" and B "EUR/USD fell 10%", refutes T "transport cost". "Why purchase price up" keeps "USD-priced raw materials cost more in EUR" (= B) and "freight surcharge passed on by supplier" (≈ T). Report nests B under A and lists B at top; T is in RULED OUT and a confirmed sub-cause; "explained X of Y" counts B twice.
- Locator: SKILL.v1.md:111, :146-148, :210, :277-279
- Fix idea: every sub-investigation receives the global kept and rejected labels as exclusions; a sub-cause matching an item elsewhere in the tree is linked, not kept again.

##### K02.3 Rejected items are excluded forever, whatever the rejection reason [A2]
- From: C02.3
- Goal: G1, G4
- Mechanism: every rejected item goes on the exclusion list (:204); generators get labels only, without reasons (:54, :210), and "anything on the exclusion list, even reworded, is forbidden" (:56). So the judge's exception "unless it fixes that item's reason" (:63) can only fire if a generator disobeys. A real cause rejected for form (NOTEST, NOMECH) is lost like filler; OFFTOPIC verdicts given under a framing the user corrects in phase 1 (:42), and USER ruled-out items (:38), are never re-judged and keep their neighbourhood out of generation. Survival of a cause depends on the wording of one draw. Distinct from K01.2 (angle closure): this is item-level, permanent, even with the angle open.
- Prediction: text: :56 contradicts :63 and :54 carries no reasons. Simulation: round 2 proposes "supplier switched freight to air in March" with no prediction → NOTEST → excluded; rounds 3–10 never propose it; no log ever shows an ALREADY-REJECTED-then-fixed item kept; the cause appears nowhere in the report (RULED OUT holds only verifier-refuted items, :247).
- Locator: SKILL.v1.md:38, :42, :54, :56, :63, :204, :210, :247
- Fix idea: split the list into "covered" (kept, DUP, refuted) and "rejected for form" (label + reason, re-proposable with the reason fixed); re-judge OFFTOPIC and USER entries when framing or a verification changes.

##### K02.4 Identity key has no location (and no definition for options): repeated instances dropped as DUP [A2]
- From: C02.4
- Goal: G1 (also G4)
- Mechanism: an item is a duplicate when it has the "same mechanism" (:62). In EXPLORE on code or a process, the 2nd, 3rd… instance of one flaw pattern at another site is `DUP(<kept twin>)`, then excluded (:204) so later generators may not list more instances (:56). The report gives one locator; the user fixes one site. For ideas and options, which have no causal mechanism (:58), "same mechanism" is undefined and judges merge or split arbitrarily.
- Prediction: EXPLORE security audit with unsanitised SQL input in /login, /search, /export: round 1 keeps "/login SQL injection", the others are DUP, KEPT shows one locator. Replaying the judge on options "Redis cache" vs "CDN cache" gives DUP in some runs, two items in others.
- Locator: SKILL.v1.md:56, :58, :62, :204
- Fix idea: identity key by mode: mechanism (EXPLAIN); mechanism + location (EXPLORE flaws, each instance kept as an extra verified locator of the item); lever or decision (options).

##### K02.5 No atomicity rule or SPLIT verdict: compound items hide duplicates and novelties [A2]
- From: C02.5
- Goal: G2, G1 (also G5)
- Mechanism: nothing requires one mechanism per item (:56) and every judge code applies to the whole candidate (:62-67); only "special case of a kept item" is handled, not partial overlap or generalisation. A candidate with one duplicate part and one new part is kept whole (duplicate survives) or DUP'd whole (new part lost). A kept compound item's ≤12-word label (:210) names one or two parts, so later generators re-propose the others. The verifier gives one status to a bundle of claims (:78).
- Prediction: this run kept K01.4 and K01.5 with four sub-mechanisms each; the K01.4 label in exclusions.md omits "EXPLORE leaves 14 global rounds unspent" and "4–8 vs 8+3 angles". A generator proposing either finds no matching label; only a judge reading K01.4's full bullets catches it.
- Locator: SKILL.v1.md:56, :62-67, :78, :210
- Fix idea: require one mechanism per item; add a judge verdict `SPLIT` that keeps the new part and DUPs the rest, one label per atomic part.

##### K02.6 Generator and judge apply different identity rules to different representations; label unspecified [A2]
- From: C02.6
- Goal: G2, G4 (also G1)
- Mechanism: the generator tests novelty against 12-word labels with "even reworded" (:54, :56, :210); the judge tests against the kept list with "same mechanism", "special case → detail", "sharper prediction → merge" (:60, :62). The generator is never told the judge's rule, so it spends slots on special cases and sharper versions the judge counts as not new (G2), or, misled by a topic-level label, withholds distinct mechanisms on the same topic (G1). Who writes the canonical label, what it must contain (mechanism, not topic), its language and whether it is updated on merge are unspecified, so each run builds a different list (G4). Distinct from K02.3, which concerns rejected items and the missing reasons.
- Prediction: this run's orchestrator had to add "even as a special case of a kept item, even under a different angle" to prompts/generator.md:30, absent from SKILL :56. exclusions.md labels (French, orchestrator-written) and judge titles (English) differ in content for the same item (K01.4): two canonical forms coexist.
- Locator: SKILL.v1.md:54, :56, :60, :62, :210
- Fix idea: the judge writes each label as "mechanism → effect", with a stable ID, in one fixed language, and updates it on merge; the generator prompt states the judge's identity rule verbatim.

##### K02.7 Merges detach claims from verification: folded details never checked, rewritten items keep their status [A5]
- From: C02.7
- Goal: G5, G1 (also G4)
- Mechanism: "a special case of a kept item becomes a detail of that item" (:62), but the verifier receives "the item with its prediction" (:78), not its details, and the report nests only phase-3 sub-causes (:227-229). The sharpest, most checkable form of a cause (specific invoice line, code path) is never verified or reported, while its general parent often ends "consistent, not discriminated". The "sharper prediction → keep sharper wording" rule also fits most special cases, so judges pick between the two rules inconsistently (G4). A merge can rewrite an already verified item (COMPLETE verifies in-round, :178-180; resume merges into verified items, :211) and the item keeps its status; reconcile re-opens the locator only for presence of the quote (:278), not support of the new wording.
- Prediction: EXPLAIN: round-4 "steel surcharge line on supplier invoices from March" becomes a detail of "supplier cost increase"; phase 2 checks only the general prediction and the report never cites the invoice line. COMPLETE: verified "a DPIA is required (CNIL)" merged in round 5 into "DPIA before launch, renewed yearly" still shows "verified: CNIL" though "renewed yearly" was never checked.
- Locator: SKILL.v1.md:62, :78, :178-181, :211, :227-229, :278
- Fix idea: a special case with its own prediction becomes a nested child with its own status; any merge that changes a verified item's claim resets it to "not verified" and re-queues it.

##### K02.8 Lossy "covered: …" compaction breaks DUP matching in both directions [A2]
- From: C02.8
- Goal: G2, G1, G4 (also G7)
- Mechanism: past ~60 items, closed angles become prose summaries "covered: …" (:210). Under-exclusion: items the summary does not name are re-proposed from other angles, and if the judge gets the compacted list (:60 does not say) it cannot name a `<kept twin>` and keeps them. Over-exclusion: generators avoid the whole described region, including distinct items in open angles. Variance: "about 60", the summary's author and wording are unspecified. Unbounded: only closed angles are compacted and most stay open (K01.4), so prompts keep growing.
- Prediction: run at 65 items; closed "transport" (12 items) becomes "covered: freight and logistics costs". A "regulation" generator proposes "new truck emission toll raises delivery cost", already kept under transport, and the judge holding only the summary keeps it; "customs storage fees on held shipments" gets no candidate after compaction.
- Locator: SKILL.v1.md:60, :210
- Fix idea: never summarise for the judge (all canonical labels, or the k nearest labels per candidate); for generators compact to short labels per angle, not prose, with an exact threshold.

##### K02.9 Exclusion state is not persisted; resume rebuilds it lossily [A7]
- From: C02.9
- Goal: G2, G4
- Mechanism: only log.md and report.md are written (:286); the log holds raw candidates and verdicts (:126), not the current compact list, canonical labels or merge results. Resume from the log (:211) must replay every merge with freshly worded labels. Resume "from the previous report if there is no log" is worse: in EXPLAIN/EXPLORE the report keeps only verifier-refuted items (:247), so every judge-rejected item (DUP, NOTEST, NOMECH, OFFTOPIC, ALREADY-REJECTED) drops off the exclusion list, and the rest are in the writer's wording and user's language; resumed generators re-propose filler already rejected.
- Prediction: this run's orchestrator had to create exclusions.md and logged it as a deviation (log.md:20, point (b)). "encore" in a new session with only report.md: resumed round 1 re-proposes items the first run judged NOTEST or DUP; a resume from the log yields labels worded differently from the first run.
- Locator: SKILL.v1.md:126, :211, :247, :286
- Fix idea: write `exclusions.md` (ID, canonical label, angle, code, reason) to the run folder after every round, and resume only from it.

##### K02.10 COMPLETE dedups against growing prose; "mentioned" counts as covered [A2]
- From: C02.10
- Goal: G1, G2 (also G7)
- Mechanism: COMPLETE's exclusion is "what the idea covers + rejected + decisions" (:176) and its judge receives the idea but no kept list (:177), though `DUP(<kept twin>)` assumes one (:62). The compact-label rule (:210) cannot apply to a prose document that grows each version (:181). "What the idea covers" is undefined: a plan line that only names a topic makes every gap on it look covered, so it is withheld or judged DUP. Distinct from K01.9 (additions not re-audited): this is about matching against the user's v1 content and the representation used.
- Prediction: plan v1 says only "prévoir la conformité RGPD"; no round proposes "a DPIA is required before processing health data", or the judge rejects it as covered. Generator and judge prompts grow with each idea version.
- Locator: SKILL.v1.md:62, :176-177, :181, :210
- Fix idea: at framing, extract from v1 a list of covered points tagged "addressed" or "mentioned only"; add each integrated addition as a labelled item; that list, not the prose, is COMPLETE's exclusion list.

#### Merges into earlier items
- (none)

#### Rejected
- (none)

#### New angles
- (none)
