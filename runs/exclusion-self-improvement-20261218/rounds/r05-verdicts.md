# Round 05 — verdicts

## Kept

### K05.1 No status or locator form for a verified absence: the most common EXPLORE item cannot be confirmed consistently [A5]
- From: C05.1
- Goal: G5, G4 (also G6)
- Mechanism: many EXPLORE flaws and most COMPLETE gaps are absences ("no timeout on X", "no rollback step"; most items kept in this run are of this kind). EXPLORE "confirmed" means "observed or reproduced in the object" (:84). Every locator form points at something present: file:line, query and row, URL with a quote (:91). The same line says "absence of evidence … settles nothing". Over a bounded object, a full read or a scoped search with 0 hits does establish the absence, but the skill gives that result no status and no locator form. Run A sends the item to TO SETTLE as "untestable" or "not verified", and with enough of them the report says "Nothing confirmed". Run B cites a nearby line as a stand-in locator, which passes the :278 re-check because the quote is there, though it proves nothing. The rules are also lopsided: a full check can refute "X is present" (:86), but the same check can never confirm "X is absent".
- Prediction: text: :91 "Absence of evidence … settles nothing" next to :86 accepting "X is absent" as a refutation. Simulation: EXPLORE audit with the item "endpoint /export has no rate limit". The verifier greps the module, finds no limiter and has no allowed status for that result. Across replays it returns "untestable" in some runs and "confirmed" with the route-definition line as its "evidence" in others.
- Locator: SKILL.v1.md:84, :86, :91 (the missing status belongs in :82-91)
- Fix idea: add a "confirmed absent" status, valid only for a bounded part read in full. Its locator is the search that was run (pattern, scope, 0 hits) or "<part> read in full".

### K05.2 Confirmation and re-check test that the cited element exists, not that it supports the claim [A5]
- From: C05.2
- Goal: G5
- Mechanism: in EXPLORE and COMPLETE, "confirmed" needs only "the item is observed or reproduced in the object" (:84). For a flaw, the element the generator cited (:56) is a real line, so re-reading it counts as "observed", and the claimed effect (this element makes the run miss the goal) is never tested. The pre-delivery re-check (:278) only tests that "the quote or value is there", which is a string match. The orchestrator runs that re-check after already reading the verifier's reasoning, so no independent reader ever asks whether the quote supports the prediction. A real source with a wrong inference passes both stages: a quote read out of context, a misread one, or a fragment that matches anywhere. This generalises a sub-point of K02.7 (the re-check after a merge) to every item; the mechanism here is the confirmation criterion and the re-check itself, not merging.
- Prediction: text: :84 "observed or reproduced in the object"; :278 "if the quote or value is not there, downgrade". Simulation: for the item "max_rounds too small for the angle count", the verifier quotes :39 "`max_rounds` = 10 per loop" and marks it confirmed. The re-check finds the quote and keeps it, and nothing ever tested whether 10 rounds can cover the angles. Replaying the re-check with real quotes that do not support their claims: every one passes.
- Locator: SKILL.v1.md:56, :78, :84, :278
- Fix idea: each piece of evidence carries "Q shows X because …". The re-check is done by a fresh subagent that receives only the claim, the prediction and the quote, and answers "supports" or "does not support".

### K05.3 Judge never sees the object: generator locators go unchecked and unverified items show them as evidence [A5]
- From: C05.3
- Goal: G5 (also G6)
- Mechanism: the generator must name the element of the object each item concerns (:56). The judge gets the question, the lists and the batch, but not the object (:60), so nobody checks that a cited line, quote, column or figure exists before the item is kept. Items past the 15-check cap are never verified. In EXPLORE every kept item goes into KEPT "with its status" (:247), and the re-check covers only CONFIRMED or verified items (:278). So unverified items reach the report with the generator's locator and quote, which look like evidence. When such an item does fall inside the cap, the false citation anchors the verifier. This run's own judge prompt had to add the object to the judge's inputs.
- Prediction: simulation: a generator writes "SKILL.v1.md:142 caps verification at 10". The judge cannot open :142 and keeps the item. It ranks 20th and gets "not verified (budget)". Its KEPT line in the report shows ":142" with a quote that is not in the file, and reconcile never opens it.
- Locator: SKILL.v1.md:56, :60, :247, :278
- Fix idea: before judging, run a mechanical check on every candidate's locator (open or grep), outside the 15-check cap. Flag or strip locators that do not match, and report unverified items without generator quotes.

### K05.4 Refutations are never re-checked before delivery, yet they are final [A5]
- From: C05.4
- Goal: G5, G1
- Mechanism: a refutation is the only verifier result that removes an item for good. RULED OUT is presented as "nobody will need to revisit" (:251). In COMPLETE a refuted gap goes to REJECTED and onto the exclusion list (:198), and on resume refuted items reload as rejected (:211). Yet the pre-delivery re-check covers only "CONFIRMED or verified" items (:278). The RULED OUT template asks for "the data checked (1 line)" and no locator or quote (:232). A verifier that misreads a table, or invents "March invoices: no supplier change", removes a true cause for good, and the report presents that as a settled result. Distinct from K02.3, which is about judge rejections and missing reasons: here the refuting evidence itself is never audited.
- Prediction: text: :278 is limited to CONFIRMED or verified items; :232 has no locator. Simulation: the verifier refutes the true cause, citing invoices.csv row 40, which shows the opposite. The report lists it under RULED OUT, and a later "continue" reloads it as rejected, so no generator may propose it again.
- Locator: SKILL.v1.md:86, :198, :211, :232, :251, :278
- Fix idea: re-check every refuted item too, and require the locator and verbatim quote of the refuting observation. An item that fails the re-check moves to TO SETTLE.

### K05.5 "Refuted" requires no proof that the checked data could have shown X [A5]
- From: C05.5
- Goal: G5, G1 (also G4)
- Mechanism: :86 separates "refuted" from "searched and found nothing" only by the phrase "the data that would show X was checked". The verifier is never asked to show that the data covers X's predicted time window, scope and granularity, or that the check would detect X when X is there (a positive control). Logs kept 30 days searched for a March event, a sample that leaves out the affected segment, a test that never reaches the buggy branch, today's state checked for a past change: X is "absent" each time, so the item is "refuted". A real quote backs each of these, so K05.4's re-check would not catch them.
- Prediction: text: :86 puts no condition on the coverage or sensitivity of the check. Simulation, EXPLAIN on "why did conversion drop in March": for "tracking tag removed in a deploy", the verifier inspects the live site, where the tag was re-added in April, and marks the item refuted.
- Locator: SKILL.v1.md:86
- Fix idea: "refuted" must state why the checked data covers X's predicted time and scope, plus a positive control when one is cheap. Otherwise the status is "not found in <data>" and the item goes to TO SETTLE.

### K05.6 A verified USER item is forced back to RULED OUT by the reconcile rule [A5]
- From: C05.6
- Goal: G5
- Mechanism: items the user ruled out start in rejected with code `USER` (:38, :111). They are verified "like any other item" (:38, :140) precisely so that "a cause the user wrongly ruled out" can come back. Phase 2 only sets `c.status`, so the item stays in rejected. Reconcile then says "no rejected item appears outside REJECTED or RULED OUT, except unchecked USER items in TO SETTLE" (:279). A checked USER item that comes back confirmed or consistent therefore must move back to RULED OUT, or stay flagged as a mismatch that no rule resolves. The last step brings back the user's error. Attached detail: USER items never went through a generator, so they reach the verifier, which "checks the prediction" (:78), with no mechanism and no prediction, and the verifier makes up the test it then runs.
- Prediction: text: :38 ("otherwise … stays excluded forever") conflicts with :279. Simulation: the user says "it's not the exchange rate"; the invoices show a 25% EUR/USD move; the verifier marks the item confirmed; at reconcile it is a rejected item outside RULED OUT, so the delivered report either lists the real cause under RULED OUT or contradicts itself.
- Locator: SKILL.v1.md:38, :78, :111, :140, :279
- Fix idea: route checked USER items by their status (confirmed → CONFIRMED, with the note "you had ruled this out"), widen the :279 exception to every checked USER item, and write a prediction for each USER item at framing.

### K05.7 Flat 15-check cap against an unbounded kept list; the verified share is never disclosed [A5]
- From: C05.7
- Goal: G5, G6, G4
- Mechanism: depth 0 can keep up to 10 items per round over 10 rounds, but the whole run gets a flat 15 checks (:39, :140). The verified share is 15 / n kept and swings with run length: 60% at 25 items, 15% at 100. In EXPLORE every kept item goes into KEPT with its status (:247), so most of the report body can be unverified. COVERAGE has no "verified k of n" field (:237-241), so reports with very different levels of proof look the same under the same headings. Distinct from K03.7 (the cap spent at depth 0 starves sub-causes) and from K04.3 (which items get the checks).
- Prediction: this run: exclusions.md holds 41 kept items after 4 rounds (40 K + U1), with angles still open. At most 15 can be checked, so at least 26 (63% or more) would sit in KEPT unverified, and COVERAGE as templated would not show the ratio.
- Locator: SKILL.v1.md:39, :140-143, :237-241, :247
- Fix idea: add "verified k / n kept" to COVERAGE and VERDICT. In EXPLORE, put unverified items in a separate "leads" section, not KEPT. Alternatively, scale the cap with the kept list and set a minimum verified share.

### K05.8 Report needs numbers no role produces: weights, explained share, missing data [A6]
- From: C05.8
- Goal: G5, G6
- Mechanism: the verifier returns only `c.status, c.evidence` (:141). The report and Phase 3 need values that no role is asked to produce: "weight or impact if measurable" (:228), "explained X of Y" (:240-241), the >20% "unexplained remainder" test (:249), "missing data needed to conclude" for each TO SETTLE lead (:235), each EXPLORE item's "relevance and how to test it" (:247), and the ranking "by weight" (:146). The writer "adds nothing" (:100), so it either leaves them out or makes them up, or the orchestrator does. Those numbers bypass the verifier, carry no locator, and are never re-checked (:278 checks locators only). Nothing checks that the shares of overlapping causes do not sum past the whole effect. Distinct from K01.8 (stop test ignores the share) and K02.1 (twins counted twice).
- Prediction: simulation, EXPLAIN on a 30-point price rise: the writer assigns labour +12, supplier +15, exchange rate +10, and COVERAGE reads "explained 37 of 30" with no step catching it. Every TO SETTLE line carries a "missing data" phrase that no agent was asked to work out.
- Locator: SKILL.v1.md:100, :141, :146, :228, :235, :240-241, :247, :249, :278
- Fix idea: the verifier's output becomes status, evidence with locator, weight with its computation, and missing data. Reconcile checks that the shares do not exceed the effect and flags overlaps.

### K05.9 Outside regulated topics, no rule on source quality: any web page with a matching quote confirms [A5]
- From: C05.9
- Goal: G5, G4
- Mechanism: the source-quality rules exist only for health and regulated topics (:93-98). Everywhere else, :91 asks only for a locator. An SEO post, a vendor page, an old forum thread or an AI-generated page with a matching verbatim quote can count as "direct evidence" (:84). Nothing asks for a date, a second source, or a check that the source is about the observed instance and not the general case. "Model's own knowledge never counts" also appears only in the regulated section (:98). Different runs find different pages, so the same item gets different statuses. Distinct from K04.7, which is about who sets the regulated flag and its scope; here no rule exists once the flag is off.
- Prediction: text: :98 sits under "Health and regulated topics"; :78-91 have no equivalent. Simulation, "why are freight costs 30% higher": the verifier finds a 2021 blog post saying "container rates tripled" and confirms the cause with a URL and quote, though the post says nothing about this shipment.
- Locator: SKILL.v1.md:84, :91, :93-98
- Fix idea: general source tiers (the object or primary data, then official, then reputable secondary sources, then the rest). A source that is not primary, has no date, or is about the general case caps the item at "consistent, not discriminated".

### K05.10 No locator form for executed checks: test outputs are never saved, so they cannot be re-opened [A5]
- From: C05.10
- Goal: G5 (also G4, G7)
- Mechanism: the verifier runs tests and scripts on copies (:78, :80), but the locator forms (:91) cover only file:line, query and row, and URL with a quote, not a command and its output. Nothing saves the command or its raw output, so "confirmed: test_x fails with KeyError" leaves nothing for the :278 re-check to re-open. Either the claim passes on the verifier's word, and an invented output cannot be caught, or the check must be re-run, which costs time and can disagree if the test is flaky. The sandbox copy may be gone by reconcile time. (Losing statuses on interrupt or resume is K03.1, not this item.) This run's orchestrator had to create `evidence/` for that reason.
- Prediction: text: :91 lists no "command + output" form, and :286 lists no verification record. Simulation: the verifier reports "ran pytest -k price → 3 failures". The temp copy is deleted, reconcile has nothing to open, and the item stays confirmed on the verifier's word.
- Locator: SKILL.v1.md:78, :80, :91, :278, :286
- Fix idea: the verifier saves each check's command and raw output to `<run>/evidence/<item>.txt` and cites that file and line as the locator.

## Merges into earlier items
- (none)

## Rejected
- (none)

## New angles
- (none)
