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

### Tour 03 — angle A3 — partie : objet entier

Résultat : 10 candidats, 10 gardés, 0 rejeté, 0 fusion. Non vide.

### Round 03 — angle A3 — candidates

#### C03.1 Nothing persisted after Phase 1 rounds: interrupt or crash leaves no report
- Goal: G3 (also G5)
- Mechanism:
  - **report.md exists only at the very end.** It is written in PHASE 4 (:154). The log holds only Phase 1 rounds: angle, object part, candidates and verdicts (:126, :286). Nothing on disk records verification statuses, evidence locators, `verifications_used`, `total_rounds`, the phase reached or the position in the recursion.
  - **An interrupt or crash gives the model no step to react.** In Claude Code, an Esc interrupt, an API error, a closed terminal or an ended session stops the turn at once. The model never gets the step that :208 assumes ("report from the current state with 'interrupted (PHASE k)'"). So the run ends with no report, and every completed verification is lost.
  - **Resume cannot label or recover the stop.** :211 asks for "previous run interrupted (PHASE k, round n)", but the log has no phase markers, so PHASE k cannot be read from it. Phase 2 work has to be redone from zero.
  - This differs from K02.9, which covers the exclusion list only. Here the loss is the verification results, the counters and the report itself.
- Prediction:
  - Text: no line writes report.md or any verification result before PHASE 4 (:154, :286).
  - Simulation: end the session after verification 7 of 15. The run folder holds log.md with rounds only and no report.md. Nothing shows that 7 items were verified or that PHASE 2 was reached. "continue" verifies those 7 items again.
- Locator: SKILL.v1.md:126, :154, :208, :211, :286
- Fix idea: after every round and every verification, rewrite a provisional report.md (stop = "in progress (PHASE k)") and append the statuses and counters to the log.

#### C03.2 Round counts don't bound orchestrator context; payloads pass through it repeatedly
- Goal: G3, G7
- Mechanism:
  - **Every payload goes through the orchestrator's context.** In Claude Code, each subagent prompt is part of the orchestrator's context, and so is each subagent result. The spec pastes the object between delimiters into every role prompt (:51, :54). The judge gets the whole kept list, the rejected list with reasons and the batch every round (:60). The orchestrator also appends the raw candidates and verdicts to log.md (:126, :286).
  - **The cost of a round grows as the run goes on.** One round puts the object, the candidates (twice) and the verdicts into the orchestrator's context, plus a judge input that grows each round, plus the log write. Over a run the total grows roughly quadratically.
  - **The proxy is not calibrated.** The only context safeguard is a round count (24 of 30), justified by "The model cannot measure its own context, so use these counts" (:208). That count says nothing about object size or list growth, so compaction, not budget, becomes the real stop. Single-agent mode keeps the same 30/15 caps with every role in one context (:39, :49).
- Prediction:
  - Measurements in this run: one round's candidates plus verdicts are 23.4 KB (r01) and 30.4 KB (r02), so about 6–8k tokens. The object is 24 KB, about 6k tokens.
  - Under :51/:60/:126, one round therefore costs about 20–25k orchestrator tokens. A 200k window compacts around round 8, long before round 24.
  - This run's orchestrator already had to bypass :51 to afford the run: log.md:20, deviation (a), "les sous-agents lisent l'objet par chemin de fichier … pour économiser des tokens".
- Locator: SKILL.v1.md:39, :49, :51, :54, :60, :126, :208
- Fix idea: pass the object, the lists and the outputs as file paths that subagents read and write; the orchestrator handles only IDs, verdict codes and counters.

#### C03.3 Compaction checked only before Phase 1 rounds; later phases run on summary
- Goal: G3, G5 (also G4)
- Mechanism:
  - **Only one place tests for compaction.** That is the top of a Phase 1 round (:114). The Phase 3 recursion test (:147) has no compaction condition. Phase 2 (15 verifier reports with verbatim quotes and locators) and Phase 3 (whole sub-investigations) are where the context peaks, yet nothing detects a compaction there.
  - **After a compaction the state is not rebuilt.** Nothing says to reload it from disk. The rest of the verifications, the reconcile step and the writer work from the compaction summary, in which exact predictions, locators, counters and the recursion position are paraphrased or dropped.
  - **The stop label hides the cause.** A compaction stop is labelled "budget" (:115), exactly like using up 24 rounds. COVERAGE cannot tell "cut by context at round 4" from "spent the whole budget", and a resume cannot tell whether budget remains.
- Prediction:
  - Text: :147 has no "or compacted"; :115 maps compaction to "budget".
  - Simulation: compaction after verification 9. The last 6 verifier calls receive items rebuilt from the summary (wording no longer matches the log). The re-check at :278 then downgrades items whose paraphrased locators do not match. COVERAGE reports stop="budget" with far fewer than 24 rounds.
- Locator: SKILL.v1.md:114-115, :147, :208, :278
- Fix idea: check for compaction before every role call in every phase; after one, rebuild the state only from the run files and log stop = "context (PHASE k)".

#### C03.4 Nothing stops the turn ending before the report; mandated messages invite it
- Goal: G3, G7
- Mechanism:
  - **A message with no tool call ends the turn.** In Claude Code, the run then stays suspended until the user writes again.
  - **The spec requires such messages mid-run.** It asks for a framing message "and continue without waiting" (:42) and a one-line update after Phase 1 (:213). Taking "any correction they make before phase 1 ends" (:42) assumes the user can write while the turn runs.
  - **No rule or packaging keeps the turn alive.** No rule says "never end the turn before report.md exists", and plugin.v1.json ships no hook that blocks a premature stop. In long tool loops, models also tend to stop and ask "shall I continue?". :206 forbids waiting for new angles only.
  - The result: a run that stops after framing or after Phase 1 ends with no report, and a user who is away never sees one.
- Prediction:
  - Text: no line forbids ending the turn before PHASE 4; plugin.v1.json contains only name and description.
  - Simulation with the user present: the first assistant message is the framing with no tool call, and no round runs until the user replies. If they never reply, log.md has a framing and no rounds.
- Locator: SKILL.v1.md:42, :206, :213; plugin.v1.json (no hooks)
- Fix idea: rule "any message to the user mid-run is followed by the next tool call in the same response; never end the turn before report.md exists", plus an optional Stop hook that checks for report.md.

#### C03.5 No role-call timeout: a blocked or runaway subagent freezes the run
- Goal: G3, G7
- Mechanism:
  - **"Times out" can never fire.** :207 retries a role call that "times out", but the spec sets no time limit and no tool-call limit for any role. A foreground subagent call in Claude Code has none by default. :78 gives "each check a time limit" with no value, and only for checks inside the verifier.
  - **Two cases follow:**
    - **Blocked:** a verifier or generator hits a permission prompt (Bash to run tests, WebFetch on a new domain, Write for the log) and waits for a human. The spec plans for an absent user (:33, :35), so the whole run freezes and never reaches a report.
    - **Runaway:** nothing caps the number of tool calls in one verification (reruns, crawling, repeated test suites). Cost and time per verification are unbounded, times 15, and the rounds/verifications budget (:39) cannot see it.
- Prediction:
  - Text: no duration, token or tool-call limit appears in :39, :78 or :207.
  - Simulation in default permission mode with the user away: the first verifier that runs `pytest` sits on the approval prompt indefinitely. log.md stops after the last Phase 1 round, and report.md never appears.
- Locator: SKILL.v1.md:33, :35, :39, :78, :207
- Fix idea: at framing, settle tool permissions (pre-approve, or restrict unattended roles to tools that need no prompt), and give each role a wall-clock and tool-call cap; an overrun counts as FAILED.

#### C03.6 Resume has no budget: zero new rounds or uncapped re-spending
- Goal: G3, G4
- Mechanism:
  - **The spec never says how much budget a resumed run gets.** Resume (:211) says to "continue the round numbering" and that "dig into X" runs investigate(X), "even beyond max_depth". `total_rounds` and `verifications_used` are global (:105-106, :209), but the spec never says whether they reset on resume. `verifications_used` is not even in the log (:286), so it cannot be restored.
  - **Reading A, counters carried over:** a run that stopped on budget at 24 has investigate(X) leave Phase 1 at :114 before any round, and Phase 2 has 0 verifications left. "dig into X" returns "+0 rounds".
  - **Reading A in EXPLORE:** continuing the numbering at round 11 in `for round from 1 to max_rounds` runs zero rounds.
  - **Reading B, counters reset:** every "encore" gets a fresh 30 rounds and 15 verifications, so the "one global budget" (:209) has no ceiling across resumes.
  - Two orchestrators can pick different readings, which gives different results.
- Prediction: dry run. An EXPLAIN run stops with stop="budget", total_rounds=24 and verifications_used=15. Under the pseudocode as written, the user's explicit "dig into X" produces a report with "+0 rounds" and nothing verified.
- Locator: SKILL.v1.md:105-106, :113-116, :209, :211, :286
- Fix idea: define a per-resume budget (e.g. max_rounds new rounds and 5 verifications), record it and the counters in the log, and report it in COVERAGE.

#### C03.7 Depth-0 verification spends the global cap; sub-causes never verifiable, depth 2 unreachable
- Goal: G5, G1
- Mechanism:
  - **Depth 0 spends the whole cap first.** Phase 2 at depth 0 runs before Phase 3. It verifies "kept + USER items … while verifications_used < 15" (:140), so any run with 15 or more kept items spends the whole global cap there (:106, :209). Ten rounds easily reach that: round 1 of this run alone kept 10 items.
  - **Every sub-investigation is then unverifiable.** The Phase 2 of each sub-investigation has 0 verifications left, so every sub-cause becomes "not verified (budget)" (:143). Depth-1 Phase 3 deepens only *confirmed* causes (:146), so it never recurses and max_depth=2 (:39) can never be reached.
  - **The sub-investigation rounds produce only unverified leads.** Up to 14 rounds go into sub-investigations whose results all land in TO SETTLE. Meanwhile low-ranked depth-0 items (#4–#15) were verified ahead of the sub-causes of the top 3, which are the point of EXPLAIN.
- Prediction: dry run. EXPLAIN with 16 kept items at depth 0: Phase 2 uses 15 verifications. Phase 3 opens 3 sub-investigations whose Phase 2 loops run 0 times. Every sub-cause is "not verified (budget)", no depth-2 call ever happens, and the CONFIRMED tree has no confirmed sub-cause.
- Locator: SKILL.v1.md:39, :106, :140-143, :146-148, :209
- Fix idea: reserve part of the verification cap for sub-causes (e.g. 9 for depth 0, 6 for deeper levels), and verify depth 0 by rank, top first.

#### C03.8 Depth-first recursion lets the first branch eat its siblings' rounds
- Goal: G1, G4
- Mechanism:
  - **Rounds are spent depth-first, in call order.** Phase 3 calls investigate() on the top 3 causes one after the other (:146-148), and each call runs its own full Phase 1 (up to `max_rounds` = 10) and its own Phase 3 before returning. The shared counter (:106, :114) is therefore spent in call order, not split across the branches.
  - **The arithmetic:** depth 0 uses 10 rounds. Cause #1's sub-investigation takes 10 (total 20). Then either its own depth-2 child or cause #2 gets the last 4 (24), and the rest get "not deepened (budget)" (:149).
  - **Which cause gets deepened is arbitrary.** It depends on recursion order and on how "weight" ties are broken, not on need. Two runs with the same causes ranked differently deepen different causes.
  - This differs from K01.10, which covers causes beyond the top 3. This item concerns the top 3 themselves.
- Prediction: dry run. EXPLAIN with 3 confirmed, non-actionable causes and verifications left. COVERAGE shows sub-investigation 1 with 10 rounds, the next call with 4 rounds and stop="budget", and the third "not deepened (budget)".
- Locator: SKILL.v1.md:106, :114, :146-149
- Fix idea: before recursing, split the remaining rounds evenly across the selected causes (breadth-first), each sub-investigation capped at its share.

#### C03.9 Partial role outputs unchecked: missing verdicts vanish, truncated items become rejections
- Goal: G1, G3
- Mechanism:
  - **No completeness check exists.** :207 handles errors, "malformed output" (undefined) and overflow ("more than 10 … keep the first 10"). Nothing checks that every candidate got exactly one verdict, or that a candidate has all its fields. Candidates have no IDs to match against.
  - **Missing verdicts vanish.** A judge answer that covers 8 of 10 candidates is well-formed, so it is not retried. The 2 skipped candidates are neither kept, nor rejected, nor "unjudged", and they never enter the exclusion list. If the 8 judged items are all DUP, the round counts as empty (:157) and closes the angle.
  - **Truncated items become rejections.** A generator answer cut mid-item (output limit, early stop) yields an item with no prediction. It is judged NOTEST and enters the rejected list: an artifact of the failure is excluded as filler.
- Prediction:
  - Text: no line requires verdict count = candidate count or per-candidate IDs.
  - Dry run: 10 candidates, 8 verdicts (all DUP). By :157 the round is empty and the angle closes. The 2 skipped candidates appear in no list, no report section and no COVERAGE failure line.
- Locator: SKILL.v1.md:119, :157, :207
- Fix idea: number candidates; require one verdict per ID; a missing verdict or a truncated item counts as a partial failure (re-judge or "unjudged"), never as empty or NOTEST.

#### C03.10 Failure policy covers only Phase-1 round calls; other failures pass as results
- Goal: G3, G5
- Mechanism:
  - **The policy has a narrow scope.** Retry, FAILED and the 2-in-a-row stop are defined for "either call" of a Phase 1 round (:120-123). The vocabulary "failed (PHASE k)" (:207-208) implies other phases, but nothing ever sets it for k ≠ 1. Every other call has no failure branch:
    - **New-angle generator** (:132-133, :188-189): an error or empty output reads as "none", so stop = "saturation". This is the silent failure that looks like "nothing more to find", which :10 forbids.
    - **Verifier** (:140-143): a failed call still increments `verifications_used`, so one transient error permanently uses up that item's check. With a systemic failure (Bash denied in headless mode, sandbox missing, network outage), all 15 checks fail one after another, 30 calls with retries, and the stop reason stays "saturation" or "budget".
    - **Locator re-check** (:278): a re-open that fails (URL down, the verifier's temp copy gone, permission denied) has no branch of its own, so it becomes "evidence not found on re-check". A correct confirmed item is downgraded because of a tool failure.
    - **Phases 2 and 3 after stop = "failed (PHASE 1)"** still spawn verifiers and sub-investigations into the same outage.
- Prediction:
  - Text: :120 covers only the round's generator and judge, :133 maps "none" straight to saturation, and :278 has no failure branch.
  - Simulation: headless run where Bash is auto-denied. All 15 verifications return "not verified (tool failure)" after 30 calls, and COVERAGE still says stop="saturation".
- Locator: SKILL.v1.md:10, :120-123, :132-133, :140-143, :188-189, :207-208, :278
- Fix idea: one policy for every call (retry once, then FAILED; a failed check does not use up the cap; 2 consecutive failures in any phase → report with "failed (PHASE k)"; a failed re-check → "re-check failed", not "not found").

### Round 03 — verdicts

#### Kept

##### K03.1 No checkpoint after Phase 1: an interrupt or ended session leaves no report and loses every verification [A3]
- From: C03.1
- Goal: G3 (also G5)
- Mechanism: report.md is written only in PHASE 4 (:154); the log holds only Phase 1 rounds (:126, :286). Verification statuses, evidence locators, `verifications_used`, `total_rounds`, the phase reached and the recursion position live only in the orchestrator's context. In Claude Code an Esc interrupt, API error, closed terminal or ended session stops the turn at once, so the step :208 assumes ("report from the current state with 'interrupted (PHASE k)'") never runs when the session itself is gone. Resume cannot recover the stop either: :211 wants "previous run interrupted (PHASE k, round n)", but the log carries no phase markers. Distinct from K02.9 (exclusion state only): here the lost state is the verification results, the counters and the report itself.
- Prediction: text: no line writes report.md or any verification result before PHASE 4 (:154, :286). Simulation: end the session after verification 7 of 15 → the run folder holds log.md with rounds only and no report.md; nothing shows PHASE 2 was reached; "continue" verifies the same 7 items again.
- Locator: SKILL.v1.md:126, :154, :208, :211, :286
- Fix idea: after every round and every verification, rewrite a provisional report.md (stop = "in progress (PHASE k)") and append statuses, locators and counters to the log.

##### K03.2 Every payload transits the orchestrator's context; the round-count proxy is uncalibrated, so compaction becomes the real stop [A7]
- From: C03.2
- Goal: G3, G7
- Mechanism: in Claude Code each subagent prompt and each subagent result sits in the orchestrator's context. The spec pastes the object into every role prompt (:51, :54), sends the judge the whole kept list, rejected list with reasons and batch every round (:60), and has the orchestrator write raw candidates and verdicts to log.md (:126, :286). One round thus loads the object twice, the candidates two to three times, the verdicts and a judge input that grows each round. The only context safeguard is a round count (24 of 30, :208) that ignores object size and list growth; single-agent mode keeps the same caps with every role in one context (:39, :49). Distinct from K02.8 (lossy compaction of the exclusion list for generators and judge): this is orchestrator-side context cost and the stop it triggers.
- Prediction: this run's files: r01 candidates + verdicts = 23.4 KB, r02 = 30.4 KB (about 6–8k tokens per round); object 24 KB (about 6k tokens). Under :51/:60/:126 a round costs about 20–25k orchestrator tokens, so a 200k window compacts around round 8, far before round 24. This run already bypassed :51 for that reason (log.md, framing, deviation (a)).
- Locator: SKILL.v1.md:39, :49, :51, :54, :60, :126, :208
- Fix idea: subagents read the object and lists from file paths and write their outputs to files; the orchestrator handles only IDs, verdict codes and counters.

##### K03.3 Compaction is detected only before Phase 1 rounds; Phases 2–3 continue on the summary, and the stop is labelled "budget" [A3]
- From: C03.3
- Goal: G3, G5 (also G4)
- Mechanism: the only compaction test is at the top of a Phase 1 round (:114). The Phase 3 recursion test (:147) has none, and Phase 2 has none, although that is where context peaks (15 verifier reports with verbatim quotes, whole sub-investigations). No rule says to rebuild state from disk after a compaction, so the remaining verifications, the reconcile step and the writer work from a summary in which predictions, locators, counters and recursion position are paraphrased or dropped. A compaction stop is mapped to "budget" (:115), so COVERAGE and a later resume cannot tell "cut by context at round 4" from "spent the budget". Builds on K03.1 (rebuilding needs persisted state) but is a distinct gap: detection and handling of a mid-run compaction.
- Prediction: text: :147 has no "or compacted"; :115 maps compaction to "budget". Simulation: compaction after verification 9 → the last 6 verifier calls receive items rebuilt from the summary, wording no longer matching the log; the :278 re-check downgrades items whose paraphrased locators do not match; COVERAGE shows stop="budget" with far fewer than 24 rounds.
- Locator: SKILL.v1.md:114-115, :147, :208, :278
- Fix idea: check for compaction before every role call in every phase; after one, rebuild state only from the run files and record stop = "context (PHASE k)".

##### K03.4 No rule keeps the turn alive until the report exists; mandated mid-run messages invite a premature turn end [A3]
- From: C03.4
- Goal: G3, G7
- Mechanism: in Claude Code an assistant message with no tool call ends the turn, and the run then waits for the user. The spec requires mid-run messages: the framing "and continue without waiting" (:42) and a one-line update after Phase 1 (:213), without saying that the next tool call must follow in the same response. No rule says "never end the turn before report.md exists", :206 forbids waiting only for new angles, and plugin.v1.json ships no Stop hook. Long tool loops also tend to stop on "shall I continue?". A run that stops after framing or after Phase 1 ends with no report, and an absent user never gets one.
- Prediction: text: no line forbids ending the turn before PHASE 4; plugin.v1.json holds only name and description. Simulation with the user present: the first assistant message is the framing with no tool call, and no round runs until the user replies; if they never reply, log.md has a framing and no rounds.
- Locator: SKILL.v1.md:42, :206, :213; plugin.v1.json (no hooks)
- Fix idea: rule "any message to the user mid-run is followed by the next tool call in the same response; never end the turn before report.md exists", plus an optional Stop hook that checks for report.md.

##### K03.5 No per-role time or tool-call cap and no permission setup: a blocked or runaway subagent stalls the run [A3]
- From: C03.5
- Goal: G3, G7
- Mechanism: :207 retries a call that "times out", but no role has a time, token or tool-call limit, so that branch never fires; :78 gives "each check a time limit" with no value. Blocked: a generator or verifier hits a permission prompt (Bash for tests, WebFetch on a new domain, Write for the log) and waits for a human, while the spec explicitly plans for an absent user (:33, :35), so the run freezes before any report. Runaway: nothing caps the tool calls of one verification (reruns, crawling, repeated test suites), so time and cost per check are unbounded, ×15, invisible to the rounds/verifications budget (:39).
- Prediction: text: no duration, token or tool-call limit in :39, :78 or :207. Simulation in default permission mode with the user away: the first verifier that runs `pytest` sits on the approval prompt indefinitely; log.md stops after the last Phase 1 round and report.md never appears.
- Locator: SKILL.v1.md:33, :35, :39, :78, :207
- Fix idea: at framing, settle tool permissions (pre-approve, or limit unattended roles to tools that need no prompt); give each role a wall-clock and tool-call cap; an overrun counts as FAILED.

##### K03.6 Resume budget undefined: carried-over counters give zero new rounds, reset counters give an uncapped budget [A3]
- From: C03.6
- Goal: G3, G4
- Mechanism: resume (:211) says "continue the round numbering" and lets "dig into X" run investigate(X) "even beyond max_depth", but never says whether the global `total_rounds` and `verifications_used` (:105-106, :209) carry over or reset; `verifications_used` is not even logged (:286). Reading A (carried over): a run stopped at 24 rounds leaves investigate(X) at :114 before any round, with 0 verifications left; in EXPLORE, continuing the numbering at 11 in `for round from 1 to max_rounds` runs zero rounds. Reading B (reset): each "encore" gets a fresh 30 rounds and 15 verifications, so the "one global budget" (:209) has no ceiling across resumes. Two orchestrators pick different readings and give different results. Distinct from K02.9 (what exclusion state is restored).
- Prediction: dry run: EXPLAIN stops with stop="budget", total_rounds=24, verifications_used=15; under the pseudocode as written, the user's explicit "dig into X" yields "+0 rounds" and nothing verified.
- Locator: SKILL.v1.md:105-106, :113-116, :209, :211, :286
- Fix idea: define a per-resume budget (e.g. max_rounds new rounds and 5 verifications), record it and the counters in the log, report it in COVERAGE.

##### K03.7 Depth-0 Phase 2 can spend the whole verification cap: sub-causes are never verifiable and depth 2 is unreachable [A3]
- From: C03.7
- Goal: G5, G1
- Mechanism: Phase 2 at depth 0 runs before Phase 3 and verifies "kept + USER items … while verifications_used < 15" (:140) against the single global cap (:106, :209). With 15 or more kept items (round 1 of this run alone kept 10), depth 0 spends all 15. Each sub-investigation's Phase 2 then has 0 left, so every sub-cause is "not verified (budget)" (:143); depth-1 Phase 3 deepens only confirmed causes (:146), so it never recurses and max_depth = 2 (:39) is unreachable. The sub-investigation rounds yield only TO SETTLE leads, while low-ranked depth-0 items were verified ahead of the sub-causes of the top 3, which are the point of EXPLAIN.
- Prediction: dry run, EXPLAIN with 16 kept items at depth 0: Phase 2 uses 15 verifications; Phase 3 opens 3 sub-investigations whose Phase 2 loops run 0 times; every sub-cause is "not verified (budget)", no depth-2 call happens, the CONFIRMED tree has no confirmed sub-cause.
- Locator: SKILL.v1.md:39, :106, :140-143, :146-148, :209
- Fix idea: reserve part of the verification cap for deeper levels (e.g. 9 for depth 0, 6 below) and verify depth 0 top-ranked first.

##### K03.8 Depth-first recursion spends the shared round budget in call order: the first branch starves its siblings [A3]
- From: C03.8
- Goal: G1, G4
- Mechanism: Phase 3 calls investigate() on the top 3 causes one after another (:146-148); each call runs its full Phase 1 (up to 10 rounds) and its own Phase 3 before returning, so the shared counter (:106, :114) is spent in call order, not split. Depth 0 uses 10 rounds; cause #1's sub-investigation takes 10 (total 20); its own depth-2 child or cause #2 gets the last 4 (24); the rest get "not deepened (budget)" (:149). Which cause is deepened depends on recursion order and weight tie-breaks, not on need, so two runs ranking the same causes differently deepen different causes. Distinct from K01.10 (causes ranked beyond 3) and from K03.7 (verification cap, not rounds).
- Prediction: dry run, EXPLAIN with 3 confirmed non-actionable causes: COVERAGE shows sub-investigation 1 with 10 rounds, the next call with 4 rounds and stop="budget", the third cause "not deepened (budget)".
- Locator: SKILL.v1.md:106, :114, :146-149
- Fix idea: before recursing, split the remaining rounds across the selected causes (breadth-first), each sub-investigation capped at its share.

##### K03.9 No completeness check on role outputs: skipped verdicts vanish, truncated items become NOTEST rejections [A3]
- From: C03.9
- Goal: G1, G3
- Mechanism: :207 handles errors, an undefined "malformed output" and overflow, but nothing checks that every candidate got exactly one verdict or that each candidate has all its fields; candidates carry no IDs to match. A judge answer covering 8 of 10 candidates is well formed, so it is not retried: the 2 skipped candidates are neither kept, rejected nor "unjudged", and never enter the exclusion list; if the 8 judged ones are all DUP, the round counts as empty (:157) and closes the angle (K01.2). A generator answer cut mid-item (output limit) yields an item with no prediction, judged NOTEST and then excluded for good (K02.3): a failure artifact is filed as filler.
- Prediction: text: no line requires verdict count = candidate count or per-candidate IDs. Dry run: 10 candidates, 8 verdicts (all DUP) → round empty, angle closed; the 2 skipped candidates appear in no list, no report section and no COVERAGE failure line.
- Locator: SKILL.v1.md:119, :157, :207
- Fix idea: number candidates; require one verdict per ID; a missing verdict or truncated item is a partial failure (re-judge or "unjudged"), never empty or NOTEST.

##### K03.10 Failure consequences are defined only for Phase 1 round calls: other failures read as saturation, spend the cap or downgrade evidence [A3]
- From: C03.10
- Goal: G3, G5
- Mechanism: the retry-once rule of :207 covers every role call, but the consequences (FAILED counting, "failed in a row", stop = "failed (PHASE k)") exist in the pseudocode only for "either call" of a Phase 1 round (:120-123); nothing ever sets "failed (PHASE k)" for k ≠ 1. Elsewhere: a failed new-angle generator reads as "none" → stop = "saturation" (:132-133, :188-189), the silent failure :10 forbids; a failed verifier call still increments `verifications_used` (:142), so a transient error permanently uses up that item's check, and a systemic outage (Bash denied headless, sandbox missing, network down) burns all 15 checks (30 calls with retries) with no early stop, while the stop reason stays "saturation" or "budget"; a failed locator re-open (URL down, temp copy gone, permission denied) has no branch and becomes "evidence not found on re-check" (:278), downgrading a correct confirmed item.
- Prediction: text: :120 covers only the round's generator and judge, :133 maps "none" straight to saturation, :278 has no failure branch. Simulation: headless run with Bash auto-denied → all 15 verifications "not verified (tool failure)" after 30 calls, COVERAGE stop="saturation".
- Locator: SKILL.v1.md:10, :120-123, :132-133, :140-143, :188-189, :207-208, :278
- Fix idea: one policy for every call: retry once, then FAILED; a failed check does not consume the cap; 2 consecutive failures in any phase → report with "failed (PHASE k)"; a failed new-angle call is a failure, not "none"; a failed re-check → "re-check failed", not "not found".

#### Merges into earlier items
- (none)

#### Rejected
- (none)

#### New angles
- (none)

### Tour 04 — angle A4 — partie : objet entier

Résultat : 10 candidats, 10 gardés, 0 rejeté, 0 fusion. Non vide.

### Round 04 — angle A4 — Reproducibility — candidates

#### C04.1 Judge, verifier and writer prompts improvised by each orchestrator
- Goal: G4 (also G5, G6)
- Mechanism: only the generator gets a verbatim instruction (line 56). The judge, verifier and writer are described in prose (inputs, codes, statuses), and every orchestrator writes its own prompt from that description. What gets carried over changes from run to run: the two examples, the merge rule, "OPPOSITE applies only in EXPLAIN", the refute-first order, the status list. So the same batch gets different verdicts and statuses. This happens even with one orchestrator model, because rewording a prompt is a sampling choice.
- Prediction: in the text, the only fixed wording for these roles is the two suffixes (lines 50–51), and line 100 gives the writer one sentence ("It writes the report (section 6) from the results, adding nothing."). In a simulated run, two orchestrators audit the same EXPLORE batch. One judge prompt leaves out line 69. That judge then rejects coexisting items as `OPPOSITE`, and the other does not.
- Locator: absent. Verbatim templates should sit next to SKILL.v1.md:54–56 for each role (at SKILL.v1.md:60, 78, 100), or in a references/ file the skill loads.
- Fix idea: ship one verbatim prompt template per role with placeholders, and forbid paraphrasing them.

#### C04.2 Subagent type and model per role unpinned and unrecorded
- Goal: G4, G7
- Mechanism: line 48 says only "spawn a fresh generator… separate subagents". It names no subagent type and no model. An orchestrator may give the cheap-looking roles (judge, verifier) a lighter or read-only agent type in one run and the main model in another. Strictness, how many items are kept and what the verifier can execute (it has to run tests, line 78) then change between runs. COVERAGE does not record the choice, so the variance cannot be traced either.
- Prediction: the text has no line naming a subagent type or model, and COVERAGE (lines 237–241) has no field for one. In a simulated run, a verifier spawned as a read-only exploration agent cannot run the test that a general-purpose agent runs. Items move from "confirmed" to "untestable".
- Locator: SKILL.v1.md:48 (choice left open); SKILL.v1.md:237–241 (not recorded)
- Fix idea: pin the agent type and model for each role (default: general-purpose, inheriting the main model) and print them in COVERAGE.

#### C04.3 Verification order under the 15-cap rests on unscored judgments
- Goal: G4, G5
- Mechanism: no role outputs plausibility, impact or cost. The orchestrator ranks the kept list by gut feeling ("most plausible and cheapest first", "highest impact first, then cheapest"). There is no scale, no rule for combining the two criteria, and no tie-break. Ten rounds easily keep more than 15 items, so this ranking decides which items can reach CONFIRMED and which are sent to TO SETTLE "not verified (budget)".
- Prediction: line 138 reads "order ← EXPLAIN: most plausible and cheapest first" and line 139 reads "EXPLORE: highest impact first, then cheapest". The generator and judge outputs (lines 56, 60–71) contain no such score. In a simulation, the same 30 kept items are ranked twice. The two verified subsets of 15 only partly overlap, so the CONFIRMED sections differ.
- Locator: SKILL.v1.md:138–143
- Fix idea: the judge scores each kept item on a fixed 1–3 scale for plausibility or impact and for cost. Phase 2 then sorts by a stated formula, with round and position as the tie-break.

#### C04.4 Verifier's rival set chosen ad hoc, flipping confirmed and consistent
- Goal: G4, G5
- Mechanism: in EXPLAIN, "confirmed" means the evidence rules out the rivals "with the same prediction". "Consistent, not discriminated" means the evidence fits the rivals too. The function `rivals(c)` is never defined: nothing says who decides that two predictions "overlap", or by what test. The same evidence then gets "confirmed" in a run that passes no rivals and "consistent" in a run that passes them. These rivals are distinct causes, not duplicates.
- Prediction: line 78 describes rivals only as "the other kept items whose predictions overlap", and line 141 calls `rivals(c)` with no definition. Simulation: "supplier changed in March" and "EUR/USD moved in March" both predict a March jump. A verifier given only the first item confirms it from the invoices. A verifier given both returns "consistent, not discriminated".
- Locator: SKILL.v1.md:78, 84–85, 141
- Fix idea: the judge records, at keep time, the IDs of rivals that share the same observable and time window. The verifier receives exactly that list.

#### C04.5 Judge has two easy examples and no default when unsure
- Goal: G4 (also G1, G2)
- Mechanism: the skill claims that fixed codes make verdicts reproducible. Yet it gives only two clear-cut examples (one NOTEST, one keep) and none for the borderline cases where judges actually disagree: a vague but plausible mechanism (NOMECH or keep?), OPPOSITE, OFFTOPIC, or ALREADY-REJECTED "unless it fixes that item's reason". It also states no default for doubt. Borderline items flip between kept and rejected from run to run. Because rejected items enter the exclusion list, one flip changes every later round.
- Prediction: line 71 reads "Fixed criteria and codes are what make the verdict the same from one run to the next", and lines 73–76 hold the only two examples. In a simulation, the same batch is judged twice by fresh judges. Items with a weak mechanism get different codes.
- Locator: SKILL.v1.md:60–76
- Fix idea: add a calibration set of one accepted and one rejected borderline example per code. Add a doubt default: keep, tagged "borderline", and let the verifier decide.

#### C04.6 COMPLETE: boundary between "fix" and "choice" undefined
- Goal: G4 (also G1)
- Mechanism: gaps whose fix is "a choice between valid options" go to DECISIONS FOR YOU. They are not integrated, and later rounds do not build on them. Almost every fix can be carried out in several valid ways, and the skill gives no test for when one option is clearly enough the fix. One run integrates a gap and builds on it. Another run parks it as a decision and excludes it. From that round on, the idea's versions, and therefore the gaps found later, diverge.
- Prediction: line 195 reads "If a gap's fix is a choice between valid options, the judge files it under DECISIONS FOR YOU". No dominance criterion or example follows. Simulation: the gap "no fallback if the vendor fails" is integrated as "add a second vendor" in run A, and filed as "second vendor / SLA penalties / in-house" in run B.
- Locator: SKILL.v1.md:194–197
- Fix idea: integrate when one option dominates under the stated goal and limits, or when the gap can be stated as a need without picking a solution. File a decision only when two or more options stay undominated. Give one example of each.

#### C04.7 Regulated-topic flag: who sets it, scope and boundary unspecified
- Goal: G4, G5
- Mechanism: the verifier receives "whether health or regulated-topic rules apply", but the skill does not say who sets that flag, when, or whether it covers the whole run or each item. It also gives no test for borderline subjects (customs duties in a price, personal data in a code audit, labour law in a staffing plan). When the flag is on, "only official sources" count. Applied to a whole run, that rule pushes code-observed or data-observed items to TO SETTLE. With the flag off, the same items are CONFIRMED with a file:line.
- Prediction: line 78 reads "and whether health or regulated-topic rules apply", and lines 93–98 list domains with no scope rule. Simulation: in an EXPLORE security audit of code that stores personal data, run A flags it (CNIL) and confirms nothing without an official text. Run B confirms the SQL injection at file:line.
- Locator: SKILL.v1.md:78, 93–98; framing (SKILL.v1.md:29–40) has no step for it
- Fix idea: the judge sets the flag per item, with a test: "does this item's truth depend on what a legal or medical text says?" The flag is logged, and only those claims need official sources.

#### C04.8 Mode classification fuzzy; tie-break unordered when two signals coexist
- Goal: G4
- Mechanism: the mode turns OPPOSITE on or off, sets the meaning of "confirmed", decides whether phase 3 runs, and picks the report template. Yet the mode criteria are fuzzy, and the tie-break is three parallel mappings with no precedence between them. A request that is both an observed symptom and code to audit gets two valid answers. The same input then yields structurally different runs and reports.
- Prediction: line 27 reads "a user-owned plan or idea → COMPLETE…; code or a system to audit → EXPLORE; an observed symptom → EXPLAIN", with no order between the clauses. Simulation: "list every reason our checkout tests are flaky" is read as EXPLAIN in run A (symptom: OPPOSITE active, CONFIRMED template, phase 3) and as EXPLORE in run B (code audit: items coexist, KEPT template, no deepening).
- Locator: SKILL.v1.md:21–27
- Fix idea: state the tie-break as an ordered precedence with yes/no questions, and record the mode not taken in COVERAGE.

#### C04.9 "Verified" used in VERDICT and report but not a verifier status
- Goal: G4, G5, G6
- Mechanism: the verifier returns confirmed, consistent, refuted, untestable, not verified or assessed. The report, however, gates VERDICT and EXPLORE placement on "verified", a word that is not among those statuses. It is left to each writer to decide whether "assessed against <criterion>", or "consistent" in EXPLORE, counts as verified. So one run says "Nothing confirmed" while another names the same items as the verdict, and ACTION changes with it.
- Prediction: lines 82–89 list the statuses with no "verified". Line 225 reads "naming only confirmed (EXPLAIN) or verified (EXPLORE) items", and line 247 reads "status (verified / assessed / not verified)". Simulation: in an EXPLORE run on product options where every item is "assessed", writer A outputs "Nothing confirmed. Strongest lead…" and writer B lists the options in VERDICT.
- Locator: SKILL.v1.md:82–89 vs 225, 247–248, 260
- Fix idea: use one status vocabulary, plus a status → section and VERDICT eligibility table for each mode.

#### C04.10 "Narrow space → lower max_rounds" gives no test and no value
- Goal: G4 (also G1, G3)
- Mechanism: on explicit invocation, the orchestrator decides whether the space is "narrow" and then sets any lower max_rounds it likes. The round budget is what decides coverage and the stop reason (saturation or budget). Two runs on the same small object therefore get 3 rounds in one case and 10 in the other.
- Prediction: line 15 reads "If the space is narrow, lower `max_rounds` and say so in the framing." No threshold for "narrow" and no target value appear anywhere. Simulation: an explicit run on a 40-line function gets max_rounds=3 in run A (stop "budget", angles not covered) and 10 in run B (stop "saturation").
- Locator: SKILL.v1.md:15, 39
- Fix idea: define narrow, for example as 4 or fewer starting angles, and set max_rounds = number of angles + 2. That is the minimum that still allows saturation.

### Round 04 — verdicts

#### Kept

##### K04.1 Judge, verifier and writer prompts are improvised by each orchestrator from prose [A4]
- From: C04.1
- Goal: G4 (also G5, G6)
- Mechanism: only the generator has a verbatim instruction (:56). The judge (:60-71), verifier (:78-99) and writer (:100) are described in prose, and each orchestrator writes its own prompt from that prose; the only fixed wording shared by all roles is the two suffixes (:50-51). Which rules survive the rewording (the two examples, the merge rule, "OPPOSITE only in EXPLAIN" :69, refute-first, the status list) is a sampling choice, so the same batch gets different verdicts and statuses across runs, even with the same orchestrator model. Distinct from K02.6 (generator and judge identity rules differ): here every non-generator role prompt is unfixed.
- Prediction: text: no verbatim template exists for judge, verifier or writer; :100 gives the writer one sentence. This run's orchestrator had to write its own prompts/*.md and add rules absent from SKILL (within-batch DUP, see K02.1/K02.6). Simulation: two orchestrators build judge prompts for the same EXPLORE batch; the one that omits :69 rejects coexisting items as `OPPOSITE`, the other keeps them.
- Locator: absent; belongs at SKILL.v1.md:60, :78, :100 (or a references/ file loaded by the skill)
- Fix idea: ship one verbatim prompt template per role with placeholders, and forbid paraphrasing them.

##### K04.2 Subagent type and model per role unpinned and unrecorded [A4]
- From: C04.2
- Goal: G4, G7
- Mechanism: :48 says "spawn a fresh generator … separate subagents" but names no subagent type and no model. In Claude Code the orchestrator picks both per call: it may give the judge or verifier a lighter model or a built-in exploration type in one run (fewer tools, possibly a lighter model, no file writing) and the general-purpose agent with the main model in another. Judge strictness, items kept, and what the verifier can execute (tests and checks on copies, :78-80) change between runs. COVERAGE (:237-241) has no field for the choice, so the variance cannot be traced. Distinct from K03.5 (permission prompts and per-role caps).
- Prediction: text: no line names a subagent type or model; COVERAGE has no such field. Simulation: a verifier spawned with a type that cannot write files or with a lighter model cannot build the sandbox copy :80 requires, or checks more shallowly; items that a general-purpose verifier confirms end "untestable" or "not verified (tool failure)".
- Locator: SKILL.v1.md:48 (choice left open); :237-241 (not recorded)
- Fix idea: pin the agent type and model for each role (default: general-purpose, inheriting the main model) and print them in COVERAGE.

##### K04.3 Phase 2 order under the 15-check cap rests on unscored, unformalised judgments [A4]
- From: C04.3
- Goal: G4, G5
- Mechanism: :138-139 orders verification by "most plausible and cheapest first" (EXPLAIN) or "highest impact first, then cheapest" (EXPLORE), but no role outputs plausibility, impact or cost (:56, :60-71), and there is no scale, no rule combining the two criteria and no tie-break. With more than 15 kept items (round 1 of this run kept 10), the orchestrator's unrecorded ranking decides which items can reach CONFIRMED and which go to TO SETTLE "not verified (budget)" (:143). Distinct from K03.7 (cap spent at depth 0 vs deeper levels): here the issue is which depth-0 items get the checks.
- Prediction: text: :138-139 vs no score in generator or judge outputs. Simulation: the same 30 kept items ranked twice by fresh orchestrators give two verified subsets of 15 that only partly overlap, so the CONFIRMED/KEPT sections differ.
- Locator: SKILL.v1.md:138-143
- Fix idea: the judge scores each kept item on a fixed 1–3 scale for plausibility (EXPLAIN) or impact (EXPLORE) and for check cost; Phase 2 sorts by a stated formula with round and position as the tie-break, and the ranking is logged.

##### K04.4 Verifier's rival set chosen ad hoc: the same evidence flips "confirmed" and "consistent" [A5]
- From: C04.4
- Goal: G4, G5
- Mechanism: in EXPLAIN, "confirmed" without direct evidence requires ruling out "the rivals with the same prediction", and "consistent, not discriminated" means the evidence also fits the rivals (:84-85). But `rivals(c)` (:141) is never defined: nothing says who decides that two predictions "overlap" (:78), or by what test. With indirect evidence (timing, correlation), a run that passes no rivals confirms the item, a run that passes them returns "consistent". These rivals are distinct causes, not duplicates (distinct from K02.1, where twins are passed as rivals).
- Prediction: text: :78 and :141 give no definition or owner for the rival set. Simulation: "supplier changed in March" and "EUR/USD moved in March" both predict a March price jump; with evidence limited to the jump's timing, a verifier given only the first item confirms it, a verifier given both returns "consistent, not discriminated".
- Locator: SKILL.v1.md:78, :84-85, :141
- Fix idea: the judge records, at keep time, the IDs of kept items that share the same observable and time window; the verifier receives exactly that list, logged with the item.

##### K04.5 Judge has no borderline calibration and no default under doubt [A4]
- From: C04.5
- Goal: G4 (also G1, G2)
- Mechanism: :71 claims "fixed criteria and codes are what make the verdict the same from one run to the next", yet the only examples (:73-76) are two clear-cut cases (one NOTEST, one keep). Nothing calibrates the boundaries where judges actually split (vague but plausible mechanism: NOMECH or keep; OFFTOPIC; OPPOSITE; ALREADY-REJECTED "unless it fixes that item's reason"), and no default is given when the judge is unsure. Borderline items flip between kept and rejected across runs, and since rejected items join the exclusion list (:204, K02.3), one flip changes every later round. Distinct from K04.1: a verbatim template would carry the same missing calibration.
- Prediction: text: :73-76 hold the only examples; no doubt default anywhere in :60-76. Test: judge the same batch several times with fresh judges; disagreement concentrates on weak-mechanism items (NOMECH vs keep, OFFTOPIC) and drops measurably when a borderline example per code and a doubt default are added.
- Locator: SKILL.v1.md:60-76
- Fix idea: add one accepted and one rejected borderline example per code; set a doubt default (keep, tagged "borderline", left to the verifier) and log the tag.

##### K04.6 COMPLETE: no test separating an integrable fix from a "choice" for DECISIONS [A4]
- From: C04.6
- Goal: G4 (also G1)
- Mechanism: a gap whose fix is "a choice between valid options" goes to DECISIONS FOR YOU, is not integrated, and later rounds do not build on it (:195). Almost every fix can be realised in several valid ways, and no dominance test or example says when one option is clearly the fix. One run integrates a gap and builds on it; another parks it as a decision and excludes it. From that round on, the idea's versions, and the gaps later rounds find, diverge.
- Prediction: text: :195 gives no criterion or example. Simulation: the gap "no fallback if the vendor fails" is integrated as "add a second vendor" in run A and filed as "second vendor / SLA penalties / in-house" in run B; their later versions and WHAT WAS ADDED sections differ.
- Locator: SKILL.v1.md:194-197
- Fix idea: integrate when one option dominates under the stated goal and limits, or when the gap can be stated as a need without picking a solution; file a decision only when two or more options stay undominated. Give one example of each.

##### K04.7 Regulated-topic flag: owner, timing and scope (run vs item) unspecified [A5]
- From: C04.7
- Goal: G4, G5
- Mechanism: the verifier receives "whether health or regulated-topic rules apply" (:78), but no step sets that flag (the framing list :31-40 has none), and nothing says whether it covers the whole run or one item, or how to treat borderline subjects (customs duties in a price, personal data in a code audit, labour law in a staffing plan). With the flag on, "only official sources" count (:93-98), which sends code- or data-observed items to TO SETTLE; with it off, the same items are CONFIRMED with a file:line.
- Prediction: text: :78 and :93-98 list domains with no owner or scope rule; framing has no step for it. Simulation: EXPLORE security audit of code that stores personal data; run A flags the run (CNIL) and confirms nothing lacking an official text, run B confirms the SQL injection at file:line.
- Locator: SKILL.v1.md:31-40 (no framing step), :78, :93-98
- Fix idea: set the flag per item (judge or verifier) with the test "does this item's truth depend on what a legal or medical text says?"; log it; only those claims need official sources.

##### K04.8 Mode tie-break has no precedence order: one request, two valid modes [A8]
- From: C04.8
- Goal: G4
- Mechanism: the mode switches OPPOSITE on or off (:69), the meaning of "confirmed" (:84), whether Phase 3 runs (:145) and the report template (:247, :253). Yet the tie-break (:27) is three parallel mappings with no stated precedence, and a request that is both an observed symptom and code to audit satisfies two clauses. The same input yields structurally different runs and reports. COVERAGE does not record the alternative reading.
- Prediction: text: :27 gives no order between clauses. Simulation: "list every reason our checkout tests are flaky" is read as EXPLAIN in run A (OPPOSITE active, CONFIRMED template, Phase 3 deepening) and EXPLORE in run B (items coexist, KEPT template, no deepening).
- Locator: SKILL.v1.md:21-27
- Fix idea: state the tie-break as an ordered list of yes/no questions (first yes wins) and record the mode not taken in COVERAGE.

##### K04.9 "Verified" gates VERDICT and EXPLORE placement but is not a verifier status [A6]
- From: C04.9
- Goal: G4, G5, G6
- Mechanism: the verifier's statuses are confirmed, consistent not discriminated, refuted, untestable, not verified (tool failure / budget), assessed against a criterion (:82-89). The report gates VERDICT on "confirmed (EXPLAIN) or verified (EXPLORE)" (:225, :248) and labels EXPLORE KEPT items "verified / assessed / not verified" (:247); COMPLETE uses "verified / unverified" (:260). No table maps the six statuses to these labels, so each writer decides whether "assessed" or "consistent" counts as verified: one run writes "Nothing confirmed", another names the same items in VERDICT, and ACTION changes with it.
- Prediction: text: "verified" is absent from :82-89 but gates :225 and :248. Simulation: EXPLORE run on product options where every item is "assessed against <criterion>": writer A outputs "Nothing confirmed. Strongest lead…", writer B lists the options in VERDICT.
- Locator: SKILL.v1.md:82-89 vs :225, :247-248, :260
- Fix idea: one status vocabulary, plus a status → section and VERDICT-eligibility table per mode.

##### K04.10 "Narrow space → lower max_rounds" has no threshold and no value [A4]
- From: C04.10
- Goal: G4 (also G1, G3)
- Mechanism: on explicit invocation the orchestrator alone decides that the space is "narrow" and sets any lower `max_rounds` (:15). The round budget decides coverage and the stop reason (saturation vs budget), so two runs on the same small object get different budgets and different stops. Related to K01.4 (default 10 too small for the angle count) but a distinct mechanism: unbounded discretion, not an undersized default; the fix should reuse K01.4's angle-based formula.
- Prediction: text: :15 and :39 give no threshold for "narrow" and no target value. Simulation: explicit run on a 40-line function gets max_rounds = 3 in run A (stop "budget", angles never tried) and 10 in run B (stop "saturation").
- Locator: SKILL.v1.md:15, :39
- Fix idea: define narrow (e.g. 4 or fewer starting angles) and derive max_rounds from the angle count with the same formula as K01.4's fix, never below what saturation needs.

#### Merges into earlier items
- (none)

#### Rejected
- (none)

#### New angles
- (none)

> **Observation de l'orchestrateur après le tour 04** (donnée, pour la vérification) : les 4 générateurs ont tous rendu exactement 10 items (le plafond), et les 4 juges ont gardé 40 candidats sur 40 (0 rejet, 0 fusion). Le « jusqu'à 10, zéro accepté » se comporte comme un quota, et le juge n'a jamais rejeté.

### Tour 05 — angle A5 — partie : objet entier

Résultat : 10 candidats, 10 gardés, 0 rejeté, 0 fusion. Non vide.

### Round 05 — angle A5 — Verification and evidence — candidates

#### C05.1 Absence claims unconfirmable: no locator form for a verified absence
- Goal: G5 (also G1, G6)
- Mechanism: many EXPLORE flaws and most "what was forgotten" items are absences ("no timeout on X", "no rollback step", "no rule for Y"). Line 84 confirms only what is "observed or reproduced in the object". The locator forms on line 91 all point at something present (file:line, query and row, URL with a quote), and the same line says "Absence of evidence ... settles nothing". Over a bounded object (one file, one plan), a full read or a search with zero hits does prove the absence, but the skill gives that result no status and no locator. There are two outcomes. Either absence items end as "untestable" or "not verified" and go to TO SETTLE, so a run whose findings are real gaps delivers "Nothing confirmed". Or the verifier cites a nearby line as a proxy locator, which passes the re-check (the quote is there) while proving nothing. The rules are also lopsided: line 86 lets an exhaustive search refute "X is present", but the same search can never confirm "X is absent".
- Prediction: in the text, line 91 says "Absence of evidence, or evidence that fits everything, settles nothing.", while line 86 accepts "X is absent" as a refutation. In a simulated EXPLORE audit of a code base, take the item "endpoint /export has no rate limit". The verifier greps the whole module, finds no limiter and has no allowed status for that result. It returns "untestable", or it quotes the route definition line as "evidence" and marks the item confirmed.
- Locator: SKILL.v1.md:84, 86, 91. The missing status and locator form belong in the status list at SKILL.v1.md:82–91.
- Fix idea: add a "confirmed absent" status for bounded objects. Its locator is the search that was run (pattern, scope, 0 hits) or "<part> read in full", and it is valid only if that part was read in full.

#### C05.2 Cited element's presence accepted as proof of the claimed effect
- Goal: G5
- Mechanism: the verifier "checks the prediction against the evidence" (line 78). In EXPLORE and COMPLETE, though, "confirmed" only needs "the item is observed or reproduced in the object" (line 84). For a flaw, the "specific element" the generator cited (line 56) is a real line, so re-reading it counts as "observed", and the claimed mechanism (this element makes the run miss the goal) is never tested. The pre-delivery re-check (line 278) then only tests that "the quote or value" is there, which is a string match. A real quote that does not support the claim still passes both stages: one read out of context, one that is misread, or a two-word fragment that matches anywhere. The orchestrator runs the re-check, and it has already seen the verifier's reasoning, so no fresh reader ever asks whether the quote shows the prediction. The most common LLM evidence error, a real source with a wrong inference, cannot be caught anywhere in the pipeline.
- Prediction: in the text, line 84 says "the item is observed or reproduced in the object" and line 278 says "if the quote or value is not there, downgrade". In a simulated run, the item is "max_rounds too small for the number of angles". The verifier quotes line 39, "`max_rounds` = 10 per loop", and marks it confirmed. The re-check finds the quote and keeps it confirmed. Nobody checked that 10 rounds cannot cover 8 angles across several parts.
- Locator: SKILL.v1.md:78, 84, 278
- Fix idea: each piece of evidence carries a one-line "Q shows X because …". The re-check is done by a fresh subagent that gets only the claim, the prediction and the quote in its context, and answers "supports" or "does not support".

#### C05.3 Judge never sees the object; fabricated generator locators reach the report
- Goal: G5
- Mechanism: the generator must name "the specific element of the object it concerns" (line 56). The judge receives the question, the kept list, the rejected list, the decisions and the batch, but not the object (line 60), so nobody checks that a cited line, quote, column or figure exists before the item enters kept. Items beyond the 15-check cap are never verified, and the pre-delivery re-check covers only "CONFIRMED or verified" items (line 278). In EXPLORE every kept item goes into KEPT "with its status" (line 247), so unverified items reach the report still carrying the generator's locator and quote, which look like evidence. When a misquoted item does fall inside the cap, the bad citation anchors the verifier.
- Prediction: in a simulated run, a generator writes "SKILL.v1.md:142 caps verification at 10". The judge cannot see line 142 and keeps the item. It ranks 20th and gets "not verified (budget)". In the report, its KEPT line shows "SKILL.v1.md:142" with a quote that is not in the file, and the reconcile step never opens it.
- Locator: SKILL.v1.md:56, 60, 247, 278
- Fix idea: before judging, run a mechanical check (open or grep each cited locator) on every candidate, outside the 15-check cap. Flag or strip locators that do not match, and report unverified items without generator quotes.

#### C05.4 Refutation evidence exempt from pre-delivery re-check; false refutations permanent
- Goal: G5 (also G1)
- Mechanism: a refutation is the only verifier result that removes an item for good. In COMPLETE a refuted item goes to REJECTED and onto the exclusion list (line 198), and in every mode the report says "nobody will need to revisit them" (line 251). Yet the pre-delivery re-check covers only "CONFIRMED or verified" items (line 278). The "data checked" behind a refutation (lines 86, 232) is never re-opened, and the RULED OUT template asks for it in "1 line" with no locator. A verifier that misreads a table, or invents "March invoices: no supplier change", kills a true cause for good, and the report presents that as a settled result.
- Prediction: in the text, line 278 reads "each CONFIRMED or verified item has a locator. Re-open every locator" and says nothing about RULED OUT, and line 232 reads "Item → why it is refuted, and the data checked (1 line)". In a simulated run, the verifier refutes the true cause and cites invoices.csv row 40, which shows the opposite. The delivered report lists it under RULED OUT. A later "continue" run reloads it as rejected, and the generator is forbidden to propose it.
- Locator: SKILL.v1.md:86, 198, 232, 251, 278
- Fix idea: extend the re-check to every refuted item, and require the locator and verbatim quote of the refuting observation. An item that fails the re-check moves to TO SETTLE.

#### C05.5 Refuted needs no proof the checked data could show X
- Goal: G5 (also G1, G4)
- Mechanism: line 86 tells "refuted" apart from "searched and found nothing" only by "the data that would show X was checked". Nothing makes the verifier show that the data could have shown X: the right period, scope and granularity, a code path that actually runs, a test environment that matches. Logs kept for 30 days, searched for an event in March. A sample that leaves out the affected segment. A test that never reaches the buggy branch. In each case X is "absent", so the item is "refuted". The verifier is never asked for a positive control (a known case where the same check does detect X). Combined with C05.4, these false negatives are final.
- Prediction: in the text, line 86 puts no condition on the scope or sensitivity of the check. In a simulated EXPLAIN run on "why did conversion drop in March", the item is "tracking tag removed in a deploy". The verifier inspects the live site, where the tag is present because it was re-added in April, and marks the item refuted.
- Locator: SKILL.v1.md:86
- Fix idea: "refuted" requires stating why the checked data covers X's predicted time and scope, plus a positive control when one is cheap. Otherwise the status is "not found in <data>" and the item goes to TO SETTLE.

#### C05.6 Checked USER item contradicts reconcile rule; forced back to RULED OUT
- Goal: G5
- Mechanism: items the user ruled out start in rejected with code `USER` (lines 38, 111). When evidence is reachable they "go through the verifier like any other item" (lines 38, 140), precisely so that "a cause the user wrongly ruled out" can come back. But phase 2 only sets c.status: the item never leaves rejected. The reconcile rule then says "no rejected item appears outside REJECTED or RULED OUT, except unchecked `USER` items in TO SETTLE" (line 279). So a checked USER item that comes back confirmed or consistent must go back under RULED OUT, or it is a "mismatch" that the skill has no rule to fix. The final check reinstates the user's mistake. USER items also never went through the generator, so they reach the verifier, which "checks the prediction" (line 78), with no mechanism and no prediction. The verifier has to invent the prediction it then tests.
- Prediction: in the text, line 38 says "Otherwise a cause the user wrongly ruled out stays excluded forever", which conflicts with line 279. In a simulated run, the user says "it's not the exchange rate", and the invoices show a 25% EUR/USD move. The verifier marks the item confirmed. At reconcile it is a rejected item outside RULED OUT, so it is moved back or flagged, and the delivered report either lists the real cause as RULED OUT or contradicts itself.
- Locator: SKILL.v1.md:38, 111, 140, 279
- Fix idea: route checked USER items by their status (confirmed → CONFIRMED, noted "user had ruled this out"), widen the reconcile exception to every USER item, and write a prediction for each USER item at framing.

#### C05.7 Fixed cap of 15 vs unbounded kept list; verified share undisclosed
- Goal: G5 (also G4, G6)
- Mechanism: a run keeps up to 10 items per round over up to 10 rounds at depth 0, but gets a flat 15 checks for the whole run (lines 39, 140). The verified share is therefore 15 divided by the number of kept items, and it swings with run length: 60% on a 25-item run, 15% on a 100-item run. In EXPLORE every kept item goes into KEPT with its status (line 247), so most of the report body is "not verified". The COVERAGE template (lines 237–241) has no "verified k of n kept" field, so the reader cannot tell how much of the report was checked. Two runs on the same object can deliver reports with very different proof levels under the same headings.
- Prediction: in this run, exclusions.md already holds 41 kept items after 4 rounds, with untried angles still open. At most 15 can be checked, so at least 26 items (63% or more) would sit in KEPT unverified, and COVERAGE as templated would not show the ratio.
- Locator: SKILL.v1.md:39, 140–143, 237–241, 247
- Fix idea: add "verified k / n kept" to COVERAGE and VERDICT. In EXPLORE, put unverified items in TO SETTLE (or a separate "leads" section) instead of KEPT. Alternatively, make the cap scale with the kept list and set a minimum verified share.

#### C05.8 Report fields no role produces: weights, explained share, missing data
- Goal: G5
- Mechanism: the verifier returns only "c.status, c.evidence" (line 141). The report requires values that no role produces:
  - "weight or impact if measurable" (line 228);
  - "explained X of Y" (lines 240–241);
  - an "unexplained remainder" line when more than 20% is unexplained (line 249);
  - "missing data needed to conclude" for every TO SETTLE lead (line 235);
  - in EXPLORE, each item's "relevance and how to test it" (line 247).

  Phase 3 even ranks causes "by weight" (line 146). The writer "adds nothing" (line 100), so it either leaves these out, or it or the orchestrator estimates them. Those estimates bypass the verifier, carry no locator and are never re-checked: line 278 re-checks locators only. Shares of overlapping causes are summed with no check, so the report can say a cause set explains more than the whole effect, or count one share twice.
- Prediction: in a simulated EXPLAIN price run with a 30-point rise, three confirmed causes get shares from the writer: labour +12, supplier +15, exchange rate +10. COVERAGE reads "explained 37 of 30", and no step catches it. Alternatively, every TO SETTLE line shows a "missing data" phrase that no agent was asked to work out.
- Locator: SKILL.v1.md:100, 141, 146, 228, 235, 240–241, 247, 249
- Fix idea: extend the verifier's output to status, evidence with locator, weight with its computation, and missing data. At reconcile, check that the shares do not add up to more than the effect, and flag overlaps.

#### C05.9 Outside regulated topics any single web page is direct evidence
- Goal: G5 (also G4)
- Mechanism: source-quality rules exist only for health and regulated topics (lines 93–98). For every other topic, line 91 asks only for a locator. One SEO blog post, a vendor's marketing page, an old forum post or an AI-generated page with a matching verbatim quote then counts as "direct evidence" and confirms the item in EXPLAIN. Nothing requires a second source or a publication date, or a check that the source is about the observed instance and not the general case. The model's own knowledge is excluded as evidence only in the regulated-topic section (line 98). Different runs find different pages, so the same item gets different statuses.
- Prediction: in the text, line 98, "Forums, blogs, general articles and the model's own knowledge never count as evidence", sits under "Health and regulated topics", and lines 78–91 have nothing equivalent. In a simulated run on "why are freight costs 30% higher", the verifier finds a 2021 blog post saying "container rates tripled" and marks the cause confirmed with URL and quote, although the post says nothing about this shipment.
- Locator: SKILL.v1.md:91, 93–98
- Fix idea: add general source tiers (the object or primary data, then official sources, then reputable secondary sources, then everything else). A source that is not primary, is undated or is about the general case caps the item at "consistent, not discriminated".

#### C05.10 Executed-check evidence never saved; test results cannot be re-opened
- Goal: G5 (also G7)
- Mechanism: the verifier is told to "run a test" and to run "scripts on copies" (lines 78, 80), but the locator forms on line 91 are file:line, query and row, or URL with a quote; none covers a command and its output. Section 7 logs only rounds (angle, object part, candidates, verdicts; lines 126, 286), with no entry for verification: no command, no raw output, no status. So a result like "confirmed: test_x fails with KeyError" leaves nothing for the pre-delivery re-check to "re-open" (line 278). Either the claim passes unchecked, so invented outputs cannot be caught, or the check must be re-run, which costs time and can give a different result if the test is flaky. Statuses are also lost on resume, because the log holds no verification record.
- Prediction: in the text, line 286 lists what the log holds and verification is not in it, and line 91's locator list has no "command + output" form. In a simulated run, the verifier reports "ran pytest -k price → 3 failures". The sandbox copy is gone, the reconcile step has nothing to open, and the item stays confirmed on the verifier's word.
- Locator: SKILL.v1.md:78, 80, 91, 126, 278, 286
- Fix idea: the verifier saves each check's command and raw output to `<run>/evidence/<item>.txt` and cites that file and line as the locator. log.md gets one verification entry per item.

### Round 05 — verdicts

#### Kept

##### K05.1 No status or locator form for a verified absence: the most common EXPLORE item cannot be confirmed consistently [A5]
- From: C05.1
- Goal: G5, G4 (also G6)
- Mechanism: many EXPLORE flaws and most COMPLETE gaps are absences ("no timeout on X", "no rollback step"; most items kept in this run are of this kind). EXPLORE "confirmed" means "observed or reproduced in the object" (:84). Every locator form points at something present: file:line, query and row, URL with a quote (:91). The same line says "absence of evidence … settles nothing". Over a bounded object, a full read or a scoped search with 0 hits does establish the absence, but the skill gives that result no status and no locator form. Run A sends the item to TO SETTLE as "untestable" or "not verified", and with enough of them the report says "Nothing confirmed". Run B cites a nearby line as a stand-in locator, which passes the :278 re-check because the quote is there, though it proves nothing. The rules are also lopsided: a full check can refute "X is present" (:86), but the same check can never confirm "X is absent".
- Prediction: text: :91 "Absence of evidence … settles nothing" next to :86 accepting "X is absent" as a refutation. Simulation: EXPLORE audit with the item "endpoint /export has no rate limit". The verifier greps the module, finds no limiter and has no allowed status for that result. Across replays it returns "untestable" in some runs and "confirmed" with the route-definition line as its "evidence" in others.
- Locator: SKILL.v1.md:84, :86, :91 (the missing status belongs in :82-91)
- Fix idea: add a "confirmed absent" status, valid only for a bounded part read in full. Its locator is the search that was run (pattern, scope, 0 hits) or "<part> read in full".

##### K05.2 Confirmation and re-check test that the cited element exists, not that it supports the claim [A5]
- From: C05.2
- Goal: G5
- Mechanism: in EXPLORE and COMPLETE, "confirmed" needs only "the item is observed or reproduced in the object" (:84). For a flaw, the element the generator cited (:56) is a real line, so re-reading it counts as "observed", and the claimed effect (this element makes the run miss the goal) is never tested. The pre-delivery re-check (:278) only tests that "the quote or value is there", which is a string match. The orchestrator runs that re-check after already reading the verifier's reasoning, so no independent reader ever asks whether the quote supports the prediction. A real source with a wrong inference passes both stages: a quote read out of context, a misread one, or a fragment that matches anywhere. This generalises a sub-point of K02.7 (the re-check after a merge) to every item; the mechanism here is the confirmation criterion and the re-check itself, not merging.
- Prediction: text: :84 "observed or reproduced in the object"; :278 "if the quote or value is not there, downgrade". Simulation: for the item "max_rounds too small for the angle count", the verifier quotes :39 "`max_rounds` = 10 per loop" and marks it confirmed. The re-check finds the quote and keeps it, and nothing ever tested whether 10 rounds can cover the angles. Replaying the re-check with real quotes that do not support their claims: every one passes.
- Locator: SKILL.v1.md:56, :78, :84, :278
- Fix idea: each piece of evidence carries "Q shows X because …". The re-check is done by a fresh subagent that receives only the claim, the prediction and the quote, and answers "supports" or "does not support".

##### K05.3 Judge never sees the object: generator locators go unchecked and unverified items show them as evidence [A5]
- From: C05.3
- Goal: G5 (also G6)
- Mechanism: the generator must name the element of the object each item concerns (:56). The judge gets the question, the lists and the batch, but not the object (:60), so nobody checks that a cited line, quote, column or figure exists before the item is kept. Items past the 15-check cap are never verified. In EXPLORE every kept item goes into KEPT "with its status" (:247), and the re-check covers only CONFIRMED or verified items (:278). So unverified items reach the report with the generator's locator and quote, which look like evidence. When such an item does fall inside the cap, the false citation anchors the verifier. This run's own judge prompt had to add the object to the judge's inputs.
- Prediction: simulation: a generator writes "SKILL.v1.md:142 caps verification at 10". The judge cannot open :142 and keeps the item. It ranks 20th and gets "not verified (budget)". Its KEPT line in the report shows ":142" with a quote that is not in the file, and reconcile never opens it.
- Locator: SKILL.v1.md:56, :60, :247, :278
- Fix idea: before judging, run a mechanical check on every candidate's locator (open or grep), outside the 15-check cap. Flag or strip locators that do not match, and report unverified items without generator quotes.

##### K05.4 Refutations are never re-checked before delivery, yet they are final [A5]
- From: C05.4
- Goal: G5, G1
- Mechanism: a refutation is the only verifier result that removes an item for good. RULED OUT is presented as "nobody will need to revisit" (:251). In COMPLETE a refuted gap goes to REJECTED and onto the exclusion list (:198), and on resume refuted items reload as rejected (:211). Yet the pre-delivery re-check covers only "CONFIRMED or verified" items (:278). The RULED OUT template asks for "the data checked (1 line)" and no locator or quote (:232). A verifier that misreads a table, or invents "March invoices: no supplier change", removes a true cause for good, and the report presents that as a settled result. Distinct from K02.3, which is about judge rejections and missing reasons: here the refuting evidence itself is never audited.
- Prediction: text: :278 is limited to CONFIRMED or verified items; :232 has no locator. Simulation: the verifier refutes the true cause, citing invoices.csv row 40, which shows the opposite. The report lists it under RULED OUT, and a later "continue" reloads it as rejected, so no generator may propose it again.
- Locator: SKILL.v1.md:86, :198, :211, :232, :251, :278
- Fix idea: re-check every refuted item too, and require the locator and verbatim quote of the refuting observation. An item that fails the re-check moves to TO SETTLE.

##### K05.5 "Refuted" requires no proof that the checked data could have shown X [A5]
- From: C05.5
- Goal: G5, G1 (also G4)
- Mechanism: :86 separates "refuted" from "searched and found nothing" only by the phrase "the data that would show X was checked". The verifier is never asked to show that the data covers X's predicted time window, scope and granularity, or that the check would detect X when X is there (a positive control). Logs kept 30 days searched for a March event, a sample that leaves out the affected segment, a test that never reaches the buggy branch, today's state checked for a past change: X is "absent" each time, so the item is "refuted". A real quote backs each of these, so K05.4's re-check would not catch them.
- Prediction: text: :86 puts no condition on the coverage or sensitivity of the check. Simulation, EXPLAIN on "why did conversion drop in March": for "tracking tag removed in a deploy", the verifier inspects the live site, where the tag was re-added in April, and marks the item refuted.
- Locator: SKILL.v1.md:86
- Fix idea: "refuted" must state why the checked data covers X's predicted time and scope, plus a positive control when one is cheap. Otherwise the status is "not found in <data>" and the item goes to TO SETTLE.

##### K05.6 A verified USER item is forced back to RULED OUT by the reconcile rule [A5]
- From: C05.6
- Goal: G5
- Mechanism: items the user ruled out start in rejected with code `USER` (:38, :111). They are verified "like any other item" (:38, :140) precisely so that "a cause the user wrongly ruled out" can come back. Phase 2 only sets `c.status`, so the item stays in rejected. Reconcile then says "no rejected item appears outside REJECTED or RULED OUT, except unchecked USER items in TO SETTLE" (:279). A checked USER item that comes back confirmed or consistent therefore must move back to RULED OUT, or stay flagged as a mismatch that no rule resolves. The last step brings back the user's error. Attached detail: USER items never went through a generator, so they reach the verifier, which "checks the prediction" (:78), with no mechanism and no prediction, and the verifier makes up the test it then runs.
- Prediction: text: :38 ("otherwise … stays excluded forever") conflicts with :279. Simulation: the user says "it's not the exchange rate"; the invoices show a 25% EUR/USD move; the verifier marks the item confirmed; at reconcile it is a rejected item outside RULED OUT, so the delivered report either lists the real cause under RULED OUT or contradicts itself.
- Locator: SKILL.v1.md:38, :78, :111, :140, :279
- Fix idea: route checked USER items by their status (confirmed → CONFIRMED, with the note "you had ruled this out"), widen the :279 exception to every checked USER item, and write a prediction for each USER item at framing.

##### K05.7 Flat 15-check cap against an unbounded kept list; the verified share is never disclosed [A5]
- From: C05.7
- Goal: G5, G6, G4
- Mechanism: depth 0 can keep up to 10 items per round over 10 rounds, but the whole run gets a flat 15 checks (:39, :140). The verified share is 15 / n kept and swings with run length: 60% at 25 items, 15% at 100. In EXPLORE every kept item goes into KEPT with its status (:247), so most of the report body can be unverified. COVERAGE has no "verified k of n" field (:237-241), so reports with very different levels of proof look the same under the same headings. Distinct from K03.7 (the cap spent at depth 0 starves sub-causes) and from K04.3 (which items get the checks).
- Prediction: this run: exclusions.md holds 41 kept items after 4 rounds (40 K + U1), with angles still open. At most 15 can be checked, so at least 26 (63% or more) would sit in KEPT unverified, and COVERAGE as templated would not show the ratio.
- Locator: SKILL.v1.md:39, :140-143, :237-241, :247
- Fix idea: add "verified k / n kept" to COVERAGE and VERDICT. In EXPLORE, put unverified items in a separate "leads" section, not KEPT. Alternatively, scale the cap with the kept list and set a minimum verified share.

##### K05.8 Report needs numbers no role produces: weights, explained share, missing data [A6]
- From: C05.8
- Goal: G5, G6
- Mechanism: the verifier returns only `c.status, c.evidence` (:141). The report and Phase 3 need values that no role is asked to produce: "weight or impact if measurable" (:228), "explained X of Y" (:240-241), the >20% "unexplained remainder" test (:249), "missing data needed to conclude" for each TO SETTLE lead (:235), each EXPLORE item's "relevance and how to test it" (:247), and the ranking "by weight" (:146). The writer "adds nothing" (:100), so it either leaves them out or makes them up, or the orchestrator does. Those numbers bypass the verifier, carry no locator, and are never re-checked (:278 checks locators only). Nothing checks that the shares of overlapping causes do not sum past the whole effect. Distinct from K01.8 (stop test ignores the share) and K02.1 (twins counted twice).
- Prediction: simulation, EXPLAIN on a 30-point price rise: the writer assigns labour +12, supplier +15, exchange rate +10, and COVERAGE reads "explained 37 of 30" with no step catching it. Every TO SETTLE line carries a "missing data" phrase that no agent was asked to work out.
- Locator: SKILL.v1.md:100, :141, :146, :228, :235, :240-241, :247, :249, :278
- Fix idea: the verifier's output becomes status, evidence with locator, weight with its computation, and missing data. Reconcile checks that the shares do not exceed the effect and flags overlaps.

##### K05.9 Outside regulated topics, no rule on source quality: any web page with a matching quote confirms [A5]
- From: C05.9
- Goal: G5, G4
- Mechanism: the source-quality rules exist only for health and regulated topics (:93-98). Everywhere else, :91 asks only for a locator. An SEO post, a vendor page, an old forum thread or an AI-generated page with a matching verbatim quote can count as "direct evidence" (:84). Nothing asks for a date, a second source, or a check that the source is about the observed instance and not the general case. "Model's own knowledge never counts" also appears only in the regulated section (:98). Different runs find different pages, so the same item gets different statuses. Distinct from K04.7, which is about who sets the regulated flag and its scope; here no rule exists once the flag is off.
- Prediction: text: :98 sits under "Health and regulated topics"; :78-91 have no equivalent. Simulation, "why are freight costs 30% higher": the verifier finds a 2021 blog post saying "container rates tripled" and confirms the cause with a URL and quote, though the post says nothing about this shipment.
- Locator: SKILL.v1.md:84, :91, :93-98
- Fix idea: general source tiers (the object or primary data, then official, then reputable secondary sources, then the rest). A source that is not primary, has no date, or is about the general case caps the item at "consistent, not discriminated".

##### K05.10 No locator form for executed checks: test outputs are never saved, so they cannot be re-opened [A5]
- From: C05.10
- Goal: G5 (also G4, G7)
- Mechanism: the verifier runs tests and scripts on copies (:78, :80), but the locator forms (:91) cover only file:line, query and row, and URL with a quote, not a command and its output. Nothing saves the command or its raw output, so "confirmed: test_x fails with KeyError" leaves nothing for the :278 re-check to re-open. Either the claim passes on the verifier's word, and an invented output cannot be caught, or the check must be re-run, which costs time and can disagree if the test is flaky. The sandbox copy may be gone by reconcile time. (Losing statuses on interrupt or resume is K03.1, not this item.) This run's orchestrator had to create `evidence/` for that reason.
- Prediction: text: :91 lists no "command + output" form, and :286 lists no verification record. Simulation: the verifier reports "ran pytest -k price → 3 failures". The temp copy is deleted, reconcile has nothing to open, and the item stays confirmed on the verifier's word.
- Locator: SKILL.v1.md:78, :80, :91, :278, :286
- Fix idea: the verifier saves each check's command and raw output to `<run>/evidence/<item>.txt` and cites that file and line as the locator.

#### Merges into earlier items
- (none)

#### Rejected
- (none)

#### New angles
- (none)

### Tour 06 — angle A6 — partie : objet entier

Résultat : 10 candidats, 9 gardés, 1 rejeté (OFFTOPIC), 0 fusion. Non vide.

### Round 06 — angle A6 — Report — candidates

#### C06.1 Reconcile downgrades never propagate to VERDICT, ACTION or explained share
- Goal: G5 (also G4, G6)
- Mechanism: reconcile runs after the writer has produced the report ("Before delivering", :275; writer at :154). Its re-check moves a CONFIRMED item whose quote is missing to TO SETTLE (:278). But the checklist (:277-280) has no step to re-derive what depends on that item: VERDICT names "only confirmed items" (:225, :248), ACTION is "what to do first" (:244), COVERAGE carries "explained X of Y" (:240-241), and there are the >20% remainder rule (:249) and the "Nothing confirmed" fallback (:248) for when CONFIRMED becomes empty. The closing "Fix any mismatch, or flag it in COVERAGE" (:282) even allows delivering a report whose top contradicts its body, with the contradiction noted only at the bottom. No actor is named for reconcile, and the writer "adds nothing" (:100), so the patch is made ad hoc by whoever holds the report.
- Prediction: text: :277-280 list four checks, none on VERDICT, ACTION or the explained share. Simulation, EXPLAIN on a price rise with one confirmed cause, "supplier change", quoted from invoices.csv:40. The re-check does not find the quote, so the item moves to TO SETTLE with a note in COVERAGE. The delivered report still reads VERDICT "The rise comes from the supplier change", ACTION "renegotiate with the new supplier", COVERAGE "explained 18 of 30 … evidence not found on re-check: supplier change".
- Locator: SKILL.v1.md:100, 154, 225, 240-241, 244, 248-249, 275-282
- Fix idea: run the locator re-check on the results before the writer (or re-run the writer after any downgrade), and add the check "VERDICT, ACTION and explained share use only items still confirmed after re-check".

#### C06.2 No length budget, ranking or overflow rule: report grows with kept list
- Goal: G6 (also G4)
- Mechanism: "lean" (:218) is the only size rule, and every section is filled exhaustively:
  - EXPLORE puts every kept item in KEPT with its status, relevance and how to test it (:247).
  - EXPLAIN sends every non-confirmed kept item to TO SETTLE, each with its missing data (:235, :247).
  - Every refuted item stays (:251).
  - COVERAGE must list every failure (:207), the parts not examined, every sub-investigation (:239-240), each re-check downgrade (:278), each unresolved mismatch (:282) and the resume notes (:211).

  There is no cap per section, no order within a section, and no "top N here, the rest in a file" rule. VERDICT is "1 to 2 sentences" naming confirmed items (:225), with no rule for which ones to name when there are 15. The kept list has no upper bound (10 per round × 10 rounds, plus recursion), so report length tracks run length rather than the number of insights, and two writers truncate or order differently. Distinct from K05.7 (hidden verified share), which is about proof level, not size.
- Prediction: this run's exclusions.md holds 51 kept items after 5 rounds (angles A1–A5 of 8). Under :247 its EXPLORE report would have 51+ KEPT entries with 3 fields each (about 150 lines) before RULED OUT and COVERAGE, and nothing in the text tells the writer which items VERDICT should name or in what order to list them.
- Locator: SKILL.v1.md:207, 218, 225, 235, 239-240, 247, 251, 282; a length rule is absent from §6 (should sit at :218)
- Fix idea: set a budget: VERDICT ≤ 3 items, ≤ 10 entries per section ranked by impact × confidence, the rest in `report-full.md` behind a one-line pointer, COVERAGE ≤ 5 lines with the details in the log.

#### C06.3 Placement rules collide with "each kept item in exactly one section"
- Goal: G4 (also G6)
- Mechanism: reconcile requires each kept item to appear in exactly one section (:277). But the spec's own placement rules put some items in two sections, or in different sections depending on which rule is read:
  - Sub-causes are "nested under their parent item, each with its own status" (:247), and Phase 3 deepens only confirmed parents (:146). So a refuted or "not verified (budget)" sub-cause sits inside CONFIRMED, while the status routing on the same line sends refuted items to RULED OUT and the others to TO SETTLE.
  - Rules written for every mode send items to TO SETTLE: "not verified (budget)" (:143), "needs your OK" (:80), "per user, not checked" (:38). The EXPLORE rule sends every kept item to KEPT and limits TO SETTLE to "unjudged items and items whose relevance is in doubt" (:247).
  - COMPLETE lists each added gap twice by design: inside IDEA (FINAL VERSION) "with the additions marked" (:257) and again in WHAT WAS ADDED (:260).

  Each writer resolves these collisions its own way, so the same results give different section contents. A literal reconcile would either flag every nested sub-cause and every COMPLETE addition as a mismatch, or be skipped. Distinct from K04.9, where the word "verified" has no matching status: here two explicit placement rules disagree, and a shared status vocabulary would not settle them.
- Prediction: text: :143 "the rest → TO SETTLE" against :247 "TO SETTLE holds only unjudged items…", and :247's nesting against :277. Simulation, EXPLAIN: confirmed cause A has a refuted sub-cause A.1. Writer 1 prints A.1 indented under A, inside CONFIRMED. Writer 2 lists it in RULED OUT, detached from A. Same results, different counts in CONFIRMED and RULED OUT.
- Locator: SKILL.v1.md:38, 80, 143, 146, 247, 257, 260, 277
- Fix idea: one placement table per mode with an explicit precedence (status decides the section; a sub-cause placed elsewhere keeps a "↳ under A" back-reference), and restate :277 as "exactly one entry, cross-references allowed".

#### C06.4 Translating or trimming the report breaks verbatim quotes and the re-check
- Goal: G5 (also G4)
- Mechanism: the report is written in "the user's language" (:214). Evidence, though, is "a verbatim quote" (:91) in the source's language, and the pre-delivery re-check re-opens the locator and downgrades the item "if the quote or value is not there" (:278). The spec never says whether quotes stay in the original or get translated, or whether the re-check reads the report's text or the verifier's. A writer that translates a quote, or shortens it to fit "1 line" (:232), gets one of two results. Either the re-check fails on correct items ("evidence not found on re-check"), or a translated paraphrase is delivered looking like a verbatim quote that the reader cannot find in the source. The template headings and status strings are English literals (:221-244, "Nothing confirmed. Strongest lead", "consistent, not discriminated"), and each run translates them differently. "The user's language" is undefined for a mixed-language request (the trigger phrases at :3 themselves mix French and English) or for a run started by another agent.
- Prediction: this run already mixes languages: the log framing and exclusions.md are in French, and the object, prompts and candidates are in English. Simulation: a French user and an English code base. The writer renders the evidence for SKILL:134 as « la boucle s'arrête après deux tours vides ». The re-check finds no such string at :134, so a correct item is downgraded. Or the re-check uses the verifier's English quote, and the report ships a "quote" that exists nowhere.
- Locator: SKILL.v1.md:3, 91, 214, 221-244, 232, 278
- Fix idea: quotes stay verbatim in the source language (a translation may follow in brackets). Headings and statuses come from a fixed bilingual table. The re-check runs on the delivered text. "The user's language" means the language of the user's request message.

#### C06.5 COMPLETE report omits the assumed goal and limits that drove every verdict
- Goal: G5 (also G4, G6)
- Mechanism: in COMPLETE, the judge measures "the idea fails" and "serves the idea's own goal" against the idea's goal, success criterion and limits. When the user is absent, the orchestrator assumes them (:35, :194). Line 42 puts the framing "as one line in COVERAGE", but COMPLETE's COVERAGE is "N rounds, versions produced, stop reason, failures" (:272), and no other COMPLETE section holds the framing (:255-273). So every REJECTED line ("did not change the idea") and every DECISION rests on assumptions the reader never sees. A wrongly assumed limit (budget, team size) silently filters out valid gaps, and the user cannot spot it or ask for a re-run with the right goal.
- Prediction: text: :272 has no framing or assumptions, while :238 has them for the other modes. Simulation: user absent, a product-launch plan, and the orchestrator assumes "budget ≤ 10 k€". The gap "needs a paid security audit" is rejected as not serving the goal within the limits. The report lists it under REJECTED with nothing showing that the rejection hinged on an assumption.
- Locator: SKILL.v1.md:35, 42, 194, 238, 255-273 (272)
- Fix idea: add a FRAMING line to the COMPLETE template (goal, success criterion and limits, each marked "stated by user" or "assumed"), and tag each REJECTED or DECISION line that depends on an assumption.

#### C06.6 COMPLETE REJECTED section replays the judge's filler
- Goal: G6
- Mechanism: in EXPLAIN and EXPLORE only verifier-refuted items reach the report (RULED OUT, :247), and judge rejections stay in the log. COMPLETE's REJECTED section has no inclusion rule, and its wording, "Gap → why it did not change the idea" (:266), is exactly the judge's filler test (:194). In COMPLETE the rejected list holds every judge rejection (DUP, NOTEST, NOMECH, OFFTOPIC, DUP(decision)) plus the refuted gaps (:198), and reconcile only says rejected items may appear nowhere else (:279). So writers list all of them: the COMPLETE report re-lists the filler the judge removed, against "insights only, no replay of the rounds" (:218), and its longest section is often the one with no insight.
- Prediction: simulation: a 10-round COMPLETE run with about 60 candidates, 12 integrated, 3 decisions and 45 rejected (mostly DUP and filler). REJECTED has 45 lines and WHAT WAS ADDED has 12. An EXPLORE report from a run of the same size shows none of its judge rejections.
- Locator: SKILL.v1.md:194, 198, 218, 247, 266, 279
- Fix idea: REJECTED holds only refuted gaps (with the data checked) and gaps the user would expect but that fail the goal, capped at about 5. Filler and DUPs stay in the log.

#### C06.7 VERDICT cannot tell "nothing there" from "unproven" or "run cut short"
- Goal: G3, G5 (also G6)
- Mechanism: VERDICT has a single fallback: "Nothing confirmed. Strongest lead: X (unverified; missing: Y)", with ACTION "get Y" (:248). Three outcomes that call for opposite actions either collapse into it or have no form:
  - **No lead exists.** The kept list is empty (clean code, every candidate rejected, or every round failed), or every kept item was refuted. The template still demands an X, so the writer invents one or promotes a rejected or refuted item.
  - **A real negative result.** In EXPLORE, "every angle tried, nothing found" is itself the insight the user needs ("no injection flaw in these endpoints"), but the template can only render it as a failure to confirm.
  - **An incomplete run.** The stop is budget with untried angles, failed (PHASE k) or interrupted. VERDICT and ACTION never mention the stop, which appears only at the bottom, in COVERAGE (:239). A report from a run cut at round 2 reads exactly like one from a saturated run, and ACTION says "get Y" when the next step is "resume".
- Prediction: text: :248 assumes an X exists. Simulation 1: an EXPLORE audit of three endpoints yields 6 candidates; 5 are refuted and 1 is rejected as NOTEST. VERDICT must name a "strongest lead" from the refuted items or invent one. Simulation 2: stop = "failed (PHASE 1)" at round 2 with one confirmed item. VERDICT reads "Cause: X" and ACTION "fix X", with no hint that 6 of 8 angles were never tried.
- Locator: SKILL.v1.md:224-225, 239, 243-244, 248
- Fix idea: VERDICT opens with the outcome type (found / nothing found after full coverage / leads not proven / incomplete, with the stop reason and untried angles), and each type has a fixed wording and its own ACTION rule.

#### C06.8 EXPLORE items carry a test but no remedy; one ACTION for N findings
- Goal: G6 (what the reader needs to act)
- Mechanism: an EXPLORE report ("every flaw, risk or option") gives each KEPT item "its status, its relevance and how to test it" (:247), and the whole report gets one ACTION line, "What to do first" (:243-244). For an item already verified, "how to test it" repeats what the verifier did. To act on a flaw, the reader needs to know what to change and in what order. The generator is never asked for a fix (:56), so no role produces one, and ACTION gives a single step, with no ranking rule, for 20 or 50 findings. The reader has to redo the analysis to plan the work. Distinct from K05.8 (fields no role fills): here the template asks for the wrong field, and for only one action. This run's own generator prompt had to add "Fix idea: one line", which SKILL's generator instruction lacks.
- Prediction: text: :56 asks only for the mechanism, the prediction and the element; prompts/generator.md:42 adds "Fix idea". Simulation: an EXPLORE audit with 25 verified flaws gives 25 "how to test" lines, a fix for none of them, and ACTION "fix the SQL injection first", with nothing on the other 24.
- Locator: SKILL.v1.md:56, 243-244, 247
- Fix idea: the generator adds a one-line fix or next step. Each KEPT line carries it, with "how to test" only for unverified items. ACTION lists the top 3 by impact and cost.

#### C06.9 Resumed report doesn't mark what the resume added
- Goal: G6 (also G4)
- Mechanism: on "encore", "more" or "you forgot X", the results are merged "into the same report", with only "resumed from <log>, +N rounds" in COVERAGE (:211). The user asked what is new, yet nothing marks the new items, the items whose status changed or a VERDICT that moved. COMPLETE marks each round's additions (:196); EXPLAIN and EXPLORE do not. report.md has a fixed name in the run folder (:286), so the merge overwrites the previous report and the user cannot even diff the two. The answer to the resume request is buried in a full re-listing.
- Prediction: text: :211 asks only for a COVERAGE note. Simulation: a 30-item EXPLORE report, then "encore" adds 3 items and confirms one earlier lead. The new report has 33 items with no marker, report.md has been overwritten, and the user cannot tell which 4 entries changed.
- Locator: SKILL.v1.md:196, 211, 286
- Fix idea: a resumed report opens with "NEW SINCE <previous report>" (added items, status changes, VERDICT change) and marks them in the body. The previous report is kept as report-<n>.md.

#### C06.10 Final chat message and report.md are two unreconciled reports
- Goal: G5, G4 (also G3)
- Mechanism: the writer is a subagent (:48) whose output goes to the orchestrator, not to the user. report.md is written to disk (:286), and the only rule for messages to the user is a one-line update after phase 1 (:213). Nothing says that the final message the user reads is the reconciled report verbatim, or its VERDICT and ACTION plus the path. In practice the orchestrator ends with its own summary of report.md. That summary is a second report: it is written outside the writer role, it never goes through reconcile (:275-282), and it can present TO SETTLE items as findings or drop COVERAGE caveats. Without a filesystem there is no report.md, and the delivery form is unspecified as well. Which of the two counts as "the report" for G3 is undefined.
- Prediction: simulation: the run ends with the message "Done, report in exclusion-price-20261218/report.md. Main causes: supplier change, exchange rate, labour". Meanwhile report.md has only the supplier change in CONFIRMED and the other two in TO SETTLE.
- Locator: SKILL.v1.md:48, 154, 213, 275-282, 286; a delivery rule is absent from §6 (should sit after :282)
- Fix idea: the final message is report.md verbatim (or its QUESTION, VERDICT and ACTION verbatim, plus the path), and reconcile runs on exactly that delivered text.

### Round 06 — verdicts

#### Kept

##### K06.1 Reconcile runs after the writer; its downgrades never propagate to VERDICT, ACTION or the explained share [A6]
- From: C06.1
- Goal: G5 (also G4, G6)
- Mechanism: the writer produces the report (:154), then "Before delivering, reconcile" (:275) re-opens locators and moves a CONFIRMED item whose quote is missing to TO SETTLE (:278). The four checks (:277-280) never re-derive what depends on that item: VERDICT ("names only confirmed or verified items", :225, :248), ACTION (:244), "explained X of Y" (:240-241), the >20% remainder rule (:249), and the "Nothing confirmed" fallback when CONFIRMED becomes empty (:248). "Fix any mismatch, or flag it in COVERAGE" (:282) even allows delivering a report whose top contradicts its body, with the contradiction noted only at the bottom. No actor is named for reconcile and the writer "adds nothing" (:100), so whoever holds the report patches it ad hoc. Distinct from K05.2/K05.4 (what the re-check tests and which items it covers): here the issue is the order of re-check and writing, and the missing propagation.
- Prediction: text: :277-280 list four checks, none on VERDICT, ACTION or the explained share. Simulation, EXPLAIN price rise, one confirmed cause "supplier change" quoted from invoices.csv:40; the re-check does not find the quote, the item moves to TO SETTLE with a COVERAGE note; the delivered report still reads VERDICT "The rise comes from the supplier change", ACTION "renegotiate with the new supplier", COVERAGE "explained 18 of 30 … evidence not found on re-check: supplier change".
- Locator: SKILL.v1.md:100, :154, :225, :240-241, :244, :248-249, :275-282
- Fix idea: run the locator re-check on the results before the writer (or re-run the writer after any downgrade); add the check "VERDICT, ACTION and explained share use only items still confirmed after re-check".

##### K06.2 No length budget, ranking or overflow rule: report length tracks the kept list, not the insights [A6]
- From: C06.2
- Goal: G6 (also G4)
- Mechanism: "lean" (:218) is the only size rule, while every section is filled exhaustively: EXPLORE puts every kept item in KEPT with status, relevance and how to test it (:247); EXPLAIN sends every non-confirmed kept item to TO SETTLE with its missing data (:235, :247); every refuted item stays (:251); COVERAGE must list every failure (:207), unexamined parts and every sub-investigation (:239-240), each re-check downgrade (:278), each unresolved mismatch (:282) and resume notes (:211). No per-section cap, no order within a section, no "top N here, the rest in a file" rule, and no rule for which items VERDICT's 1–2 sentences name when there are 15 (:225). The kept list has no upper bound (10 per round × 10 rounds, plus recursion), so two writers truncate or order differently. Distinct from K05.7 (verified share hidden), which is about proof level, not size.
- Prediction: this run's exclusions.md holds 51 kept items after 5 rounds (50 K + U1). Under :247 its EXPLORE report would have 51+ KEPT entries with 3 fields each (about 150 lines) before RULED OUT and COVERAGE, and nothing tells the writer which items VERDICT names or in what order to list them.
- Locator: SKILL.v1.md:207, :211, :218, :225, :235, :239-240, :247, :251, :278, :282 (length rule absent; belongs at :218)
- Fix idea: VERDICT ≤ 3 items; ≤ 10 entries per section ranked by impact × confidence, the rest in `report-full.md` behind a one-line pointer; COVERAGE ≤ 5 lines with details in the log.

##### K06.3 Explicit placement rules contradict each other and the "exactly one section" check [A6]
- From: C06.3
- Goal: G4 (also G6)
- Mechanism: reconcile requires each kept item in exactly one section (:277), yet the spec's own rules place some items twice or in different sections depending on the rule read:
  - Sub-causes are "nested under their parent item, each with its own status" (:247) and Phase 3 deepens only confirmed parents (:146), so a refuted or "not verified (budget)" sub-cause sits inside CONFIRMED, while the same line routes refuted → RULED OUT and others → TO SETTLE.
  - Mode-independent rules send items to TO SETTLE ("not verified (budget)" :143, "needs your OK" :80, "per user, not checked" :38), while the EXPLORE rule puts every kept item in KEPT and limits TO SETTLE to "unjudged items and items whose relevance is in doubt" (:247).
  - COMPLETE lists each addition twice by design: marked inside IDEA (FINAL VERSION) (:257) and again in WHAT WAS ADDED (:260).
  Writers resolve each collision their own way; a literal reconcile flags every nested sub-cause and every COMPLETE addition, or is skipped. Distinct from K04.9 (the word "verified" maps to no status) and K05.6 (USER items vs :279): here two explicit placement rules disagree, and a shared status vocabulary alone does not settle nesting or COMPLETE double listing.
- Prediction: text: :143 "the rest → TO SETTLE" vs :247 "TO SETTLE holds only unjudged items…"; :247 nesting and :257/:260 vs :277. Simulation, EXPLAIN: confirmed cause A with refuted sub-cause A.1; writer 1 indents A.1 under A in CONFIRMED, writer 2 lists it in RULED OUT detached from A; same results, different section counts.
- Locator: SKILL.v1.md:38, :80, :143, :146, :247, :257, :260, :277
- Fix idea: one placement table per mode with explicit precedence (status decides the section; a sub-cause placed elsewhere keeps a "↳ under A" back-reference); restate :277 as "exactly one entry per item, cross-references allowed".

##### K06.4 Report language vs verbatim quotes: translated or trimmed quotes fail the re-check or ship as fake quotes [A6]
- From: C06.4
- Goal: G5 (also G4)
- Mechanism: the report is written in "the user's language" (:214), but evidence is "a verbatim quote" (:91) in the source's language, and the pre-delivery re-check downgrades an item "if the quote or value is not there" (:278). Nothing says whether quotes stay in the source language, or whether the re-check reads the report's text or the verifier's. A writer that translates a quote, or shortens it to fit "1 line" (:232), gets either a correct item downgraded ("evidence not found on re-check") or a translated paraphrase delivered as if verbatim, unfindable in the source. Minor attached detail: template headings and status strings are English literals (:221-244, :248) that each run translates differently, and "the user's language" is undefined for mixed-language requests (the trigger phrases at :3 mix French and English) or agent-started runs.
- Prediction: this run already mixes languages (French log framing and exclusions.md; English object, prompts, candidates). Simulation: French user, English code base; the writer renders the evidence for SKILL:134 as « la boucle s'arrête après deux tours vides »; the re-check finds no such string at :134 and downgrades a correct item, or uses the verifier's English quote and the report ships a "quote" that exists nowhere.
- Locator: SKILL.v1.md:3, :91, :214, :221-244, :232, :278
- Fix idea: quotes stay verbatim in the source language (translation may follow in brackets); headings and statuses from a fixed bilingual table; the re-check runs on the delivered text; "the user's language" = language of the user's request message.

##### K06.5 COMPLETE report hides the assumed goal and limits that drove every rejection and decision [A6]
- From: C06.5
- Goal: G5 (also G4, G6)
- Mechanism: in COMPLETE the judge measures "the idea fails" and "serves the idea's own goal" against the goal, success criterion and limits, which the orchestrator assumes when the user is absent (:35, :194). :42 asks for the framing "as one line in COVERAGE", but COMPLETE's COVERAGE template is "N rounds, versions produced, stop reason, failures" (:272), and no COMPLETE section holds the framing (:255-273); even :238's framing line for other modes has no goal/limits and no "assumed" marker. Every REJECTED line and DECISION therefore rests on assumptions the reader never sees; a wrongly assumed limit silently filters valid gaps, and the user cannot spot it or re-run with the right goal.
- Prediction: text: :272 has no framing or assumptions, contradicting :42. Simulation: user absent, product-launch plan, orchestrator assumes "budget ≤ 10 k€"; the gap "needs a paid security audit" is rejected as outside the limits; the report lists it under REJECTED with nothing showing the rejection hinged on an assumption.
- Locator: SKILL.v1.md:35, :42, :194, :238, :255-273 (:272)
- Fix idea: add a FRAMING line to the COMPLETE template (goal, success criterion, limits, each marked "stated by user" or "assumed"), and tag each REJECTED or DECISION line that depends on an assumption.

##### K06.6 COMPLETE REJECTED section has no inclusion rule: it replays the judge's filler [A6]
- From: C06.6
- Goal: G6
- Mechanism: in EXPLAIN and EXPLORE only verifier-refuted items reach the report (RULED OUT, :247); judge rejections stay in the log. COMPLETE's REJECTED section has no inclusion rule, and its wording, "Gap → why it did not change the idea" (:266), is the judge's filler test (:194). COMPLETE's rejected list holds every judge rejection (DUP, NOTEST, NOMECH, OFFTOPIC, DUP(decision)) plus refuted gaps (:198), and reconcile only forbids rejected items elsewhere (:279). Writers list them all, against "insights only, no replay of the rounds" (:218), so the longest section is often the one with no insight. Distinct from K06.2 (unbounded legitimate content): here content that should not be in the report at all.
- Prediction: simulation: a 10-round COMPLETE run with about 60 candidates, 12 integrated, 3 decisions, 45 rejected (mostly DUP and filler): REJECTED has 45 lines and WHAT WAS ADDED 12; an EXPLORE report of the same size shows none of its judge rejections.
- Locator: SKILL.v1.md:194, :198, :218, :247, :266, :279
- Fix idea: REJECTED holds only refuted gaps (with the data checked) and gaps the user would expect but that fail the goal, capped at about 5; filler and DUPs stay in the log.

##### K06.7 VERDICT has one fallback: "nothing there", "unproven" and "run cut short" are indistinguishable [A6]
- From: C06.7
- Goal: G3, G5 (also G6)
- Mechanism: VERDICT's only non-success form is "Nothing confirmed. Strongest lead: X (unverified; missing: Y)" with ACTION "get Y" (:248). Three outcomes needing opposite actions collapse into it or have no form: (a) no lead exists (empty kept list, or every kept item refuted): the template still demands an X, so the writer invents one or promotes a rejected or refuted item; (b) a real negative result in EXPLORE ("every angle tried, nothing found") can only render as a failure to confirm; (c) an incomplete run (budget with untried angles, failed (PHASE k), interrupted): VERDICT and ACTION never mention the stop, which appears only in COVERAGE (:239), so a run cut at round 2 reads like a saturated one and ACTION says "get Y" or "fix X" when the next step is "resume". Distinct from K05.7 (verified share) and K04.9 (meaning of "verified").
- Prediction: text: :248 assumes an X exists. Simulation 1: EXPLORE audit of three endpoints, 6 candidates, 5 refuted and 1 NOTEST: VERDICT must name a "strongest lead" from refuted items or invent one. Simulation 2: stop = "failed (PHASE 1)" at round 2 with one confirmed item: VERDICT "Cause: X", ACTION "fix X", no hint that 6 of 8 angles were never tried.
- Locator: SKILL.v1.md:224-225, :239, :243-244, :248
- Fix idea: VERDICT opens with the outcome type (found / nothing found after full coverage / leads not proven / incomplete, with stop reason and untried angles), each with a fixed wording and its own ACTION rule.

##### K06.8 A resumed report does not mark what the resume added, and overwrites the previous report [A6]
- From: C06.9
- Goal: G6 (also G4)
- Mechanism: on "encore", "more" or "you forgot X", results are merged "into the same report" with only "resumed from <log>, +N rounds" in COVERAGE (:211). Nothing marks new items, status changes or a moved VERDICT; COMPLETE marks per-round additions (:196), EXPLAIN and EXPLORE do not. report.md has a fixed name inside the run folder (:286), so the merge overwrites the previous report and the user cannot diff. The answer to the resume request is buried in a full re-listing. Distinct from K02.9/K03.6 (state and budget restored on resume).
- Prediction: text: :211 asks only for a COVERAGE note. Simulation: a 30-item EXPLORE report, then "encore" adds 3 items and confirms one earlier lead; the new report has 33 items with no marker, report.md is overwritten, and the user cannot tell which 4 entries changed.
- Locator: SKILL.v1.md:196, :211, :286
- Fix idea: a resumed report opens with "NEW SINCE <previous report>" (added items, status changes, VERDICT change) and marks them in the body; the previous report is kept as report-<n>.md.

##### K06.9 No delivery rule: the orchestrator's final chat summary is a second, unreconciled report [A6]
- From: C06.10
- Goal: G5, G4 (also G3)
- Mechanism: the writer is a subagent (:48) whose output returns to the orchestrator, report.md is written to disk (:286), and the only rule for messages to the user is a one-line update after Phase 1 (:213). Nothing says the final message the user reads is the reconciled report verbatim, or its VERDICT and ACTION plus the path. The orchestrator typically ends with its own summary: a second report written outside the writer role, never reconciled (:275-282), which can present TO SETTLE items as findings or drop COVERAGE caveats. Without a filesystem there is no report.md and the delivery form is unspecified; which text counts as "the report" for G3 is undefined. Distinct from K03.4 (turn ends before any report) and K06.1 (reconcile inside report.md).
- Prediction: simulation: the run ends with "Done, report in exclusion-price-20261218/report.md. Main causes: supplier change, exchange rate, labour", while report.md has only the supplier change in CONFIRMED and the other two in TO SETTLE.
- Locator: SKILL.v1.md:48, :154, :213, :275-282, :286 (delivery rule absent; belongs after :282)
- Fix idea: the final message is report.md verbatim (or its QUESTION, VERDICT and ACTION verbatim plus the path), and reconcile runs on exactly that delivered text.

#### Merges into earlier items
- (none)

#### Rejected
- C06.8 EXPLORE items carry a test but no remedy; one ACTION for N findings → OFFTOPIC: remedies and a multi-item action plan serve actionability, not G1–G7; adding them lengthens the report.

#### New angles
- (none)

### Tour 07 — angle A7 — 1re tentative du générateur : ÉCHEC (limite de débit API, HTTP 429) ; relancé une fois (section 5)
