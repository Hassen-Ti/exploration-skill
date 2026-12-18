# Round 05 — angle A5 — Verification and evidence — candidates

## C05.1 Absence claims unconfirmable: no locator form for a verified absence
- Goal: G5 (also G1, G6)
- Mechanism: many EXPLORE flaws and most "what was forgotten" items are absences ("no timeout on X", "no rollback step", "no rule for Y"). Line 84 confirms only what is "observed or reproduced in the object". The locator forms on line 91 all point at something present (file:line, query and row, URL with a quote), and the same line says "Absence of evidence ... settles nothing". Over a bounded object (one file, one plan), a full read or a search with zero hits does prove the absence, but the skill gives that result no status and no locator. There are two outcomes. Either absence items end as "untestable" or "not verified" and go to TO SETTLE, so a run whose findings are real gaps delivers "Nothing confirmed". Or the verifier cites a nearby line as a proxy locator, which passes the re-check (the quote is there) while proving nothing. The rules are also lopsided: line 86 lets an exhaustive search refute "X is present", but the same search can never confirm "X is absent".
- Prediction: in the text, line 91 says "Absence of evidence, or evidence that fits everything, settles nothing.", while line 86 accepts "X is absent" as a refutation. In a simulated EXPLORE audit of a code base, take the item "endpoint /export has no rate limit". The verifier greps the whole module, finds no limiter and has no allowed status for that result. It returns "untestable", or it quotes the route definition line as "evidence" and marks the item confirmed.
- Locator: SKILL.v1.md:84, 86, 91. The missing status and locator form belong in the status list at SKILL.v1.md:82–91.
- Fix idea: add a "confirmed absent" status for bounded objects. Its locator is the search that was run (pattern, scope, 0 hits) or "<part> read in full", and it is valid only if that part was read in full.

## C05.2 Cited element's presence accepted as proof of the claimed effect
- Goal: G5
- Mechanism: the verifier "checks the prediction against the evidence" (line 78). In EXPLORE and COMPLETE, though, "confirmed" only needs "the item is observed or reproduced in the object" (line 84). For a flaw, the "specific element" the generator cited (line 56) is a real line, so re-reading it counts as "observed", and the claimed mechanism (this element makes the run miss the goal) is never tested. The pre-delivery re-check (line 278) then only tests that "the quote or value" is there, which is a string match. A real quote that does not support the claim still passes both stages: one read out of context, one that is misread, or a two-word fragment that matches anywhere. The orchestrator runs the re-check, and it has already seen the verifier's reasoning, so no fresh reader ever asks whether the quote shows the prediction. The most common LLM evidence error, a real source with a wrong inference, cannot be caught anywhere in the pipeline.
- Prediction: in the text, line 84 says "the item is observed or reproduced in the object" and line 278 says "if the quote or value is not there, downgrade". In a simulated run, the item is "max_rounds too small for the number of angles". The verifier quotes line 39, "`max_rounds` = 10 per loop", and marks it confirmed. The re-check finds the quote and keeps it confirmed. Nobody checked that 10 rounds cannot cover 8 angles across several parts.
- Locator: SKILL.v1.md:78, 84, 278
- Fix idea: each piece of evidence carries a one-line "Q shows X because …". The re-check is done by a fresh subagent that gets only the claim, the prediction and the quote in its context, and answers "supports" or "does not support".

## C05.3 Judge never sees the object; fabricated generator locators reach the report
- Goal: G5
- Mechanism: the generator must name "the specific element of the object it concerns" (line 56). The judge receives the question, the kept list, the rejected list, the decisions and the batch, but not the object (line 60), so nobody checks that a cited line, quote, column or figure exists before the item enters kept. Items beyond the 15-check cap are never verified, and the pre-delivery re-check covers only "CONFIRMED or verified" items (line 278). In EXPLORE every kept item goes into KEPT "with its status" (line 247), so unverified items reach the report still carrying the generator's locator and quote, which look like evidence. When a misquoted item does fall inside the cap, the bad citation anchors the verifier.
- Prediction: in a simulated run, a generator writes "SKILL.v1.md:142 caps verification at 10". The judge cannot see line 142 and keeps the item. It ranks 20th and gets "not verified (budget)". In the report, its KEPT line shows "SKILL.v1.md:142" with a quote that is not in the file, and the reconcile step never opens it.
- Locator: SKILL.v1.md:56, 60, 247, 278
- Fix idea: before judging, run a mechanical check (open or grep each cited locator) on every candidate, outside the 15-check cap. Flag or strip locators that do not match, and report unverified items without generator quotes.

## C05.4 Refutation evidence exempt from pre-delivery re-check; false refutations permanent
- Goal: G5 (also G1)
- Mechanism: a refutation is the only verifier result that removes an item for good. In COMPLETE a refuted item goes to REJECTED and onto the exclusion list (line 198), and in every mode the report says "nobody will need to revisit them" (line 251). Yet the pre-delivery re-check covers only "CONFIRMED or verified" items (line 278). The "data checked" behind a refutation (lines 86, 232) is never re-opened, and the RULED OUT template asks for it in "1 line" with no locator. A verifier that misreads a table, or invents "March invoices: no supplier change", kills a true cause for good, and the report presents that as a settled result.
- Prediction: in the text, line 278 reads "each CONFIRMED or verified item has a locator. Re-open every locator" and says nothing about RULED OUT, and line 232 reads "Item → why it is refuted, and the data checked (1 line)". In a simulated run, the verifier refutes the true cause and cites invoices.csv row 40, which shows the opposite. The delivered report lists it under RULED OUT. A later "continue" run reloads it as rejected, and the generator is forbidden to propose it.
- Locator: SKILL.v1.md:86, 198, 232, 251, 278
- Fix idea: extend the re-check to every refuted item, and require the locator and verbatim quote of the refuting observation. An item that fails the re-check moves to TO SETTLE.

## C05.5 Refuted needs no proof the checked data could show X
- Goal: G5 (also G1, G4)
- Mechanism: line 86 tells "refuted" apart from "searched and found nothing" only by "the data that would show X was checked". Nothing makes the verifier show that the data could have shown X: the right period, scope and granularity, a code path that actually runs, a test environment that matches. Logs kept for 30 days, searched for an event in March. A sample that leaves out the affected segment. A test that never reaches the buggy branch. In each case X is "absent", so the item is "refuted". The verifier is never asked for a positive control (a known case where the same check does detect X). Combined with C05.4, these false negatives are final.
- Prediction: in the text, line 86 puts no condition on the scope or sensitivity of the check. In a simulated EXPLAIN run on "why did conversion drop in March", the item is "tracking tag removed in a deploy". The verifier inspects the live site, where the tag is present because it was re-added in April, and marks the item refuted.
- Locator: SKILL.v1.md:86
- Fix idea: "refuted" requires stating why the checked data covers X's predicted time and scope, plus a positive control when one is cheap. Otherwise the status is "not found in <data>" and the item goes to TO SETTLE.

## C05.6 Checked USER item contradicts reconcile rule; forced back to RULED OUT
- Goal: G5
- Mechanism: items the user ruled out start in rejected with code `USER` (lines 38, 111). When evidence is reachable they "go through the verifier like any other item" (lines 38, 140), precisely so that "a cause the user wrongly ruled out" can come back. But phase 2 only sets c.status: the item never leaves rejected. The reconcile rule then says "no rejected item appears outside REJECTED or RULED OUT, except unchecked `USER` items in TO SETTLE" (line 279). So a checked USER item that comes back confirmed or consistent must go back under RULED OUT, or it is a "mismatch" that the skill has no rule to fix. The final check reinstates the user's mistake. USER items also never went through the generator, so they reach the verifier, which "checks the prediction" (line 78), with no mechanism and no prediction. The verifier has to invent the prediction it then tests.
- Prediction: in the text, line 38 says "Otherwise a cause the user wrongly ruled out stays excluded forever", which conflicts with line 279. In a simulated run, the user says "it's not the exchange rate", and the invoices show a 25% EUR/USD move. The verifier marks the item confirmed. At reconcile it is a rejected item outside RULED OUT, so it is moved back or flagged, and the delivered report either lists the real cause as RULED OUT or contradicts itself.
- Locator: SKILL.v1.md:38, 111, 140, 279
- Fix idea: route checked USER items by their status (confirmed → CONFIRMED, noted "user had ruled this out"), widen the reconcile exception to every USER item, and write a prediction for each USER item at framing.

## C05.7 Fixed cap of 15 vs unbounded kept list; verified share undisclosed
- Goal: G5 (also G4, G6)
- Mechanism: a run keeps up to 10 items per round over up to 10 rounds at depth 0, but gets a flat 15 checks for the whole run (lines 39, 140). The verified share is therefore 15 divided by the number of kept items, and it swings with run length: 60% on a 25-item run, 15% on a 100-item run. In EXPLORE every kept item goes into KEPT with its status (line 247), so most of the report body is "not verified". The COVERAGE template (lines 237–241) has no "verified k of n kept" field, so the reader cannot tell how much of the report was checked. Two runs on the same object can deliver reports with very different proof levels under the same headings.
- Prediction: in this run, exclusions.md already holds 41 kept items after 4 rounds, with untried angles still open. At most 15 can be checked, so at least 26 items (63% or more) would sit in KEPT unverified, and COVERAGE as templated would not show the ratio.
- Locator: SKILL.v1.md:39, 140–143, 237–241, 247
- Fix idea: add "verified k / n kept" to COVERAGE and VERDICT. In EXPLORE, put unverified items in TO SETTLE (or a separate "leads" section) instead of KEPT. Alternatively, make the cap scale with the kept list and set a minimum verified share.

## C05.8 Report fields no role produces: weights, explained share, missing data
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

## C05.9 Outside regulated topics any single web page is direct evidence
- Goal: G5 (also G4)
- Mechanism: source-quality rules exist only for health and regulated topics (lines 93–98). For every other topic, line 91 asks only for a locator. One SEO blog post, a vendor's marketing page, an old forum post or an AI-generated page with a matching verbatim quote then counts as "direct evidence" and confirms the item in EXPLAIN. Nothing requires a second source or a publication date, or a check that the source is about the observed instance and not the general case. The model's own knowledge is excluded as evidence only in the regulated-topic section (line 98). Different runs find different pages, so the same item gets different statuses.
- Prediction: in the text, line 98, "Forums, blogs, general articles and the model's own knowledge never count as evidence", sits under "Health and regulated topics", and lines 78–91 have nothing equivalent. In a simulated run on "why are freight costs 30% higher", the verifier finds a 2021 blog post saying "container rates tripled" and marks the cause confirmed with URL and quote, although the post says nothing about this shipment.
- Locator: SKILL.v1.md:91, 93–98
- Fix idea: add general source tiers (the object or primary data, then official sources, then reputable secondary sources, then everything else). A source that is not primary, is undated or is about the general case caps the item at "consistent, not discriminated".

## C05.10 Executed-check evidence never saved; test results cannot be re-opened
- Goal: G5 (also G7)
- Mechanism: the verifier is told to "run a test" and to run "scripts on copies" (lines 78, 80), but the locator forms on line 91 are file:line, query and row, or URL with a quote; none covers a command and its output. Section 7 logs only rounds (angle, object part, candidates, verdicts; lines 126, 286), with no entry for verification: no command, no raw output, no status. So a result like "confirmed: test_x fails with KeyError" leaves nothing for the pre-delivery re-check to "re-open" (line 278). Either the claim passes unchecked, so invented outputs cannot be caught, or the check must be re-run, which costs time and can give a different result if the test is flaky. Statuses are also lost on resume, because the log holds no verification record.
- Prediction: in the text, line 286 lists what the log holds and verification is not in it, and line 91's locator list has no "command + output" form. In a simulated run, the verifier reports "ran pytest -k price → 3 failures". The sandbox copy is gone, the reconcile step has nothing to open, and the item stays confirmed on the verifier's word.
- Locator: SKILL.v1.md:78, 80, 91, 126, 278, 286
- Fix idea: the verifier saves each check's command and raw output to `<run>/evidence/<item>.txt` and cites that file and line as the locator. log.md gets one verification entry per item.
