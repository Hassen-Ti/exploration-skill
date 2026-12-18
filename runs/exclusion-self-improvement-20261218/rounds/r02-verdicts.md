# Round 02 — verdicts

## Kept

### K02.1 No within-batch DUP and no global dedup pass: twins reach the verifier and block each other [A2]
- From: C02.1
- Goal: G2, G5 (also G6)
- Mechanism: duplicates are tested once, per round, only against the kept list (`DUP(<kept twin>)`, :62). No code covers two candidates of the same batch that share a mechanism (neither is kept yet), and no step re-checks the whole kept list before phase 2 or the report (the reconcile list :275-280 checks placement and locators, not identity). A twin missed once (other angle, other wording, long kept list) reaches phase 2 as the item's "rival" (:78, :141). In EXPLAIN, "confirmed" without direct evidence needs the same-prediction rivals ruled out (:84); a twin never can be, so both copies end "consistent, not discriminated". With direct evidence both are CONFIRMED and listed twice. Each copy spends one of the 15 verifications.
- Prediction: text: :62-67 has no within-batch DUP (this run's judge prompt had to add one). Simulation, +30% price: "supplier raised the unit price" (round 2) and "higher cost of goods from main vendor" (round 7, judge missed the twin among ~40 kept) are each other's rival in phase 2: either both end in TO SETTLE although invoices show the rise, or both are CONFIRMED and "explained X of Y" counts 12 points twice (24 of 30).
- Locator: SKILL.v1.md:62, :78, :84, :140-142, :240-241, :275-280
- Fix idea: add a within-batch DUP code; before phase 2, run one dedup pass over all kept items (cluster by overlapping predictions); a same-mechanism rival is merged, never verified as a rival.

### K02.2 Sub-investigations exclude only their own list and parent chain: cross-level duplicates [A2]
- From: C02.2
- Goal: G2 (also G5, G6)
- Mechanism: each investigate() call starts kept/rejected from user items only (:111), and "a sub-investigation receives only its own list plus the chain of parent causes" (:210). It never sees the parent's sibling causes, the parent's rejected or refuted items, or other branches' sub-causes. It re-finds siblings as sub-causes, two branches find the same sub-cause, and a cause refuted at the parent level returns with another status. Reconcile (:277, :279) compares items, not mechanisms, so reworded copies pass; each copy spends a shared verification.
- Prediction: EXPLAIN +30% price; top level confirms A "purchase price up" and B "EUR/USD fell 10%", refutes T "transport cost". "Why purchase price up" keeps "USD-priced raw materials cost more in EUR" (= B) and "freight surcharge passed on by supplier" (≈ T). Report nests B under A and lists B at top; T is in RULED OUT and a confirmed sub-cause; "explained X of Y" counts B twice.
- Locator: SKILL.v1.md:111, :146-148, :210, :277-279
- Fix idea: every sub-investigation receives the global kept and rejected labels as exclusions; a sub-cause matching an item elsewhere in the tree is linked, not kept again.

### K02.3 Rejected items are excluded forever, whatever the rejection reason [A2]
- From: C02.3
- Goal: G1, G4
- Mechanism: every rejected item goes on the exclusion list (:204); generators get labels only, without reasons (:54, :210), and "anything on the exclusion list, even reworded, is forbidden" (:56). So the judge's exception "unless it fixes that item's reason" (:63) can only fire if a generator disobeys. A real cause rejected for form (NOTEST, NOMECH) is lost like filler; OFFTOPIC verdicts given under a framing the user corrects in phase 1 (:42), and USER ruled-out items (:38), are never re-judged and keep their neighbourhood out of generation. Survival of a cause depends on the wording of one draw. Distinct from K01.2 (angle closure): this is item-level, permanent, even with the angle open.
- Prediction: text: :56 contradicts :63 and :54 carries no reasons. Simulation: round 2 proposes "supplier switched freight to air in March" with no prediction → NOTEST → excluded; rounds 3–10 never propose it; no log ever shows an ALREADY-REJECTED-then-fixed item kept; the cause appears nowhere in the report (RULED OUT holds only verifier-refuted items, :247).
- Locator: SKILL.v1.md:38, :42, :54, :56, :63, :204, :210, :247
- Fix idea: split the list into "covered" (kept, DUP, refuted) and "rejected for form" (label + reason, re-proposable with the reason fixed); re-judge OFFTOPIC and USER entries when framing or a verification changes.

### K02.4 Identity key has no location (and no definition for options): repeated instances dropped as DUP [A2]
- From: C02.4
- Goal: G1 (also G4)
- Mechanism: an item is a duplicate when it has the "same mechanism" (:62). In EXPLORE on code or a process, the 2nd, 3rd… instance of one flaw pattern at another site is `DUP(<kept twin>)`, then excluded (:204) so later generators may not list more instances (:56). The report gives one locator; the user fixes one site. For ideas and options, which have no causal mechanism (:58), "same mechanism" is undefined and judges merge or split arbitrarily.
- Prediction: EXPLORE security audit with unsanitised SQL input in /login, /search, /export: round 1 keeps "/login SQL injection", the others are DUP, KEPT shows one locator. Replaying the judge on options "Redis cache" vs "CDN cache" gives DUP in some runs, two items in others.
- Locator: SKILL.v1.md:56, :58, :62, :204
- Fix idea: identity key by mode: mechanism (EXPLAIN); mechanism + location (EXPLORE flaws, each instance kept as an extra verified locator of the item); lever or decision (options).

### K02.5 No atomicity rule or SPLIT verdict: compound items hide duplicates and novelties [A2]
- From: C02.5
- Goal: G2, G1 (also G5)
- Mechanism: nothing requires one mechanism per item (:56) and every judge code applies to the whole candidate (:62-67); only "special case of a kept item" is handled, not partial overlap or generalisation. A candidate with one duplicate part and one new part is kept whole (duplicate survives) or DUP'd whole (new part lost). A kept compound item's ≤12-word label (:210) names one or two parts, so later generators re-propose the others. The verifier gives one status to a bundle of claims (:78).
- Prediction: this run kept K01.4 and K01.5 with four sub-mechanisms each; the K01.4 label in exclusions.md omits "EXPLORE leaves 14 global rounds unspent" and "4–8 vs 8+3 angles". A generator proposing either finds no matching label; only a judge reading K01.4's full bullets catches it.
- Locator: SKILL.v1.md:56, :62-67, :78, :210
- Fix idea: require one mechanism per item; add a judge verdict `SPLIT` that keeps the new part and DUPs the rest, one label per atomic part.

### K02.6 Generator and judge apply different identity rules to different representations; label unspecified [A2]
- From: C02.6
- Goal: G2, G4 (also G1)
- Mechanism: the generator tests novelty against 12-word labels with "even reworded" (:54, :56, :210); the judge tests against the kept list with "same mechanism", "special case → detail", "sharper prediction → merge" (:60, :62). The generator is never told the judge's rule, so it spends slots on special cases and sharper versions the judge counts as not new (G2), or, misled by a topic-level label, withholds distinct mechanisms on the same topic (G1). Who writes the canonical label, what it must contain (mechanism, not topic), its language and whether it is updated on merge are unspecified, so each run builds a different list (G4). Distinct from K02.3, which concerns rejected items and the missing reasons.
- Prediction: this run's orchestrator had to add "even as a special case of a kept item, even under a different angle" to prompts/generator.md:30, absent from SKILL :56. exclusions.md labels (French, orchestrator-written) and judge titles (English) differ in content for the same item (K01.4): two canonical forms coexist.
- Locator: SKILL.v1.md:54, :56, :60, :62, :210
- Fix idea: the judge writes each label as "mechanism → effect", with a stable ID, in one fixed language, and updates it on merge; the generator prompt states the judge's identity rule verbatim.

### K02.7 Merges detach claims from verification: folded details never checked, rewritten items keep their status [A5]
- From: C02.7
- Goal: G5, G1 (also G4)
- Mechanism: "a special case of a kept item becomes a detail of that item" (:62), but the verifier receives "the item with its prediction" (:78), not its details, and the report nests only phase-3 sub-causes (:227-229). The sharpest, most checkable form of a cause (specific invoice line, code path) is never verified or reported, while its general parent often ends "consistent, not discriminated". The "sharper prediction → keep sharper wording" rule also fits most special cases, so judges pick between the two rules inconsistently (G4). A merge can rewrite an already verified item (COMPLETE verifies in-round, :178-180; resume merges into verified items, :211) and the item keeps its status; reconcile re-opens the locator only for presence of the quote (:278), not support of the new wording.
- Prediction: EXPLAIN: round-4 "steel surcharge line on supplier invoices from March" becomes a detail of "supplier cost increase"; phase 2 checks only the general prediction and the report never cites the invoice line. COMPLETE: verified "a DPIA is required (CNIL)" merged in round 5 into "DPIA before launch, renewed yearly" still shows "verified: CNIL" though "renewed yearly" was never checked.
- Locator: SKILL.v1.md:62, :78, :178-181, :211, :227-229, :278
- Fix idea: a special case with its own prediction becomes a nested child with its own status; any merge that changes a verified item's claim resets it to "not verified" and re-queues it.

### K02.8 Lossy "covered: …" compaction breaks DUP matching in both directions [A2]
- From: C02.8
- Goal: G2, G1, G4 (also G7)
- Mechanism: past ~60 items, closed angles become prose summaries "covered: …" (:210). Under-exclusion: items the summary does not name are re-proposed from other angles, and if the judge gets the compacted list (:60 does not say) it cannot name a `<kept twin>` and keeps them. Over-exclusion: generators avoid the whole described region, including distinct items in open angles. Variance: "about 60", the summary's author and wording are unspecified. Unbounded: only closed angles are compacted and most stay open (K01.4), so prompts keep growing.
- Prediction: run at 65 items; closed "transport" (12 items) becomes "covered: freight and logistics costs". A "regulation" generator proposes "new truck emission toll raises delivery cost", already kept under transport, and the judge holding only the summary keeps it; "customs storage fees on held shipments" gets no candidate after compaction.
- Locator: SKILL.v1.md:60, :210
- Fix idea: never summarise for the judge (all canonical labels, or the k nearest labels per candidate); for generators compact to short labels per angle, not prose, with an exact threshold.

### K02.9 Exclusion state is not persisted; resume rebuilds it lossily [A7]
- From: C02.9
- Goal: G2, G4
- Mechanism: only log.md and report.md are written (:286); the log holds raw candidates and verdicts (:126), not the current compact list, canonical labels or merge results. Resume from the log (:211) must replay every merge with freshly worded labels. Resume "from the previous report if there is no log" is worse: in EXPLAIN/EXPLORE the report keeps only verifier-refuted items (:247), so every judge-rejected item (DUP, NOTEST, NOMECH, OFFTOPIC, ALREADY-REJECTED) drops off the exclusion list, and the rest are in the writer's wording and user's language; resumed generators re-propose filler already rejected.
- Prediction: this run's orchestrator had to create exclusions.md and logged it as a deviation (log.md:20, point (b)). "encore" in a new session with only report.md: resumed round 1 re-proposes items the first run judged NOTEST or DUP; a resume from the log yields labels worded differently from the first run.
- Locator: SKILL.v1.md:126, :211, :247, :286
- Fix idea: write `exclusions.md` (ID, canonical label, angle, code, reason) to the run folder after every round, and resume only from it.

### K02.10 COMPLETE dedups against growing prose; "mentioned" counts as covered [A2]
- From: C02.10
- Goal: G1, G2 (also G7)
- Mechanism: COMPLETE's exclusion is "what the idea covers + rejected + decisions" (:176) and its judge receives the idea but no kept list (:177), though `DUP(<kept twin>)` assumes one (:62). The compact-label rule (:210) cannot apply to a prose document that grows each version (:181). "What the idea covers" is undefined: a plan line that only names a topic makes every gap on it look covered, so it is withheld or judged DUP. Distinct from K01.9 (additions not re-audited): this is about matching against the user's v1 content and the representation used.
- Prediction: plan v1 says only "prévoir la conformité RGPD"; no round proposes "a DPIA is required before processing health data", or the judge rejects it as covered. Generator and judge prompts grow with each idea version.
- Locator: SKILL.v1.md:62, :176-177, :181, :210
- Fix idea: at framing, extract from v1 a list of covered points tagged "addressed" or "mentioned only"; add each integrated addition as a labelled item; that list, not the prose, is COMPLETE's exclusion list.

## Merges into earlier items
- (none)

## Rejected
- (none)

## New angles
- (none)
