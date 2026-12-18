# Round 04 — verdicts

## Kept

### K04.1 Judge, verifier and writer prompts are improvised by each orchestrator from prose [A4]
- From: C04.1
- Goal: G4 (also G5, G6)
- Mechanism: only the generator has a verbatim instruction (:56). The judge (:60-71), verifier (:78-99) and writer (:100) are described in prose, and each orchestrator writes its own prompt from that prose; the only fixed wording shared by all roles is the two suffixes (:50-51). Which rules survive the rewording (the two examples, the merge rule, "OPPOSITE only in EXPLAIN" :69, refute-first, the status list) is a sampling choice, so the same batch gets different verdicts and statuses across runs, even with the same orchestrator model. Distinct from K02.6 (generator and judge identity rules differ): here every non-generator role prompt is unfixed.
- Prediction: text: no verbatim template exists for judge, verifier or writer; :100 gives the writer one sentence. This run's orchestrator had to write its own prompts/*.md and add rules absent from SKILL (within-batch DUP, see K02.1/K02.6). Simulation: two orchestrators build judge prompts for the same EXPLORE batch; the one that omits :69 rejects coexisting items as `OPPOSITE`, the other keeps them.
- Locator: absent; belongs at SKILL.v1.md:60, :78, :100 (or a references/ file loaded by the skill)
- Fix idea: ship one verbatim prompt template per role with placeholders, and forbid paraphrasing them.

### K04.2 Subagent type and model per role unpinned and unrecorded [A4]
- From: C04.2
- Goal: G4, G7
- Mechanism: :48 says "spawn a fresh generator … separate subagents" but names no subagent type and no model. In Claude Code the orchestrator picks both per call: it may give the judge or verifier a lighter model or a built-in exploration type in one run (fewer tools, possibly a lighter model, no file writing) and the general-purpose agent with the main model in another. Judge strictness, items kept, and what the verifier can execute (tests and checks on copies, :78-80) change between runs. COVERAGE (:237-241) has no field for the choice, so the variance cannot be traced. Distinct from K03.5 (permission prompts and per-role caps).
- Prediction: text: no line names a subagent type or model; COVERAGE has no such field. Simulation: a verifier spawned with a type that cannot write files or with a lighter model cannot build the sandbox copy :80 requires, or checks more shallowly; items that a general-purpose verifier confirms end "untestable" or "not verified (tool failure)".
- Locator: SKILL.v1.md:48 (choice left open); :237-241 (not recorded)
- Fix idea: pin the agent type and model for each role (default: general-purpose, inheriting the main model) and print them in COVERAGE.

### K04.3 Phase 2 order under the 15-check cap rests on unscored, unformalised judgments [A4]
- From: C04.3
- Goal: G4, G5
- Mechanism: :138-139 orders verification by "most plausible and cheapest first" (EXPLAIN) or "highest impact first, then cheapest" (EXPLORE), but no role outputs plausibility, impact or cost (:56, :60-71), and there is no scale, no rule combining the two criteria and no tie-break. With more than 15 kept items (round 1 of this run kept 10), the orchestrator's unrecorded ranking decides which items can reach CONFIRMED and which go to TO SETTLE "not verified (budget)" (:143). Distinct from K03.7 (cap spent at depth 0 vs deeper levels): here the issue is which depth-0 items get the checks.
- Prediction: text: :138-139 vs no score in generator or judge outputs. Simulation: the same 30 kept items ranked twice by fresh orchestrators give two verified subsets of 15 that only partly overlap, so the CONFIRMED/KEPT sections differ.
- Locator: SKILL.v1.md:138-143
- Fix idea: the judge scores each kept item on a fixed 1–3 scale for plausibility (EXPLAIN) or impact (EXPLORE) and for check cost; Phase 2 sorts by a stated formula with round and position as the tie-break, and the ranking is logged.

### K04.4 Verifier's rival set chosen ad hoc: the same evidence flips "confirmed" and "consistent" [A5]
- From: C04.4
- Goal: G4, G5
- Mechanism: in EXPLAIN, "confirmed" without direct evidence requires ruling out "the rivals with the same prediction", and "consistent, not discriminated" means the evidence also fits the rivals (:84-85). But `rivals(c)` (:141) is never defined: nothing says who decides that two predictions "overlap" (:78), or by what test. With indirect evidence (timing, correlation), a run that passes no rivals confirms the item, a run that passes them returns "consistent". These rivals are distinct causes, not duplicates (distinct from K02.1, where twins are passed as rivals).
- Prediction: text: :78 and :141 give no definition or owner for the rival set. Simulation: "supplier changed in March" and "EUR/USD moved in March" both predict a March price jump; with evidence limited to the jump's timing, a verifier given only the first item confirms it, a verifier given both returns "consistent, not discriminated".
- Locator: SKILL.v1.md:78, :84-85, :141
- Fix idea: the judge records, at keep time, the IDs of kept items that share the same observable and time window; the verifier receives exactly that list, logged with the item.

### K04.5 Judge has no borderline calibration and no default under doubt [A4]
- From: C04.5
- Goal: G4 (also G1, G2)
- Mechanism: :71 claims "fixed criteria and codes are what make the verdict the same from one run to the next", yet the only examples (:73-76) are two clear-cut cases (one NOTEST, one keep). Nothing calibrates the boundaries where judges actually split (vague but plausible mechanism: NOMECH or keep; OFFTOPIC; OPPOSITE; ALREADY-REJECTED "unless it fixes that item's reason"), and no default is given when the judge is unsure. Borderline items flip between kept and rejected across runs, and since rejected items join the exclusion list (:204, K02.3), one flip changes every later round. Distinct from K04.1: a verbatim template would carry the same missing calibration.
- Prediction: text: :73-76 hold the only examples; no doubt default anywhere in :60-76. Test: judge the same batch several times with fresh judges; disagreement concentrates on weak-mechanism items (NOMECH vs keep, OFFTOPIC) and drops measurably when a borderline example per code and a doubt default are added.
- Locator: SKILL.v1.md:60-76
- Fix idea: add one accepted and one rejected borderline example per code; set a doubt default (keep, tagged "borderline", left to the verifier) and log the tag.

### K04.6 COMPLETE: no test separating an integrable fix from a "choice" for DECISIONS [A4]
- From: C04.6
- Goal: G4 (also G1)
- Mechanism: a gap whose fix is "a choice between valid options" goes to DECISIONS FOR YOU, is not integrated, and later rounds do not build on it (:195). Almost every fix can be realised in several valid ways, and no dominance test or example says when one option is clearly the fix. One run integrates a gap and builds on it; another parks it as a decision and excludes it. From that round on, the idea's versions, and the gaps later rounds find, diverge.
- Prediction: text: :195 gives no criterion or example. Simulation: the gap "no fallback if the vendor fails" is integrated as "add a second vendor" in run A and filed as "second vendor / SLA penalties / in-house" in run B; their later versions and WHAT WAS ADDED sections differ.
- Locator: SKILL.v1.md:194-197
- Fix idea: integrate when one option dominates under the stated goal and limits, or when the gap can be stated as a need without picking a solution; file a decision only when two or more options stay undominated. Give one example of each.

### K04.7 Regulated-topic flag: owner, timing and scope (run vs item) unspecified [A5]
- From: C04.7
- Goal: G4, G5
- Mechanism: the verifier receives "whether health or regulated-topic rules apply" (:78), but no step sets that flag (the framing list :31-40 has none), and nothing says whether it covers the whole run or one item, or how to treat borderline subjects (customs duties in a price, personal data in a code audit, labour law in a staffing plan). With the flag on, "only official sources" count (:93-98), which sends code- or data-observed items to TO SETTLE; with it off, the same items are CONFIRMED with a file:line.
- Prediction: text: :78 and :93-98 list domains with no owner or scope rule; framing has no step for it. Simulation: EXPLORE security audit of code that stores personal data; run A flags the run (CNIL) and confirms nothing lacking an official text, run B confirms the SQL injection at file:line.
- Locator: SKILL.v1.md:31-40 (no framing step), :78, :93-98
- Fix idea: set the flag per item (judge or verifier) with the test "does this item's truth depend on what a legal or medical text says?"; log it; only those claims need official sources.

### K04.8 Mode tie-break has no precedence order: one request, two valid modes [A8]
- From: C04.8
- Goal: G4
- Mechanism: the mode switches OPPOSITE on or off (:69), the meaning of "confirmed" (:84), whether Phase 3 runs (:145) and the report template (:247, :253). Yet the tie-break (:27) is three parallel mappings with no stated precedence, and a request that is both an observed symptom and code to audit satisfies two clauses. The same input yields structurally different runs and reports. COVERAGE does not record the alternative reading.
- Prediction: text: :27 gives no order between clauses. Simulation: "list every reason our checkout tests are flaky" is read as EXPLAIN in run A (OPPOSITE active, CONFIRMED template, Phase 3 deepening) and EXPLORE in run B (items coexist, KEPT template, no deepening).
- Locator: SKILL.v1.md:21-27
- Fix idea: state the tie-break as an ordered list of yes/no questions (first yes wins) and record the mode not taken in COVERAGE.

### K04.9 "Verified" gates VERDICT and EXPLORE placement but is not a verifier status [A6]
- From: C04.9
- Goal: G4, G5, G6
- Mechanism: the verifier's statuses are confirmed, consistent not discriminated, refuted, untestable, not verified (tool failure / budget), assessed against a criterion (:82-89). The report gates VERDICT on "confirmed (EXPLAIN) or verified (EXPLORE)" (:225, :248) and labels EXPLORE KEPT items "verified / assessed / not verified" (:247); COMPLETE uses "verified / unverified" (:260). No table maps the six statuses to these labels, so each writer decides whether "assessed" or "consistent" counts as verified: one run writes "Nothing confirmed", another names the same items in VERDICT, and ACTION changes with it.
- Prediction: text: "verified" is absent from :82-89 but gates :225 and :248. Simulation: EXPLORE run on product options where every item is "assessed against <criterion>": writer A outputs "Nothing confirmed. Strongest lead…", writer B lists the options in VERDICT.
- Locator: SKILL.v1.md:82-89 vs :225, :247-248, :260
- Fix idea: one status vocabulary, plus a status → section and VERDICT-eligibility table per mode.

### K04.10 "Narrow space → lower max_rounds" has no threshold and no value [A4]
- From: C04.10
- Goal: G4 (also G1, G3)
- Mechanism: on explicit invocation the orchestrator alone decides that the space is "narrow" and sets any lower `max_rounds` (:15). The round budget decides coverage and the stop reason (saturation vs budget), so two runs on the same small object get different budgets and different stops. Related to K01.4 (default 10 too small for the angle count) but a distinct mechanism: unbounded discretion, not an undersized default; the fix should reuse K01.4's angle-based formula.
- Prediction: text: :15 and :39 give no threshold for "narrow" and no target value. Simulation: explicit run on a 40-line function gets max_rounds = 3 in run A (stop "budget", angles never tried) and 10 in run B (stop "saturation").
- Locator: SKILL.v1.md:15, :39
- Fix idea: define narrow (e.g. 4 or fewer starting angles) and derive max_rounds from the angle count with the same formula as K01.4's fix, never below what saturation needs.

## Merges into earlier items
- (none)

## Rejected
- (none)

## New angles
- (none)
