# Round 02 — angle A2 (Deduplication and exclusion-list mechanics) — candidates

## C02.1 Undetected duplicates survive to verification, where twins block each other
- Goal: G2, G5 (also G6)
- Mechanism: duplicates are detected only once, in the judge call of each round, and only against the kept list: `DUP(<kept twin>)` means "same mechanism as a kept item" (:62). No code covers two candidates of the same batch that share a mechanism, since neither is kept yet. And no step re-checks the whole kept list before phase 2 or the report: the reconcile list (:275-280) checks section placement and locators, not whether two items are the same. A duplicate missed once (late round, long kept list, other angle, other wording) reaches the verifier, where it becomes one of the item's "rivals" (:78, :141). In EXPLAIN, "confirmed" without direct evidence requires ruling out the rivals that make the same prediction (:84). A twin can never be ruled out, so both copies end as "consistent, not discriminated" in TO SETTLE. With direct evidence, both are confirmed and listed twice. Either way each copy uses one of the 15 verifications.
- Prediction:
  - Text: the codes at :62-67 have no within-batch DUP. This run's own judge prompt had to add one ("`DUP(<candidate id>)`: two candidates of this same batch share a mechanism", prompts/judge.md).
  - Simulation (EXPLAIN, +30% price): K3 "supplier raised the unit price" is kept in round 2 (purchasing). K9 "higher cost of goods from the main vendor" is kept in round 7 (margin), because that judge missed the twin among about 40 kept items. In phase 2 each is the other's rival. Either both end "consistent, not discriminated" although the invoices show the rise, or both are CONFIRMED and "explained X of Y" counts the same 12 points twice (24 of 30).
- Locator: SKILL.v1.md:62, :78, :84, :140-142, :240-241, :275-280
- Fix idea: add a within-batch DUP code, and before phase 2 run one dedup pass over all kept items (cluster by overlapping predictions). A rival with the same mechanism is merged, never verified as a rival.

## C02.2 Sub-investigations get no parent or sibling findings: cross-level duplicates
- Goal: G2 (also G5, G6)
- Mechanism:
  - **Each sub-investigation starts almost empty.** Every investigate() call starts its own kept and rejected lists from the user-supplied items only (:111). "A sub-investigation receives only its own list plus the chain of parent causes" (:210).
  - **So it re-finds covered ground.** The sub-investigation of cause A never sees A's sibling causes B and C, the parent's rejected or refuted items, or what the other sub-investigations found. It re-finds sibling causes as "sub-causes", two branches find the same sub-cause, and a cause already refuted at the parent level can come back with a different status.
  - **Nothing merges them across levels.** The reconcile rules (:277, :279) compare items, not mechanisms, so a reworded copy passes.
  - **Each copy costs a check.** It uses a verification from the shared cap of 15.
- Prediction: EXPLAIN on a +30% price. The top level confirms A "purchase price up" and B "EUR/USD fell 10%", and refutes T "transport cost". The sub-investigation "Why purchase price up" receives as exclusions its own list plus [A]. It keeps "USD-priced raw materials cost more in EUR" (= B) and "freight surcharge passed on by supplier" (close to T). The report nests B under A and also lists B at the top, and has T both in RULED OUT and as a confirmed sub-cause. "Explained X of Y" counts B twice.
- Locator: SKILL.v1.md:111, :146-148, :210, :277-279
- Fix idea: every sub-investigation receives the global kept and rejected labels as exclusions. A sub-cause that matches an item elsewhere in the tree is linked to it, not kept again.

## C02.3 Rejected items are banned forever, whatever the rejection reason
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

## C02.4 Same mechanism at another location counts as DUP: repeated instances dropped
- Goal: G1 (also G4)
- Mechanism:
  - **The identity key has no location.** An item is a duplicate when it has the "same mechanism" (:62).
  - **So in EXPLORE, later instances of a flaw are lost.** On code or a process ("every flaw"), the second, third… instance of one flaw pattern at another site (another endpoint, file or plan step) is `DUP(<kept twin>)`. It then goes on the exclusion list (:204), so later generators are forbidden to list more instances "even reworded" (:56). The report gives one locator, and the user fixes one site and leaves the others.
  - **For options, identity is undefined.** Ideas and options have no causal mechanism (:58), so "same mechanism" means nothing there, and judges merge or split options arbitrarily (G4).
- Prediction: EXPLORE security audit where unsanitised SQL input exists in /login, /search and /export. Round 1 keeps "/login SQL injection". The /search and /export candidates are DUP (same mechanism), and KEPT shows a single locator. Replaying the judge on the options "Redis cache" and "CDN cache" gives DUP in some runs and two items in others.
- Locator: SKILL.v1.md:56, :58, :62, :204
- Fix idea: make the identity key depend on the mode: mechanism (EXPLAIN), mechanism + location (EXPLORE flaws, each instance kept as another verified locator of the item), lever or decision (options).

## C02.5 No atomicity rule or SPLIT verdict: compound items hide duplicates and novelties
- Goal: G2, G1 (also G5)
- Mechanism:
  - **Compound candidates are judged all-or-nothing.** Nothing requires one mechanism per item (:56), and every judge code (:62-67) applies to the whole candidate: there is no SPLIT. There is no rule for a candidate that generalises or partly overlaps several kept items either; only "special case of a kept item" is covered (:62). A compound candidate with one duplicate part and one new part is either kept whole (the duplicate stays) or DUP'd whole (the new part is lost).
  - **A kept compound item hides its other parts.** Its 12-word label (:210) can name only one or two of its parts. Later generators do not see the other parts as covered and propose them again.
  - **The verifier gives one status to a bundle of claims** (:78).
- Prediction: in this run, K01.4 and K01.5 were kept whole with four sub-mechanisms each (rounds/r01-verdicts.md). The K01.4 label in exclusions.md ("max_rounds trop petit vs nombre d'angles ; COMPLETE ne peut saturer") leaves out "EXPLORE leaves 14 global rounds unspent" and "line 40 says 4–8 angles vs 8+3". A later generator proposing either finds no matching label. The judge catches it only by reading K01.4's bullets; otherwise it is kept as a duplicate.
- Locator: SKILL.v1.md:56, :62-67, :78, :210
- Fix idea: require one mechanism per item, and add a judge verdict `SPLIT` that keeps the new part and DUPs the rest, with one label per atomic part.

## C02.6 Generator and judge use different identity tests on different representations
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

## C02.7 Merges detach claims from verification: details unchecked, sharpened wording keeps status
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

## C02.8 Lossy "covered: …" compaction breaks DUP matching both ways
- Goal: G2, G1, G4 (also G7)
- Mechanism: "Past about 60 items, summarise each closed angle as 'covered: …'" (:210). The summary replaces item labels with a description of a region.
  - **Under-exclusion (G2).** Items of a closed angle that the summary does not name get proposed again from other angles. :60 does not say whether the judge gets the compacted list or the full one. If it gets the compacted list, it cannot name a `<kept twin>` and keeps them.
  - **Over-exclusion (G1).** Generators avoid the whole described region, including distinct items in still-open angles that touch it.
  - **Variance (G4).** "About 60", who writes the summary and its wording are all unspecified, so the list differs from run to run.
  - **The list is not bounded (G7).** Only closed angles are compacted, and most angles stay open (K01.4), so the list in the generator and judge prompts keeps growing.
- Prediction: a run reaches 65 items. "Transport" (closed, 12 items) becomes "covered: freight and logistics costs". A "regulation" generator then proposes "new truck emission toll raises delivery cost", which is already kept under transport, and the judge, holding only the summary, keeps it. Meanwhile "customs storage fees on held shipments" is never proposed: the log shows no candidate on it after compaction.
- Locator: SKILL.v1.md:60, :210
- Fix idea: never summarise for the judge: give it every canonical label, or the k nearest labels retrieved for each candidate. For generators, compact by listing short labels per angle, not prose summaries, with an exact threshold.

## C02.9 Exclusion state is not persisted; resume rebuilds it lossily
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

## C02.10 COMPLETE dedups against growing prose; "mentioned" counts as covered
- Goal: G1, G2 (also G7)
- Mechanism:
  - **COMPLETE has no kept list to match against.** Its exclusion list is "what the idea covers + rejected + decisions" (:176), and the judge receives the idea but no kept list (:177). Yet `DUP(<kept twin>)` assumes one (:62).
  - **The compact-label rule cannot apply.** :210 cannot work on a prose document that grows with every version (:181).
  - **"What the idea covers" is undefined.** A plan line that only names a topic ("prévoir la conformité RGPD") makes every gap on that topic look covered. The generator holds it back, or the judge rejects it as DUP, although the plan does not address it.
  - **Not K01.9.** K01.9 is about additions never re-audited under closed angles. This item is about the user's v1 content and the representation used for matching.
- Prediction: plan v1 contains "prévoir la conformité RGPD" and nothing else on the topic. No round proposes "a DPIA is required before processing health data", or the judge rejects it as covered by the plan. The generator and judge prompts grow with each idea version, while the EXPLAIN/EXPLORE list is meant to stay compact (:210).
- Locator: SKILL.v1.md:62, :176-177, :181, :210
- Fix idea: at framing, extract from v1 a list of covered points tagged "addressed" or "mentioned only", and add each integrated addition to it as a labelled item. That list, not the prose, is COMPLETE's exclusion list.
